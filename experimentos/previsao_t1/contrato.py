"""Contrato dos arquivos `pares.csv` e `importancias.csv` (issue #15, R0a).

O texto está em `CONTRATO.md`, na mesma pasta; este módulo é a versão que o código confere. Quem gera um dos
dois arquivos chama `validar_pares` ou `validar_importancias` antes de gravar; quem lê usa `ler_pares` ou
`ler_importancias`, que fixam os tipos do contrato e já validam.

**Tipos (exceção declarada à regra 9 do CLAUDE.md).** No `pares.csv`, todo número que não é ano (taxas,
proporções e indicadores 0/1) é `float64` do numpy, com `NaN` para ausente, e não `Int8`/`Float64` nullable: o
scikit-learn não aceita `pd.NA`, e assim o pipeline (#18) recebe a matriz sem conversão. Ausente continua ausente
(`NaN`, nunca 0; regra 8). `co_entidade` e as categorias são texto, como na regra 9 (docs/DECISOES.md, 2026-11-25).

As funções de validação não corrigem nada: juntam todos os problemas encontrados e levantam um único
`ContratoInvalido` com a lista.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ETAPAS = ("AF", "EM")

# ------------------------------------------------------------------------------------------- pares.csv
# Nomes das colunas iguais aos do dataset/DICIONARIO.md (regra 11).
CHAVE_PARES = ["co_entidade", "ano", "etapa"]
IDENTIFICACAO_PARES = ["co_entidade", "ano", "ano_alvo", "etapa"]
ALVO = "abandono_t1"
# A persistência é o último abandono PUBLICADO quando a previsão de t+1 é feita, no começo de t+1: o de t−1. O de t
# só sai durante t+1 (docs/BASELINE.md, seção 1; docs/PROTOCOLO.md, 4.1).
PERSISTENCIA = "abandono_tm1"
OBRIGATORIAS_PARES = IDENTIFICACAO_PARES + [ALVO, PERSISTENCIA]

# Dado do próprio ano t: ainda não publicado no começo de t+1. Pode estar no arquivo (para conferência), mas nunca
# é preditor: `preditores()` o deixa de fora.
TAXAS_DE_T = ("aprovacao_t", "reprovacao_t", "abandono_t")

# O histórico de abandono: sai dos modelos "sem histórico" (issue #18).
HISTORICO = ("abandono_tm1", "abandono_tm2", "variacao_abandono_defasada")
# abandono_tm2 = abandono_tm1 − variacao_abandono_defasada: as três juntas são colineares (PROTOCOLO 4.1), e a
# importância por permutação (#19) se repartiria entre elas de forma arbitrária.
TRIO_COLINEAR = HISTORICO

# Por que o abandono nunca pode ser reconstruído pelas outras taxas (regra 6; revisão da Gabriela no PR #24):
#   - as taxas de t nunca entram em X (TAXAS_DE_T, acima);
#   - de t−1, o dataset v0.2.0 só tem `reprovacao_tm1` e `abandono_tm1`; não existe `aprovacao_tm1`.
# No modelo "sem histórico" (#18) o `abandono_tm1` sai de X, e sobra só a reprovação: o abandono de t−1 não sai de
# 100 − aprovação − reprovação. A regra abaixo guarda isso para uma coluna FUTURA: se um dia `aprovacao_tm1` entrar
# no dataset, ela nunca pode ser preditora junto com `reprovacao_tm1`. Não torne a regra opcional sem rever isso.
PAR_RECONSTROI_TM1 = ("aprovacao_tm1", "reprovacao_tm1")     # aprovacao_tm1: coluna futura, não existe na v0.2.0

# Colunas do dataset que não podem estar no arquivo: alvos de t+1 e identificação que não é chave.
NAO_PREDITORAS = ("alto_risco_t1", "co_municipio", "no_municipio", "janela_segura")

# ------------------------------------------------------------------------------------- importancias.csv
CHAVE_IMPORTANCIAS = ["algoritmo", "historico", "recorte", "etapa", "semente", "variavel"]
GRUPO_MODELO = ["algoritmo", "historico", "recorte", "etapa"]       # um modelo ajustado num recorte
COLUNAS_IMPORTANCIAS = ["algoritmo", "historico", "recorte", "ano_validacao", "etapa", "semente",
                        "variavel", "importancia", "supera_persistencia"]


class ContratoInvalido(ValueError):
    """O arquivo não segue o contrato; a mensagem lista todos os problemas."""

    def __init__(self, arquivo: str, problemas: list[str]):
        self.problemas = problemas
        super().__init__(f"{arquivo} fora do contrato:\n  - " + "\n  - ".join(problemas))


def _inteiro(s: pd.Series) -> bool:
    return pd.api.types.is_integer_dtype(s) and not s.isna().any()


def _zero_um(s: pd.Series) -> bool:
    return _inteiro(s) and s.isin([0, 1]).all()


def _texto(s: pd.Series) -> bool:
    """Coluna de texto de verdade: tipo de texto E todo valor não vazio é `str` (um `object` com inteiros não passa)."""
    tipo = pd.api.types.is_string_dtype(s) or pd.api.types.is_object_dtype(s)
    return tipo and s.dropna().map(lambda v: isinstance(v, str)).all()


def _float64(s: pd.Series) -> bool:
    return s.dtype == np.float64


def preditores(pares: pd.DataFrame) -> list[str]:
    """As colunas que podem entrar em X, na ordem do arquivo: tudo menos identificação, alvo e as taxas de t."""
    return [c for c in pares.columns if c not in IDENTIFICACAO_PARES and c != ALVO and c not in TAXAS_DE_T]


# ------------------------------------------------------------------------------------------- validação
def validar_pares(pares: pd.DataFrame) -> None:
    p: list[str] = []
    faltam = [c for c in OBRIGATORIAS_PARES if c not in pares.columns]
    if faltam:
        raise ContratoInvalido("pares.csv", [f"faltam as colunas obrigatórias {faltam}"])
    if pares.columns.duplicated().any():
        p.append(f"colunas repetidas: {sorted(set(pares.columns[pares.columns.duplicated()]))}")
    if pares.empty:
        p.append("nenhuma linha")

    co = pares["co_entidade"]
    if not _texto(co):
        p.append(f"co_entidade tem de ser texto (regra 9), veio {co.dtype} com valores não texto")
    elif co.isna().any() or not co.str.fullmatch(r"\d{8}").all():
        p.append("co_entidade tem de ter 8 dígitos e nunca ficar vazio")
    for c in ("ano", "ano_alvo"):
        if not _inteiro(pares[c]):
            p.append(f"{c} tem de ser inteiro e sem vazios, veio {pares[c].dtype}")
    if _inteiro(pares["ano"]) and _inteiro(pares["ano_alvo"]) and (pares["ano_alvo"] != pares["ano"] + 1).any():
        p.append("ano_alvo tem de ser ano + 1 em todas as linhas")
    if not pares["etapa"].isin(ETAPAS).all():
        p.append(f"etapa só pode ser {ETAPAS}; veio {sorted(set(pares['etapa'].dropna()) - set(ETAPAS))}")
    if pares.duplicated(CHAVE_PARES).any():
        p.append(f"{int(pares.duplicated(CHAVE_PARES).sum())} linhas repetem a chave {CHAVE_PARES}")

    for c in (ALVO, PERSISTENCIA, *[t for t in TAXAS_DE_T if t in pares.columns]):
        s = pares[c]
        if not _float64(s):
            p.append(f"{c} tem de ser float64 (NaN para ausente), veio {s.dtype}")
            continue
        if c == ALVO and s.isna().any():
            p.append(f"{c} vazio em {int(s.isna().sum())} linhas: par sem desfecho não entra")
        if ((s < 0) | (s > 100)).any():
            p.append(f"{c} fora de [0, 100]")

    cols = preditores(pares)
    proibidas = [c for c in pares.columns if c.endswith("_t1") and c != ALVO or "_zano" in c or c in NAO_PREDITORAS]
    if proibidas:
        p.append(f"colunas que não podem estar no pares.csv (alvo de t+1, _zano ou identificação): {proibidas}")
    if all(c in cols for c in TRIO_COLINEAR):
        p.append(f"{TRIO_COLINEAR} juntas são colineares (abandono_tm2 = abandono_tm1 − variação): tire uma")
    if all(c in cols for c in PAR_RECONSTROI_TM1):
        p.append(f"{PAR_RECONSTROI_TM1} juntas reconstroem o abandono de t−1 (regra 6): tire uma")
    for c in cols:
        s = pares[c]
        if c == PERSISTENCIA:
            continue                                                    # já conferida acima
        if s.isna().all():
            p.append(f"preditor {c} está vazio em todas as linhas")
        elif pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s):
            if not _float64(s):
                p.append(f"preditor numérico {c} tem de ser float64 (NaN para ausente), veio {s.dtype}")
        elif not _texto(s):
            p.append(f"preditor {c} tem de ser float64 ou categoria em texto, veio {s.dtype}")

    if p:
        raise ContratoInvalido("pares.csv", p)


def validar_importancias(imp: pd.DataFrame, preditores_pares: list[str] | None = None) -> None:
    p: list[str] = []
    faltam = [c for c in COLUNAS_IMPORTANCIAS if c not in imp.columns]
    if faltam:
        raise ContratoInvalido("importancias.csv", [f"faltam as colunas {faltam}"])
    sobram = [c for c in imp.columns if c not in COLUNAS_IMPORTANCIAS]
    if sobram:
        p.append(f"colunas fora do contrato: {sobram}")
    if imp.empty:
        p.append("nenhuma linha")

    for c in ("algoritmo", "recorte", "variavel"):
        if not _texto(imp[c]) or imp[c].isna().any() or (imp[c].astype(str).str.strip() == "").any():
            p.append(f"{c} tem de ser texto e nunca ficar vazio")
    for c in ("ano_validacao", "semente"):
        if not _inteiro(imp[c]):
            p.append(f"{c} tem de ser inteiro e sem vazios, veio {imp[c].dtype}")
    for c in ("historico", "supera_persistencia"):
        if not _zero_um(imp[c]):
            p.append(f"{c} tem de ser 0 ou 1")
    if not imp["etapa"].isin(ETAPAS).all():
        p.append(f"etapa só pode ser {ETAPAS}")
    s = imp["importancia"]
    if not _float64(s) or not np.isfinite(s.to_numpy()).all():
        p.append("importancia tem de ser float64 finito, sem vazios")
    if p:   # o resto depende dos tipos
        raise ContratoInvalido("importancias.csv", p)

    if imp.duplicated(CHAVE_IMPORTANCIAS).any():
        p.append(f"{int(imp.duplicated(CHAVE_IMPORTANCIAS).sum())} linhas repetem a chave {CHAVE_IMPORTANCIAS}")
    if (imp.groupby("recorte")["ano_validacao"].nunique() > 1).any():
        p.append("cada recorte tem um único ano_validacao")
    varia = imp.groupby(GRUPO_MODELO)["supera_persistencia"].nunique()
    if (varia > 1).any():
        p.append(f"supera_persistencia muda entre sementes do mesmo modelo: {list(varia[varia > 1].index)[:3]}")
    sem_hist = imp[(imp["historico"] == 0) & imp["variavel"].isin(HISTORICO)]
    if not sem_hist.empty:
        p.append(f"modelo sem histórico com variável do histórico: {sorted(sem_hist['variavel'].unique())}")
    de_t = sorted(set(imp["variavel"]) & set(TAXAS_DE_T))
    if de_t:
        p.append(f"taxas de t não são preditoras (não publicadas no começo de t+1): {de_t}")
    for chave, g in imp.groupby(GRUPO_MODELO):
        conjuntos = g.groupby("semente")["variavel"].agg(frozenset)
        if conjuntos.nunique() > 1:
            p.append(f"as sementes de {chave} não têm as mesmas variáveis")
    if preditores_pares is not None:
        fora = sorted(set(imp["variavel"]) - set(preditores_pares) - set(TAXAS_DE_T))
        if fora:
            p.append(f"variáveis que não são preditoras do pares.csv: {fora}")

    if p:
        raise ContratoInvalido("importancias.csv", p)


# ------------------------------------------------------------------------------------------- leitura
def aplicar_tipos(pares: pd.DataFrame) -> pd.DataFrame:
    """Os tipos do contrato: co_entidade, etapa e categorias como texto; anos int64; todo outro número float64."""
    pares = pares.copy()
    for c in pares.columns:
        s = pares[c]
        if c in ("ano", "ano_alvo"):
            if not s.isna().any():
                pares[c] = s.astype("int64")
        elif c in ("co_entidade", "etapa") or not pd.api.types.is_numeric_dtype(s):
            if _texto(s):
                pares[c] = s.astype("string")
        elif not pd.api.types.is_bool_dtype(s):
            pares[c] = s.astype("float64")
    return pares


def ler_pares(caminho) -> pd.DataFrame:
    """Lê com os tipos do contrato (`aplicar_tipos`) e valida. `co_entidade` é lido como texto desde o CSV."""
    pares = pd.read_csv(caminho, dtype={"co_entidade": "string", "etapa": "string"}, encoding="utf-8")
    pares = aplicar_tipos(pares)
    validar_pares(pares)
    return pares


def ler_importancias(caminho, preditores_pares: list[str] | None = None) -> pd.DataFrame:
    imp = pd.read_csv(caminho, dtype={"algoritmo": "string", "recorte": "string", "etapa": "string",
                                      "variavel": "string"}, encoding="utf-8")
    if "importancia" in imp.columns and pd.api.types.is_integer_dtype(imp["importancia"]):
        imp["importancia"] = imp["importancia"].astype("float64")
    validar_importancias(imp, preditores_pares)
    return imp


def gravar(df: pd.DataFrame, caminho: str | Path) -> Path:
    """Grava no formato dos dois arquivos: UTF-8, vírgula, ponto decimal, vazio = ausente, fim de linha LF."""
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(caminho, index=False, encoding="utf-8", lineterminator="\n")
    return caminho
