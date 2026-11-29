"""Rede bipartida algoritmo–variável, uma por recorte (issue #20, R2a).

Lê o `importancias.csv` (formato do `CONTRATO.md`) e monta, para cada recorte, uma rede com dois tipos de nó, os
algoritmos e as variáveis. A aresta algoritmo → variável pesa o quanto aquele algoritmo depende daquela variável
naquele recorte. Como AF e EM são modelos separados, e o modelo com histórico tem outras variáveis que o sem
histórico, cada **rede** é um recorte × etapa × histórico.

O peso de cada aresta sai em três passos, sempre dentro de um mesmo modelo (algoritmo × histórico × recorte × etapa):

1. **Média das sementes.** A importância de cada variável é a média do ΔMAE nas sementes de permutação.
2. **Negativos truncados em zero.** Uma variável cuja permutação, em média, não piora o MAE não tem importância para
   aquele modelo: vale 0, e não um número negativo que tiraria peso das outras.
3. **Normalização dentro de algoritmo × recorte.** Cada valor truncado é dividido pela soma dos valores truncados
   do modelo, e os pesos de um algoritmo somam 1. Assim um algoritmo cujo ΔMAE é grande em pontos percentuais (uma
   floresta, por exemplo) não pesa mais na rede que um de ΔMAE pequeno: cada algoritmo dá um voto do mesmo
   tamanho, repartido entre as variáveis. Se todos os valores do modelo forem 0 (nenhuma variável importa), todos
   os pesos ficam 0, e `soma_algoritmo` = 0 mostra isso.

Todas as variáveis que entraram em X ficam na tabela, inclusive as de peso 0 (regra 7: todas são reportadas). Uma
aresta existe quando `peso` > 0.

**O `supera_persistencia` não filtra nada.** Ele é copiado para a tabela, para ser reportado, mas nenhum modelo sai
da rede por não superar a persistência: com os recortes de validação em anos que já serviram de teste, esse filtro
faria esses anos escolherem modelos (regra 10; revisão da Gabriela no PR #24).

A rede fica como uma tabela de arestas (`redes.csv`), sem biblioteca de grafos: `matriz()` dá a matriz de adjacência
algoritmo × variável de uma rede. A rede multiplex e o acoplamento entre recortes ficam para a R2 completa.

Uso:
    python -m experimentos.previsao_t1.redes --importancias CAMINHO/importancias.csv [--saida PASTA]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from experimentos.previsao_t1 import contrato as C

REDE = ["recorte", "etapa", "historico"]                   # uma rede
MODELO = [*REDE, "algoritmo"]                               # um modelo dentro da rede (algoritmo × recorte)
COLUNAS_REDES = ["recorte", "ano_validacao", "etapa", "historico", "algoritmo", "variavel", "n_sementes",
                 "importancia_media", "importancia_truncada", "soma_algoritmo", "peso", "supera_persistencia"]
SAIDA_PADRAO = Path(__file__).resolve().parent / "saida"


def montar_redes(imp: pd.DataFrame) -> pd.DataFrame:
    """A tabela de arestas de todas as redes: uma linha por recorte × etapa × histórico × algoritmo × variável."""
    C.validar_importancias(imp)
    r = (imp.groupby([*MODELO, "variavel"], as_index=False)
         .agg(ano_validacao=("ano_validacao", "first"),
              n_sementes=("semente", "nunique"),
              importancia_media=("importancia", "mean"),
              supera_persistencia=("supera_persistencia", "first")))
    r["importancia_truncada"] = r["importancia_media"].clip(lower=0.0)
    r["soma_algoritmo"] = r.groupby(MODELO)["importancia_truncada"].transform("sum")
    r["peso"] = (r["importancia_truncada"] / r["soma_algoritmo"]).where(r["soma_algoritmo"] > 0, 0.0)
    r = r.sort_values([*REDE, "algoritmo", "variavel"], ascending=[True, True, False, True, True])
    return r[COLUNAS_REDES].reset_index(drop=True)


def matriz(redes: pd.DataFrame, recorte: str, etapa: str, historico: int) -> pd.DataFrame:
    """Matriz de adjacência de uma rede: linhas = algoritmos, colunas = variáveis, valores = pesos."""
    sel = redes[(redes["recorte"] == recorte) & (redes["etapa"] == etapa) & (redes["historico"] == historico)]
    if sel.empty:
        raise KeyError(f"não há rede para recorte={recorte}, etapa={etapa}, historico={historico}")
    return sel.pivot(index="algoritmo", columns="variavel", values="peso")


def rodar(imp: pd.DataFrame, pasta: str | Path) -> pd.DataFrame:
    """Monta as redes, grava `redes.csv` em `pasta` e, com elas, o `rankings.csv` (#21). É o que o `rodar.py` (#22)
    chama: assim a rede e os rankings saem juntos, sem o `rodar.py` precisar conhecer o `rankings.py`."""
    # import aqui dentro: o rankings.py importa este módulo
    from experimentos.previsao_t1 import rankings

    redes = montar_redes(imp)
    C.gravar(redes, Path(pasta) / "redes.csv")
    rankings.rodar(redes, pasta)
    return redes


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--importancias", type=Path, required=True)
    ap.add_argument("--saida", type=Path, default=SAIDA_PADRAO)
    a = ap.parse_args(argv)
    redes = rodar(C.ler_importancias(a.importancias), a.saida)
    n = redes.groupby(REDE).ngroups
    print(f">>> {a.saida / 'redes.csv'}  ({n} redes, {len(redes)} linhas, {int((redes['peso'] > 0).sum())} arestas)")


if __name__ == "__main__":
    main()
