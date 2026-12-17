# Protocolos do abandono-rr

Este arquivo guarda, nesta ordem:

- **A.** o registro **retroativo** da classificação de alto risco de 2026-11-10, escrito depois da execução e
  marcado assim;
- **B.** o desenho padrão de avaliação do projeto, que vale como regra para todo estudo novo;
- **C.** o protocolo do **estudo de fatores associados ao nível de abandono**, escrito **antes** de qualquer
  execução;
- **D.** o que acontece depois de uma execução (as saídas, o relato e a correção de erros);
- **E.** o **estudo exploratório E (v0)**: as colunas brutas do Censo, escolhidas por um filtro mecânico sem
  desfecho, na associação (desenho do C) e na previsão do ano seguinte, escrito antes da execução;
- **F.** a **baseline sintética da previsão de t+1**: cenários com resposta conhecida, o gabarito, a regra de
  aresta e o critério de "a metodologia funciona", escritos antes de rodar os cenários novos;
- **G.** a **execução real da previsão de t+1**: a cadeia validada na F aplicada às escolas de Roraima, com o
  controle negativo, os recortes, o teste final de 2025 (uma vez só) e a leitura, escritos antes de rodar;
- no fim, o protocolo da Etapa 4 (regressão do abandono em t+1), registrado em 2026-11-11, **nunca executado**,
  guardado inteiro na seção "Protocolo registrado, não executado, substituído em 2026-11-14".

As regras que regem este arquivo estão no `CLAUDE.md` (em especial as regras 5, 6, 7 e 10); as decisões e os
motivos, no `docs/DECISOES.md`. Nenhum número de resultado aparece aqui: resultado fica em arquivo gerado por
código (regra 3).

---

## A. Registro retroativo — a classificação de alto risco de 2026-11-10

**Este registro foi escrito em 2026-11-15, depois da execução.** Não é um protocolo prévio: é a descrição, para
consulta neste repositório, do desenho que foi registrado e executado no projeto anterior. O protocolo original,
escrito antes daquela execução, está no repositório `abandono-escolar` (commit `878930f`, `docs/DECISOES.md`,
entrada de 2026-11-10). O script está em `experimentos/classificacao_2013_2018/` e as saídas congeladas em
`docs/projeto_anterior/classificacao/` (sha256 conferidos por `testes/test_baseline.py`).

- **Pergunta:** o rótulo `alto_risco_t1` (os 20% de maior abandono da etapa em t+1, com abandono > 0) pode ser
  antecipado melhor do que pela régua?
- **Desenho:** walk-forward na janela segura (t = 2013–2018), com teste nos anos de desfecho 2016–2019; cada
  transição treina só com os anos anteriores a ela; o valor agrupado é a média simples das quatro transições.
  AF e EM separados. Universo: escolas públicas com o abandono da etapa em t−1, t e t+1.
- **Três blocos cumulativos de variáveis** (`src/avaliacao/classificacao.py`):
  1. abandono e reprovação de t−1 e a variação defasada (`abandono_tm1`, `reprovacao_tm1`,
     `variacao_abandono_defasada`);
  2. \+ localização e dependência (one-hot);
  3. \+ as quatro dimensões `dim_*_zano` e o `iie_zano`.
- **Três modelos** (hiperparâmetros fixos no código, nenhum ajustado por busca): regressão logística,
  Random Forest e HistGradientBoosting. Réguas B1R_lag e B2 e o acaso na mesma tabela.
- **Inferência:** bootstrap agrupado por escola (5.000 reamostragens, semente 20261111), as mesmas reamostragens
  para todos os comparados; famílias de teste declaradas no script, com Holm; a decisiva é a **F6**
  (modelo − régua, 2 etapas × 3 modelos × 3 blocos × 2 métricas = 36 testes).
- **Resultado:** está em `docs/BASELINE.md`, §4, gerado por código a partir das cópias congeladas. É o nulo
  preditivo que responde à Q4 (`docs/BASELINE.md`, §5).
- **Consequência para qualquer protocolo novo:** os anos de desfecho 2016–2019 foram olhados como teste. Pela
  regra 10, nenhuma escolha de protocolo pode depender deles.

---

## B. O desenho padrão do projeto (vale como regra)

Todo estudo novo segue este desenho, e o protocolo específico só diz o que acrescenta ou aperta:

1. **Régua primeiro.** Em estudo preditivo, a comparação obrigatória é a régua **B1R_lag** (o abandono de t−1,
   o último conhecido na hora da decisão); B2 e acaso aparecem na mesma tabela. Em estudo de associação, o
   equivalente é relatar o R² ao lado de referências simples declaradas no protocolo.
2. **Incerteza por bootstrap agrupado por escola** (`co_entidade`): sorteiam-se escolas com reposição, levando
   todas as linhas da escola sorteada. O número de reamostragens e a semente ficam fixados no protocolo, antes
   de rodar. As mesmas reamostragens servem para tudo o que se compara: as diferenças são pareadas. IC 95%
   pelos percentis 2,5 e 97,5; p bilateral por bootstrap (`src/avaliacao/bootstrap.p_bootstrap`).
3. **Correção de Holm por família declarada antes**, com α = 0,05. A família lista, no protocolo, cada teste
   que a compõe; nenhum teste entra ou sai depois de visto o resultado.
4. **Três vereditos, com margem prática fixada antes.** Em estudo preditivo: GANHO / SEM GANHO PRÁTICO /
   INCONCLUSIVO. Em estudo de associação: ASSOCIADO / SEM ASSOCIAÇÃO PRÁTICA / INCONCLUSIVO (definição na
   seção C.6). Resultado nulo é relatado como qualquer outro.
5. **Anos de desfecho já usados como teste: 2016–2019 e 2021–2024** (em ano t: 2015–2018 e 2020–2023). Eles
   não escolhem variável, modelo, limiar nem janela (regra 10).
6. **Protocolo antes de rodar, execução única.** O protocolo entra no `main` por pull request revisado por
   outro integrante **antes** de qualquer execução; a execução acontece uma vez e as saídas são congeladas no
   git (política das cópias, `docs/DECISOES.md`, 2026-11-14).

---

## C. Protocolo do estudo de fatores associados ao nível de abandono

**Estado: escrito antes de qualquer execução.** Nenhum modelo deste estudo foi treinado, nenhuma associação da
janela foi olhada para escrever este texto, e nenhuma escolha abaixo depende dos anos de desfecho já usados como
teste: a lista de preditores é fechada, os hiperparâmetros vêm do exemplo do professor ou são fixados aqui, e a
margem prática está justificada sem olhar dado. A execução é única e só acontece depois que este protocolo
entrar no `main` por pull request revisado por outro integrante.

### C.1 Perguntas

- **Q1.** Quanto da diferença de abandono entre escolas essas características explicam?
- **Q2.** Qual o peso de cada característica, com que incerteza?
- **Q3.** O peso se mantém entre anos finais (AF) e ensino médio (EM)?

A **Q4** (antecipar a mudança do ano seguinte) já está respondida e fica no `docs/BASELINE.md`, §5; não há
experimento novo para ela. Este estudo fala em **fatores associados**, nunca em "variáveis responsáveis" nem em
"o que causa o abandono". **Associação não é causa**, e nada aqui sustenta recomendação de intervenção.

### C.2 Desfecho, universo e janela

- **Desfecho:** `abandono_t`, a taxa de abandono da etapa **no próprio ano t** (o nível, em % de 0 a 100). Não
  é previsão de t+1.
- **Unidade:** a escola-ano. **AF e EM sempre separados**, em tudo: universo, modelos, inferência, vereditos.
- **Universo de cada etapa:** escolas públicas (`rede_publica` = 1) com `abandono_t` da etapa não vazio,
  t = 2013–2018 (`janela_segura` = 1). Escola sem a etapa no ano está fora (regra 8; nada vira 0). Linha com
  algum preditor da lista fechada vazio sai da regressão da etapa, com a contagem relatada; na janela não se
  espera nenhum vazio de infraestrutura (`testes/test_dataset.py`).
- **Janela t = 2013–2018, e por quê.** A janela segura foi registrada e conferida nos estudos anteriores (um
  único formato de dados, antes da pandemia) e **não é reaberta**: "janela já registrada e conferida, não
  reaberta". As justificativas ano a ano da tabela do `dataset/DICIONARIO.md` são dos estudos t → t+1; para o
  estudo de nível, valem os mesmos motivos de comparabilidade (formato único, sem pandemia), e os anos de 2019
  em diante continuam fora pelos regimes atípicos (pandemia, pós-pandemia, Pé-de-Meia).
- **Anos já olhados.** As taxas de abandono de 2016, 2017 e 2018 foram desfecho de teste da classificação
  (seção A). Nenhuma escolha deste protocolo depende delas: a lista fechada da C.3 e os valores fixados aqui
  garantem isso, e o relatório da execução repete essa ressalva.
- **Identidade contábil (regra 6):** aprovação + reprovação + abandono = 100. Nenhuma das três taxas da etapa e
  ano entra em X — e, por decisão deste protocolo, **nenhuma variável de rendimento de nenhum ano** entra (C.3).

### C.3 A lista fechada de preditores

Fechada aqui, antes de rodar; nenhuma variável entra ou sai depois (regra 7). Nomes conferidos no
`dataset/DICIONARIO.md` (v0.2.0).

| Papel | Variável | Tipo | Observação |
|---|---|---|---|
| fator (território) | `localizacao` | categórica (Urbana, Rural) | referência: **Urbana**, nas duas etapas |
| fator (rede) | `dependencia` | categórica (Estadual, Municipal, Federal) | referência: **Estadual**, nas duas etapas; regra dos 30 e das 10 escolas abaixo |
| fator (infraestrutura) | `dim_iib_prop` | proporção 0–1 | 4 itens de infraestrutura básica |
| fator (infraestrutura) | `dim_ida_prop` | proporção 0–1 | 5 itens de dependência administrativa |
| fator (infraestrutura) | `dim_idp_prop` | proporção 0–1 | 5 itens de dependência pedagógica |
| fator (infraestrutura) | `dim_iep_prop` | proporção 0–1 | 4 itens de equipamento pedagógico |
| controle | `ano` | dummies por ano, referência 2013 | **não é fator**: absorve o nível do ano; não recebe efeito, IC nem veredito |

- **Referências declaradas, e por quê** (sem olhar associação): Urbana é a referência porque o fator de
  interesse é ser rural. Estadual é a referência porque é uma categoria ampla nas duas etapas e é a rede de
  referência da educação básica pública de RR. A referência não muda o ajuste, só a leitura dos coeficientes.
- **Regra dos 30 e das 10 escolas:** uma categoria de `dependencia` só entra na regressão da etapa se tiver
  **pelo menos 30 escolas-ano e pelo menos 10 escolas distintas** na etapa. Com menos de 30 escolas-ano ou
  menos de 10 escolas distintas, ela sai, junto com as suas linhas, e aparece no relatório só com as duas
  contagens (tabela 0, C.13). Motivo do mínimo de escolas: o bootstrap sorteia escolas, então a regra conta
  na unidade da inferência; uma categoria com escolas-ano suficientes, mas de poucas escolas, apoiaria o seu
  coeficiente em poucas unidades. A regra é mecânica e usa só contagens de preditores: aplicá-la não é
  escolher por associação. Consequência esperada, pelas contagens do revisor (que só usam preditores;
  `docs/revisoes/2026-11-15_joao_pr9.md`): no EM, a Federal e a Municipal saem. Nesse caso sobra só a
  Estadual, e **a rede deixa de ser fator no EM**: aparece só com as contagens.
- **O que não entra, e por quê:**
  - **nenhuma variável de rendimento, de nenhum ano** (`abandono_tm1`, `abandono_tm2`, `reprovacao_tm1`,
    `variacao_abandono_defasada`, `aprovacao_t`, `reprovacao_t`): decisão deste protocolo, mais apertada que a
    regra 6. A pergunta é sobre características **estruturais**; a persistência do abandono já foi medida
    (`docs/BASELINE.md`) e, misturada aos fatores, absorveria o peso deles sem responder a Q2;
  - `rede_publica`: constante no universo;
  - `dim_*_zano` e `iie_zano`: padronizadas com todas as escolas do ano — vazariam entre as dobras da validação
    cruzada agrupada (`docs/DECISOES.md`, 2026-11-14, dimensões em proporção);
  - `infra_itens_completos`, `infra_fonte_artigo`: qualidade do dado, não característica da escola;
  - **os 18 itens** `iib_*`, `ida_*`, `idp_*`, `iep_*`: só descrição (prevalência por etapa e ano, C.13), nunca
    em modelo. Nunca dois níveis da mesma informação (itens, dimensões, índice) no mesmo modelo.

### C.4 Modelos da tabela de fatores (Q2)

- **Modelo principal:** regressão linear (OLS, `LinearRegression`) de `abandono_t` (em pp) sobre os fatores e o
  controle da C.3, por etapa, nas escolas-ano da janela. Preditores entram na escala original (proporções 0–1 e
  dummies); sem imputação. É um modelo **descritivo da associação na janela inteira**: não há divisão
  treino/teste nesta parte, então a cláusula de dobras da regra 5 se aplica à parte preditiva (C.7), não a
  esta.
- **Modelo secundário:** o mesmo, com `iie_prop` no lugar das quatro dimensões. Serve para ler o nível agregado
  da infraestrutura. **Nunca** as quatro dimensões e o índice no mesmo modelo.
- **Colinearidade relatada, não decisora:** VIF de cada coluna de X do modelo principal (regressões auxiliares
  entre preditores, VIF = 1/(1−R²); implementado no código do estudo, sem dependência nova). VIF alto alarga os
  ICs, e os ICs por bootstrap já mostram isso; nenhum VIF exclui variável.

### C.5 Efeitos relatados

Para cada fator, por etapa e modelo:

- **efeito em pp:** o coeficiente. Para categórica, a diferença da categoria para a referência; para dimensão e
  para o `iie_prop`, o efeito de ir de 0 a 1 na proporção (a amplitude toda);
- **efeito por item:** o coeficiente da dimensão ÷ número de itens da dimensão — quanto muda o abandono, em pp,
  associado a **um item a mais**; para o `iie_prop`, o equivalente é o efeito de um passo de 0,25 (coeficiente
  × 0,25), uma dimensão inteira a mais. É este o **efeito que decide** o veredito (C.6);
- **efeito padronizado:** pp por +1 desvio-padrão do preditor, com o desvio calculado no universo da etapa
  (escala de leitura, não transformação do ajuste); só para os contínuos;
- IC 95%, p, p Holm e o veredito (C.6). **Todos os fatores aparecem, inclusive os nulos**; ordenar a
  apresentação pelo efeito é permitido (regra 7).

**Figura principal: forest plot** dos **efeitos que decidem o veredito** (C.6), em pp com IC 95%, AF e EM lado
a lado (é também a figura da Q3); o efeito da amplitude 0→1 fica na tabela.

### C.6 Inferência, família de Holm, margem prática e vereditos

