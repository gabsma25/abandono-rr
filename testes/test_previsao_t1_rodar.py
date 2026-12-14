"""experimentos/previsao_t1/rodar.py (issue #22, X0): modos sintético, embaralhado e real (bloqueado).

  1. sintético: as variáveis plantadas ficam no topo das importâncias e dos rankings, e as saídas são gravadas,
     com o gerador daqui e com o sintetico.py (#15);
  2. pares fora do contrato (sem abandono_tm1) são recusados antes de qualquer modelo;
  3. embaralhado: o desfecho é embaralhado só dentro de ano × etapa, e nenhum modelo supera a média do treino;
  4. com o desfecho verdadeiro, o mesmo verificador acusa que os modelos superam a média (o controle funciona);
  5. real: recusa rodar enquanto o protocolo não for congelado;
  6. a média do treino e as métricas têm de vir dos mesmos recortes (merge validado, regra 9).

O gerador pequeno é o de test_previsao_t1_modelos.py; o sintetico.py entra com um algoritmo só, para ficar rápido.
Nenhum dado real é lido."""
from __future__ import annotations

import types

import numpy as np
import pandas as pd
import pytest

from experimentos.previsao_t1 import contrato as C
from experimentos.previsao_t1 import importancias as I
from experimentos.previsao_t1 import rodar as X
from testes.test_previsao_t1_modelos import _pares

ALGS = ("ridge", "random_forest")
GERADOR = types.SimpleNamespace(gerar_pares=lambda semente=0: _pares(semente, n_escolas=60, anos=range(2008, 2015)),
                                PLANTADAS={"abandono_tm1": 0.6, "localizacao": 3.0, "dim_iib_prop": -4.0})


# ------------------------------------------------------------------ 1. sintético
def test_sintetico_plantadas_no_topo(tmp_path):
    res = X.rodar_sintetico(tmp_path, algoritmos=ALGS, gerador=GERADOR)
    ver, rk = res["verificacao"], res["verificacao_rankings"]
    assert res["ok"], (ver, rk)
    assert len(ver) == 4                                       # 2 algoritmos × com/sem histórico
    sem = ver[ver["historico"] == 0].iloc[0]
    assert sem["esperadas"] == "dim_iib_prop;localizacao"      # sem histórico, o abandono_tm1 não está em X
    assert set(rk["agregador"]).__len__() == 3 and rk["ok"].all()
    for nome in ("pares.csv", "metricas.csv", "importancias.csv", "verificacao.csv", "redes.csv", "rankings.csv",
                 "verificacao_rankings.csv"):
        assert (tmp_path / nome).exists(), nome


def test_sintetico_com_o_sintetico_py(tmp_path):
    """O gerador do #15, que é o que o `--modo sintetico` usa."""
    res = X.rodar_sintetico(tmp_path, algoritmos=("ridge",))
    assert res["ok"], (res["verificacao"], res["verificacao_rankings"])


def test_verificar_rankings_acusa_plantada_fora_do_topo():
    rk = pd.DataFrame({"recorte": "r", "etapa": "AF", "historico": 1, "agregador": "borda",
                       "variavel": ["ruido", "a", "b"], "posicao": [1.0, 2.0, 3.0]})
    assert X.verificar_rankings(rk, ["a", "b"])["ok"].tolist() == [0]
    assert X.verificar_rankings(rk.assign(posicao=[3.0, 1.0, 2.0]), ["a", "b"])["ok"].tolist() == [1]


# ------------------------------------------------------------------ 2. fora do contrato
def test_sintetico_sem_abandono_tm1_e_recusado(tmp_path):
    velho = types.SimpleNamespace(gerar_pares=lambda semente=0: _pares().drop(columns="abandono_tm1"),
                                  PLANTADAS={})
    with pytest.raises(C.ContratoInvalido, match="abandono_tm1"):
        X.rodar_sintetico(tmp_path, gerador=velho)


# ------------------------------------------------------------------ 3 e 4. embaralhado
def test_embaralhar_so_dentro_de_ano_e_etapa():
    p = _pares(n_escolas=20, anos=range(2008, 2012))
    e = X.embaralhar(p, semente=0)
    pd.testing.assert_frame_equal(p.drop(columns="abandono_t1"), e.drop(columns="abandono_t1"))
    for chave, g in p.groupby(["ano", "etapa"]):
        ge = e.loc[g.index]
        assert sorted(g["abandono_t1"]) == sorted(ge["abandono_t1"])
    assert (p["abandono_t1"] != e["abandono_t1"]).mean() > 0.5


@pytest.fixture(scope="module")
def pares_grandes():
    return _pares(n_escolas=150, anos=range(2008, 2016))


def test_embaralhado_nenhum_modelo_supera_a_media(tmp_path, pares_grandes):
    res = X.rodar_embaralhado(pares_grandes, tmp_path, sementes=(0, 1), algoritmos=ALGS)
    assert res["ok"], res["verificacao"]
    assert (tmp_path / "verificacao.csv").exists()
    # o importancias.csv segue o contrato: as colunas dele e nenhuma chave repetida
    imp = res["importancias"]
    assert imp.columns.tolist() == I.COLUNAS_IMPORTANCIAS
    assert not imp.duplicated(["algoritmo", "historico", "recorte", "etapa", "semente", "variavel"]).any()
    assert set(res["metricas"]["semente"]) == {0, 1}


def test_com_o_desfecho_verdadeiro_o_verificador_acusa(pares_grandes):
    from experimentos.previsao_t1 import recortes as R
    recortes = R.gerar_recortes(pares_grandes["ano"].unique())
    met, _ = I.rodar(pares_grandes, recortes, algoritmos=ALGS)
    ver = X.verificar_embaralhado(met, X.media_do_treino(pares_grandes, recortes))
    assert ver.set_index(["algoritmo", "historico"]).loc[("ridge", 1), "supera_media"] == 1


def test_media_do_treino_de_outros_recortes_e_erro(pares_grandes):
    from experimentos.previsao_t1 import recortes as R
    recortes = R.gerar_recortes(pares_grandes["ano"].unique())
    met, _ = I.rodar(pares_grandes, recortes[:2], algoritmos=("ridge",), sementes_permutacao=())
    base = X.media_do_treino(pares_grandes, recortes[1:2])          # falta o primeiro recorte
    with pytest.raises(ValueError, match="mesmos recortes"):
        X.verificar_embaralhado(met, base)


# ------------------------------------------------------------------ 5. real bloqueado
def test_real_bloqueado():
    assert X.PROTOCOLO_CONGELADO is False
    with pytest.raises(X.ModoBloqueado, match="protocolo"):
        X.rodar_real()
    assert X.main(["--modo", "real"]) == 2
