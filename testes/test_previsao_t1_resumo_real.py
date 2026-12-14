"""experimentos/previsao_t1/resumo_real.py (issue #46): os resumos que o notebook 04 exibe.

  1. toda preditora que o contrato aceita tem família (nenhuma fica fora do grau por família);
  2. o id de cada recorte vira a janela certa;
  3. com as saídas congeladas presentes, os resumos saem com todas as variáveis e o limite do controle é o de
     `rodar.LIMIAR_EP` erros-padrão.

O teste 3 só roda se a execução real estiver na pasta (ela é versionada, então roda em qualquer clone)."""
from __future__ import annotations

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
