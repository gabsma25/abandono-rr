"""Baseline sintética da previsão de t+1: fácil, parelho e difícil, com as sementes e as medidas da F.6 (#38, B2).

Pergunta (`docs/PROTOCOLO.md`, F.2): no sintético, com resposta conhecida, a cadeia modelos → permutação → rede →
grau ponderado recupera as variáveis plantadas — o conjunto, o topo e a ordem — e em que cenário ela deixa de
recuperar? Rodam os três cenários da F.3: o *fácil* (teste de sanidade, F.7), o *parelho* (o cenário que decide,
F.7) e o *difícil* (veredito reportado; falhar ali é resultado, não defeito). O *difícil* entrou depois de corrigido
o sinal do efeito não linear na F.3, antes de qualquer modelo nele (`docs/DECISOES.md`, 2026-12-14).

Desenho (F.6, F.7, F.9, F.10):
- **sementes (F.9):** geração 0 a 4 (cada uma gera o sintético inteiro e roda a cadeia completa), modelo 0 fixo,
  permutação 0 a 4 (`importancias.SEMENTES_PERMUTACAO`);
- **recortes expansivos** do `recortes.py`, com os padrões (`folga=1`, `MIN_ANOS_TREINO=3`);
- **4 algoritmos** (`modelos.ALGORITMOS`) × com e sem histórico × AF e EM;
- para distinguir as redes de cada semente de geração sem mudar o `redes.py`, o `recorte` de cada linha ganha o
  prefixo `g{semente}_` (`gN_expansiva_T_V`); a rede média de cada semente de geração vira `recorte = "gN_media"`;
  nenhum dos dois muda a regra de tempo, é só um rótulo;
- **medidas da F.6** (`acerto_metodo.medidas`), com a regra de aresta da F.5: por rede (semente de geração ×
  recorte × etapa × histórico) **e** na rede média de cada semente de geração (`acerto_metodo.csv`, com
  `is_media` dizendo qual é qual);
- **o veredito (F.7)**, em cada cenário (o que decide é o do *parelho*), juntando as sementes de geração por
  recorte (as linhas com `is_media` = 0), por etapa × histórico;
- **no fácil, o veredito é o teste de sanidade** (F.7): se o critério que decide falhar em alguma etapa ×
  histórico do fácil, a rodada para (suspeita de defeito na cadeia, não resultado) e a causa vai para o
  `docs/DECISOES.md`.

Nenhum dado real é lido: só `sintetico.gerar_pares`.

Saídas em `experimentos/previsao_t1/saida/sintetico/<cenario>/baseline/` (fora do git):
- `metricas.csv`: MAE, RMSE e R² de cada algoritmo contra a persistência (F-d), uma linha por semente de geração
  × algoritmo × histórico × recorte × etapa (mais a persistência);
- `importancias.csv`, `redes.csv`, `redes_media.csv`: os do `importancias.py` e do `redes.py`, com o `recorte`
  prefixado pela semente de geração;
- `graus.csv` (#41): o grau simples e o ponderado de cada nó, por rede e na rede média de cada semente de geração;
- `figuras/` (#41): a rede 4 × 7 e o mapa de calor da rede média da semente de geração `SEMENTE_FIGURA`, a mesma
  nos três cenários (`docs/DECISOES.md`, 2026-12-14);
- `acerto_metodo.csv`: as medidas da F.6 e as arestas observadas contra o gabarito, pela regra da F.5 e pela antiga
  (colunas `_peso`), por rede e na rede média de cada semente de geração;
- `posicoes_plantadas.csv`: a posição de cada plantada no grau ponderado (F.6, "ao lado, a posição de cada
  plantada"), por rede e na rede média de cada semente de geração (`is_media`);
- `veredito.csv`: o veredito da F.7 (só nas linhas que não são a rede média);
- `ganho_persistencia.png`: o MAE de cada algoritmo contra a persistência, por cenário;
- `acerto_metodo.png`: o acerto do método (fração com plantadas no topo) por cenário.

Uso:
    python -m experimentos.previsao_t1.baseline_sintetica
        # fácil, parelho e difícil — dezenas de minutos ou mais; para no fácil se o critério que decide falhar (F.7)
    python -m experimentos.previsao_t1.baseline_sintetica --cenario parelho
"""
from __future__ import annotations

