"""experimentos/previsao_t1/baseline_sintetica.py (issue #38, B2): a baseline sintética nos três cenários.

  1. roda as sementes de geração pedidas, com recortes expansivos, e devolve os DataFrames certos;
  2. o importancias.csv segue o contrato e só tem a semente de modelo única; o recorte de cada linha tem o
     prefixo `g{semente de geração}_`;
  3. acerto_metodo.csv tem uma linha por rede (semente de geração × recorte × etapa × histórico) e uma por rede
     média de cada semente de geração (is_media = 1), com a regra de aresta da F.5 e as medidas da F.6;
  4. o veredito da F.7 é calculado só nas redes que não são a rede média;
  5. `rodar()` levanta `CriterioFalhouNoFacil` quando o critério que decide (F.7) falha no fácil, e só quando
     `parar_na_sanidade=True`;
  6. a figura da rede (#41) sai para os três cenários, sempre na rede média da semente de geração `SEMENTE_FIGURA`, e
     não troca de semente se ela não estiver na rodada.

O teste não exige nenhum veredito específico: com poucas escolas e poucas sementes isso pode variar, e é o que a
rodada real mede. Só pares sintéticos pequenos (sintetico.gerar_pares, códigos começando por 99). Nenhum dado real
é lido."""
from __future__ import annotations

import pandas as pd
import pytest

from experimentos.previsao_t1 import acerto_metodo as AM
from experimentos.previsao_t1 import baseline_sintetica as B
from experimentos.previsao_t1 import contrato as C
from experimentos.previsao_t1 import sintetico as S

SEMENTES_GERACAO = (0, 1)


@pytest.fixture(scope="module")
def resultado():
    return B.rodar_cenario("facil", sementes_geracao=SEMENTES_GERACAO, algoritmos=("ridge",), n_escolas=40,
                           log=lambda m: None)


def test_pasta_padrao():
    assert B.pasta_padrao("facil").parts[-2:] == ("facil", "baseline")
    assert B.pasta_padrao("parelho").parts[-2:] == ("parelho", "baseline")


def test_metricas_uma_linha_por_combinacao(resultado):
    met = resultado["metricas"]
    assert set(met["semente_geracao"]) == set(SEMENTES_GERACAO)
    assert set(met["algoritmo"]) == {"ridge", "persistencia"}
    assert not met.duplicated(["semente_geracao", "recorte", "etapa", "algoritmo", "historico"]).any()
    assert met["recorte"].str.match(r"^g\d+_expansiva_\d+$").all()


def test_importancias_no_contrato_e_prefixo_da_semente_de_geracao(resultado):
    imp = resultado["importancias"]
    pares = S.gerar_pares(0, n_escolas=40, cenario="facil")
    C.validar_importancias(imp, C.preditores(pares))
    assert "semente_geracao" not in imp.columns
    assert imp["recorte"].str.match(r"^g\d+_expansiva_\d+$").all()
    assert set(imp["recorte"].map(B._semente_geracao)) == set(SEMENTES_GERACAO)


def test_posicoes_de_cada_plantada_por_rede_e_na_rede_media(resultado):
    """F.6: ao lado das medidas, a posição de cada plantada no grau ponderado, em toda rede e na rede média."""
    pos = resultado["posicoes_plantadas"]
    acerto = resultado["acerto_metodo"]
    chave = ["recorte", "etapa", "historico"]
    assert set(map(tuple, pos[chave].values)) == set(map(tuple, acerto[chave].values))
    assert set(pos["variavel"]) <= set(S.PLANTADAS)
    assert not pos.duplicated([*chave, "variavel"]).any()
    assert set(pos["is_media"]) == {0, 1}
    assert (pos["posicao"] >= 1).all()
    # com o histórico as 3 plantadas estão em X; sem ele, só 2 (o abandono_tm1 sai)
    assert set(pos.loc[pos["historico"] == 1, "n_plantadas_na_rede"]) == {3}
    assert set(pos.loc[pos["historico"] == 0, "n_plantadas_na_rede"]) == {2}


def test_redes_media_uma_por_semente_de_geracao(resultado):
    redes_media = resultado["redes_media"]
    assert set(redes_media["recorte"]) == {f"g{g}_media" for g in SEMENTES_GERACAO}
    assert redes_media["aresta"].isin([0, 1]).all()


def test_acerto_metodo_por_rede_e_por_rede_media(resultado):
    acerto = resultado["acerto_metodo"]
    assert set(acerto["is_media"]) == {0, 1}
    assert list(acerto.columns) == B.COLUNAS_ACERTO
    sem_media = acerto[acerto["is_media"] == 0]
    com_media = acerto[acerto["is_media"] == 1]
    assert sem_media["recorte"].str.match(r"^g\d+_expansiva_\d+$").all()
    assert (com_media["recorte"] == "g" + com_media["semente_geracao"].astype(str) + "_media").all()
    assert set(com_media["semente_geracao"]) == set(SEMENTES_GERACAO)
    assert acerto["precisao"].between(0, 1).all() and acerto["cobertura"].between(0, 1).all()
    assert acerto["plantadas_no_topo"].isin([0, 1]).all()


