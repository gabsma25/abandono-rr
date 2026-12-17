"""Erro das N primeiras variáveis da centralidade (H.5, issue #64).

Rankings e pares pequenos montados à mão; nenhum dado real é lido.
  1. a escolha do top-N: valor decrescente, empate desfeito pelo nome, completar com zeros em ordem alfabética;
  2. o ranking que prevê Y vem do recorte de Y − 1, e o teste final não entra;
  3. a fonte "todas" usa os mesmos anos de treino e as mesmas linhas da validação do modelos.py;
  4. a conferência contra o metricas.csv recusa divergência; a gravação nunca vai para saida/real/.
"""
import numpy as np
import pandas as pd
import pytest

from experimentos.previsao_t1 import modelos as M
from experimentos.previsao_t1 import recortes as R
from experimentos.previsao_t1 import sintetico as S
from experimentos.previsao_t1 import topn_centralidade as T


def s(d):
    return pd.Series(d, dtype=float)


# ---------- 1. top-N

def test_top_n_ordena_pelo_valor():
    assert T.top_n(s({"a": 0.1, "b": 0.5, "c": 0.3, "d": 0.2}), 2) == (["b", "c"], 0)


def test_empate_no_valor_se_desfaz_pelo_nome():
    assert T.top_n(s({"zeta": 0.4, "alfa": 0.4, "meio": 0.4, "x": 0.9}), 3) == (["x", "alfa", "meio"], 0)


def test_completa_com_zeros_em_ordem_alfabetica_e_conta():
    vars_, comp = T.top_n(s({"d": 0.0, "b": 0.7, "c": 0.0, "a": 0.0, "e": 0.2}), 4)
    assert vars_ == ["b", "e", "a", "c"] and comp == 2


def test_ranking_todo_zero_vira_ordem_alfabetica():
    assert T.top_n(s({"c": 0.0, "a": 0.0, "b": 0.0}), 2) == (["a", "b"], 2)


def test_top_n_recusa_n_grande_e_valor_negativo():
    with pytest.raises(ValueError):
        T.top_n(s({"a": 1.0}), 2)
    with pytest.raises(ValueError):
        T.top_n(s({"a": -0.1, "b": 1.0}), 1)


# ---------- 2. o ranking vem de Y − 1

def test_ranking_de_y_vem_do_recorte_de_y_menos_1():
    assert T.recorte_do_ranking(2014) == "deslizante_k3_2013"
    assert T.recorte_do_ranking(2023) == "deslizante_k3_2022"
    assert T.ANOS_Y == tuple(range(2014, 2024))
    assert R.ANO_T_TESTE_FINAL not in T.ANOS_Y


@pytest.fixture(scope="module")
def pares():
    return S.gerar_pares(0)


def valores_a_mao(pares, recorte_bom, recorte_ruim, etapa):
    """Rankings à mão: no recorte de Y − 1 a 1ª variável de toda fonte é `bom`; num recorte errado, é `ruim`."""
    linhas = []
    for h in (1, 0):
        todas = M.preditores(pares, bool(h))
        for rid, topo in ((recorte_bom, todas[0]), (recorte_ruim, todas[-1])):
            for f in T.FONTES:
                for v in todas:
                    linhas.append({"recorte": rid, "etapa": etapa, "historico": h, "fonte": f, "variavel": v,
                                   "valor": 1.0 if v == topo else 0.0})
    return pd.DataFrame(linhas)


def test_rodar_usa_o_ranking_de_y_menos_1(pares, monkeypatch):
    recs = T.recortes_k3(pares)
    y = sorted(recs)[1]
    etapa = sorted(pares["etapa"].unique())[0]
    vistas = []
    real = T.ajustar_prever
    monkeypatch.setattr(T, "ajustar_prever", lambda tr, co, cols, av: vistas.append(list(cols)) or real(tr, co, cols, av))
    v = valores_a_mao(pares, T.recorte_do_ranking(y), f"deslizante_k3_{y}", etapa)
    e = T.rodar(pares, v, anos=(y,), etapas=(etapa,), historicos=(1,), ns=(1,), avaliadores=("ridge",),
                fontes=(T.PRINCIPAL,), log=lambda *_: None)
    todas = M.preditores(pares, True)
    assert vistas == [todas, [todas[0]]]               # "todas" e depois o top-1 do recorte de Y − 1
    linha = e[e["fonte_ranking"] == T.PRINCIPAL].iloc[0]
    assert linha["recorte_ranking"] == f"deslizante_k3_{y - 1}" and linha["n_completadas"] == 0
    assert set(e["fonte_ranking"]) == {T.PRINCIPAL, T.TODAS, T.PERSISTENCIA}
    assert e.loc[e["fonte_ranking"] == T.PERSISTENCIA, "avaliador"].isna().all()
    assert e.loc[e["fonte_ranking"] != T.PRINCIPAL, "N"].isna().all()


