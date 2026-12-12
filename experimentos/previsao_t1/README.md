# Previsão do ano seguinte (esqueleto)

**Quem:** João, Gustavo e Gabriela · **Branch:** um por issue (#15–#22) · **Estado:** em andamento

## A pergunta

Que variáveis os modelos de previsão do abandono de t+1 usam, e quanto elas concordam entre algoritmos e
recortes? Os rankings de variáveis saem de redes algoritmo–variável montadas a partir das importâncias por
permutação.

## O que se espera e como se vai ler

O esqueleto roda primeiro só com dados sintéticos (`sintetico.py`), em que as variáveis verdadeiras são
conhecidas, e só depois com os pares reais. O protocolo da execução real (anos, modelos, leitura) vai no
`docs/PROTOCOLO.md` antes de rodar; até lá o modo real fica bloqueado (#22).

## Como rodar

```bash
python -m experimentos.previsao_t1.sintetico       # pares.csv e importancias.csv sintéticos em saida/sintetico/
python -m experimentos.previsao_t1.redes --importancias experimentos/previsao_t1/saida/sintetico/importancias.csv
python -m experimentos.previsao_t1.dados           # pares.csv real, fluxo_amostra.csv e colunas_pares.csv em saida/dados/
```

O segundo comando grava o `redes.csv` e, a partir dele, o `rankings.csv` (#21) na pasta `saida/`.

```bash
python -m experimentos.previsao_t1.diagnostico_rf  # diagnóstico do Random Forest no sintético (#39, B3)
```

O diagnóstico compara o RF do `modelos.py` (`max_features=1.0`) com `max_features=1/3`, sem mudar o `modelos.py`, e
grava em `saida/sintetico/diagnostico_rf/`; o desenho e a leitura estão no `docs/DECISOES.md` (2026-12-10).

```bash
python -m experimentos.previsao_t1.serie_janelas   # série de janelas deslizantes no sintético (#40, B4)
```

A série treina com k = 1 a 5 anos (janela deslizante, `folga=0`) e grava em `saida/sintetico/serie_janelas/`,
separada da rede principal; o desenho e a ressalva da `folga=0` estão no `docs/DECISOES.md` (2026-12-10).

O `redes.py` (#20) monta uma rede bipartida algoritmo–variável por recorte × etapa × histórico; o método (média
das sementes, negativos em zero, normalização dentro de algoritmo × recorte) está na docstring dele. O
`rankings.py` (#21) ordena as variáveis de cada rede por grau ponderado, Borda e média de posições.

O `dados.py` lê só o `dataset/escolas_rr_v0.2.0.csv` (versionado) e não calcula nada com o desfecho: tira as
linhas sem `abandono_t1` e as colunas que o contrato recusa, com o motivo de cada uma.

O formato dos arquivos que passam de uma parte para a outra está em [`CONTRATO.md`](CONTRATO.md), e o
`contrato.py` o confere.

## O que saiu

Ainda nada: o esqueleto está sendo montado.
