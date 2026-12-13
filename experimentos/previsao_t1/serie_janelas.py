"""Série de janelas deslizantes da previsão de t+1 no sintético: treina com k anos e prevê o seguinte (issue #40, B4).

Pergunta: no sintético, onde as variáveis verdadeiras são conhecidas (`sintetico.PLANTADAS`), o MAE muda com o
tamanho da janela de treino? As plantadas continuam no topo do grau ponderado em toda janela?

Desenho (decisões do Gustavo, `docs/DECISOES.md`, 2026-12-10, registradas antes de rodar):
- recortes de `recortes.gerar_recortes_deslizantes`: k = 1 a 5 anos, `folga=0` (treino com `ano_alvo` <= t_v), os
  mesmos t_v para todo k (só os em que a janela do maior k cabe), teste final trancado. **Ressalva:** com `folga=0` o
  treino usa um desfecho que ainda não estaria publicado na hora da previsão; a série não é a previsão de verdade;
- os 4 algoritmos do `modelos.py` × com e sem histórico × AF e EM × 3 sementes de modelo (0, 1, 2), cada modelo
  avaliado e permutado numa passada pelo `importancias.rodar`;
- como no modo embaralhado do `rodar.py`, o `importancias.csv` (formato do contrato) tem só a semente de modelo 0;
  as sementes 1 e 2 entram só nas métricas;
- só o sintético `sintetico.gerar_pares(0)`. Nenhum dado real é lido.

Saídas em `experimentos/previsao_t1/saida/sintetico/serie_janelas/` (fora do git, separadas da rede principal):
- `serie_janelas.csv`: uma linha por k × t_v × etapa × algoritmo × histórico × semente, com MAE, RMSE, R², MAE da
  persistência e `supera_persistencia`;
- `importancias.csv`, `redes.csv`, `rankings.csv`: os do `importancias.py`, `redes.py` e `rankings.py`, só com os
  recortes deslizantes;
- `plantadas_por_janela.csv`: a posição de cada plantada no grau ponderado de cada rede (k × t_v × etapa ×
  histórico) e se as plantadas presentes ocupam as primeiras posições;
- `resumo_plantadas.csv`: por k × etapa × histórico, em quantas redes as plantadas ficaram no topo;
- `resumo_mae.csv` e `mae_por_janela.png`: MAE médio (entre t_v e sementes) por k, um painel por algoritmo, AF e EM
  separados, com a persistência como referência.

Uso:
    python -m experimentos.previsao_t1.serie_janelas                    # rodada completa (dezenas de minutos)
    python -m experimentos.previsao_t1.serie_janelas --saida PASTA --ks 1 2 --sementes 0 --algoritmos ridge
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import pandas as pd

from experimentos.previsao_t1 import importancias as I
from experimentos.previsao_t1 import modelos as M
from experimentos.previsao_t1 import rankings as RK
from experimentos.previsao_t1 import recortes as R
from experimentos.previsao_t1 import redes as RD
from experimentos.previsao_t1 import sintetico as S

PASTA_SAIDA = M.SAIDA_PADRAO / "sintetico" / "serie_janelas"
SEMENTES_MODELO = (0, 1, 2)
SEMENTE_PARES = 0
COLUNAS_SERIE = ["k", "ano_validacao", "recorte", "etapa", "algoritmo", "historico", "semente", "n_treino",
                 "n_validacao", "n_preditores", "mae", "rmse", "r2", "mae_persistencia", "supera_persistencia"]
COLUNAS_PLANTADAS = ["k", "ano_validacao", "recorte", "etapa", "historico", "variavel", "grau_ponderado", "posicao",
                     "n_plantadas_na_rede", "plantadas_no_topo"]

# Cores (paleta validada: categóricas 1 e 2; tinta e grade neutras).
COR_HIST = {1: "#257de0", 0: "#f47230"}
ROTULO_HIST = {1: "com histórico", 0: "sem histórico"}
TINTA, TINTA_2, GRADE, EIXO = "#191919", "#666666", "#e7e7e7", "#c2c2c2"


def _k(recorte_id: str) -> int:
    return int(recorte_id.split("_")[1][1:])            # "deslizante_k3_2016" -> 3


def rodar_serie(pares: pd.DataFrame, ks=R.KS_PADRAO, sementes=SEMENTES_MODELO, algoritmos=M.ALGORITMOS,
                log=print) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(serie, importancias): as métricas de todas as sementes e as importâncias da primeira semente de modelo."""
    recortes = R.gerar_recortes_deslizantes(pares["ano"].unique(), ks=ks)
    if not recortes:
        raise ValueError("nenhum recorte deslizante com esses anos e esses k")
    partes_met, partes_imp, t0 = [], [], time.time()
    for i, s in enumerate(sementes):
        for j, r in enumerate(recortes, 1):
            if i == 0:                                  # primeira semente: métricas + permutação numa passada
                met, imp = I.rodar(pares, [r], algoritmos=algoritmos, semente=s)
                partes_imp.append(imp)
            else:                                       # demais sementes: só as métricas
                met = M.avaliar(pares, [r], algoritmos=algoritmos, semente=s)
            partes_met.append(met)
            log(f"  semente {s}  {j:>3}/{len(recortes)}  {r.id:<22} {time.time() - t0:7.0f} s")
    met = pd.concat(partes_met, ignore_index=True)
    serie = met[met["algoritmo"] != "persistencia"].copy()
    serie["k"] = serie["recorte"].map(_k).astype("int64")
    serie = serie.sort_values(["k", "ano_validacao", "etapa", "algoritmo", "historico", "semente"],
                              ascending=[True, True, True, True, False, True])
    imp = pd.concat(partes_imp, ignore_index=True)
    return serie[COLUNAS_SERIE].reset_index(drop=True), imp


