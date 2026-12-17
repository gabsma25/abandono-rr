"""Ranking pela posição (H.1, issue #61) e outras centralidades (H.4, issue #65).

Redes pequenas montadas e calculadas à mão, e o `importancias.csv` sintético só para o formato; nenhum dado real é lido.
  1. peso pela posição: (n − p + 1)/n entre as n variáveis > 0, posição média no empate, 0 no algoritmo sem nenhuma > 0;
  2. grau não ponderado conta só `aresta` = 1;
  3. betweenness com comprimento = 1/peso, PageRank (0,85) e autovetor conferidos com contas à mão;
  4. o formato é o do `rankings.csv`: mesmas colunas, mesmas redes e variáveis, mesma regra de posição e ordem;
  5. a leitura aceita o cabeçalho "#" das saídas congeladas, e a gravação fica ao lado do redes.csv.
"""
import math

import networkx as nx
import numpy as np
import pandas as pd
import pytest

from experimentos.previsao_t1 import centralidades as CT
from experimentos.previsao_t1 import contrato as C
from experimentos.previsao_t1 import rankings as RK
from experimentos.previsao_t1 import redes as R
from experimentos.previsao_t1 import sintetico as S


def rede(importancias: dict, arestas: dict | None = None, recorte="r_2015", etapa="AF", historico=1) -> pd.DataFrame:
    """redes.csv à mão: {algoritmo: {variavel: importancia_truncada}}. A aresta é 1 onde a importância é > 0,
    salvo o que `arestas` ({(algoritmo, variavel): 0/1}) disser."""
    arestas = arestas or {}
    linhas = []
    for alg, imp in importancias.items():
        soma = sum(imp.values())
        for var, t in imp.items():
            linhas.append({"recorte": recorte, "ano_validacao": int(recorte[-4:]), "etapa": etapa,
                           "historico": historico, "algoritmo": alg, "variavel": var, "n_sementes": 5,
                           "importancia_media": t, "importancia_truncada": t, "soma_algoritmo": soma,
                           "peso": t / soma if soma > 0 else 0.0, "aresta": arestas.get((alg, var), int(t > 0)),
                           "supera_persistencia": 1})
    df = pd.DataFrame(linhas, columns=R.COLUNAS_REDES)
    for c in ("recorte", "etapa", "algoritmo", "variavel"):
        df[c] = df[c].astype("string")
    df["aresta"] = df["aresta"].astype("Int8")
    return df


def valores(rk: pd.DataFrame, agregador: str) -> dict:
    d = rk[rk["agregador"] == agregador]
    return dict(zip(d["variavel"], d["valor"]))


def posicoes(rk: pd.DataFrame, agregador: str) -> dict:
    d = rk[rk["agregador"] == agregador]
    return dict(zip(d["variavel"], d["posicao"]))


# A: x e y empatados (n = 2) · B: x > z > y (n = 3) · C: nenhuma > 0
POSICAO = {"A": {"x": 0.3, "y": 0.3, "z": 0.0}, "B": {"x": 0.5, "y": 0.1, "z": 0.2}, "C": {"x": 0.0, "y": 0.0, "z": 0.0}}


# ---------- 1. peso pela posição (H.1)

def test_peso_pela_posicao_com_empate_e_algoritmo_sem_variavel_positiva():
    r = rede(POSICAO)
    w = dict(zip(zip(r["algoritmo"], r["variavel"]), CT.pesos_posicao(r)))
    assert w[("A", "x")] == pytest.approx(0.75) and w[("A", "y")] == pytest.approx(0.75)   # posição média 1,5 de n = 2
    assert w[("A", "z")] == 0.0
    assert w[("B", "x")] == pytest.approx(1.0)
    assert w[("B", "z")] == pytest.approx(2 / 3)
    assert w[("B", "y")] == pytest.approx(1 / 3)
    assert all(w[("C", v)] == 0.0 for v in "xyz")


def test_grau_posicao_soma_os_pesos_e_ordena():
    rk = CT.ranking_posicao(rede(POSICAO))
    assert set(rk["agregador"]) == {"grau_posicao"}
    v = valores(rk, "grau_posicao")
    assert v["x"] == pytest.approx(1.75) and v["y"] == pytest.approx(0.75 + 1 / 3) and v["z"] == pytest.approx(2 / 3)
    assert posicoes(rk, "grau_posicao") == {"x": 1, "y": 2, "z": 3}


