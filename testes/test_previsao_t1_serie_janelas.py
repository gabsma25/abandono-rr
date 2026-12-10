"""experimentos/previsao_t1/serie_janelas.py (issue #40, B4): a série de janelas deslizantes no sintético.

  1. grava todos os arquivos na pasta pedida (fora da saída da rede principal);
  2. serie_janelas.csv: uma linha por k × t_v × etapa × algoritmo × histórico × semente, mesmos t_v para todo k, sem
     persistência como algoritmo e nada do teste final;
  3. importancias.csv segue o contrato e tem só a primeira semente de modelo;
  4. a posição das plantadas no grau ponderado sai do rankings.csv e cobre toda rede;
  5. o indicador "plantadas no topo" bate com as posições, e o resumo conta as redes certas.

O teste não exige que as plantadas fiquem no topo: com poucas escolas isso pode falhar, e é o que a rodada mede.

Só pares sintéticos pequenos (sintetico.gerar_pares, códigos começando por 99). Nenhum dado real é lido."""
from __future__ import annotations

import pandas as pd
import pytest

from experimentos.previsao_t1 import contrato as C
from experimentos.previsao_t1 import serie_janelas as SJ
from experimentos.previsao_t1 import sintetico as S

KS = (1, 2)
SEMENTES = (0, 1)


@pytest.fixture(scope="module")
def rodada(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("serie_janelas")
    pares = S.gerar_pares(0, n_escolas=40)
    res = SJ.rodar(pasta, ks=KS, sementes=SEMENTES, algoritmos=("ridge",), pares=pares, log=lambda m: None)
    return pasta, pares, res


def test_grava_tudo_na_pasta_pedida(rodada):
    pasta, _, _ = rodada
    for nome in ("serie_janelas.csv", "importancias.csv", "redes.csv", "rankings.csv", "plantadas_por_janela.csv",
                 "resumo_plantadas.csv", "resumo_mae.csv", "mae_por_janela.png"):
        assert (pasta / nome).is_file(), nome
    assert SJ.PASTA_SAIDA.parts[-2:] == ("sintetico", "serie_janelas")


def test_serie_uma_linha_por_combinacao(rodada):
    pasta, pares, res = rodada
    serie = pd.read_csv(pasta / "serie_janelas.csv")
    assert list(serie.columns) == SJ.COLUNAS_SERIE
    assert not serie.duplicated(["k", "ano_validacao", "etapa", "algoritmo", "historico", "semente"]).any()
    assert set(serie["algoritmo"]) == {"ridge"} and set(serie["semente"]) == set(SEMENTES)
    assert set(serie["k"]) == set(KS) and set(serie["historico"]) == {0, 1}
    t_v_por_k = serie.groupby("k")["ano_validacao"].apply(lambda s: tuple(sorted(set(s))))
    assert t_v_por_k.nunique() == 1
    assert serie["ano_validacao"].max() < 2024
    assert (serie["recorte"] == "deslizante_k" + serie["k"].astype(str) + "_" + serie["ano_validacao"].astype(str)).all()
    n_t_v = len(t_v_por_k.iloc[0])
    assert len(serie) == len(KS) * n_t_v * 2 * 2 * len(SEMENTES)       # k × t_v × etapa × histórico × semente


def test_importancias_no_contrato_so_da_primeira_semente(rodada):
    pasta, pares, _ = rodada
    imp = C.ler_importancias(pasta / "importancias.csv")
    C.validar_importancias(imp, C.preditores(pares))
    assert imp["recorte"].str.startswith("deslizante_k").all()


def test_plantadas_em_toda_rede_e_no_topo(rodada):
    pasta, _, res = rodada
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
