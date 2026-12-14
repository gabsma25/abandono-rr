"""Diagnóstico do Random Forest na previsão de t+1, só no sintético (issue #39, B3).

**Sintoma (Gustavo).** No gráfico do top 20% por grau ponderado (AF, com histórico), o Random Forest dá quase todo o
seu peso à 1ª variável (o abandono do ano anterior) e quase nada às seguintes; as outras três metodologias espalham.

**Hipóteses**, testadas só no sintético (`sintetico.gerar_pares(0)`), onde a verdade é conhecida
(`sintetico.PLANTADAS`):

1. `max_features=1.0` (padrão do `RandomForestRegressor`): toda divisão pode escolher qualquer coluna, então as
   árvores começam pela mais forte e as outras quase não entram. Compara-se 1.0 com 1/3. O parâmetro é
   trocado com `pipe.set_params(m__max_features=...)`; o `modelos.py` **não muda**. O `max_features` vale para as
   colunas que o RF vê depois do pré-processamento (imputação com indicador de ausência e one-hot), cujo número sai
   em `n_colunas_modelo`. O `"sqrt"` não entra: com as 9 ou 10 colunas do sintético, `int(n/3)` e `int(sqrt(n))`
   dão as mesmas 3 colunas por divisão, e a variante repetiria a de 1/3 (conferido numa rodada curta).
2. Corte em zero + normalização dentro do algoritmo (`redes.py`): o `pesos.csv` guarda o ΔMAE médio antes do corte
   (`importancia_media`), o truncado e o peso, para separar o que vem do modelo do que vem da conta da rede.
3. Sobreajuste: MAE no treino × na validação, RF × Ridge (`metricas.csv`).
4. Gerador linear: o desfecho sintético é uma fórmula linear, o que favorece a Ridge por construção. Não se testa
   aqui; fica registrado para a B1 (#37).
5. Correlação entre plantadas: no gerador, escola rural tem infraestrutura mais baixa. A correlação entre os
   preditores (sem o desfecho) sai em `correlacoes_preditores.csv`.

**Desenho.** Recortes expansivos do `recortes.py` (os padrões do main), AF e EM, com e sem histórico, 3 sementes de
modelo (0, 1, 2) e as sementes de permutação do `importancias.py`. Entram também Ridge e as duas MLPs, sem mudança,
para montar a rede 4 × 7 com cada variante do RF no lugar do RF padrão e ver a posição das plantadas no grau
ponderado. O peso de cada variável é a conta do `redes.py` (média das sementes de permutação, corte em zero, divisão
pela soma do algoritmo), feita separadamente para cada semente de modelo.

**O que este módulo não faz.** Não escolhe a configuração do RF. Trocar o `max_features` é decisão do Gustavo e do
grupo e, se acontecer, vai para o `docs/PROTOCOLO.md` antes de qualquer rodada real, justificada pelo método, nunca
por um resultado com dados reais (regras 7 e 10). Nenhum dado real é lido.

Saídas em `experimentos/previsao_t1/saida/sintetico/diagnostico_rf/` (fora do git): `metricas.csv`, `pesos.csv`,
`posicoes_plantadas.csv`, `resumo_metricas.csv`, `resumo_pesos.csv`, `resumo_grau.csv`,
`correlacoes_preditores.csv` e `pesos_rf.png`.

Uso:
    python -m experimentos.previsao_t1.diagnostico_rf
    python -m experimentos.previsao_t1.diagnostico_rf --saida PASTA --sementes 0 --recortes 2
"""
from __future__ import annotations

import argparse
import sys
import time
import warnings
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

PASTA_SAIDA = M.SAIDA_PADRAO / "sintetico" / "diagnostico_rf"
SEMENTES_MODELO = (0, 1, 2)
SEMENTE_PARES = 0
# (nome na saída, algoritmo do modelos.py, max_features ou None para não mexer)
CONFIGS = (
    ("ridge", "ridge", None),
    ("mlp_professor", "mlp_professor", None),
    ("mlp_64_32", "mlp_64_32", None),
    ("random_forest", "random_forest", 1.0),                 # o padrão do modelos.py (padrão do sklearn)
    ("random_forest_mf_terco", "random_forest", 1 / 3),
)
VARIANTES_RF = tuple(c[0] for c in CONFIGS if c[1] == "random_forest")
OUTROS = tuple(c[0] for c in CONFIGS if c[1] != "random_forest")
COLUNAS_METRICAS = ["config", "algoritmo", "max_features", "historico", "recorte", "ano_validacao", "etapa", "semente",
                    "n_treino", "n_validacao", "n_colunas_modelo", "mae_treino", "mae_validacao", "mae_persistencia",
                    "supera_persistencia"]

