"""Rede bipartida algoritmo–variável por recorte (issue #20, R2a).

Só o `importancias.csv` sintético e tabelas pequenas montadas à mão; nenhum dado real é lido.
  1. uma rede por recorte × etapa × histórico, com todas as variáveis de cada modelo, e pesos que somam 1;
  2. a ordem dos passos: média das sementes, depois truncamento, depois normalização dentro de algoritmo × recorte;
  3. a normalização não depende da escala do algoritmo, e um recorte não interfere no outro;
  4. o supera_persistencia não muda nenhum peso;
  5. no sintético, as plantadas têm os maiores pesos em todas as redes;
  6. entrada fora do contrato é recusada; a gravação é reprodutível.
"""
import numpy as np
import pandas as pd
import pytest

from experimentos.previsao_t1 import contrato as C
from experimentos.previsao_t1 import redes as R
from experimentos.previsao_t1 import sintetico as S


@pytest.fixture(scope="module")
def imp():
    return S.gerar_importancias(C.preditores(S.gerar_pares(0)), 0)


@pytest.fixture(scope="module")
def redes(imp):
    return R.montar_redes(imp)


def tabela(linhas):
    """importancias.csv à mão: linhas (algoritmo, historico, recorte, semente, variavel, importancia)."""
    df = pd.DataFrame(linhas, columns=["algoritmo", "historico", "recorte", "semente", "variavel", "importancia"])
    df["ano_validacao"] = df["recorte"].str[-4:].astype("int64")
    df["etapa"] = "AF"
    df["supera_persistencia"] = 1
    df["importancia"] = df["importancia"].astype("float64")
    for c in ("algoritmo", "recorte", "etapa", "variavel"):
        df[c] = df[c].astype("string")
    return df[C.COLUNAS_IMPORTANCIAS]


def peso(redes, algoritmo, variavel, recorte="expansiva_2016"):
    sel = redes[(redes["algoritmo"] == algoritmo) & (redes["variavel"] == variavel) & (redes["recorte"] == recorte)]
    assert len(sel) == 1
    return float(sel["peso"].iloc[0])


# ------------------------------------------------------------------ 1. estrutura
def test_uma_rede_por_recorte_etapa_historico(imp, redes):
    esperado = imp[["recorte", "etapa", "historico"]].drop_duplicates()
    assert redes.groupby(R.REDE).ngroups == len(esperado)
    assert list(redes.columns) == R.COLUNAS_REDES
    assert not redes.duplicated([*R.MODELO, "variavel"]).any()


def test_todas_as_variaveis_do_modelo_ficam(imp, redes):
    """Regra 7: as variáveis de peso 0 também são reportadas."""
    for chave, g in imp.groupby(C.GRUPO_MODELO):
        alg, hist, rec, et = chave
        r = redes[(redes["algoritmo"] == alg) & (redes["historico"] == hist) & (redes["recorte"] == rec)
                  & (redes["etapa"] == et)]
        assert set(r["variavel"]) == set(g["variavel"]), chave
    assert (redes["peso"] == 0).any()


def test_pesos_somam_um_por_algoritmo(redes):
    soma = redes.groupby(R.MODELO)["peso"].sum()
    assert np.allclose(soma, 1.0)
    assert (redes["peso"] >= 0).all() and (redes["peso"] <= 1).all()


def test_rede_sem_historico_nao_tem_historico(redes):
    assert not redes.loc[redes["historico"] == 0, "variavel"].isin(C.HISTORICO).any()


def test_matriz_de_adjacencia(redes):
    m = R.matriz(redes, "expansiva_2016", "AF", 1)
    assert set(m.index) == {"ridge", "random_forest"}
    assert np.allclose(m.sum(axis=1), 1.0)
    with pytest.raises(KeyError):
        R.matriz(redes, "expansiva_1999", "AF", 1)


# ------------------------------------------------------------------ 2. a ordem dos passos
def test_media_das_sementes_antes_do_truncamento():
    """Sementes +0,3 e −0,1: a média (0,1) é positiva e fica. Truncar antes daria 0,15; a média, 0,1."""
    r = R.montar_redes(tabela([
        ("ridge", 1, "expansiva_2016", 0, "abandono_tm1", 0.3),
        ("ridge", 1, "expansiva_2016", 1, "abandono_tm1", -0.1),
        ("ridge", 1, "expansiva_2016", 0, "dim_iib_prop", 0.1),
        ("ridge", 1, "expansiva_2016", 1, "dim_iib_prop", 0.1),
    ]))
    assert r["importancia_media"].tolist() == pytest.approx([0.1, 0.1])
    assert peso(r, "ridge", "abandono_tm1") == pytest.approx(0.5)


