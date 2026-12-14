"""Contratos `pares.csv` e `importancias.csv` e o gerador sintético (issue #15, R0a).

Só dados sintéticos e os exemplos do CONTRATO.md; nenhum dado real é lido.
  1. os exemplos do CONTRATO.md passam no validador, e as colunas do contrato estão no texto;
  2. o sintético segue o contrato, é reprodutível e sobrevive a gravar e reler com os mesmos tipos;
  3. os efeitos plantados aparecem nos pares e as importâncias falsas põem as plantadas no topo;
  4. cada violação do contrato é denunciada, pelo motivo certo e só por ele.
"""
import io
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from experimentos.previsao_t1 import contrato as C
from experimentos.previsao_t1 import sintetico as S

RAIZ = Path(__file__).resolve().parents[1]
TEXTO = (RAIZ / "experimentos" / "previsao_t1" / "CONTRATO.md").read_text(encoding="utf-8")
EXEMPLOS = re.findall(r"```csv\n(.*?)```", TEXTO, flags=re.DOTALL)
DICIONARIO = (RAIZ / "dataset" / "DICIONARIO.md").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def pares():
    return S.gerar_pares(0)


@pytest.fixture(scope="module")
def imp(pares):
    return S.gerar_importancias(C.preditores(pares), 0)


# ------------------------------------------------------------------ 1. o texto e o código dizem o mesmo
def test_exemplos_do_contrato_passam():
    assert len(EXEMPLOS) == 2, "o CONTRATO.md deve ter um exemplo de cada arquivo"
    pares = C.ler_pares(io.StringIO(EXEMPLOS[0]))
    C.ler_importancias(io.StringIO(EXEMPLOS[1]), C.preditores(pares))


@pytest.mark.parametrize("coluna", C.OBRIGATORIAS_PARES + C.COLUNAS_IMPORTANCIAS + list(C.HISTORICO)
                         + list(C.TAXAS_DE_T) + list(C.NAO_PREDITORAS) + list(C.PAR_RECONSTROI_TM1))
def test_colunas_do_contrato_estao_no_texto(coluna):
    assert f"`{coluna}`" in TEXTO


@pytest.mark.parametrize("coluna", C.OBRIGATORIAS_PARES + list(C.HISTORICO) + list(C.TAXAS_DE_T)
                         + list(C.NAO_PREDITORAS))
def test_nomes_do_contrato_existem_no_dicionario(coluna):
    assert f"| `{coluna}` |" in DICIONARIO, f"{coluna} não está no dataset/DICIONARIO.md (regra 11)"


def test_aprovacao_tm1_e_declarada_coluna_futura():
    """A revisão do PR #24 (item 3): a única coluna do contrato fora do dicionário é declarada futura."""
    assert "| `aprovacao_tm1` |" not in DICIONARIO
    assert "aprovacao_tm1` é uma coluna futura" in TEXTO


def test_nomes_dos_pares_existem_no_dicionario(pares):
    for c in pares.columns:
        assert f"| `{c}` |" in DICIONARIO, f"{c} não está no dataset/DICIONARIO.md (regra 11)"


# ------------------------------------------------------------------ 2. o sintético segue o contrato
def test_sintetico_segue_o_contrato(pares, imp):
    C.validar_pares(pares)
    C.validar_importancias(imp, C.preditores(pares))
    assert set(pares["etapa"]) == {"AF", "EM"}
    assert set(C.preditores(pares)) == set(S.PLANTADAS) | set(S.RUIDO)
    assert C.PERSISTENCIA in S.PLANTADAS
    assert "abandono_t" in pares.columns and "abandono_t" not in C.preditores(pares)
    assert pares[list(S.RUIDO)].isna().any().any(), "o sintético deve ter vazios para exercitar a imputação"
    assert not pares["co_entidade"].str.startswith("14").any(), "código de escola sintético parece real"


def test_sintetico_tem_o_teste_final(pares):
    """t = 2024 (desfecho de 2025) existe, para o trancamento do teste final do recortes.py (#16)."""
    assert pares["ano"].max() == 2024 and pares["ano_alvo"].max() == 2025


