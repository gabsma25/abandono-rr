"""Rede bipartida algoritmo–variável por recorte (issue #20, R2a).

Só o `importancias.csv` sintético e tabelas pequenas montadas à mão; nenhum dado real é lido.
  1. uma rede por recorte × etapa × histórico, com todas as variáveis de cada modelo, e pesos que somam 1;
  2. a ordem dos passos: média das sementes, depois truncamento, depois normalização dentro de algoritmo × recorte;
  3. a normalização não depende da escala do algoritmo, e um recorte não interfere no outro;
  4. o supera_persistencia não muda nenhum peso;
  5. no sintético, as plantadas têm os maiores pesos em todas as redes;
  6. entrada fora do contrato é recusada; a gravação é reprodutível;
  7. graus, rede média e arestas × gabarito (issue #41, R4): com importâncias ideais, a rede 4 × 7 tem exatamente
     12 arestas (8 sem histórico) e as 3 plantadas no topo do grau ponderado; o ruído com ΔMAE positivo vira aresta
     falsa e aparece no arestas.csv; as figuras são gravadas.
"""
import numpy as np
import pandas as pd
import pytest

from experimentos.previsao_t1 import contrato as C
from experimentos.previsao_t1 import modelos as M
from experimentos.previsao_t1 import rankings as RK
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


# ------------------------------------------------------------------ 7. graus, rede média e gabarito (R4, #41)
@pytest.fixture(scope="module")
def ideal():
    """importancias.csv ideal: 4 algoritmos × 7 variáveis, as plantadas com ΔMAE positivo e o ruído com ΔMAE 0."""
    imp = S.gerar_importancias(C.preditores(S.gerar_pares(0)), 0, algoritmos=M.ALGORITMOS)
    plantada = imp["variavel"].isin(list(S.PLANTADAS))
    return imp.assign(importancia=np.where(plantada, imp["importancia"].abs() + 0.1, 0.0))


def test_rede_ideal_tem_12_arestas_e_plantadas_no_topo(ideal):
    redes = R.montar_redes(ideal)
    ar = R.arestas(redes, S.PLANTADAS)
    com, sem = ar[ar["historico"] == 1], ar[ar["historico"] == 0]
    assert (com["n_algoritmos"] == 4).all() and (com["n_variaveis"] == 7).all()
    assert (com["arestas_observadas"] == 12).all() and (com["arestas_esperadas"] == 12).all()
    assert (sem["arestas_observadas"] == 8).all() and (sem["arestas_esperadas"] == 8).all()   # sai o abandono_tm1
    assert (ar["arestas_falsas"] == 0).all() and (ar["arestas_faltantes"] == 0).all()
    assert (ar["precisao"] == 1).all() and (ar["cobertura"] == 1).all() and (ar["plantadas_no_topo"] == 1).all()
    g = R.graus(redes, S.PLANTADAS)
    var = g[g["tipo_no"] == "variavel"]
    for _, rede in var.groupby(R.REDE):
        k = int(rede["plantada"].sum())
        assert set(rede.nlargest(k, "grau_ponderado")["no"]) == set(rede.loc[rede["plantada"] == 1, "no"])
        assert (rede.loc[rede["plantada"] == 1, "grau"] == 4).all()
        assert (rede.loc[rede["plantada"] == 0, "grau"] == 0).all()


def test_ruido_com_dmae_positivo_vira_aresta_falsa(ideal):
    """Um ruído com ΔMAE positivo em todas as sementes e em todos os recortes vira aresta falsa."""
    um = ideal.assign(importancia=np.where((ideal["variavel"] == "iep_internet") & (ideal["algoritmo"] == "ridge"),
                                           0.01, ideal["importancia"]))
    ar = R.arestas(R.montar_redes(um), S.PLANTADAS)
    assert (ar["arestas_falsas"] == 1).all() and (ar["arestas_observadas"] == ar["arestas_esperadas"] + 1).all()
    assert (ar["arestas_faltantes"] == 0).all() and (ar["precisao"] < 1).all()


