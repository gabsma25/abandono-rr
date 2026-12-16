"""Erro (MAE e RMSE) de cada ranking de variáveis contra o gabarito sintético, por janela (issue #63, H3).

Pergunta (`docs/PROTOCOLO.md`, H.3): o ranking de consenso (a centralidade) erra menos que o de cada um dos quatro
algoritmos sozinho? O erro é entre a **posição** que o ranking dá a cada variável e a posição verdadeira, a do
`sintetico.gabarito`. Não é o erro da previsão do abandono.

Entradas, as que já existem em `saida/sintetico/<cenario>/` (nenhum modelo é ajustado e nenhum dado real é lido):
- `baseline/redes.csv` (`baseline_sintetica.py`): a janela expansiva;
- `serie_janelas/redes.csv` (`serie_janelas.py`, folga 1): a deslizante de k = 1 a 5;
- todo `rankings*.csv` dessas pastas. Um agregador novo entra só por estar num desses arquivos, no formato do
  `rankings.py`. Os três do `rankings.py` são montados do `redes.csv` quando a pasta não os tem (a baseline não os grava).

Saídas:
- `saida/sintetico/<cenario>/erro_rankings/erro_por_rede.csv` (fora do git): MAE e RMSE de cada ranking em cada rede;
- `saida/sintetico_resumo/` (no git, para o notebook 04):
  - `erro_rankings.csv`: MAE e RMSE médios de cada ranking por cenário × janela × etapa × histórico;
  - `comparacao_rankings.csv`: cada agregador contra cada algoritmo, com o placar e se vence (H.3);
  - `veredito_rankings.csv`: quantos algoritmos cada agregador vence e o veredito. `decide` = 1 no caso que decide.

Uso:
    python -m experimentos.previsao_t1.erro_rankings
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from experimentos.previsao_t1 import contrato as C
from experimentos.previsao_t1 import modelos as M
from experimentos.previsao_t1 import rankings as RK
from experimentos.previsao_t1 import redes as RD
from experimentos.previsao_t1 import sintetico as S

PASTA_SINTETICO = M.SAIDA_PADRAO / "sintetico"
SAIDA = M.SAIDA_PADRAO / "sintetico_resumo"
FONTES = ("baseline", "serie_janelas")
CENARIOS = ("facil", "parelho", "dificil")
PLACAR_MIN = 0.60                       # H.3: fração mínima das redes em que o agregador ganha (empate vale meio)
EMPATE = 1e-9                           # diferença de erro abaixo disto é empate (arredondamento de ponto flutuante)
DECIDE = {"cenario": "parelho", "janela": "expansiva", "historico": 1, "agregador": "grau_ponderado"}   # H.3
PREFIXO_ALGORITMO = "so_"
GRUPO = ["cenario", "janela", "etapa", "historico"]
COLUNAS_POSICOES = [*RD.REDE, "ranking", "tipo", "variavel", "posicao"]


def janela(recorte: pd.Series) -> pd.Series:
    """`k=3` para `g0_deslizante_k3_2015` e `expansiva` para `g0_expansiva_2015`. Outro id é erro."""
    r = recorte.astype("string")
    j = ("k=" + r.str.extract(r"deslizante_k(\d+)_", expand=False)).fillna(
        r.str.contains("expansiva_").map({True: "expansiva", False: pd.NA}))
    if j.isna().any():
        raise ValueError(f"recorte sem janela: {sorted(r[j.isna()].unique())[:5]}")
    return j.astype("string")


def posicoes_algoritmos(redes: pd.DataFrame) -> pd.DataFrame:
    """O ranking de cada algoritmo sozinho, pelo próprio peso (`so_<algoritmo>`), com a posição média nos empates."""
    p = redes[[*RD.MODELO, "variavel", "peso"]].copy()
    p["posicao"] = p.groupby(RD.MODELO)["peso"].rank(ascending=False, method="average")
    p["ranking"] = PREFIXO_ALGORITMO + p["algoritmo"].astype(str)
    return p.assign(tipo="algoritmo")[COLUNAS_POSICOES]


def posicoes_agregadores(rankings: pd.DataFrame) -> pd.DataFrame:
    """A posição de cada agregador, com os empates do arquivo refeitos para a posição média."""
    p = rankings.rename(columns={"agregador": "ranking", "posicao": "posicao_arquivo"}).copy()
    if p.duplicated([*RD.REDE, "ranking", "variavel"]).any():
        raise ValueError("rankings repetem agregador × variável numa rede")
    p["posicao"] = p.groupby([*RD.REDE, "ranking"])["posicao_arquivo"].rank(method="average")
    return p.assign(tipo="agregador")[COLUNAS_POSICOES]


def erros(posicoes: pd.DataFrame, gabarito: pd.DataFrame) -> pd.DataFrame:
    """MAE e RMSE de cada ranking em cada rede. A posição verdadeira é refeita entre as variáveis de cada rede."""
    efeito = gabarito[["variavel", "efeito_padronizado"]].astype({"variavel": str})
    p = posicoes.astype({"variavel": str}).merge(efeito, on="variavel", how="left", validate="many_to_one")
    if p["efeito_padronizado"].isna().any():
        raise ValueError("variável fora do gabarito: " +
                         ", ".join(sorted(p.loc[p["efeito_padronizado"].isna(), "variavel"].unique())))
    chave = [*RD.REDE, "ranking", "tipo"]
    p["verdadeira"] = p.groupby(chave)["efeito_padronizado"].rank(ascending=False, method="average")
    d = p["posicao"] - p["verdadeira"]
    p = p.assign(abs_=d.abs(), quad=d ** 2)
    e = p.groupby(chave, as_index=False).agg(n_variaveis=("variavel", "size"), mae=("abs_", "mean"), mse=("quad", "mean"))
    n_rede = p.groupby(RD.REDE)["variavel"].nunique().rename("n_rede").reset_index()
    e = e.merge(n_rede, on=RD.REDE, how="left", validate="many_to_one")
    if (e["n_variaveis"] != e["n_rede"]).any():
        raise ValueError("um ranking não tem todas as variáveis da rede")
    e["rmse"] = np.sqrt(e["mse"])
    return e[[*chave, "n_variaveis", "mae", "rmse"]]


def comparar(por_rede: pd.DataFrame) -> pd.DataFrame:
    """Cada agregador contra cada algoritmo, nas mesmas redes (H.3). `vence` usa só o MAE."""
    chave = [*GRUPO, "recorte"]
    col = [*chave, "ranking", "mae", "rmse"]
    ag = por_rede.loc[por_rede["tipo"] == "agregador", col].rename(columns={"ranking": "agregador"})
    al = por_rede.loc[por_rede["tipo"] == "algoritmo", col].rename(columns={"ranking": "algoritmo"})
    j = ag.merge(al, on=chave, how="left", suffixes=("_agregador", "_algoritmo"), validate="many_to_many")
    if j["algoritmo"].isna().any():
        raise ValueError("há rede com agregador e sem algoritmo")
    for m in ("mae", "rmse"):
        dif = j[f"{m}_algoritmo"] - j[f"{m}_agregador"]
        j[f"placar_{m}"] = np.where(dif.abs() < EMPATE, 0.5, (dif > 0).astype(float))
        j[f"empate_{m}"] = (dif.abs() < EMPATE).astype(float)
    c = (j.groupby([*GRUPO, "agregador", "algoritmo"], as_index=False)
         .agg(n_redes=("recorte", "nunique"), mae_agregador=("mae_agregador", "mean"),
              mae_algoritmo=("mae_algoritmo", "mean"), placar_mae=("placar_mae", "mean"),
              empates_mae=("empate_mae", "mean"), rmse_agregador=("rmse_agregador", "mean"),
              rmse_algoritmo=("rmse_algoritmo", "mean"), placar_rmse=("placar_rmse", "mean")))
    menor = c["mae_agregador"] < c["mae_algoritmo"] - EMPATE
    c["vence"] = (menor & (c["placar_mae"] >= PLACAR_MIN - EMPATE)).astype(int)
    return c


def veredito(comparacao: pd.DataFrame) -> pd.DataFrame:
    """MELHOR QUE OS QUATRO, EM PARTE ou NÃO É MELHOR (H.3), por agregador e grupo."""
    v = (comparacao.groupby([*GRUPO, "agregador"], as_index=False)
         .agg(n_redes=("n_redes", "first"), n_algoritmos=("algoritmo", "nunique"), n_vencidos=("vence", "sum")))
    if (v["n_algoritmos"] != len(M.ALGORITMOS)).any():
        raise ValueError(f"a H.3 compara com os {len(M.ALGORITMOS)} algoritmos, e falta algum")
    v["veredito"] = np.select([v["n_vencidos"] == v["n_algoritmos"], v["n_vencidos"] > 0],
                              ["MELHOR QUE OS QUATRO", "EM PARTE"], default="NÃO É MELHOR")
    v["decide"] = np.logical_and.reduce([v[c] == x for c, x in DECIDE.items()]).astype(int)
    return v


def _ler(caminho: Path) -> pd.DataFrame:
    return pd.read_csv(caminho, comment="#", dtype={"recorte": "string", "etapa": "string"})


def rankings_da_pasta(pasta: Path, redes: pd.DataFrame) -> pd.DataFrame:
    """Todos os agregadores dos `rankings*.csv` da pasta, mais os do `rankings.py` que faltarem nela."""
    col = [*RD.REDE, "agregador", "variavel", "posicao"]
    partes = [_ler(a)[col] for a in sorted(pasta.glob("rankings*.csv"))]
    achados = {a for p in partes for a in p["agregador"].unique()}
    if faltam := set(RK.AGREGADORES) - achados:
        base = RK.montar_rankings(redes)
        partes.append(base.loc[base["agregador"].isin(faltam), col])
    rk = pd.concat(partes, ignore_index=True)
    n = redes.groupby(RD.REDE).ngroups
    for nome, d in rk.groupby("agregador"):
        if d.groupby(RD.REDE).ngroups != n:
            raise ValueError(f"{pasta}: o agregador {nome} não cobre todas as redes")
    return rk


def erro_por_rede(cenario: str, raiz: Path = PASTA_SINTETICO) -> pd.DataFrame:
    partes = []
    for fonte in FONTES:
        pasta = raiz / cenario / fonte
        if not (pasta / "redes.csv").exists():
            raise FileNotFoundError(f"falta {pasta / 'redes.csv'}: rode o baseline_sintetica.py e o serie_janelas.py "
                                    "(--folga 1) antes")
        redes = _ler(pasta / "redes.csv")
        pos = pd.concat([posicoes_algoritmos(redes), posicoes_agregadores(rankings_da_pasta(pasta, redes))],
                        ignore_index=True)
        partes.append(erros(pos, S.gabarito(cenario)))
    e = pd.concat(partes, ignore_index=True)
    e.insert(0, "janela", janela(e["recorte"]))
    e.insert(0, "cenario", cenario)
    return e


def resumo(por_rede: pd.DataFrame) -> pd.DataFrame:
    return (por_rede.groupby([*GRUPO, "ranking", "tipo"], as_index=False)
            .agg(n_redes=("recorte", "nunique"), mae_medio=("mae", "mean"), rmse_medio=("rmse", "mean")))


def rodar(raiz: Path = PASTA_SINTETICO, saida: Path = SAIDA, cenarios=CENARIOS) -> dict[str, pd.DataFrame]:
    partes = []
    for cenario in cenarios:
        e = erro_por_rede(cenario, raiz)
        C.gravar(e, raiz / cenario / "erro_rankings" / "erro_por_rede.csv")
        partes.append(e)
    por_rede = pd.concat(partes, ignore_index=True)
    c = comparar(por_rede)
    tabelas = {"erro_rankings": resumo(por_rede), "comparacao_rankings": c, "veredito_rankings": veredito(c)}
    for nome, df in tabelas.items():
        C.gravar(df, saida / f"{nome}.csv")
    return {"por_rede": por_rede, **tabelas}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--sintetico", type=Path, default=PASTA_SINTETICO)
    ap.add_argument("--saida", type=Path, default=SAIDA)
    a = ap.parse_args(argv)
    r = rodar(a.sintetico, a.saida)
    v = r["veredito_rankings"]
    print("O caso que decide (H.3):")
    print(v[v["decide"] == 1].to_string(index=False))
    print(f">>> {a.saida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
