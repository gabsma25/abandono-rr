"""experimentos/previsao_t1/serie_janelas.py (issue #40, B4): a série de janelas deslizantes no sintético.

  1. grava todos os arquivos na pasta pedida (fora da saída da rede principal);
  2. serie_janelas.csv: uma linha por k × semente de geração × t_v × etapa × algoritmo × histórico, mesmos t_v
     para todo k, sem persistência como algoritmo e nada do teste final;
  3. importancias.csv segue o contrato (com o recorte prefixado pela semente de geração) e tem só a semente de
     modelo 0 (F.9);
  4. a posição das plantadas no grau ponderado sai do rankings.csv e cobre toda rede;
  5. o indicador "plantadas no topo" bate com as posições, e o resumo conta as redes certas;
  6. medidas_f6.csv e resumo_f6_por_k.csv: as medidas da F.6 por rede e resumidas por k.

O teste não exige que as plantadas fiquem no topo: com poucas escolas isso pode falhar, e é o que a rodada mede.

Só pares sintéticos pequenos (sintetico.gerar_pares, códigos começando por 99). Nenhum dado real é lido."""
from __future__ import annotations

import pandas as pd
import pytest

from experimentos.previsao_t1 import contrato as C
from experimentos.previsao_t1 import recortes as R
from experimentos.previsao_t1 import serie_janelas as SJ

KS = (1, 2)
SEMENTES_GERACAO = (0, 1)