def test_veredito_so_nas_redes_que_nao_sao_media(resultado):
    acerto = resultado["acerto_metodo"]
    veredito = resultado["veredito"]
    assert list(veredito.columns) == AM.COLUNAS_VEREDITO
    assert set(veredito["etapa"]) == {"AF", "EM"} and set(veredito["historico"]) == {0, 1}
    n_sem_media = acerto[acerto["is_media"] == 0].groupby(["etapa", "historico"]).size()
    for _, row in veredito.iterrows():
        assert row["n_redes"] == n_sem_media[(row["etapa"], row["historico"])]
        assert row["veredito"] in {"FUNCIONA", "FUNCIONA EM PARTE", "NÃO FUNCIONA"}


def test_para_no_facil_se_o_criterio_que_decide_falhar(monkeypatch, tmp_path):
    def veredito_que_falha(_):
        return pd.DataFrame([{"etapa": "AF", "historico": 1, "n_redes": 1, "fracao_plantadas_no_topo": 0.0,
                              "spearman_mediano": 0.0, "cobertura_mediana": 0.0, "precisao_mediana": 0.0,
                              "criterio_decide": False, "qualifica_spearman": False, "qualifica_cobertura": False,
                              "qualifica_precisao": False, "veredito": "NÃO FUNCIONA"}])

    monkeypatch.setattr(AM, "veredito", veredito_que_falha)
    monkeypatch.setattr(B, "PASTA_SINTETICO", tmp_path)
    with pytest.raises(B.CriterioFalhouNoFacil):
        B.rodar(cenarios=("facil",), sementes_geracao=(0,), algoritmos=("ridge",), n_escolas=40,
               parar_na_sanidade=True, log=lambda m: None)


def test_nao_para_quando_parar_na_sanidade_e_falso(monkeypatch, tmp_path):
    def veredito_que_falha(_):
        return pd.DataFrame([{"etapa": "AF", "historico": 1, "n_redes": 1, "fracao_plantadas_no_topo": 0.0,
                              "spearman_mediano": 0.0, "cobertura_mediana": 0.0, "precisao_mediana": 0.0,
                              "criterio_decide": False, "qualifica_spearman": False, "qualifica_cobertura": False,
                              "qualifica_precisao": False, "veredito": "NÃO FUNCIONA"}])

    monkeypatch.setattr(AM, "veredito", veredito_que_falha)
    monkeypatch.setattr(B, "PASTA_SINTETICO", tmp_path)
    out = B.rodar(cenarios=("facil",), sementes_geracao=(0,), algoritmos=("ridge",), n_escolas=40,
                 parar_na_sanidade=False, log=lambda m: None)
    assert "facil" in out


def test_figura_da_rede_em_cada_cenario(monkeypatch, tmp_path):
    vistas = {}
    original = B.RD.figuras

    def espia(media, pasta, plantadas=None, rotulo="", titulo=""):
        vistas[titulo] = (set(media["recorte"]), set(plantadas), rotulo)
        return original(media, pasta, plantadas, rotulo, titulo)

    monkeypatch.setattr(B.RD, "figuras", espia)
    monkeypatch.setattr(B, "PASTA_SINTETICO", tmp_path)
    B.rodar(sementes_geracao=SEMENTES_GERACAO, algoritmos=("ridge",), n_escolas=40, parar_na_sanidade=False,
            log=lambda m: None)
    assert set(vistas) == {f"cenário {B.ROTULO_CENARIO[c]}" for c in S.CENARIOS}
    for cenario in S.CENARIOS:
        recortes, plantadas, rotulo = vistas[f"cenário {B.ROTULO_CENARIO[cenario]}"]
        assert recortes == {f"g{B.SEMENTE_FIGURA}_media"} and plantadas == set(S.PLANTADAS)
        assert "SINTÉTICOS" in rotulo and B.ROTULO_CENARIO[cenario] in rotulo
        pasta = B.pasta_padrao(cenario)
        assert {f.name for f in (pasta / "figuras").iterdir()} == {
            "rede_historico0.png", "rede_historico1.png", "mapa_calor_historico0.png", "mapa_calor_historico1.png"}
        assert (pasta / "graus.csv").is_file()


def test_figura_nao_troca_de_semente(resultado, tmp_path):
    media = resultado["redes_media"]
    sem = media[media["recorte"] != f"g{B.SEMENTE_FIGURA}_media"]
    assert len(sem) and B.figuras_rede(sem, "facil", tmp_path / "figuras") == []
    assert not (tmp_path / "figuras").exists()


def test_graus_por_rede_e_por_rede_media(resultado):
    """O grau simples das variáveis é a contagem de arestas do acerto_metodo.csv, em toda rede."""
    graus, acerto = resultado["graus"], resultado["acerto_metodo"]
    chave = ["recorte", "etapa", "historico"]
    n = graus[graus["tipo_no"] == "variavel"].groupby(chave)["grau"].sum()
    esperado = acerto.set_index(chave)["arestas_observadas"]
    assert len(n) == len(esperado) and (n == esperado.reindex(n.index)).all()
