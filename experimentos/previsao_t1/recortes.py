"""Recortes da previsão do abandono de t+1: janela expansiva, janela deslizante e teste final trancado (#16, #40).

Um recorte diz com que anos o modelo aprende (treino) e em que ano ele é avaliado (validação). Os pares são os do
`pares.csv` (#15): uma linha por escola × ano t × etapa, com as variáveis até t e o abandono de t+1 (`ano_alvo`).

**A regra de tempo (folga de 1 ano).** A previsão do abandono de t+1 é feita no começo de t+1. Nesse momento o INEP
ainda não publicou o rendimento de t: ele sai durante t+1 (`docs/BASELINE.md`, seção 1; `docs/PROTOCOLO.md`, 4.1).
Então, para validar os pares de `ano` = t_v (desfecho de t_v + 1), o treino só usa pares cujo desfecho já tinha
saído no começo de t_v + 1:

    ano_alvo do treino <= t_v - folga        (folga = 1  ->  ano do treino <= t_v - 2)

`folga=0` (treino com `ano_alvo <= t_v`) existe só como análise de sensibilidade: usa um desfecho que ainda não
estava publicado na hora da previsão, então é um **limite superior**, não a previsão que se faria de verdade.

**Janela expansiva** (`gerar_recortes`, a principal). O treino começa sempre no primeiro ano disponível e ganha um
ano a cada recorte. Só há recorte quando o treino tem pelo menos `MIN_ANOS_TREINO` anos.

**Janela deslizante** (`gerar_recortes_deslizantes`, a série de janelas da issue #40, B4). Para cada tamanho k, o
treino são os k anos t imediatamente antes do limite da folga: `ano` em [t_v − folga − k, t_v − folga − 1]. O padrão
aqui é `folga=1`, a mesma regra de tempo da expansiva (`docs/PROTOCOLO.md`, F.8; `docs/DECISOES.md`, 2026-12-12,
B0): para validar t_v → t_v + 1, o treino só usa pares cujo desfecho já tinha saído, `ano_alvo` <= t_v − 1. O
`folga=0` (`ano_alvo` <= t_v, "treinar com k anos e prever o seguinte") só existe como análise de sensibilidade e é
rotulado **limite superior**, pela mesma razão da expansiva: usa um desfecho que ainda não estava publicado na hora
da previsão. A rodada de 10/12 (`docs/DECISOES.md`), anterior a este protocolo, usou `folga=0` como principal; ela
fica registrada como sensibilidade. Todos os k são validados nos mesmos anos: só os t_v em que a janela do maior k
cabe inteira nos anos disponíveis. O `MIN_ANOS_TREINO` não vale para a deslizante (k começa em 1).

**Teste final trancado.** O par t = `ANO_T_TESTE_FINAL` (2024, desfecho de 2025) é o teste final. Ele é descartado
antes de qualquer conta e nunca aparece em recorte algum, nem no treino nem na validação; `dividir` levanta erro se
ele aparecer. A única exceção é o `recorte_teste_final` (`docs/PROTOCOLO.md`, G.4): janela expansiva, mesma folga,
validação só no t = 2024. Ele recusa ser criado sem `liberado=True`, que só o modo real do `rodar.py` (#22) passa, e
só depois de o protocolo ser congelado. O treino dele nunca tem o teste final.

**Anos já vistos.** Os desfechos de 2016–2019 e de 2021–2024 já foram usados como teste (`CLAUDE.md`, regra 10). O
que sair dos recortes nesses anos é exploratório e não escolhe nada.

O módulo não lê arquivo nenhum: trabalha só com o DataFrame que recebe e não o modifica.

Uso:
    python -m experimentos.previsao_t1.recortes            # imprime as tabelas dos recortes de t = 2008 a 2024
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

# O par t = 2024 -> desfecho de 2025 é o teste final, fechado (docs/DECISOES.md).
ANO_T_TESTE_FINAL = 2024
# O rendimento de t só é publicado durante t + 1: o último desfecho conhecido na hora da previsão é o de t_v - 1.
FOLGA_PADRAO = 1
# Menor número de anos t no treino do primeiro recorte: o mínimo da faixa de 3 a 5 anos que o professor deu para a
# janela deslizante, usado também como piso da expansiva. Fixado antes de rodar; não sai de nenhum resultado.
MIN_ANOS_TREINO = 3


class RecorteInvalido(ValueError):
    """O recorte ou a divisão viola a regra de tempo ou o trancamento do teste final."""


@dataclass(frozen=True)
class Recorte:
    id: str                     # "expansiva_{t_v}", "deslizante_k{k}_{t_v}" ou "teste_final_2024": o `recorte` do
                                # importancias.csv (#15)
    tipo: str                   # "expansiva", "deslizante" ou "teste_final"
    ano_validacao: int          # t_v: a validação usa os pares de ano = t_v (desfecho de t_v + 1)
    anos_treino: tuple[int, ...]
    folga: int


def gerar_recortes(anos, folga: int = FOLGA_PADRAO, min_anos_treino: int = MIN_ANOS_TREINO) -> list[Recorte]:
    """Os recortes da janela expansiva para os anos t disponíveis, em ordem de `ano_validacao`."""
    if folga < 0:
        raise ValueError("folga não pode ser negativa")
    if min_anos_treino < 1:
        raise ValueError("min_anos_treino tem de ser pelo menos 1")
    # O teste final sai antes de qualquer conta.
    disponiveis = sorted({int(a) for a in anos if int(a) < ANO_T_TESTE_FINAL})
    recortes = []
    for t_v in disponiveis:
        treino = tuple(a for a in disponiveis if a + 1 <= t_v - folga)
        if len(treino) >= min_anos_treino:
            recortes.append(Recorte(id=f"expansiva_{t_v}", tipo="expansiva", ano_validacao=t_v,
                                    anos_treino=treino, folga=folga))
    return recortes


KS_PADRAO = (1, 2, 3, 4, 5)         # tamanhos da janela deslizante (docs/PROTOCOLO.md, F.8)
FOLGA_DESLIZANTE = 1                 # a regra de tempo da expansiva (F.8); folga=0 só como sensibilidade (limite superior)


def _janela(t_v: int, k: int, folga: int) -> tuple[int, ...]:
    """Os k anos t imediatamente antes do limite da folga: o último tem `ano_alvo` = t_v − folga."""
    return tuple(range(t_v - folga - k, t_v - folga))


def gerar_recortes_deslizantes(anos, ks=KS_PADRAO, folga: int = FOLGA_DESLIZANTE) -> list[Recorte]:
    """Os recortes da janela deslizante, em ordem de k e depois de `ano_validacao`.

    Todos os k têm o mesmo conjunto de t_v: os anos disponíveis em que a janela do maior k cabe inteira (todos os
    anos dela presentes). O teste final sai antes de qualquer conta, como na expansiva."""
    if folga < 0:
        raise ValueError("folga não pode ser negativa")
    ks = sorted({int(k) for k in ks})
    if not ks or ks[0] < 1:
        raise ValueError("ks tem de ter ao menos um tamanho, e todo k tem de ser pelo menos 1")
    disponiveis = sorted({int(a) for a in anos if int(a) < ANO_T_TESTE_FINAL})
    presentes = set(disponiveis)
    anos_validacao = [t_v for t_v in disponiveis if set(_janela(t_v, ks[-1], folga)) <= presentes]
    recortes = [Recorte(id=f"deslizante_k{k}_{t_v}", tipo="deslizante", ano_validacao=t_v,
                        anos_treino=_janela(t_v, k, folga), folga=folga)
                for k in ks for t_v in anos_validacao]
    for r in recortes:
        _conferir(r)
    return recortes


TIPO_TESTE_FINAL = "teste_final"


def recorte_teste_final(anos, folga: int = FOLGA_PADRAO, *, liberado: bool = False) -> Recorte:
    """O recorte do teste final (t = 2024 → 2025, `docs/PROTOCOLO.md`, G.4): janela expansiva com todos os anos
    disponíveis cujo desfecho já tinha saído no começo de 2025 (`ano_alvo` <= 2024 − folga), validação só no t = 2024.
    Recusa sem `liberado=True`: só o modo real do `rodar.py` o pede, com o protocolo congelado."""
    if not liberado:
        raise RecorteInvalido("o teste final só é aberto pelo modo real do rodar.py, com o protocolo congelado")
    if folga < 0:
        raise ValueError("folga não pode ser negativa")
    disponiveis = sorted({int(a) for a in anos})
    if ANO_T_TESTE_FINAL not in disponiveis:
        raise RecorteInvalido(f"não há pares de t = {ANO_T_TESTE_FINAL} (o teste final)")
    treino = tuple(a for a in disponiveis if a + 1 <= ANO_T_TESTE_FINAL - folga)
    r = Recorte(id=f"teste_final_{ANO_T_TESTE_FINAL}", tipo=TIPO_TESTE_FINAL, ano_validacao=ANO_T_TESTE_FINAL,
                anos_treino=treino, folga=folga)
    _conferir(r)
    return r


def _conferir(recorte: Recorte) -> None:
    problemas = []
    if recorte.tipo == TIPO_TESTE_FINAL:
        if recorte.ano_validacao != ANO_T_TESTE_FINAL:
            problemas.append(f"o recorte do teste final valida em t = {recorte.ano_validacao}, não em "
                             f"{ANO_T_TESTE_FINAL}")
    elif recorte.ano_validacao >= ANO_T_TESTE_FINAL:
        problemas.append(f"a validação t = {recorte.ano_validacao} é o teste final ou depois dele")
    tardios = [a for a in recorte.anos_treino if a >= ANO_T_TESTE_FINAL]
    if tardios:
        problemas.append(f"o treino tem o teste final ou anos depois dele: {tardios}")
    fora = [a for a in recorte.anos_treino if a + 1 > recorte.ano_validacao - recorte.folga]
    if fora:
        problemas.append(f"o treino tem anos cujo desfecho ainda não saiu na hora da previsão: {fora}")
    if problemas:
        raise RecorteInvalido(f"recorte {recorte.id}: " + "; ".join(problemas))


def dividir(pares: pd.DataFrame, recorte: Recorte, etapa: str | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Treino e validação do recorte (cópias), opcionalmente de uma etapa só. Não modifica `pares`."""
    _conferir(recorte)
    base = pares if etapa is None else pares[pares["etapa"] == etapa]
    treino = base[base["ano"].isin(recorte.anos_treino)].copy()
    validacao = base[base["ano"] == recorte.ano_validacao].copy()

    problemas = []
    final = recorte.tipo == TIPO_TESTE_FINAL
    for nome, parte in (("treino", treino), ("validação", validacao)):
        if final and nome == "validação":       # só o t = 2024 → 2025, e nada depois
            if (parte["ano"] != ANO_T_TESTE_FINAL).any() or (parte["ano_alvo"] != ANO_T_TESTE_FINAL + 1).any():
                problemas.append("a validação do teste final tem linhas fora do t = 2024 → 2025")
        elif (parte["ano"] >= ANO_T_TESTE_FINAL).any() or (parte["ano_alvo"] >= ANO_T_TESTE_FINAL + 1).any():
            problemas.append(f"o {nome} tem linhas do teste final")
    if len(treino) and treino["ano_alvo"].max() > recorte.ano_validacao - recorte.folga:
        problemas.append("o treino tem desfecho que ainda não saiu na hora da previsão")
    if len(treino.index.intersection(validacao.index)):
        problemas.append("treino e validação têm linhas em comum")
    if problemas:
        raise RecorteInvalido(f"recorte {recorte.id}: " + "; ".join(problemas))
    return treino, validacao


