"""Resumos da execução real da previsão de t+1, para o notebook exibir (issue #46; `docs/PROTOCOLO.md`, G.7).

Lê as saídas congeladas de `saida/real/` (com `comment="#"`, por causa do cabeçalho da seção D) e grava em
`saida/real_resumo/` as tabelas que o `notebooks/04_previsao_t1.ipynb` desenha. Toda conta fica aqui, e o
notebook só lê, filtra e desenha (regra 4). Nenhum modelo é ajustado e nenhuma saída de `saida/real/` é alterada.

Tabelas (todas com todas as variáveis, inclusive as de grau zero, regra 7):
- `controle.csv`: o controle negativo (G.6), com o limite de `LIMIAR_EP` erros-padrão já multiplicado;
- `bate_persistencia.csv`: por janela (expansiva; deslizante de k anos) × etapa × algoritmo × histórico, o número
  de recortes, a fração em que o modelo bate a persistência e o MAE médio do modelo e da persistência (G.7);
- `teste_final.csv`: o teste final (t = 2024 → 2025), uma linha por etapa × histórico × algoritmo, persistência
  inclusive;
- `grau_rede_media.csv`: o grau ponderado de cada variável na rede média da expansiva e na rede do teste final,
  com a posição e a família;
- `grau_familia.csv`: o grau ponderado somado por família, nas mesmas redes (G.7: famílias lidas juntas);
- `redes_media_janela.csv` (H.2, issue #62): a rede média de cada janela (deslizante k = 1 a 5, expansiva, teste
  final) × etapa × histórico, calculada das redes de cada recorte (`redes.csv`), com o número de recortes;
- `grau_janela.csv` (H.2): o grau ponderado, a posição e a família de cada variável em cada uma dessas redes;
- `estabilidade.csv`: por janela × etapa × histórico × variável, a fração de recortes em que a variável fica entre
  as `TOPO` primeiras pelo grau ponderado e a posição mediana (G.7, estabilidade);
- `concordancia.csv`: por janela × etapa × histórico, o Spearman entre o ranking pelo grau ponderado e os de Borda
  e da média das posições, em cada recorte (mediana, mínimo e máximo).

**Famílias** (fixadas por prefixo do nome, sem olhar resultado): histórico (`abandono_tm1`, `reprovacao_tm1`,
`variacao_abandono_defasada`); contexto (`localizacao`, `dependencia`, `rede_publica`); as quatro dimensões de
infraestrutura do artigo (itens `iib_`, `ida_`, `idp_`, `iep_` e a proporção `dim_*_prop` de cada uma); o índice
composto (`iie_prop`); e os marcadores da fonte (`infra_*`).

**Rede média da deslizante.** O `deslizante/redes_media.csv` congelado junta os recortes de todos os k numa rede só
(H.2; `docs/DECISOES.md`, 2026-12-15). Ele não é lido aqui: a deslizante entra só por k, a partir das redes de cada
recorte.

Uso:
    python -m experimentos.previsao_t1.resumo_real
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd

from experimentos.previsao_t1 import contrato as C
from experimentos.previsao_t1 import redes as RD
from experimentos.previsao_t1 import rodar as X

PASTA = Path(__file__).resolve().parent
REAL = PASTA / "saida" / "real"
SAIDA = PASTA / "saida" / "real_resumo"
TOPO = 5                       # "entre as primeiras": fixado aqui, sem olhar o ranking
HISTORICO = {"abandono_tm1", "reprovacao_tm1", "variacao_abandono_defasada"}
CONTEXTO = {"localizacao", "dependencia", "rede_publica"}
ORDEM_FAMILIAS = ["histórico", "contexto", "iib", "ida", "idp", "iep", "iie (composto)", "marcadores"]


def familia(variavel: str) -> str:
    if variavel in HISTORICO:
        return "histórico"
    if variavel in CONTEXTO:
        return "contexto"
    if variavel.startswith("infra_"):
        return "marcadores"
    if variavel.startswith("iie"):
        return "iie (composto)"
    m = re.match(r"(?:dim_)?(iib|ida|idp|iep)_", variavel)
    if m:
        return m.group(1)
    raise ValueError(f"variável sem família: {variavel}")


def ler(nome: str, pasta: Path = REAL) -> pd.DataFrame:
    return pd.read_csv(pasta / nome, comment="#", dtype={"recorte": "string", "etapa": "string"})


def janela(recorte: pd.Series) -> pd.Series:
    """'expansiva', 'deslizante k=3' ou 'teste final', a partir do id do recorte."""
    k = recorte.str.extract(r"deslizante_k(\d+)_", expand=False)
    return (recorte.str.startswith("expansiva").map({True: "expansiva", False: None})
            .fillna(("deslizante k=" + k).where(k.notna()))
            .fillna(recorte.str.startswith("teste_final").map({True: "teste final", False: None})))


def controle(pasta: Path = REAL) -> pd.DataFrame:
    v = ler("controle_negativo/verificacao.csv", pasta)
    for m in ("mae", "rmse"):
        v[f"limite_{m}"] = X.LIMIAR_EP * v[f"ep_{m}"]
    return v


def bate_persistencia(pasta: Path = REAL) -> pd.DataFrame:
    met = pd.concat([ler(f"{j}/metricas.csv", pasta) for j in ("expansiva", "deslizante")], ignore_index=True)
    met["janela"] = janela(met["recorte"])
    modelos = met[met["algoritmo"] != "persistencia"]
    return (modelos.groupby(["janela", "etapa", "algoritmo", "historico"], as_index=False)
            .agg(n_recortes=("recorte", "nunique"), fracao_supera=("supera_persistencia", "mean"),
                 mae_medio=("mae", "mean"), mae_persistencia_medio=("mae_persistencia", "mean")))


def teste_final(pasta: Path = REAL) -> pd.DataFrame:
    m = ler("teste_final/metricas.csv", pasta)
    return m[["etapa", "historico", "algoritmo", "n_treino", "n_validacao", "mae", "rmse", "r2",
              "mae_persistencia", "supera_persistencia"]]


def grau_rede_media(pasta: Path = REAL) -> pd.DataFrame:
    partes = []
    for j, recorte in (("expansiva", "media"), ("teste final", "media")):
        g = ler(f"{j.replace(' ', '_')}/graus.csv", pasta)
        g = g[(g["recorte"] == recorte) & (g["tipo_no"] == "variavel")].copy()
        g["janela"] = j
        partes.append(g)
    g = pd.concat(partes, ignore_index=True).rename(columns={"no": "variavel"})
    g["familia"] = g["variavel"].map(familia)
    g = g.sort_values(["janela", "etapa", "historico", "grau_ponderado", "variavel"],
                      ascending=[True, True, True, False, True])
    g["posicao"] = g.groupby(["janela", "etapa", "historico"]).cumcount() + 1
    return g[["janela", "etapa", "historico", "posicao", "variavel", "familia", "grau", "grau_ponderado"]]


def redes_media_janela(pasta: Path = REAL) -> pd.DataFrame:
    """A rede média de cada janela (H.2), a partir das redes de cada recorte. Nenhuma junta dois k."""
    partes = []
    for j in ("expansiva", "deslizante", "teste_final"):
        redes = ler(f"{j}/redes.csv", pasta)
        redes["janela"] = janela(redes["recorte"])
        partes += [RD.media_recortes(r).assign(janela=nome) for nome, r in redes.groupby("janela", sort=True)]
    m = pd.concat(partes, ignore_index=True)
    return m[["janela", *(c for c in RD.COLUNAS_MEDIA if c != "recorte")]]


def grau_janela(redes_media: pd.DataFrame) -> pd.DataFrame:
    """O ranking de cada janela pelo grau ponderado na rede média dela (H.2), com todas as variáveis."""
    chave = ["janela", "etapa", "historico"]
    g = (redes_media.groupby([*chave, "variavel"], as_index=False)
         .agg(n_recortes=("n_recortes", "first"), grau=("aresta", "sum"), grau_ponderado=("peso", "sum")))
    g["familia"] = g["variavel"].map(familia)
    g = g.sort_values([*chave, "grau_ponderado", "variavel"], ascending=[True, True, True, False, True])
    g["posicao"] = g.groupby(chave).cumcount() + 1
    return g[[*chave, "n_recortes", "posicao", "variavel", "familia", "grau", "grau_ponderado"]].reset_index(drop=True)


def grau_familia(g: pd.DataFrame) -> pd.DataFrame:
    f = (g.groupby(["janela", "etapa", "historico", "familia"], as_index=False)
         .agg(grau_ponderado=("grau_ponderado", "sum"), n_variaveis=("variavel", "size")))
    f["familia"] = pd.Categorical(f["familia"], ORDEM_FAMILIAS, ordered=True)
    return f.sort_values(["janela", "etapa", "historico", "familia"]).reset_index(drop=True)


def _rankings(pasta: Path) -> pd.DataFrame:
    r = pd.concat([ler(f"{j}/rankings.csv", pasta) for j in ("expansiva", "deslizante")], ignore_index=True)
    r["janela"] = janela(r["recorte"])
    return r


def estabilidade(pasta: Path = REAL) -> pd.DataFrame:
    r = _rankings(pasta)
    r = r[r["agregador"] == "grau_ponderado"].copy()
    r["no_topo"] = (r["posicao"] <= TOPO).astype(int)
    e = (r.groupby(["janela", "etapa", "historico", "variavel"], as_index=False)
         .agg(n_recortes=("recorte", "nunique"), fracao_topo=("no_topo", "mean"),
              posicao_mediana=("posicao", "median")))
    e["familia"] = e["variavel"].map(familia)
    e["topo"] = TOPO
    return e


def concordancia(pasta: Path = REAL) -> pd.DataFrame:
    r = _rankings(pasta)
    chave = ["janela", "recorte", "etapa", "historico"]
    larga = r.pivot_table(index=[*chave, "variavel"], columns="agregador", values="posicao").reset_index()
    linhas = []
    for k, g in larga.groupby(chave):
        for outro in ("borda", "media_posicoes"):
            linhas.append({**dict(zip(chave, k)), "comparado_com": outro,
                           "spearman": g["grau_ponderado"].corr(g[outro], method="spearman")})
    c = pd.DataFrame(linhas)
    return (c.groupby(["janela", "etapa", "historico", "comparado_com"], as_index=False)
            .agg(n_recortes=("recorte", "nunique"), spearman_mediano=("spearman", "median"),
                 spearman_min=("spearman", "min"), spearman_max=("spearman", "max")))


def rodar(pasta: Path = REAL, saida: Path = SAIDA) -> dict[str, pd.DataFrame]:
    if not (pasta / "teste_final" / "metricas.csv").exists():
        raise FileNotFoundError(f"{pasta} não tem a execução real completa (python -m experimentos.previsao_t1.rodar "
                                "--modo real)")
    g = grau_rede_media(pasta)
    rmj = redes_media_janela(pasta)
    tabelas = {"controle": controle(pasta), "bate_persistencia": bate_persistencia(pasta),
               "teste_final": teste_final(pasta), "grau_rede_media": g, "grau_familia": grau_familia(g),
               "redes_media_janela": rmj, "grau_janela": grau_janela(rmj),
               "estabilidade": estabilidade(pasta), "concordancia": concordancia(pasta)}
    for nome, df in tabelas.items():
        C.gravar(df, saida / f"{nome}.csv")
    return tabelas


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--real", type=Path, default=REAL)
    ap.add_argument("--saida", type=Path, default=SAIDA)
    a = ap.parse_args(argv)
    if not (a.real / "teste_final" / "metricas.csv").exists():
        print(f"sem execução real em {a.real}: nada a resumir")
        return 0
    for nome, df in rodar(a.real, a.saida).items():
        print(f">>> {a.saida / (nome + '.csv')}  ({len(df)} linhas)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
