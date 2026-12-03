"""Pares reais do dataset v0.2.0 e o fluxo da amostra (issue #17, D2a).

Lê o dataset versionado (`dataset/escolas_rr_v0.2.0.csv`) e confere que o `dados.py`:
  1. grava um `pares.csv` que segue o contrato (#15) e sobrevive a gravar e reler, byte a byte reprodutível;
  2. não deixa entrar nenhuma coluna de t+1, nenhuma `_zano`, nenhuma taxa de t nem as três do histórico juntas;
  3. copia os valores do dataset sem mudar nenhum (ausente continua ausente, regra 8) e usa os tipos do contrato;
  4. escolhe linhas e colunas sem olhar o valor do desfecho (regra 7);
  5. tem um fluxo da amostra que fecha a conta, etapa por etapa.
Nenhum teste imprime ou compara estatística do desfecho.
"""
import numpy as np
import pandas as pd
import pytest

from experimentos.previsao_t1 import contrato as C
from experimentos.previsao_t1 import dados as D


@pytest.fixture(scope="module")
def dataset():
    return D.ler_dataset()


@pytest.fixture(scope="module")
def pares(dataset):
    return D.montar_pares(dataset)


@pytest.fixture(scope="module")
def fluxo(dataset):
    return D.fluxo(dataset)


# ------------------------------------------------------------------ 1. contrato e arquivo
def test_pares_segue_o_contrato(pares):
    C.validar_pares(pares)
    assert set(pares["etapa"]) == {"AF", "EM"}


def test_gravar_reler_e_reprodutivel(tmp_path):
    D.main(["--saida", str(tmp_path / "a")])
    D.main(["--saida", str(tmp_path / "b")])
    for nome in ("pares.csv", "fluxo_amostra.csv", "colunas_pares.csv"):
        a, b = (tmp_path / p / nome for p in ("a", "b"))
        assert a.read_bytes() == b.read_bytes(), nome
        assert b"\r\n" not in a.read_bytes(), nome
    relido = C.ler_pares(tmp_path / "a" / "pares.csv")          # ler_pares já valida
    assert relido["co_entidade"].dtype == "string"


def test_chave_unica_e_ano_alvo(pares):
    assert not pares.duplicated(C.CHAVE_PARES).any()
    assert (pares["ano_alvo"] == pares["ano"] + 1).all()
    assert pares[C.ALVO].notna().all()


# ------------------------------------------------------------------ 2. nada do futuro nem padronizado com todos
def test_nenhuma_coluna_de_t1_nem_zano_entre_os_preditores(pares):
    pred = C.preditores(pares)
    assert not [c for c in pred if c.endswith("_t1") or "_zano" in c or c in C.NAO_PREDITORAS]
    assert not set(C.TAXAS_DE_T) & set(pares.columns), "taxas de t: não publicadas no começo de t+1"
    assert not all(c in pred for c in C.HISTORICO), "as três do histórico juntas são colineares"
    assert C.PERSISTENCIA in pred


def test_colunas_fixadas_pelas_regras(dataset, pares):
    """Toda explicativa do dicionário entra, menos as _zano, as taxas de t e o abandono_tm2; nada de fora entra."""
    col = D.colunas()
    assert col["coluna"].tolist() == dataset.columns.tolist()
    explicativas = set(col.loc[col["papel_no_dataset"] == "explicativa", "coluna"])
    fora = {c for c in explicativas if "_zano" in c} | set(C.TAXAS_DE_T) | {D.HISTORICO_REDUNDANTE}
    assert set(C.preditores(pares)) == explicativas - fora
    assert set(col.loc[col["uso_no_pares"] == "preditora", "coluna"]) == set(C.preditores(pares))
    assert col["motivo"].str.strip().ne("").all()


# ------------------------------------------------------------------ 3. valores e tipos
def test_valores_iguais_aos_do_dataset(dataset, pares):
    """Cada célula do pares.csv é a do dataset na mesma chave: nada recalculado, ausente continua vazio. Só o tipo
    muda (contrato.aplicar_tipos)."""
    m = pares[C.CHAVE_PARES].merge(dataset, on=C.CHAVE_PARES, how="left", validate="1:1")
    m = C.aplicar_tipos(m[pares.columns].astype({"ano": "int64", "ano_alvo": "int64"}))
    for c in pares.columns:
        pd.testing.assert_series_equal(pares[c], m[c], check_names=False, obj=c)
        assert pares[c].isna().sum() == m[c].isna().sum(), c


def test_tipos_do_contrato(pares):
    """Os tipos do contrato (exceção declarada à regra 9): números float64 com NaN, anos int64, texto como texto."""
    assert pares["co_entidade"].dtype == "string" and pares["etapa"].dtype == "string"
    assert pares["ano"].dtype == "int64" and pares["ano_alvo"].dtype == "int64"
    for c in [C.ALVO, *C.preditores(pares)]:
        uni = D.UNIDADE[c]
        if uni == "0/1" or uni in D.DECIMAL:
            assert pares[c].dtype == np.float64, c
        else:
            assert pares[c].dtype == "string", c


# ------------------------------------------------------------------ 4. a escolha não olha o desfecho
def test_linhas_e_colunas_nao_dependem_do_valor_do_desfecho(dataset, pares):
    """Com outros valores no desfecho (mesmas posições vazias), saem as mesmas linhas e as mesmas colunas."""
    outro = dataset.copy()
    tem = outro[C.ALVO].notna()
    rng = np.random.default_rng(0)
    outro.loc[tem, C.ALVO] = pd.array(rng.uniform(0, 100, int(tem.sum())).round(1), dtype="Float64")
    p2 = D.montar_pares(outro)
    assert p2.columns.tolist() == pares.columns.tolist()
    pd.testing.assert_frame_equal(p2[C.CHAVE_PARES], pares[C.CHAVE_PARES])


# ------------------------------------------------------------------ 5. fluxo da amostra
def test_fluxo_fecha_a_conta(dataset, pares, fluxo):
    assert fluxo.columns.tolist() == D.COLUNAS_FLUXO
    for etapa, g in fluxo.groupby("etapa"):
        g = g.sort_values("ordem")
        assert g["passo"].tolist() == ["dataset", *D.MOTIVOS, "pares"]
        assert g["linhas"].iloc[0] == int((dataset["etapa"] == etapa).sum())
        assert (g["linhas"].diff().iloc[1:] == -g["linhas_excluidas"].iloc[1:]).all()
        assert g["linhas"].iloc[-1] == int((pares["etapa"] == etapa).sum())
        assert (g["linhas_rural"] + g["linhas_urbana"] == g["linhas"]).all()
    assert fluxo.loc[fluxo["passo"] == "pares", "linhas"].sum() == len(pares)


def test_motivos_de_exclusao(dataset, pares):
    motivo = D._motivo_exclusao(dataset)
    assert motivo.isna().sum() == len(pares)
    ultimo = dataset["ano"].max()
    assert (motivo[dataset["ano"] == ultimo] == "desfecho_nao_publicado").all()
    assert not (pares["ano"] == ultimo).any()
    assert (dataset.loc[motivo == "sem_registro_t1", "ano_alvo"].isna()).all()
    assert (dataset.loc[motivo == "sem_abandono_t1", "ano_alvo"].notna()).all()
    assert (dataset.loc[motivo.notna(), C.ALVO].isna()).all(), "só sai linha sem desfecho"