@pytest.fixture(scope="module")
def rodada(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("serie_janelas")
    res = SJ.rodar(pasta, cenario="facil", ks=KS, sementes_geracao=SEMENTES_GERACAO, algoritmos=("ridge",),
                   n_escolas=40, log=lambda m: None)
    return pasta, res


def test_grava_tudo_na_pasta_pedida(rodada):
    pasta, _ = rodada
    for nome in ("serie_janelas.csv", "importancias.csv", "redes.csv", "rankings.csv", "graus.csv",
                 "medidas_f6.csv", "resumo_f6_por_k.csv",
                 "plantadas_por_janela.csv", "resumo_plantadas.csv", "resumo_mae.csv", "mae_por_janela.png"):
        assert (pasta / nome).is_file(), nome


def test_nao_grava_rede_media_que_mistura_sementes_e_janelas(rodada):
    """Uma rede média por cima de todas as sementes de geração e de todos os k não tem sentido na série."""
    pasta, _ = rodada
    assert not (pasta / "redes_media.csv").exists() and not (pasta / "arestas.csv").exists()
    graus = pd.read_csv(pasta / "graus.csv", comment="#")
    assert not graus["recorte"].astype(str).str.contains("media").any()


def test_rede_media_por_semente_e_por_k(rodada):
    """H.2 (#62): cada rede média é de uma semente de geração e de um k só, e bate com a conta feita à parte."""
    pasta, res = rodada
    m = pd.read_csv(pasta / "redes_media_janela.csv")
    assert set(m["recorte"]) == {f"g{g}_media_k{k}" for g in SEMENTES_GERACAO for k in KS}
    redes = pd.read_csv(pasta / "redes.csv")
    for rec in m["recorte"].unique():
        g, _, k = rec.split("_")
        sel = redes[redes["recorte"].str.startswith(f"{g}_deslizante_{k}_")]
        esperado = sel.groupby(["etapa", "historico", "algoritmo", "variavel"])["peso"].mean()
        obtido = m[m["recorte"] == rec].set_index(["etapa", "historico", "algoritmo", "variavel"])
        assert (obtido["n_recortes"] == sel["recorte"].nunique()).all()
        pd.testing.assert_series_equal(obtido["peso"].sort_index(), esperado.sort_index())
    gj = res["graus_janela"]
    assert set(gj["recorte"]) == set(m["recorte"])
    assert set(gj.loc[gj["plantada"] == 1, "no"]) == set(SJ.S.PLANTADAS)


def test_pasta_padrao_por_cenario_e_folga():
    assert SJ.pasta_padrao("facil", folga=1).parts[-2:] == ("facil", "serie_janelas")
    assert SJ.pasta_padrao("parelho", folga=0).parts[-2:] == ("parelho", "serie_janelas_folga0_limite_superior")


def test_serie_uma_linha_por_combinacao(rodada):
    pasta, res = rodada
    serie = pd.read_csv(pasta / "serie_janelas.csv")
    assert list(serie.columns) == SJ.COLUNAS_SERIE
    assert not serie.duplicated(
        ["k", "semente_geracao", "ano_validacao", "etapa", "algoritmo", "historico"]).any()
    assert set(serie["algoritmo"]) == {"ridge"} and set(serie["semente_geracao"]) == set(SEMENTES_GERACAO)
    assert set(serie["k"]) == set(KS) and set(serie["historico"]) == {0, 1}
    t_v_por_k = serie.groupby("k")["ano_validacao"].apply(lambda s: tuple(sorted(set(s))))
    assert t_v_por_k.nunique() == 1
    assert serie["ano_validacao"].max() < 2024
    assert (serie["recorte"] == "g" + serie["semente_geracao"].astype(str) + "_deslizante_k"
            + serie["k"].astype(str) + "_" + serie["ano_validacao"].astype(str)).all()
    n_t_v = len(t_v_por_k.iloc[0])
    assert len(serie) == len(KS) * n_t_v * 2 * 2 * len(SEMENTES_GERACAO)   # k × t_v × etapa × histórico × geração


def test_importancias_no_contrato_so_da_semente_de_modelo_zero(rodada):
    pasta, _ = rodada
    imp = C.ler_importancias(pasta / "importancias.csv")
    assert imp["recorte"].str.match(r"^g\d+_deslizante_k\d+_\d+$").all()
    assert set(imp["recorte"].map(SJ._g)) == set(SEMENTES_GERACAO)
    assert set(imp["semente"]) == set(SJ.I.SEMENTES_PERMUTACAO)  # semente de permutação, não a de modelo


def test_plantadas_em_toda_rede_e_no_topo(rodada):
    pasta, res = rodada
    pl = res["plantadas"]
    rankings = pd.read_csv(pasta / "rankings.csv")
    n_redes = rankings.groupby(["recorte", "etapa", "historico"]).ngroups
    assert pl.drop_duplicates(["recorte", "etapa", "historico"]).shape[0] == n_redes
    # com histórico as 3 plantadas estão em X; sem histórico sai o abandono_tm1
    assert set(pl.loc[pl["historico"] == 1, "n_plantadas_na_rede"]) == {3}
    assert set(pl.loc[pl["historico"] == 0, "n_plantadas_na_rede"]) == {2}
    grau = rankings[rankings["agregador"] == "grau_ponderado"]
    for (rec, etapa, hist), rede in pl.groupby(["recorte", "etapa", "historico"]):
        n = rede["n_plantadas_na_rede"].iloc[0]
        todas = grau[(grau["recorte"] == rec) & (grau["etapa"] == etapa) & (grau["historico"] == hist)]
        esperado = int((rede["posicao"] <= n).all() and (todas["posicao"] <= n).sum() == n)
        assert set(rede["plantadas_no_topo"]) == {esperado}
    rp = res["resumo_plantadas"]
    redes = pl.drop_duplicates(["recorte", "etapa", "historico"])
    assert rp["n_redes"].sum() == len(redes)
    assert rp["redes_com_plantadas_no_topo"].sum() == redes["plantadas_no_topo"].sum()
    assert rp["fracao_no_topo"].between(0, 1).all()


def test_medidas_f6_por_rede_e_resumo_por_k(rodada):
    pasta, res = rodada
    med = res["medidas_f6"]
    rf6 = res["resumo_f6_por_k"]
    n_redes = pd.read_csv(pasta / "redes.csv").groupby(["recorte", "etapa", "historico"]).ngroups
    assert len(med) == n_redes
    assert set(med["k"]) == set(KS) and set(med["semente_geracao"]) == set(SEMENTES_GERACAO)
    assert med["precisao"].between(0, 1).all()
    assert med["cobertura"].between(0, 1).all()
    assert set(med["plantadas_no_topo"]) <= {0, 1}
    assert set(rf6["k"]) == set(KS) and set(rf6["etapa"]) == {"AF", "EM"}
    assert rf6["fracao_plantadas_no_topo"].between(0, 1).all()
    assert rf6["n_redes"].sum() == len(med)


def test_sensibilidade_folga_0_rotulada(tmp_path):
    pasta = tmp_path / "sensibilidade"
    res = SJ.rodar(pasta, cenario="facil", ks=(1, 2), folga=0, sementes_geracao=(0,), algoritmos=("ridge",),
                   n_escolas=40, log=lambda m: None)
    serie = pd.read_csv(pasta / "serie_janelas.csv")
    assert serie["ano_validacao"].max() < 2024
    assert len(serie)
    recortes_folga0 = R.gerar_recortes_deslizantes(range(2009, 2025), ks=(1, 2), folga=0)
    recortes_folga1 = R.gerar_recortes_deslizantes(range(2009, 2025), ks=(1, 2), folga=1)
    assert len(recortes_folga0) != len(recortes_folga1)   # folga diferente dá anos de validação diferentes