def test_empate_no_grau_posicao_fica_com_a_menor_posicao():
    # A: x > y · B: y > x → os dois somam 1 + 1/2; z vale 0
    rk = CT.ranking_posicao(rede({"A": {"x": 0.2, "y": 0.1, "z": 0.0}, "B": {"x": 0.1, "y": 0.2, "z": 0.0}}))
    assert posicoes(rk, "grau_posicao") == {"x": 1, "y": 1, "z": 3}
    assert valores(rk, "grau_posicao")["x"] == valores(rk, "grau_posicao")["y"] == pytest.approx(1.5)


def test_so_a_ordem_importa_no_peso_pela_posicao():
    a = CT.ranking_posicao(rede({"A": {"x": 0.9, "y": 0.1}}))
    b = CT.ranking_posicao(rede({"A": {"x": 0.51, "y": 0.49}}))
    assert valores(a, "grau_posicao") == valores(b, "grau_posicao") == {"x": 1.0, "y": 0.5}


# ---------- 2. grau não ponderado

def test_grau_nao_ponderado_conta_so_aresta_igual_a_1():
    # B tem peso > 0 em z, mas sem aresta pela F.5: não conta
    r = rede(POSICAO, arestas={("B", "z"): 0})
    rk = CT.ranking_centralidades(r)
    assert valores(rk, "grau_nao_ponderado") == {"x": 2.0, "y": 2.0, "z": 0.0}
    assert posicoes(rk, "grau_nao_ponderado") == {"x": 1, "y": 1, "z": 3}


# ---------- 3. betweenness, PageRank e autovetor, à mão

def test_betweenness_usa_comprimento_igual_a_1_sobre_o_peso():
    """A–x 0,9 · A–y 0,1 · B–x 0,5 · B–y 0,5; z sem ligação. Comprimentos 1/peso: A–x 1,11, A–y 10, B–x 2, B–y 2.
    Caminhos mínimos: A→B por x (3,11 < 12); A→y por x e B (5,11 < 10); x→y por B (4 < 11,1).
    x está em 2 deles, y em nenhum; normalização 2/((5−1)(5−2)) = 1/6 → x = 2/6."""
    r = rede({"A": {"x": 0.9, "y": 0.1, "z": 0.0}, "B": {"x": 0.5, "y": 0.5, "z": 0.0}})
    v = valores(CT.ranking_centralidades(r), "betweenness")
    assert v["x"] == pytest.approx(1 / 3)
    assert v["y"] == 0.0 and v["z"] == 0.0
    # com o peso como comprimento (sem inverter), A→B passaria por y, e y deixaria de valer 0
    g = CT.grafo(r)
    sem_inverter = nx.betweenness_centrality(g, weight="peso", normalized=True)
    assert sem_inverter[("variavel", "y")] > 0


def test_pagerank_confere_com_a_conta_a_mao():
    """x–A–y com pesos 0,75 e 0,25, N = 3, d = 0,85: PR_A = 0,05 + 0,85 (1 − PR_A) → PR_A = 18/37;
    PR_x = 0,05 + 0,85·0,75·18/37 = 533/1480; PR_y = 0,05 + 0,85·0,25·18/37 = 227/1480."""
    v = valores(CT.ranking_centralidades(rede({"A": {"x": 3.0, "y": 1.0}})), "pagerank")
    assert v["x"] == pytest.approx(533 / 1480, abs=1e-10)
    assert v["y"] == pytest.approx(227 / 1480, abs=1e-10)


def test_autovetor_confere_com_a_conta_a_mao_e_da_zero_a_variavel_sem_ligacao():
    """x–A–y com pesos 0,75 e 0,25: λ = √0,625; com norma 1, A = 1/√2, x = 0,75/√1,25, y = 0,25/√1,25.
    z sem ligação não muda o vetor e vale 0."""
    v = valores(CT.ranking_centralidades(rede({"A": {"x": 3.0, "y": 1.0, "z": 0.0}})), "autovetor")
    assert v["x"] == pytest.approx(0.75 / math.sqrt(1.25), abs=1e-10)
    assert v["y"] == pytest.approx(0.25 / math.sqrt(1.25), abs=1e-10)
    assert v["z"] == 0.0


