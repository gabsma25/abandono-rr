# Previsão do ano seguinte (esqueleto)

**Quem:** João, Gustavo e Gabriela · **Branch:** um por issue (#15–#22) · **Estado:** em andamento

## A pergunta

Que variáveis os modelos de previsão do abandono de t+1 usam, e quanto elas concordam entre algoritmos e
recortes? Os rankings de variáveis saem de redes algoritmo–variável montadas a partir das importâncias por
permutação.

## O que se espera e como se vai ler

O esqueleto roda primeiro só com dados sintéticos (`sintetico.py`), em que as variáveis verdadeiras são
conhecidas, e só depois com os pares reais. O protocolo da execução real (anos, modelos, leitura) está na seção G
do `docs/PROTOCOLO.md`. O modo real fica bloqueado (#22) até uma entrada do `docs/DECISOES.md` mudar o
`PROTOCOLO_CONGELADO` do `rodar.py` para `True`. Depois disso, ele roda uma vez:

```bash
python -m experimentos.previsao_t1.rodar --modo real   # controle negativo → expansiva → deslizante → teste final
```

Ele recusa rodar com a árvore do git suja ou se `saida/real/` já existir, e grava o commit e o sha256 do dataset na
primeira linha de cada CSV (leia com `comment="#"`).

A execução real já rodou (2026-12-14), e as saídas estão congeladas em `saida/real/`. Os resumos para o notebook
saem de:

```bash
python -m experimentos.previsao_t1.resumo_real    # saida/real_resumo/, a partir de saida/real/
```

e o `notebooks/04_previsao_t1.ipynb` só lê e desenha esses resultados.

## Como rodar

```bash
python -m experimentos.previsao_t1.sintetico --cenario parelho   # pares, importâncias falsas e gabarito em saida/sintetico/parelho/
python -m experimentos.previsao_t1.redes --importancias experimentos/previsao_t1/saida/sintetico/facil/importancias.csv
python -m experimentos.previsao_t1.dados           # pares.csv real, fluxo_amostra.csv e colunas_pares.csv em saida/dados/
```

O segundo comando grava o `redes.csv` e, a partir dele, o `rankings.csv` (#21) na pasta `saida/`.

```bash
python -m experimentos.previsao_t1.rodar --modo sintetico   # inclui a rede 4 × 7 com gabarito e figuras (#41, R4)
python -m experimentos.previsao_t1.redes --importancias experimentos/previsao_t1/saida/sintetico/importancias.csv \
    --gabarito sintetico --figuras
```

Além do `redes.csv` e do `rankings.csv`, a rede grava o `redes_media.csv` (peso médio entre os recortes de
cada janela: `media` na expansiva, `media_k1` a `media_k5` na deslizante; H.2, #62), o `graus.csv` (grau simples e grau ponderado de cada nó) e, só com gabarito, o `arestas.csv` (arestas observadas
contra as esperadas, 4 × 3 com histórico e 4 × 2 sem). Com `--figuras`, a rede bipartida e o mapa de calor da rede
média vão para `figuras/`. A regra de aresta é a da F.5 do `docs/PROTOCOLO.md`; o `arestas.csv` traz também a
contagem pela regra antiga (colunas `_peso`).

```bash
python -m experimentos.previsao_t1.baseline_sintetica   # fácil, parelho e difícil, 5 sementes de geração (#38, B2)
```

Grava uma pasta por cenário em `saida/sintetico/<cenario>/baseline/`. A rede 4 × 7 e o mapa de calor de cada cenário
(#41, R4) saem em `figuras/`, na rede média da semente de geração 0; o `graus.csv` (grau de cada nó) e o
`acerto_metodo.csv` (arestas observadas contra as esperadas) trazem todas as sementes.

```bash
python -m experimentos.previsao_t1.diagnostico_rf  # diagnóstico do Random Forest no sintético (#39, B3)
```

O diagnóstico compara o RF do `modelos.py` (`max_features=1.0`) com `max_features=1/3`, sem mudar o `modelos.py`, e
grava em `saida/sintetico/diagnostico_rf/`; o desenho e a leitura estão no `docs/DECISOES.md` (2026-12-10).

```bash
python -m experimentos.previsao_t1.serie_janelas   # série de janelas deslizantes no sintético (#40, B4)
```

A série treina com k = 1 a 5 anos (janela deslizante, `folga=1`) e grava em
`saida/sintetico/<cenario>/serie_janelas/`; a `folga=0` é só sensibilidade e vai para uma pasta à parte
(`docs/DECISOES.md`, 2026-12-13). A rede média e os graus de cada semente de geração × k saem no
`redes_media_janela.csv` e no `graus_janela.csv` (H.2, #62). Para rodar só um cenário: `--cenario facil --folga 1`.

Nos dados reais, a rede média e o ranking de cada janela estão em `saida/real_resumo/redes_media_janela.csv` e
`grau_janela.csv`. O `saida/real/deslizante/redes_media.csv` junta os cinco k e não é lido.

```bash
python -m experimentos.previsao_t1.erro_rankings   # erro de cada ranking contra o gabarito sintético (H.3, #63)
```

Lê as redes da baseline e da série de janelas (folga 1), que precisam existir, e não treina nada. Grava o resumo em
`saida/sintetico_resumo/` (no git) e os erros por rede em `saida/sintetico/<cenario>/erro_rankings/`. Um agregador novo
entra na comparação se a pasta dele tiver um `rankings*.csv` com o formato do `rankings.py`.

O `redes.py` (#20) monta uma rede bipartida algoritmo–variável por recorte × etapa × histórico; o método (média
das sementes, negativos em zero, normalização dentro de algoritmo × recorte) está na docstring dele. O
`rankings.py` (#21) ordena as variáveis de cada rede por grau ponderado, Borda e média de posições.

```bash
python -m experimentos.previsao_t1.centralidades   # peso pela posição e outras centralidades (H.1 #61, H.4 #65)
```

Lê os `redes.csv` que já existem e não treina nada. Grava o `rankings_posicao.csv` (`grau_posicao`) e o
`rankings_centralidades.csv` (grau não ponderado, PageRank, autovetor e betweenness), no formato do `rankings.csv`, ao
lado do `redes.csv` de `saida/sintetico/<cenario>/baseline/` e `serie_janelas/`; no real, a partir das saídas
congeladas, em `saida/real_resumo/` (`--real` roda só essa parte, e é o que o `rodar_tudo.py` chama).

```bash
python -m experimentos.previsao_t1.topn_centralidade   # erro das N primeiras variáveis da centralidade no real (H.5, #64)
```

Exploratório e **limite superior** (folga 0, ver a H.5): para prever o ano Y, as N primeiras variáveis de cada ranking
do recorte k = 3 de Y − 1 treinam a Ridge e o Random Forest no treino do recorte k = 3 de Y. Retreina no real, sem
tocar em `saida/real/`, e grava `topn_erros.csv`, `topn_resumo.csv`, `topn_comparacao.csv` e `topn_veredito.csv` em
`saida/real_h5/`. `--conferir AF 1 10 ridge` é o teste pequeno (a fonte "todas" contra o `metricas.csv`); `--resumo`
só refaz o resumo e o veredito, e é o que o `rodar_tudo.py` chama.

O `dados.py` lê só o `dataset/escolas_rr_v0.2.0.csv` (versionado) e não calcula nada com o desfecho: tira as
linhas sem `abandono_t1` e as colunas que o contrato recusa, com o motivo de cada uma.

O formato dos arquivos que passam de uma parte para a outra está em [`CONTRATO.md`](CONTRATO.md), e o
`contrato.py` o confere.

## O que saiu

Ainda nada: o esqueleto está sendo montado.
