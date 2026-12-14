"""Roda a previsão de t+1 de ponta a ponta: recortes → modelos → importâncias → rede → rankings (issue #22, X0).

Três modos:

- `sintetico`: pares inventados pelo `sintetico.py` (#15), com as variáveis verdadeiras em `PLANTADAS`. Confere se
  as plantadas ficam no topo das importâncias e dos três rankings de cada rede. É o teste do método.
- `embaralhado`: os pares reais (`--pares`, do `dados.py`, #17) com o desfecho de t+1 embaralhado dentro de cada
  ano × etapa. Não há o que prever: nenhum modelo pode superar a média do treino além da variação entre recortes e
  sementes. É o controle negativo. O `metricas.csv` tem todas as sementes de modelo; o `importancias.csv`, só a
  primeira, para seguir o contrato (uma linha por semente de permutação); as outras sementes de modelo nem calculam
  a permutação.
- `real`: a execução da seção G do `docs/PROTOCOLO.md`, **bloqueada** até o `PROTOCOLO_CONGELADO` virar `True` numa
  entrada do `docs/DECISOES.md`. Gera os pares do dataset (`dados.py`), roda o controle negativo primeiro (G.6) e
  para se ele reprovar; se passar, roda a janela expansiva, a deslizante (k = 1 a 5) e o teste final de 2025, uma vez
  (G.3, G.4). Recusa rodar com a árvore do git suja ou com a pasta de saída já existente, e toda saída CSV começa
  com uma linha `#` com o commit, o branch e o sha256 do dataset (seção D).

A rede e os rankings saem do `redes.rodar` (#20, #21). Os pares e as importâncias passam pelo contrato
(`contrato.py`) antes de qualquer modelo e antes de gravar.

Saídas em `experimentos/previsao_t1/saida/<modo>/` (fora do git): `pares.csv` (só no sintético), `metricas.csv`,
`importancias.csv`, `verificacao.csv` e, no sintético, `redes.csv`, `rankings.csv`, `verificacao_rankings.csv`, a
rede com o gabarito das plantadas (`arestas.csv`) e as figuras em `figuras/` (#41).

O teste final (t = 2024 → 2025) fica trancado pelo `recortes.py` em todos os modos.

Uso:
    python -m experimentos.previsao_t1.rodar --modo sintetico
    python -m experimentos.previsao_t1.rodar --modo embaralhado --pares CAMINHO/pares.csv
"""
from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from experimentos.previsao_t1 import contrato as C
from experimentos.previsao_t1 import importancias as I
from experimentos.previsao_t1 import modelos as M
from experimentos.previsao_t1 import rankings as RK
from experimentos.previsao_t1 import recortes as R
from experimentos.previsao_t1 import redes as RD
from experimentos.previsao_t1 import sintetico as S

PASTA_SAIDA = Path(__file__).resolve().parent / "saida"
RAIZ = Path(__file__).resolve().parents[2]
# Só muda para True numa decisão registrada no DECISOES.md, quando o protocolo da previsão de t+1 for congelado.
PROTOCOLO_CONGELADO = True      # liberado em 2026-12-14 (docs/DECISOES.md): seção G do PROTOCOLO
SEMENTES_EMBARALHADO = (0, 1, 2)
# Erros-padrão acima dos quais um modelo "supera" a média do treino no modo embaralhado (ver verificar_embaralhado).
LIMIAR_EP = 3.0


class ModoBloqueado(RuntimeError):
    pass


def media_do_treino(pares: pd.DataFrame, recortes: list, etapas=None) -> pd.DataFrame:
    """MAE e RMSE de prever a média do alvo no treino, nas mesmas linhas da validação dos modelos."""
    etapas = sorted(pares["etapa"].dropna().unique()) if etapas is None else etapas
    linhas = []
    for r in recortes:
        for etapa in etapas:
            treino, val = R.dividir(pares, r, etapa=etapa)
            comum = M.linhas_comuns(val)
            if treino.empty or comum.empty:
                continue
            y = comum[M.ALVO].to_numpy(float)
            p = np.full(len(y), treino[M.ALVO].mean())
            linhas.append({"recorte": r.id, "etapa": etapa, "mae_media": M.mae(y, p), "rmse_media": M.rmse(y, p)})
    return pd.DataFrame(linhas)