- **Bootstrap agrupado por escola**, como na regra B: **5.000 reamostragens, semente 20261115**, as mesmas para
  os dois modelos da etapa. Em cada reamostragem, o modelo é reajustado e os coeficientes guardados. IC 95%
  pelos percentis; p bilateral por `src/avaliacao/bootstrap.p_bootstrap`.
- **Reamostragem sem uma categoria:** se uma reamostragem não tiver nenhuma escola-ano de uma categoria do
  modelo, os coeficientes dessa categoria ficam NA nela; o IC usa as reamostragens válidas e a fração de
  inválidas é relatada. Se mais de 10% forem inválidas para um coeficiente, o veredito dele é INCONCLUSIVO,
  por regra.
- **Família de Holm (uma por etapa): F7-AF e F7-EM.** Cada família contém **todos os coeficientes que recebem
  veredito na etapa**: as dummies de `localizacao` e `dependencia` e as quatro dimensões, do modelo principal,
  mais o `iie_prop`, do secundário. As dummies de `ano` ficam fora (controle, sem veredito). O tamanho exato de
  cada família sai na tabela 0, antes dos modelos, pela regra dos 30 e das 10 escolas.
- **Margem prática: 1,0 pp, sobre o efeito que decide.** O efeito que decide o veredito é: para categórica, a
  diferença da categoria para a referência; para cada dimensão, o **efeito por item a mais** (coeficiente ÷
  número de itens); para o `iie_prop`, o efeito de um passo de **0,25** (coeficiente × 0,25) — no índice, que
  é a média simples das quatro dimensões, 0,25 é exatamente uma dimensão inteira a mais. O efeito da amplitude
  0→1 continua relatado, mas **não decide**: ir de 0 a 1 extrapola para escolas sem nenhum item ou com todos
  os itens, que podem nem existir na janela, sobretudo na infraestrutura básica. Justificativa do 1,0 pp,
  fixada sem olhar nenhuma associação: 1 pp de abandono é 1 aluno a cada 100 matriculados da etapa deixando a
  escola no ano — a menor diferença que ainda tem leitura prática para gestão; abaixo disso, mesmo uma
  associação certa não distingue escolas de forma útil. É o mesmo espírito da margem de ganho prático dos
  estudos anteriores (traduzir o efeito em alunos e escolas antes de chamá-lo de relevante).
- **Vereditos**, avaliados nesta ordem, sempre sobre o **efeito que decide**:
  1. **ASSOCIADO:** p **com Holm** ≤ 0,05 **e** |efeito que decide| ≥ 1,0 pp;
  2. **SEM ASSOCIAÇÃO PRÁTICA:** o IC 95% **sem correção** do efeito que decide, inteiro dentro de
     (−1,0; +1,0) pp;
  3. **INCONCLUSIVO:** qualquer outro caso.

  Como nos estudos anteriores do projeto (famílias F5 e F6): a afirmação positiva é a protegida pela correção
  de Holm; a leitura de ausência prática usa o IC 95% padrão, sem correção; o INCONCLUSIVO cobre o resto.

### C.7 Q1 — quanto se explica (R² dentro da amostra e em validação cruzada agrupada)

- **Modelos:** a regressão linear da C.4, `Ridge(alpha=1.0)` (fixo, não ajustado) e o `MLPRegressor` **como no
  exemplo do professor**, sem nenhum ajuste:

  ```python
  MLPRegressor(hidden_layer_sizes=(50,), activation="logistic", solver="adam",
               max_iter=5000, tol=1e-7, momentum=0.8, early_stopping=True, epsilon=1e-08,
               n_iter_no_change=10, random_state=semente)
  ```

  (`momentum` não tem efeito com `solver="adam"`; fica como no exemplo.) **Declarado:** o `early_stopping`
  separa, ao acaso, 10% das **linhas** de treino para decidir quando parar — uma divisão por linha, não por
  escola; escolas-ano da mesma escola podem cair dos dois lados dessa validação interna. Fica registrado como
  limitação conhecida; afeta só o ponto de parada do treino.
- **Modelo de referência só com o ano:** para separar o nível do ano do que as características explicam, cada
  classe de modelo também roda **só com as dummies de `ano`** (mesmo pipeline, mesmas dobras; no MLP, as
  mesmas 10 sementes). O **ΔR²** de um modelo é o R² da validação cruzada agrupada dele menos o R² do modelo
  só com o ano da mesma classe.
- **Pipeline único para os três** (`ColumnTransformer`): `StandardScaler` nas quatro dimensões,
  `OneHotEncoder(handle_unknown="ignore")` em `localizacao`, `dependencia` e `ano`, tudo ajustado **só na
  parte de treino de cada dobra** (regra 5). Com `handle_unknown="ignore"`, uma categoria presente na
  validação e ausente no treino da dobra fica com todas as dummies em zero, em vez de parar a execução.
  Alvo `abandono_t / 100` (domínio conhecido da taxa); as previsões voltam a pp (× 100) antes de qualquer
  métrica, sem corte em [0, 100]; o relatório conta quantas ficaram fora.
- **Validação cruzada:** `GroupKFold(n_splits=5)` com grupo = `co_entidade`, por etapa; as **mesmas dobras**
  para os três modelos. O R² da validação é calculado sobre as previsões fora-da-dobra **agrupadas** (um valor
  por semente), não por dobra.
- **Sementes:** o MLP roda com 10 sementes (`random_state` = 1 a 10); média e desvio-padrão (`ddof=1`) nas
  sementes; a estimativa pontual é a média. Linear e Ridge são determinísticos nas mesmas dobras.
- **Métricas:** MAE, RMSE (`sklearn.metrics.root_mean_squared_error`) e R², dentro da amostra e na validação
  cruzada agrupada, em pp. **Sem MAPE** (o abandono tem muitos zeros).
- **Leitura declarada antes:** o número que responde à Q1 é o **ΔR² da validação cruzada agrupada da
  regressão linear** — o ganho sobre o modelo só com o ano, que é o que as características explicam além do
  nível do ano. O R² total e o R² do modelo só com o ano são relatados ao lado. Ridge e MLP dizem se
  flexibilidade acrescenta algo (cada um com o seu ΔR²); a diferença é relatada com as métricas, **sem troca
  de modelo** por R² (regra 7) e sem frase de "supera" — não há família de Holm na C.7. **ΔR² baixo é resposta
  da Q1, não defeito** (C.12).

### C.8 Importância por permutação (comparada à tabela de fatores)

- Só para o MLP (a tabela da C.5 já lê a linear). Calculada **fora da dobra**: em cada dobra da GroupKFold,
  permuta-se cada preditor na parte de validação, com `n_repeats = 20` e semente fixa 20261115; a queda de R²
  é agregada nas dobras e nas 10 sementes, com IC pelos percentis das repetições.
- **Por variável e por grupo:** território (`localizacao`), rede (dummies de `dependencia` juntas),
  infraestrutura (as quatro dimensões juntas) e ano (controle, só relatado). Permutação em grupo = as colunas
  do grupo permutadas com o **mesmo** sorteio de linhas (implementada no código do estudo; preditores
  correlacionados repartem importância, e o grupo soma o que a divisão esconde).
- **Leitura:** a ordem das importâncias é **comparada** à ordem dos efeitos padronizados da tabela da C.5,
  como descrição. Divergência é relatada, não resolvida: nenhum fator muda de veredito por importância.

### C.9 Controle negativo (declarado antes; pode parar a execução)

Dentro de cada etapa e **dentro de cada ano**, o `abandono_t` é embaralhado entre as escolas (semente fixa
20261115), e o pipeline inteiro da C.7 roda de novo, inclusive o modelo só com o ano. O embaralhamento dentro
do ano preserva o nível do ano **de propósito** — por isso o critério é sobre o ganho, não sobre o R² total,
que pode ficar alto mesmo com o código certo.

**Critério, fixado aqui:** o **ΔR² da validação cruzada agrupada sobre o modelo só com o ano**, no desfecho
embaralhado, deve ficar **abaixo de 0,02** para cada um dos três modelos (no MLP, a média das 10 sementes).
Justificativa do 0,02, fixada sem olhar dado: com o desfecho embaralhado entre as escolas, tudo o que as
características poderiam explicar além do nível do ano foi destruído, então o ganho verdadeiro é zero e o
estimado só pode ser ruído da validação cruzada; 0,02 (dois centésimos da variância) é folga pequena para esse
ruído e muito menor do que o ganho que um vazamento real produziria ao reidentificar as escolas. Se algum
modelo chegar a 0,02, **a execução para**, o resultado não é relatado e a causa (vazamento no código ou no
dado) é investigada e registrada no `docs/DECISOES.md` antes de qualquer nova execução.

### C.10 Robustez (declarada antes; nunca substitui o resultado principal)

1. **Média por escola na janela:** cada escola vira uma linha (média dos preditores e do desfecho nos seus
   anos da janela; `ano` sai), e a regressão principal roda de novo, com bootstrap simples de escolas. Lê se o
   resultado do painel vem do peso desigual das escolas com mais anos.
2. **Janela t = 2012–2019:** a mesma análise com dois anos a mais. 2012, e não 2011, porque `dim_ida_prop` e
   `dim_idp_prop` só existem de 2012 em diante (o Censo não perguntava todos os itens antes); 2019 entra porque
   o desfecho aqui é do próprio ano (o abandono de 2019 é pré-pandemia; o motivo que tirava 2019 da janela
   t → t+1 era o desfecho de 2020).

As duas aparecem ao lado do principal, como direção e ordem de grandeza; não têm família de Holm nem veredito,
e **nenhuma substitui a janela principal, qualquer que seja o resultado**.

### C.11 Q3 — AF × EM, lado a lado

As duas etapas são relatadas lado a lado (tabela da C.5 e o forest plot), como **descrição**: direção, ordem de
grandeza e veredito de cada fator nas duas etapas. **Não há teste formal da diferença entre etapas**, por
decisão deste protocolo: o painel do EM é bem menor, um teste de interação teria pouco poder e aumentaria a
família de Holm, enfraquecendo a Q2 — e a leitura pré-registrada da Q3 é qualitativa. Fica declarado também o
contrário: **IC que se sobrepõem não mostram igualdade**; onde um fator for ASSOCIADO numa etapa e
INCONCLUSIVO na outra, a frase é "não dá para afirmar que o peso difere", nunca "o peso é igual". Um teste
formal de diferença, se o grupo quiser, exige protocolo novo antes de rodar.

### C.12 Expectativas registradas antes de rodar

- **ΔR² baixo é a resposta da Q1, não um defeito.** Os estudos anteriores já mostraram que mesmo a história da
  própria escola erra muito o valor da taxa (`docs/BASELINE.md`, §2); características estruturais fixas devem
  explicar ainda menos da variação ano a ano.
- **No EM, muitos INCONCLUSIVO são esperados.** O painel do EM é bem menor que o do AF — as contagens exatas
  de escolas e escolas-ano por etapa saem por código na tabela 0, antes de qualquer modelo (regra 3) — e, com
  menos escolas, os ICs por bootstrap de escola saem largos. Isso repete o padrão da classificação
  (`docs/BASELINE.md`, §4). INCONCLUSIVO no EM será relatado como tal, sem releitura.
- **Nas dimensões de infraestrutura, muitos INCONCLUSIVO são esperados nas duas etapas**, não só no EM. As
  dimensões são colineares com a `localizacao` (as escolas rurais têm menos itens em todas elas) e entre si,
  o que alarga os ICs de cada uma (relações entre preditores, sem o desfecho;
  `docs/revisoes/2026-11-15_joao_pr9.md`). O VIF da C.4 mostra o quanto.
- O abandono tem **muitos zeros** e é limitado a [0, 100]; a regressão linear lê diferenças de média, e a
  inferência não depende de normalidade (bootstrap). Fica como limitação conhecida (C.14), não como motivo
  para trocar de modelo depois de ver resultado.

### C.13 O que a execução grava

Código em `experimentos/fatores_2013_2018/`, lendo `dataset/escolas_rr_v0.2.0.csv` e as funções de `src/`, sem
escrever fora da própria pasta. A execução é única, na ordem abaixo; a tabela 0 vem **antes** dos modelos e é o
único lugar onde a regra dos 30 e das 10 escolas é aplicada (mecanicamente).

| Arquivo | Conteúdo |
|---|---|
| `00_universo.csv` | tabela 0: escolas e escolas-ano por etapa, ano e categoria; aplicação da regra dos 30 e das 10 escolas, com as duas contagens de cada categoria; tamanho das famílias F7 |
| `01_itens.csv` | os 18 itens: prevalência por etapa e ano (só descrição, nunca modelo) |
| `02_correlacao.csv` | correlações entre os preditores; o desfecho à parte, marcado "só exibição, não decide" |
| `03_vif.csv` | VIF das colunas de X do modelo principal, por etapa |
| `04_fatores.csv` | a tabela de fatores (C.5): modelo principal e secundário × etapa, com efeito em pp, por item, padronizado, IC 95%, p, p Holm, veredito e fração de reamostragens inválidas |
| `05_r2.csv` | Q1 (C.7): MAE, RMSE e R², dentro da amostra e na validação cruzada, por modelo × etapa, inclusive o modelo só com o ano e o ΔR² (média e desvio nas sementes) |
| `06_permutacao.csv` | importância por permutação (C.8), por variável e por grupo, com IC |
| `07_controle_negativo.csv` | o controle da C.9, por modelo × etapa: R², ΔR² sobre o modelo só com o ano e o critério passou/parou |
| `08_robustez.csv` | as duas análises da C.10 |
| `fig_forest.png` | figura principal: efeitos em pp com IC, AF e EM lado a lado |

As saídas entram no git no pull request da execução (política das cópias congeladas, `docs/DECISOES.md`,
2026-11-14), e o relatório que as cita só exibe números desses arquivos (regras 3 e 4).

### C.14 O que este estudo responde e o que não responde

- **Responde:** quais características estruturais estão **associadas** ao nível de abandono da escola-ano na
  janela, com que peso e com que incerteza (Q2); quanto da variação elas explicam além do nível do ano (Q1);
  e como isso se compara entre AF e EM (Q3).
- **Como ler cada efeito:** o efeito de um fator é lido **com os outros constantes**. Como a localização e
  a infraestrutura são colineares (C.12), a divisão do efeito entre "ser rural" e "ter menos infraestrutura"
  é instável: o que o modelo atribui a uma pode ser da outra. E **"Rural" soma perfis diferentes**: inclui
  escolas indígenas e de difícil acesso, que ainda não têm marcação no dataset (meta M1,
  `docs/ROTEIRO.md`); o coeficiente de Rural é a soma desses perfis, não o efeito de um deles.
- **Não responde:** causa, efeito de intervenção, ou qualquer coisa sobre alunos. Também não melhora a previsão
  do ano seguinte: isso é a Q4, já respondida (`docs/BASELINE.md`, §5).