def test_tipos_do_contrato(pares):
    assert pares["co_entidade"].dtype == "string" and pares["etapa"].dtype == "string"
    assert pares["ano"].dtype == np.int64 and pares["ano_alvo"].dtype == np.int64
    numericas = [c for c in pares.columns if c not in ("co_entidade", "etapa", "ano", "ano_alvo", "localizacao")]
    assert all(pares[c].dtype == np.float64 for c in numericas)


def test_sintetico_reprodutivel():
    pd.testing.assert_frame_equal(S.gerar_pares(3), S.gerar_pares(3))
    assert not S.gerar_pares(3).equals(S.gerar_pares(4))


def test_gravar_e_reler(tmp_path, pares, imp):
    S.main(["--semente", "0", "--saida", str(tmp_path)])
    relido = C.ler_pares(tmp_path / "pares.csv")
    pd.testing.assert_frame_equal(relido, pares)
    relida = C.ler_importancias(tmp_path / "importancias.csv", C.preditores(relido))
    pd.testing.assert_frame_equal(relida, imp)
    assert b"\r\n" not in (tmp_path / "pares.csv").read_bytes()


def test_cada_escola_segue_no_tempo(pares):
    """Como nos pares reais: o abandono_t do ano seguinte é o abandono_t1, e o abandono_tm1 é o abandono_t."""
    p = pares.sort_values(["co_entidade", "etapa", "ano"])
    seguinte = p.groupby(["co_entidade", "etapa"])[["abandono_t", "abandono_tm1"]].shift(-1)
    ok = seguinte["abandono_t"].notna()
    assert ok.any()
    assert (seguinte.loc[ok, "abandono_t"] == p.loc[ok, "abandono_t1"]).all()
    assert (seguinte.loc[ok, "abandono_tm1"] == p.loc[ok, "abandono_t"]).all()


# ------------------------------------------------------------------ 3. os efeitos plantados
@pytest.mark.parametrize("etapa", C.ETAPAS)
def test_efeitos_plantados_recuperados(pares, etapa):
    g = pares[pares["etapa"] == etapa].dropna()
    nomes = [*S.PLANTADAS, *S.RUIDO]
    X = np.column_stack([np.ones(len(g))] + [
        (g[c] == "Rural").to_numpy(float) if c == "localizacao" else g[c].to_numpy(float) for c in nomes])
    b = dict(zip(nomes, np.linalg.lstsq(X, g[C.ALVO].to_numpy(float), rcond=None)[0][1:]))
    for v, efeito in S.PLANTADAS.items():
        assert b[v] == pytest.approx(efeito, rel=0.25), v
    for v in S.RUIDO:
        assert abs(b[v]) < 0.4, v


def test_importancias_falsas_poem_as_plantadas_no_topo(imp):
    media = imp.groupby([*C.GRUPO_MODELO, "variavel"])["importancia"].mean().reset_index()
    for chave, g in media.groupby(C.GRUPO_MODELO):
        plantadas = g[g["variavel"].isin(list(S.PLANTADAS))]["importancia"]
        ruido = g[~g["variavel"].isin(list(S.PLANTADAS))]["importancia"]
        assert plantadas.min() > ruido.max(), chave
    assert (imp.loc[~imp["variavel"].isin(list(S.PLANTADAS)), "importancia"] < 0).any()


# ------------------------------------------------------------------ 4. violações denunciadas
def _com(p, col, valor):
    p[col] = valor


def _na_linha(p, i, col, valor):
    p.loc[p.index[i], col] = valor


