"""Ranking pela posição (H.1, issue #61) e outras centralidades (H.4, issue #65), a partir do `redes.csv`.

Lê o `redes.csv` do `redes.py` (uma rede por recorte × etapa × histórico) e grava, no formato do `rankings.csv`
(`rankings.COLUNAS_RANKINGS`, com a mesma regra de posição):

- `rankings_posicao.csv`: o agregador `grau_posicao` (H.1). Em cada algoritmo, só as n variáveis com
  `importancia_truncada` > 0 entram; a de posição p recebe (n − p + 1)/n, empate fica com a posição média, as outras
  recebem 0. O agregador é a soma por variável;
- `rankings_centralidades.csv`: `grau_nao_ponderado` (algoritmos com `aresta` = 1), `pagerank` (ponderado,
  amortecimento 0,85), `autovetor` (ponderado) e `betweenness` (ponderada, comprimento = 1/peso), na rede bipartida
  algoritmo–variável com ligação onde `peso` > 0 (H.4). Só o valor das variáveis entra no ranking.

Os valores são arredondados em `CASAS` casas decimais antes da posição, para que o mesmo valor exato empate apesar do
erro de ponto flutuante. Todas as variáveis da rede ficam, inclusive as de valor 0 (regra 7). Nenhum modelo é ajustado.

Onde roda (`docs/PROTOCOLO.md`, fim da H.4):
- sintético: ao lado do `redes.csv` de `saida/sintetico/<cenario>/baseline/` e `serie_janelas/` (fora do git);
- real: os `redes.csv` congelados de `saida/real/{expansiva,deslizante,teste_final}/`, juntos, em
  `saida/real_resumo/`. Nada em `saida/real/` é regravado.

Uso:
    python -m experimentos.previsao_t1.centralidades            (sintético e real)
    python -m experimentos.previsao_t1.centralidades --real     (só o real; é o que o rodar_tudo.py chama)
    python -m experimentos.previsao_t1.centralidades --pasta PASTA_COM_REDES_CSV
"""
from __future__ import annotations

import argparse
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd

from experimentos.previsao_t1 import contrato as C
from experimentos.previsao_t1 import modelos as M
from experimentos.previsao_t1 import rankings as RK
from experimentos.previsao_t1 import redes as RD

AGREGADOR_POSICAO = "grau_posicao"
CENTRALIDADES = ("grau_nao_ponderado", "pagerank", "autovetor", "betweenness")
AMORTECIMENTO = 0.85                    # H.4
CASAS = 12                              # H.4: arredondamento antes da posição
PASTA_SINTETICO = M.SAIDA_PADRAO / "sintetico"
REAL = M.SAIDA_PADRAO / "real"
SAIDA_REAL = M.SAIDA_PADRAO / "real_resumo"
CENARIOS = ("facil", "parelho", "dificil")
FONTES = ("baseline", "serie_janelas")  # as pastas que a avaliação dos rankings (H.3) lê
JANELAS_REAIS = ("expansiva", "deslizante", "teste_final")
ARQUIVO_POSICAO = "rankings_posicao.csv"
ARQUIVO_CENTRALIDADES = "rankings_centralidades.csv"


def pesos_posicao(redes: pd.DataFrame) -> pd.Series:
    """O peso pela posição de cada linha do `redes.csv` (H.1): (n − p + 1)/n entre as n variáveis com
    `importancia_truncada` > 0 do algoritmo, com a posição média nos empates; 0 nas outras."""
    positiva = redes["importancia_truncada"] > 0
    r = redes.assign(_t=redes["importancia_truncada"].where(positiva))
    n = positiva.groupby([redes[c] for c in RD.MODELO]).transform("sum")
    p = r.groupby(RD.MODELO)["_t"].rank(ascending=False, method="average")
    return ((n - p + 1) / n).where(positiva, 0.0).astype(float)


def _por_variavel(redes: pd.DataFrame) -> pd.DataFrame:
    """As colunas de identificação do `rankings.csv`, uma linha por rede × variável."""
    b = (redes.groupby([*RD.REDE, "variavel"], as_index=False)
         .agg(ano_validacao=("ano_validacao", "first"), n_algoritmos=("algoritmo", "nunique")))
    b["n_variaveis"] = b.groupby(RD.REDE)["variavel"].transform("nunique")
    return b


def _ranking(valores: pd.DataFrame, redes: pd.DataFrame, agregadores) -> pd.DataFrame:
    """`valores` (rede × variável × agregador × valor) no formato de `COLUNAS_RANKINGS`, com a posição do rankings.py."""
    chave = [*RD.REDE, "variavel"]
    valores = valores.astype({c: redes[c].dtype for c in chave})
    out = _por_variavel(redes).merge(valores, on=chave, how="left", validate="one_to_many")
    if out["valor"].isna().any():
        raise ValueError("há variável da rede sem valor de algum agregador")
    out["valor"] = out["valor"].astype(float).round(CASAS)
    out["posicao"] = (out.groupby([*RD.REDE, "agregador"])["valor"]
                      .rank(ascending=False, method="min").astype("int64"))
    out["agregador"] = pd.Categorical(out["agregador"], categories=list(agregadores), ordered=True)
    out = out.sort_values([*RD.REDE, "agregador", "posicao", "variavel"],
                          ascending=[True, True, False, True, True, True])
    out["agregador"] = out["agregador"].astype(str)
    return out[RK.COLUNAS_RANKINGS].reset_index(drop=True)


def ranking_posicao(redes: pd.DataFrame) -> pd.DataFrame:
    """`rankings_posicao.csv`: o `grau_posicao` de cada variável em cada rede (H.1)."""
    RK._conferir(redes)
    v = (redes.assign(_w=pesos_posicao(redes)).groupby([*RD.REDE, "variavel"], as_index=False)
         .agg(valor=("_w", "sum")).assign(agregador=AGREGADOR_POSICAO))
    return _ranking(v, redes, (AGREGADOR_POSICAO,))