def verificar_plantadas(imp: pd.DataFrame, plantadas) -> pd.DataFrame:
    """Para cada algoritmo × histórico, as plantadas presentes em X ocupam as primeiras posições da importância média?"""
    linhas = []
    media = imp.groupby(["algoritmo", "historico", "variavel"])["importancia"].mean()
    for (alg, hist), s in media.groupby(level=[0, 1]):
        s = s.droplevel([0, 1]).sort_values(ascending=False)
        esperadas = [v for v in plantadas if v in s.index]
        topo = list(s.index[:len(esperadas)])
        linhas.append({"algoritmo": alg, "historico": hist, "esperadas": ";".join(sorted(esperadas)),
                       "topo": ";".join(topo), "ok": int(set(topo) == set(esperadas))})
    return pd.DataFrame(linhas)


def verificar_rankings(rankings: pd.DataFrame, plantadas) -> pd.DataFrame:
    """Para cada rede (recorte × etapa × histórico) e agregador, as plantadas presentes ocupam as primeiras posições?
    Num empate na fronteira, conta como topo só a plantada com posição ≤ número de plantadas."""
    linhas = []
    for chave, g in rankings.groupby(["recorte", "etapa", "historico", "agregador"]):
        esperadas = [v for v in plantadas if v in set(g["variavel"])]
        pos = g.set_index("variavel")["posicao"]
        topo = list(g.sort_values(["posicao", "variavel"])["variavel"].head(len(esperadas)))
        linhas.append({**dict(zip(["recorte", "etapa", "historico", "agregador"], chave)),
                       "esperadas": ";".join(sorted(esperadas)), "topo": ";".join(topo),
                       "ok": int(bool(esperadas) and (pos[esperadas] <= len(esperadas)).all())})
    return pd.DataFrame(linhas)


def verificar_embaralhado(met: pd.DataFrame, base: pd.DataFrame) -> pd.DataFrame:
    """Algum modelo supera a média do treino além da variação? Para cada algoritmo × histórico, a diferença
    (média do treino − modelo) é tirada em cada recorte × etapa, já com a média das sementes (um modelo que não
    depende da semente, como a Ridge, não conta duas vezes). O modelo "supera" se a diferença média passa de
    `LIMIAR_EP` erros-padrão (desvio entre recortes × etapas / raiz do número deles), em MAE ou em RMSE. O limiar é 3,
    não 2, porque são vários testes de uma vez (algoritmos × histórico × MAE e RMSE). A frequência de falso alarme
    com 2, medida nos dados sintéticos, está registrada no `docs/DECISOES.md` (2026-11-28)."""
    m = (met[met["algoritmo"] != "persistencia"]
         .groupby(["algoritmo", "historico", "recorte", "etapa"], as_index=False)[["mae", "rmse"]].mean()
         .merge(base, on=["recorte", "etapa"], how="left", validate="m:1"))
    if m[["mae_media", "rmse_media"]].isna().any().any():
        raise ValueError("recorte × etapa sem a média do treino: as duas tabelas não vêm dos mesmos recortes")
    linhas = []
    for (alg, hist), g in m.groupby(["algoritmo", "historico"]):
        linha = {"algoritmo": alg, "historico": hist, "n": len(g)}
        supera = False
        for metrica in ("mae", "rmse"):
            d = g[f"{metrica}_media"] - g[metrica]
            ep = d.std(ddof=1) / np.sqrt(len(d)) if len(d) > 1 else np.inf
            linha[f"ganho_{metrica}"] = d.mean()
            linha[f"ep_{metrica}"] = ep
            supera |= bool(d.mean() > LIMIAR_EP * ep)
        linha["supera_media"] = int(supera)
        linha["ok"] = int(not supera)
        linhas.append(linha)
    return pd.DataFrame(linhas)


def rodar_sintetico(pasta: Path, semente: int = 0, algoritmos=M.ALGORITMOS, gerador=S) -> dict:
    """`gerador`: o `sintetico.py` (#15) ou outro objeto com `gerar_pares(semente)` e `PLANTADAS`."""
    pares = gerador.gerar_pares(semente)
    recortes = R.gerar_recortes(pares["ano"].unique())
    met, imp = I.rodar(pares, recortes, algoritmos=algoritmos, semente=semente)   # valida pares e importâncias
    ver = verificar_plantadas(imp, gerador.PLANTADAS)
    pasta.mkdir(parents=True, exist_ok=True)
    C.gravar(pares, pasta / "pares.csv")
    C.gravar(met, pasta / "metricas.csv")
    C.gravar(imp, pasta / "importancias.csv")
    C.gravar(ver, pasta / "verificacao.csv")
    # grava a rede, os rankings, o gabarito das plantadas e as figuras (#41)
    redes = RD.rodar(imp, pasta, plantadas=list(gerador.PLANTADAS), com_figuras=True,
                     rotulo="Dados SINTÉTICOS (sintetico.gerar_pares), importâncias dos modelos")
    ver_rk = verificar_rankings(RK.montar_rankings(redes), gerador.PLANTADAS)
    C.gravar(ver_rk, pasta / "verificacao_rankings.csv")
    return {"metricas": met, "importancias": imp, "verificacao": ver, "verificacao_rankings": ver_rk,
            "avisos": [], "ok": bool(ver["ok"].all() and ver_rk["ok"].all())}