import argparse
import dataclasses
import sys
import time
from pathlib import Path

import pandas as pd

from experimentos.previsao_t1 import acerto_metodo as AM
from experimentos.previsao_t1 import contrato as C
from experimentos.previsao_t1 import importancias as I
from experimentos.previsao_t1 import modelos as M
from experimentos.previsao_t1 import recortes as R
from experimentos.previsao_t1 import redes as RD
from experimentos.previsao_t1 import sintetico as S

PASTA_SINTETICO = M.SAIDA_PADRAO / "sintetico"
SEMENTES_GERACAO = tuple(range(5))              # F.9
SEMENTE_MODELO = 0                              # F.9
SEMENTE_FIGURA = 0                              # a da F.3 (efeitos do gabarito); docs/DECISOES.md, 2026-12-14
CENARIOS_PADRAO = ("facil", "parelho", "dificil")   # F.3; o difícil entrou em 2026-12-14 (docs/DECISOES.md)
ROTULO_CENARIO = {"facil": "fácil", "parelho": "parelho", "dificil": "difícil"}     # nos títulos das figuras
CENARIO_SANIDADE = "facil"                      # F.7: se o critério que decide falhar aqui, para
CENARIO_DECIDE = "parelho"                      # F.7: o veredito que decide

COLUNAS_METRICAS = ["semente_geracao", *M.COLUNAS_METRICAS]
COLUNAS_ACERTO = ["semente_geracao", "is_media", *AM.COLUNAS_MEDIDAS]
COLUNAS_POSICOES = ["semente_geracao", "is_media", *AM.COLUNAS_POSICOES]

# Cores (paleta validada).
COR_ALG = {"ridge": "#257de0", "random_forest": "#f47230", "mlp_professor": "#2fa87a", "mlp_64_32": "#9a6bd6"}
TINTA, TINTA_2, GRADE, EIXO = "#191919", "#666666", "#e7e7e7", "#c2c2c2"


class CriterioFalhouNoFacil(RuntimeError):
    """F.7: o critério que decide não passou no cenário de sanidade (fácil). Suspeita de defeito, não resultado."""


def _semente_geracao(recorte_id: str) -> int:
    return int(recorte_id.split("_", 1)[0][1:])            # "g3_expansiva_2015" / "g3_media" -> 3


def pasta_padrao(cenario: str) -> Path:
    return PASTA_SINTETICO / cenario / "baseline"