def plantadas_por_janela(rankings: pd.DataFrame, plantadas=tuple(S.PLANTADAS)) -> pd.DataFrame:
    """A posição de cada plantada no grau ponderado de cada rede e se as presentes ocupam o topo."""
    g = rankings[rankings["agregador"] == "grau_ponderado"].copy()
    g["k"] = g["recorte"].map(_k).astype("int64")
    linhas = []
    for (rec, etapa, hist), rede in g.groupby(["recorte", "etapa", "historico"]):
        presentes = rede[rede["variavel"].isin(plantadas)]
        n = len(presentes)
        no_topo = int((presentes["posicao"] <= n).all() and (rede["posicao"] <= n).sum() == n)
        for _, v in presentes.iterrows():
            linhas.append({"k": v["k"], "ano_validacao": v["ano_validacao"], "recorte": rec, "etapa": etapa,
                           "historico": hist, "variavel": v["variavel"], "grau_ponderado": v["valor"],
                           "posicao": v["posicao"], "n_plantadas_na_rede": n, "plantadas_no_topo": no_topo})
    out = pd.DataFrame(linhas, columns=COLUNAS_PLANTADAS)
    return out.sort_values(["k", "ano_validacao", "etapa", "historico", "posicao"],
                           ascending=[True, True, True, False, True]).reset_index(drop=True)


def resumo_plantadas(pl: pd.DataFrame) -> pd.DataFrame:
    redes = pl.drop_duplicates(["recorte", "etapa", "historico"])
    r = (redes.groupby(["k", "etapa", "historico"], as_index=False)
         .agg(n_redes=("plantadas_no_topo", "size"), redes_com_plantadas_no_topo=("plantadas_no_topo", "sum")))
    r["fracao_no_topo"] = r["redes_com_plantadas_no_topo"] / r["n_redes"]
    pior = pl.groupby(["k", "etapa", "historico"], as_index=False)["posicao"].max().rename(
        columns={"posicao": "pior_posicao_de_plantada"})
    return r.merge(pior, on=["k", "etapa", "historico"], how="left", validate="one_to_one")


def resumo_mae(serie: pd.DataFrame) -> pd.DataFrame:
    """MAE médio por k × etapa × algoritmo × histórico (média entre t_v e sementes), com a persistência ao lado."""
    return (serie.groupby(["k", "etapa", "algoritmo", "historico"], as_index=False)
            .agg(n=("mae", "size"), mae_medio=("mae", "mean"), mae_dp=("mae", "std"),
                 mae_persistencia_medio=("mae_persistencia", "mean"),
                 fracao_supera_persistencia=("supera_persistencia", "mean")))