def test_teste_final_nao_entra(pares):
    with pytest.raises(R.RecorteInvalido):
        T.rodar(pares, pd.DataFrame(columns=["recorte", "etapa", "historico", "fonte", "variavel", "valor"]),
                anos=(R.ANO_T_TESTE_FINAL,), log=lambda *_: None)


# ---------- 3. "todas" = o modelo do modelos.py

def test_todas_reproduz_o_modelos_py(pares):
    recs = T.recortes_k3(pares)
    y = sorted(recs)[0]
    etapa = sorted(pares["etapa"].unique())[0]
    v = valores_a_mao(pares, T.recorte_do_ranking(y), "outro", etapa)
    e = T.rodar(pares, v, anos=(y,), etapas=(etapa,), historicos=(1, 0), ns=(1,), avaliadores=("ridge",),
                fontes=(T.PRINCIPAL,), log=lambda *_: None)
    met = M.avaliar(pares, [recs[y]], algoritmos=("ridge",), etapas=[etapa])
    met = met[met["algoritmo"] == "ridge"].rename(columns={"algoritmo": "avaliador"})
    c = T.conferir_todas(e, met)
    assert len(c) == 2 and (c["diferenca"] < 1e-12).all()
    pers = met.merge(e[e["fonte_ranking"] == T.PERSISTENCIA], on=["etapa", "historico"])
    assert np.allclose(pers["mae_persistencia"], pers["mae_y"])


# ---------- 4. critério dos 60% (H.5)

def erros_a_mao():
    """Um grupo, 5 anos. grau_posicao contra ridge: MAE menor em 3 anos, empate em 1, maior em 1 → placar 0,7 e média
    menor → vence. Contra random_forest: 2 vitórias e 1 empate em 5 → placar 0,5 → não vence."""
    gp = [1.0, 1.0, 1.0, 2.0, 2.0]
    rd = [2.0, 2.0, 2.0, 2.0, 1.5]
    rf = [1.1, 1.1, 0.9, 2.0, 1.9]
    linhas = []
    for fonte, maes in (("grau_posicao", gp), ("ridge", rd), ("random_forest", rf)):
        for y, m in zip(range(2014, 2019), maes):
            linhas.append({"etapa": "AF", "historico": 1, "ano_previsto": y, "fonte_ranking": fonte,
                           "avaliador": "ridge", "N": 10, "mae": m, "rmse": m})
    return pd.DataFrame(linhas)


def test_criterio_dos_60_por_cento_com_empate_valendo_meio():
    c = T.comparacao(erros_a_mao(), fontes=("grau_posicao",), individuais=("ridge", "random_forest"))
    c = c.set_index("individual")
    assert c.loc["ridge", "placar_mae"] == pytest.approx(0.7) and c.loc["ridge", "vence"] == 1
    assert c.loc["random_forest", "placar_mae"] == pytest.approx(0.5) and c.loc["random_forest", "vence"] == 0
    v = T.veredito(c.reset_index())
    assert v.iloc[0]["n_vencidos"] == 1 and v.iloc[0]["veredito"] == "EM PARTE" and v.iloc[0]["principal"] == 1


def test_veredito_erra_menos_e_nao_erra_menos():
    c = pd.DataFrame({"etapa": "AF", "historico": 1, "avaliador": "ridge", "N": 5, "fonte": "grau_posicao",
                      "individual": ["a", "b"], "vence": [1, 1]})
    assert T.veredito(c).iloc[0]["veredito"] == "ERRA MENOS"
    c["vence"] = 0
    assert T.veredito(c).iloc[0]["veredito"] == "NÃO ERRA MENOS"


def test_placar_conta_os_grupos_por_veredito():
    v = pd.DataFrame({"fonte": ["grau_posicao"] * 3, "veredito": ["EM PARTE", "EM PARTE", "NÃO ERRA MENOS"]})
    p = T.placar(v).iloc[0]
    assert (p["n_grupos"], p["erra_menos"], p["em_parte"], p["nao_erra_menos"]) == (3, 0, 2, 1)


# ---------- 5. conferência e gravação

def test_conferir_recusa_divergencia():
    e = pd.DataFrame({"fonte_ranking": [T.TODAS], "ano_previsto": [2015], "etapa": ["AF"], "historico": [1],
                      "avaliador": ["ridge"], "mae": [1.0]})
    m = pd.DataFrame({"recorte": ["deslizante_k3_2015"], "etapa": ["AF"], "historico": [1], "algoritmo": ["ridge"],
                      "mae": [1.1]})
    with pytest.raises(ValueError, match="não reproduz"):
        T.conferir_todas(e, m)


def test_gravar_recusa_saida_real(tmp_path):
    e = pd.DataFrame(columns=T.COLUNAS)
    with pytest.raises(ValueError, match="saida/real"):
        T.gravar(e, T.REAL / "x" / "topn_erros.csv", "# teste")
    p = T.gravar(e, tmp_path / "topn_erros.csv", "# teste")
    assert p.read_text(encoding="utf-8").startswith("# teste\n")
