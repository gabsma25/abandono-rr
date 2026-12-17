"""Erro das N primeiras variáveis da centralidade no real (H.5, issue #64). Exploratório; limite superior.

No real não há ranking verdadeiro: o ranking vira previsão. As N primeiras variáveis de cada fonte de ranking treinam
um avaliador (Ridge ou Random Forest, o pipeline e a semente do `modelos.py`), e o MAE e o RMSE são medidos contra o
abandono observado. O desenho e o critério estão na H.5 do `docs/PROTOCOLO.md`, escritos antes de rodar:

- janela deslizante k = 3; Y é o ano t da validação (pares de `ano` = Y, desfecho de Y + 1), Y = 2014 a 2023;
- o ranking que prevê Y vem do recorte `deslizante_k3_{Y−1}` do mesmo grupo etapa × histórico (folga 0: a rede já viu
  o abandono de Y, que não estaria publicado na hora da previsão, por isso o rótulo "limite superior");
- o treino é o do recorte `deslizante_k3_{Y}` da execução real (folga 1), e a avaliação usa as linhas do `metricas.csv`;
- fontes: `grau_posicao` (principal), `grau_ponderado` (extra) e a `importancia_truncada` de cada um dos 4 algoritmos;
- N ∈ {5, 10, 15}; empate desfeito pelo nome; se faltarem variáveis com valor > 0, completa-se em ordem alfabética
  entre as de valor 0 (`n_completadas`);
- referências: o avaliador com todas as variáveis (`todas`) e a persistência.

Lê só o que já existe em `saida/real/` (pares, redes, rankings) e `saida/real_resumo/rankings_posicao.csv`, nunca o
teste final, e grava em `saida/real_h5/`. Nada em `saida/real/` é regravado.

Uso:
    python -m experimentos.previsao_t1.topn_centralidade                       (tudo)
    python -m experimentos.previsao_t1.topn_centralidade --conferir AF 1 10 ridge
        (teste pequeno: um grupo, um N, um avaliador; confere a fonte "todas" contra o metricas.csv)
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
import sklearn

from experimentos.previsao_t1 import contrato as C
from experimentos.previsao_t1 import modelos as M
from experimentos.previsao_t1 import recortes as R

K = 3
ANOS_Y = tuple(range(2014, 2024))                       # H.5: 2013 sai (sem recorte anterior); 2024 é o teste final
NS = (5, 10, 15)
AVALIADORES = ("ridge", "random_forest")
SEMENTE = 0
INDIVIDUAIS = M.ALGORITMOS                              # ridge, random_forest, mlp_professor, mlp_64_32
PRINCIPAL = "grau_posicao"
EXTRA = "grau_ponderado"
FONTES = (PRINCIPAL, EXTRA, *INDIVIDUAIS)
TODAS, PERSISTENCIA = "todas", "persistencia"
REAL = M.SAIDA_PADRAO / "real"
RESUMO = M.SAIDA_PADRAO / "real_resumo"
SAIDA = M.SAIDA_PADRAO / "real_h5"
COLUNAS = ["etapa", "historico", "ano_previsto", "recorte_ranking", "fonte_ranking", "avaliador", "N", "mae", "rmse",
           "n_completadas"]
RAIZ = Path(__file__).resolve().parents[2]


# ------------------------------------------------------------------ leitura
def ler_pares(caminho: Path = REAL / "pares.csv") -> pd.DataFrame:
    """O pares.csv congelado: a linha `#` do topo é pulada, e o contrato aplica os tipos e valida."""
    p = pd.read_csv(caminho, comment="#", dtype={"co_entidade": "string", "etapa": "string"}, encoding="utf-8")
    p = C.aplicar_tipos(p)
    C.validar_pares(p)
    return p


def _ler(caminho: Path) -> pd.DataFrame:
    return pd.read_csv(caminho, comment="#", dtype={"recorte": "string", "etapa": "string", "variavel": "string",
                                                    "algoritmo": "string", "agregador": "string"}, encoding="utf-8")


def ler_valores(real: Path = REAL, resumo: Path = RESUMO) -> pd.DataFrame:
    """Uma tabela longa: recorte × etapa × histórico × fonte × variável × valor, só dos recortes k = 3."""
    prefixo = f"deslizante_k{K}_"
    redes = _ler(real / "deslizante" / "redes.csv")
    redes = redes[redes["recorte"].str.startswith(prefixo)]
    ind = redes.rename(columns={"algoritmo": "fonte", "importancia_truncada": "valor"})
    rk = _ler(real / "deslizante" / "rankings.csv")
    pos = _ler(resumo / "rankings_posicao.csv")
    ag = pd.concat([rk[rk["agregador"] == EXTRA], pos[pos["agregador"] == PRINCIPAL]], ignore_index=True)
    ag = ag[ag["recorte"].str.startswith(prefixo)].rename(columns={"agregador": "fonte"})
    cols = ["recorte", "etapa", "historico", "fonte", "variavel", "valor"]
    v = pd.concat([ind[cols], ag[cols]], ignore_index=True)
    if v.duplicated(cols[:-1]).any():
        raise ValueError("ranking com variável repetida")
    return v


# ------------------------------------------------------------------ escolha do top-N
def top_n(valores: pd.Series, n: int) -> tuple[list[str], int]:
    """As n primeiras variáveis (índice = nome): valor decrescente, empate pelo nome em ordem alfabética. As de valor
    > 0 vêm primeiro; se faltarem, completa-se em ordem alfabética entre as de valor 0. Devolve (variáveis, quantas
    foram completadas)."""
    if n > len(valores):
        raise ValueError(f"N = {n} maior que o número de variáveis ({len(valores)})")
    if valores.isna().any() or (valores < 0).any():
        raise ValueError("ranking com valor ausente ou negativo")
    d = pd.DataFrame({"variavel": valores.index.astype(str), "valor": valores.to_numpy(float)})
    d = d.sort_values(["valor", "variavel"], ascending=[False, True], kind="mergesort").head(n)
    return list(d["variavel"]), int((d["valor"] <= 0).sum())


def recorte_do_ranking(ano_previsto: int) -> str:
    """Folga 0 (H.5): o ranking que prevê Y vem do recorte validado em Y − 1."""
    return f"deslizante_k{K}_{ano_previsto - 1}"


# ------------------------------------------------------------------ ajuste
def ajustar_prever(treino: pd.DataFrame, comum: pd.DataFrame, cols: list[str], avaliador: str) -> np.ndarray:
    """O pipeline do `modelos.py` (imputação, padronização e codificação ajustadas só no treino) com as colunas dadas."""
    X = M._X(treino, cols)
    pipe = M.pipeline(avaliador, X, SEMENTE)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pipe.fit(X, treino[M.ALVO].to_numpy(dtype=float))
    return M.prever(pipe, M._X(comum, cols))


def recortes_k3(pares: pd.DataFrame) -> dict[int, R.Recorte]:
    """Os recortes k = 3 da execução real (folga 1, `gerar_recortes_deslizantes` com os padrões), por ano de validação."""
    return {r.ano_validacao: r for r in R.gerar_recortes_deslizantes(pares["ano"].unique()) if r.id.startswith(
        f"deslizante_k{K}_")}


def rodar(pares: pd.DataFrame, valores: pd.DataFrame, anos=ANOS_Y, etapas=("AF", "EM"), historicos=(1, 0), ns=NS,
          avaliadores=AVALIADORES, fontes=FONTES, log=print) -> pd.DataFrame:
    recs = recortes_k3(pares)
    linhas = []
    for y in anos:
        if y >= R.ANO_T_TESTE_FINAL:
            raise R.RecorteInvalido("o teste final não entra na H.5")
        rid = recorte_do_ranking(y)
        for etapa in etapas:
            treino, val = R.dividir(pares, recs[y], etapa=etapa)
            comum = M.linhas_comuns(val)
            yv = comum[M.ALVO].to_numpy(dtype=float)
            pers = comum[M.PERSISTENCIA].to_numpy(dtype=float)
            base = {"etapa": etapa, "ano_previsto": y}
            for h in historicos:
                linhas.append({**base, "historico": h, "recorte_ranking": pd.NA, "fonte_ranking": PERSISTENCIA,
                               "avaliador": pd.NA, "N": pd.NA, "mae": M.mae(yv, pers), "rmse": M.rmse(yv, pers),
                               "n_completadas": pd.NA})
            for h in historicos:
                todas = M.preditores(pares, bool(h))
                vr = valores[(valores["recorte"] == rid) & (valores["etapa"] == etapa) & (valores["historico"] == h)]
                for av in avaliadores:
                    p = ajustar_prever(treino, comum, todas, av)
                    linhas.append({**base, "historico": h, "recorte_ranking": pd.NA, "fonte_ranking": TODAS,
                                   "avaliador": av, "N": pd.NA, "mae": M.mae(yv, p), "rmse": M.rmse(yv, p),
                                   "n_completadas": pd.NA})
                    for fonte in fontes:
                        s = vr[vr["fonte"] == fonte].set_index("variavel")["valor"]
                        if set(s.index) != set(todas):
                            raise ValueError(f"{rid} {etapa} h={h} {fonte}: as variáveis do ranking não são as do "
                                             "modelo")
                        for n in ns:
                            escolhidas, comp = top_n(s, n)
                            cols = [c for c in todas if c in escolhidas]          # a ordem das colunas do pares.csv
                            p = ajustar_prever(treino, comum, cols, av)
                            linhas.append({**base, "historico": h, "recorte_ranking": rid, "fonte_ranking": fonte,
                                           "avaliador": av, "N": n, "mae": M.mae(yv, p), "rmse": M.rmse(yv, p),
                                           "n_completadas": comp})
            log(f"  Y = {y} {etapa}")
    out = pd.DataFrame(linhas, columns=COLUNAS)
    for c in ("historico", "N", "n_completadas"):
        out[c] = out[c].astype("Int64")
    return out


# ------------------------------------------------------------------ conferência e gravação
def conferir_todas(erros: pd.DataFrame, metricas: pd.DataFrame, tol: float = 1e-9) -> pd.DataFrame:
    """A fonte "todas" contra o MAE do `metricas.csv` real nos mesmos recortes k = 3. Devolve a tabela comparada e
    levanta erro se alguma linha divergir."""
    t = erros[erros["fonte_ranking"] == TODAS].copy()
    t["recorte"] = [f"deslizante_k{K}_{y}" for y in t["ano_previsto"]]
    m = metricas.rename(columns={"algoritmo": "avaliador", "mae": "mae_metricas"})
    c = t.merge(m[["recorte", "etapa", "historico", "avaliador", "mae_metricas"]],
                on=["recorte", "etapa", "historico", "avaliador"], how="left", validate="one_to_one")
    c["diferenca"] = (c["mae"] - c["mae_metricas"]).abs()
    if c["mae_metricas"].isna().any() or (c["diferenca"] > tol).any():
        raise ValueError("a fonte 'todas' não reproduz o metricas.csv:\n" + c.to_string())
    return c


def cabecalho(pares_csv: Path = REAL / "pares.csv") -> str:
    def git(*a):
        return subprocess.run(["git", *a], capture_output=True, text=True, cwd=RAIZ, check=True).stdout.strip()
    sha = hashlib.sha256(Path(pares_csv).read_bytes()).hexdigest()
    return (f"# commit={git('rev-parse', 'HEAD')} pares_sha256={sha} numpy={np.__version__} pandas={pd.__version__} "
            f"scikit-learn={sklearn.__version__} python={sys.version.split()[0]} gerado={date.today().isoformat()} "
            "H.5 exploratório, limite superior (folga 0)")


def gravar(erros: pd.DataFrame, caminho: Path, cab: str) -> Path:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    if REAL.resolve() in caminho.resolve().parents:
        raise ValueError("a H.5 nunca grava em saida/real/")
    caminho.write_text(cab + "\n" + erros.to_csv(index=False, lineterminator="\n"), encoding="utf-8", newline="\n")
    return caminho


# ------------------------------------------------------------------ resumo e veredito (H.5)
GRUPO = ["etapa", "historico", "avaliador", "N"]
MINIMO_PLACAR = 0.6                                     # H.5: os 60%, como na H.3
VEREDITOS = ("ERRA MENOS", "EM PARTE", "NÃO ERRA MENOS")


def resumo(erros: pd.DataFrame) -> pd.DataFrame:
    """MAE e RMSE médios entre os anos, por grupo × fonte, e quantas vezes o top-N foi completado com zeros. As
    referências (`todas`, `persistencia`) não dependem de N e aparecem com N vazio."""
    e = erros.copy()
    e["completado"] = (e["n_completadas"].fillna(0) > 0).astype("int64")
    r = (e.groupby(["etapa", "historico", "fonte_ranking", "avaliador", "N"], dropna=False, as_index=False)
         .agg(n_anos=("ano_previsto", "nunique"), mae_medio=("mae", "mean"), rmse_medio=("rmse", "mean"),
              n_rankings_completados=("completado", "sum"), n_completadas_total=("n_completadas", "sum")))
    return r.sort_values(["etapa", "historico", "avaliador", "N", "mae_medio"], na_position="first",
                         ignore_index=True)


def comparacao(erros: pd.DataFrame, fontes=(PRINCIPAL, EXTRA), individuais=INDIVIDUAIS) -> pd.DataFrame:
    """Cada fonte de centralidade contra cada fonte individual, no mesmo grupo e nos mesmos anos (H.5)."""
    e = erros[erros["N"].notna()]
    chave = [*GRUPO, "ano_previsto"]
    linhas = []
    for f in fontes:
        a = e[e["fonte_ranking"] == f][[*chave, "mae", "rmse"]]
        for i in individuais:
            b = e[e["fonte_ranking"] == i][[*chave, "mae", "rmse"]]
            j = a.merge(b, on=chave, how="inner", suffixes=("_f", "_i"), validate="one_to_one")
            for g, d in j.groupby(GRUPO):
                placar = lambda x, y: float(((x < y) + 0.5 * (x == y)).mean())
                linhas.append({**dict(zip(GRUPO, g)), "fonte": f, "individual": i, "n_anos": len(d),
                               "mae_fonte": d["mae_f"].mean(), "mae_individual": d["mae_i"].mean(),
                               "placar_mae": placar(d["mae_f"], d["mae_i"]),
                               "empates_mae": float((d["mae_f"] == d["mae_i"]).mean()),
                               "rmse_fonte": d["rmse_f"].mean(), "rmse_individual": d["rmse_i"].mean(),
                               "placar_rmse": placar(d["rmse_f"], d["rmse_i"])})
    c = pd.DataFrame(linhas)
    c["vence"] = ((c["mae_fonte"] < c["mae_individual"]) & (c["placar_mae"] >= MINIMO_PLACAR)).astype("int64")
    return c


def veredito(comp: pd.DataFrame) -> pd.DataFrame:
    """ERRA MENOS se vence as quatro fontes individuais; EM PARTE se vence de uma a três; NÃO ERRA MENOS se nenhuma."""
    v = (comp.groupby([*GRUPO, "fonte"], as_index=False)
         .agg(n_individuais=("individual", "nunique"), n_vencidos=("vence", "sum")))
    v["veredito"] = np.where(v["n_vencidos"] == v["n_individuais"], VEREDITOS[0],
                             np.where(v["n_vencidos"] > 0, VEREDITOS[1], VEREDITOS[2]))
    v["principal"] = (v["fonte"] == PRINCIPAL).astype("int64")
    return v


def placar(ver: pd.DataFrame) -> pd.DataFrame:
    """Quantos grupos (avaliador × N × etapa × histórico) cada fonte de centralidade tem em cada veredito."""
    p = (ver.groupby(["fonte", "veredito"]).size().unstack(fill_value=0)
         .reindex(columns=list(VEREDITOS), fill_value=0).reset_index())
    p.columns.name = None
    p.insert(1, "n_grupos", p[list(VEREDITOS)].sum(axis=1))
    return p.rename(columns={"ERRA MENOS": "erra_menos", "EM PARTE": "em_parte", "NÃO ERRA MENOS": "nao_erra_menos"})


def gravar_resumo(pasta: Path = SAIDA) -> dict[str, Path]:
    linha_cab = (pasta / "topn_erros.csv").read_text(encoding="utf-8").splitlines()[0]
    erros = pd.read_csv(pasta / "topn_erros.csv", comment="#", dtype={"etapa": "string"})
    comp = comparacao(erros)
    ver = veredito(comp)
    saidas = {}
    for nome, df in (("topn_resumo", resumo(erros)), ("topn_comparacao", comp), ("topn_veredito", ver),
                     ("topn_placar", placar(ver))):
        saidas[nome] = gravar(df, pasta / f"{nome}.csv", linha_cab)
    return saidas


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--conferir", nargs=4, metavar=("ETAPA", "HISTORICO", "N", "AVALIADOR"))
    ap.add_argument("--resumo", action="store_true", help="só refaz o resumo e o veredito a partir do topn_erros.csv")
    ap.add_argument("--saida", type=Path, default=SAIDA)
    a = ap.parse_args(argv)
    if a.resumo:
        for p in gravar_resumo(a.saida).values():
            print(f">>> {p}")
        return 0
    pares, valores = ler_pares(), ler_valores()
    metricas = _ler(REAL / "deslizante" / "metricas.csv")
    if a.conferir:
        etapa, h, n, av = a.conferir
        e = rodar(pares, valores, etapas=(etapa,), historicos=(int(h),), ns=(int(n),), avaliadores=(av,))
        c = conferir_todas(e, metricas)
        print(c[["ano_previsto", "etapa", "historico", "avaliador", "mae", "mae_metricas", "diferenca"]].to_string(
            index=False))
        print(f"OK: 'todas' reproduz o metricas.csv (maior diferença {c['diferenca'].max():.2e})")
        return 0
    e = rodar(pares, valores)
    conferir_todas(e, metricas)
    print(f">>> {gravar(e, a.saida / 'topn_erros.csv', cabecalho())}  ({len(e)} linhas)")
    for p in gravar_resumo(a.saida).values():
        print(f">>> {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