def embaralhar(pares: pd.DataFrame, semente: int = 0) -> pd.DataFrame:
    """O desfecho de t+1 embaralhado dentro de cada ano × etapa. O resto fica igual."""
    rng = np.random.default_rng(semente)
    emb = pares.copy()
    for _, idx in emb.groupby(["ano", "etapa"]).groups.items():
        emb.loc[idx, M.ALVO] = emb.loc[idx, M.ALVO].to_numpy()[rng.permutation(len(idx))]
    return emb


def rodar_embaralhado(pares: pd.DataFrame, pasta: Path, sementes=SEMENTES_EMBARALHADO,
                      algoritmos=M.ALGORITMOS) -> dict:
    emb = embaralhar(pares, semente=0)
    recortes = R.gerar_recortes(emb["ano"].unique())
    partes_met, imp = [], None
    for i, s in enumerate(sementes):
        # importancias.csv segue o contrato (#15): só a primeira semente de modelo calcula a permutação
        met, imp_s = I.rodar(emb, recortes, algoritmos=algoritmos, semente=s,
                             sementes_permutacao=I.SEMENTES_PERMUTACAO if i == 0 else ())
        partes_met.append(met)
        if i == 0:
            imp = imp_s
    met = pd.concat(partes_met, ignore_index=True)
    ver = verificar_embaralhado(met, media_do_treino(emb, recortes))
    pasta.mkdir(parents=True, exist_ok=True)
    C.gravar(met, pasta / "metricas.csv")
    C.gravar(imp, pasta / "importancias.csv")
    C.gravar(ver, pasta / "verificacao.csv")
    return {"metricas": met, "importancias": imp, "verificacao": ver, "avisos": [], "ok": bool(ver["ok"].all())}


def estado_git() -> dict:
    """Commit, branch e se a árvore está limpa (nada modificado nem não rastreado), como no estudo de fatores."""
    def git(*args):
        return subprocess.run(["git", *args], capture_output=True, text=True, cwd=RAIZ, check=True).stdout.strip()
    return {"commit": git("rev-parse", "HEAD"), "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
            "limpa": git("status", "--porcelain") == ""}


def cabecalho(caminho_dataset: Path, estado: dict) -> str:
    """Seção D.1: commit, branch e sha256 do dataset na primeira linha de toda saída."""
    sha = hashlib.sha256(Path(caminho_dataset).read_bytes()).hexdigest()
    return (f"# commit={estado['commit']} branch={estado['branch']} dataset_sha256={sha} "
            f"gerado={date.today().isoformat()}")


def carimbar(pasta: Path, cab: str) -> None:
    """Põe o cabeçalho na primeira linha de cada CSV da pasta (lidos depois com `comment="#"`)."""
    for csv in sorted(Path(pasta).rglob("*.csv")):
        texto = csv.read_text(encoding="utf-8")
        if not texto.startswith("# "):
            csv.write_text(f"{cab}\n{texto}", encoding="utf-8", newline="\n")


def _cadeia(pares: pd.DataFrame, recortes: list, pasta: Path, rotulo: str, algoritmos) -> dict:
    """Modelos → importâncias → rede e rankings (G.5), gravados em `pasta`."""
    met, imp = I.rodar(pares, recortes, algoritmos=algoritmos, semente=0)   # valida pares e importâncias
    pasta.mkdir(parents=True, exist_ok=True)
    C.gravar(met, pasta / "metricas.csv")
    C.gravar(imp, pasta / "importancias.csv")
    redes = RD.rodar(imp, pasta, com_figuras=True, rotulo=rotulo)
    return {"metricas": met, "importancias": imp, "redes": redes}