def grafico(res: pd.DataFrame, caminho: Path) -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    algoritmos = [a for a in M.ALGORITMOS if a in set(res["algoritmo"])]
    etapas = sorted(res["etapa"].unique())
    ks = sorted(res["k"].unique())
    fig, eixos = plt.subplots(len(etapas), len(algoritmos), figsize=(3.2 * len(algoritmos) + 0.6, 3.0 * len(etapas) + 1.2),
                              sharex=True, sharey="row", squeeze=False)
    for i, etapa in enumerate(etapas):
        re = res[res["etapa"] == etapa]
        pers = re.groupby("k")["mae_persistencia_medio"].mean()
        for j, alg in enumerate(algoritmos):
            ax = eixos[i][j]
            ax.plot(pers.index, pers.values, color=TINTA_2, lw=1.5, ls=(0, (4, 3)), zorder=1)
            for hist in (1, 0):
                d = re[(re["algoritmo"] == alg) & (re["historico"] == hist)].sort_values("k")
                ax.plot(d["k"], d["mae_medio"], color=COR_HIST[hist], lw=2, marker="o", ms=5,
                        markeredgecolor="white", markeredgewidth=1.2, zorder=3, label=ROTULO_HIST[hist])
            ax.set_title(f"{alg} · {etapa}", fontsize=10, color=TINTA, loc="left")
            ax.set_xticks(ks)
            ax.grid(axis="y", color=GRADE, lw=0.8)
            ax.set_axisbelow(True)
            for lado in ("top", "right"):
                ax.spines[lado].set_visible(False)
            for lado in ("left", "bottom"):
                ax.spines[lado].set_color(EIXO)
            ax.tick_params(colors=TINTA_2, labelsize=8)
            if j == 0:
                ax.set_ylabel("MAE médio (p.p.)", color=TINTA_2, fontsize=9)
            if i == len(etapas) - 1:
                ax.set_xlabel("k (anos de treino)", color=TINTA_2, fontsize=9)
    alças, rótulos = eixos[0][0].get_legend_handles_labels()
    alças.append(plt.Line2D([], [], color=TINTA_2, lw=1.5, ls=(0, (4, 3))))
    rótulos.append("persistência (abandono de t−1)")
    fig.suptitle("MAE na validação por tamanho da janela de treino, por algoritmo e etapa", x=0.01, ha="left",
                 fontsize=12, color=TINTA, y=0.99)
    fig.legend(alças, rótulos, loc="upper left", ncol=3, frameon=False, fontsize=9, labelcolor=TINTA_2,
               bbox_to_anchor=(0.005, 0.955))
    fig.text(0.01, 0.005, "Dados SINTÉTICOS (sintetico.gerar_pares(0)). Janela deslizante com folga = 0: o treino usa "
             "um desfecho que ainda não estaria publicado na hora da previsão. Média entre anos de validação e "
             "sementes; fonte: resumo_mae.csv.", fontsize=7.5, color=TINTA_2, ha="left", va="bottom", wrap=True)
    fig.tight_layout(rect=(0, 0.04, 1, 0.9))
    caminho.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(caminho, dpi=150, facecolor="white")
    plt.close(fig)
    return caminho


def rodar(pasta: Path = PASTA_SAIDA, ks=R.KS_PADRAO, sementes=SEMENTES_MODELO, algoritmos=M.ALGORITMOS,
          pares: pd.DataFrame | None = None, log=print) -> dict:
    pares = S.gerar_pares(SEMENTE_PARES) if pares is None else pares
    pasta = Path(pasta)
    serie, imp = rodar_serie(pares, ks, sementes, algoritmos, log=log)
    pasta.mkdir(parents=True, exist_ok=True)
    M.gravar(serie, pasta / "serie_janelas.csv")
    M.gravar(imp, pasta / "importancias.csv")
    RD.rodar(imp, pasta)                                # grava redes.csv e rankings.csv
    rankings = pd.read_csv(pasta / "rankings.csv", dtype={"recorte": "string", "etapa": "string",
                                                         "variavel": "string", "agregador": "string"})
    pl = plantadas_por_janela(rankings)
    rp = resumo_plantadas(pl)
    rm = resumo_mae(serie)
    M.gravar(pl, pasta / "plantadas_por_janela.csv")
    M.gravar(rp, pasta / "resumo_plantadas.csv")
    M.gravar(rm, pasta / "resumo_mae.csv")
    grafico(rm, pasta / "mae_por_janela.png")
    return {"serie": serie, "importancias": imp, "plantadas": pl, "resumo_plantadas": rp, "resumo_mae": rm}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--saida", type=Path, default=PASTA_SAIDA)
    ap.add_argument("--ks", type=int, nargs="+", default=list(R.KS_PADRAO))
    ap.add_argument("--sementes", type=int, nargs="+", default=list(SEMENTES_MODELO))
    ap.add_argument("--algoritmos", nargs="+", default=list(M.ALGORITMOS), choices=M.ALGORITMOS)
    a = ap.parse_args(argv)
    t0 = time.time()
    res = rodar(a.saida, a.ks, a.sementes, a.algoritmos, log=lambda m: print(m, flush=True))
    print(res["resumo_plantadas"].to_string(index=False))
    print(f"\n>>> saídas em {a.saida}  ({len(res['serie'])} linhas na série, {time.time() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