def test_plantada_sem_aresta_conta_como_faltante(ideal):
    zero = ideal.assign(importancia=np.where((ideal["variavel"] == "dim_iib_prop") & (ideal["algoritmo"] == "ridge"),
                                             -0.2, ideal["importancia"]))
    ar = R.arestas(R.montar_redes(zero), S.PLANTADAS)
    assert (ar["arestas_faltantes"] == 1).all() and (ar["cobertura"] < 1).all()


def test_grau_dos_algoritmos_e_das_variaveis(redes):
    g = R.graus(redes, S.PLANTADAS)
    alg = g[g["tipo_no"] == "algoritmo"]
    assert np.allclose(alg["grau_ponderado"], 1.0)        # pesos normalizados dentro do algoritmo
    assert alg["plantada"].isna().all()
    var = g[g["tipo_no"] == "variavel"]
    assert ((var["grau"] >= 0) & (var["grau"] <= var.groupby(R.REDE)["no"].transform("size"))).all()
    assert set(var["plantada"].dropna().unique()) <= {0, 1}
    # o grau ponderado das variáveis é o mesmo valor do agregador grau_ponderado do rankings.csv
    rk = RK.montar_rankings(redes)
    rk = rk[rk["agregador"] == "grau_ponderado"].set_index([*R.REDE, "variavel"])["valor"]
    gp = var.rename(columns={"no": "variavel"}).set_index([*R.REDE, "variavel"])["grau_ponderado"]
    assert np.allclose(gp.sort_index(), rk.sort_index())
    # o grau simples conta as arestas (F.5)
    n = redes.groupby([*R.REDE, "variavel"])["aresta"].sum()
    assert (var.set_index([*R.REDE, "no"])["grau"].sort_index().to_numpy() == n.sort_index().to_numpy()).all()


def test_rede_media_soma_um_e_tem_todos_os_recortes(redes):
    m = R.media_recortes(redes)
    assert list(m.columns) == R.COLUNAS_MEDIA and (m["recorte"] == R.RECORTE_MEDIA).all()
    assert np.allclose(m.groupby(["etapa", "historico", "algoritmo"])["peso"].sum(), 1.0)
    assert (m["n_recortes"] == redes["recorte"].nunique()).all()
    sel = redes[(redes["etapa"] == "AF") & (redes["historico"] == 1) & (redes["algoritmo"] == "ridge")
                & (redes["variavel"] == "abandono_tm1")]
    linha = m[(m["etapa"] == "AF") & (m["historico"] == 1) & (m["algoritmo"] == "ridge")
              & (m["variavel"] == "abandono_tm1")]
    assert float(linha["peso"].iloc[0]) == pytest.approx(sel["peso"].mean())


def test_rede_media_nunca_junta_dois_k(redes):
    """H.2 (#62): a média de cada k usa só os recortes dele; a expansiva continua `media`."""
    r0 = redes[redes["recorte"] == redes["recorte"].iloc[0]]
    partes = [r0.assign(recorte=f"deslizante_k{k}_{t}", peso=float(k)) for k in (1, 2, 5) for t in (2015, 2016)]
    partes.append(r0.assign(recorte="expansiva_2015", peso=9.0))
    m = R.media_recortes(pd.concat(partes, ignore_index=True))
    assert m.groupby("recorte")["peso"].agg(["min", "max"]).to_dict("index") == {
        "media": {"min": 9, "max": 9}, "media_k1": {"min": 1, "max": 1}, "media_k2": {"min": 2, "max": 2},
        "media_k5": {"min": 5, "max": 5}}
    assert m.groupby("recorte")["n_recortes"].max().to_dict() == {"media": 1, "media_k1": 2, "media_k2": 2,
                                                                  "media_k5": 2}
    assert not m.duplicated([*R.REDE, "algoritmo", "variavel"]).any()


