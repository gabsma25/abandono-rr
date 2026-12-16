"""Série de janelas deslizantes da previsão de t+1 no sintético: treina com k anos e prevê o seguinte (issue #40, B4).

Pergunta: no sintético, onde as variáveis verdadeiras são conhecidas (`sintetico.PLANTADAS`), o MAE muda com o
tamanho da janela de treino? As plantadas continuam no topo do grau ponderado em toda janela, e como mudam as
medidas de acerto do método (F.6) com k?

Desenho (`docs/PROTOCOLO.md`, F.8 e F.9; `docs/DECISOES.md`, 2026-12-10 e 2026-12-13):
- recortes de `recortes.gerar_recortes_deslizantes`: k = 1 a 5 anos, com a regra de tempo da expansiva
  (`folga=1` por padrão). `folga=0` existe só como sensibilidade, rotulada **limite superior**: usa um desfecho
  que ainda não estaria publicado na hora da previsão, então não é a previsão que se faria de verdade. Os mesmos
  t_v para todo k (só os em que a janela do maior k cabe), teste final trancado;
- **sementes (F.9):** geração 0 a 4 (cada uma gera o sintético inteiro e roda a cadeia completa), modelo 0 fixo,
  permutação 0 a 4 (`importancias.SEMENTES_PERMUTACAO`). Para distinguir as redes de cada semente de geração sem
  mudar o `redes.py` nem o `rankings.py`, o `recorte` de cada linha ganha o prefixo `g{semente}_`
  (`gN_deslizante_kK_T_V`); é só um rótulo, a regra de tempo não muda;
- os 4 algoritmos do `modelos.py` × com e sem histórico × AF e EM, em cada semente de geração;
- o cenário (`sintetico.gerar_pares(cenario=...)`, F.3): a série roda no *fácil*, no *parelho* e no *difícil*.
  O *difícil* entrou em 2026-12-14, depois de corrigido o sinal do efeito não linear na F.3 (`docs/DECISOES.md`);
- **medidas da F.6**, com a regra de aresta da F.5 (`acerto_metodo.medidas`): precisão, cobertura,
  `plantadas_no_topo`, Spearman e `ordem_correta`, por rede (semente de geração × k × t_v × etapa × histórico) e
  resumidas por k. O MAE, o RMSE e o R² (`serie_janelas.csv`) são descritivos (F-d). Nenhuma métrica de nenhum
  desfecho real entra aqui;
- só o sintético (`sintetico.gerar_pares`). Nenhum dado real é lido.

Saídas em `experimentos/previsao_t1/saida/sintetico/<cenario>/serie_janelas/` (folga = 1) ou
`.../serie_janelas_folga0_limite_superior/` (folga = 0), fora do git:
- `serie_janelas.csv`: uma linha por k × semente de geração × t_v × etapa × algoritmo × histórico, com MAE, RMSE,
  R², MAE da persistência e `supera_persistencia`;
- `importancias.csv`, `redes.csv`, `rankings.csv`, `graus.csv`: os do `importancias.py`, `redes.py` e
  `rankings.py` (#20, #21, #41), só com as redes de cada recorte, com o `recorte` prefixado pela semente de geração.
  As arestas contra o gabarito de cada rede estão no `medidas_f6.csv`;
- `redes_media_janela.csv` e `graus_janela.csv` (H.2, #62): a rede média e os graus de cada semente de geração × k
  (`recorte` = `gN_media_kK`), com as plantadas marcadas. Nenhuma rede média junta dois k nem duas sementes;
- `medidas_f6.csv`: as medidas da F.6 por rede (semente de geração × k × t_v × etapa × histórico);
- `resumo_f6_por_k.csv`: as medidas da F.6 resumidas por k × etapa × histórico (fração com plantadas no topo,
  Spearman e cobertura e precisão medianos);
- `plantadas_por_janela.csv`: a posição de cada plantada no grau ponderado de cada rede;
- `resumo_plantadas.csv` e `resumo_mae.csv`/`mae_por_janela.png`: resumos por k × etapa × histórico, com a
  persistência como referência.

Uso:
    python -m experimentos.previsao_t1.serie_janelas
        # roda tudo: os três cenários, folga 1 (principal) e folga 0 (sensibilidade) — horas
    python -m experimentos.previsao_t1.serie_janelas --cenario facil --folga 1     # uma combinação só
    python -m experimentos.previsao_t1.serie_janelas --saida PASTA --ks 1 2 --sementes-geracao 0 --algoritmos ridge
"""
from __future__ import annotations