COR_CONFIG = {"ridge": "#257de0", "random_forest": "#f47230", "random_forest_mf_terco": "#00b894"}
ROTULO_CONFIG = {"ridge": "Ridge", "random_forest": "RF, max_features = 1.0 (atual)",
                 "random_forest_mf_terco": "RF, max_features = 1/3"}
TINTA, TINTA_2, GRADE, EIXO = "#191919", "#666666", "#e7e7e7", "#c2c2c2"


def _ajustar(treino, cols, algoritmo, max_features, semente):
    X = M._X(treino, cols)
    pipe = M.pipeline(algoritmo, X, semente)
    if max_features is not None:
        pipe.set_params(m__max_features=max_features)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pipe.fit(X, treino[M.ALVO].to_numpy(dtype=float))
    return pipe


def _prever(pipe, X):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return pipe.predict(X)


def rodar_modelos(pares, recortes, sementes=SEMENTES_MODELO, configs=CONFIGS, log=print):
    """(metricas, importancias): uma linha por modelo, e o ΔMAE por semente de permutação com `semente_modelo`."""
    etapas = sorted(pares["etapa"].dropna().unique())
    met, imps, t0, n, total = [], [], time.time(), 0, len(sementes) * len(recortes)
    for s in sementes:
        for r in recortes:
            n += 1
            for etapa in etapas:
                treino, validacao = R.dividir(pares, r, etapa=etapa)
                comum = M.linhas_comuns(validacao)
                if treino.empty or comum.empty:
                    continue
                y_tr = treino[M.ALVO].to_numpy(float)
                y_v, pers = comum[M.ALVO].to_numpy(float), comum[M.PERSISTENCIA].to_numpy(float)
                mae_p = M.mae(y_v, pers)
                for hist in (1, 0):
                    cols = M.preditores(treino, bool(hist))
                    X_tr, X_v = M._X(treino, cols), M._X(comum, cols)
                    for nome, alg, mf in configs:
                        pipe = _ajustar(treino, cols, alg, mf, s)
                        mae_v = M.mae(y_v, _prever(pipe, X_v))
                        supera = int(mae_v < mae_p)
                        met.append({"config": nome, "algoritmo": alg, "max_features": "" if mf is None else str(mf),
                                    "historico": hist, "recorte": r.id, "ano_validacao": r.ano_validacao,
                                    "etapa": etapa, "semente": s, "n_treino": len(treino), "n_validacao": len(y_v),
                                    "n_colunas_modelo": int(pipe.named_steps["m"].n_features_in_),
                                    "mae_treino": M.mae(y_tr, _prever(pipe, X_tr)), "mae_validacao": mae_v,
                                    "mae_persistencia": mae_p, "supera_persistencia": supera})
                        imp = I.permutacao(pipe, X_v, y_v)
                        imp = imp.assign(algoritmo=nome, historico=hist, recorte=r.id, ano_validacao=r.ano_validacao,
                                         etapa=etapa, supera_persistencia=supera, semente_modelo=s)
                        imps.append(imp)
            log(f"  semente {s}  {n:>3}/{total}  {r.id:<16} {time.time() - t0:7.0f} s")
    imp = pd.concat(imps, ignore_index=True)
    for c in ("algoritmo", "recorte", "etapa", "variavel"):
        imp[c] = imp[c].astype("string")
    for c in ("historico", "ano_validacao", "semente", "supera_persistencia", "semente_modelo"):
        imp[c] = imp[c].astype("int64")
    imp["importancia"] = imp["importancia"].astype("float64")
    return pd.DataFrame(met, columns=COLUNAS_METRICAS), imp


def pesos(imp: pd.DataFrame) -> pd.DataFrame:
    """A conta do `redes.py`, feita para cada semente de modelo. Uma linha por config × rede × variável × semente."""
    partes = []
    for s, g in imp.groupby("semente_modelo"):
        partes.append(RD.montar_redes(g.drop(columns="semente_modelo")).assign(semente_modelo=s))
    p = pd.concat(partes, ignore_index=True).rename(columns={"algoritmo": "config"})
    p["plantada"] = p["variavel"].isin(S.PLANTADAS).astype("int64")
    return p