- **Limitações declaradas:** desfecho com muitos zeros lido por modelo linear de média; `early_stopping` do MLP
  com divisão por linha; três dos seis anos de desfecho da janela já tinham sido olhados como teste da
  classificação (C.2); e a janela principal reusa a janela segura por decisão, não por nova análise.

---

## D. Depois da execução (vale para todo estudo)

A execução é única porque o valor do resultado está em ele não ter sido escolhido: se fosse possível rodar,
olhar, ajustar e rodar de novo, o resultado seria o que as escolhas quisessem, e o p, o IC e o Holm deixariam de
valer (eles supõem uma análise fixada antes de ver o desfecho). Isto diz o que acontece depois.

1. **As saídas ficam congeladas.** Entram no git no pull request da execução, cada uma com o commit e o sha256
   do dataset na primeira linha, e nunca são regravadas: o script recusa rodar se a pasta de saídas existir.
2. **Tudo é relatado como saiu**, inclusive os nulos e os INCONCLUSIVO, com a leitura da seção do protocolo
   (os vereditos e as frases já fixados), nunca com a leitura que se preferiria. O relatório só exibe números
   dos arquivos de saída (regras 3 e 4).
3. **Um erro descoberto depois não apaga o resultado.** Só justifica nova execução um defeito em relação ao
   protocolo: o código fazendo algo diferente do que o protocolo diz, ou um dado de entrada errado. Discordar
   do resultado não justifica. Nesse caso:
   - o defeito, a evidência e a correção ficam no `docs/DECISOES.md` **antes** da nova execução;
   - a correção do código entra por pull request revisado;
   - as saídas da primeira execução continuam no git (movidas para uma pasta com o número da execução) e
     **os dois resultados são relatados lado a lado**, com o motivo da segunda.
4. **Mudar o desenho depois de ver o resultado é estudo novo:** exige protocolo novo, escrito antes de rodar,
   e o relato diz que ele foi desenhado depois de conhecido o primeiro resultado (é exploratório).
5. **Controle negativo reprovado é a exceção:** ele roda primeiro, com o desfecho embaralhado, e a execução para
   antes de calcular qualquer associação real. Nenhum resultado foi visto, então, corrigida a causa e
   registrada no `docs/DECISOES.md`, a execução pode ser feita de novo; o 07 reprovado fica no git.
6. **Falha técnica no meio da execução:** as saídas parciais são guardadas numa pasta separada, a falha é
   registrada no `docs/DECISOES.md` e a execução é refeita com o mesmo commit; como as sementes são fixas, os
   números são idênticos.

---

## E. Estudo exploratório E (v0) — colunas brutas do Censo, por filtro mecânico

**Estado: escrito em 2026-11-20, antes de qualquer execução deste estudo.** Nenhum modelo com estas colunas foi
treinado e nenhuma relação delas com o abandono foi olhada. A lista de colunas saiu de um filtro que só usa
preditores (E.2).

**É exploratório, e o relatório diz isso.** Foi desenhado depois de conhecidos os resultados do estudo C e da
classificação (seção A). Os desfechos 2016–2019 já foram vistos. Os outros anos da janela também, no estudo C.

**Desvio declarado da regra B.6.** O protocolo vai para o branch com commit e push antes da execução, o que lhe
dá data pública. Ele **não** passa antes por pull request revisado por outro integrante. A revisão vem depois,
no pull request da execução. O desvio está registrado no `docs/DECISOES.md` (2026-11-20).

**O que não muda:**
- o `dataset/escolas_rr_v0.2.0.csv`;
- o `src/estendida/grupos/ligados.txt`;
- os resultados do estudo C;
- o desfecho de 2025, que não é lido por nada deste estudo.

### E.1 Perguntas

- **E1 (associação, desenho do estudo C).** As colunas do Censo que passam no filtro mecânico explicam mais da
  diferença de abandono entre escolas, no próprio ano t, do que o conjunto do estudo C (território, rede,
  infraestrutura e ano)?
- **E2 (previsão do ano seguinte, desenho da Etapa 4 adaptado).** Com essas colunas, a lista das escolas de maior
  risco em t+1 fica melhor do que a da régua (B1R_lag)? E, sem nenhum histórico de rendimento, fica melhor do que
  a da B2?

Este estudo não responde à Q2 para as colunas novas. Elas não recebem coeficiente, veredito de fator nem frase de
efeito: são brutas, sem a revisão coluna a coluna. A tabela de fatores continua sendo a do estudo C.

### E.2 A lista fechada de colunas (filtro mecânico, sem desfecho)

**Fonte:** as tabelas `dados/cache/censo_completo/{ano}_escola.parquet`, anos 2007 a 2024. O universo do filtro
são as escolas públicas em funcionamento: `TP_SITUACAO_FUNCIONAMENTO` = 1 e `TP_DEPENDENCIA` em {1, 2, 3}.

**Conversão:** o texto vira número com `pd.to_numeric(errors="coerce")`. `'--'`, texto vazio e qualquer valor não
numérico viram ausente, **nunca 0** (regra 8).

**Regras, aplicadas nesta ordem.** Cada coluna recebe o motivo da primeira regra em que cai:

1. **tipo:** só passa coluna com prefixo `QT_` (contagem) ou `IN_` (indicador). Saem `CO_`, `NO_`, `TP_`,
   `DT_`, `NU_`, `DS_`, `SG_`, `ID_` e as demais.
2. **proibida:** sai o nome que bate com `abandono|aprovacao|reprovacao|alto_risco|variacao|tx_rend|base_atual`
   (sem diferenciar maiúsculas).
3. **já usada:** saem as 22 colunas-fonte dos 18 itens de infraestrutura (`src/estendida/grupos/infraestrutura.py`).
   Elas já estão no estudo pelas dimensões, e o projeto nunca usa dois níveis da mesma informação (C.3). São estas:
   `IN_AGUA_POTAVEL`, `IN_AGUA_FILTRADA`, `IN_ENERGIA_REDE_PUBLICA`, `IN_LIXO_SERVICO_COLETA`,
   `IN_BANHEIRO`, `IN_BANHEIRO_DENTRO_PREDIO`, `IN_DESPENSA`, `IN_REFEITORIO`, `IN_SALA_DIRETORIA`,
   `IN_SALA_PROFESSOR`, `IN_SECRETARIA`, `IN_BIBLIOTECA`, `IN_BIBLIOTECA_SALA_LEITURA`,
   `IN_LABORATORIO_INFORMATICA`, `IN_PATIO_COBERTO`, `IN_PATIO_DESCOBERTO`, `IN_QUADRA_ESPORTES`,
   `IN_COMPUTADOR`, `IN_EQUIP_IMPRESSORA`, `IN_EQUIP_MULTIMIDIA`, `IN_EQUIP_RETROPROJETOR`, `IN_INTERNET`.
4. **preenchimento:** sai a coluna com menos de 95% de valores não ausentes em **algum** ano de 2013 a 2024. A
   faixa cobre a janela e mantém possível o teste limpo de 2025 (t = 2024), que este estudo não usa.
5. **escala:** sai a coluna que, em 2013–2024, tenha valor negativo ou não inteiro, e a de prefixo `IN_` com valor
   fora de {0, 1}.
6. **informação:** sai a coluna em que um único valor ocupa mais de 99% dos valores não ausentes de 2013–2018.

Os limites (95%, 99%) e a faixa de anos foram fixados pelo Gustavo antes de qualquer modelo (`docs/DECISOES.md`,
2026-11-20). Nenhum deles foi escolhido olhando o desfecho.

**A lista resultante tem 124 colunas.** Ela é fechada aqui. O código recalcula o filtro a partir do cache e
**para com erro** se a lista não for idêntica a esta: isso seria defeito de código ou de dado, não uma escolha.
Os blocos (E.6) são definidos pelo nome e servem só para a importância por permutação:

- **predio_servicos** (29): `IN_AGUA_CACIMBA`, `IN_AGUA_FONTE_RIO`, `IN_AGUA_INEXISTENTE`, `IN_AGUA_POCO_ARTESIANO`, `IN_AGUA_REDE_PUBLICA`, `IN_ALMOXARIFADO`, `IN_AREA_VERDE`, `IN_AUDITORIO`, `IN_BANHEIRO_CHUVEIRO`, `IN_BANHEIRO_EI`, `IN_BANHEIRO_PNE`, `IN_COZINHA`, `IN_DEPENDENCIAS_OUTRAS`, `IN_ENERGIA_INEXISTENTE`, `IN_ESGOTO_FOSSA`, `IN_ESGOTO_INEXISTENTE`, `IN_ESGOTO_REDE_PUBLICA`, `IN_LABORATORIO_CIENCIAS`, `IN_LIXO_ENTERRA`, `IN_LIXO_QUEIMA`, `IN_LOCAL_FUNC_GALPAO`, `IN_LOCAL_FUNC_OUTROS`, `IN_LOCAL_FUNC_PREDIO_ESCOLAR`, `IN_LOCAL_FUNC_SALAS_OUTRA_ESC`, `IN_PARQUE_INFANTIL`, `IN_QUADRA_ESPORTES_COBERTA`, `IN_QUADRA_ESPORTES_DESCOBERTA`, `IN_SALA_ATENDIMENTO_ESPECIAL`, `IN_SALA_LEITURA`
- **oferta_turno** (16): `IN_DIURNO`, `IN_EJA`, `IN_EJA_FUND`, `IN_EJA_MED`, `IN_ESP`, `IN_ESP_CC`, `IN_FUND`, `IN_FUND_AF`, `IN_FUND_AI`, `IN_INF`, `IN_INF_CRE`, `IN_INF_PRE`, `IN_MED`, `IN_NOTURNO`, `IN_PROF`, `IN_PROF_TEC`
- **escola_indigena** (1): `IN_EDUCACAO_INDIGENA`
- **equipamentos** (10): `IN_EQUIP_COPIADORA`, `IN_EQUIP_DVD`, `IN_EQUIP_IMPRESSORA_MULT`, `IN_EQUIP_PARABOLICA`, `IN_EQUIP_SOM`, `IN_EQUIP_TV`, `QT_EQUIP_DVD`, `QT_EQUIP_MULTIMIDIA`, `QT_EQUIP_SOM`, `QT_EQUIP_TV`
- **docentes** (15): `QT_DOC_BAS`, `QT_DOC_EJA`, `QT_DOC_EJA_FUND`, `QT_DOC_EJA_MED`, `QT_DOC_ESP`, `QT_DOC_ESP_CC`, `QT_DOC_FUND`, `QT_DOC_FUND_AF`, `QT_DOC_FUND_AI`, `QT_DOC_INF`, `QT_DOC_INF_CRE`, `QT_DOC_INF_PRE`, `QT_DOC_MED`, `QT_DOC_PROF`, `QT_DOC_PROF_TEC`
- **matriculas** (37): `QT_MAT_BAS`, `QT_MAT_BAS_0_3`, `QT_MAT_BAS_11_14`, `QT_MAT_BAS_15_17`, `QT_MAT_BAS_18_MAIS`, `QT_MAT_BAS_4_5`, `QT_MAT_BAS_6_10`, `QT_MAT_BAS_AMARELA`, `QT_MAT_BAS_BRANCA`, `QT_MAT_BAS_D`, `QT_MAT_BAS_FEM`, `QT_MAT_BAS_INDIGENA`, `QT_MAT_BAS_MASC`, `QT_MAT_BAS_N`, `QT_MAT_BAS_ND`, `QT_MAT_BAS_PARDA`, `QT_MAT_BAS_PRETA`, `QT_MAT_EJA`, `QT_MAT_EJA_FUND`, `QT_MAT_EJA_MED`, `QT_MAT_ESP`, `QT_MAT_ESP_CC`, `QT_MAT_FUND`, `QT_MAT_FUND_AF`, `QT_MAT_FUND_AF_INT`, `QT_MAT_FUND_AI`, `QT_MAT_FUND_AI_INT`, `QT_MAT_FUND_INT`, `QT_MAT_INF`, `QT_MAT_INF_CRE`, `QT_MAT_INF_CRE_INT`, `QT_MAT_INF_INT`, `QT_MAT_INF_PRE`, `QT_MAT_MED`, `QT_MAT_MED_INT`, `QT_MAT_PROF`, `QT_MAT_PROF_TEC`
- **turmas_salas** (16): `QT_SALAS_UTILIZADAS`, `QT_TUR_BAS`, `QT_TUR_EJA`, `QT_TUR_EJA_FUND`, `QT_TUR_EJA_MED`, `QT_TUR_ESP`, `QT_TUR_ESP_CC`, `QT_TUR_FUND`, `QT_TUR_FUND_AF`, `QT_TUR_FUND_AI`, `QT_TUR_INF`, `QT_TUR_INF_CRE`, `QT_TUR_INF_PRE`, `QT_TUR_MED`, `QT_TUR_PROF`, `QT_TUR_PROF_TEC`

**Parcialmente mecânicas (regra 6).** As seis faixas de idade das matrículas (`QT_MAT_BAS_0_3`,
`QT_MAT_BAS_4_5`, `QT_MAT_BAS_6_10`, `QT_MAT_BAS_11_14`, `QT_MAT_BAS_15_17`, `QT_MAT_BAS_18_MAIS`) funcionam
como distorção idade-série. Ela acumula a reprovação e o abandono dos anos anteriores. Elas entram declaradas
assim, e a robustez S2r (E.4) mostra o resultado sem elas.

**Por etapa.** As 124 colunas são da escola e entram nas duas etapas. Coluna constante no universo da etapa (um
único valor não ausente, olhando só os preditores) sai mecanicamente daquela etapa, com contagem na tabela 0.

**Como as colunas chegam ao estudo.** O módulo `src/estendida/grupos/censo_bruto_v0.py` segue o contrato do
`src/estendida/grupos/README.md`: `NOME`, `COLUNAS` (a lista acima, na ordem alfabética) e `extrair()`. Ele
**não é ligado** no `ligados.txt`, então o dataset não muda. O estudo chama `extrair()` e junta o resultado ao
`dataset/escolas_rr_v0.2.0.csv` por (`ano`, `co_entidade`), com `how="left"` e `validate="m:1"` (regra 9). As
colunas da linha são as do Censo do **próprio ano t**.

### E.3 O que vale do estudo C sem mudança

Valem sem mudança:
- desfecho (`abandono_t`), unidade, etapas separadas, janela t = 2013–2018 e universo (C.2);
- regra dos 30 e das 10 escolas (C.3);
- referências Urbana e Estadual;
- `GroupKFold(n_splits=5)` por `co_entidade`, com as **mesmas dobras** do estudo C;
- alvo ÷ 100 e previsões de volta em pp, sem corte;
- `Ridge(alpha=1.0)`;
- MLP do exemplo do professor, com as 10 sementes;
- métricas MAE, RMSE e R², dentro da amostra e na validação cruzada agrupada;
- controle negativo com o mesmo critério (C.9).

As funções do `experimentos/fatores_2013_2018/fatores.py` são reutilizadas sempre que possível.

### E.4 Parte 1 — E1, associação

**Conjuntos de preditores, por etapa:**

