"""Rankings de variáveis: grau ponderado, Borda e média de posições (issue #21, R3a).

Só o `importancias.csv` sintético e redes pequenas montadas à mão; nenhum dado real é lido.
  1. os três agregadores saem com a mesma estrutura, com todas as variáveis de cada rede;
  2. as contas de cada agregador e os empates, numa rede feita à mão;
  3. sanidade: as plantadas do sintético ficam no topo dos três rankings, em todas as redes;
  4. Borda e média de posições dão a mesma ordem quando os algoritmos têm as mesmas variáveis, e se separam quando não;
  5. entrada inválida é recusada; a gravação sai junto com a rede e é reprodutível.
"""
import numpy as np
import pandas as pd
import pytest

from experimentos.previsao_t1 import contrato as C
from experimentos.previsao_t1 import rankings as K
from experimentos.previsao_t1 import redes as R
from experimentos.previsao_t1 import sintetico as S


@pytest.fixture(scope="module")
def imp():
    return S.gerar_importancias(C.preditores(S.gerar_pares(0)), 0)


@pytest.fixture(scope="module")
def redes(imp):
    return R.montar_redes(imp)


@pytest.fixture(scope="module")
def rankings(redes):
    return K.montar_rankings(redes)


def rede(pesos: dict[str, dict[str, float]]) -> pd.DataFrame:
    """Uma rede à mão: {algoritmo: {variavel: peso}}, no recorte expansiva_2016, AF, com histórico."""
    linhas = [{"recorte": "expansiva_2016", "ano_validacao": 2016, "etapa": "AF", "historico": 1, "algoritmo": a,
               "variavel": v, "n_sementes": 1, "importancia_media": w, "importancia_truncada": w,
               "soma_algoritmo": 1.0, "peso": w, "supera_persistencia": 1}
              for a, vs in pesos.items() for v, w in vs.items()]
    return pd.DataFrame(linhas, columns=R.COLUNAS_REDES)


def valor(rk, agregador, variavel):
    sel = rk[(rk["agregador"] == agregador) & (rk["variavel"] == variavel)]
    assert len(sel) == 1
    return sel.iloc[0]


# ------------------------------------------------------------------ 1. estrutura
def test_mesma_estrutura_para_os_tres(redes, rankings):
    assert list(rankings.columns) == K.COLUNAS_RANKINGS
    assert set(rankings["agregador"]) == set(K.AGREGADORES)
    for (rec, et, hist), g in redes.groupby(R.REDE):
        sel = rankings[(rankings["recorte"] == rec) & (rankings["etapa"] == et) & (rankings["historico"] == hist)]
        for agregador in K.AGREGADORES:
            assert set(sel.loc[sel["agregador"] == agregador, "variavel"]) == set(g["variavel"])
    assert not rankings.duplicated([*R.REDE, "agregador", "variavel"]).any()
    assert rankings["posicao"].min() == 1


# ------------------------------------------------------------------ 2. as contas, à mão
def test_contas_numa_rede_feita_a_mao():
    """ridge: a 0,6 · b 0,3 · c 0,1; forest: a 0,5 · b 0,1 · c 0,4."""
    rk = K.montar_rankings(rede({"ridge": {"a": 0.6, "b": 0.3, "c": 0.1},
                                 "random_forest": {"a": 0.5, "b": 0.1, "c": 0.4}}))
    assert valor(rk, "grau_ponderado", "a")["valor"] == pytest.approx(1.1)
    assert valor(rk, "grau_ponderado", "c")["valor"] == pytest.approx(0.5)
    assert valor(rk, "grau_ponderado", "b")["valor"] == pytest.approx(0.4)
    # posições: ridge a1 b2 c3; forest a1 c2 b3 → Borda (3 − posição): a 2+2, b 1+0, c 0+1
    assert [valor(rk, "borda", v)["valor"] for v in "abc"] == [4, 1, 1]
    assert valor(rk, "media_posicoes", "a")["valor"] == 1.0
    assert valor(rk, "media_posicoes", "b")["valor"] == valor(rk, "media_posicoes", "c")["valor"] == 2.5
    # posição final: grau a, c, b; Borda e média com b e c empatados em 2
    assert [valor(rk, "grau_ponderado", v)["posicao"] for v in "acb"] == [1, 2, 3]
    assert [valor(rk, "borda", v)["posicao"] for v in "abc"] == [1, 2, 2]
    assert [valor(rk, "media_posicoes", v)["posicao"] for v in "abc"] == [1, 2, 2]


def test_pesos_iguais_dividem_a_posicao():
    """Num algoritmo, b e c com o mesmo peso ficam ambos na posição 2,5."""
    rk = K.montar_rankings(rede({"ridge": {"a": 0.5, "b": 0.25, "c": 0.25}}))
    assert valor(rk, "media_posicoes", "b")["valor"] == valor(rk, "media_posicoes", "c")["valor"] == 2.5
    assert valor(rk, "borda", "b")["valor"] == pytest.approx(0.5)