def rodar_real(pasta: Path | None = None, pares: pd.DataFrame | None = None, algoritmos=M.ALGORITMOS,
               congelado: bool | None = None, exigir_git_limpo: bool = True, caminho_dataset: Path | None = None,
               sementes_controle=SEMENTES_EMBARALHADO) -> dict:
    """A execução da seção G do `docs/PROTOCOLO.md`. `pares`, `congelado` e `exigir_git_limpo` existem só para os
    testes (pares inventados); a execução de verdade usa os padrões: os pares do dataset, o `PROTOCOLO_CONGELADO` e a
    árvore do git limpa."""
    if not (PROTOCOLO_CONGELADO if congelado is None else congelado):
        raise ModoBloqueado("modo real bloqueado: o protocolo da previsão de t+1 ainda não foi congelado no "
                            "docs/PROTOCOLO.md (o teste final t = 2024 → 2025 continua fechado)")
    from experimentos.previsao_t1 import dados as D

    pasta = Path(pasta or PASTA_SAIDA / "real")
    if pasta.exists():
        raise ModoBloqueado(f"{pasta} já existe: a execução é única (regra 10, seção D). Uma nova execução exige "
                            "a causa registrada no docs/DECISOES.md e as saídas antigas movidas, não apagadas")
    estado = estado_git()
    if exigir_git_limpo and not estado["limpa"]:
        raise ModoBloqueado("a árvore do git não está limpa (arquivo modificado ou não rastreado): o commit gravado "
                            "nas saídas tem de ser exatamente o código que rodou")
    caminho_dataset = Path(caminho_dataset or D.DATASET)
    cab = cabecalho(caminho_dataset, estado)
    if pares is None:
        d = D.ler_dataset(caminho_dataset)
        pares = D.montar_pares(d)
        pasta.mkdir(parents=True)
        C.gravar(pares, pasta / "pares.csv")
        C.gravar(D.fluxo(d), pasta / "fluxo_amostra.csv")
        C.gravar(D.colunas(), pasta / "colunas_pares.csv")
    C.validar_pares(pares)
    anos = pares["ano"].unique()

    # G.6: o controle negativo roda primeiro e pode parar tudo
    controle = rodar_embaralhado(pares, pasta / "controle_negativo", sementes=sementes_controle,
                                 algoritmos=algoritmos)
    res = {"controle_negativo": controle, "verificacao": controle["verificacao"], "avisos": [], "ok": controle["ok"]}
    if not controle["ok"]:
        res["avisos"].append("controle negativo REPROVADO: a execução parou antes de qualquer modelo com o desfecho "
                             "verdadeiro (G.6). Registrar a causa no docs/DECISOES.md antes de qualquer nova execução")
        carimbar(pasta, cab)
        return res

    rotulo = "Dados REAIS (escolas de Roraima), importâncias dos modelos"
    res["expansiva"] = _cadeia(pares, R.gerar_recortes(anos), pasta / "expansiva",
                               f"{rotulo}: janela expansiva", algoritmos)
    res["deslizante"] = _cadeia(pares, R.gerar_recortes_deslizantes(anos), pasta / "deslizante",
                                f"{rotulo}: janela deslizante (k = 1 a 5)", algoritmos)
    res["teste_final"] = _cadeia(pares, [R.recorte_teste_final(anos, liberado=True)], pasta / "teste_final",
                                 f"{rotulo}: teste final (t = 2024 → 2025)", algoritmos)
    carimbar(pasta, cab)
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--modo", choices=("sintetico", "embaralhado", "real"), required=True)
    ap.add_argument("--pares", type=Path, help="pares.csv real (modo embaralhado)")
    ap.add_argument("--saida", type=Path, default=None)
    ap.add_argument("--semente", type=int, default=0)
    a = ap.parse_args(argv)
    pasta = a.saida or PASTA_SAIDA / a.modo
    try:
        if a.modo == "sintetico":
            res = rodar_sintetico(pasta, semente=a.semente)
        elif a.modo == "embaralhado":
            if a.pares is None:
                ap.error("--pares é obrigatório no modo embaralhado")
            res = rodar_embaralhado(C.ler_pares(a.pares), pasta)
        else:
            res = rodar_real(pasta)
    except ModoBloqueado as e:
        print(f"BLOQUEADO: {e}")
        return 2
    for aviso in res["avisos"]:
        print(f"aviso: {aviso}")
    print(res["verificacao"].to_string(index=False))
    if "verificacao_rankings" in res:
        rk = res["verificacao_rankings"]
        print(f"\nrankings: {int(rk['ok'].sum())} de {len(rk)} redes × agregador com as plantadas no topo")
    print(f"\n{'OK' if res['ok'] else 'FALHOU'} — saídas em {pasta}")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
