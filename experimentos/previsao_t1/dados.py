"""Pares reais X(t) → y(t+1) a partir do dataset v0.2.0, e o fluxo da amostra (issue #17, D2a).

O `dataset/escolas_rr_v0.2.0.csv` já tem o desenho do `pares.csv` (`CONTRATO.md`): uma linha por escola × ano t ×
etapa, com as variáveis até t e o abandono da etapa em t+1 (`abandono_t1`). Por isso este módulo **não junta
nada**: lê o dataset, tira as linhas sem desfecho e as colunas que o contrato recusa, fixa os tipos e grava. Nenhum
valor é recalculado, imputado ou transformado; ausente continua vazio (regra 8 do CLAUDE.md).

**Linhas.** Entra a linha que tem `abandono_t1`. As que não têm saem, com o motivo (`fluxo_amostra.csv`):
- `desfecho_nao_publicado`: o ano t+1 está depois do último ano do dataset (t = 2025, desfecho de 2026), então
  não há desfecho para nenhuma escola;
- `sem_registro_t1`: a escola não aparece na base em t+1 (o dataset deixa `ano_alvo` vazio; por exemplo, a escola
  fechou ou foi paralisada);
- `sem_abandono_t1`: a escola aparece em t+1, mas sem a taxa de abandono da etapa (deixou de oferecer a etapa ou o
  INEP publicou `--`).
O desfecho nunca é imputado.

Nenhuma linha sai por causa do **valor** do desfecho, só pela presença dele; e nenhum ano sai por aqui: os anos de
treino, validação e teste final são dos recortes (`recortes.py`, #16), que trancam o t = 2024.

**Colunas** (`colunas_pares.csv`, com o motivo de cada uma). As preditoras são as colunas de papel "explicativa" no
`src/dataset.py` (as mesmas do `dataset/DICIONARIO.md`, regra 11), menos:
- as `_zano`: padronizadas com todas as escolas do ano, o que a regra 5 proíbe fora do treino;
- a `aprovacao_t`: o contrato exige o `abandono_t` e proíbe as três taxas de t juntas (somam 100, regra 6); a
  aprovação é a que sai porque é a redundante pela identidade 100 − reprovação − abandono, critério de redundância
  entre preditores (regra 7), não de relação com o desfecho.
A lista é fixada pelas regras acima, sem olhar o desfecho; a escolha do X de cada modelo é do pipeline (#18) e do
`docs/PROTOCOLO.md`.

**Tipos** (regra 9): `co_entidade` texto, indicadores 0/1 `Int8`, taxas e proporções `Float64`, categorias texto.

Uso:
    python -m experimentos.previsao_t1.dados                  # grava em experimentos/previsao_t1/saida/dados/
    python -m experimentos.previsao_t1.dados --saida PASTA
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from experimentos.previsao_t1 import contrato as C
from src.dataset import COLUNAS, DESTINO as DATASET

PASTA = Path(__file__).resolve().parent
SAIDA_PADRAO = PASTA / "saida" / "dados"

# Papel e unidade de cada coluna, como no src/dataset.py (que gera o dataset/DICIONARIO.md).
PAPEL = {c: papel for c, papel, _, _, _ in COLUNAS}
UNIDADE = {c: uni for c, _, _, uni, _ in COLUNAS}
TEXTO = ("categoria", "texto", "código")
DECIMAL = ("% (0 a 100)", "pontos percentuais", "proporção (0 a 1)", "desvios-padrão")

# A taxa de t que sai para o trio do contrato não ficar completo (regra 6; critério de redundância, regra 7).
TAXA_REDUNDANTE = "aprovacao_t"

COLUNAS_FLUXO = ["etapa", "ordem", "passo", "motivo", "linhas_excluidas", "linhas", "escolas",
                 "linhas_rural", "linhas_urbana"]
MOTIVOS = {
    "desfecho_nao_publicado": "ano t+1 depois do último ano do dataset: sem desfecho para nenhuma escola",
    "sem_registro_t1": "a escola não aparece na base em t+1 (ano_alvo vazio no dataset)",
    "sem_abandono_t1": "a escola aparece em t+1, mas sem a taxa de abandono da etapa; não é imputada",
}


# ------------------------------------------------------------------ leitura
def ler_dataset(caminho: str | Path = DATASET) -> pd.DataFrame:
    """Lê o dataset versionado com os tipos da regra 9, a partir da unidade de cada coluna no src/dataset.py."""
    d = pd.read_csv(caminho, dtype={c: "string" for c in UNIDADE if UNIDADE[c] in TEXTO}, encoding="utf-8")
    faltam = set(UNIDADE) ^ set(d.columns)
    if faltam:
        raise ValueError(f"o dataset e o src/dataset.py não têm as mesmas colunas: {sorted(faltam)}")
    for c, uni in UNIDADE.items():
        if uni == "0/1":
            d[c] = d[c].astype("Int8")
        elif uni in DECIMAL:
            d[c] = d[c].astype("Float64")
        elif uni == "ano":      # ano_alvo fica vazio quando a escola não aparece em t+1
            d[c] = d[c].astype("Int64")
    return d


# ------------------------------------------------------------------ colunas
def colunas() -> pd.DataFrame:
    """Uma linha por coluna do dataset: o que ela é no pares.csv (identificação, alvo, preditora ou fora) e por quê."""
    linhas = []
    for c, papel, *_ in COLUNAS:
        if c in C.IDENTIFICACAO_PARES:
            uso, motivo = "identificação", "chave e ano do desfecho (CONTRATO.md)"
        elif c == C.ALVO:
            uso, motivo = "alvo", "abandono da etapa em t+1 (CONTRATO.md)"
        elif papel != "explicativa":
            uso, motivo = "fora", f"papel '{papel}' no dicionário: não é preditora (CONTRATO.md)"
        elif "_zano" in c:
            uso, motivo = "fora", "padronizada com todas as escolas do ano, inclusive as de teste (regra 5)"
        elif c == TAXA_REDUNDANTE:
            uso, motivo = "fora", ("as três taxas de t somam 100 (regra 6); sai a aprovação, redundante pela "
                                   "identidade, critério de redundância (regra 7)")
        else:
            uso, motivo = "preditora", "explicativa do dicionário, disponível até t"
        linhas.append({"coluna": c, "papel_no_dataset": papel, "uso_no_pares": uso, "motivo": motivo})
    return pd.DataFrame(linhas)


# ------------------------------------------------------------------ linhas e fluxo
def _motivo_exclusao(d: pd.DataFrame) -> pd.Series:
    """Motivo de cada linha sem desfecho (vazio para as que entram). Só olha se o desfecho existe, nunca o valor."""
    publicado = (d["ano"] + 1).isin(set(d["ano"])).to_numpy(dtype=bool)     # o dataset tem o ano t+1
    registro = d["ano_alvo"].notna().to_numpy(dtype=bool)
    sem_alvo = d[C.ALVO].isna().to_numpy(dtype=bool)
    motivo = pd.Series(pd.NA, index=d.index, dtype="string")
    motivo[~publicado] = "desfecho_nao_publicado"
    motivo[publicado & ~registro] = "sem_registro_t1"
    motivo[publicado & registro & sem_alvo] = "sem_abandono_t1"
    return motivo


def _contagem(g: pd.DataFrame) -> dict:
    return {"linhas": len(g), "escolas": int(g["co_entidade"].nunique()),
            "linhas_rural": int((g["localizacao"] == "Rural").sum()),
            "linhas_urbana": int((g["localizacao"] == "Urbana").sum())}


def fluxo(d: pd.DataFrame) -> pd.DataFrame:
    """Linhas do dataset → cada exclusão, com o motivo → amostra final, por etapa; com escolas e localização."""
    motivo = _motivo_exclusao(d)
    linhas = []
    for etapa in C.ETAPAS:
        resto = d[d["etapa"] == etapa]
        linhas.append({"etapa": etapa, "ordem": 0, "passo": "dataset", "motivo": "linhas do dataset v0.2.0 na etapa",
                       "linhas_excluidas": 0, **_contagem(resto)})
        for i, (m, texto) in enumerate(MOTIVOS.items(), start=1):
            sai = motivo.loc[resto.index] == m
            n = int(sai.fillna(False).sum())
            resto = resto[~sai.fillna(False)]
            linhas.append({"etapa": etapa, "ordem": i, "passo": m, "motivo": texto, "linhas_excluidas": n,
                           **_contagem(resto)})
        linhas.append({"etapa": etapa, "ordem": len(MOTIVOS) + 1, "passo": "pares",
                       "motivo": "amostra final do pares.csv", "linhas_excluidas": 0, **_contagem(resto)})
    return pd.DataFrame(linhas, columns=COLUNAS_FLUXO)


# ------------------------------------------------------------------ pares
def montar_pares(d: pd.DataFrame) -> pd.DataFrame:
    """As linhas com desfecho e as colunas de identificação, alvo e preditoras, com os valores do dataset."""
    usadas = colunas().query("uso_no_pares != 'fora'")["coluna"].tolist()
    pares = d.loc[_motivo_exclusao(d).isna(), usadas]
    pares = pares.astype({"ano": "int64", "ano_alvo": "int64"})        # sem vazios depois do filtro
    pares = pares.sort_values(C.CHAVE_PARES).reset_index(drop=True)
    C.validar_pares(pares)
    return pares


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dataset", type=Path, default=DATASET)
    ap.add_argument("--saida", type=Path, default=SAIDA_PADRAO)
    a = ap.parse_args(argv)
    d = ler_dataset(a.dataset)
    saidas = {"pares.csv": montar_pares(d), "fluxo_amostra.csv": fluxo(d), "colunas_pares.csv": colunas()}
    for nome, df in saidas.items():
        print(f">>> {C.gravar(df, a.saida / nome)}  ({len(df)} linhas × {df.shape[1]} colunas)")


if __name__ == "__main__":
    main()