def test_autovetor_igual_ao_do_networkx_num_grafo_conexo():
    r = rede({"A": {"x": 0.5, "y": 0.3, "z": 0.2}, "B": {"x": 0.1, "y": 0.6, "z": 0.3},
              "C": {"x": 0.4, "y": 0.4, "z": 0.2}, "D": {"x": 0.7, "y": 0.2, "z": 0.1}})
    g = CT.grafo(r)
    nx_ = nx.eigenvector_centrality(g, weight="peso", max_iter=10_000, tol=1e-14)
    nosso = CT.autovetor(g)
    for no in g.nodes:
        assert nosso[no] == pytest.approx(nx_[no], abs=1e-8)


def test_variaveis_com_o_mesmo_perfil_empatam_em_todas_as_centralidades():
    r = rede({"A": {"x": 0.4, "y": 0.4, "z": 0.2}, "B": {"x": 0.3, "y": 0.3, "z": 0.4}})
    rk = CT.ranking_centralidades(r)
    for ag in CT.CENTRALIDADES:
        p = posicoes(rk, ag)
        assert p["x"] == p["y"], ag


# ---------- 4. formato igual ao do rankings.csv

@pytest.fixture(scope="module")
def redes_sinteticas():
    return R.montar_redes(S.gerar_importancias(C.preditores(S.gerar_pares(0)), 0))


@pytest.mark.parametrize("funcao, agregadores", [(CT.ranking_posicao, ("grau_posicao",)),
                                                 (CT.ranking_centralidades, CT.CENTRALIDADES)])
def test_formato_igual_ao_do_rankings_csv(redes_sinteticas, funcao, agregadores):
    novo = funcao(redes_sinteticas)
    base = RK.montar_rankings(redes_sinteticas)
    assert list(novo.columns) == RK.COLUNAS_RANKINGS
    assert tuple(novo["agregador"].unique()) == agregadores
    chave = [*R.REDE, "variavel"]
    for ag in agregadores:
        d = novo[novo["agregador"] == ag]
        b = base[base["agregador"] == "grau_ponderado"]
        assert not d.duplicated(chave).any()
        pd.testing.assert_frame_equal(
            d.sort_values(chave)[[*chave, "ano_validacao", "n_algoritmos", "n_variaveis"]].reset_index(drop=True),
            b.sort_values(chave)[[*chave, "ano_validacao", "n_algoritmos", "n_variaveis"]].reset_index(drop=True),
            check_dtype=False)
        esperada = d.groupby(R.REDE)["valor"].rank(ascending=False, method="min").astype("int64")
        assert (d["posicao"] == esperada).all()
    ordem = novo.assign(_a=novo["agregador"].map({a: i for i, a in enumerate(agregadores)}))
    ordenado = ordem.sort_values([*R.REDE, "_a", "posicao", "variavel"], ascending=[True, True, False, True, True, True])
    assert list(ordenado.index) == list(novo.index)


def test_valor_arredondado_antes_da_posicao():
    rk = CT.ranking_centralidades(rede({"A": {"x": 3.0, "y": 1.0, "z": 0.0}}))
    assert (rk["valor"] == rk["valor"].round(CT.CASAS)).all()


def test_redes_fora_do_formato_sao_recusadas():
    r = rede(POSICAO).drop(columns=["importancia_truncada"])
    with pytest.raises(ValueError, match="colunas"):
        CT.ranking_posicao(r)


# ---------- 5. leitura e gravação

def test_rodar_pasta_le_o_cabecalho_e_grava_ao_lado(tmp_path):
    r = pd.concat([rede(POSICAO), rede(POSICAO, recorte="r_2016", historico=0)], ignore_index=True)
    caminho = tmp_path / "redes.csv"
    caminho.write_text("# commit=abc branch=main gerado=2026-12-16\n" + r.to_csv(index=False, lineterminator="\n"),
                       encoding="utf-8")
    saidas = CT.rodar_pasta(tmp_path)
    assert saidas["posicao"] == tmp_path / "rankings_posicao.csv"
    assert saidas["centralidades"] == tmp_path / "rankings_centralidades.csv"
    pos = pd.read_csv(saidas["posicao"])
    cen = pd.read_csv(saidas["centralidades"])
    assert list(pos.columns) == list(cen.columns) == RK.COLUNAS_RANKINGS
    assert pos.groupby(R.REDE).ngroups == cen.groupby(R.REDE).ngroups == 2
    assert len(cen) == 2 * 3 * len(CT.CENTRALIDADES)
    assert np.isfinite(cen["valor"]).all()