VIOLACOES_PARES = {
    "co_entidade número": lambda p: _com(p, "co_entidade", p["co_entidade"].astype("int64")),
    "co_entidade inteiro em object": lambda p: _com(p, "co_entidade",
                                                    p["co_entidade"].astype("int64").astype(object)),
    "co_entidade curto": lambda p: _com(p, "co_entidade", p["co_entidade"].str[1:]),
    "ano_alvo errado": lambda p: _com(p, "ano_alvo", p["ano"] + 2),
    "etapa inválida": lambda p: _na_linha(p, 0, "etapa", "EF"),
    "chave repetida": lambda p: _na_linha(p, 1, ["ano", "ano_alvo"], p.loc[p.index[0], ["ano", "ano_alvo"]].to_numpy()),
    "alvo vazio": lambda p: _na_linha(p, 0, C.ALVO, np.nan),
    "alvo acima de 100": lambda p: _na_linha(p, 0, C.ALVO, 101.0),
    "alvo nullable": lambda p: _com(p, C.ALVO, p[C.ALVO].astype("Float64")),
    "persistência negativa": lambda p: _na_linha(p, 0, C.PERSISTENCIA, -1.0),
    "indicador Int8": lambda p: _com(p, "idp_biblioteca", p["idp_biblioteca"].astype("Int8")),
    "categoria com números em object": lambda p: _com(p, "localizacao", pd.Series([1] * len(p), dtype=object,
                                                                                   index=p.index)),
    "coluna de t+1": lambda p: _com(p, "alto_risco_t1", 0.0),
    "coluna _zano": lambda p: _com(p, "dim_iib_zano", 0.0),
    "identificação a mais": lambda p: _com(p, "co_municipio", "1400100"),
    "trio colinear do histórico": lambda p: (_com(p, "abandono_tm2", p["abandono_tm1"]),
                                             _com(p, "variacao_abandono_defasada", 0.0)),
    "aprovação e reprovação de t−1": lambda p: _com(p, "aprovacao_tm1", 100 - p["reprovacao_tm1"]),
    "preditor todo vazio": lambda p: _com(p, "iep_projetor", np.nan),
}


@pytest.mark.parametrize("nome", VIOLACOES_PARES)
def test_pares_violacao_denunciada(pares, nome):
    p = pares.copy()
    VIOLACOES_PARES[nome](p)
    with pytest.raises(C.ContratoInvalido) as e:
        C.validar_pares(p)
    assert len(e.value.problemas) == 1, e.value.problemas


@pytest.mark.parametrize("coluna", C.TAXAS_DE_T)
def test_taxas_de_t_ficam_no_arquivo_mas_fora_de_x(pares, coluna):
    """As três taxas de t juntas não somam problema: nenhuma é preditora (não publicadas no começo de t+1)."""
    p = pares.copy()
    p["reprovacao_t"] = 5.0
    p["aprovacao_t"] = 100 - p["reprovacao_t"] - p["abandono_t"]
    C.validar_pares(p)
    assert coluna not in C.preditores(p)


def test_pares_sem_coluna_obrigatoria(pares):
    with pytest.raises(C.ContratoInvalido, match="obrigatórias"):
        C.validar_pares(pares.drop(columns=[C.PERSISTENCIA]))


def test_pares_lista_todos_os_problemas(pares):
    p = pares.copy()
    p["ano_alvo"] = p["ano"] + 2
    p["dim_iib_zano"] = 0.0
    with pytest.raises(C.ContratoInvalido) as e:
        C.validar_pares(p)
    assert len(e.value.problemas) == 2


VIOLACOES_IMP = {
    "chave repetida": lambda i: pd.concat([i, i.iloc[[0]]], ignore_index=True),
    "supera muda entre sementes": lambda i: i.assign(supera_persistencia=i["semente"] % 2),
    "sem histórico com abandono_tm1": lambda i: i.assign(historico=1 - i["historico"]),
    "semente com variável a menos": lambda i: i.drop(i.index[(i["semente"] == 0)][:1]),
    "importância vazia": lambda i: i.assign(importancia=i["importancia"].where(i.index != 0)),
    "historico fora de 0/1": lambda i: i.assign(historico=i["historico"] * 2),
    "coluna a mais": lambda i: i.assign(mae=0.0),
    "dois anos num recorte": lambda i: i.assign(ano_validacao=np.where(
        i["etapa"] == "EM", i["ano_validacao"] + 1, i["ano_validacao"])),
    "taxa de t como variável": lambda i: i.assign(variavel=i["variavel"].replace("dim_idp_prop", "abandono_t")),
}


