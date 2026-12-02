"""experimentos/previsao_t1/rodar.py (issue #22, X0): modos sintético, embaralhado e real (bloqueado).

  1. sintético: as variáveis plantadas ficam no topo e as saídas são gravadas;
  2. sintético sem o sintetico.py, ou sem abandono_tm1, avisa em vez de quebrar;
  3. embaralhado: o desfecho é embaralhado só dentro de ano × etapa, e nenhum modelo supera a média do treino;
  4. com o desfecho verdadeiro, o mesmo verificador acusa que os modelos superam a média (o controle funciona);
  5. real: recusa rodar enquanto o protocolo não for congelado;
  6. a rede e os rankings são pulados com aviso enquanto o redes.py não existir.

O gerador do sintético aqui é o de test_previsao_t1_modelos.py, no lugar do sintetico.py do PR #24. Nenhum dado
real é lido."""
from __future__ import annotations

import types

import numpy as np
import pandas as pd
import pytest

from experimentos.previsao_t1 import importancias as I
from experimentos.previsao_t1 import rodar as X
from testes.test_previsao_t1_modelos import _pares

ALGS = ("ridge", "random_forest")
GERADOR = types.SimpleNamespace(gerar_pares=lambda semente=0: _pares(semente, n_escolas=60, anos=range(2008, 2015)),
                                PLANTADAS={"abandono_tm1": 0.6, "localizacao": 3.0, "dim_iib_prop": -4.0})


# ------------------------------------------------------------------ 1 e 6. sintético
def test_sintetico_plantadas_no_topo(tmp_path):
    res = X.rodar_sintetico(tmp_path, algoritmos=ALGS, gerador=GERADOR)
    ver = res["verificacao"]
    assert res["ok"], ver
    assert len(ver) == 4                                       # 2 algoritmos × com/sem histórico
    sem = ver[ver["historico"] == 0].iloc[0]
    assert sem["esperadas"] == "dim_iib_prop;localizacao"      # sem histórico, o abandono_tm1 não está em X
    for nome in ("pares.csv", "metricas.csv", "importancias.csv", "verificacao.csv"):
        assert (tmp_path / nome).exists()
    if X._modulo("redes") is None:
        assert any("redes.py" in a for a in res["avisos"])


# ------------------------------------------------------------------ 2. dependências ausentes
def test_sintetico_sem_abandono_tm1_e_bloqueado(tmp_path):
    velho = types.SimpleNamespace(gerar_pares=lambda semente=0: _pares().drop(columns="abandono_tm1"),
                                  PLANTADAS={})
    with pytest.raises(X.ModoBloqueado, match="abandono_tm1"):
        X.rodar_sintetico(tmp_path, gerador=velho)


def test_modulo_ausente_vira_none():
    assert X._modulo("nao_existe_de_jeito_nenhum") is None
    assert X._modulo("recortes") is not None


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


# ------------------------------------------------------------------ 5. real bloqueado
def test_real_bloqueado():
    assert X.PROTOCOLO_CONGELADO is False
    with pytest.raises(X.ModoBloqueado, match="protocolo"):
        X.rodar_real()
    assert X.main(["--modo", "real"]) == 2
