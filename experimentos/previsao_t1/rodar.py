"""Roda a previsão de t+1 de ponta a ponta: recortes → modelos → importâncias → rede → rankings (issue #22, X0).

Três modos:

- `sintetico`: pares inventados pelo `sintetico.py` (#15), com as variáveis verdadeiras em `PLANTADAS`. Confere se
  as plantadas ficam no topo das importâncias (e dos rankings, quando o `redes.py` existir). É o teste do método.
- `embaralhado`: os pares reais (`--pares`, do `dados.py`, #17) com o desfecho de t+1 embaralhado dentro de cada
  ano × etapa. Não há o que prever: nenhum modelo pode superar a média do treino além da variação entre recortes e
  sementes. É o controle negativo. O `metricas.csv` tem todas as sementes de modelo; o `importancias.csv`, só a
  primeira, para seguir o contrato (uma linha por semente de permutação).
- `real`: **bloqueado** até o protocolo da previsão de t+1 ser congelado no `docs/PROTOCOLO.md`. Recusa rodar.

As etapas de rede e rankings (`redes.py`, #20; rankings, #21) rodam só se os módulos existirem; se ainda não
estiverem no main, o `rodar.py` avisa e segue.

Saídas em `experimentos/previsao_t1/saida/<modo>/` (fora do git): `pares.csv` (só no sintético), `metricas.csv`,
`importancias.csv`, `verificacao.csv` e, quando houver, os arquivos da rede e dos rankings. No sintético, a rede
sai com o gabarito das plantadas (`arestas.csv`) e as figuras em `figuras/` (#41).

O teste final (t = 2024 → 2025) fica trancado pelo `recortes.py` em todos os modos.

Uso:
    python -m experimentos.previsao_t1.rodar --modo sintetico
    python -m experimentos.previsao_t1.rodar --modo embaralhado --pares CAMINHO/pares.csv
"""
from __future__ import annotations

import argparse
import importlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from experimentos.previsao_t1 import importancias as I
from experimentos.previsao_t1 import modelos as M
from experimentos.previsao_t1 import recortes as R

PASTA_SAIDA = Path(__file__).resolve().parent / "saida"
# Só muda para True numa decisão registrada no DECISOES.md, quando o protocolo da previsão de t+1 for congelado.
PROTOCOLO_CONGELADO = False
SEMENTES_EMBARALHADO = (0, 1, 2)
# Erros-padrão acima dos quais um modelo "supera" a média do treino no modo embaralhado (ver verificar_embaralhado).
LIMIAR_EP = 3.0


class ModoBloqueado(RuntimeError):
    pass


def _modulo(nome: str):
    """O módulo experimentos.previsao_t1.<nome>, ou None se ele ainda não existir."""
    try:
        return importlib.import_module(f"experimentos.previsao_t1.{nome}")
    except ModuleNotFoundError as e:
        if e.name == f"experimentos.previsao_t1.{nome}":
            return None
        raise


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


def verificar_embaralhado(met: pd.DataFrame, base: pd.DataFrame) -> pd.DataFrame:
    """Algum modelo supera a média do treino além da variação? Para cada algoritmo × histórico, a diferença
    (média do treino − modelo) é tirada em cada recorte × etapa, já com a média das sementes (um modelo que não
    depende da semente, como a Ridge, não conta duas vezes). O modelo "supera" se a diferença média passa de
    `LIMIAR_EP` erros-padrão (desvio entre recortes × etapas / raiz do número deles), em MAE ou em RMSE. O limiar é 3,
    não 2, porque são vários testes de uma vez (algoritmos × histórico × MAE e RMSE): com 2, um falso alarme aparece
    por acaso em cerca de 1 de cada 6 rodadas."""
    m = (met[met["algoritmo"] != "persistencia"]
         .groupby(["algoritmo", "historico", "recorte", "etapa"], as_index=False)[["mae", "rmse"]].mean()
         .merge(base, on=["recorte", "etapa"]))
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


def _rede_e_rankings(imp: pd.DataFrame, pasta: Path, **opcoes) -> list[str]:
    """Chama o redes.py (#20) e os rankings (#21) se já existirem. Devolve os avisos. `opcoes` vão para o
    `redes.rodar` (no sintético: o gabarito das plantadas e as figuras da rede, #41)."""
    avisos = []
    redes = _modulo("redes")
    if redes is None:
        avisos.append("redes.py (#20) ainda não existe: rede e rankings pulados")
        return avisos
    if hasattr(redes, "rodar"):
        redes.rodar(imp, pasta, **opcoes)
    else:
        avisos.append("redes.py existe mas não tem rodar(imp, pasta): rede e rankings pulados")
    return avisos


def rodar_sintetico(pasta: Path, semente: int = 0, algoritmos=M.ALGORITMOS, gerador=None) -> dict:
    S = gerador or _modulo("sintetico")
    if S is None:
        raise ModoBloqueado("sintetico.py (#15, PR #24) ainda não está no main")
    pares = S.gerar_pares(semente)
    if M.PERSISTENCIA not in pares.columns:
        raise ModoBloqueado(f"o sintético não tem {M.PERSISTENCIA}: falta o ajuste pedido no PR #24")
    recortes = R.gerar_recortes(pares["ano"].unique())
    met, imp = I.rodar(pares, recortes, algoritmos=algoritmos, semente=semente)
    ver = verificar_plantadas(imp, S.PLANTADAS)
    pasta.mkdir(parents=True, exist_ok=True)
    M.gravar(pares, pasta / "pares.csv")
    M.gravar(met, pasta / "metricas.csv")
    M.gravar(imp, pasta / "importancias.csv")
    M.gravar(ver, pasta / "verificacao.csv")
    avisos = _rede_e_rankings(imp, pasta, plantadas=list(S.PLANTADAS), com_figuras=True,
                              rotulo="Dados SINTÉTICOS (sintetico.gerar_pares), importâncias dos modelos")
    return {"metricas": met, "importancias": imp, "verificacao": ver, "avisos": avisos,
            "ok": bool(ver["ok"].all())}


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
    for s in sementes:
        met, imp_s = I.rodar(emb, recortes, algoritmos=algoritmos, semente=s)
        partes_met.append(met)
        if imp is None:
            imp = imp_s     # importancias.csv segue o contrato (#15): só a primeira semente de modelo
    met = pd.concat(partes_met, ignore_index=True)
    ver = verificar_embaralhado(met, media_do_treino(emb, recortes))
    pasta.mkdir(parents=True, exist_ok=True)
    M.gravar(met, pasta / "metricas.csv")
    M.gravar(imp, pasta / "importancias.csv")
    M.gravar(ver, pasta / "verificacao.csv")
    return {"metricas": met, "importancias": imp, "verificacao": ver, "avisos": [], "ok": bool(ver["ok"].all())}


def rodar_real(*_, **__):
    if not PROTOCOLO_CONGELADO:
        raise ModoBloqueado("modo real bloqueado: o protocolo da previsão de t+1 ainda não foi congelado no "
                            "docs/PROTOCOLO.md (o teste final t = 2024 → 2025 continua fechado)")
    raise NotImplementedError("modo real ainda não implementado")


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
            res = rodar_embaralhado(M.ler_pares(a.pares), pasta)
        else:
            rodar_real()
    except ModoBloqueado as e:
        print(f"BLOQUEADO: {e}")
        return 2
    for aviso in res["avisos"]:
        print(f"aviso: {aviso}")
    print(res["verificacao"].to_string(index=False))
    print(f"\n{'OK' if res['ok'] else 'FALHOU'} — saídas em {pasta}")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
