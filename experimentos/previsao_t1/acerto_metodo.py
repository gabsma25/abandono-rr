"""Medidas de acerto do método da baseline sintética (`docs/PROTOCOLO.md`, F.6) e o veredito de "funciona" (F.7).

Dado o `graus()` do `redes.py` (F.5), a tabela mínima de arestas (`redes.csv`, ou a rede média, ou os dois
concatenados — o que `redes.arestas()` espera) e o `gabarito.csv` (`sintetico.gabarito`), calcula, por rede
(recorte × etapa × histórico): precisão, cobertura e `plantadas_no_topo` (F.5, via `redes.arestas`), o Spearman
entre o grau ponderado e o efeito padronizado verdadeiro nas variáveis do modelo, e `ordem_correta` (1 se as
plantadas aparecem, no grau ponderado, na ordem do efeito padronizado verdadeiro). Trabalhar a partir do `graus()`
(e não do `rankings.py`) deixa a mesma conta valer tanto para uma rede de um recorte só quanto para a rede média
(que não tem as colunas completas que o `rankings.py` exige). O MAE, o RMSE e o R² de cada algoritmo ficam no
`metricas.csv` do `modelos.py` (F-d, descritivo).

O veredito (F.7), por etapa × histórico: **o critério que decide** (`plantadas_no_topo` = 1 em pelo menos 80% das
redes do grupo) e **os que qualificam** (Spearman mediano ≥ 0,7; cobertura mediana = 1 e precisão mediana ≥ 0,75).
FUNCIONA se os três passam; FUNCIONA EM PARTE se só o que decide passa; NÃO FUNCIONA se o que decide não passa. Os
limiares são julgamento, fixados na F.7, e não mudam depois de visto nenhum resultado. Quem chama decide o que
agrupar em cada linha (por exemplo, todas as sementes de geração de um recorte, ou todos os recortes de um
cenário): esta função só aplica os limiares.

Nenhum dado real é lido: as entradas vêm do `redes.py` e do `sintetico.py`.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from experimentos.previsao_t1 import redes as RD

REDE = RD.REDE                      # ["recorte", "etapa", "historico"]
CRITERIO_DECIDE = 0.80              # F.7: fração mínima de redes com plantadas_no_topo = 1
SPEARMAN_MEDIANO_MIN = 0.70         # F.7
COBERTURA_MEDIANA = 1.0             # F.7
PRECISAO_MEDIANA_MIN = 0.75         # F.7
COLUNAS_MEDIDAS = [*RD.COLUNAS_ARESTAS, "spearman", "ordem_correta"]
COLUNAS_POSICOES = ["recorte", "etapa", "historico", "variavel", "grau_ponderado", "posicao", "n_plantadas_na_rede"]
COLUNAS_VEREDITO = ["etapa", "historico", "n_redes", "fracao_plantadas_no_topo", "spearman_mediano",
                    "cobertura_mediana", "precisao_mediana", "criterio_decide", "qualifica_spearman",
                    "qualifica_cobertura", "qualifica_precisao", "veredito"]


def _spearman(x: pd.Series, y: pd.Series) -> float:
    if x.nunique() <= 1 or y.nunique() <= 1:
        return np.nan
    return float(x.corr(y, method="spearman"))


def medidas(graus: pd.DataFrame, redes: pd.DataFrame, gabarito: pd.DataFrame, plantadas) -> pd.DataFrame:
    """Uma linha por rede: as colunas do `arestas.csv` (F.5) mais o Spearman e a `ordem_correta` (F.6).

    `graus`: a saída de `redes.graus()` (nós de variável e de algoritmo juntos; só os de variável entram aqui).
    `redes`: o que `redes.arestas()` espera — `recorte, etapa, historico, algoritmo, variavel, peso, aresta`."""
    ar = RD.arestas(redes, plantadas)
    efeito = gabarito.set_index("variavel")["efeito_padronizado"].astype(float)
    g = graus[graus["tipo_no"] == "variavel"]
    plantadas = list(plantadas)
    linhas = []
    for chave, gg in g.groupby(REDE, sort=True):
        serie = gg.set_index("no")["grau_ponderado"].astype(float)
        comuns = [v for v in serie.index if v in efeito.index]
        rho = _spearman(serie.reindex(comuns), efeito.reindex(comuns)) if len(comuns) > 1 else np.nan
        presentes = [v for v in plantadas if v in serie.index]
        if len(presentes) >= 2:
            ordem_grau = sorted(presentes, key=lambda v: -serie[v])
            ordem_efeito = sorted(presentes, key=lambda v: -efeito[v])
            ordem_correta = int(ordem_grau == ordem_efeito)
        else:
            ordem_correta = pd.NA
        linhas.append({**dict(zip(REDE, chave)), "spearman": rho, "ordem_correta": ordem_correta})
    out = pd.DataFrame(linhas, columns=[*REDE, "spearman", "ordem_correta"])
    m = ar.merge(out, on=REDE, how="left", validate="one_to_one")
    return m[COLUNAS_MEDIDAS]


def posicoes_plantadas(graus: pd.DataFrame, plantadas) -> pd.DataFrame:
    """A posição (1 = topo) de cada plantada presente no grau ponderado de cada rede. Empate: a menor posição."""
    g = graus[graus["tipo_no"] == "variavel"].copy()
    g["posicao"] = g.groupby(REDE)["grau_ponderado"].rank(ascending=False, method="min").astype("int64")
    plantadas = list(plantadas)
    pl = g[g["no"].isin(plantadas)].rename(columns={"no": "variavel"}).copy()
    pl["n_plantadas_na_rede"] = pl.groupby(REDE)["variavel"].transform("size")
    return pl[COLUNAS_POSICOES].reset_index(drop=True)


def veredito(medidas_por_rede: pd.DataFrame) -> pd.DataFrame:
    """F.7, por etapa × histórico, nas linhas dadas (quem chama decide o agrupamento: F.7)."""
    linhas = []
    for (etapa, hist), g in medidas_por_rede.groupby(["etapa", "historico"]):
        frac_topo = float(g["plantadas_no_topo"].mean())
        decide = frac_topo >= CRITERIO_DECIDE
        sp_mediano = float(g["spearman"].median())
        cob_mediana = float(g["cobertura"].median())
        pr_mediana = float(g["precisao"].median())
        qualifica_spearman = bool(sp_mediano >= SPEARMAN_MEDIANO_MIN)
        qualifica_cobertura = bool(cob_mediana == COBERTURA_MEDIANA)
        qualifica_precisao = bool(pr_mediana >= PRECISAO_MEDIANA_MIN)
        if decide and qualifica_spearman and qualifica_cobertura and qualifica_precisao:
            v = "FUNCIONA"
        elif decide:
            v = "FUNCIONA EM PARTE"
        else:
            v = "NÃO FUNCIONA"
        linhas.append({"etapa": etapa, "historico": hist, "n_redes": len(g), "fracao_plantadas_no_topo": frac_topo,
                       "spearman_mediano": sp_mediano, "cobertura_mediana": cob_mediana,
                       "precisao_mediana": pr_mediana, "criterio_decide": bool(decide),
                       "qualifica_spearman": qualifica_spearman, "qualifica_cobertura": qualifica_cobertura,
                       "qualifica_precisao": qualifica_precisao, "veredito": v})
    return pd.DataFrame(linhas, columns=COLUNAS_VEREDITO)