| Conjunto | Preditores |
|---|---|
| **S0** | só `ano` (o modelo de referência da C.7) |
| **S1** | o conjunto do estudo C: `localizacao`, `dependencia`, as quatro `dim_*_prop` e `ano` |
| **S2** | S1 + as colunas da lista fechada (E.2) que não forem constantes na etapa |
| **S2r** | robustez: S2 sem as seis faixas de idade |

**Pipeline das colunas novas.** `SimpleImputer(strategy="median", add_indicator=True)` e depois
`StandardScaler()`, ajustados **só na parte de treino de cada dobra** (regra 5). As colunas de S1 seguem o
pipeline da C.7. Nenhuma transformação a mais (log, razão, teto). As colunas entram brutas, por decisão do
Gustavo (2026-11-20).

**Universo idêntico em S0, S1, S2 e S2r.** As linhas são as do estudo C. Ausente nas colunas novas é imputado
na dobra, e a linha não sai.

**Conferência de equivalência (antes de qualquer resultado novo).** S0 e S1, com linear e Ridge, devem reproduzir
o `r2_cv` e o `delta_r2_cv` do `experimentos/fatores_2013_2018/saida/05_r2.csv`, com diferença menor que 1e-6.
Se não reproduzirem, a execução **para**: é defeito de código. No MLP, a diferença é relatada e não para a
execução.

**O número que responde à E1, declarado agora:**
- é a diferença de R² da validação cruzada agrupada **S2 − S1**, na **Ridge**;
- como S0 é o mesmo, ela é igual a ΔR²(S2) − ΔR²(S1);
- a Ridge, e não a linear da C.7, é escolhida por estrutura, sem olhar resultado. Com cerca de 120 colunas
  correlacionadas, algumas somas exatas de outras (ex.: `QT_MAT_BAS_FEM` + `QT_MAT_BAS_MASC`), a regressão
  linear sem penalização fica mal condicionada;
- linear e MLP são relatados ao lado, sem veredito e sem troca de modelo pelo resultado (regra 7).

**Inferência:**
- bootstrap agrupado por escola sobre as **previsões fora-da-dobra já calculadas**, sem reajuste: 5.000
  reamostragens, semente **20261120**, as mesmas para S1 e S2;
- em cada reamostragem, recalculam-se o R² de S1 e o de S2 e guarda-se a diferença;
- IC 95% pelos percentis; p bilateral por `src/avaliacao/bootstrap.p_bootstrap`;
- no MLP (descritivo), calcula-se o R² de cada semente e tira-se a média.

**Família F8 = {AF, EM}** (a diferença S2 − S1 na Ridge), com Holm, α = 0,05.

**Margem prática: 0,02 de R².** É o mesmo valor do critério do controle negativo (C.9): a folga do ruído da
validação cruzada. Menos que isso não se distingue do ruído do próprio desenho.

**Vereditos**, nesta ordem:
1. **ACRESCENTA:** diferença ≥ 0,02 **e** p com Holm ≤ 0,05;
2. **NÃO ACRESCENTA:** limite superior do IC 95% (sem correção) abaixo de 0,02;
3. **INCONCLUSIVO:** qualquer outro caso.

**Controle negativo.** É a C.9 aplicada a S1 e S2: `abandono_t` embaralhado dentro de cada etapa e ano, com a
semente 20261115 da C.9. O critério continua ΔR² < 0,02 para cada modelo e conjunto. Ele roda **primeiro**. Se
reprovar, a execução para antes de qualquer resultado real (D.5).

### E.5 Parte 2 — E2, previsão de t+1

**Universo:** o da Etapa 4. Por etapa, escolas públicas (`rede_publica` = 1) com `abandono_tm1`, `abandono_t` e
`abandono_t1` não vazios, t = 2013–2018. `abandono_t` só delimita o universo e nunca entra em X.

**Divisão fixa:** treino t = 2013–2016 (desfechos 2014–2017); teste t = 2017–2018 (desfechos 2018–2019, **já
vistos**). Sem sorteio de linhas.

**Alvo:** `abandono_t1 / 100`. As previsões voltam a pp.

**Conjuntos:**

| Conjunto | Preditores |
|---|---|
| **A** | `abandono_tm1`, `reprovacao_tm1`, `variacao_abandono_defasada`, `localizacao`, `dependencia`, as quatro `dim_*_prop` |
| **A+** | A + a lista fechada (sem as constantes da etapa) |
| **B** | `localizacao`, `dependencia`, as quatro `dim_*_prop` (nenhuma variável de rendimento) |
| **B+** | B + a lista fechada (sem as constantes da etapa) |

- As dimensões entram em `_prop`, e não em `_zano` como na Etapa 4, pela decisão de 2026-11-14 (linha a linha).
- O Censo de t entra como já entravam as dimensões de t na classificação (bloco 3).

**Modelos:**
- régua **B1R_lag**: ordena por `abandono_tm1`;
- **B2**: `src/avaliacao/baselines.b2_mediana_estrato`;
- `Ridge(alpha=1.0)`;
- o **MLP do professor**, com as sementes 1 a 10.

Pipeline: numéricas com `SimpleImputer(median, add_indicator=True)` + `StandardScaler`; categóricas com
`OneHotEncoder(handle_unknown="ignore")`. Tudo ajustado só no treino.

**Métrica que decide: Recall@20%** sobre `alto_risco_t1`:
- em cada ano de teste, das escolas com `alto_risco_t1` = 1, a fração que está entre os 20% do topo da
  ordenação;
- empates pelo valor esperado (`src/avaliacao/metricas.prob_topk`);
- o valor é a média simples dos dois anos de teste.

MAE, RMSE e R² são descritivos.

**Inferência:**
- bootstrap agrupado por escola (`src/avaliacao/bootstrap.Agrupado`), 5.000 reamostragens, semente
  **20261120**, as mesmas para todos;
- no MLP, a métrica de cada semente em cada reamostragem, e depois a média.

**Famílias (Holm dentro de cada uma, α = 0,05):**

| Família | Diferença no Recall@20% | Testes |
|---|---|---|
| **F9** | Ridge A+ − régua; MLP A+ − régua | 2 modelos × 2 etapas = 4 |
| **F10** | Ridge B+ − B2; MLP B+ − B2 | 2 modelos × 2 etapas = 4 |

**Vereditos:** a mesma leitura da classificação (`src/avaliacao/classificacao.leitura`, margem +0,10 no
Recall@20%):
- **GANHO:** diferença > 0 e p Holm ≤ 0,05;
- **SEM GANHO PRÁTICO:** limite superior do IC abaixo de +0,10;
- **INCONCLUSIVO:** o resto.

**Descritivo, com IC e sem veredito:**
- A+ − A e B+ − B (o que o Censo acrescenta ao mesmo modelo);
- Ridge − MLP;
- as métricas de valor.

### E.6 Importância por permutação (descritiva)

- Feita na Parte 1, conjunto S2, para Ridge e MLP, à maneira da C.8: fora da dobra, `n_repeats = 20`, semente
  20261120.
- Calculada por coluna e por bloco.
- Os blocos são os da E.2 (prédio e serviços, oferta e turno, escola indígena, equipamentos, docentes,
  matrículas, turmas e salas) mais os do estudo C (território, rede, infraestrutura e ano, este só relatado).
- A permutação em bloco usa o **mesmo** sorteio de linhas para todas as colunas do bloco. É feita na coluna bruta,
  antes do pipeline, e o indicador de ausente acompanha.
- Nenhuma coluna entra, sai ou recebe veredito por importância. A ordem é descrição, e o ranking é o roteiro da
  limpeza seguinte.

### E.7 Expectativas registradas antes de rodar

- **Superar a régua é improvável.** Nenhum modelo a superou na classificação (seção A) nem na Etapa 2
  (`docs/BASELINE.md`). Onde as colunas novas podem aparecer é na E1 e na F10 (sem histórico).
- **No EM**, cerca de 120 colunas para algumas centenas de escolas-ano é pouco dado por coluna. Uma diferença
  S2 − S1 negativa na validação cruzada é possível e seria resultado, não defeito.
- **As colunas estão brutas.** Problemas já conhecidos ficam dentro delas, como as turmas multisseriadas contadas
  como anos finais (boletim de saúde do G1, 2026-11-20) e escolas que mudam de série entre os anos. O resultado é o da versão 0, antes da limpeza.

### E.8 O que a execução grava

Código em `experimentos/censo_bruto_v0/estudo_e.py`. Ele lê o dataset v0.2.0, o cache do Censo, por meio do
grupo, e as funções de `src/` e do estudo C, e não escreve fora da própria pasta. Recusa rodar se `saida/`
existir (D.1).

Ordem de execução:
1. o filtro e a tabela 0;
2. o controle negativo, que pode parar a execução;
3. a equivalência com o estudo C, que pode parar a execução;
4. a Parte 1;
5. a Parte 2.

Tudo é calculado em memória e gravado no fim. Se a execução parar, grava só o que levou à parada.

| Arquivo | Conteúdo |
|---|---|
| `00_filtro.csv` | as colunas da tabela escola com o motivo de cada uma (E.2) |
| `01_universo.csv` | escolas e escolas-ano por etapa e ano, nas duas partes; colunas constantes retiradas por etapa |
| `02_controle_negativo.csv` | o controle (E.4): passou ou parou |
| `03_equivalencia_c.csv` | S0 e S1 contra o `05_r2.csv` do estudo C |
| `04_r2.csv` | Parte 1: S0, S1, S2 e S2r × modelo × etapa, com MAE, RMSE e R² dentro e na validação cruzada, ΔR², média e desvio nas sementes |
| `05_f8.csv` | a diferença S2 − S1 (Ridge, F8: IC, p, p Holm, veredito) e as mesmas diferenças da linear e do MLP, descritivas |
| `06_permutacao.csv` | importância por coluna e por bloco, com IC |
| `07_previsao_metricas.csv` | Parte 2: métricas por etapa × conjunto × modelo, com IC |
| `08_previsao_testes.csv` | F9 e F10 com vereditos; diferenças descritivas |
| `RELATORIO.md` | gerado por código, só com números destes arquivos, e com as ressalvas: exploratório, anos já vistos, colunas brutas, desvio da B.6 |

Cada CSV traz na primeira linha o commit, o branch, o sha256 do dataset e a data, como no estudo C. As saídas
entram no git no pull request da execução (seção D).

### E.9 O que este estudo responde e o que não responde

- **Responde:** se as colunas brutas do Censo que passam num filtro mecânico de saúde aumentam o quanto se
  explica da diferença de abandono entre escolas (E1), e se melhoram a lista de risco do ano seguinte contra a
  régua e contra a B2 (E2), na versão 0, antes da limpeza.
- **Não responde:**
  - o peso de cada coluna (nenhuma coluna nova recebe veredito);
  - causa;
  - qualquer coisa sobre 2025, que fica fechado para o teste limpo;
  - se os dados limpos dariam outro resultado. Isso é o trabalho seguinte, guiado pela qualidade do dado. A
    métrica nunca decide qual coluna fica (regra 7). O desempenho só volta a ser medido em marcos com protocolo
    próprio.

---

## F. Baseline sintética da previsão de t+1 — a metodologia recupera o que foi plantado?