def test_aresta_da_janela_conta_so_os_recortes_dela():
    """H.2: k = 1 sempre com aresta e k = 2 nunca. Juntos dariam metade exata; separados, 1 e 0."""
    redes = pd.DataFrame({"recorte": [f"deslizante_k{k}_{t}" for k in (1, 2) for t in (2015, 2016)], "etapa": "AF",
                          "historico": 1, "algoritmo": "ridge", "variavel": "iep_internet", "peso": 0.1,
                          "aresta": [1, 1, 0, 0]})
    assert R.media_recortes(redes).set_index("recorte")["aresta"].to_dict() == {"media_k1": 1, "media_k2": 0}


def test_figuras_uma_por_janela(tmp_path, redes):
    um = redes[redes["recorte"] == redes["recorte"].iloc[0]]
    m = R.media_recortes(pd.concat([um.assign(recorte=f"deslizante_k{k}_2015") for k in (1, 2)], ignore_index=True))
    nomes = {c.name for c in R.figuras(m, tmp_path)}
    assert nomes == {f"{f}_media_k{k}_historico{h}.png" for f in ("rede", "mapa_calor") for k in (1, 2) for h in (0, 1)}


def test_rodar_com_gabarito_e_figuras(tmp_path, ideal):
    R.rodar(ideal, tmp_path, plantadas=list(S.PLANTADAS), com_figuras=True, rotulo="teste")
    for nome in ("redes.csv", "rankings.csv", "redes_media.csv", "graus.csv", "arestas.csv"):
        assert (tmp_path / nome).exists(), nome
    for h in (0, 1):
        for f in (f"rede_historico{h}.png", f"mapa_calor_historico{h}.png"):
            assert (tmp_path / "figuras" / f).stat().st_size > 0, f
    ar = pd.read_csv(tmp_path / "arestas.csv")
    media = ar[(ar["recorte"] == R.RECORTE_MEDIA) & (ar["historico"] == 1)]
    assert set(media["etapa"]) == {"AF", "EM"} and (media["arestas_observadas"] == 12).all()


def test_sem_gabarito_nao_grava_arestas(tmp_path, imp):
    R.rodar(imp, tmp_path)
    assert (tmp_path / "graus.csv").exists() and not (tmp_path / "arestas.csv").exists()
    assert pd.read_csv(tmp_path / "graus.csv")["plantada"].isna().all()


def test_linha_de_comando_com_gabarito(tmp_path, ideal):
    C.gravar(ideal, tmp_path / "importancias.csv")
    R.main(["--importancias", str(tmp_path / "importancias.csv"), "--saida", str(tmp_path / "s"),
            "--gabarito", "sintetico", "--figuras"])
    assert (tmp_path / "s" / "arestas.csv").exists() and (tmp_path / "s" / "figuras" / "rede_historico1.png").exists()


def test_uma_semente_sem_efeito_tira_a_aresta_mas_nao_o_peso(ideal):
    """F.5.1: basta uma semente com ΔMAE <= 0 para não haver aresta; a regra antiga continua contando."""
    ruido = (ideal["variavel"] == "iep_internet") & (ideal["algoritmo"] == "ridge")
    um = ideal.assign(importancia=np.where(ruido, np.where(ideal["semente"] == 0, -0.001, 0.01),
                                           ideal["importancia"]))
    redes = R.montar_redes(um)
    r = redes[(redes["variavel"] == "iep_internet") & (redes["algoritmo"] == "ridge")]
    assert (r["peso"] > 0).all() and (r["aresta"] == 0).all()
    ar = R.arestas(redes, S.PLANTADAS)
    assert (ar["arestas_falsas"] == 0).all() and (ar["arestas_falsas_peso"] == 1).all()


@pytest.mark.parametrize("fracao, existe", [(0.5, 0), (0.6, 1)])
def test_rede_media_exige_mais_da_metade_dos_recortes(fracao, existe):
    """F.5.2: metade exata não basta."""
    n = 10
    redes = pd.DataFrame({"recorte": [f"r{i}" for i in range(n)], "etapa": "AF", "historico": 1, "algoritmo": "ridge",
                          "variavel": "iep_internet", "peso": 0.1,
                          "aresta": [int(i < fracao * n) for i in range(n)]})
    assert R.media_recortes(redes)["aresta"].tolist() == [existe]
