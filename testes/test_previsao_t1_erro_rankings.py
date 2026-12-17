"""experimentos/previsao_t1/erro_rankings.py (issue #63, H3): o erro de cada ranking contra o gabarito sintético.

  1. a conta do MAE e do RMSE bate com um caso feito à mão, com empates no ranking e no gabarito;
  2. a menor posição dos empates do `rankings.csv` não vira erro;
  3. o placar conta o empate como meio, e o veredito segue a H.3;
  4. um agregador novo num `rankings*.csv` entra sem mudar o código;
  5. a janela sai do id do recorte;
  6. o resumo versionado tem os três cenários, as seis janelas e exatamente um caso que decide por etapa.

Só redes inventadas aqui; nenhum dado real é lido."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from experimentos.previsao_t1 import erro_rankings as E
from experimentos.previsao_t1 import modelos as M
from experimentos.previsao_t1 import rankings as RK
from experimentos.previsao_t1 import sintetico as S

GAB = pd.DataFrame({"variavel": ["a", "b", "c", "d"], "efeito_padronizado": [3.0, 1.0, 0.0, 0.0]})


def _pos(posicoes, ranking="x", tipo="agregador", recorte="g0_expansiva_2015"):
    return pd.DataFrame({"recorte": recorte, "etapa": "AF", "historico": 1, "ranking": ranking, "tipo": tipo,
                         "variavel": list("abcd"), "posicao": posicoes})


def test_erro_feito_a_mao():
    """Verdade: a=1, b=2, c=d=3,5. Ranking: a=2, b=1, c=3, d=4. Erros: 1, 1, 0,5 e 0,5."""
    e = E.erros(_pos([2, 1, 3, 4]), GAB).iloc[0]
    assert e["mae"] == pytest.approx(3 / 4)
    assert e["rmse"] == pytest.approx(np.sqrt((1 + 1 + 0.25 + 0.25) / 4))
    assert E.erros(_pos([1, 2, 3.5, 3.5]), GAB)["mae"].iloc[0] == 0
    # acertar as plantadas e ordenar o ruído não dá zero: é o piso descrito na H.3
    assert E.erros(_pos([1, 2, 3, 4]), GAB)["mae"].iloc[0] == pytest.approx(0.25)


def test_sem_uma_variavel_a_posicao_verdadeira_e_refeita():
    e = E.erros(_pos([0, 1, 2.5, 2.5]).iloc[1:], GAB)       # sem a: b=1, c=d=2,5
    assert e["n_variaveis"].iloc[0] == 3 and e["mae"].iloc[0] == 0


def test_variavel_fora_do_gabarito_ou_faltando_e_erro():
    with pytest.raises(ValueError, match="fora do gabarito"):
        E.erros(_pos([1, 2, 3, 4]), GAB.iloc[:3])
    with pytest.raises(ValueError, match="todas as variáveis"):
        E.erros(pd.concat([_pos([1, 2, 3, 4]), _pos([1, 2, 3, 4], "y").iloc[:3]]), GAB)


def test_empate_do_arquivo_vira_posicao_media():
    rk = _pos([1, 2, 3, 3]).drop(columns="tipo").rename(columns={"ranking": "agregador"})
    p = E.posicoes_agregadores(rk)
    assert p["posicao"].tolist() == [1, 2, 3.5, 3.5]
    assert E.erros(p, GAB)["mae"].iloc[0] == 0


def _redes(recortes, semente=0):
    rng = np.random.default_rng(semente)
    linhas = []
    for rec in recortes:
        for etapa in ("AF", "EM"):
            for h in (1, 0):
                vars_ = [v for v in S.gabarito("facil")["variavel"] if h or v != "abandono_tm1"]
                for alg in M.ALGORITMOS:
                    w = rng.random(len(vars_))
                    linhas += [{"recorte": rec, "ano_validacao": int(rec[-4:]), "etapa": etapa, "historico": h,
                                "algoritmo": alg, "variavel": v, "n_sementes": 5, "importancia_media": x,
                                "importancia_truncada": x, "soma_algoritmo": w.sum(), "peso": x / w.sum(), "aresta": 1,
                                "supera_persistencia": 1} for v, x in zip(vars_, w, strict=True)]
    return pd.DataFrame(linhas)


def test_ranking_do_algoritmo_sozinho():
    r = _redes(["g0_expansiva_2015"])
    p = E.posicoes_algoritmos(r)
    assert set(p["ranking"]) == {f"so_{a}" for a in M.ALGORITMOS}
    um = r[(r["algoritmo"] == "ridge") & (r["etapa"] == "AF") & (r["historico"] == 1)]
    sel = p[(p["ranking"] == "so_ridge") & (p["etapa"] == "AF") & (p["historico"] == 1)]
    assert sel.sort_values("posicao")["variavel"].tolist() == um.sort_values("peso", ascending=False)["variavel"].tolist()


def _por_rede(mae_agregador, mae_algoritmos):
    """Uma rede por posição das listas; um agregador contra os quatro algoritmos."""
    linhas = []
    for i, m in enumerate(mae_agregador):
        base = {"cenario": "parelho", "janela": "expansiva", "etapa": "AF", "historico": 1, "recorte": f"r{i}"}
        linhas.append({**base, "ranking": "grau_ponderado", "tipo": "agregador", "mae": m, "rmse": m})
        linhas += [{**base, "ranking": f"so_{a}", "tipo": "algoritmo", "mae": v[i], "rmse": v[i]}
                   for a, v in zip(M.ALGORITMOS, mae_algoritmos, strict=True)]
    return pd.DataFrame(linhas)


def test_placar_e_veredito():
    ag = [1.0] * 5
    ganha = [2.0] * 5                                   # placar 1
    tres = [2.0, 2.0, 2.0, 0.9, 0.9]                    # placar 0,6: vence no limite
    empate = [1.0, 1.0, 1.0, 1.0, 2.0]                  # 4 empates e 1 vitória: 0,6, e a média é menor
    media_ruim = [1.1, 1.1, 1.1, 0.1, 0.1]              # placar 0,6, mas a média do algoritmo é menor
    c = E.comparar(_por_rede(ag, [ganha, tres, empate, media_ruim])).set_index("algoritmo")
    esperado = dict(zip([f"so_{a}" for a in M.ALGORITMOS], [(1.0, 1), (0.6, 1), (0.6, 1), (0.6, 0)], strict=True))
    for alg, (placar, vence) in esperado.items():
        assert c.loc[alg, "placar_mae"] == pytest.approx(placar) and c.loc[alg, "vence"] == vence, alg
    assert E.veredito(c.reset_index())["veredito"].tolist() == ["EM PARTE"]
    todos = E.veredito(E.comparar(_por_rede(ag, [ganha] * 4)))
    assert todos["veredito"].tolist() == ["MELHOR QUE OS QUATRO"] and todos["decide"].tolist() == [1]
    assert E.veredito(E.comparar(_por_rede(ag, [ag] * 4)))["veredito"].tolist() == ["NÃO É MELHOR"]


def test_janela_pelo_recorte():
    ids = pd.Series(["g0_deslizante_k3_2015", "g4_expansiva_2016"])
    assert E.janela(ids).tolist() == ["k=3", "expansiva"]
    with pytest.raises(ValueError, match="sem janela"):
        E.janela(pd.Series(["media"]))


def test_agregador_novo_entra_sem_mudar_o_codigo(tmp_path):
    for fonte, recortes in (("baseline", ["g0_expansiva_2015", "g0_expansiva_2016"]),
                            ("serie_janelas", ["g0_deslizante_k1_2015", "g0_deslizante_k2_2015"])):
        r = _redes(recortes)
        pasta = tmp_path / "facil" / fonte
        pasta.mkdir(parents=True)
        r.to_csv(pasta / "redes.csv", index=False)
        rk = RK.montar_rankings(r)
        novo = rk[rk["agregador"] == "borda"].assign(agregador="novo")
        novo.to_csv(pasta / "rankings_novo.csv", index=False)
    res = E.rodar(tmp_path, tmp_path / "resumo", cenarios=("facil",))
    er = res["erro_rankings"]
    assert set(er["ranking"]) == {*RK.AGREGADORES, "novo", *(f"so_{a}" for a in M.ALGORITMOS)}
    assert set(er["janela"]) == {"k=1", "k=2", "expansiva"}
    larga = er.pivot(index=["janela", "etapa", "historico"], columns="ranking", values="mae_medio")
    assert np.allclose(larga["novo"], larga["borda"]) and np.allclose(larga["borda"], larga["media_posicoes"])
    assert (tmp_path / "resumo" / "veredito_rankings.csv").exists()
    incompleto = pd.read_csv(tmp_path / "facil" / "baseline" / "rankings_novo.csv").iloc[:7]
    incompleto.to_csv(tmp_path / "facil" / "baseline" / "rankings_novo.csv", index=False)
    with pytest.raises(ValueError, match="não cobre todas as redes"):
        E.erro_por_rede("facil", tmp_path)


@pytest.mark.skipif(not (E.SAIDA / "veredito_rankings.csv").exists(), reason="sem o resumo do sintético")
def test_resumo_versionado_completo():
    er = pd.read_csv(E.SAIDA / "erro_rankings.csv")
    c = pd.read_csv(E.SAIDA / "comparacao_rankings.csv")
    v = pd.read_csv(E.SAIDA / "veredito_rankings.csv")
    janelas = {"expansiva", *(f"k={k}" for k in range(1, 6))}
    assert set(er["cenario"]) == set(E.CENARIOS) and set(er["janela"]) == janelas
    assert er.groupby(E.GRUPO).ngroups == len(E.CENARIOS) * len(janelas) * 2 * 2
    assert er.groupby("janela")["n_redes"].nunique().eq(1).all()
    assert (c["vence"] == ((c["mae_agregador"] < c["mae_algoritmo"]) & (c["placar_mae"] >= 0.6 - 1e-9))).all()
    assert sorted(v.loc[v["decide"] == 1, "etapa"]) == ["AF", "EM"]