def grafo(rede: pd.DataFrame) -> nx.Graph:
    """A rede bipartida de uma rede do `redes.csv`: nós ("algoritmo", a) e ("variavel", v); ligação onde `peso` > 0,
    com `peso` e `comprimento` = 1/peso (H.4)."""
    g = nx.Graph()
    g.add_nodes_from(("algoritmo", a) for a in rede["algoritmo"].unique())
    g.add_nodes_from(("variavel", v) for v in rede["variavel"].unique())
    lig = rede[rede["peso"] > 0]
    for a, v, p in zip(lig["algoritmo"], lig["variavel"], lig["peso"]):
        g.add_edge(("algoritmo", a), ("variavel", v), peso=float(p), comprimento=1.0 / float(p))
    return g


def autovetor(g: nx.Graph) -> dict:
    """O vetor do maior autovalor da matriz de pesos, em valor absoluto e com norma 1 (a escala do networkx).
    Com uma variável sem ligação o grafo é desconexo, e a decomposição dá 0 a ela, sem depender de convergência."""
    nos = list(g.nodes)
    if g.number_of_edges() == 0:
        return dict.fromkeys(nos, 0.0)
    a = nx.to_numpy_array(g, nodelist=nos, weight="peso")
    _, vetores = np.linalg.eigh(a)
    x = np.abs(vetores[:, -1])
    return dict(zip(nos, x / np.linalg.norm(x)))


def centralidades_da_rede(rede: pd.DataFrame) -> pd.DataFrame:
    """As quatro centralidades da H.4 nos nós de variável de uma rede: uma linha por variável × agregador."""
    g = grafo(rede)
    calc = {
        "pagerank": nx.pagerank(g, alpha=AMORTECIMENTO, weight="peso", tol=1e-13, max_iter=100_000),
        "autovetor": autovetor(g),
        "betweenness": nx.betweenness_centrality(g, weight="comprimento", normalized=True),
    }
    variaveis = list(rede["variavel"].unique())
    grau = rede.assign(a=rede["aresta"].astype("int64")).groupby("variavel")["a"].sum()
    linhas = [{"variavel": v, "agregador": "grau_nao_ponderado", "valor": float(grau[v])} for v in variaveis]
    linhas += [{"variavel": v, "agregador": nome, "valor": float(c[("variavel", v)])}
               for nome, c in calc.items() for v in variaveis]
    return pd.DataFrame(linhas)


def ranking_centralidades(redes: pd.DataFrame) -> pd.DataFrame:
    """`rankings_centralidades.csv`: as quatro centralidades da H.4 em cada rede."""
    RK._conferir(redes)
    partes = []
    for chave, rede in redes.groupby(RD.REDE, sort=False):
        partes.append(centralidades_da_rede(rede).assign(**dict(zip(RD.REDE, chave))))
    return _ranking(pd.concat(partes, ignore_index=True), redes, CENTRALIDADES)


def ler_redes(caminho: Path) -> pd.DataFrame:
    return pd.read_csv(caminho, comment="#", dtype={"recorte": "string", "etapa": "string", "algoritmo": "string",
                                                    "variavel": "string"}, encoding="utf-8")


def gravar(redes: pd.DataFrame, pasta: Path) -> dict[str, Path]:
    return {"posicao": C.gravar(ranking_posicao(redes), pasta / ARQUIVO_POSICAO),
            "centralidades": C.gravar(ranking_centralidades(redes), pasta / ARQUIVO_CENTRALIDADES)}


def rodar_pasta(pasta: Path) -> dict[str, Path]:
    """Lê `pasta/redes.csv` e grava os dois arquivos ao lado dele."""
    return gravar(ler_redes(pasta / "redes.csv"), pasta)


def rodar_sintetico(raiz: Path = PASTA_SINTETICO, cenarios=CENARIOS, fontes=FONTES, log=print) -> list[Path]:
    pastas = [raiz / c / f for c in cenarios for f in fontes]
    if faltam := [p for p in pastas if not (p / "redes.csv").exists()]:
        raise FileNotFoundError("faltam redes.csv do sintético (rode o baseline_sintetica.py e o serie_janelas.py "
                                "--folga 1): " + ", ".join(str(p) for p in faltam))
    for p in pastas:
        rodar_pasta(p)
        log(f">>> {p}")
    return pastas


def rodar_real(real: Path = REAL, saida: Path = SAIDA_REAL) -> dict[str, Path]:
    """Os `redes.csv` congelados das três janelas, juntos (o id do recorte as separa), gravados em `saida`."""
    redes = pd.concat([ler_redes(real / j / "redes.csv") for j in JANELAS_REAIS], ignore_index=True)
    if redes.duplicated([*RD.MODELO, "variavel"]).any():
        raise ValueError("as janelas reais repetem um id de recorte")
    return gravar(redes, saida)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    grupo = ap.add_mutually_exclusive_group()
    grupo.add_argument("--real", action="store_true", help="só o real (saida/real/ → saida/real_resumo/)")
    grupo.add_argument("--sintetico", action="store_true", help="só o sintético (os 3 cenários)")
    grupo.add_argument("--pasta", type=Path, help="uma pasta com redes.csv; grava os dois arquivos nela")
    a = ap.parse_args(argv)
    if a.pasta:
        for p in rodar_pasta(a.pasta).values():
            print(f">>> {p}")
        return 0
    if not a.real:
        rodar_sintetico()
    if not a.sintetico:
        for p in rodar_real().values():
            print(f">>> {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