def test_algoritmo_sem_nenhum_peso_nao_desempata_nada():
    rk = K.montar_rankings(rede({"ridge": {"a": 0.7, "b": 0.3}, "random_forest": {"a": 0.0, "b": 0.0}}))
    assert valor(rk, "grau_ponderado", "a")["posicao"] == 1
    assert valor(rk, "borda", "a")["valor"] == pytest.approx(1.5)        # 1 (ridge) + 0,5 (forest, empate)


# ------------------------------------------------------------------ 3. sanidade no sintético
@pytest.mark.parametrize("agregador", K.AGREGADORES)
def test_plantadas_no_topo_dos_tres_rankings(rankings, agregador):
    sel = rankings[rankings["agregador"] == agregador]
    for chave, g in sel.groupby(R.REDE):
        esperadas = set(S.PLANTADAS) & set(g["variavel"])
        assert esperadas, chave
        topo = set(g.nsmallest(len(esperadas), "posicao")["variavel"])
        assert topo == esperadas, (agregador, chave)
        # plantadas podem empatar entre si (ex.: dois algoritmos com a ordem trocada), nunca com uma de ruído
        assert g.loc[~g["variavel"].isin(esperadas), "posicao"].min() > len(esperadas), (agregador, chave)


# ------------------------------------------------------------------ 4. Borda × média de posições
def test_borda_e_media_dao_a_mesma_ordem_com_o_mesmo_x(rankings):
    b = rankings[rankings["agregador"] == "borda"].set_index([*R.REDE, "variavel"])["posicao"]
    m = rankings[rankings["agregador"] == "media_posicoes"].set_index([*R.REDE, "variavel"])["posicao"]
    pd.testing.assert_series_equal(b.sort_index(), m.sort_index(), check_names=False)


def test_borda_e_media_se_separam_com_x_diferentes():
    """ridge vê só a e b; forest vê a, b, c, d, e. Com X diferentes, os pontos de Borda dependem de quantas variáveis
    cada algoritmo viu, e a ordem deixa de ser a da média de posições."""
    rk = K.montar_rankings(rede({"ridge": {"a": 0.7, "b": 0.3},
                                 "random_forest": {"b": 0.4, "c": 0.3, "d": 0.2, "e": 0.1, "a": 0.0}}))
    # ridge: a1 b2 → a 1, b 0 · forest: b1 c2 d3 e4 a5 → b 4, c 3, d 2, e 1, a 0
    assert {v: valor(rk, "borda", v)["valor"] for v in "abcde"} == {"a": 1, "b": 4, "c": 3, "d": 2, "e": 1}
    assert {v: valor(rk, "media_posicoes", v)["valor"] for v in "abcde"} == {"a": 3, "b": 1.5, "c": 2, "d": 3,
                                                                             "e": 4}
    # Borda: a empata com e (posição 4); média: a empata com d (posição 3)
    assert valor(rk, "borda", "a")["posicao"] == valor(rk, "borda", "e")["posicao"] == 4
    assert valor(rk, "media_posicoes", "a")["posicao"] == valor(rk, "media_posicoes", "d")["posicao"] == 3


# ------------------------------------------------------------------ 5. entrada e saída
@pytest.mark.parametrize("quebra", ["coluna", "peso", "soma", "repetida"])
def test_redes_invalidas_sao_recusadas(redes, quebra):
    r = redes.copy()
    if quebra == "coluna":
        r = r.drop(columns=["peso"])
    elif quebra == "peso":
        r.loc[r.index[0], "peso"] = 1.5
    elif quebra == "soma":
        r["peso"] = r["peso"] / 2
    else:
        r = pd.concat([r, r.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError):
        K.montar_rankings(r)


def test_rodar_das_redes_grava_os_rankings(tmp_path, imp, rankings):
    R.rodar(imp, tmp_path / "a")
    R.rodar(imp, tmp_path / "b")
    a = (tmp_path / "a" / "rankings.csv").read_bytes()
    assert a == (tmp_path / "b" / "rankings.csv").read_bytes() and b"\r\n" not in a
    relido = pd.read_csv(tmp_path / "a" / "rankings.csv")
    assert np.allclose(relido["valor"], rankings["valor"]) and (relido["posicao"] == rankings["posicao"]).all()


def test_linha_de_comando(tmp_path, redes):
    C.gravar(redes, tmp_path / "redes.csv")
    K.main(["--redes", str(tmp_path / "redes.csv"), "--saida", str(tmp_path / "saida")])
    relido = pd.read_csv(tmp_path / "saida" / "rankings.csv")
    assert set(relido["agregador"]) == set(K.AGREGADORES)