**Estado: escrito em 2026-12-12, antes de rodar os cenários *parelho* e *difícil* (B2, #38) e a série de janelas
(B4, #40).** Esses cenários ainda não existem no `sintetico.py` (B1, #37). O cenário *fácil*, o gerador atual, já
foi rodado: pelo `rodar.py --modo sintetico` (#22), pelo diagnóstico do Random Forest (#39) e pela rede do PR #49
(#41). O que foi visto nele está declarado na F.5 e no `docs/DECISOES.md` (2026-12-12).

**Nenhum dado real entra nesta seção.** Os anos dos pares sintéticos têm os nomes dos anos reais só para que o
mesmo código rode nos dois. Nenhum desfecho real é lido, e a regra 10 sobre os anos de teste não é tocada. O modo
real do `rodar.py` continua bloqueado (`PROTOCOLO_CONGELADO`).

### F.1 O nome: "baseline sintética" não é "régua"

- **Baseline sintética** é o caso de teste do **método**. São dados gerados com uma resposta conhecida (o
  gabarito), nos quais se mede se a cadeia modelos → permutação → rede → grau ponderado acha as variáveis
  plantadas. Ela não diz nada sobre as escolas de Roraima.
- **Régua** é a comparação obrigatória da **previsão**: a B1R_lag do `docs/BASELINE.md`, o abandono de t−1, que o
  `modelos.py` chama de persistência. Ela continua sendo a referência de MAE em todas as tabelas, também no
  sintético.

No artigo e nos relatórios, as duas palavras não se trocam. "Baseline", sozinha, não se usa.

### F.2 Perguntas

- **F-a (conjunto).** A rede liga cada algoritmo às variáveis plantadas e a nenhuma outra?
- **F-b (topo).** As plantadas ocupam as primeiras posições do grau ponderado?
- **F-c (ordem).** O grau ponderado segue a ordem dos efeitos verdadeiros, e não só o conjunto?
- **F-d (previsão).** Descritiva: o MAE de cada algoritmo contra a persistência em cada cenário (B2).

### F.3 Os cenários, fixados antes

Em todos os cenários entram as mesmas **7 preditoras**: **3 plantadas** (`abandono_tm1`, `localizacao`,
`dim_iib_prop`) e **4 de ruído** (`reprovacao_tm1`, `dim_idp_prop`, `idp_biblioteca`, `iep_internet`), com os
nomes do `sintetico.py`. A rede continua 4 × 7, e o gabarito, 4 × 3.

**O efeito padronizado** de uma variável é o desvio-padrão da parcela que ela soma ao abandono de t+1, nos pares
gerados com a semente de geração 0, em pontos percentuais. Vale para efeito linear (|coeficiente| × DP da variável)
e para efeito não linear. O ruído tem efeito padronizado 0. O `gabarito.csv` (B1) grava esse valor, calculado por
código.

| | *fácil* | *parelho* | *difícil* |
|---|---|---|---|
| Gerador | o atual, sem mudança | linear | um efeito não linear |
| Efeito-alvo de `abandono_tm1` | o que o atual der | ≈ 1,1 | ≈ 0,65 |
| Efeito-alvo de `localizacao` (Rural) | o que o atual der | ≈ 0,85 | ≈ 0,45 |
| Efeito-alvo de `dim_iib_prop` | o que o atual der | ≈ 0,6 (linear, negativo) | ≈ 0,85 (só abaixo de 0,6, ver abaixo) |
| DP do ruído do desfecho | 2 | 3 | 4 |
| Ruído correlacionado com plantada | não | `dim_idp_prop` com `dim_iib_prop`, ρ ≈ 0,5 | o do *parelho* com ρ ≈ 0,7, e `reprovacao_tm1` com `abandono_tm1`, ρ ≈ 0,5 |
| Ordem verdadeira das plantadas | a que o `gabarito.csv` der | `abandono_tm1` > Rural > `dim_iib_prop` | `dim_iib_prop` > `abandono_tm1` > Rural |

- **Fácil** fica como está, para comparação com tudo o que já rodou.
- **Parelho:** os três efeitos são diferentes entre si e próximos, e o ruído do desfecho é maior que no *fácil*. A
  correlação entre `dim_idp_prop` e `dim_iib_prop` é entre preditores: a `dim_idp_prop` continua sem efeito
  próprio. É a armadilha mais comum dos rankings de importância.
- **Difícil:** efeitos menores, ruído maior, duas armadilhas de correlação e um efeito não linear. A
  `dim_iib_prop` só pesa abaixo de 0,6, como `+b · max(0, 0,6 − dim_iib_prop) / 0,6` (menos infraestrutura,
  mais abandono, no mesmo sentido do efeito linear dos outros cenários; sinal corrigido em 2026-12-14, antes de
  qualquer modelo no *difícil*, `docs/DECISOES.md`), então a Ridge não o
  representa inteiro e as florestas e as MLPs podem discordar dela. A ordem verdadeira muda de propósito: a
  plantada de maior efeito deixa de ser o `abandono_tm1`.
- **Os coeficientes de partida**, de uma simulação só do gerador, sem modelo: *parelho* com 0,3 no
  `abandono_tm1`, 1,8 em Rural e −3 na `dim_iib_prop`; *difícil* com 0,15 no `abandono_tm1`, 1,0 em Rural e b = 5.
- **Calibração permitida, antes de qualquer modelo.** O B1 confere, com a semente de geração 0, se cada efeito
  padronizado está a até 10% do alvo e se a ordem verdadeira é a da tabela. Se não estiver, ajusta só os
  coeficientes, olhando só o gerador, e registra os coeficientes finais no `docs/DECISOES.md`. Essa é uma
  propriedade do gerador, não do método. **Depois que qualquer modelo rodar num cenário, nenhum número do gerador
  daquele cenário muda.**
- O resto do gerador (120 escolas, anos t de 2009 a 2024, fração rural, vazios nas duas colunas de ruído,
  truncamento em [0, 100] com uma casa decimal) é o do `sintetico.py` atual, em todos os cenários.

**Todos os cenários são reportados**, inclusive se o método falhar no *difícil*. Esse é um resultado esperado
como possível, não um defeito.

### F.4 O gabarito

- **Com histórico:** 7 variáveis em X, 3 plantadas. A rede ideal liga os 4 algoritmos às 3 plantadas e a nenhuma
  outra variável: **4 × 3 = 12 arestas**.
- **Sem histórico:** sai o `abandono_tm1` (`modelos.py`), e ficam 6 variáveis em X, 2 plantadas: **4 × 2 = 8
  arestas**.
- O `gabarito.csv` (B1) tem uma linha por variável: `variavel`, `efeito_verdadeiro` (coeficiente ou parâmetro do
  gerador), `efeito_padronizado` (F.3), `plantada` (0/1). Ele é gravado junto com os pares de cada cenário.

### F.5 A regra de aresta

**O que já foi visto.** Na rede média do *fácil*, com histórico, saíram muito mais arestas que as 12 do gabarito,
a ponto de a rede ficar perto de completa, com todo algoritmo ligado a quase toda variável (`arestas.csv` do
`rodar.py --modo sintetico` no branch do PR #49). Com a regra do `redes.py` (#20), "peso > 0 depois de truncar a
média das sementes", uma aresta da rede média existe se existir em **pelo menos um** recorte. Uma variável de
ruído com ΔMAE médio positivo por acaso, em qualquer um dos recortes, vira aresta, e quanto mais recortes, mais
perto se chega da rede completa. É uma regra que depende do número de recortes, não do sinal.

**A regra, fixada agora e justificada pelo método, não por essa contagem:**

1. **Numa rede de um recorte**, há aresta algoritmo → variável quando o ΔMAE é **> 0 em todas as 5 sementes de
   permutação** (`importancias.SEMENTES_PERMUTACAO`). Daí o peso truncado também é > 0. Uma variável que o modelo
   não usa tem ΔMAE em torno de 0, com sinal que muda de semente para semente. Exigir o mesmo sinal nas 5 é um
   teste de sinal sobre o ruído da permutação, sem limiar escolhido a olho.
2. **Na rede média**, há aresta quando ela existe em **mais da metade** dos recortes daquela etapa × histórico,
   pela regra 1. Assim o número de arestas não cresce com o número de recortes.
3. **O peso não muda.** O peso da aresta continua o do #20 (média, truncamento, normalização), e o grau ponderado
   e os rankings do #21 continuam os mesmos. A regra só define **quais arestas existem**: grau simples, precisão,
   cobertura e as arestas desenhadas nas figuras. Um peso > 0 sem aresta aparece no mapa de calor e na tabela, e
   não aparece como aresta.

**O que se reporta das duas regras.** O `arestas.csv` traz a contagem pela regra antiga (peso > 0) **e** pela
nova, lado a lado, em todos os cenários. No *fácil*, a regra antiga é o que já foi visto. Nos outros, as duas
saem juntas da mesma execução. A conclusão usa só a regra nova.

### F.6 As medidas de acerto do método

Calculadas por rede (semente de geração × recorte × etapa × histórico) e na rede média de cada semente de
geração. Saem no `acerto_metodo.csv` (B2), uma linha por rede:

- **precisão** = arestas verdadeiras / arestas observadas; **cobertura** = arestas verdadeiras / arestas
  esperadas (F.4), pela regra da F.5;
- **`plantadas_no_topo`**: 1 se as k plantadas do modelo ocupam as k primeiras posições do grau ponderado. Empate
  na fronteira conta como fora (a definição do PR #49). Ao lado, a posição de cada plantada;
- **Spearman** entre o grau ponderado e o efeito padronizado verdadeiro, nas variáveis do modelo (7 com
  histórico, 6 sem). As de ruído empatam em 0 e entram com a posição média;
- **`ordem_correta`**: 1 se as plantadas aparecem, no grau ponderado, na ordem do efeito padronizado verdadeiro.

O MAE, o RMSE e o R² de cada algoritmo contra a persistência saem no `metricas.csv`, descritivos (F-d).

### F.7 O critério de "funciona", escrito antes

**O critério que decide** vale para o cenário *parelho*, com histórico, AF e EM separados: `plantadas_no_topo` =
1 em **pelo menos 80%** das redes por recorte, juntando as 5 sementes de geração.

**Os critérios que qualificam**, nas mesmas redes:
- Spearman mediano **≥ 0,7**;
- cobertura mediana **= 1** e precisão mediana **≥ 0,75**. Com 12 arestas esperadas, isso admite até 4 arestas
  falsas.

**Veredito, por etapa:**
- **FUNCIONA:** o critério que decide e os dois que qualificam são atendidos;
- **FUNCIONA EM PARTE:** o critério que decide é atendido e algum dos que qualificam não é;
- **NÃO FUNCIONA:** o critério que decide não é atendido.

**Nos outros casos:**
- **Fácil:** funciona como teste de sanidade. Se o critério que decide falhar no *fácil*, a suspeita é de defeito
  na cadeia: a execução para, a causa fica registrada no `docs/DECISOES.md` e a correção segue a seção D.3.
- **Difícil:** o mesmo veredito é calculado e reportado. A falha é resultado, não defeito.
- **Sem histórico:** o mesmo veredito, com k = 2, em todos os cenários, reportado ao lado.
- **Fora do veredito:** a `ordem_correta` e os resultados por algoritmo são reportados, descritivos.

Os limiares (80%, 0,7, 0,75) são julgamento, fixado aqui. Nenhum deles muda depois de visto o *parelho*.

### F.8 Série de janelas (B4)

- **Janela deslizante de k anos de treino**, com **k = 1, 2, 3, 4 e 5**, ao lado da expansiva que já existe
  (`recortes.py`). O 5 é o teto da faixa de 3 a 5 anos que o professor deu. O 1 e o 2 entram porque a série da
  reunião de 03/12 pede "um ano com um, 2 com 1".
- **A regra de tempo é a do `recortes.py`: folga de 1 ano.** Para validar t_v → t_v + 1, o treino só usa pares
  com `ano_alvo` ≤ t_v − 1 (ano t ≤ t_v − 2). O texto da issue #40 ("ano-alvo ≤ t_v") corresponde à folga 0, que
  só existe como sensibilidade, rotulada como limite superior.
- **Os mesmos anos de validação para todo k:** os t_v em que a janela de 5 anos cabe. No sintético (t de 2009 a
  2024), isso dá t_v de 2015 a 2023. Assim todas as janelas são medidas nas mesmas linhas. O t = 2024 continua
  trancado.
- **O que se reporta:** MAE por algoritmo × k × t_v × etapa × histórico (`serie_janelas.csv`), a persistência
  como referência, e as medidas da F.6 por k.
- **Escolha da janela:** a série descreve. Ela não escolhe a janela da execução real. Se a janela da execução
  real mudar, a mudança vai para este protocolo antes, justificada pelo método.
- **Dados reais:** só no modo embaralhado, até o protocolo da execução real ser congelado.

### F.9 Sementes

- **Geração dos pares:** 0, 1, 2, 3 e 4. Cada semente gera um conjunto de pares e roda a cadeia inteira.
- **Modelo:** 0 (`random_state` do `modelos.py`), uma por geração, como no contrato.
- **Permutação:** 0 a 4 (`importancias.SEMENTES_PERMUTACAO`).

Nenhuma semente é trocada, acrescentada ou retirada depois de ver um resultado.

### F.10 O que fica com cada issue

| Issue | O que faz com esta seção |
|---|---|
| B1 (#37) | `gerar_pares(cenario=...)` com a F.3, a calibração permitida e o `gabarito.csv` (F.4) |
| R4 (#41, PR #49) | a regra de aresta da F.5 no `redes.py`, com as duas contagens no `arestas.csv` |
| B2 (#38) | roda os três cenários com as sementes da F.9 e grava `acerto_metodo.csv` (F.6) e os vereditos (F.7) |
| B4 (#40) | a série da F.8 |

O `rodar.py` grava as saídas da baseline em `experimentos/previsao_t1/saida/sintetico/`, uma pasta por cenário.

### F.11 Expectativas registradas antes de rodar

- **No *fácil*,** o critério que decide deve passar: as plantadas já ficam no topo em todas as redes (#39).
- **No *parelho*,** a armadilha `dim_idp_prop` × `dim_iib_prop` pode dividir a importância entre as duas.
  Aresta falsa na `dim_idp_prop`, sobretudo no Random Forest, é possível.
- **O Random Forest com `max_features=1.0`** concentra o peso na variável que entra primeiro nas árvores (#39).
  Isso pode baixar o Spearman e a `ordem_correta`. A configuração dele não muda por causa disto (decisão do B3).
- **No *difícil*,** é provável que a Ridge subestime a `dim_iib_prop` (efeito não linear) e que a ordem saia
  errada em parte das redes.

### F.12 O que esta seção responde e o que não responde

- **Responde:** se, em dados com resposta conhecida, a cadeia do projeto recupera as variáveis plantadas (o
  conjunto, o topo e a ordem), e em que nível de dificuldade ela deixa de recuperar.
- **Não responde:**
  - nada sobre as escolas de Roraima;
  - se os dados reais se parecem com algum dos cenários;
  - causa;
  - qual algoritmo é "melhor" para os dados reais.

  Funcionar no sintético é condição necessária para ler a rede dos dados reais, não suficiente.

---

## G. Execução real da previsão de t+1 — a cadeia validada aplicada às escolas de Roraima

Escrito **antes** de rodar com o desfecho verdadeiro (issue #46), em 2026-12-14, sobre a cadeia que a seção F
validou: modelos → importância por permutação → rede algoritmo × variável → grau ponderado. O modo `real` do
`rodar.py` só é liberado (`PROTOCOLO_CONGELADO = True`) por uma entrada no `docs/DECISOES.md` depois que esta seção
for revisada e estiver no `main`. A execução é única (seção D).

### G.1 Perguntas

1. **Previsão:** algum algoritmo prevê o abandono da etapa em t+1 melhor que a persistência (repetir o abandono de
   t−1, o último publicado)? Com histórico e sem histórico, no AF e no EM.
2. **O que as outras variáveis acrescentam:** sem o histórico de abandono, os modelos ainda batem a persistência?
3. **Consenso:** em quais variáveis os quatro algoritmos se apoiam juntos (grau ponderado), e o ranking pelo grau
   concorda com o de Borda e o da média das posições (`rankings.py`)?
4. **Estabilidade:** o ranking muda entre recortes, entre janelas (expansiva e deslizante de k anos) e entre as
   etapas?
5. **Confirmação:** no teste final (t = 2024, desfecho de 2025, nunca visto), o que se viu nos recortes se mantém?

### G.2 Dados e preditores

- **Pares:** o `pares.csv` gerado pelo `dados.py` (#17) a partir do `dataset/escolas_rr_v0.2.0.csv`, validado pelo
  `contrato.validar_pares`. O sha256 do dataset vai na primeira linha de cada saída (seção D).
- **Preditores: todas as colunas que o contrato aceita** (`contrato.preditores`), sem corte adicional. São as
  "explicativas" do dicionário, menos as `_zano` (regra 5), as taxas de t (nunca preditoras) e o `abandono_tm2`
  (redundância exata). A lista sai do `colunas_pares.csv` e não é escrita aqui à mão. Decisão do grupo
  (Gabriela, 2026-12-14): não cortar por redundância, para não escolher variável antes de ver a rede (regra 7).
  **Consequência declarada:** os itens de infraestrutura, as dimensões `dim_*_prop` que os resumem e o `iie_prop`
  que resume as dimensões entram juntos. É a armadilha do cenário *difícil* (ruído correlacionado), onde o método
  não recuperou as plantadas. A leitura da G.7 leva isso em conta.
- **Sem histórico:** saem as colunas de `contrato.HISTORICO`, como no sintético.
- **Etapas:** AF e EM, sempre separadas.
- **Ausentes:** imputação pela mediana do treino com indicador de ausência, dentro do `Pipeline` (regras 5 e 8).
  Nenhuma linha sai por ausência de preditor.

### G.3 Recortes

- **Janela expansiva (principal):** a do `recortes.gerar_recortes`, com folga 1 e `MIN_ANOS_TREINO`, em todos os
  t_v disponíveis antes do teste final.
- **Janela deslizante (descritiva):** a do `recortes.gerar_recortes_deslizantes`, k = 1 a 5, folga 1, nos t_v em
  que a janela de 5 anos cabe (a F.8). Ela descreve a sensibilidade à janela e **não escolhe** a janela de nada,
  nem a do teste final.
- **Anos já vistos:** os desfechos dos recortes de validação vão até 2024 e incluem os já usados como teste
  (2016–2019 e 2021–2024). O que sai deles é exploratório: descreve, não escolhe (regra 10). Os anos de 2020 e 2021
  (pandemia) ficam como estão e são relatados como os outros.

### G.4 O teste final (t = 2024 → 2025), uma vez só

- **Treino:** janela expansiva, todos os pares com `ano_alvo` ≤ 2023 (t ≤ 2022), pela mesma folga 1.
- **Avaliação:** os pares de t = 2024, uma vez, com os mesmos quatro algoritmos, com e sem histórico, nas duas
  etapas, e a persistência ao lado. Importância por permutação e rede iguais às dos recortes.
- **Nada é ajustado entre os recortes e o teste final.** Hiperparâmetros, preditores, regra de aresta e sementes
  são os desta seção. O `recortes.py` continua recusando o t = 2024 em qualquer recorte: o acesso ao teste final é
  uma função própria, usada só pelo modo `real`.

### G.5 Configuração fixa

- **Algoritmos:** `ridge`, `random_forest`, `mlp_professor` e `mlp_64_32`, com a configuração do `modelos.py`
  (decisão do B3: o Random Forest não muda).
- **Sementes:** modelo 0; permutação 0 a 4 (`importancias.SEMENTES_PERMUTACAO`). Os dados reais não têm semente de
  geração.
- **Rede:** a do `redes.py`, com a regra de aresta da F.5 (ΔMAE > 0 nas cinco sementes de permutação no recorte; na
  rede média, aresta em mais da metade dos recortes) e as duas contagens lado a lado.
- **Consenso:** grau ponderado, Borda e média das posições (`rankings.py`), para todas as variáveis.

### G.6 Controle negativo (roda primeiro; pode parar a execução)

O modo `embaralhado` do `rodar.py`, nos mesmos pares e com os mesmos preditores: o desfecho de t+1 é embaralhado
dentro de cada ano × etapa e a cadeia roda nos recortes da janela expansiva, com as sementes de modelo do
`SEMENTES_EMBARALHADO`. **Critério, o do `verificar_embaralhado`:** nenhum algoritmo × histórico supera a média do
treino por mais de `LIMIAR_EP` erros-padrão, em MAE ou RMSE. Se algum superar, **a execução para** antes de
qualquer modelo com o desfecho verdadeiro, e a causa é investigada e registrada no `docs/DECISOES.md` (seção D,
item 5). O teste final não entra no controle.

### G.7 Leitura, fixada antes

- **Previsão (G.1, 1 e 2):** um algoritmo "bate a persistência" num recorte quando o MAE dele é menor nas mesmas
  linhas (`supera_persistencia`). Relata-se a fração de recortes em que bate, por algoritmo × histórico × etapa,
  e o resultado do teste final. Bater a persistência nos recortes e não no teste final é relatado como está.
- **Consenso (G.1, 3):** o ranking pelo grau ponderado é relatado para **todas** as variáveis, inclusive as de
  grau zero (regra 7), ao lado de Borda e da média das posições. Pode ser ordenado pelo grau.
- **O que o ranking não diz:** que a variável causa abandono, ou que uma variável fora do topo não importa. Pelo
  *difícil*, quando variáveis correlacionadas entram juntas, a importância pode se dividir entre elas ou ir para
  uma só, e prever bem não garante recuperar as variáveis certas. Por isso:
  - variáveis da mesma família (os itens de uma dimensão, a dimensão e o `iie_prop`) são lidas **juntas**: o que
    se afirma é sobre a família, não sobre qual item dela ficou no topo;
  - o grau é lido como "em que os modelos se apoiam para prever", nunca como fator independente.
- **Estabilidade (G.1, 4):** relata-se o ranking por recorte, por janela e por etapa. Uma variável no topo em só
  uma janela ou uma etapa é relatada como instável.
- **Funcionar no sintético é necessário, não suficiente** (F.12). O relato diz que o método funcionou no *fácil*,
  em parte no *parelho* e não no *difícil*, e que nada mostra a qual deles os dados reais se parecem.

### G.8 Expectativas registradas antes de rodar

- O histórico de abandono deve concentrar o grau com histórico, e a persistência deve ser difícil de bater, mais
  no EM, que tem menos escolas.
- Sem histórico, é provável que nenhum algoritmo bata a persistência na maior parte dos recortes.
- Entre as variáveis de infraestrutura, espera-se a importância espalhada entre itens e dimensões correlacionadas,
  com rankings instáveis entre recortes.
- O Random Forest com `max_features=1.0` deve concentrar peso numa variável de cada família (F.11).

### G.9 O que a execução grava

Em `experimentos/previsao_t1/saida/real/`: `controle_negativo/` (as saídas do embaralhado), `expansiva/`,
`deslizante/` e `teste_final/`, cada uma com `metricas.csv`, `importancias.csv`, `redes.csv`, `redes_media.csv`,
`graus.csv`, `rankings.csv` e as figuras. O script recusa rodar se a pasta já existir. As saídas entram no git no
pull request da execução, congeladas (seção D).

### G.10 O que esta seção responde e o que não responde

- **Responde:** se a previsão do abandono do ano seguinte bate a persistência nas escolas de Roraima, com e sem
  histórico, e em quais variáveis os algoritmos concordam, nos recortes e no teste final de 2025.
- **Não responde:** causa; o efeito de mudar uma variável; se os dados reais se parecem com algum cenário
  sintético; qual algoritmo é "melhor" em geral.

---

## H. Refinamentos da leitura da previsão de t+1 (reunião de 14/12)

Cada subseção pertence a uma issue e é escrita no pull request dela, antes de rodar. **No real, tudo aqui é
exploratório:** as saídas da seção G já foram vistas. Nenhuma saída de `saida/real/` é regravada e nenhum modelo é
ajustado de novo com o desfecho real.

### H.1 Ranking com peso pela posição (issue #61)

**Por quê.** Na reunião de 14/12, o professor descreveu o peso da aresta pela **posição** da variável em cada
algoritmo, e não pelo tamanho do ΔMAE. É um agregador a mais, ao lado do grau ponderado, de Borda e da média das
posições; não substitui nenhum deles.

**Definição.** Em cada rede (recorte × etapa × histórico do `redes.csv`) e em cada algoritmo dela:
- entram só as **n** variáveis com `importancia_truncada` > 0 (o ΔMAE médio das sementes de permutação, truncado em
  zero, a mesma coluna de onde sai o `peso`);
- elas são ordenadas pela `importancia_truncada`, da maior para a menor. A de posição p recebe **(n − p + 1)/n**: a 1ª
  recebe n/n, a 2ª (n − 1)/n, …, a última 1/n;
- **empate** (o mesmo valor de `importancia_truncada` no arquivo): as variáveis empatadas dividem a posição média, e o
  peso sai da mesma fórmula com essa posição;
- as outras variáveis (importância truncada 0) recebem 0. Um algoritmo sem nenhuma variável > 0 dá peso 0 a todas;
- **agregador `grau_posicao`:** a soma desses pesos por variável, entre os algoritmos da rede. Vai de 0 a
  `n_algoritmos`. Maior é melhor.

A regra de aresta da F.5 não entra, como não entra no grau ponderado. A diferença entre os dois é declarada aqui: o
grau ponderado olha o tamanho do ΔMAE; o `grau_posicao`, só a ordem. Uma variável com ΔMAE pequeno, mas > 0, ainda
recebe 1/n de cada algoritmo.

**Saída.** `rankings_posicao.csv`, nas colunas do `rankings.csv` (`COLUNAS_RANKINGS` do `rankings.py`) e com a mesma
regra de posição (valores iguais ficam com a mesma posição, a menor delas), com todas as variáveis da rede, inclusive
as de valor 0 (regra 7). Como na H.4, o valor é arredondado em 12 casas decimais antes da posição, para que somas
iguais empatem apesar do erro de ponto flutuante. Onde roda e como é lido: ver o fim da H.4.

### H.2 Redes e ranking separados por janela (issue #62)

**Por quê.** A rede média que a execução real gravou na deslizante (`saida/real/deslizante/redes_media.csv`, as linhas
`media` do `graus.csv` e as figuras da mesma pasta) junta numa rede só os recortes de k = 1 a 5. São janelas de
treino diferentes, e a média entre elas não descreve nenhuma. Esses arquivos estão congelados (seção D): continuam
no git e **não são lidos como resultado**.

**Definições.**
- **Janela** é a expansiva, o teste final ou a deslizante de um k. O k sai do id do recorte
  (`deslizante_k3_2015` é da janela k = 3).
- **Rede média de uma janela:** a média dos pesos só nos recortes daquela janela, por etapa × histórico. A aresta
  segue a F.5 aplicada dentro da janela (existe em mais da metade dos recortes **dela**).
- **Ranking de uma janela:** o grau ponderado das variáveis na rede média da janela, com todas as variáveis,
  inclusive as de grau zero (regra 7). Empate no grau: ordem do nome.
- **No sintético,** além de não misturar os k, não se misturam as sementes de geração: há uma rede média por semente
  de geração × k, como na baseline (F.9), em cada cenário, com a folga 1 (a série principal da F.8). As plantadas
  aparecem marcadas. O critério da F.7 não é reaplicado a essas redes: elas são descritivas.

**Entradas.** No real, o `redes.csv` congelado da expansiva, da deslizante e do teste final. No sintético, as redes de
cada recorte da série de janelas, pelo desenho da F.8 e da F.9, sem mudança.

**Leitura, fixada antes.**
- Relata-se, por etapa × histórico, o ranking de k = 1 a 5 e o da expansiva, lado a lado. Uma variável no topo em só
  uma janela é relatada como instável (G.7).
- Vale a leitura por família da G.7.
- **As janelas não usam os mesmos anos de validação:** a deslizante só entra nos t_v em que a janela de 5 anos cabe, e
  a expansiva também valida em anos anteriores. Os cinco k são comparáveis entre si; uma diferença entre a expansiva
  e um k pode vir dos anos, e não do tamanho da janela. O número de recortes de cada rede fica ao lado dela.
- A série descreve e **não escolhe** janela (F.8, G.3).

### H.3 Erro de cada ranking contra o gabarito sintético, por janela (issue #63)

**Pergunta.** O ranking de consenso (a centralidade: o grau ponderado) erra menos que o ranking de cada um dos quatro
algoritmos sozinho? Só o sintético responde, porque só nele existe o ranking verdadeiro (`sintetico.gabarito`).

**Definições.** Tudo é por rede (cenário × semente de geração × recorte × etapa × histórico), só com as variáveis
daquele modelo.
- **Posição verdadeira:** a ordem decrescente do `efeito_padronizado`. Empates ficam com a posição média; é o caso das
  variáveis de ruído, todas com efeito 0.
- **Posição dada por um algoritmo** (`so_<algoritmo>`): a ordem decrescente do próprio peso na rede, com a posição média
  nos empates.
- **Posição dada por um agregador** (`grau_ponderado`, `borda`, `media_posicoes` e qualquer outro que esteja num
  `rankings*.csv` da pasta): a do arquivo, com os empates refeitos para a posição média. O `rankings.csv` usa a menor
  posição nos empates, e isso daria erro a um ranking que empata o que está mesmo empatado.
- **Erro do ranking:** o MAE e o RMSE entre a posição dada e a verdadeira, sobre as variáveis do modelo. **Não é o erro
  da previsão do abandono.**
- **Janela:** a da H.2, k = 1 a 5 (série de janelas, folga 1) e a expansiva (baseline sintética).

**O piso não é zero.** Um ranking que acerta as plantadas mas ordena o ruído erra um pouco, porque o gabarito empata o
ruído. Um ranking que dá peso zero a todo o ruído chega a zero. A regra é a mesma para todos os rankings.

**Critério, escrito antes de calcular qualquer erro.** Num grupo (cenário × janela × etapa × histórico), um agregador
**vence** um algoritmo quando as duas condições valem:
1. o MAE médio dele, entre as redes do grupo, é menor que o do algoritmo;
2. o **placar** dele é de pelo menos **60%**: a fração das redes em que o MAE dele é menor, com o empate valendo meio.

**Veredito:** MELHOR QUE OS QUATRO, se vence cada um dos quatro algoritmos; EM PARTE, se vence de um a três; NÃO É
MELHOR, se não vence nenhum.

**O caso que decide** é o do `grau_ponderado` no *parelho*, com histórico, na expansiva, AF e EM separados, como na F.7.
Os outros cenários, janelas, o caso sem histórico e os outros agregadores saem ao lado, com o mesmo critério. O RMSE é
relatado com o placar dele e **não decide**. Os 60% são julgamento, fixado aqui, e não mudam depois do resultado.

**O que já se sabia.** As medidas da F.6 do grau ponderado nessas mesmas redes já foram vistas (B2, B4 e H.2). O erro
dos rankings e a comparação com cada algoritmo, não.

**Limites.** As redes de um grupo não são independentes (recortes da mesma semente de geração dividem anos de treino):
o placar descreve, não é um teste estatístico. A expansiva tem mais anos de validação que a deslizante, então a
comparação entre ela e um k vale menos que a comparação entre os rankings dentro da mesma janela. O resultado é sobre
o método no sintético e não diz qual ranking está certo nos dados reais (F.12).

### H.4 Outras centralidades: grau não ponderado, PageRank, autovetor e betweenness (issue #65)

**Por quê.** Na reunião de 14/12, para evitar o questionamento de quem revisar, o grupo pediu outras centralidades
além do grau ponderado. Elas são agregadores a mais e não substituem nenhum.

**A rede.** A mesma rede bipartida de cada recorte × etapa × histórico do `redes.csv`: nós dos algoritmos e das
variáveis, não direcionada, com uma ligação algoritmo–variável de peso igual à coluna `peso` quando ela é > 0 (peso 0
é ausência de ligação). Como no grau ponderado, a regra de aresta da F.5 não filtra as centralidades ponderadas; só o
grau não ponderado a usa. Cada centralidade é calculada na rede inteira, algoritmos e variáveis, e **só o valor das
variáveis entra no ranking**.

**Definições, fixadas antes de calcular.**
- **`grau_nao_ponderado`:** o número de algoritmos com `aresta` = 1 para a variável (de 0 a 4).
- **`pagerank`:** PageRank ponderado pelo `peso`, com amortecimento **0,85** e teleporte uniforme (sem
  personalização). Um nó sem nenhuma ligação reparte o que recebe igualmente entre todos os nós (o padrão do
  `networkx`), então uma variável sem ligação recebe só essa parte uniforme, igual para todas as sem ligação.
- **`autovetor`:** centralidade de autovetor ponderada pelo `peso`: o vetor do maior autovalor da matriz de pesos,
  em valor absoluto e com norma 1 (a escala do `networkx`). É calculado pela decomposição da matriz (`numpy`), e não
  pela iteração do `networkx`, porque uma variável sem ligação deixa o grafo desconexo e aí a iteração depende de
  convergência; num grafo conexo, os dois dão o mesmo vetor. Uma variável sem nenhuma ligação vale 0.
- **`betweenness`:** betweenness ponderada, com o comprimento de cada ligação igual a **1/peso** (ligação com peso 0
  não entra), normalizada pelo número de pares de nós. A normalização não muda a ordem dentro da rede.
- O PageRank e a betweenness são calculados com o `networkx` (versão fixada no `requirements.txt`). Maior é melhor
  nas quatro. O valor é
  arredondado em 12 casas decimais antes da posição, para que variáveis com o mesmo valor exato empatem apesar do
  erro de ponto flutuante; depois vale a regra de posição do `rankings.py`.

**Saída.** `rankings_centralidades.csv`, nas colunas do `rankings.csv` (`COLUNAS_RANKINGS`), com os quatro agregadores
e todas as variáveis da rede, inclusive as de valor 0 (regra 7).

**Cuidados, anotados antes de ver.**
- O grau não ponderado só tem cinco valores possíveis: **muitos empates**, que ficam com a mesma posição.
- Numa bipartida com só 4 nós de algoritmo, cada variável recebe de cada algoritmo em proporção ao peso, então o
  **PageRank e o autovetor tendem a acompanhar o grau ponderado**. Ordem parecida não é confirmação independente.
- Na betweenness, uma variável só fica num caminho mínimo entre outros nós se liga a dois algoritmos ou mais; a que
  liga a um só vale 0. Também empata muito.
- **Todas são reportadas, inclusive as piores** (regra 7), e **nenhuma substitui o grau ponderado depois de vista**.

**Onde roda (H.1 e H.4).** Nenhum modelo é ajustado: tudo sai dos `redes.csv` que já existem.
- **Sintético:** em `saida/sintetico/<cenario>/baseline/` (janela expansiva) e `saida/sintetico/<cenario>/serie_janelas/`
  (deslizante, folga 1), nos três cenários, as pastas que a avaliação dos rankings lê. Os dois arquivos ficam ao lado
  do `redes.csv`, e qualquer avaliação que leia todo `rankings*.csv` da pasta enxerga os novos agregadores sem mudança.
- **Real (exploratório):** lê os `redes.csv` congelados de `saida/real/expansiva/`, `deslizante/` e `teste_final/` e
  grava em `saida/real_resumo/` os dois arquivos, com as três janelas juntas (o id do recorte as separa). **Nada em
  `saida/real/` é regravado.**

**Leitura.** No sintético, o erro de cada agregador contra o gabarito é medido pelo critério da avaliação dos rankings
(issue #63: os 60% de placar), sem mudar nada depois de ver. No real não há gabarito: os rankings são descritos, lidos
por família (G.7), e não escolhem nada.

### H.5 Erro das N primeiras variáveis da centralidade no real (issue #64)

**Pergunta.** No real não há ranking verdadeiro. Para medir o "erro da rede", o ranking vira previsão: as N primeiras
variáveis de um ranking treinam um modelo, e o MAE e o RMSE são medidos contra o abandono observado. As N primeiras da
centralidade da rede erram menos que as N primeiras de cada algoritmo sozinho, com o mesmo modelo avaliador? É
**evidência exploratória, não prova**.

**Exceções declaradas.**
- **Regra 7.** Aqui as variáveis de X são escolhidas pela importância delas para prever o desfecho. É a pergunta do
  experimento, e não uma seleção de modelo: o resultado não escolhe variável, modelo nem N para nenhuma outra análise.
- **"Nenhum modelo é ajustado de novo" (abertura da seção H).** A H.5 retreina no real. Por isso é exploratória: as
  saídas reais já foram vistas, e nada em `saida/real/` é regravado.

**Janela e anos.** Só a deslizante com **k = 3**, escolhido para reduzir o tempo de processamento, não pelo resultado.
Etapas AF e EM, com e sem histórico: 4 grupos. **Y** é o ano t da validação: os pares de `ano` = Y preveem o abandono
de Y + 1. Entram **Y = 2014 a 2023**. O 2013 sai porque não tem recorte anterior. O teste final (t = 2024, desfecho de
2025) fica fora: nada de `saida/real/teste_final/` é usado.

**De onde vem o ranking (folga 0).** Para prever Y, o ranking e a rede vêm só do recorte `deslizante_k3_{Y−1}`, o
imediatamente anterior, do mesmo grupo etapa × histórico.

**Base diferente da execução real, declarada antes de rodar.**
1. A execução real dos modelos (seção G) usou **folga 1** (`recortes.FOLGA_DESLIZANTE`). A H.5, com o ranking de
   Y − 1, fica numa base diferente.
2. A rede de Y − 1 foi medida na validação dos pares de `ano` = Y − 1, cujo desfecho é o **abandono de Y**. Ele não
   estaria publicado no começo de Y + 1, quando a previsão seria feita, e não está no treino do avaliador. Nenhuma linha
   prevista (pares de `ano` = Y) e nenhuma variável de Y entram na rede, mas o resultado leva o rótulo **limite
   superior**, como toda folga 0 (`recortes.py`).
3. A centralidade e os quatro rankings individuais saem **da mesma rede**, então a comparação entre eles continua
   justa. A diferença de base afeta só a comparação com "todas" e com a persistência.
4. O ranking que prevê Y = 2020 vem do recorte cujo desfecho é 2020 (pandemia). Fica anotado só para a leitura.

**Fontes de ranking** (todas da rede `deslizante_k3_{Y−1}` do grupo):
- **principal:** `grau_posicao` (H.1), de `saida/real_resumo/rankings_posicao.csv`;
- **extra:** `grau_ponderado`, de `saida/real/deslizante/rankings.csv`;
- **individuais:** `ridge`, `random_forest`, `mlp_professor` e `mlp_64_32`, na ordem decrescente da
  `importancia_truncada` de cada algoritmo, de `saida/real/deslizante/redes.csv`.

**N ∈ {5, 10, 15}.** Todos são reportados; nenhum é escolhido depois de ver.

**Empates e completar.** Empate no valor se desfaz pelo nome da variável, em ordem alfabética. Se um ranking tiver
menos de N variáveis com valor > 0, completa-se pela ordem alfabética entre as de valor 0, para o N ficar igual entre as
fontes. A coluna `n_completadas` registra quantas variáveis foram completadas assim.

**Avaliadores.** Ridge e Random Forest, cada um separadamente, com o pipeline, os hiperparâmetros e a semente
(`semente` = 0) do `modelos.py`. Os MLPs não são avaliadores.

**Treino e avaliação.** O treino usa os mesmos anos do recorte `deslizante_k3_{Y}` da execução real (folga 1). Toda
transformação (imputação, padronização, codificação) é ajustada só no treino, pelo próprio pipeline. A avaliação usa as
mesmas linhas do `metricas.csv`: os pares de `ano` = Y com `abandono_tm1` (`modelos.linhas_comuns`).

**Referências no mesmo gráfico.**
- **"todas":** o avaliador com todas as variáveis do grupo. Com o mesmo treino, ele tem de reproduzir o MAE do
  `saida/real/deslizante/metricas.csv` no mesmo recorte; isso é conferido antes da execução completa, e uma divergência
  para tudo.
- **"persistencia":** o `abandono_tm1` como previsão.

**Critério, escrito antes de rodar** (mesmo espírito da H.3). Em cada avaliador × N × etapa × histórico, a centralidade
**vence** uma fonte individual quando as duas condições valem:
1. o MAE médio dela, entre os anos Y, é menor que o da fonte;
2. ela tem MAE menor em pelo menos **60%** dos anos, com o empate valendo meio.

**Veredito:** ERRA MENOS, se vence cada uma das quatro fontes individuais; EM PARTE, se vence de uma a três; NÃO ERRA
MENOS, se não vence nenhuma. O critério vale para a principal (`grau_posicao`), que é a que responde a pergunta. O
`grau_ponderado` sai ao lado com o mesmo critério. O RMSE é relatado com o mesmo placar e **não decide**. Os 60% não
mudam depois do resultado.

**Saída.** `saida/real_h5/topn_erros.csv`, com as colunas `etapa`, `historico`, `ano_previsto` (= Y), `recorte_ranking`,
`fonte_ranking`, `avaliador`, `N`, `mae`, `rmse` e `n_completadas`. As fontes incluem `todas` e `persistencia`, que não
dependem de ranking nem de N: nelas `recorte_ranking` e `N` ficam vazios, e a persistência também não tem avaliador. A
primeira linha `#` registra o commit, o sha256 do `pares.csv` e as versões do numpy, do pandas e do scikit-learn. Nada
em `saida/real/` é regravado.

**Leitura.** Uma vitória da centralidade diz que, nestes anos e com este avaliador, as N primeiras dela carregam mais
informação para prever que as de cada algoritmo sozinho. Não diz que ela está certa nem que as variáveis causam
abandono (G.7). Resultado nulo é relatado como qualquer outro.

---

## Protocolo registrado, não executado, substituído em 2026-11-14

O protocolo abaixo (a "Etapa 4": regressão do abandono em t+1 com MLPRegressor) foi registrado em
2026-11-11 e **nunca foi executado**: a pasta `experimentos/regressao_mlp_2013_2018/` nunca existiu. Com a
mudança de pergunta do projeto (`docs/DECISOES.md`, 2026-11-14), ele foi substituído pela seção C, que
aproveita a forma do exemplo do professor para o estudo de nível. O texto segue **inteiro**; a única
mudança são os títulos, rebaixados dois níveis (`#` → `###`) para ficarem abaixo desta seção
(`testes/test_protocolo.py` confere isso contra o original).

### Protocolo da Etapa 4 — regressão do abandono em t+1 com MLPRegressor

**Estado:** escrito **antes** de qualquer execução. Nenhum modelo da Etapa 4 foi treinado, nenhuma métrica foi
calculada e nenhum dado do teste foi olhado para escrever este texto. A execução é **única** (`CLAUDE.md`,
regra 10) e só acontece depois que este protocolo entrar no `main` por pull request revisado por outro integrante.

**Origem de cada parte** (detalhe no `docs/DECISOES.md`, entrada de 2026-11-11 "A Etapa 4 passa a ser regressão com
MLPRegressor"):

- **Orientação do professor:** seguir o máximo possível o exemplo "MLPRegressor - House Sales Prediction"
  (`docs/tese_base/MLPRegressorHouseSalesPrediction (6).ipynb`) e o livro de Silva, Spatti e Flauzino, cap. 5
  (Perceptron multicamadas).
- **Decisão da pesquisadora**, para que o exemplo caiba nas regras do projeto: todas as correções listadas na
  seção 11 (divisão temporal, padronização no `Pipeline`, alvo ÷ 100, seleção por redundância, configurações A e B,
  validação cruzada só descritiva, sensibilidade de topologia, 10 sementes, réguas e Ridge, métricas, IC e Holm).
  A ideia de validação cruzada para a topologia veio da leitura do livro (5.5.1) feita pela pesquisadora, **não**
  do professor.

---

#### 1. As perguntas

Uma pergunta por configuração de variáveis, cada uma com a sua comparação obrigatória:

- **Configuração A:** a rede supera a régua (o abandono de t−1), usando a mesma informação que ela?
- **Configuração B:** sem nenhum histórico de rendimento, território, rede e infraestrutura identificam o risco?
  Comparação obrigatória **B × B2**, porque a B2 já é território × rede.

A régua, a B2 e a Ridge entram nas duas, na mesma tabela.

#### 2. Dados e universo

- **Fonte:** `dataset/escolas_rr_v0.1.0.csv` (dicionário em `dataset/DICIONARIO.md`), lido como está, com
  `co_entidade` e `co_municipio` como string. Nenhuma coluna nova entra no dataset.
- **Unidade:** uma linha por escola × ano t × etapa; **cada etapa (AF e EM) é avaliada separadamente**, e cada etapa
  só vê as variáveis da própria etapa.
- **Universo de cada etapa e ano:** escolas públicas (`rede_publica` = 1) com a taxa de abandono da etapa em
  t−1, t e t+1 (`abandono_tm1`, `abandono_t` e `abandono_t1` não vazios). É o universo de `alto_risco_t1` e o da
  régua no `docs/BASELINE.md`, para que as comparações se refiram às mesmas escolas. O `abandono_t` serve **só** para
  delimitar o universo e nunca entra em X.
- **Ausente estrutural** (`CLAUDE.md`, regra 8): escola sem a etapa no ano não está no universo daquele ano e
  etapa. Nada vira 0.

#### 3. Divisão temporal (fixa, decidida antes)

| Papel | Anos t (preditores) | Anos t+1 (desfecho `abandono_t1`) |
|---|---|---|
| treino | 2013, 2014, 2015, 2016 | 2014, 2015, 2016, 2017 |
| teste | 2017, 2018 | 2018, 2019 |

- Não há sorteio de linhas entre treino e teste: o `train_test_split` do exemplo sai (seção 11).
- **Anos já vistos.** Os desfechos de 2016 a 2019 foram o teste da classificação de alto risco do projeto anterior
  (2026-11-10, `experimentos/classificacao_2013_2018/`). Portanto o teste desta etapa (desfechos 2018 e 2019) **já
  foi visto**, e dois anos do treino (desfechos 2016 e 2017) também. Por isso, pela regra 10, **nenhuma escolha
  deste protocolo é feita por esses anos**: variáveis, topologia, hiperparâmetros, limiares e regra de leitura estão
  fixados neste texto. A validação cruzada da seção 6.3 roda nesses anos, mas só é relatada e não escolhe nada.
- O resultado desta etapa é, então, uma **nova leitura de anos já usados**, com outra pergunta (o valor da taxa, e não
  o rótulo de alto risco). Não é uma avaliação em dados virgens, e o relatório tem que dizer isso.

#### 4. Variáveis

##### 4.1 O que fica fora antes de tudo (por pertinência, decidido agora)

Equivale à célula `df.drop([...])` do exemplo. Nenhuma exclusão usa o desfecho.

| Coluna(s) | Por que sai |
|---|---|
| `co_entidade`, `ano`, `ano_alvo`, `etapa`, `co_municipio`, `no_municipio`, `janela_segura` | identificação; não descrevem a escola (como `id` e `date` no exemplo) |
| `abandono_t1`, `alto_risco_t1` | são o alvo e o rótulo (`CLAUDE.md`, regra 6) |
| `aprovacao_t`, `reprovacao_t`, `abandono_t` | dado de t: ainda não publicado no começo de t+1, quando a lista é feita; nenhuma configuração usa dado de t |
| `abandono_tm2` | redundância exata: `abandono_tm1` − `variacao_abandono_defasada` = `abandono_tm2` |
| `rede_publica` | constante no universo (todas as escolas são públicas) |
| os 18 itens `iib_*`, `ida_*`, `idp_*`, `iep_*` | resumidos pelas quatro dimensões e pelo IIE, como na classificação de 2026-11-10 |
| `infra_itens_completos`, `infra_fonte_artigo` | marcadores de qualidade do dado, não características da escola |

##### 4.2 As candidatas de cada configuração

A lista vem nesta ordem, que é também a **ordem de prioridade** usada na regra de redundância (4.3).

| Configuração | Variáveis candidatas |
|---|---|
| **A** (com o histórico de rendimento) | `abandono_tm1`, `reprovacao_tm1`, `variacao_abandono_defasada`, `localizacao`, `dependencia`, `dim_iib_zano`, `dim_ida_zano`, `dim_idp_zano`, `dim_iep_zano`, `iie_zano` |
| **B** (sem nenhuma variável de rendimento) | `localizacao`, `dependencia`, `dim_iib_zano`, `dim_ida_zano`, `dim_idp_zano`, `dim_iep_zano`, `iie_zano` |

- **A usa só t−1**: é a informação disponível no começo de t+1, quando a lista é feita, e é a mesma que a régua
  usa. É a mesma escolha do antigo Cenário B do projeto anterior.
- **A nova B não é a B antiga.** A B antiga tinha os lags de rendimento de t−1; esta não tem nenhuma taxa de
  rendimento, de nenhum ano.
- Nunca entram juntas as três taxas de rendimento da mesma etapa e ano (`CLAUDE.md`, regra 6): A só tem abandono e
  reprovação de t−1.
- As dimensões `*_zano` são padronizadas dentro de cada ano, com as escolas daquele ano
  (`src/estendida/05_indices_infra.py`). Isso usa só dados do próprio ano t, disponíveis em t; não usa o desfecho.

##### 4.3 A regra de seleção: redundância entre preditores, só no treino

Equivale aos mapas de correlação do exemplo, mas a correlação é **entre preditores**, nunca com o desfecho
(`CLAUDE.md`, regra 7).

1. Para cada etapa e configuração, calcula-se a correlação de Pearson entre as candidatas numéricas (tudo menos
   `localizacao` e `dependencia`), **só nas linhas de treino**, com os pares completos de cada par.
2. Percorre-se a lista na ordem de prioridade da 4.2. Uma candidata sai se tiver |r| > **0,90** com alguma
   candidata anterior que ficou.
3. Entre duas candidatas redundantes, fica a anterior na lista. A ordem põe o rendimento primeiro e o `iie_zano`
   por último, porque ele é derivado das quatro dimensões.
4. `localizacao` e `dependencia` sempre ficam (são a B2; a pergunta da configuração B depende delas).
5. O desfecho (`abandono_t1`) **não entra** na matriz de correlação usada para decidir. O mapa exibido no notebook
   pode mostrá-lo à parte, marcado como "só exibição, não decide".

A lista final de cada etapa × configuração e o motivo de cada exclusão vão para
`saida/04_variaveis.csv` antes do ajuste de qualquer modelo. Os mesmos conjuntos valem para a rede (as três
topologias) e para a Ridge.

#### 5. Pré-processamento (dentro do `Pipeline`, ajustado só no treino)

- **Numéricas:** `SimpleImputer(strategy="median", add_indicator=True)` e depois `StandardScaler()`, como na
  classificação de 2026-11-10. A imputação é necessária porque a infraestrutura tem vazios; o exemplo não tem.
- **Categóricas** (`localizacao`, `dependencia`): `OneHotEncoder(handle_unknown="ignore")`.
- **Tudo dentro de um `Pipeline`** (`ColumnTransformer` + modelo), ajustado com `fit` só nas linhas de treino e
  aplicado ao teste com `predict`. No exemplo, o `StandardScaler` era ajustado com o conjunto inteiro, antes da
  divisão: aqui não.
- **Alvo:** `abandono_t1 / 100`, pelo domínio conhecido da taxa (0 a 100). O exemplo dividia pelo máximo dos dados
  (`y.max()`), o que usa o teste. As previsões voltam para pontos percentuais (× 100) antes de qualquer métrica.
  As previsões **não são cortadas** em [0, 100] (o exemplo não corta); o relatório conta quantas ficaram fora.

#### 6. Modelos

##### 6.1 A rede (resultado principal)

`MLPRegressor` com os parâmetros do exemplo, sem nenhum ajuste:

```python
MLPRegressor(hidden_layer_sizes=(50,), activation="logistic", solver="adam",
             max_iter=5000, tol=1e-7, momentum=0.8, early_stopping=True, epsilon=1e-08,
             n_iter_no_change=10, random_state=semente)
```

- **A topologia de 50 neurônios segue o exemplo do professor**, e não uma validação. Ela é fixada aqui e é a única
  usada na leitura principal (seção 9).
- `momentum=0.8` fica como no exemplo, mas não tem efeito com `solver="adam"` (no scikit-learn, só vale para
  `solver="sgd"`).
- `early_stopping=True` separa, ao acaso, 10% das linhas **de treino** (`validation_fraction=0.1`, o padrão) para
  decidir quando parar. Só usa anos de treino; não é uma divisão temporal. Fica registrado como diferença conhecida.

##### 6.2 Sensibilidade de topologia (decidida antes, não substitui o principal)

A mesma rede, com as mesmas variáveis, sementes e métricas, também com `hidden_layer_sizes=(10,)` e `(25,)`.
Os resultados são relatados **ao lado** do principal. **Nenhum deles substitui o resultado de 50 neurônios,
qualquer que seja o resultado.** Não entram nas famílias de Holm e não sustentam nenhuma frase de "supera".

##### 6.3 Validação cruzada temporal no treino (livro, 5.5.1) — só descritiva

Dentro do treino, janela expansiva por ano do desfecho: treina até o desfecho de 2014 e valida no de 2015; treina até
2015 e valida em 2016; treina até 2016 e valida em 2017. Cada dobra roda com 10, 25 e 50 neurônios e as 10
sementes, e relata o MAE médio e o desvio. **Não escolhe nada**: a topologia principal já está fixada em 6.1, e os
desfechos de 2016 e 2017 são anos de teste já usados (regra 10).

##### 6.4 Comparações obrigatórias (na mesma tabela)

| Nome | Previsão de `abandono_t1` | Ajuste |
|---|---|---|
| **régua** (B1R_lag) | `abandono_tm1` da própria escola | nenhum |
| **B2** | mediana de `abandono_t1` no treino por `localizacao` × `dependencia`; célula sem escola no treino recebe a mediana geral do treino (`src/avaliacao/baselines.b2_mediana_estrato`) | só treino |
| **Ridge** | `Ridge(alpha=1.0)`, com o mesmo `Pipeline`, as mesmas variáveis e o mesmo alvo ÷ 100 da rede, em cada configuração | só treino; `alpha` fixo, não ajustado |

#### 7. Sementes (livro, 5.5.5)

- A rede é treinada com **10 sementes** fixas: `random_state` = 1, 2, …, 10. A semente controla a inicialização dos
  pesos e o sorteio interno do `early_stopping`.
- Para cada métrica, relata-se a **média e o desvio-padrão** (com `ddof=1`) nas 10 sementes.
- A estimativa pontual da rede é a **média das 10 sementes** de cada métrica. Não se faz média das previsões
  (seria outro modelo, um comitê).
- A régua, a B2 e a Ridge são determinísticas: uma execução, desvio não se aplica.

#### 8. Métricas

Calculadas em pontos percentuais, por etapa e configuração:

- **MAE**: `sklearn.metrics.mean_absolute_error`;
- **RMSE**: `sklearn.metrics.root_mean_squared_error` (o argumento `squared=False` do exemplo foi removido no
  scikit-learn 1.8, a versão fixada no `requirements.txt`);
- **R²**: `sklearn.metrics.r2_score`;
- **Recall@20%** (complemento): em cada ano de teste, as escolas são ordenadas pela previsão; das que têm
  `alto_risco_t1` = 1, a fração que está entre os 20% do topo. Empates na fronteira pelo valor esperado
  (`src/avaliacao/metricas.prob_topk`, como na classificação). O valor relatado é a média simples dos dois anos.

MAE, RMSE e R² são calculados sobre todas as linhas de teste dos dois anos juntos; cada ano também é relatado
separadamente, como descrição.

**Não se usa o MAPE.** O abandono tem muitos zeros, e o erro percentual divide por eles. A curva de perda do
treinamento (`loss_curve_`) é guardada para cada semente, mas não é métrica de avaliação.

#### 9. Intervalos, testes e a regra de leitura (escrita antes)

##### 9.1 Intervalo de confiança

- **Bootstrap por escola** (cluster): sorteiam-se escolas (`co_entidade`) com reposição, mantendo os dois anos de
  teste de cada escola sorteada (`src/avaliacao/bootstrap.Agrupado`). **5.000 reamostragens**, semente fixa
  20261111.
- As **mesmas** reamostragens servem para todos os modelos e réguas da etapa: as diferenças são pareadas.
- Para a rede, em cada reamostragem calcula-se a métrica de cada uma das 10 sementes e tira-se a média. O
  intervalo é o da média das sementes.
- IC 95%: percentis 2,5 e 97,5. O p-valor de uma diferença é o bootstrap bilateral de `bootstrap.p_bootstrap`.

##### 9.2 As famílias de teste e a correção de Holm

| Família | Diferença testada (MAE) | Testes |
|---|---|---|
| **F1** (decide a pergunta A, e também é lida para B) | rede de 50 neurônios − régua | 2 etapas × 2 configurações = 4 |
| **F2** (decide a pergunta B) | rede de 50 neurônios, configuração B − B2 | 2 etapas = 2 |

O Holm é aplicado dentro de cada família, com α = 0,05.

##### 9.3 A regra de leitura

A rede **"supera a régua"** (F1) numa etapa e configuração **só se as duas coisas** acontecerem:

1. o limite superior do IC 95% da diferença de MAE (rede − régua) ficar **abaixo de zero**; e
2. o p ajustado por Holm na família F1 for ≤ 0,05.

Em qualquer outro caso, a frase é "não superou a régua". Se o limite inferior do IC ficar acima de zero, a
frase é "errou mais que a régua". A F2 se lê do mesmo jeito, com a B2 no lugar da régua.

Tudo o mais é **descritivo**, com IC e sem frase de "supera": a rede − Ridge, a Ridge − régua, a configuração A ×
B2, as diferenças em RMSE, R² e Recall@20%, a sensibilidade de topologia (6.2) e a validação cruzada (6.3).
Resultado nulo também é resultado, e é relatado do mesmo jeito.

#### 10. O que a execução grava

Código em `experimentos/regressao_mlp_2013_2018/04_regressao_mlp.py`, que lê o dataset e as funções de `src/` e
não escreve fora da própria pasta. Saídas em `experimentos/regressao_mlp_2013_2018/saida/`:

| Arquivo | Conteúdo |
|---|---|
| `04_correlacao_treino.csv` | matriz de correlação das candidatas, só no treino, por etapa × configuração (forma longa) |
| `04_variaveis.csv` | cada candidata: fica ou sai, e o motivo (seção 4) |
| `04_previsoes.csv` | uma linha por escola × ano de teste × etapa × configuração × modelo × semente: desejado e estimado (pp) |
| `04_amostra_grafico.csv` | as 40 escolas-ano do gráfico desejado × estimado, sorteadas com semente fixa entre as de teste |
| `04_curva_perda.csv` | `loss_curve_` por etapa × configuração × topologia × semente, e a perda da régua no treino na mesma escala |
| `04_cv_temporal.csv` | a validação cruzada descritiva (6.3) |
| `04_metricas.csv` | MAE, RMSE, R² e Recall@20%: média, desvio nas sementes, IC 95%, por etapa × configuração × modelo |
| `04_testes.csv` | F1 e F2: diferença, IC, p, p Holm e a leitura da 9.3; e as diferenças descritivas |

**Pendência antes da execução.** O `.gitignore` ignora toda pasta `saida/`, inclusive a dos experimentos. Hoje as
saídas de `experimentos/classificacao_2013_2018/saida/`, citadas no `docs/BASELINE.md` e lidas pelo
`testes/test_equivalencia.py`, existem só na máquina de quem as copiou, e não no git. O pull request da execução
precisa abrir uma exceção para `experimentos/*/saida/`, ou o resultado desta etapa também não chega a quem clonar o
repositório.

#### 11. O que mudou em relação ao exemplo, e por quê

| No exemplo | Aqui | Por quê | Livro |
|---|---|---|---|
| `train_test_split(test_size=0.30)` ao acaso | treino t = 2013–2016, teste t = 2017–2018 | prever o futuro com o passado; linhas da mesma escola em anos diferentes não podem cair dos dois lados (regra 5) | a conferir |
| `StandardScaler().fit(x)` no conjunto todo, antes da divisão | dentro do `Pipeline`, ajustado só no treino | o teste não pode influenciar a padronização (regra 5) | a conferir |
| `y / y.max()` | `y / 100` | o máximo dos dados inclui o teste; o domínio da taxa é conhecido | a conferir |
| exclusão de colunas por pertinência, depois do mapa de correlação | igual, mais a regra de redundância entre preditores escrita antes (4.3) | a correlação com o alvo não escolhe variável (regra 7) | — |
| uma configuração de variáveis | A e B | separar o que vem do histórico do que vem do território e da infraestrutura | — |
| sem imputação, sem categóricas | imputação pela mediana com indicador; one-hot | a infraestrutura tem vazios; localização e rede são categorias | — |
| `hidden_layer_sizes=50`, uma semente (12) | 50 como principal; 10 sementes; 10 e 25 só como sensibilidade | variância do treinamento (5.5.5); a topologia não é escolhida pelo teste | 5.5.1, 5.5.5 |
| sem validação cruzada | validação cruzada temporal no treino, só descritiva | relatar a estabilidade das topologias sem usar anos já vistos para escolher | 5.5.1 |
| só o modelo | régua, B2 e Ridge na mesma tabela | um número sozinho não diz se a rede vale a pena | — |
| MAE, MSE, RMSE (`squared=False`), MAPE, R² | MAE, RMSE (`root_mean_squared_error`), R², Recall@20% | MAPE divide pelos zeros do abandono; `squared=False` foi removido no scikit-learn 1.8 | — |
| sem intervalo | IC por bootstrap de escolas e Holm | a diferença precisa de incerteza para ser lida | — |
| gráfico desejado × estimado de 40 amostras | igual, com a régua ao lado | a régua aparece em todo gráfico e tabela | — |

Os números 5.5.1 (validação cruzada) e 5.5.5 (várias execuções) vêm do pedido da pesquisadora. Onde está "a
conferir", a seção do cap. 5 ainda precisa ser localizada no exemplar antes do merge; nenhum número de seção foi
atribuído sem conferência.

#### 12. O que esta avaliação responde e o que não responde

- **Responde:** se a rede prevê o **valor** do abandono de t+1 com erro absoluto menor que repetir o abandono de t−1,
  nas mesmas escolas, nos desfechos de 2018 e 2019.
- **Não responde, sozinha:** se a rede faz uma **lista** de escolas de risco melhor que a régua. A régua erra muito
  como valor (R² baixo nas Etapas 1 e 2, `docs/BASELINE.md`, seção 2) mas ordena bem. Uma previsão que só puxa
  todas as escolas para perto da média pode ganhar dela no MAE sem ordenar melhor. Por isso o Recall@20% é relatado
  ao lado, e uma vitória em MAE com Recall@20% igual ou pior que o da régua deve ser lida como "prevê o nível
  melhor, mas não identifica melhor quem está em risco".
- **Não é avaliação em dados virgens** (seção 3).