def rodar_cenario(cenario: str, sementes_geracao=SEMENTES_GERACAO, semente_modelo: int = SEMENTE_MODELO,
                  algoritmos=M.ALGORITMOS, n_escolas: int = 120, log=print) -> dict:
    """Roda as sementes de geração do cenário com os recortes expansivos. Não grava nada."""
    partes_met, partes_imp, t0 = [], [], time.time()
    for i, g in enumerate(sementes_geracao, 1):
        pares = S.gerar_pares(g, n_escolas=n_escolas, cenario=cenario)
        recortes = R.gerar_recortes(pares["ano"].unique())
        if not recortes:
            raise ValueError(f"nenhum recorte expansivo com esses anos (cenario={cenario})")
        recortes = [dataclasses.replace(r, id=f"g{g}_{r.id}") for r in recortes]
        met, imp = I.rodar(pares, recortes, algoritmos=algoritmos, semente=semente_modelo)
        met = met.copy()
        met.insert(0, "semente_geracao", g)
        partes_met.append(met)
        partes_imp.append(imp)                  # imp fica no formato do contrato: a semente de geração só no `recorte`
        log(f"  cenario={cenario}  semente de geração {g}  ({i}/{len(sementes_geracao)})  {time.time() - t0:7.0f} s")
    met = pd.concat(partes_met, ignore_index=True).sort_values(
        ["semente_geracao", "ano_validacao", "etapa", "algoritmo", "historico"]).reset_index(drop=True)
    imp = pd.concat(partes_imp, ignore_index=True)
    redes = RD.montar_redes(imp)

    partes_media = []
    for g in sementes_geracao:
        redes_g = redes[redes["recorte"].map(_semente_geracao) == g]
        media_g = RD.media_recortes(redes_g)
        media_g["recorte"] = f"g{g}_media"
        partes_media.append(media_g)
    redes_media = pd.concat(partes_media, ignore_index=True)[RD.COLUNAS_MEDIA]

    gabarito = S.gabarito(cenario)
    plantadas = list(S.PLANTADAS)
    graus_rec = RD.graus(redes, plantadas)
    graus_med = RD.graus(redes_media, plantadas)
    med_rec = AM.medidas(graus_rec, redes, gabarito, plantadas)
    med_rec.insert(0, "is_media", 0)
    med_med = AM.medidas(graus_med, redes_media, gabarito, plantadas)
    med_med.insert(0, "is_media", 1)
    acerto = pd.concat([med_rec, med_med], ignore_index=True)
    acerto.insert(0, "semente_geracao", acerto["recorte"].map(_semente_geracao))
    acerto = acerto[COLUNAS_ACERTO].sort_values(
        ["is_media", "semente_geracao", "recorte", "etapa", "historico"]).reset_index(drop=True)

    pos_rec = AM.posicoes_plantadas(graus_rec, plantadas)
    pos_rec.insert(0, "is_media", 0)
    pos_med = AM.posicoes_plantadas(graus_med, plantadas)
    pos_med.insert(0, "is_media", 1)
    posicoes = pd.concat([pos_rec, pos_med], ignore_index=True)
    posicoes.insert(0, "semente_geracao", posicoes["recorte"].map(_semente_geracao))
    posicoes = posicoes[COLUNAS_POSICOES].sort_values(
        ["is_media", "semente_geracao", "recorte", "etapa", "historico", "posicao"]).reset_index(drop=True)

    veredito = AM.veredito(acerto[acerto["is_media"] == 0])
    return {"posicoes_plantadas": posicoes, "metricas": met, "importancias": imp, "redes": redes, "redes_media": redes_media,
            "graus": pd.concat([graus_rec, graus_med], ignore_index=True),
            "acerto_metodo": acerto, "veredito": veredito, "gabarito": gabarito}


def figuras_rede(redes_media: pd.DataFrame, cenario: str, pasta: Path) -> list[Path]:
    """A rede 4 × 7 e o mapa de calor do cenário (#41), na rede média da semente de geração `SEMENTE_FIGURA`.
    Sem essa semente na rodada, não desenha outra no lugar: devolve uma lista vazia."""
    media = redes_media[redes_media["recorte"] == f"g{SEMENTE_FIGURA}_media"]
    if media.empty:
        return []
    nome = ROTULO_CENARIO[cenario]
    return RD.figuras(media, pasta, S.PLANTADAS, titulo=f"cenário {nome}",
                      rotulo=f"Dados SINTÉTICOS, cenário {nome}, semente de geração {SEMENTE_FIGURA}")