def tabela_recortes(recortes: list[Recorte]) -> pd.DataFrame:
    """Uma linha por recorte, para o README e a apresentação (regra 3: número gerado por código)."""
    colunas = ["recorte", "tipo", "ano_validacao", "ano_alvo_validacao", "primeiro_ano_treino",
               "ultimo_ano_treino", "ultimo_ano_alvo_treino", "n_anos_treino", "folga"]
    linhas = [{
        "recorte": r.id, "tipo": r.tipo, "ano_validacao": r.ano_validacao, "ano_alvo_validacao": r.ano_validacao + 1,
        "primeiro_ano_treino": r.anos_treino[0], "ultimo_ano_treino": r.anos_treino[-1],
        "ultimo_ano_alvo_treino": r.anos_treino[-1] + 1, "n_anos_treino": len(r.anos_treino), "folga": r.folga,
    } for r in recortes]
    return pd.DataFrame(linhas, columns=colunas)


def main() -> None:
    anos = range(2008, ANO_T_TESTE_FINAL + 1)
    print(f"Recortes da janela expansiva, anos t de 2008 a {ANO_T_TESTE_FINAL} (o último é o teste final, trancado):")
    print(tabela_recortes(gerar_recortes(anos)).to_string(index=False))
    print(f"\nRecortes da janela deslizante (k = {', '.join(map(str, KS_PADRAO))}, folga = {FOLGA_DESLIZANTE}):")
    print(tabela_recortes(gerar_recortes_deslizantes(anos)).to_string(index=False))
    print("\nSensibilidade (folga = 0, limite superior, não é a previsão que se faria de verdade):")
    print(tabela_recortes(gerar_recortes_deslizantes(anos, folga=0)).to_string(index=False))


if __name__ == "__main__":
    main()