def posicoes_plantadas(p: pd.DataFrame) -> pd.DataFrame:
    """Para cada variante do RF: a rede com Ridge, as duas MLPs e essa variante no lugar do RF; posição das plantadas
    no grau ponderado de cada rede (recorte × etapa × histórico), por semente de modelo."""
    linhas = []
    for variante in VARIANTES_RF:
        sub = p[p["config"].isin(OUTROS + (variante,))].rename(columns={"config": "algoritmo"})
        for s, g in sub.groupby("semente_modelo"):
            rk = RK.montar_rankings(g[RD.COLUNAS_REDES])
            rk = rk[rk["agregador"] == "grau_ponderado"]
            for (rec, etapa, hist), rede in rk.groupby(["recorte", "etapa", "historico"]):
                pl = rede[rede["variavel"].isin(S.PLANTADAS)]
                n = len(pl)
                no_topo = int((pl["posicao"] <= n).all() and (rede["posicao"] <= n).sum() == n)
                for _, v in pl.iterrows():
                    linhas.append({"variante_rf": variante, "semente_modelo": s, "recorte": rec,
                                   "ano_validacao": v["ano_validacao"], "etapa": etapa, "historico": hist,
                                   "variavel": v["variavel"], "grau_ponderado": v["valor"], "posicao": v["posicao"],
                                   "n_plantadas_na_rede": n, "plantadas_no_topo": no_topo})
    return pd.DataFrame(linhas)


def resumo_metricas(met: pd.DataFrame) -> pd.DataFrame:
    r = (met.groupby(["config", "etapa", "historico"], as_index=False)
         .agg(n=("mae_validacao", "size"), n_colunas_modelo=("n_colunas_modelo", "max"),
              mae_treino_medio=("mae_treino", "mean"), mae_validacao_medio=("mae_validacao", "mean"),
              mae_persistencia_medio=("mae_persistencia", "mean"),
              fracao_supera_persistencia=("supera_persistencia", "mean")))
    r["razao_validacao_treino"] = r["mae_validacao_medio"] / r["mae_treino_medio"]
    return r


def resumo_pesos(p: pd.DataFrame) -> pd.DataFrame:
    """Peso médio de cada variável por config × etapa × histórico, e quanto do peso fica na variável do topo."""
    r = (p.groupby(["config", "etapa", "historico", "variavel"], as_index=False)
         .agg(plantada=("plantada", "first"), n=("peso", "size"), peso_medio=("peso", "mean"),
              peso_dp=("peso", "std"), importancia_media=("importancia_media", "mean"),
              fracao_truncada=("importancia_media", lambda s: float((s < 0).mean()))))
    r["posicao_no_config"] = (r.groupby(["config", "etapa", "historico"])["peso_medio"]
                              .rank(ascending=False, method="min").astype("int64"))
    return r.sort_values(["config", "etapa", "historico", "posicao_no_config"],
                         ascending=[True, True, False, True]).reset_index(drop=True)


def resumo_grau(pos: pd.DataFrame) -> pd.DataFrame:
    redes = pos.drop_duplicates(["variante_rf", "semente_modelo", "recorte", "etapa", "historico"])
    a = (redes.groupby(["variante_rf", "etapa", "historico"], as_index=False)
         .agg(n_redes=("plantadas_no_topo", "size"), redes_com_plantadas_no_topo=("plantadas_no_topo", "sum")))
    a["fracao_no_topo"] = a["redes_com_plantadas_no_topo"] / a["n_redes"]
    b = (pos.groupby(["variante_rf", "etapa", "historico", "variavel"], as_index=False)["posicao"].mean()
         .pivot(index=["variante_rf", "etapa", "historico"], columns="variavel", values="posicao")
         .add_prefix("posicao_media_").reset_index())
    return a.merge(b, on=["variante_rf", "etapa", "historico"], how="left", validate="one_to_one")


def correlacoes_preditores(pares: pd.DataFrame) -> pd.DataFrame:
    """Correlação de Pearson entre os preditores (Rural como 0/1), sem o desfecho, por etapa. Formato longo."""
    linhas = []
    for etapa, g in pares.groupby("etapa"):
        cols = M.preditores(g, True)
        X = g[cols].copy()
        if "localizacao" in X:
            X["localizacao_rural"] = (X.pop("localizacao") == "Rural").astype(float)
        c = X.astype(float).corr()
        for i, a in enumerate(c.columns):
            for b in c.columns[i + 1:]:
                linhas.append({"etapa": etapa, "variavel_a": a, "variavel_b": b, "correlacao": c.loc[a, b]})
    return pd.DataFrame(linhas)