@pytest.mark.parametrize("nome", VIOLACOES_IMP)
def test_importancias_violacao_denunciada(pares, imp, nome):
    with pytest.raises(C.ContratoInvalido) as e:
        C.validar_importancias(VIOLACOES_IMP[nome](imp.copy()), C.preditores(pares))
    assert len(e.value.problemas) == 1, e.value.problemas


def test_importancias_variavel_fora_dos_pares(pares, imp):
    with pytest.raises(C.ContratoInvalido, match="não são preditoras"):
        C.validar_importancias(imp, [v for v in C.preditores(pares) if v != "iep_internet"])


# ------------------------------------------------------------------ cenários da baseline sintética (#37, PROTOCOLO F.3)
ALVOS_F3 = {"parelho": {"abandono_tm1": 1.1, "localizacao": 0.85, "dim_iib_prop": 0.6},
            "dificil": {"abandono_tm1": 0.65, "localizacao": 0.45, "dim_iib_prop": 0.85}}


@pytest.mark.parametrize("cenario", list(S.CENARIOS))
def test_cada_cenario_segue_o_contrato_e_o_gabarito_tem_3_plantadas(cenario):
    p = S.gerar_pares(0, cenario=cenario)
    C.validar_pares(p)
    assert set(C.preditores(p)) == set(S.PLANTADAS) | set(S.RUIDO)
    g = S.gabarito(cenario)
    assert list(g.columns) == ["variavel", "efeito_verdadeiro", "efeito_padronizado", "plantada"]
    assert len(g) == 7 and int(g["plantada"].sum()) == 3
    assert set(g.loc[g["plantada"] == 1, "variavel"]) == set(S.PLANTADAS)
    assert (g.loc[g["plantada"] == 0, ["efeito_verdadeiro", "efeito_padronizado"]] == 0).all().all()


def test_o_cenario_padrao_e_o_facil():
    pd.testing.assert_frame_equal(S.gerar_pares(2), S.gerar_pares(2, cenario="facil"))


@pytest.mark.parametrize("cenario", list(ALVOS_F3))
def test_efeitos_a_ate_10_por_cento_do_alvo_e_na_ordem(cenario):
    g = S.gabarito(cenario).set_index("variavel")["efeito_padronizado"]
    for v, alvo in ALVOS_F3[cenario].items():
        assert abs(g[v] - alvo) <= 0.1 * alvo, v
    ordem = sorted(ALVOS_F3[cenario], key=ALVOS_F3[cenario].get, reverse=True)
    assert list(g[ordem].sort_values(ascending=False).index) == ordem


@pytest.mark.parametrize("cenario", list(S.CENARIOS))
def test_menos_infraestrutura_basica_da_mais_abandono_em_todo_cenario(cenario):
    """O sentido do efeito da dim_iib_prop é o mesmo nos três cenários (sinal da F.3 corrigido em 2026-12-14)."""
    c = S.CENARIOS[cenario]
    baixa, alta = S._parcela_iib(c, np.array([0.0])), S._parcela_iib(c, np.array([1.0]))
    assert baixa[0] > alta[0]


@pytest.mark.parametrize("cenario, idp, reprovacao", [("facil", 0.0, 0.0), ("parelho", 0.5, 0.0),
                                                      ("dificil", 0.7, 0.5)])
def test_correlacao_do_ruido_com_as_plantadas(cenario, idp, reprovacao):
    p = S.gerar_pares(0, cenario=cenario)
    assert p["dim_idp_prop"].corr(p["dim_iib_prop"]) == pytest.approx(idp, abs=0.06)
    assert p["reprovacao_tm1"].corr(p["abandono_tm1"]) == pytest.approx(reprovacao, abs=0.06)


def test_linha_de_comando_grava_o_gabarito_do_cenario(tmp_path):
    S.main(["--cenario", "parelho", "--saida", str(tmp_path)])
    assert (tmp_path / "pares.csv").exists()
    assert int(pd.read_csv(tmp_path / "gabarito.csv")["plantada"].sum()) == 3