def test_negativo_vira_zero_e_nao_tira_peso_das_outras():
    r = R.montar_redes(tabela([
        ("ridge", 1, "expansiva_2016", 0, "abandono_tm1", 0.6),
        ("ridge", 1, "expansiva_2016", 0, "dim_iib_prop", 0.2),
        ("ridge", 1, "expansiva_2016", 0, "iep_internet", -0.4),
    ]))
    assert peso(r, "ridge", "iep_internet") == 0.0
    assert peso(r, "ridge", "abandono_tm1") == pytest.approx(0.75)
    assert peso(r, "ridge", "dim_iib_prop") == pytest.approx(0.25)


def test_modelo_sem_nenhuma_importancia_fica_com_pesos_zero():
    r = R.montar_redes(tabela([
        ("ridge", 1, "expansiva_2016", 0, "abandono_tm1", -0.2),
        ("ridge", 1, "expansiva_2016", 0, "dim_iib_prop", 0.0),
        ("random_forest", 1, "expansiva_2016", 0, "abandono_tm1", 1.0),
        ("random_forest", 1, "expansiva_2016", 0, "dim_iib_prop", 1.0),
    ]))
    ridge = r[r["algoritmo"] == "ridge"]
    assert (ridge["peso"] == 0).all() and (ridge["soma_algoritmo"] == 0).all()
    assert peso(r, "random_forest", "abandono_tm1") == pytest.approx(0.5)


# ------------------------------------------------------------------ 3. escala e independência
def test_normalizacao_nao_depende_da_escala_do_algoritmo(imp, redes):
    escalada = imp.assign(importancia=np.where(imp["algoritmo"] == "random_forest",
                                               imp["importancia"] * 10, imp["importancia"]))
    pd.testing.assert_series_equal(R.montar_redes(escalada)["peso"], redes["peso"])


def test_um_recorte_nao_mexe_no_outro(imp, redes):
    outro = imp.assign(importancia=np.where(imp["recorte"] == "expansiva_2015",
                                            imp["importancia"] + 5.0, imp["importancia"]))
    novo = R.montar_redes(outro)
    fora = redes["recorte"] != "expansiva_2015"
    pd.testing.assert_frame_equal(novo[fora], redes[fora])
    assert not novo.loc[~fora, "peso"].equals(redes.loc[~fora, "peso"])


# ------------------------------------------------------------------ 4. supera_persistencia não filtra
def test_supera_persistencia_nao_muda_peso(imp, redes):
    invertida = imp.assign(supera_persistencia=1 - imp["supera_persistencia"])
    novo = R.montar_redes(invertida)
    pd.testing.assert_series_equal(novo["peso"], redes["peso"])
    assert len(novo) == len(redes)
    assert (novo["supera_persistencia"] == 1 - redes["supera_persistencia"]).all()


# ------------------------------------------------------------------ 5. sanidade no sintético
def test_plantadas_tem_os_maiores_pesos(redes):
    for chave, g in redes.groupby(R.MODELO):
        plantadas = g[g["variavel"].isin(list(S.PLANTADAS))]["peso"]
        ruido = g[~g["variavel"].isin(list(S.PLANTADAS))]["peso"]
        assert len(plantadas) and plantadas.min() > ruido.max(), chave


# ------------------------------------------------------------------ 6. entrada e saída
def test_entrada_fora_do_contrato_e_recusada(imp):
    with pytest.raises(C.ContratoInvalido):
        R.montar_redes(imp.drop(columns=["semente"]))


def test_rodar_grava_e_e_reprodutivel(tmp_path, imp, redes):
    R.rodar(imp, tmp_path / "a")
    R.rodar(imp, tmp_path / "b")
    a = (tmp_path / "a" / "redes.csv").read_bytes()
    assert a == (tmp_path / "b" / "redes.csv").read_bytes() and b"\r\n" not in a
    relida = pd.read_csv(tmp_path / "a" / "redes.csv")
    assert np.allclose(relida["peso"], redes["peso"])


def test_linha_de_comando(tmp_path, imp):
    C.gravar(imp, tmp_path / "importancias.csv")
    R.main(["--importancias", str(tmp_path / "importancias.csv"), "--saida", str(tmp_path / "saida")])
    assert (tmp_path / "saida" / "redes.csv").exists()
