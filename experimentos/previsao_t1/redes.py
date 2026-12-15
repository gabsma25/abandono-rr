"""Rede bipartida algoritmo–variável, uma por recorte (issue #20, R2a).

Lê o `importancias.csv` (formato do `CONTRATO.md`) e monta, para cada recorte, uma rede com dois tipos de nó, os
algoritmos e as variáveis. A aresta algoritmo → variável pesa o quanto aquele algoritmo depende daquela variável
naquele recorte. Como AF e EM são modelos separados, e o modelo com histórico tem outras variáveis que o sem
histórico, cada **rede** é um recorte × etapa × histórico.

O peso de cada aresta sai em três passos, sempre dentro de um mesmo modelo (algoritmo × histórico × recorte × etapa):

1. **Média das sementes.** A importância de cada variável é a média do ΔMAE nas sementes de permutação.
2. **Negativos truncados em zero.** Uma variável cuja permutação, em média, não piora o MAE não tem importância para
   aquele modelo: vale 0, e não um número negativo que tiraria peso das outras.
3. **Normalização dentro de algoritmo × recorte.** Cada valor truncado é dividido pela soma dos valores truncados
   do modelo, e os pesos de um algoritmo somam 1. Assim um algoritmo cujo ΔMAE é grande em pontos percentuais (uma
   floresta, por exemplo) não pesa mais na rede que um de ΔMAE pequeno: cada algoritmo dá um voto do mesmo
   tamanho, repartido entre as variáveis. Se todos os valores do modelo forem 0 (nenhuma variável importa), todos
   os pesos ficam 0, e `soma_algoritmo` = 0 mostra isso.

Todas as variáveis que entraram em X ficam na tabela, inclusive as de peso 0 (regra 7: todas são reportadas).

**Quando existe aresta** (`docs/PROTOCOLO.md`, F.5): numa rede de um recorte, quando o ΔMAE é > 0 em **todas** as
sementes de permutação; na rede média, quando ela existe em **mais da metade** dos recortes. A coluna `aresta` (0/1)
diz isso. O peso não muda com a regra: um peso > 0 sem aresta continua na tabela e no mapa de calor.

**O `supera_persistencia` não filtra nada.** Ele é copiado para a tabela, para ser reportado, mas nenhum modelo sai
da rede por não superar a persistência: com os recortes de validação em anos que já serviram de teste, esse filtro
faria esses anos escolherem modelos (regra 10; revisão da Gabriela no PR #24).

A rede fica como uma tabela de arestas (`redes.csv`), sem biblioteca de grafos: `matriz()` dá a matriz de adjacência
algoritmo × variável de uma rede. A rede multiplex e o acoplamento entre recortes ficam para a R2 completa.

**Graus, rede média e gabarito (issue #41, R4).**

- `media_recortes()`: a rede de cada janela × etapa × histórico com o peso médio entre os recortes **daquela janela**
  (H.2, issue #62). Cada k da deslizante tem a sua (`recorte` = `media_k1` … `media_k5`); a expansiva e o teste
  final ficam com `media`. Os pesos de um algoritmo continuam somando 1. A aresta segue a regra da F.5 (mais da
  metade dos recortes da janela).
- `graus()` (`graus.csv`): uma linha por nó de cada rede, com o grau simples (quantas arestas) e o grau ponderado
  (soma dos pesos das arestas). Num nó de algoritmo o grau ponderado vale 1 (ou 0, se nenhuma variável importa),
  porque os pesos são normalizados dentro do algoritmo: ele só informa nos nós de variável, onde vai de 0 a
  `n_algoritmos` e é o mesmo valor do agregador `grau_ponderado` do `rankings.csv`.
- `arestas()` (`arestas.csv`): quando há gabarito (as variáveis plantadas do sintético), o número de arestas
  observado contra o esperado (n_algoritmos × n_plantadas no modelo: 4 × 3 = 12 com histórico, 4 × 2 = 8 sem, porque
  o `abandono_tm1` sai de X), as verdadeiras, as falsas e as que faltam, a precisão e a cobertura, e se as
  plantadas ocupam o topo do grau ponderado. As colunas com o final `_peso` repetem a contagem pela regra antiga
  (peso > 0), para as duas ficarem lado a lado (F.5). Com dados reais não há gabarito, e o `arestas.csv` não é gravado.
- `figuras()`: para a rede média de cada janela e histórico, a rede bipartida (dois tipos de nó, espessura da aresta = peso,
  plantadas destacadas) e o mapa de calor algoritmo × variável da matriz de adjacência, AF e EM lado a lado.

Uso:
    python -m experimentos.previsao_t1.redes --importancias CAMINHO/importancias.csv [--saida PASTA]
    python -m experimentos.previsao_t1.redes --importancias CAMINHO/importancias.csv --gabarito sintetico --figuras
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from experimentos.previsao_t1 import contrato as C

REDE = ["recorte", "etapa", "historico"]                   # uma rede
MODELO = [*REDE, "algoritmo"]                               # um modelo dentro da rede (algoritmo × recorte)
COLUNAS_REDES = ["recorte", "ano_validacao", "etapa", "historico", "algoritmo", "variavel", "n_sementes",
                 "importancia_media", "importancia_truncada", "soma_algoritmo", "peso", "aresta", "supera_persistencia"]
SAIDA_PADRAO = Path(__file__).resolve().parent / "saida"
RECORTE_MEDIA = "media"
COLUNAS_MEDIA = ["recorte", "etapa", "historico", "algoritmo", "variavel", "n_recortes", "peso",
                 "n_recortes_com_aresta", "aresta"]
COLUNAS_GRAUS = ["recorte", "etapa", "historico", "tipo_no", "no", "grau", "grau_ponderado", "plantada"]
COLUNAS_ARESTAS = ["recorte", "etapa", "historico", "n_algoritmos", "n_variaveis", "n_plantadas", "arestas_possiveis",
                   "arestas_observadas", "arestas_esperadas", "arestas_verdadeiras", "arestas_falsas",
                   "arestas_faltantes", "precisao", "cobertura", "plantadas_no_topo", "arestas_observadas_peso",
                   "arestas_verdadeiras_peso", "arestas_falsas_peso", "arestas_faltantes_peso", "precisao_peso",
                   "cobertura_peso"]
COR_ALGORITMO, COR_PLANTADA, COR_RUIDO = "#257de0", "#f47230", "#9a9a9a"
TINTA, TINTA_2 = "#191919", "#666666"


def montar_redes(imp: pd.DataFrame) -> pd.DataFrame:
    """A tabela de arestas de todas as redes: uma linha por recorte × etapa × histórico × algoritmo × variável."""
    C.validar_importancias(imp)
    r = (imp.groupby([*MODELO, "variavel"], as_index=False)
         .agg(ano_validacao=("ano_validacao", "first"),
              n_sementes=("semente", "nunique"),
              importancia_media=("importancia", "mean"),
              importancia_minima=("importancia", "min"),
              supera_persistencia=("supera_persistencia", "first")))
    r["importancia_truncada"] = r["importancia_media"].clip(lower=0.0)
    r["soma_algoritmo"] = r.groupby(MODELO)["importancia_truncada"].transform("sum")
    r["peso"] = (r["importancia_truncada"] / r["soma_algoritmo"]).where(r["soma_algoritmo"] > 0, 0.0)
    r["aresta"] = (r["importancia_minima"] > 0).astype("Int8")          # F.5: > 0 em todas as sementes
    r = r.sort_values([*REDE, "algoritmo", "variavel"], ascending=[True, True, False, True, True])
    return r[COLUNAS_REDES].reset_index(drop=True)


def matriz(redes: pd.DataFrame, recorte: str, etapa: str, historico: int) -> pd.DataFrame:
    """Matriz de adjacência de uma rede: linhas = algoritmos, colunas = variáveis, valores = pesos."""
    sel = redes[(redes["recorte"] == recorte) & (redes["etapa"] == etapa) & (redes["historico"] == historico)]
    if sel.empty:
        raise KeyError(f"não há rede para recorte={recorte}, etapa={etapa}, historico={historico}")
    return sel.pivot(index="algoritmo", columns="variavel", values="peso")


def rotulo_media(recorte: pd.Series) -> pd.Series:
    """O `recorte` da rede média a que cada recorte pertence: `media_k3` para `deslizante_k3_2015`, `media` nos outros."""
    k = recorte.astype("string").str.extract(r"deslizante_k(\d+)_", expand=False)
    return (RECORTE_MEDIA + "_k" + k).fillna(RECORTE_MEDIA).astype("string")


def media_recortes(redes: pd.DataFrame) -> pd.DataFrame:
    """A rede de cada janela × etapa × histórico com o peso médio entre os recortes da janela (H.2): nunca junta dois k."""
    r = redes.assign(media=rotulo_media(redes["recorte"]))
    m = (r.groupby(["media", "etapa", "historico", "algoritmo", "variavel"], as_index=False)
         .agg(n_recortes=("recorte", "nunique"), peso=("peso", "mean"), n_recortes_com_aresta=("aresta", "sum")))
    m["n_recortes_com_aresta"] = m["n_recortes_com_aresta"].astype("int64")
    m["aresta"] = (2 * m["n_recortes_com_aresta"] > m["n_recortes"]).astype("Int8")   # F.5: mais da metade
    m = m.rename(columns={"media": "recorte"})
    m = m.sort_values([*REDE, "algoritmo", "variavel"], ascending=[True, True, False, True, True])
    return m[COLUNAS_MEDIA].reset_index(drop=True)


def _plantada(variaveis: pd.Series, plantadas) -> pd.Series:
    if plantadas is None:
        return pd.Series(pd.NA, index=variaveis.index, dtype="Int8")
    return variaveis.isin(list(plantadas)).astype("Int8")


def graus(redes: pd.DataFrame, plantadas=None) -> pd.DataFrame:
    """Grau simples e grau ponderado de cada nó (algoritmo e variável) de cada rede.

    Aceita o `redes.csv` ou a saída de `media_recortes()`. `plantada` (0/1) só nos nós de variável e só com gabarito.
    """
    r = redes.assign(aresta=redes["aresta"].astype("int64"))
    partes = []
    for tipo, col in (("algoritmo", "algoritmo"), ("variavel", "variavel")):
        g = (r.groupby([*REDE, col], as_index=False)
             .agg(grau=("aresta", "sum"), grau_ponderado=("peso", "sum"))
             .rename(columns={col: "no"}))
        g["tipo_no"] = tipo
        g["plantada"] = _plantada(g["no"], plantadas) if tipo == "variavel" else pd.Series(pd.NA, index=g.index,
                                                                                           dtype="Int8")
        partes.append(g)
    out = pd.concat(partes, ignore_index=True)
    out["grau"] = out["grau"].astype("int64")
    out["tipo_no"] = out["tipo_no"].astype("string")
    out["no"] = out["no"].astype("string")
    out = out.sort_values([*REDE, "tipo_no", "grau_ponderado", "no"], ascending=[True, True, False, True, False, True])
    return out[COLUNAS_GRAUS].reset_index(drop=True)


def arestas(redes: pd.DataFrame, plantadas) -> pd.DataFrame:
    """Arestas observadas × gabarito em cada rede: a rede ideal liga todo algoritmo a toda plantada do modelo e a
    nenhuma outra variável. `plantadas_no_topo` = 1 se as k plantadas do modelo ocupam as k primeiras posições do
    grau ponderado (empate na fronteira conta como fora do topo)."""
    plantadas = set(plantadas)
    linhas = []
    for chave, g in redes.groupby(REDE, sort=True):
        vars_ = set(g["variavel"])
        alvo = plantadas & vars_
        n_alg, n_var, k = g["algoritmo"].nunique(), len(vars_), len(alvo)
        esperadas = n_alg * k
        contagem = {}
        for sufixo, existe in (("", g["aresta"] == 1), ("_peso", g["peso"] > 0)):     # regra da F.5 e a antiga
            obs = g[existe]
            n_v, n_obs = int(obs["variavel"].isin(list(alvo)).sum()), len(obs)
            contagem.update({
                f"arestas_observadas{sufixo}": n_obs, f"arestas_verdadeiras{sufixo}": n_v,
                f"arestas_falsas{sufixo}": n_obs - n_v, f"arestas_faltantes{sufixo}": esperadas - n_v,
                f"precisao{sufixo}": n_v / n_obs if n_obs else np.nan,
                f"cobertura{sufixo}": n_v / esperadas if esperadas else np.nan,
            })
        grau = g.groupby("variavel")["peso"].sum().sort_values(ascending=False)
        topo = (k > 0 and set(grau.index[:k]) == alvo
                and (k == len(grau) or grau.iloc[k - 1] > grau.iloc[k]))
        linhas.append({
            **dict(zip(REDE, chave)), "n_algoritmos": n_alg, "n_variaveis": n_var, "n_plantadas": k,
            "arestas_possiveis": n_alg * n_var, "arestas_esperadas": esperadas, **contagem,
            "plantadas_no_topo": int(topo),
        })
    out = pd.DataFrame(linhas, columns=COLUNAS_ARESTAS)
    for c in ("recorte", "etapa"):
        out[c] = out[c].astype("string")
    return out.sort_values(REDE, ascending=[True, True, False]).reset_index(drop=True)


def _ordem_variaveis(m: pd.DataFrame) -> list[str]:
    """Variáveis em ordem de grau ponderado (maior primeiro), empate pelo nome."""
    g = m.groupby("variavel")["peso"].sum().reset_index()
    return g.sort_values(["peso", "variavel"], ascending=[False, True])["variavel"].tolist()


def figuras(media: pd.DataFrame, pasta: str | Path, plantadas=None, rotulo: str = "",
            titulo: str = "") -> list[Path]:
    """Rede bipartida e mapa de calor da rede média, uma figura de cada por histórico, AF e EM lado a lado.
    `rotulo` abre o rodapé; `titulo` entra no título (no sintético, o cenário). Com mais de uma janela em `media`, cada
    uma sai nas suas figuras, com a janela no título e no nome do arquivo (`rede_media_k3_historico1.png`)."""
    janelas = sorted(media["recorte"].unique())
    if len(janelas) > 1:
        return [c for j in janelas for c in _figuras(media[media["recorte"] == j], pasta, plantadas, rotulo,
                                                     f"{titulo}, {j}" if titulo else j, f"{j}_")]
    return _figuras(media, pasta, plantadas, rotulo, titulo)


def _figuras(media: pd.DataFrame, pasta: str | Path, plantadas, rotulo: str, titulo: str,
             prefixo: str = "") -> list[Path]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    plantadas = set(plantadas or ())
    rodape = "Rede média dos recortes; peso = ΔMAE truncado e normalizado dentro do algoritmo (redes.py)."
    if rotulo:
        rodape = f"{rotulo}. {rodape}"
    saidas = []
    for historico in sorted(media["historico"].unique(), reverse=True):
        dh = media[media["historico"] == historico]
        etapas = sorted(dh["etapa"].unique())
        hist = "com histórico" if historico else "sem histórico"
        if titulo:
            hist = f"{titulo}, {hist}"

        # --- rede bipartida
        fig, axes = plt.subplots(1, len(etapas), figsize=(6.2 * len(etapas), 5.6), squeeze=False)
        for ax, etapa in zip(axes[0], etapas):
            m = dh[dh["etapa"] == etapa]
            algs = sorted(m["algoritmo"].unique())
            vars_ = _ordem_variaveis(m)
            ya = {a: 1 - (i + 0.5) / len(algs) for i, a in enumerate(algs)}
            yv = {v: 1 - (i + 0.5) / len(vars_) for i, v in enumerate(vars_)}
            for _, r in m[m["aresta"] == 1].iterrows():
                cor = COR_PLANTADA if r["variavel"] in plantadas else COR_RUIDO
                ax.plot([0, 1], [ya[r["algoritmo"]], yv[r["variavel"]]], color=cor, lw=0.6 + 9 * r["peso"],
                        alpha=0.55, solid_capstyle="round", zorder=1)
            grau = m.groupby("variavel")["peso"].sum()
            n_arestas = int((m["aresta"] == 1).sum())
            for a, y in ya.items():
                ax.scatter(0, y, s=260, marker="s", color=COR_ALGORITMO, zorder=3)
                ax.text(-0.09, y, a, ha="right", va="center", fontsize=9, color=TINTA)
            for v, y in yv.items():
                pl = v in plantadas
                ax.scatter(1, y, s=60 + 180 * grau[v], marker="o", zorder=3,
                           color=COR_PLANTADA if pl else "white", edgecolor=COR_PLANTADA if pl else COR_RUIDO, lw=1.5)
                ax.text(1.12, y, f"{v}{' (plantada)' if pl else ''}   {grau[v]:.2f}", ha="left", va="center",
                        fontsize=9, color=TINTA, fontweight="bold" if pl else "normal")
            ax.set_xlim(-0.75, 2.0)
            ax.set_ylim(0, 1)
            ax.axis("off")
            ax.set_title(f"{etapa}: {len(algs)} algoritmos × {len(vars_)} variáveis, {n_arestas} arestas",
                         fontsize=10, color=TINTA, loc="left")
        fig.suptitle(f"Rede algoritmo–variável, {hist} (número à direita = grau ponderado)", x=0.01, ha="left",
                     fontsize=12, color=TINTA)
        fig.text(0.01, 0.01, rodape + " Espessura da aresta = peso; aresta pela regra da F.5.", fontsize=7.5,
                 color=TINTA_2, ha="left", va="bottom")
        fig.tight_layout(rect=(0, 0.04, 1, 0.94))
        caminho = pasta / f"rede_{prefixo}historico{int(historico)}.png"
        fig.savefig(caminho, dpi=150, facecolor="white")
        plt.close(fig)
        saidas.append(caminho)

        # --- mapa de calor
        fig, axes = plt.subplots(1, len(etapas), figsize=(6.2 * len(etapas), 3.8), squeeze=False, sharey=True,
                                 layout="constrained")
        for ax, etapa in zip(axes[0], etapas):
            m = dh[dh["etapa"] == etapa]
            mat = m.pivot(index="algoritmo", columns="variavel", values="peso")[_ordem_variaveis(m)]
            im = ax.imshow(mat.to_numpy(dtype=float), cmap="Blues", vmin=0, vmax=1, aspect="auto")
            for i in range(mat.shape[0]):
                for j in range(mat.shape[1]):
                    v = float(mat.iat[i, j])
                    ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=8,
                            color="white" if v > 0.5 else TINTA)
            ax.set_yticks(range(mat.shape[0]), mat.index, fontsize=9)
            ax.tick_params(axis="y", labelleft=ax is axes[0][0])
            ax.set_xticks(range(mat.shape[1]), [f"{c} *" if c in plantadas else c for c in mat.columns],
                          rotation=35, ha="right", fontsize=8.5)
            ax.set_title(etapa, fontsize=10, color=TINTA, loc="left")
        fig.colorbar(im, ax=axes[0].tolist(), shrink=0.8, label="peso")
        fig.suptitle(f"Matriz de adjacência algoritmo × variável, {hist}" + (" (* = plantada)" if plantadas else ""),
                     x=0.01, ha="left", fontsize=12, color=TINTA)
        fig.text(0.01, -0.03, rodape, fontsize=7.5, color=TINTA_2, ha="left", va="top")
        caminho = pasta / f"mapa_calor_{prefixo}historico{int(historico)}.png"
        fig.savefig(caminho, dpi=150, facecolor="white", bbox_inches="tight")
        plt.close(fig)
        saidas.append(caminho)
    return saidas


def rodar(imp: pd.DataFrame, pasta: str | Path, plantadas=None, com_figuras: bool = False,
          rotulo: str = "") -> pd.DataFrame:
    """Monta as redes, grava `redes.csv` em `pasta` e, com elas, o `rankings.csv` (#21). É o que o `rodar.py` (#22)
    chama: assim a rede e os rankings saem juntos, sem o `rodar.py` precisar conhecer o `rankings.py`."""
    # import aqui dentro: o rankings.py importa este módulo
    from experimentos.previsao_t1 import rankings

    pasta = Path(pasta)
    redes = montar_redes(imp)
    C.gravar(redes, pasta / "redes.csv")
    rankings.rodar(redes, pasta)
    media = media_recortes(redes)
    C.gravar(media, pasta / "redes_media.csv")
    todas = pd.concat([redes[[*COLUNAS_MEDIA[:5], "peso", "aresta"]], media.drop(columns=["n_recortes", "n_recortes_com_aresta"])], ignore_index=True)
    C.gravar(graus(todas, plantadas), pasta / "graus.csv")
    if plantadas is not None:
        C.gravar(arestas(todas, plantadas), pasta / "arestas.csv")
    if com_figuras:
        figuras(media, pasta / "figuras", plantadas, rotulo)
    return redes


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--importancias", type=Path, required=True)
    ap.add_argument("--saida", type=Path, default=SAIDA_PADRAO)
    ap.add_argument("--gabarito", choices=("sintetico",), default=None,
                    help="compara as arestas com as plantadas do sintetico.py (só para importâncias do sintético)")
    ap.add_argument("--figuras", action="store_true", help="grava as figuras da rede média em SAIDA/figuras/")
    a = ap.parse_args(argv)
    plantadas = None
    if a.gabarito == "sintetico":
        from experimentos.previsao_t1 import sintetico
        plantadas = list(sintetico.PLANTADAS)
    redes = rodar(C.ler_importancias(a.importancias), a.saida, plantadas, a.figuras)
    n = redes.groupby(REDE).ngroups
    print(f">>> {a.saida / 'redes.csv'}  ({n} redes, {len(redes)} linhas, {int(redes['aresta'].sum())} arestas)")
    print(f">>> {a.saida / 'graus.csv'}, {a.saida / 'redes_media.csv'}")
    if plantadas is not None:
        ar = pd.read_csv(a.saida / "arestas.csv")
        med = ar[ar["recorte"].str.startswith(RECORTE_MEDIA)]
        print(f">>> {a.saida / 'arestas.csv'}")
        print(med[["recorte", "etapa", "historico", "arestas_observadas", "arestas_esperadas", "arestas_falsas",
                   "arestas_faltantes", "plantadas_no_topo"]].to_string(index=False))
    if a.figuras:
        print(f">>> figuras em {a.saida / 'figuras'}")


if __name__ == "__main__":
    main()