import argparse
import dataclasses
import re
import sys
import time
from pathlib import Path

import pandas as pd

from experimentos.previsao_t1 import acerto_metodo as AM
from experimentos.previsao_t1 import contrato as C
from experimentos.previsao_t1 import importancias as I
from experimentos.previsao_t1 import modelos as M
from experimentos.previsao_t1 import rankings as RK
from experimentos.previsao_t1 import recortes as R
from experimentos.previsao_t1 import redes as RD
from experimentos.previsao_t1 import sintetico as S

PASTA_SINTETICO = M.SAIDA_PADRAO / "sintetico"
SEMENTES_GERACAO = tuple(range(5))             # F.9
SEMENTE_MODELO = 0                             # F.9
CENARIOS_PRINCIPAIS = ("facil", "parelho", "dificil")   # F.3; o difícil entrou em 2026-12-14 (docs/DECISOES.md)
FOLGA_SENSIBILIDADE = 0
COLUNAS_SERIE = ["k", "semente_geracao", "ano_validacao", "recorte", "etapa", "algoritmo", "historico", "n_treino",
                 "n_validacao", "n_preditores", "mae", "rmse", "r2", "mae_persistencia", "supera_persistencia"]
COLUNAS_PLANTADAS = ["k", "semente_geracao", "ano_validacao", "recorte", "etapa", "historico", "variavel",
                     "grau_ponderado", "posicao", "n_plantadas_na_rede", "plantadas_no_topo"]

# Cores (paleta validada: categóricas 1 e 2; tinta e grade neutras).
COR_HIST = {1: "#257de0", 0: "#f47230"}
ROTULO_HIST = {1: "com histórico", 0: "sem histórico"}
TINTA, TINTA_2, GRADE, EIXO = "#191919", "#666666", "#e7e7e7", "#c2c2c2"


def pasta_padrao(cenario: str, folga: int = R.FOLGA_DESLIZANTE) -> Path:
    sufixo = "serie_janelas" if folga == R.FOLGA_DESLIZANTE else "serie_janelas_folga0_limite_superior"
    return PASTA_SINTETICO / cenario / sufixo


def _k(recorte_id: str) -> int:
    return int(re.search(r"_k(\d+)_", recorte_id).group(1))         # "g0_deslizante_k3_2016" -> 3


def _g(recorte_id: str) -> int:
    return int(recorte_id.split("_", 1)[0][1:])                     # "g0_deslizante_k3_2016" -> 0


