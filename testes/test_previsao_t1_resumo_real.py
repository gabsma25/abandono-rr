"""experimentos/previsao_t1/resumo_real.py (issue #46): os resumos que o notebook 04 exibe.

  1. toda preditora que o contrato aceita tem família (nenhuma fica fora do grau por família);
  2. o id de cada recorte vira a janela certa;
  3. H.2 (#62): há uma rede média e um ranking por janela, cada um só com os recortes dela, e a expansiva e o teste
     final batem com as redes médias congeladas;
  4. com as saídas congeladas presentes, os resumos saem com todas as variáveis e o limite do controle é o de
     `rodar.LIMIAR_EP` erros-padrão.

Os testes 3 e 4 só rodam se a execução real estiver na pasta (ela é versionada, então roda em qualquer clone)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from experimentos.previsao_t1 import contrato as C
from experimentos.previsao_t1 import dados as D
from experimentos.previsao_t1 import resumo_real as RR
from experimentos.previsao_t1 import rodar as X


def test_toda_preditora_tem_familia():
    preditoras = D.colunas().query("uso_no_pares == 'preditora'")["coluna"]
    familias = {v: RR.familia(v) for v in preditoras}
    assert set(familias.values()) <= set(RR.ORDEM_FAMILIAS)
    assert familias["dim_iib_prop"] == "iib" and familias["iib_banheiro"] == "iib"
    assert familias["iie_prop"] == "iie (composto)" and familias["infra_fonte_artigo"] == "marcadores"
    with pytest.raises(ValueError):
        RR.familia("coluna_inventada")


def test_janela_pelo_id_do_recorte():
    ids = pd.Series(["expansiva_2011", "deslizante_k3_2015", "teste_final_2024"], dtype="string")
    assert RR.janela(ids).tolist() == ["expansiva", "deslizante k=3", "teste final"]


@pytest.mark.skipif(not (RR.REAL / "teste_final" / "metricas.csv").exists(), reason="sem a execução real")
def test_uma_rede_media_e_um_ranking_por_janela():
    m = RR.redes_media_janela()
    chave = ["etapa", "historico", "algoritmo", "variavel"]
    assert set(m["janela"]) == {"expansiva", "teste final", *(f"deslizante k={k}" for k in range(1, 6))}
    for nome, pasta in (("expansiva", "expansiva"), ("teste final", "teste_final")):
        a = m[m["janela"] == nome].set_index(chave).sort_index()
        b = RR.ler(f"{pasta}/redes_media.csv").set_index(chave).sort_index()
        assert a.index.equals(b.index) and np.allclose(a["peso"], b["peso"])
        assert (a["aresta"].to_numpy() == b["aresta"].to_numpy()).all()
    redes = RR.ler("deslizante/redes.csv")
    for k in range(1, 6):
        sel = redes[redes["recorte"].str.startswith(f"deslizante_k{k}_")]
        a = m[m["janela"] == f"deslizante k={k}"].set_index(chave).sort_index()
        assert np.allclose(a["peso"], sel.groupby(chave)["peso"].mean().sort_index())
        assert (a["n_recortes"] == sel["recorte"].nunique()).all()
    g = RR.grau_janela(m)
    assert not g.duplicated(["janela", "etapa", "historico", "variavel"]).any()
    antigo = RR.grau_rede_media().rename(columns={"grau_ponderado": "antigo", "posicao": "pos"})
    j = antigo.merge(g, on=["janela", "etapa", "historico", "variavel"], how="left", validate="one_to_one")
    assert np.allclose(j["antigo"], j["grau_ponderado"]) and (j["pos"] == j["posicao"]).all()


@pytest.mark.skipif(not (RR.REAL / "teste_final" / "metricas.csv").exists(), reason="sem a execução real")
def test_resumos_da_execucao_real(tmp_path):
    t = RR.rodar(saida=tmp_path)
    pred = set(D.colunas().query("uso_no_pares == 'preditora'")["coluna"])
    g = t["grau_rede_media"]
    for (_, _, h), d in g.groupby(["janela", "etapa", "historico"]):
        # com histórico, todas; sem, todas menos as do contrato.HISTORICO (o reprovacao_tm1 fica)
        assert set(d["variavel"]) == (pred if h else pred - set(C.HISTORICO))
    c = t["controle"]
    assert (c["limite_mae"] == X.LIMIAR_EP * c["ep_mae"]).all()
    assert set(t["bate_persistencia"]["janela"]) == {"expansiva", *(f"deslizante k={k}" for k in range(1, 6))}
    assert set(t["teste_final"]["etapa"]) == {"AF", "EM"}