def grafico_ganho_persistencia(met: dict[str, pd.DataFrame], caminho: Path) -> Path:
    """MAE de cada algoritmo contra a persistência, por cenário × etapa (média entre recortes e sementes)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cenarios = list(met)
    etapas = sorted(set().union(*[set(m["etapa"]) for m in met.values()]))
    fig, eixos = plt.subplots(1, len(etapas), figsize=(5.0 * len(etapas) + 0.6, 4.2), squeeze=False, sharey=True)
    largura = 0.8 / len(cenarios)
    opacidade = {c: 1.0 - 0.65 * i / max(1, len(cenarios) - 1) for i, c in enumerate(cenarios)}   # 1º = mais opaco
    for j, etapa in enumerate(etapas):
        ax = eixos[0][j]
        for i, cenario in enumerate(cenarios):
            m = met[cenario]
            m = m[(m["etapa"] == etapa) & (m["historico"] == 1)]
            res = (m[m["algoritmo"] != "persistencia"].groupby("algoritmo", as_index=False)["mae"].mean())
            pers = m.loc[m["algoritmo"] == "persistencia", "mae"].mean()
            algs = [a for a in M.ALGORITMOS if a in set(res["algoritmo"])]
            xs = [algs.index(a) + i * largura for a in algs]
            ax.bar(xs, [res.set_index("algoritmo").loc[a, "mae"] for a in algs], width=largura,
                  color=[COR_ALG[a] for a in algs], alpha=opacidade[cenario])
            ax.axhline(pers, color=TINTA_2, lw=1.2, ls=(0, (4, 3)))
        ax.set_xticks([k + largura * (len(cenarios) - 1) / 2 for k in range(len(M.ALGORITMOS))])
        ax.set_xticklabels(M.ALGORITMOS, rotation=25, ha="right", fontsize=8.5)
        ax.set_title(etapa, fontsize=10, color=TINTA, loc="left")
        ax.grid(axis="y", color=GRADE, lw=0.8)
        ax.set_axisbelow(True)
        for lado in ("top", "right"):
            ax.spines[lado].set_visible(False)
        if j == 0:
            ax.set_ylabel("MAE médio, com histórico (p.p.)", color=TINTA_2, fontsize=9)
    # a cor identifica o algoritmo; a opacidade identifica o cenário (1a barra = mais opaca), por isso a legenda
    # usa um cinza neutro na opacidade de cada cenário, não a cor de um algoritmo qualquer.
    from matplotlib.patches import Patch
    alças = [Patch(facecolor=TINTA_2, alpha=opacidade[cenario], label=cenario) for cenario in cenarios]
    fig.legend(handles=alças, loc="upper left", ncol=len(cenarios), frameon=False, fontsize=9, labelcolor=TINTA_2,
              bbox_to_anchor=(0.005, 0.99))
    fig.suptitle("MAE por algoritmo × cenário, contra a persistência (linha tracejada)", x=0.01, ha="left",
                fontsize=12, color=TINTA, y=1.06)
    fig.text(0.01, -0.02, "Dados SINTÉTICOS. Média entre recortes expansivos e sementes de geração; "
             "fonte: metricas.csv de cada cenário.", fontsize=7.5, color=TINTA_2, ha="left", va="top")
    fig.tight_layout(rect=(0, 0.02, 1, 0.88))
    caminho.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(caminho, dpi=150, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    return caminho


def grafico_acerto_metodo(acerto: dict[str, pd.DataFrame], caminho: Path) -> Path:
    """Fração de redes com plantadas no topo (F.5), por cenário × etapa × histórico (sem a rede média)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cenarios = list(acerto)
    etapas = sorted(set().union(*[set(a["etapa"]) for a in acerto.values()]))
    fig, eixos = plt.subplots(1, len(etapas), figsize=(4.4 * len(etapas) + 0.6, 4.0), squeeze=False, sharey=True)
    cor_hist = {1: "#257de0", 0: "#f47230"}
    rotulo_hist = {1: "com histórico", 0: "sem histórico"}
    largura = 0.35
    for j, etapa in enumerate(etapas):
        ax = eixos[0][j]
        for i, cenario in enumerate(cenarios):
            a = acerto[cenario]
            a = a[(a["etapa"] == etapa) & (a["is_media"] == 0)]
            for hist in (1, 0):
                frac = a.loc[a["historico"] == hist, "plantadas_no_topo"].mean()
                ax.bar(i + (0.5 - hist) * largura, frac, width=largura, color=cor_hist[hist],
                      label=rotulo_hist[hist] if (i == 0 and j == 0) else None)
        ax.axhline(AM.CRITERIO_DECIDE, color=TINTA_2, lw=1.2, ls=(0, (4, 3)))
        ax.set_xticks(range(len(cenarios)))
        ax.set_xticklabels(cenarios, fontsize=9)
        ax.set_ylim(0, 1.05)
        ax.set_title(etapa, fontsize=10, color=TINTA, loc="left")
        ax.grid(axis="y", color=GRADE, lw=0.8)
        ax.set_axisbelow(True)
        for lado in ("top", "right"):
            ax.spines[lado].set_visible(False)
        if j == 0:
            ax.set_ylabel("fração de redes com plantadas no topo", color=TINTA_2, fontsize=9)
    fig.legend(loc="upper left", ncol=2, frameon=False, fontsize=9, labelcolor=TINTA_2, bbox_to_anchor=(0.005, 0.99))
    fig.suptitle(f"Acerto do método (F.5/F.6) por cenário; linha tracejada = critério que decide (F.7, "
                f"{AM.CRITERIO_DECIDE:.0%})", x=0.01, ha="left", fontsize=11.5, color=TINTA, y=1.08)
    fig.text(0.01, -0.02, "Dados SINTÉTICOS. Redes individuais (sem a rede média); fonte: acerto_metodo.csv de "
             "cada cenário.", fontsize=7.5, color=TINTA_2, ha="left", va="top")
    fig.tight_layout(rect=(0, 0.02, 1, 0.86))
    caminho.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(caminho, dpi=150, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    return caminho


def rodar(cenarios=CENARIOS_PADRAO, sementes_geracao=SEMENTES_GERACAO, semente_modelo: int = SEMENTE_MODELO,
          algoritmos=M.ALGORITMOS, n_escolas: int = 120, parar_na_sanidade: bool = True, log=print) -> dict:
    """Roda cada cenário, grava as saídas em `pasta_padrao(cenario)` e os dois gráficos comparando os cenários.

    Levanta `CriterioFalhouNoFacil` se `parar_na_sanidade` e o critério que decide (F.7) falhar no fácil."""
    out = {}
    for cenario in cenarios:
        log(f">>> cenario={cenario}")
        res = rodar_cenario(cenario, sementes_geracao, semente_modelo, algoritmos, n_escolas, log=log)
        pasta = pasta_padrao(cenario)
        pasta.mkdir(parents=True, exist_ok=True)
        C.gravar(res["metricas"], pasta / "metricas.csv")
        C.gravar(res["importancias"], pasta / "importancias.csv")
        C.gravar(res["redes"], pasta / "redes.csv")
        C.gravar(res["redes_media"], pasta / "redes_media.csv")
        C.gravar(res["graus"], pasta / "graus.csv")
        C.gravar(res["acerto_metodo"], pasta / "acerto_metodo.csv")
        C.gravar(res["posicoes_plantadas"], pasta / "posicoes_plantadas.csv")
        C.gravar(res["veredito"], pasta / "veredito.csv")
        if not figuras_rede(res["redes_media"], cenario, pasta / "figuras"):
            log(f"  sem figura da rede: a semente de geração {SEMENTE_FIGURA} não está na rodada")
        out[cenario] = res
        if cenario == CENARIO_SANIDADE and parar_na_sanidade and not (res["veredito"]["criterio_decide"]).all():
            raise CriterioFalhouNoFacil(
                f"o critério que decide (F.7) não passou no cenário de sanidade ({CENARIO_SANIDADE}):\n"
                f"{res['veredito'].to_string(index=False)}")
    if len(out) > 1:
        grafico_ganho_persistencia({c: r["metricas"] for c, r in out.items()},
                                   PASTA_SINTETICO / "ganho_persistencia.png")
        grafico_acerto_metodo({c: r["acerto_metodo"] for c, r in out.items()},
                              PASTA_SINTETICO / "acerto_metodo.png")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--cenario", choices=tuple(S.CENARIOS), default=None, help="um cenário só; sem isso, roda todos")
    ap.add_argument("--sementes-geracao", type=int, nargs="+", default=list(SEMENTES_GERACAO))
    ap.add_argument("--algoritmos", nargs="+", default=list(M.ALGORITMOS), choices=M.ALGORITMOS)
    ap.add_argument("--nao-parar-na-sanidade", action="store_true")
    a = ap.parse_args(argv)
    cenarios = (a.cenario,) if a.cenario else CENARIOS_PADRAO
    t0 = time.time()
    try:
        out = rodar(cenarios, a.sementes_geracao, SEMENTE_MODELO, a.algoritmos,
                    parar_na_sanidade=not a.nao_parar_na_sanidade, log=lambda m: print(m, flush=True))
    except CriterioFalhouNoFacil as e:
        print(f"PAROU: {e}")
        return 2
    for cenario, res in out.items():
        print(f"\n=== {cenario} ===")
        print(res["veredito"].to_string(index=False))
        print(f">>> {pasta_padrao(cenario)}")
    print(f"\n{time.time() - t0:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