def rodar_serie(cenario: str, ks=R.KS_PADRAO, folga: int = R.FOLGA_DESLIZANTE, sementes_geracao=SEMENTES_GERACAO,
                semente_modelo: int = SEMENTE_MODELO, algoritmos=M.ALGORITMOS, n_escolas: int = 120,
                log=print) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(serie, importancias): uma semente de geração por vez; o `recorte` ganha o prefixo `g{semente}_`."""
    partes_met, partes_imp, t0 = [], [], time.time()
    for i, g in enumerate(sementes_geracao, 1):
        pares = S.gerar_pares(g, n_escolas=n_escolas, cenario=cenario)
        recortes = R.gerar_recortes_deslizantes(pares["ano"].unique(), ks=ks, folga=folga)
        if not recortes:
            raise ValueError(f"nenhum recorte deslizante com esses anos, ks e folga (cenario={cenario})")
        recortes = [dataclasses.replace(r, id=f"g{g}_{r.id}") for r in recortes]
        met, imp = I.rodar(pares, recortes, algoritmos=algoritmos, semente=semente_modelo)
        met = met[met["algoritmo"] != "persistencia"].copy()
        met.insert(0, "semente_geracao", g)
        partes_met.append(met)                  # imp fica no formato do contrato: a semente de geração só no `recorte`
        partes_imp.append(imp)
        log(f"  cenario={cenario} folga={folga}  semente de geração {g}  ({i}/{len(sementes_geracao)})  "
            f"{time.time() - t0:7.0f} s")
    met = pd.concat(partes_met, ignore_index=True)
    met["k"] = met["recorte"].map(_k).astype("int64")
    met = met.sort_values(["k", "semente_geracao", "ano_validacao", "etapa", "algoritmo", "historico"],
                          ascending=[True, True, True, True, True, False])
    imp = pd.concat(partes_imp, ignore_index=True)
    return met[COLUNAS_SERIE].reset_index(drop=True), imp


def medias_por_janela(redes: pd.DataFrame) -> pd.DataFrame:
    """A rede média de cada semente de geração × k (H.2): `recorte` = `gN_media_kK`."""
    g = redes["recorte"].map(_g)
    partes = []
    for semente, redes_g in redes.groupby(g, sort=True):
        m = RD.media_recortes(redes_g)
        m["recorte"] = (f"g{semente}_" + m["recorte"]).astype("string")
        partes.append(m)
    return pd.concat(partes, ignore_index=True)[RD.COLUNAS_MEDIA]


def plantadas_por_janela(graus: pd.DataFrame, redes: pd.DataFrame, plantadas=tuple(S.PLANTADAS)) -> pd.DataFrame:
    """A posição de cada plantada no grau ponderado de cada rede e se as presentes ocupam o topo (F.5)."""
    pos = AM.posicoes_plantadas(graus, plantadas)
    pos["k"] = pos["recorte"].map(_k).astype("int64")
    pos["semente_geracao"] = pos["recorte"].map(_g).astype("int64")
    ar = RD.arestas(redes, plantadas)[["recorte", "etapa", "historico", "plantadas_no_topo"]]
    out = pos.merge(ar, on=["recorte", "etapa", "historico"], how="left", validate="many_to_one")
    out = out.assign(ano_validacao=out["recorte"].map(lambda r: int(r.rsplit("_", 1)[-1])))
    return out[COLUNAS_PLANTADAS].sort_values(["k", "semente_geracao", "ano_validacao", "etapa", "historico", "posicao"],
                                              ascending=[True, True, True, True, False, True]).reset_index(drop=True)


def resumo_plantadas(pl: pd.DataFrame) -> pd.DataFrame:
    redes = pl.drop_duplicates(["recorte", "etapa", "historico"])
    r = (redes.groupby(["k", "etapa", "historico"], as_index=False)
         .agg(n_redes=("plantadas_no_topo", "size"), redes_com_plantadas_no_topo=("plantadas_no_topo", "sum")))
    r["fracao_no_topo"] = r["redes_com_plantadas_no_topo"] / r["n_redes"]
    pior = pl.groupby(["k", "etapa", "historico"], as_index=False)["posicao"].max().rename(
        columns={"posicao": "pior_posicao_de_plantada"})
    return r.merge(pior, on=["k", "etapa", "historico"], how="left", validate="one_to_one")


def resumo_mae(serie: pd.DataFrame) -> pd.DataFrame:
    """MAE médio por k × etapa × algoritmo × histórico (média entre t_v e sementes de geração), com a persistência."""
    return (serie.groupby(["k", "etapa", "algoritmo", "historico"], as_index=False)
            .agg(n=("mae", "size"), mae_medio=("mae", "mean"), mae_dp=("mae", "std"),
                 mae_persistencia_medio=("mae_persistencia", "mean"),
                 fracao_supera_persistencia=("supera_persistencia", "mean")))


def resumo_f6_por_k(medidas: pd.DataFrame) -> pd.DataFrame:
    """As medidas da F.6 (`acerto_metodo.medidas`) resumidas por k × etapa × histórico."""
    return (medidas.groupby(["k", "etapa", "historico"], as_index=False)
            .agg(n_redes=("plantadas_no_topo", "size"), fracao_plantadas_no_topo=("plantadas_no_topo", "mean"),
                 spearman_mediano=("spearman", "median"), cobertura_mediana=("cobertura", "median"),
                 precisao_mediana=("precisao", "median")))


def grafico(res: pd.DataFrame, caminho: Path, rotulo_folga: str) -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    algoritmos = [a for a in M.ALGORITMOS if a in set(res["algoritmo"])]
    etapas = sorted(res["etapa"].unique())
    ks = sorted(res["k"].unique())
    fig, eixos = plt.subplots(len(etapas), len(algoritmos), figsize=(3.2 * len(algoritmos) + 0.6, 3.0 * len(etapas) + 1.2),
                              sharex=True, sharey="row", squeeze=False)
    for i, etapa in enumerate(etapas):
        re_ = res[res["etapa"] == etapa]
        pers = re_.groupby("k")["mae_persistencia_medio"].mean()
        for j, alg in enumerate(algoritmos):
            ax = eixos[i][j]
            ax.plot(pers.index, pers.values, color=TINTA_2, lw=1.5, ls=(0, (4, 3)), zorder=1)
            for hist in (1, 0):
                d = re_[(re_["algoritmo"] == alg) & (re_["historico"] == hist)].sort_values("k")
                ax.plot(d["k"], d["mae_medio"], color=COR_HIST[hist], lw=2, marker="o", ms=5,
                        markeredgecolor="white", markeredgewidth=1.2, zorder=3, label=ROTULO_HIST[hist])
            ax.set_title(f"{alg} · {etapa}", fontsize=10, color=TINTA, loc="left")
            ax.set_xticks(ks)
            ax.grid(axis="y", color=GRADE, lw=0.8)
            ax.set_axisbelow(True)
            for lado in ("top", "right"):
                ax.spines[lado].set_visible(False)
            for lado in ("left", "bottom"):
                ax.spines[lado].set_color(EIXO)
            ax.tick_params(colors=TINTA_2, labelsize=8)
            if j == 0:
                ax.set_ylabel("MAE médio (p.p.)", color=TINTA_2, fontsize=9)
            if i == len(etapas) - 1:
                ax.set_xlabel("k (anos de treino)", color=TINTA_2, fontsize=9)
    alças, rótulos = eixos[0][0].get_legend_handles_labels()
    alças.append(plt.Line2D([], [], color=TINTA_2, lw=1.5, ls=(0, (4, 3))))
    rótulos.append("persistência (abandono de t−1)")
    fig.suptitle("MAE na validação por tamanho da janela de treino, por algoritmo e etapa", x=0.01, ha="left",
                 fontsize=12, color=TINTA, y=0.99)
    fig.legend(alças, rótulos, loc="upper left", ncol=3, frameon=False, fontsize=9, labelcolor=TINTA_2,
               bbox_to_anchor=(0.005, 0.955))
    fig.text(0.01, 0.005, f"Dados SINTÉTICOS. {rotulo_folga} Média entre anos de validação e sementes de geração; "
             "fonte: resumo_mae.csv.", fontsize=7.5, color=TINTA_2, ha="left", va="bottom", wrap=True)
    fig.tight_layout(rect=(0, 0.04, 1, 0.9))
    caminho.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(caminho, dpi=150, facecolor="white")
    plt.close(fig)
    return caminho


def rodar(pasta: Path, cenario: str = "facil", ks=R.KS_PADRAO, folga: int = R.FOLGA_DESLIZANTE,
          sementes_geracao=SEMENTES_GERACAO, semente_modelo: int = SEMENTE_MODELO, algoritmos=M.ALGORITMOS,
          n_escolas: int = 120, log=print) -> dict:
    pasta = Path(pasta)
    met, imp = rodar_serie(cenario, ks, folga, sementes_geracao, semente_modelo, algoritmos, n_escolas, log=log)
    pasta.mkdir(parents=True, exist_ok=True)
    C.gravar(met, pasta / "serie_janelas.csv")
    C.gravar(imp, pasta / "importancias.csv")
    plantadas = list(S.PLANTADAS)
    # Não usa o redes.rodar: a rede média dele não separa as sementes de geração. A da série é por semente × k (H.2).
    redes = RD.montar_redes(imp)
    C.gravar(redes, pasta / "redes.csv")
    RK.rodar(redes, pasta)
    graus = RD.graus(redes, plantadas)
    C.gravar(graus, pasta / "graus.csv")
    media = medias_por_janela(redes)
    C.gravar(media, pasta / "redes_media_janela.csv")
    graus_media = RD.graus(media, plantadas)
    C.gravar(graus_media, pasta / "graus_janela.csv")
    gabarito = S.gabarito(cenario)
    medidas = AM.medidas(graus, redes, gabarito, plantadas)
    medidas["k"] = medidas["recorte"].map(_k).astype("int64")
    medidas["semente_geracao"] = medidas["recorte"].map(_g).astype("int64")
    C.gravar(medidas, pasta / "medidas_f6.csv")
    rf6 = resumo_f6_por_k(medidas)
    C.gravar(rf6, pasta / "resumo_f6_por_k.csv")
    pl = plantadas_por_janela(graus, redes)
    rp = resumo_plantadas(pl)
    rm = resumo_mae(met)
    C.gravar(pl, pasta / "plantadas_por_janela.csv")
    C.gravar(rp, pasta / "resumo_plantadas.csv")
    C.gravar(rm, pasta / "resumo_mae.csv")
    rotulo_folga = ("Janela deslizante com folga = 1 (a regra de tempo da expansiva)." if folga == R.FOLGA_DESLIZANTE
                    else "Janela deslizante com folga = 0: sensibilidade, limite superior, não é a previsão que se "
                         "faria de verdade.")
    grafico(rm, pasta / "mae_por_janela.png", rotulo_folga)
    return {"serie": met, "importancias": imp, "medidas_f6": medidas, "resumo_f6_por_k": rf6, "plantadas": pl,
            "resumo_plantadas": rp, "resumo_mae": rm, "redes_media_janela": media, "graus_janela": graus_media}


def rodar_tudo(cenarios=CENARIOS_PRINCIPAIS, ks=R.KS_PADRAO, sementes_geracao=SEMENTES_GERACAO,
              semente_modelo: int = SEMENTE_MODELO, algoritmos=M.ALGORITMOS, n_escolas: int = 120,
              log=print) -> dict:
    """A série principal (folga = 1) e a sensibilidade (folga = 0, limite superior), em cada cenário."""
    out = {}
    for cenario in cenarios:
        for folga in (R.FOLGA_DESLIZANTE, FOLGA_SENSIBILIDADE):
            pasta = pasta_padrao(cenario, folga)
            log(f">>> {cenario}, folga={folga}  ->  {pasta}")
            out[(cenario, folga)] = rodar(pasta, cenario, ks, folga, sementes_geracao, semente_modelo, algoritmos,
                                          n_escolas, log=log)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--saida", type=Path, default=None, help="padrão: saida/sintetico/CENARIO/serie_janelas[...]")
    ap.add_argument("--cenario", choices=tuple(S.CENARIOS), default=None,
                    help="uma combinação só; sem isso, roda todas as de CENARIOS_PRINCIPAIS")
    ap.add_argument("--folga", type=int, default=None, choices=(0, R.FOLGA_DESLIZANTE))
    ap.add_argument("--ks", type=int, nargs="+", default=list(R.KS_PADRAO))
    ap.add_argument("--sementes-geracao", type=int, nargs="+", default=list(SEMENTES_GERACAO))
    ap.add_argument("--algoritmos", nargs="+", default=list(M.ALGORITMOS), choices=M.ALGORITMOS)
    a = ap.parse_args(argv)
    t0 = time.time()
    if a.cenario is None:
        res = rodar_tudo(ks=a.ks, sementes_geracao=a.sementes_geracao, algoritmos=a.algoritmos,
                         log=lambda m: print(m, flush=True))
        for (cenario, folga), r in res.items():
            print(f"\n=== {cenario}, folga={folga} ===")
            print(r["resumo_f6_por_k"].to_string(index=False))
    else:
        folga = a.folga if a.folga is not None else R.FOLGA_DESLIZANTE
        pasta = a.saida or pasta_padrao(a.cenario, folga)
        r = rodar(pasta, a.cenario, a.ks, folga, a.sementes_geracao, SEMENTE_MODELO, a.algoritmos,
                 log=lambda m: print(m, flush=True))
        print(r["resumo_f6_por_k"].to_string(index=False))
        print(f"\n>>> saídas em {pasta}")
    print(f"\n{time.time() - t0:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
