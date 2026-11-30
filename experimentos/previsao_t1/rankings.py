"""Rankings de variáveis a partir das redes algoritmo–variável: grau ponderado, Borda e média de posições (issue #21, R3a).

Lê o `redes.csv` do `redes.py` (#20) e, para cada rede (recorte × etapa × histórico), ordena as variáveis de três
formas. Os três agregadores saem na mesma estrutura (`COLUNAS_RANKINGS`), uma linha por rede × agregador × variável:

- **`grau_ponderado`**: a soma dos pesos das arestas da variável, isto é, o grau ponderado dela na rede bipartida.
  Como os pesos de cada algoritmo somam 1, o valor vai de 0 a `n_algoritmos`. Maior é melhor.
- **`borda`**: cada algoritmo ordena as variáveis pelo peso (posição 1 = maior peso) e dá `n_variaveis − posição`
  pontos a cada uma; o valor é a soma dos pontos. Maior é melhor.
- **`media_posicoes`**: a média, entre os algoritmos, da posição da variável. Menor é melhor.

**Empates.** Variáveis com o mesmo peso num algoritmo dividem a posição média (as de peso 0 empatam no fim). Na
posição final de cada ranking (`posicao`, 1 = topo), valores iguais ficam com a mesma posição, a menor delas.

**Borda × média de posições.** Numa rede, todos os algoritmos usam as mesmas variáveis (o mesmo X), e aí os pontos
de Borda são `n_algoritmos × n_variaveis − n_algoritmos × média das posições`: os dois rankings dão a mesma ordem.
Eles só se separam quando algoritmos da mesma rede têm conjuntos de variáveis diferentes. Os dois ficam porque a
issue pede os três; o grau ponderado é o que olha o tamanho do peso, e não só a ordem.

A GCMN fica para a R1/R3 completas, e os rankings que juntam vários recortes, também.

Uso:
    python -m experimentos.previsao_t1.rankings --redes CAMINHO/redes.csv [--saida PASTA]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from experimentos.previsao_t1 import contrato as C
from experimentos.previsao_t1 import redes as R

AGREGADORES = ("grau_ponderado", "borda", "media_posicoes")
MAIOR_E_MELHOR = {"grau_ponderado": True, "borda": True, "media_posicoes": False}
COLUNAS_RANKINGS = ["recorte", "ano_validacao", "etapa", "historico", "agregador", "variavel", "valor", "posicao",
                    "n_algoritmos", "n_variaveis"]
SAIDA_PADRAO = R.SAIDA_PADRAO


def _conferir(redes: pd.DataFrame) -> None:
    faltam = [c for c in R.COLUNAS_REDES if c not in redes.columns]
    if faltam:
        raise ValueError(f"redes.csv sem as colunas {faltam}")
    if redes.duplicated([*R.MODELO, "variavel"]).any():
        raise ValueError("redes.csv repete algoritmo × variável numa rede")
    if ((redes["peso"] < 0) | (redes["peso"] > 1)).any():
        raise ValueError("redes.csv com peso fora de [0, 1]")
    soma = redes.groupby(R.MODELO)["peso"].sum()
    if not (np.isclose(soma, 1.0) | np.isclose(soma, 0.0)).all():
        raise ValueError("redes.csv com pesos de um algoritmo que não somam 1 (nem 0)")


def montar_rankings(redes: pd.DataFrame) -> pd.DataFrame:
    """Os três rankings de cada rede, na estrutura de `COLUNAS_RANKINGS`."""
    _conferir(redes)
    r = redes.copy()
    r["posicao_algoritmo"] = r.groupby(R.MODELO)["peso"].rank(ascending=False, method="average")
    r["n_variaveis"] = r.groupby(R.MODELO)["variavel"].transform("nunique")
    r["pontos_borda"] = r["n_variaveis"] - r["posicao_algoritmo"]
    por_var = (r.groupby([*R.REDE, "variavel"], as_index=False)
               .agg(ano_validacao=("ano_validacao", "first"),
                    grau_ponderado=("peso", "sum"),
                    borda=("pontos_borda", "sum"),
                    media_posicoes=("posicao_algoritmo", "mean"),
                    n_algoritmos=("algoritmo", "nunique")))
    por_var["n_variaveis"] = por_var.groupby(R.REDE)["variavel"].transform("nunique")
    partes = []
    for agregador in AGREGADORES:
        p = por_var.rename(columns={agregador: "valor"}).assign(agregador=agregador)
        p["posicao"] = (p.groupby(R.REDE)["valor"]
                        .rank(ascending=not MAIOR_E_MELHOR[agregador], method="min").astype("int64"))
        partes.append(p)
    out = pd.concat(partes, ignore_index=True)
    out["agregador"] = pd.Categorical(out["agregador"], categories=AGREGADORES, ordered=True)
    out = out.sort_values([*R.REDE, "agregador", "posicao", "variavel"], ascending=[True, True, False, True, True, True])
    out["agregador"] = out["agregador"].astype(str)
    return out[COLUNAS_RANKINGS].reset_index(drop=True)


def topo(rankings: pd.DataFrame, k: int) -> pd.DataFrame:
    """As variáveis com `posicao` ≤ k de cada rede × agregador."""
    return rankings[rankings["posicao"] <= k]


def rodar(redes: pd.DataFrame, pasta: str | Path) -> pd.DataFrame:
    """Monta os rankings e grava `rankings.csv` em `pasta`. O `redes.rodar` chama esta função."""
    rankings = montar_rankings(redes)
    C.gravar(rankings, Path(pasta) / "rankings.csv")
    return rankings


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--redes", type=Path, required=True)
    ap.add_argument("--saida", type=Path, default=SAIDA_PADRAO)
    a = ap.parse_args(argv)
    redes = pd.read_csv(a.redes, dtype={"recorte": "string", "etapa": "string", "algoritmo": "string",
                                        "variavel": "string"}, encoding="utf-8")
    rankings = rodar(redes, a.saida)
    print(f">>> {a.saida / 'rankings.csv'}  ({rankings.groupby(R.REDE).ngroups} redes × {len(AGREGADORES)} "
          f"agregadores, {len(rankings)} linhas)")


if __name__ == "__main__":
    main()