def grafico(rp: pd.DataFrame, caminho: Path, etapa="AF", historico=1) -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    configs = [c for c in COR_CONFIG if c in set(rp["config"])]
    d = rp[(rp["etapa"] == etapa) & (rp["historico"] == historico) & rp["config"].isin(configs)]
    ordem = (d[d["config"] == "ridge"].sort_values("peso_medio", ascending=False)["variavel"].tolist()
             or sorted(d["variavel"].unique()))
    plantadas = set(S.PLANTADAS)
    fig, ax = plt.subplots(figsize=(9, 5.2))
    larg = 0.8 / len(configs)
    y = np.arange(len(ordem))
    for i, c in enumerate(configs):
        v = d[d["config"] == c].set_index("variavel").reindex(ordem)["peso_medio"]
        pos = y + (i - (len(configs) - 1) / 2) * larg
        ax.barh(pos, v.values, height=larg * 0.9, color=COR_CONFIG[c], label=ROTULO_CONFIG[c], zorder=3)
        for yy, vv in zip(pos, v.values):                # valor ao lado da barra (as cores têm contraste < 3:1)
            if np.isfinite(vv):
                ax.text(vv + 0.01, yy, f"{vv:.2f}", va="center", fontsize=7, color=TINTA_2)
    ax.set_yticks(y)
    ax.set_yticklabels([f"{v} (plantada)" if v in plantadas else v for v in ordem], color=TINTA, fontsize=9)
    ax.invert_yaxis()
    ax.set_xlim(0, 1.08)
    ax.set_xlabel("peso médio no algoritmo (soma 1 por algoritmo; conta do redes.py)", color=TINTA_2, fontsize=9)
    ax.grid(axis="x", color=GRADE, lw=0.8)
    ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color(EIXO)
    ax.tick_params(axis="x", colors=TINTA_2, labelsize=8)
    ax.legend(loc="lower right", frameon=False, fontsize=9, labelcolor=TINTA_2)
    hist = "com histórico" if historico else "sem histórico"
    fig.suptitle(f"Peso de cada variável por configuração, {etapa}, {hist}", x=0.01, ha="left", fontsize=12,
                 color=TINTA)
    fig.text(0.01, 0.01, "Dados SINTÉTICOS (sintetico.gerar_pares(0)); recortes expansivos, média entre recortes e 3 "
             "sementes de modelo. Fonte: resumo_pesos.csv.", fontsize=7.5, color=TINTA_2, ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    caminho.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(caminho, dpi=150, facecolor="white")
    plt.close(fig)
    return caminho


def rodar(pasta: Path = PASTA_SAIDA, sementes=SEMENTES_MODELO, n_recortes: int | None = None, configs=CONFIGS,
          pares: pd.DataFrame | None = None, log=print) -> dict:
    pares = S.gerar_pares(SEMENTE_PARES) if pares is None else pares
    recortes = R.gerar_recortes(pares["ano"].unique())
    if n_recortes is not None:
        recortes = recortes[:n_recortes]
    met, imp = rodar_modelos(pares, recortes, sementes, configs, log=log)
    p = pesos(imp)
    pos = posicoes_plantadas(p) if set(OUTROS) <= {c[0] for c in configs} else pd.DataFrame()
    pasta = Path(pasta)
    saidas = {"metricas": met, "pesos": p, "posicoes_plantadas": pos, "resumo_metricas": resumo_metricas(met),
              "resumo_pesos": resumo_pesos(p), "resumo_grau": resumo_grau(pos) if len(pos) else pd.DataFrame(),
              "correlacoes_preditores": correlacoes_preditores(pares)}
    for nome, df in saidas.items():
        C.gravar(df, pasta / f"{nome}.csv")
    grafico(saidas["resumo_pesos"], pasta / "pesos_rf.png")
    return saidas


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--saida", type=Path, default=PASTA_SAIDA)
    ap.add_argument("--sementes", type=int, nargs="+", default=list(SEMENTES_MODELO))
    ap.add_argument("--recortes", type=int, default=None, help="só os n primeiros recortes (para teste rápido)")
    a = ap.parse_args(argv)
    t0 = time.time()
    res = rodar(a.saida, a.sementes, a.recortes, log=lambda m: print(m, flush=True))
    print(res["resumo_metricas"].to_string(index=False))
    print(res["resumo_grau"].to_string(index=False))
    print(f"\n>>> saídas em {a.saida}  ({time.time() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
