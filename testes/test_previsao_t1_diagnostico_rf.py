"""experimentos/previsao_t1/diagnostico_rf.py (issue #39, B3): o diagnóstico do Random Forest no sintético.

  1. o modelos.py não muda: o RF padrão continua com max_features = 1.0 e o diagnóstico só troca o parâmetro no
     pipeline que ele mesmo monta;
  2. métricas com MAE no treino e na validação, e o número de colunas que o modelo vê;
  3. os pesos seguem a conta do redes.py (somam 1 ou 0 por modelo × semente) e guardam o ΔMAE antes do corte;
  4. a rede de cada variante do RF tem as 4 metodologias e a posição das plantadas;
  5. as correlações são só entre preditores (o desfecho não entra);
  6. grava tudo na pasta pedida.

Só pares sintéticos pequenos (sintetico.gerar_pares, códigos começando por 99). Nenhum dado real é lido."""
from __future__ import annotations

import numpy as np
import pytest

from experimentos.previsao_t1 import contrato as C
from experimentos.previsao_t1 import diagnostico_rf as D
from experimentos.previsao_t1 import modelos as M
from experimentos.previsao_t1 import sintetico as S


@pytest.fixture(scope="module")
def rodada(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("diagnostico_rf")
    pares = S.gerar_pares(0, n_escolas=30)
    res = D.rodar(pasta, sementes=(0,), n_recortes=1, pares=pares, log=lambda m: None)
    return pasta, pares, res


def test_modelos_py_intacto():
    rf = M.estimador("random_forest")
    assert rf.max_features == 1.0 and rf.n_estimators == 300 and rf.min_samples_leaf == 5
    assert dict((c[0], c[2]) for c in D.CONFIGS)["random_forest"] == 1.0
    assert set(D.VARIANTES_RF) == {"random_forest", "random_forest_mf_terco"}
    assert set(D.OUTROS) == {"ridge", "mlp_professor", "mlp_64_32"}


def test_metricas(rodada):
    _, _, res = rodada
    met = res["metricas"]
    assert list(met.columns) == D.COLUNAS_METRICAS
    assert set(met["config"]) == {c[0] for c in D.CONFIGS}
    assert met[["mae_treino", "mae_validacao"]].notna().all().all() and (met["mae_treino"] >= 0).all()
    com = met[met["historico"] == 1]
    assert com.groupby("config")["n_colunas_modelo"].nunique().eq(1).all()
    assert (met.loc[met["historico"] == 0, "n_colunas_modelo"].max()
            < met.loc[met["historico"] == 1, "n_colunas_modelo"].max())


def test_pesos_seguem_o_redes(rodada):
    _, _, res = rodada
    p = res["pesos"]
    soma = p.groupby(["config", "recorte", "etapa", "historico", "semente_modelo"])["peso"].sum()
    assert (np.isclose(soma, 1.0) | np.isclose(soma, 0.0)).all()
    assert (p["importancia_truncada"] == p["importancia_media"].clip(lower=0)).all()
    assert set(p.loc[p["plantada"] == 1, "variavel"]) <= set(S.PLANTADAS)


def test_rede_de_cada_variante(rodada):
    _, _, res = rodada
    pos = res["posicoes_plantadas"]
    assert set(pos["variante_rf"]) == set(D.VARIANTES_RF)
    assert set(pos["variavel"]) <= set(S.PLANTADAS)
    assert set(pos.loc[pos["historico"] == 1, "n_plantadas_na_rede"]) == {3}
    rg = res["resumo_grau"]
    assert rg["fracao_no_topo"].between(0, 1).all()


def test_correlacoes_sem_o_desfecho(rodada):
    _, _, res = rodada
    c = res["correlacoes_preditores"]
    nomes = set(c["variavel_a"]) | set(c["variavel_b"])
    assert M.ALVO not in nomes and not (nomes & set(C.TAXAS_DE_T))
    assert ((c["variavel_a"] == "dim_iib_prop") & (c["variavel_b"] == "localizacao_rural")).any() or \
           ((c["variavel_b"] == "dim_iib_prop") & (c["variavel_a"] == "localizacao_rural")).any()


def test_grava_tudo(rodada):
    pasta, _, _ = rodada
    for nome in ("metricas", "pesos", "posicoes_plantadas", "resumo_metricas", "resumo_pesos", "resumo_grau",
                 "correlacoes_preditores"):
        assert (pasta / f"{nome}.csv").is_file(), nome
    assert (pasta / "pesos_rf.png").is_file()
    assert D.PASTA_SAIDA.parts[-2:] == ("sintetico", "diagnostico_rf")
