# Decisões do abandono-rr
 
Registro curto, uma entrada por decisão: data, decisão, motivo e onde está a evidência. O histórico
completo do projeto anterior continua no arquivo: `abandono-escolar/docs/DECISOES.md` (commit `878930f`).
 
---
 
## 2026-11-11 — O abandono-rr começa como cópia aparada do projeto anterior
 
**Decisão (pesquisadora).** O `abandono-escolar` e o `Dados-do-Projeto` ficam congelados, só para
leitura. O `abandono-rr` importa só o que gera ou valida a base estendida 2007–2025, o funil, as réguas
(B1R_lag, B2 e acaso), o pipeline sem vazamento, as métricas, o bootstrap por escola, o Holm e o catálogo de
problemas dos dados.
 
**Origem:** `abandono-escolar` em `878930f` e `Dados-do-Projeto` em `969fc64`. A tabela do que ficou e
do que saiu foi aprovada na Etapa 0 da migração (conversa de 2026-11-11).
 
**Decisões tomadas na migração:**
 
1. `alto_risco_t1` segue a regra da classificação de 2026-11-10: 20% maiores da etapa no ano, abandono > 0,
   empates no limiar entram todos (definição completa em `dataset/DICIONARIO.md`).
2. O dataset cobre 2007–2025, uma linha por escola × ano × etapa, com a coluna `janela_segura`.
3. **A base oficial 2019–2025 (TDI, ATU, IED) não entra agora.** O escopo novo usa só a janela 2013–2018,
   que não tem esses indicadores. O pipeline oficial volta por pull request quando a meta M5 começar.
4. O recorte de Roraima de 2007–2025 (o antigo `gustavo/cache/`) é versionado em `dados/cache/`, com
   sha256 no `dados/MANIFEST.csv`.
5. O `docs/BASELINE.md` regera a régua da Etapa 1 por código e cita a Etapa 2 e a classificação dos CSVs
   do projeto anterior, sem rodar a classificação de novo.
 
**Consequência da decisão 3 — o que fica só no arquivo:**
 
- a comparação da base oficial regerada com a v1.0 do orientador: `abandono-escolar/src/base_longitudinal.py`
  e `abandono-escolar/docs/comparacao_base_v1.csv` (commit `878930f`);
- o teste 07, que confere o rendimento de 2019–2025 nas duas bases:
  `Dados-do-Projeto/gustavo/testes/07_validar_sobreposicao.py` e o relatório
  `gustavo/saida/relatorios/validacao_sobreposicao.txt` (25 checks, 0 falhas; commit `969fc64`);
- os degraus "Brasil" e "painel da Etapa 2" do funil e a cobertura do painel da Etapa 2;
- as seções G e H do teste 04 (painel e walk-forward da Etapa 2).
 
**Adaptações feitas na cópia** (só caminhos e imports, além do aparo acima): cada script acha a raiz do
`abandono-rr`; `gustavo/cache/` virou `dados/cache/`; `gustavo/programas/` virou `src/estendida/`;
`gustavo/avaliacao/` virou `src/avaliacao/`; `gustavo/analises/04` e `05` viraram `src/relatorios/`; a
classificação de 2026-11-10 virou `experimentos/classificacao_2013_2018/`, com as saídas da execução única
copiadas, não regeradas. O teste 03 passa a rodar com `--completo`. A comparação do teste 03 com o backup
de outubro (`_backup_2026-10-14`) não veio: o teste avisa e pula.
 
**Evidência de que nada mudou** (`testes/test_equivalencia.py`, igualdade exata): a `base_atual` 2007–2025
(12.597 × 55, mesmos tipos), a régua da Etapa 1, as réguas B1R_lag, B2 e acaso da janela (60 linhas × 15
métricas), o funil (degraus 2 a 7) e a taxa de abandono por ano civil, 2013–2019, são idênticos aos do projeto
anterior. Os
testes herdados passam: 01 (45 OK), 02 (41 OK), 03 (2019–2025 conferem célula a célula com os zips
originais), 04 (46 OK) e 08 (65 OK).
 
**Ressalva mantida.** Os dados de 2007 a 2018 vêm só de `dados/cache/`. Foram conferidos contra a fonte do
INEP uma vez, em 14/10/2026, na máquina do Gustavo (`docs/procedencia/relatorio_04_*.md`, §4), e não podem
ser reverificados aqui: os zips originais desses anos não estão no projeto. A janela segura depende deles.
 
**Fica para depois, fora do prazo de 16/11:** variáveis novas para 2007–2018, como matrículas e escola
indígena (meta M1); a volta do pipeline oficial (meta M5).
 
---
 
## 2026-11-11 — Teste 03: a conferência de 2019–2025 com os originais
 
**O que acontecia.** O teste 03 (`testes/03_validar_censo_pos04.py`, seção F) só lê um zip do Censo
com a opção `--completo`. Sem ela, confere contra o original apenas os anos com CSV já extraído em
`dados/bruto/censo/`.
 
- **No projeto anterior**, desde que o teste existe (Dados-do-Projeto `f524873`, 2026-10-14), os CSVs de
  2019–2025 estavam extraídos em `abandono-escolar/dados/bruto/censo/`. Então, mesmo sem `--completo`,
  o teste comparava 2019–2025 célula a célula com o microdado original: o relatório do projeto anterior
  registra "7 anos conferem célula a célula com o microdado ORIGINAL: 2019–2025". Os anos de 2007–2018
  nunca foram conferidos por esse teste, com ou sem `--completo`, porque os zips desses anos não estavam
  na máquina.
- **No abandono-rr**, a cópia trouxe só os zips, não os CSVs extraídos. Na primeira execução da Etapa 1,
  sem `--completo`, o teste **não comparou nenhum ano** com o original e passou com um aviso. A lacuna foi
  criada pela migração, não existia antes.
 
**Decisão.** O teste 03 roda sempre com `--completo` (`testes/test_validacoes.py`). Com isso, 2019–2025
conferem célula a célula com os zips originais em `dados/origem/censo/`, como no projeto anterior. O teste
de equivalência confirma, além disso, que a base inteira é idêntica à do projeto anterior.
 
**A comparação com o backup de outubro** (seção I do teste 03: a base do 04 antes × depois da correção de
14/10/2026) não roda no abandono-rr, porque o backup ficou no projeto anterior. Ela aparece no pytest como
**pulada**, com o motivo (`test_03_comparacao_com_backup_de_outubro`), e não como aprovada.
 
---
 
## 2026-11-11 — Os zips de 2019–2025 e o que cada um alimenta
 
Os 14 zips ficam em `dados/origem/`, **fora do git**; o `dados/MANIFEST.csv` guarda o sha256 de cada um, e
`python -m src.aquisicao --origem-local PASTA` (ou `--baixar`) os obtém conferindo o hash.
 
| Zip | Tamanho | Quem usa |
|---|---|---|
| `censo/microdados_censo_escolar_2019.zip` | 25,0 MB | `src/estendida/03` (reconstrução do cache) e teste 03 (`--completo`) |
| `censo/microdados_censo_escolar_2020.zip` | 24,8 MB | idem |
| `censo/microdados_censo_escolar_2021.zip` | 24,7 MB | idem; também traz os 2 PDFs de documentação do MANIFEST |
| `censo/microdados_censo_escolar_2022.zip` | 25,2 MB | idem |
| `censo/microdados_censo_escolar_2023.zip` | 30,6 MB | idem |
| `censo/microdados_censo_escolar_2024.zip` | 32,3 MB | idem |
| `censo/microdados_censo_escolar_2025_.zip` | 512,3 MB | idem (só a tabela de escolas) |
| `indicadores/tx_rend_escolas_2019.zip` a `_2025.zip` | 58,0 a 69,0 MB cada | `src/estendida/01` (reconstrução do cache de rendimento) |
 
**Nenhum serve só à base oficial.** Prova: `python src/estendida/99_pipeline.py --force` reconstruiu o cache
de 2019–2025 a partir dos 14 zips, e o conteúdo dos 14 parquets saiu idêntico ao versionado (só os
metadados do arquivo mudam, porque o cache original foi gravado com outra versão do pyarrow); a base
regerada continuou idêntica à do projeto anterior. O cache versionado foi mantido, para valer o sha256 do
MANIFEST.
 
**Retirado:** as tabelas Turma, Matrícula e Docente de 2025 (linhas do MANIFEST e de `src/config.py`).
Não são zips, mas só serviam à fase 2 do projeto anterior; o pipeline estendido lê só a tabela de escolas.
 
---
 
## 2026-11-11 — A Etapa 4 passa a ser regressão com MLPRegressor
 
**O que estava planejado.** A Etapa 4 do abandono-rr estava planejada, no pedido de criação do projeto
(11/11/2026), como uma classificação de alto risco (regressão logística, Random Forest e HistGradientBoosting;
configurações A e B; treino t = 2013–2016, teste t = 2017–2018). **Esse plano nunca virou protocolo escrito nem
foi executado.**
 
**A troca (orientação do professor).** Antes disso, por orientação do professor, o novo escopo passou a seguir o
exemplo "MLPRegressor - House Sales Prediction" (`docs/tese_base/`) e o livro de Silva, Spatti e Flauzino, cap. 5
(Perceptron multicamadas): regressão da taxa de abandono em t+1 (`abandono_t1`) com MLPRegressor. **A troca
aconteceu antes de qualquer protocolo ou execução da Etapa 4.**
 
**Não se confunde com a classificação de 2026-11-10** do projeto anterior, que tem protocolo próprio
(`abandono-escolar/docs/DECISOES.md`, commit `878930f`), rodou uma vez (Dados-do-Projeto, commit `969fc64`) e
continua válida no arquivo (`experimentos/classificacao_2013_2018/`). Os resultados dela são citados no
`docs/BASELINE.md`.
 
**O que veio do professor e o que veio da pesquisadora.** Do professor: seguir o exemplo e o livro. Da
pesquisadora, para que o exemplo respeite o `CLAUDE.md`: a divisão temporal, a padronização dentro do `Pipeline`,
o alvo ÷ 100, as configurações A e B, as 10 sementes, a régua, a B2 e a Ridge, as métricas, o IC por bootstrap,
o Holm e a regra de leitura. **A validação cruzada para a topologia não foi pedida pelo professor**: veio da leitura
do livro (5.5.1) pela pesquisadora.
 
**Decisões tomadas na escrita do protocolo** (todas antes de rodar; texto completo em `docs/PROTOCOLO.md`):
 
1. **Seleção por redundância entre preditores, não por correlação com o alvo.** O exemplo exibe o mapa de
   correlação e exclui colunas por pertinência. Aqui, entre duas candidatas com |r| > 0,90 no treino, sai a de menor
   prioridade na lista pré-declarada. A regra 7 do `CLAUDE.md` fica sem exceção.
2. **Topologia principal fixada em 50 neurônios, porque segue o exemplo do professor, e não por validação.** A
   validação cruzada temporal com 10, 25 e 50 neurônios roda no treino e é só relatada: os desfechos de 2016 e
   2017 são anos de teste já usados, e a regra 10 fica sem exceção.
3. **Sensibilidade de topologia:** 10 e 25 neurônios também são avaliados no teste, com as mesmas métricas e
   sementes, e relatados ao lado. Nenhum substitui o resultado de 50, qualquer que seja o resultado.
4. **Configuração A só com t−1** (`abandono_tm1`, `reprovacao_tm1`, `variacao_abandono_defasada`, mais território,
   rede e infraestrutura): é a informação disponível no começo de t+1 e a mesma que a régua usa, a mesma escolha do
   antigo Cenário B. Nenhum dado de t entra em nenhuma configuração.
5. **A nova configuração B** tem só território, rede e infraestrutura. **Não é a B antiga**, que tinha os lags de
   rendimento. Comparação obrigatória B × B2.
6. **O teste (desfechos de 2018 e 2019) já foi visto** na classificação de 2026-11-10. O resultado será relatado como
   nova leitura de anos já usados, não como avaliação em dados virgens.
 
**Evidência:** `docs/PROTOCOLO.md` neste branch (`protocolo-novo-escopo`), escrito antes de qualquer execução.
 
---
 
## 2026-11-14 — Cópias congeladas no git: as saídas da classificação e o exemplo do professor
 
1. **As saídas da classificação de 2026-11-10 entram no git**, no mesmo padrão da Etapa 2: cópia em
   `docs/projeto_anterior/classificacao/`, tirada do commit de origem (Dados-do-Projeto `969fc64`,
   `gustavo/saida/avaliacao/`), com o sha256 de cada arquivo no `docs/projeto_anterior/README.md`, conferido pelo
   `testes/test_baseline.py`. Antes, elas ficavam em `experimentos/classificacao_2013_2018/saida/`, que o
   `.gitignore` exclui: o `docs/BASELINE.md` e o `testes/test_equivalencia.py` dependiam de arquivos que quem
   clonasse não receberia. Os dois passam a ler a cópia versionada. **Alternativa
   descartada:** abrir uma exceção no `.gitignore` para aquela pasta; assim, todas as cópias congeladas do projeto
   anterior ficam num só lugar, com o mesmo controle de hash, e o `.gitattributes` as protege de normalização
   (`docs/projeto_anterior/** -text`).
2. **O exemplo do professor entra no git** (`docs/tese_base/`), com um README de uma linha: é material de
   referência de forma, baseado no dataset King County House Sales (Kaggle), e não código do projeto. O notebook
   entra como foi recebido, com as saídas; o `kc_house_data.csv` fica fora (`.gitignore`).
3. **O nbstripout nunca toca o exemplo do professor.** O `.gitattributes` declara o filtro para `*.ipynb` e uma
   exceção para `docs/tese_base/*.ipynb`. A instalação passa a ser `nbstripout --install --attributes
   .gitattributes` (`CONTRIBUTING.md`): a instalação padrão grava em `.git/info/attributes`, que tem precedência
   sobre o `.gitattributes` e anularia a exceção (conferido com `git check-attr` num clone de teste, nesta data).
   O `testes/test_atributos.py` acusa a máquina em que isso acontecer.
 
---
 
## 2026-11-14 — A pergunta do projeto muda: fatores associados ao nível de abandono
 
**Decisão (pesquisadora).** O repositório passa a ter um objeto só, a pesquisa PIBIC, e a pergunta passa a ser:
 
> Quais características estruturais de uma escola pública de Roraima estão associadas ao seu nível de abandono
> escolar, e quanto delas permite prever esse nível? A unidade é a escola-ano; o projeto não olha alunos.
> Associação não é causa.
 
Subperguntas: **Q1**, quanto da diferença de abandono entre escolas essas características explicam; **Q2**, qual o
peso de cada uma, com que incerteza; **Q3**, se o peso se mantém entre anos finais (AF) e ensino médio (EM);
**Q4**, se elas antecipam a mudança no ano seguinte. A Q4 já está respondida e vira uma seção do
`docs/BASELINE.md` (§5), não um experimento novo. O projeto fala em "fatores associados", nunca em "variáveis
responsáveis" nem em "o que causa o abandono".
 
**Motivo.** A pergunta antiga (antecipar, com um ano de antecedência, as escolas de abandono alto) foi respondida
duas vezes, com desenhos diferentes, e a resposta é que nenhum modelo ordenou as escolas melhor do que a régua
(o último abandono conhecido):
 
- **Classificação de alto risco na janela segura** (2026-11-10, execução única): **0 GANHO em 36 testes** da
  família F6 (ferramenta − régua, com Holm). Nos anos finais, todas as comparações de Recall@20% são SEM GANHO
  PRÁTICO; no ensino médio, a maioria é INCONCLUSIVO.
- **Etapa 2 do projeto anterior** (desfechos de 2021–2024, inclusive com TDI, ATU e IED): **0 de 32** testes da
  família F5 (modelo − régua) resistem ao Holm.
 
**Evidência:** `docs/BASELINE.md`, §3 e §4, gerado por `src/relatorios/baseline.py` a partir de
`docs/projeto_anterior/02d_testes.csv` e `docs/projeto_anterior/classificacao/03_testes.csv`.
 
**Alternativa descartada: continuar melhorando o modelo preditivo** (mais modelos, ajuste fino, novas réguas).
O nulo se repetiu nos dois desenhos e em todos os blocos de informação, e a janela segura não tem as variáveis que
poderiam mudar isso: TDI, ATU, IED, matrículas, escola indígena, localização diferenciada, INSE e formação docente
não existem no repositório para 2013–2018 (diagnóstico da Etapa A, nesta data). As metas M1–M12 do projeto
anterior, quase todas preditivas, ficam em `docs/ROTEIRO.md`, copiadas do arquivo, todas "a revisar".
 
**O artigo da disciplina de Mineração de Dados sai do repositório.** Não faz parte da pesquisa PIBIC, e não há
nada a migrar. As menções a ele saem de todos os documentos, exceto da cópia literal do roteiro antigo
(`docs/ROTEIRO.md`), que fica como foi escrita.
 
**As regras ficam unificadas.** O `CLAUDE.md` e a seção "As regras que não se quebram" do `CONTRIBUTING.md`
passam a ter as mesmas 12 regras, na mesma ordem e com os mesmos números; o `CONTRIBUTING.md` diz o mesmo em
linguagem simples. Mudanças de conteúdo, nos dois:
 
- **regra 5:** acrescenta o estudo de associação no mesmo ano (nenhum preditor posterior a t nem derivado do
  desfecho; transformações ajustadas só na parte de treino de cada dobra);
- **regra 6:** no modelo do nível de abandono da etapa no ano t, nenhuma das três taxas de rendimento daquela etapa
  e ano entra em X (identidade contábil); o TDI, quando voltar, entra declarado como parcialmente mecânico. A
  exclusão de todo o rendimento no estudo de fatores é decisão do protocolo, não regra geral;
- **regra 7:** é proibido escolher (incluir, excluir, recodificar ou transformar) variável pela relação com o
  desfecho; é permitido e esperado reportar essa relação como resultado, com a lista fixada antes no
  `docs/PROTOCOLO.md` e todas as variáveis reportadas, inclusive as nulas; ordenar a apresentação pelo efeito é
  permitido. O R² pode descrever quanto da variação é explicada, mas não escolhe modelo, variável nem limiar;
- **regra 10:** passa a incluir "toda decisão fica registrada no `docs/DECISOES.md`" (antes, a regra 10 do
  `CONTRIBUTING.md`) e o relato do resultado nulo, e diz a unidade dos anos de teste já usados: anos de DESFECHO
  2016–2019 e 2021–2024 (em ano t, 2015–2018 e 2020–2023).
 
**Consequência.** O `docs/PROTOCOLO.md` que está no `main` (a "Etapa 4", entrada de 2026-11-11) responde à
pergunta antiga e nunca foi executado. Ele será movido, sem apagar nada, para uma seção "Protocolo registrado, não
executado, substituído em 2026-11-14", no pull request do protocolo do estudo de fatores.
 
---
 
## 2026-11-14 — Desvio da regra 12: dois pull requests entraram no `main` sem revisão
 
**O que aconteceu.** Os pull requests #1 (`docs/fluxo-do-grupo`, fluxo de trabalho do grupo) e #2
(`protocolo-novo-escopo`, protocolo da Etapa 4 e esqueleto do notebook) foram mergeados no `main` pela conta
`gabsma25` em 2026-11-11, **sem nenhuma revisão registrada** no GitHub. Isso fere a regra 12 (`main` só por pull
request revisado por outra pessoa).
 
**Alcance.** Os dois só mudaram documentação e um notebook sem saídas. **Nada foi executado a partir deles**: a
pasta `experimentos/regressao_mlp_2013_2018/`, onde o protocolo da Etapa 4 gravaria as saídas, não existe.
 
**Decisão.** A partir de agora, nenhum merge entra no `main` sem a aprovação de outro integrante, também quando o
GitHub não impedir (ver `CONTRIBUTING.md`, "Quando o repositório estiver no GitHub").
 
---
 
## 2026-11-14 — Todo intervalo de anos diz a sua unidade
 
Onde a unidade não era óbvia, o texto passa a dizê-la:
 
- a regra 10, no `CLAUDE.md` e no `CONTRIBUTING.md`: anos de DESFECHO 2016–2019 e 2021–2024 (em ano t, 2015–2018
  e 2020–2023);
- a linha de 2022–2023 da tabela da janela no `dataset/DICIONARIO.md` (gerada por `src/dataset.py`), e uma nota
  logo abaixo da tabela: as justificativas são dos estudos de previsão do ano seguinte (t → t+1), e o motivo da
  janela no estudo de nível fica no `docs/PROTOCOLO.md`;
- a evidência de equivalência da entrada de 2026-11-11 acima: "a taxa de abandono por ano civil, 2013–2019", que é
  o que o `desfecho_por_ano.csv` descreve.
 
---
 
## 2026-11-14 — Dimensões de infraestrutura em proporção, linha a linha (dataset v0.2.0)
 
**Decisão (pesquisadora).** O dataset ganha, para cada uma das 4 dimensões de infraestrutura, a **proporção dos
itens que a escola tem** (`dim_iib_prop`, `dim_ida_prop`, `dim_idp_prop`, `dim_iep_prop`, de 0 a 1), e um índice
geral, `iie_prop`, que é a **média simples das quatro**. O estudo de fatores usa essas colunas, padronizadas dentro
do `Pipeline` com a parte de treino de cada dobra. As colunas `dim_*_zano` e `iie_zano` continuam no dataset, sem
mudança, mas **não entram no estudo de fatores**. A versão sobe para **0.2.0**.
 
**Motivo.** As `_zano` são padronizadas dentro do ano com a média e o desvio de **todas as escolas** daquele ano,
e o `iie_zano` usa a componente principal do ano. Numa validação cruzada agrupada por escola, isso faz a
padronização de uma escola de treino depender das escolas da dobra de validação, o que a regra 5 proíbe
("toda transformação é ajustada só na parte de treino de cada dobra"). A proporção não depende de nenhuma outra
escola, e a padronização passa para dentro do `Pipeline`.
 
**Definição** (`src/dataset.py`, função `proporcoes`): proporção = soma dos itens ÷ número de itens da dimensão,
com os itens de `src/estendida/05_indices_infra.DIMENSOES`. **Fica vazia se algum item da dimensão estiver vazio**
(regra 8). Isso só acontece em 2007–2011, quando o Censo não perguntava alguns itens das dependências
administrativas e pedagógicas; na janela 2013–2018 não há nenhum vazio (`testes/test_dataset.py`).
 
**Diferença em relação ao `05_indices_infra.py --com-prop`.** O relatório de procedência 05 (14/10/2026) já tinha
uma versão "prop", descartada como padrão por trazer a mesma informação que a `_zano` em outra escala. O motivo de
agora é outro (não usar outras escolas). A versão antiga divide pelos itens **disponíveis no ano**, e um item é
"disponível" se **alguma escola** respondeu a ele. Isso usa informação de outras escolas, e por isso ela não foi
reaproveitada como está. Nos anos em que todos os itens existem (2012 em diante), as duas coincidem exatamente
(teste `test_prop_igual_ao_05_onde_o_ano_tem_todos_os_itens`). Em 2007–2011, a proporção nova é vazia, e a antiga
usa menos itens.
 
**Ressalva mantida.** O relatório 05 registra quebras de pergunta no Censo (água e banheiro até 2018, projetor até
2011, biblioteca em 2007–2008). Na janela 2013–2018, a coluna de origem de cada item é a mesma em todos os anos
(`infra_fonte_artigo` = 0 em toda a janela: água e banheiro vêm das colunas substitutas), então as quebras não
caem dentro da janela.
 
**Alternativa descartada:** recalcular a `_zano` dentro de cada dobra. Exigiria repetir a padronização por ano e a
componente principal dentro do código do estudo, para chegar a uma escala que o `StandardScaler` do `Pipeline` já
dá a partir da proporção.
 
**Evidência:** `testes/test_dataset.py` (proporção da própria linha; nada muda quando metade das escolas sai da
base; igualdade com o `05_indices_infra.py` de 2012 em diante) e a comparação com a v0.1.0 lida da tag (as 44
colunas antigas são idênticas valor a valor).
 
---
 
## 2026-11-15 — Protocolo do estudo de fatores associados, escrito antes de rodar
 
**Decisão (pesquisadora).** O `docs/PROTOCOLO.md` é reescrito com três partes: **A**, o registro retroativo da
classificação de 2026-11-10, marcado como escrito depois da execução; **B**, o desenho padrão do projeto, que
passa a valer como regra para todo estudo novo; **C**, o protocolo do estudo de fatores associados ao nível de
abandono, escrito **antes** de qualquer execução. O protocolo da Etapa 4, nunca executado, fica guardado
inteiro no fim do arquivo, na seção "Protocolo registrado, não executado, substituído em 2026-11-14" (a
preservação byte a byte foi conferida por código ao gravar). Nada rodou nesta tarefa; a execução só acontece
depois que o protocolo entrar no `main` por pull request revisado por outro integrante.
 
**O que o protocolo fixa além do que já estava decidido** — valores que estavam em aberto, todos fixados sem
olhar nenhuma associação da janela:
 
- **bootstrap:** 5.000 reamostragens, semente 20261115; reamostragem que perde uma categoria deixa os
  coeficientes dela NA; mais de 10% de reamostragens inválidas força INCONCLUSIVO, por regra;
- **família de Holm:** uma por etapa (F7-AF e F7-EM), com as dummies de `localizacao` e `dependencia` e as
  quatro dimensões do modelo principal, mais o `iie_prop` do secundário; as dummies de `ano` ficam fora
  (controle, sem veredito);
- **margem prática: 1,0 pp sobre o efeito que decide** (diferença de categoria; efeito por item a mais nas
  dimensões; passo de 0,25 no `iie_prop`), justificada antes: 1 pp é 1 aluno a cada 100 matriculados da etapa
  deixando a escola no ano;
- **categorias de referência:** Urbana e Estadual, nas duas etapas (categorias amplas e termo natural da
  pergunta; a referência não muda o ajuste, só a leitura);
- **validação cruzada:** `GroupKFold` de 5 dobras por escola, as mesmas para os três modelos; sementes do MLP
  de 1 a 10; importância por permutação com 20 repetições, fora da dobra;
- **controle negativo com critério numérico:** desfecho embaralhado entre escolas dentro de cada ano; o ΔR²
  da validação cruzada sobre o modelo só com o ano abaixo de 0,02 para todo modelo, senão a execução para;
- **Q3 sem teste formal da diferença entre etapas** (motivo no C.11 do protocolo);
- **robustez de janela com t = 2012–2019, e não 2011–2019:** `dim_ida_prop` e `dim_idp_prop` só existem de
  2012 em diante, então 2011 não tem as quatro dimensões completas.
 
**A contagem de escolas do EM não é digitada (regra 3).** O pedido era declarar, antes de rodar, quantas
escolas o EM tem e se bastam. Contagem publicada é gerada por código, então o protocolo registra a expectativa
em palavras (painel bem menor, muitos INCONCLUSIVO esperados) e manda a contagem para a tabela 0
(`00_universo.csv`), gerada antes de qualquer modelo.
 
**Quatro ajustes da revisão da pesquisadora (2026-11-15, antes do pull request), com os motivos:**
 
1. **A Q1 vira ΔR² sobre um modelo só com o ano** (C.7). O R² de um modelo com as dummies de ano mistura o
   efeito do ano com o das características; o ganho sobre o modelo só com o ano é o que as características
   explicam de fato. O R² total e o do modelo só com o ano ficam relatados ao lado, para os três modelos,
   cada um contra a referência da própria classe.
2. **O controle negativo passa a olhar o ΔR², com limiar 0,02** (C.9). O embaralhamento dentro de cada ano
   preserva o nível do ano de propósito, então o R² total pode ficar alto mesmo com o código certo; o que tem
   de ir a zero é o ganho sobre o modelo só com o ano. O 0,02 é folga pequena para o ruído da validação
   cruzada e muito menor que o ganho que um vazamento real produziria.
3. **A margem prática decide no efeito por item** (C.6). O contraste 0→1 extrapola para escolas sem nenhum
   item ou com todos, que podem nem existir na janela. O veredito usa o efeito por item a mais (coeficiente ÷
   número de itens) e, no `iie_prop`, um passo de 0,25 — uma dimensão inteira a mais, já que o índice é a
   média simples das quatro. O efeito 0→1 continua relatado, sem decidir; a figura principal mostra o efeito
   que decide.
4. **Os vereditos dizem qual p e qual IC usam** (C.6). ASSOCIADO exige o p com Holm; SEM ASSOCIAÇÃO PRÁTICA
   usa o IC 95% sem correção, como nas famílias F5 e F6 dos estudos anteriores.
 
**Alternativa descartada:** um teste formal de interação etapa × fator para a Q3. Com o painel menor do EM o
teste teria pouco poder, e os testes a mais aumentariam a família de Holm, enfraquecendo a Q2. Se o grupo
quiser esse teste, é protocolo novo, escrito antes de rodar.
 
**Evidência:** o próprio `docs/PROTOCOLO.md` (seções A, B e C e a seção final preservada).
 
---
 
## 2026-11-15 — Segundo desvio da regra 12: a pilha #5 → #7 → #8 foi mergeada sem revisão, fora do `main`
 
**O que aconteceu.** Os pull requests #5 (`docs/novo-escopo`), #7 (`feat/dimensoes-proporcao`) e #8
(`docs/protocolo-fatores`) foram mergeados em 2026-11-15 pela conta `gabsma25`, **sem nenhuma revisão
registrada** no GitHub. Eles estavam empilhados (a base de cada um era o branch do anterior), e os branches não
foram apagados depois de cada merge; por isso o GitHub não trocou as bases para o `main`, e cada merge entrou
no branch do PR anterior. O `main` ficou no #4: a pergunta nova, o dataset v0.2.0 e o protocolo do estudo de
fatores **não estão no `main`**. Isso fere a regra 12 duas vezes (sem revisão, e o `main` não é o que o grupo
pensa que é) e repete o desvio registrado em 2026-11-14, apesar da decisão tomada lá.
 
**Alcance.** Nada foi executado a partir desses pull requests: o estudo de fatores não rodou com o desfecho
real, e a pasta `experimentos/fatores_2013_2018/saida/` não existe.
 
**Decisão.**
 
- O conteúdo completo dos três entra no `main` por **um pull request novo, revisado e aprovado por outro
  integrante** (este, a partir do topo da pilha). A revisão deste PR vale como a revisão que faltou ao #5, ao
  #7 e ao #8.
- **Nada de pull request empilhado daqui em diante** sem que o anterior já esteja no `main`; e o branch é
  apagado logo depois do merge, para o GitHub trocar a base dos PRs seguintes.
- O protocolo da seção C só vale como "registrado antes de rodar" depois que este PR entrar no `main`. A
  execução do estudo de fatores espera por isso **e** pela revisão independente do código contra o protocolo.
 
**Evidência:** `gh pr view 5 / 7 / 8` (base de cada PR, `mergedBy`, lista de revisões vazia); `git log
origin/main` termina no merge do #4.
 
---
 
## 2026-11-15 — As colunas `_zano` do dataset são gravadas com 9 casas decimais
 
**Decisão (pesquisadora, com o ajuste de método abaixo).** O `src/dataset.py` grava as cinco colunas `_zano`
(`dim_iib_zano`, `dim_ida_zano`, `dim_idp_zano`, `dim_iep_zano`, `iie_zano`) arredondadas a 9 casas decimais
(`CASAS_ZANO`), para o `dataset/escolas_rr_v0.2.0.csv` ser o mesmo arquivo em qualquer máquina. As demais
colunas de ponto flutuante não são arredondadas. A versão continua 0.2.0 (não lançada).
 
**Motivo.** O `iie_zano` é a componente principal das quatro dimensões, calculada pelo numpy/LAPACK, e a ordem
das operações de ponto flutuante muda entre plataformas: ele difere na 15ª casa decimal entre Windows e Linux
(diferença máxima medida pela pesquisadora, `RUIDO_PLATAFORMA` em `src/dataset.py`). Por isso o
`test_regerar_da_o_arquivo_versionado` falhava fora da máquina de quem gerou o arquivo, e o `rodar_tudo.py`
deixava o dataset modificado no `git status`.
 
**Por que 9 casas, e não 12 algarismos significativos (o pedido original).** Arredondar não garante, sozinho, o
mesmo arquivo: um valor que esteja mais perto de uma fronteira de arredondamento do que a diferença entre as
plataformas pode ir para lados diferentes em cada máquina. Medido por código antes da escolha: com 12
algarismos significativos, e também com 12 casas decimais, há valores do `iie_zano` muito mais perto de uma
fronteira do que essa diferença; com 9 casas, todos os valores ficam a uma distância bem maior. O
`testes/test_dataset.py::test_zano_longe_das_fronteiras_de_arredondamento` exige que cada valor fique a pelo
menos 10 vezes essa diferença de uma fronteira (`FOLGA_MINIMA`). Se um dado novo cair perto de uma fronteira, o
teste falha antes de o arquivo divergir entre máquinas. A escolha usou só os valores das `_zano`, que nenhum
estudo do projeto usa, e nenhuma relação com o desfecho.
 
**Por que só as `_zano`.** As outras colunas de ponto flutuante vêm da leitura de texto do INEP ou de contas
IEEE simples (diferença, divisão por um inteiro, média de quatro termos), que dão o mesmo resultado em qualquer
máquina. O teste confere que o arredondamento não as toca.
 
**Teste de equivalência.** O `testes/test_equivalencia.py::test_base_atual_identica` comparava a base com
igualdade exata. Agora compara o `IIE_zano` com tolerância absoluta de 1e-12 (`TOLERANCIA_PLATAFORMA`), muito
acima da diferença entre plataformas e muito abaixo de qualquer diferença com significado. É a única coluna
com diferença observada; as outras continuam exatas.
 
**Consequência.** Das 44 colunas da v0.1.0, as 39 que não são `_zano` continuam idênticas valor a valor; as 5
`_zano` diferem da v0.1.0 só pelo arredondamento (menos de meio passo de 9 casas). O estudo de fatores não usa
nenhuma `_zano` (`docs/PROTOCOLO.md`, C.3).
 
**Evidência:** `testes/test_dataset.py` (regeração byte a byte, folga às fronteiras de arredondamento) e
`testes/test_equivalencia.py`.
 
---
 
## 2026-11-15 — A etapa 01 roda num clone limpo, sem `dados/origem/` (issue #6)
 
**Decisão.** Sem a pasta `dados/origem/indicadores/`, que fica fora do git (regra 2), a etapa 01
(`src/estendida/01_tx_rend_bruto.py`) não para mais com `FileNotFoundError`. Ela avisa que não há zips e lê
cada ano do cache versionado em `dados/cache/tx_rend/`, o mesmo caminho que já seguia para qualquer ano sem
zip. Com isso, o `python rodar_tudo.py` funciona num clone limpo, como o `README.md` diz.
 
**Alternativa descartada:** criar as pastas vazias automaticamente. Seria escrever em `dados/origem/`, que é
somente leitura (regra 1), e esconderia o fato de que nenhum zip foi conferido.
 
**Evidência:** `testes/test_etapa01_sem_origem.py` (sem a pasta, nenhum zip e nenhum erro; o cache cobre todos
os anos da etapa) e o `rodar_tudo.py` num clone limpo, sem `dados/origem/`.
 
---
 
## 2026-11-15 — PROTOCOLO: o que acontece depois da execução, e os títulos do protocolo preservado
 
**Decisão (pesquisadora).**
 
- O `docs/PROTOCOLO.md` ganha a **seção D, "Depois da execução"**, que vale para todo estudo. Ela diz por que a
  execução é única e o que acontece depois: as saídas ficam congeladas; tudo é relatado como saiu; um erro
  descoberto depois só justifica nova execução se for um defeito em relação ao protocolo, registrado antes, com
  os dois resultados relatados lado a lado; mudar o desenho depois de ver o resultado é estudo novo; e o controle
  negativo reprovado é a exceção, porque a execução para antes de qualquer associação real ser vista. Nada no
  desenho da seção C muda.
- Os títulos do protocolo da Etapa 4, preservado no fim do arquivo, descem dois níveis (`#` → `###`), para não
  ficarem no mesmo nível das seções A a D. O texto não muda. A entrada de 2026-11-15 acima (o protocolo do
  estudo de fatores) dizia que o protocolo antigo estava preservado byte a byte; a partir daqui, ele está
  preservado **com o texto igual e os títulos rebaixados**, e isso deixa de ser uma conferência feita uma vez:
  o `testes/test_protocolo.py` confere o texto contra o original (`a56482d`) a cada execução dos testes.
 
**Evidência:** `testes/test_protocolo.py`.
 
---
 
## 2026-11-15 — Conferência do código do estudo de fatores contra o protocolo, e o que foi corrigido
 
**O que foi feito.** O `experimentos/fatores_2013_2018/fatores.py` foi conferido contra as seções B, C e D do
`docs/PROTOCOLO.md`, seção por seção, antes de qualquer execução. **Essa conferência não foi independente:** foi
feita pelo mesmo autor do código (o assistente de programação, na mesma sessão). Ela não substitui a revisão do
código por outro integrante, que continua sendo condição para a execução.
 
**Corrigido antes de qualquer execução** (um commit cada, todos com teste em `testes/test_fatores.py`):
 
1. **As saídas não podiam entrar no git**, porque o `.gitignore` ignorava toda pasta `saida/`. Há agora uma
   exceção para `experimentos/fatores_2013_2018/saida/`. Com a pasta versionada, a trava "recusa se `saida/`
   existe" vale em qualquer clone depois que as saídas forem commitadas.
2. **A figura principal trocava os rótulos** quando o AF e o EM tinham fatores diferentes (a regra dos 30 pode
   excluir categorias diferentes em cada etapa): os dois painéis compartilhavam o eixo y. Cada painel tem
   agora o seu eixo.
3. **O commit do cabeçalho podia não ser o código que rodou.** `executar()` recusa rodar com a árvore do git
   suja, antes de calcular qualquer coisa, e o cabeçalho leva o commit e o branch.
4. **A robustez da janela 2012–2019 reaplicava a regra dos 30**, contra o C.13 (a tabela 0 é o único lugar).
   Ela usa agora as categorias de `dependencia` da tabela 0 da janela principal, e as linhas retiradas vão
   para o `08_robustez.csv`.
 
**Corrigido junto, sem efeito em nenhum veredito:** o `07_controle_negativo.csv` ganhou os R² do desfecho
embaralhado; a tabela 0 ganhou a contagem por ano; o `02_correlacao.csv` passou a incluir as dummies das
categóricas; a contagem de previsões fora de [0, 100] deixou de truncar a média das sementes e existe também
dentro da amostra; a figura leva o commit, o branch e o sha256 do dataset.
 
**Conhecidas, não corrigidas; não mudam vereditos:**
 
- **A comparação da C.8 não sai pronta num arquivo.** O `06_permutacao.csv` traz as importâncias e o
  `04_fatores.csv` os efeitos padronizados; pôr as duas ordens lado a lado fica para o relatório, que só
  reorganiza os dois arquivos (regra 4).
- **A família de Holm é calculada sobre os p que existem.** Um coeficiente sem nenhuma reamostragem válida
  sairia da família, e o `n_familia` do 04 ficaria diferente do `familia_f7` da tabela 0. Depois da regra dos
  30 isso é praticamente impossível; se acontecer, as duas contagens ficam nos arquivos e a diferença é
  relatada.
- **O modelo só com o ano passa por outro caminho numérico.** Com só as dummies de ano, o pré-processamento
  devolve uma matriz esparsa, e a regressão linear e a Ridge usam outro algoritmo para ela. A diferença, medida
  em dados sintéticos, fica na última casa de ponto flutuante das previsões e não aparece no R².
- **`executar()` pode ser chamada direto**, sem passar pelo `main()` e pela recusa de `saida/` existente. A
  recusa da árvore suja vale nos dois caminhos; a de `saida/` existente, só na linha de comando.
 
**Leituras que o código fez onde o protocolo não é explícito** (ficam registradas; nenhuma muda veredito): do
modelo secundário só o `iie_prop` é relatado; o IC da importância por permutação junta sementes, dobras e
repetições; na janela 2012–2019, o ano de referência das dummies é 2012.
 
**Seção D do protocolo.** Acrescentado o item 6, a falha técnica no meio da execução: as saídas parciais são
guardadas numa pasta separada, a falha é registrada aqui e a execução é refeita com o mesmo commit; como as
sementes são fixas, os números são idênticos.
 
**Evidência:** `testes/test_fatores.py` (rótulos da figura com exclusões diferentes, recusa da árvore suja,
robustez com as categorias da tabela 0, colunas das saídas) e `git check-ignore` na pasta de saídas.
 
---
 
## 2026-11-15 — Revisão do João no PR #9: o que mudou no protocolo antes do merge
 
**A revisão.** O João revisou o pull request #9 em 2026-11-15: clone limpo, `rodar_tudo.py` verde, leitura do
código do dataset e das seções C e D do protocolo. Ele pediu quatro ajustes de texto na seção C antes do
merge, porque depois dele o desenho do estudo congela. O texto dele está, literal, em
`docs/revisoes/2026-11-15_joao_pr9.md`. Todos os pedidos usam só contagens e relações entre preditores, sem o
desfecho (regra 7). Nenhum ajuste exigiu rodar o estudo.
 
**Decisões (pesquisadora), item por item:**
 
1. **Regra dos 30 (C.3): opção (a) do revisor.** Uma categoria de `dependencia` só entra na regressão da
   etapa com pelo menos 30 escolas-ano **e** pelo menos 10 escolas distintas; senão sai, com as duas contagens
   na tabela 0. Motivo: o bootstrap sorteia escolas, então a regra tem de contar na unidade da inferência; uma
   categoria que passa nas escolas-ano com poucas escolas apoiaria o coeficiente em poucas unidades.
   Consequência esperada, pelas contagens do revisor: no EM, a Federal e a Municipal saem, e a rede deixa de
   ser fator nessa etapa. **Alternativa descartada:** a opção (b), manter a regra e avisar no C.12 que o
   coeficiente sairia INCONCLUSIVO; ela deixaria na família de Holm um teste que já se sabe sem apoio.
2. **Referência Urbana (C.3).** O motivo passa a ser só "o fator de interesse é ser rural"; a localização
   urbana não é a categoria mais ampla. Para Estadual, "categoria ampla" continua valendo. O ajuste do modelo
   não muda.
3. **Colinearidade (C.12 e C.14).** Fica registrada antes de rodar a expectativa de muitos INCONCLUSIVO nas
   dimensões de infraestrutura nas duas etapas, e a leitura: cada efeito vale com os outros constantes; a
   divisão entre localização e infraestrutura é instável; "Rural" soma escolas indígenas e de difícil acesso,
   ainda sem marcação no dataset (meta M1).
4. **`OneHotEncoder(handle_unknown="ignore")` (C.7).** Declarado, para uma categoria ausente no treino de uma
   dobra não parar a execução única.
 
**O que o revisor viu antes da execução.** Durante a revisão, o João olhou, por engano, a **média de
`abandono_t` por etapa × localização na janela 2013–2018** (um comando de conferência que incluiu o desfecho).
**Nenhuma decisão acima se baseou nisso:** os itens 1 a 4 usam só contagens e relações entre preditores, e a
escolha da opção (a) no item 1 é sobre a rede, não sobre a localização. Fica registrado no mesmo espírito dos
"anos já olhados" (C.2): uma pessoa do grupo conhece essas médias antes da execução, e nada no desenho pode
mudar por causa delas.
 
**Fora do protocolo.** O `README.md` passa a pedir Python 3.12 ou mais recente (o revisor rodou em 3.14). As
outras duas notas opcionais do revisor (o rótulo `GUSTAVO:` no cabeçalho do pipeline e o aviso da etapa 01 para
quem quer reconstruir o cache a partir dos zips) ficam para depois.
 
**Evidência:** `docs/revisoes/2026-11-15_joao_pr9.md` e os commits de texto do protocolo neste pull request.
 
---
 
## 2026-11-15 — Execução do estudo de fatores antes da aprovação formal do PR #9
 
**Decisão (pesquisadora).** Execução do estudo de fatores no branch `integracao/gabriela`, antes da aprovação
formal do PR #9 e sem PR do código. O protocolo recebeu a revisão do João, com os comentários aplicados
(commits `76e2256` a `15181ae`), mas ainda não a aprovação. O código foi conferido pela autora-agente (revisão
não independente) e por testes com dados sintéticos em Windows (Claude Code) e em Linux (Claude, sessão de
chat, no commit `9678207`: `rodar_tudo.py` com 109 aprovados e 2 pulados, por falta dos zips do INEP;
`test_fatores.py` com 21 de 21; `git status` limpo depois de regerar).
 
**Desvio registrado.** Isso desvia da regra 10 e da seção B.6 do `docs/PROTOCOLO.md` (o protocolo no `main`
por pull request revisado antes de qualquer execução) e da regra 12.
 
**Consequência.** A partir desta execução, o protocolo fica congelado: a aprovação do #9 passa a confirmar o
que rodou, e qualquer mudança pedida depois vira um estudo novo, com protocolo próprio.
 
**Data pública do protocolo.** O protocolo não foi depositado em repositório externo: ele tem data pública só
pelo push no GitHub (branches `docs/leva-pilha-ao-main` e `integracao/gabriela`), feito antes da execução.
 
---
 
## 2026-11-18 — Merge direto da correção do `test_sem_executar_nada_roda` (desvio da regra 12)
 
**O que aconteceu.** Depois do commit `c2b9adb` (saídas do estudo de fatores versionadas), a pasta
`experimentos/fatores_2013_2018/saida/` existe em todo clone, e o `testes/test_fatores.py::test_sem_executar_nada_roda`,
que conferia a pasta real, falhava em qualquer máquina (os "109 aprovados" de 2026-11-15 são do commit `9678207`,
anterior às saídas). O teste passou a usar uma pasta temporária, como o `test_executar_recusa_saida_existente`
(commit `62e66a9`). O Gustavo mergeou direto na `integracao/gabriela`, sem revisão, em 2026-11-18.
 
**Alcance.** Duas linhas num teste; o que ele confere não mudou. `python rodar_tudo.py` no Windows, sem os zips:
109 aprovados, 2 pulados.
 
---
 
## 2026-11-18 — Os zips de 2007–2018 entram no manifesto (registro, depois conferência)
 
**O que faltava.** Na migração (2026-11-11), o `src/aquisicao.py` veio do `abandono-escolar`, onde o manifesto só
tinha 2019–2025; de 2007–2018 veio só o cache do Gustavo (`dados/cache/`). A aquisição só obtém o que o manifesto
lista, com sha256, e não havia como pôr um ano novo nele. Por isso 2007–2018, que contêm a janela de todas as
análises, "não podem ser reverificados" (`dataset/DICIONARIO.md`), e nenhuma coluna nova do Censo pode entrar
nesses anos (o cache só tem as 22 colunas dos 18 itens).
 
**Decisão (Gustavo).** O `src/aquisicao.py` ganha o registro de anos novos, em dois passos com revisão no meio:
 
1. `python -m src.aquisicao --registrar 2007-2018 --baixar` (ou `--origem-local PASTA`): raspa as páginas do INEP
   (microdados e aba de cada ano de tx_rend), baixa os zips de microdados e de rendimento por escola dos anos que o
   manifesto ainda não tem para `dados/cache_download/registro/` (nunca para `dados/origem/`), grava a proposta de
   linhas em `dados/cache_download/registro/manifesto_proposto.csv` e acrescenta os links novos ao
   `src/fontes_inep.csv`, sem mexer nas linhas existentes;
2. depois de revisada a proposta, `python -m src.aquisicao --aplicar-registro` acrescenta as linhas ao
   `dados/MANIFEST.csv`, antes das de 2019 da mesma tabela; recusa tudo se um arquivo já registrado vier com outro
   sha256.
 
Depois disso, a aquisição normal (`--baixar` ou `--origem-local`) leva os zips para `dados/origem/` conferindo o hash,
como para 2019–2025. O nome registrado é o publicado pelo INEP, que muda de padrão ao longo dos anos
(`tx_rendimento_escolas_2007.zip`, `TX_REND_ESCOLAS_2018.zip`, `tx_rend_escolas_2019.zip`, conferidos nas abas do
INEP nesta data); a tabela do zip sai do nome pela mesma regra do `01_tx_rend_bruto.mapear_zips_escola`.
 
**Os links de 2007–2018 no fallback estático.** Na primeira execução (2026-11-18), o `www.gov.br` derrubou todas
as conexões do script (ConnectionResetError 10054), e a raspagem não achou nenhum link. O registro passou a usar o
fallback estático para o que a raspagem não achar, como a aquisição normal já fazia, e o `src/fontes_inep.csv`
ganhou os 24 links: os 12 de microdados lidos da captura de 2026-09-30 (`testes/fixtures/html/`, a mesma página
real, com o "Atualizado em" de cada item); os 12 de rendimento por escola lidos nas abas de cada ano do INEP em
2026-11-18, pelo assistente, fora do script. Os nomes mudam quase todo ano (`tx_rendimento_escola_2008.zip`,
`tx_rendimento_escolas_2010_19082011.zip`, `tx_rendimento_escolas_2011_2.zip`, `TAXA_REND_2016_ESCOLAS.zip`). Um
link errado não passa despercebido: o download falha ou a conferência do conteúdo diverge.
 
**Registrar não é conferir.** O sha256 só garante que o arquivo é o mesmo daqui em diante. A conferência do conteúdo
é feita por:
 
- `python src/estendida/conferir_cache.py`: refaz numa pasta temporária, com as mesmas funções das etapas 01 e 03, o
  cache de cada ano que tem zip, e compara com `dados/cache/` célula a célula (e a estatística nacional do Censo);
  grava `saida/relatorios/conferencia_cache.csv` e nunca escreve em `dados/cache/`;
- o teste 03 (`--completo`), que já lia os zips de 2007–2018 quando presentes (relatório 04, §4: 19 de 19 anos em
  14/10/2026). O `testes/test_validacoes.py` passa a exigir a frase com os anos que tiverem zip, e não só 2019–2025.
 
**Alternativas descartadas:** gravar o sha256 direto no manifesto ao baixar (o manifesto deixaria de ser a
especificação revisada do que se obtém); copiar à mão os zips antigos do projeto anterior sem registro (repetiria a
situação de outubro, com 179 zips fora do manifesto).
 
**O INEP recusou o Python; o download foi feito com o `curl.exe`.** Em 2026-11-18, também o
`download.inep.gov.br` derrubou toda conexão do `requests`, com qualquer User-Agent (diagnóstico com o do projeto e
com o de um navegador), mas aceitou o navegador e o `curl.exe` do Windows. Os 38 zips de 2007–2025 foram baixados
do zero com o `curl.exe`, a partir dos links do `src/fontes_inep.csv`, para `dados/cache_download/inep_curl/`, e
entraram pelo caminho normal: `--registrar 2007-2018 --origem-local`, `--aplicar-registro` e `--origem-local`. O
`--baixar` do projeto continua dependente do `requests` e, enquanto o INEP recusar o Python, falha: levar o download
para o `curl.exe` dentro do `src/aquisicao.py` fica como pendência.
 
**Resultado (2026-11-18, Windows, Gustavo).**
 
- **Registro:** 24 linhas novas no `dados/MANIFEST.csv` (2007–2018, microdados e rendimento por escola), o
  sha256 de cada zip baixado nesta data.
- **2019–2025 conferem com o manifesto de setembro:** os 14 zips baixados de novo têm o mesmo sha256 registrado pela
  Gabriela em 2026-09-02/15 (`adquirir`: 38 copiados, 0 faltando). O INEP não mudou esses arquivos desde então.
- **O cache é o dos zips:** `src/estendida/conferir_cache.py`, 19 anos × 2 etapas, **38 de 38 idênticos**
  (rendimento por escola da etapa 01; colunas cruas de RR e estatística nacional da etapa 03), em
  `saida/relatorios/conferencia_cache.csv`.
- A ressalva de procedência (`dataset/DICIONARIO.md`, gerada por `src/dataset.py`, e `README.md`) passa a dizer
  que os 19 anos foram conferidos contra os zips originais.
 
**Evidência:** `testes/test_registro.py` (servidor falso com o layout real das páginas; nomes reais de 2007, 2014
e 2018; página HTML no lugar do zip; idempotência; linhas existentes do manifesto e do fallback intocadas, byte a
byte) e `testes/test_conferir_cache.py` (zip sintético do Censo: idêntico, célula alterada, estatística nacional
alterada; `dados/cache/` não muda).
 
---
 
## 2026-11-18 — As saídas do levantamento das colunas do Censo entram no git
 
**O que é.** `experimentos/levantamento_colunas_censo/levantar.py` lê só os cabeçalhos dos CSV dos zips do Censo
Escolar 2007–2025 (`dados/origem/censo/`) e lista as colunas de cada ano e as candidatas a características novas
(início de M1/M6). Não lê nenhum valor nem o rendimento: não olha o desfecho (regra 7).
 
**Decisão (Gustavo).** A pasta `experimentos/levantamento_colunas_censo/saida/` ganha uma exceção no `.gitignore`,
como a `experimentos/fatores_2013_2018/saida/`, e a pasta inteira é versionada: `arquivos.csv`, `candidatas.csv`,
`colunas_outras_2025.csv`, `colunas_por_ano.csv` e `resumo.txt`.
 
**Por quê.** O levantamento só se regera com os zips do INEP, e hoje só o Gustavo os tem: o INEP recusa as
conexões do Python (`--baixar` falha; ver a entrada "Os zips de 2007–2018 entram no manifesto"). Sem os arquivos
no git, o grupo não teria como ver o resultado antes de decidir quais colunas entram no dataset.
 
**O que não é.** Não é a escolha das colunas: essa é do grupo, por pertinência, cobertura e estabilidade, e fica
registrada aqui quando for feita. "Existe no cabeçalho" não é "foi coletada"; essa conferência é um segundo passo,
só para as candidatas escolhidas.
 
**Evidência:** `experimentos/levantamento_colunas_censo/README.md` e os arquivos em `saida/`.
 
---
 
## 2026-11-18 — Pequenas correções de texto e de formato
 
**O que mudou (Gustavo).**
 
- O cabeçalho do `src/estendida/99_pipeline.py` passa a imprimir "Raiz do projeto:" no lugar do rótulo `GUSTAVO:`,
  resto da migração (nota opcional do João no PR #9, que tinha ficado para depois). Só muda o texto impresso.
- O `experimentos/fatores_2013_2018/README.md`, o `CHANGELOG.md` e o índice `experimentos/README.md` deixam de dizer
  que o estudo de fatores não foi executado: ele rodou uma vez em 2026-11-15 (entrada desse dia).
- O `README.md` diz quanto o `rodar_tudo.py` leva com e sem os zips do INEP.
- O levantamento das colunas do Censo grava as saídas com quebra de linha LF, como o `.gitattributes` as guarda no
  git; antes gravava CRLF, e regerar deixaria a pasta versionada aparecendo como modificada.
 
**Evidência:** os próprios arquivos; `python rodar_tudo.py` verde depois das mudanças.
 
---
 
## 2026-11-19 — Cache completo do Censo: todas as colunas de RR, extraídas uma vez
 
**O problema.** O cache do Censo (`dados/cache/censo/`) só guarda as 22 colunas dos 18 itens de infraestrutura.
Qualquer coluna nova (metas M1/M6 do `docs/ROTEIRO.md`; candidatas em `experimentos/levantamento_colunas_censo/`)
exigiria voltar aos zips, que hoje só o Gustavo tem, e mexer no 03, que é o único que lê o Censo. Cada grupo novo
de colunas seria mais uma leitura dos ~2 GB de zips e mais uma mudança na sequência do pipeline.
 
**Decisão (Gustavo, 2026-11-19).** Extrair uma única vez, de cada zip registrado no `dados/MANIFEST.csv`, as linhas
de Roraima com TODAS as colunas de TODAS as tabelas (inclusive as seis de 2025 e o suplemento de cursos técnicos de
2023–2024), para `dados/cache/censo_completo/`, por um script novo fora do fluxo normal,
`src/estendida/extrair_censo.py`. É o primeiro passo da reorganização do pipeline em grupos de colunas; os outros
(a pasta de grupos com o de infraestrutura, e o primeiro grupo novo) vêm em pull requests próprios.
 
- **Valores como texto, exatamente como no CSV.** O cache não converte, não troca `''` ou `'--'` por ausente e não
  renomeia (regra 1); a conversão e a regra de ausente (regra 8) ficam com quem usa a coluna.
- **Contagens nacionais por coluna** (`{ano}_{tabela}_nacional.csv`: linhas, preenchidas, numéricas, iguais a 1,
  maiores que 0). A regra de "coletada" do 03 (alguma escola do Brasil com valor 1) serve para indicadores 0/1;
  contagens precisam de outra, e cada grupo declara a sua. Com o Brasil todo contado agora, nenhum grupo precisa
  voltar aos zips.
- **Recorte por `SG_UF == "RR"`**, a mesma regra do 03; todas as tabelas têm `SG_UF` e `CO_ENTIDADE`
  (`experimentos/levantamento_colunas_censo/saida/`).
- **O cache antigo de 22 colunas fica onde está e não muda:** o 03, a base e os resultados publicados continuam
  lendo dele. Trocar o 03 para ler o cache completo é o passo seguinte, com teste de equivalência byte a byte.
- **Só leitura depois de gravado.** O script confere o sha256 de cada zip contra o manifesto antes de ler, grava
  numa pasta `.parcial` e só a renomeia para `dados/cache/censo_completo/` se todos os anos deram certo; recusa
  gravar se a pasta já existe. Para refazer e comparar, `--destino PASTA_NOVA`. Cada arquivo gravado entra no
  `dados/MANIFEST.csv` (estágio `cache`, tabela `cache_censo_completo`) com o sha256; o nome-base inclui o ano
  (`2013_escola.parquet`), porque o manifesto identifica arquivos pelo nome-base.
 
**Alternativas descartadas:** acrescentar colunas ao cache de 22 (regravaria `dados/cache/censo/`, contra a regra 1,
e mudaria os arquivos que os resultados publicados usam); guardar só as colunas candidatas do levantamento (cada
escolha nova do grupo voltaria aos zips); guardar o Brasil inteiro (centenas de MB no git, sem uso: o estudo é de RR).
 
**Aprovação.** O cache entra em `dados/cache/`, que pede o aval do grupo; o aval é a revisão do pull request.
 
**Evidência:** `testes/test_cache_censo_completo.py`: nos 19 anos, o cache completo tem as mesmas escolas, na mesma
ordem, e os mesmos valores nas 22 colunas do cache antigo, e as mesmas contagens nacionais (`n_numerico` e `n_um`
contra `nao_nulo` e `uns`); só linhas de RR, tudo texto; todo arquivo da pasta está no manifesto com o sha256 certo.
O extrator é testado com zips sintéticos (texto preservado, contagens, recusa de pasta existente).
 
---
 
## 2026-11-19 — O pipeline passa a acrescentar grupos de colunas numa etapa única
 
**O problema.** Depois da base longitudinal (02), o pipeline era uma sequência fixa só para a infraestrutura: o 03
lia os zips (ou o cache de 22 colunas) e montava os 18 itens, o 04 juntava com a base e o 05 calculava os índices.
Cada conjunto novo de colunas (metas M1/M6) exigiria mais um script na sequência, mexendo em todos os seguintes, e
voltaria aos zips.
 
**Decisão (Gustavo, 2026-11-19).** O 03, o 04 e o 05 viram:
 
- **`src/estendida/03_grupos.py`**, a etapa única que lê o 02b e, para cada grupo listado em
  `src/estendida/grupos/ligados.txt`, junta as colunas do grupo (`how="left"` a partir da base, `validate="1:1"`) e
  as derivadas, se houver; grava `saida/base_atual.parquet`;
- **`src/estendida/grupos/infraestrutura.py`**, o primeiro grupo: a regra de fonte do antigo 03 (os 18 itens e o
  `INFRA_FONTE_ARTIGO`) e o método do antigo 05 (dimensões e IIE `_zano`, `INFRA_ITENS_COMPLETOS`), sem mudança,
  lendo o cache completo do Censo (`dados/cache/censo_completo/`, entrada anterior) no lugar do de 22 colunas.
 
O 01 e o 02 não mudam de papel. A sequência fica 01 (rendimento) → 02 (base longitudinal) → 03 (grupos).
 
**O contrato dos grupos** (`src/estendida/grupos/README.md`), conferido pelo `03_grupos.py`, que para com erro:
um grupo só acrescenta colunas (nenhum nome repetido, nenhuma linha a mais ou a menos, chave única); `extrair` lê só
o cache do Censo, nunca o rendimento (regras 6 e 7); `derivar` recebe só `ANO` e as colunas do próprio grupo. Grupo
novo calcula linha a linha (regra 5); o z-score no ano da infraestrutura usa as outras escolas da base e fica como
herança declarada, porque mudá-lo mudaria os resultados publicados.
 
**A lista de grupos ligados é versionada e faz parte da versão do dataset.** Fica num arquivo, não numa opção da
linha de comando, para que dois datasets com o mesmo nome não tenham grupos diferentes. Ligar ou desligar um grupo é
decisão registrada aqui, por pull request; para um estudo, a lista é fixada no `docs/PROTOCOLO.md` antes de rodar.
Nunca se liga ou desliga um grupo olhando o resultado (regras 7 e 10).
 
**Nada muda nos resultados.** Com só a infraestrutura ligada, a `saida/base_atual.parquet` saiu idêntica byte a byte
à da sequência antiga (mesmo sha256), e a tabela do grupo é idêntica ao antigo `03_censo_features.parquet`; os
relatórios `fontes_features_censo.csv` e `indices_infra_parametros.json` também saíram idênticos. O `docs/PROTOCOLO.md`
(congelado desde 2026-11-15) cita `src/estendida/05_indices_infra.py` para o `_zano`: o código citado está, sem
mudança, em `src/estendida/grupos/infraestrutura.py`.
 
**O que mudou junto.**
 
- Os arquivos intermediários `03_censo_features.parquet`, `04_base_com_censo.parquet` e `05_base_com_indices.parquet`
  dão lugar a `03_grupo_infraestrutura.parquet` e `03_base_com_grupos.parquet`. Os validadores (`testes/01`, `02` e
  `03_validar_*`) leem os arquivos novos; o "04" deles é a base com os itens, sem as derivadas. A seção E do
  `testes/03_validar_censo_pos04.py` continua recomputando a regra de fonte a partir do cache ANTIGO de 22 colunas,
  agora como conferência independente da fonte que o pipeline lê.
- O `src/estendida/conferir_cache.py` confere o cache completo do Censo contra os zips (todas as tabelas e as
  contagens nacionais), refazendo-o numa pasta temporária com o `extrair_censo.py`.
- `--force` e `--force-year` do `01_tx_rend_bruto.py` regravavam `dados/cache/tx_rend/` a partir dos zips, contra a
  regra 1; passam a ser recusados, e o `99_pipeline.py` perde o `--force`. A conferência contra os zips é a do
  `conferir_cache.py`.
- O `--com-prop` do antigo 05 não vira opção do grupo (o pipeline nunca o usava): continua em
  `infraestrutura.calcular(..., com_prop=True)`, que o `testes/test_dataset.py` usa como implementação independente.
- Limpeza: caminhos antigos nos comentários (`gustavo/`, `programas/`), `RAIZ` definido duas vezes no 01 e no 02.
 
**Alternativas descartadas:** manter o 03, o 04 e o 05 e só acrescentar scripts depois do 05 (cada grupo novo
mudaria a sequência e reabriria os zips); escolher os grupos por opção de linha de comando (datasets diferentes
com o mesmo nome).
 
**Evidência:** `testes/test_grupos.py`: nos 19 anos, o grupo infraestrutura lendo o cache completo dá o mesmo
quadro e as mesmas fontes que o antigo 03 lendo o cache de 22 colunas; o contrato com grupos sintéticos (acrescenta
sem mudar a base, recusa chave repetida, coluna repetida, colunas não declaradas e `derivar` fora do contrato;
`derivar` não vê o rendimento). O `testes/test_equivalencia.py` (base célula a célula contra o projeto anterior) e o
`testes/test_dataset.py` (dataset byte a byte) passam sem mudança.
 
---
 
## 2026-11-20 — Inventário das colunas para escolher os grupos
 
**O que é (Gustavo).** O primeiro passo da escolha dos grupos de colunas novos:
`experimentos/selecao_grupos/01_inventario_colunas.py` lista todas as colunas do Censo de Roraima, ano a ano
(2007–2025, todas as tabelas), com a presença no layout, a coleta no Brasil, o preenchimento nas escolas de RR em
atividade e a descrição, as categorias e as notas do dicionário de dados do INEP (as 5 versões que vêm nos zips). As
saídas são CSV e um `LEIA_ME.md` gerado pelo script, feitos para outra pessoa ou outra IA ler e propor os grupos.
 
**Decisões dentro do script.**
 
- **Coletada** = alguma escola do Brasil com valor no ano (numérica > 0, ou texto não vazio), medida no cache
  completo; a marca "s" do dicionário do INEP vem ao lado, e o número de discordâncias sai no `LEIA_ME.md`.
- **Preenchimento em RR só nas escolas em atividade** (`TP_SITUACAO_FUNCIONAMENTO` = 1): de 2022 em diante o INEP
  deixa em branco as escolas paralisadas ou extintas, que não têm rendimento.
- **Sem desfecho.** O script não lê o rendimento, o dataset nem a base; a escolha dos grupos não pode olhar a relação
  com o abandono (regra 7).
 
**A pasta `saida/` é versionada** (exceção no `.gitignore`, como a do levantamento): o dicionário só se regera com
os zips, que hoje só o Gustavo tem.
 
**A escolha dos grupos não é feita aqui.** A IA ou a pessoa propõe; o grupo decide por pertinência, cobertura,
estabilidade e redundância, registra aqui e, para um estudo, fixa no `docs/PROTOCOLO.md` antes de rodar.
 
**O painel de resultados fica de lado.** O notebook `05_painel_resultados.ipynb` (proposto em 2026-11-19, não
versionado) foi guardado num stash local (`git stash list`, "painel de resultados"); o gráfico de fatores dele usava
a escala 0→1 e precisa ser trocado pelo efeito que decide antes de voltar.
 
**Evidência:** `experimentos/selecao_grupos/saida/LEIA_ME.md`.
 
---
 
## 2026-11-20 — Estudo E (v0): as colunas do Censo entram brutas, por filtro mecânico, num estudo exploratório
 
**Decisão (Gustavo).** Para ter um resultado ainda nesta data, as colunas do cache completo do Censo entram nos
modelos **brutas**, escolhidas por um filtro mecânico de saúde que só olha preditores (`docs/PROTOCOLO.md`, E.2):
- prefixo `QT_`/`IN_`;
- fora as proibidas e as 22 colunas-fonte da infraestrutura;
- ≥ 95% preenchidas em cada ano de 2013 a 2024;
- inteiras e não negativas, `IN_` só 0/1;
- nenhum valor com mais de 99% em 2013–2018.
 
Resultado: 124 colunas, lista fechada no protocolo. As seis faixas de idade das matrículas ficam declaradas
parcialmente mecânicas (regra 6). Nenhuma coluna calculada é criada: só a infraestrutura (18 → 4 → 1) tem base
em artigo publicado. As outras derivações, como razões e transformações, ficam para depois da revisão coluna a
coluna.
 
**Motivo.** A mudança de pergunta de 2026-11-14 registrou que a janela não tinha matrículas, escola indígena nem
dados de docentes. O cache completo do Censo (2026-11-19) passou a ter essas colunas. A revisão coluna a coluna
pela metodologia de grupos (`docs/notas/METODOLOGIA_GRUPOS.md`) leva semanas. A versão 0 mede, com as colunas
como estão, se elas mudam o quanto se explica e a lista de risco.
 
**Travas, aceitas pelo Gustavo:**
1. o filtro é mecânico e decidido antes, sem desfecho (regra 7);
2. há protocolo antes de rodar, e o estudo é marcado exploratório (anos já vistos);
3. o desfecho de 2025 fica fechado;
4. a limpeza que vem depois é guiada pela qualidade do dado e nunca por "a métrica subiu". O desempenho só volta
   a ser medido em marcos com protocolo próprio.
 
**Desvio da regra B.6 e da regra 12.** O protocolo vai para o branch `estudo/e-censo-bruto-v0` por commit e
push antes da execução, o que lhe dá data pública. Ele não passa antes por pull request revisado. A revisão
acontece no pull request da execução.
 
**Alternativa descartada:** revisar cada grupo de colunas antes de qualquer modelo. É o caminho certo para a
versão final e continua sendo o próximo passo, mas não cabe no prazo.
 
**Consequências:**
- o `dataset/escolas_rr_v0.2.0.csv` e o `src/estendida/grupos/ligados.txt` não mudam;
- o grupo `censo_bruto_v0` existe, mas não é ligado;
- os resultados dos estudos anteriores continuam valendo.
 
**Evidência:** `docs/PROTOCOLO.md`, seção E.
 
**Interpretação registrada antes de rodar (Gustavo).** "Coluna constante na etapa" (E.2) é medida separadamente no universo da Parte 1 (S2, S2r) e no da Parte 2 (A+, B+), só com os preditores; as duas contagens saem no `01_universo.csv`.
 
---
 
## 2026-11-20 — Resultado do estudo E (v0)
 
**O que aconteceu.** A execução única (commit `b5c21a9`) terminou sem parar: o filtro devolveu a lista fechada,
o controle negativo passou e a equivalência com o estudo C passou.
 
**Resultado.**
- **E1:** NÃO ACRESCENTA nas duas etapas (AF e EM). Com as colunas brutas, o R² fora da amostra cai em relação
  ao S1.
- **E2:** F9 e F10 sem GANHO em nenhuma comparação (cada uma deu SEM GANHO PRÁTICO ou INCONCLUSIVO).
 
**Auditoria (Gustavo).** A auditoria das saídas encontrou **sobreajuste**, por dois motivos:
1. **colunas redundantes:** o protocolo E não incluiu a regra de redundância |r| > 0,90 entre preditores;
2. **escala e valores extremos das contagens brutas.**
 
Por isso, o ranking da importância por permutação (`06_permutacao.csv`) **não deve ser lido como importância**.
Ele é só descrição do modelo sobreajustado.
 
**As saídas entram no git** com este registro, como previsto no `experimentos/censo_bruto_v0/README.md` (seção D).
 
**Evidência:** `experimentos/censo_bruto_v0/saida/` (`RELATORIO.md`, `05_f8.csv`, `08_previsao_testes.csv`).
 
---
 
## 2026-11-20 — Grupos do Censo ligados
 
**Decisão (Gustavo).** As 124 colunas da lista fechada do estudo E (`censo_bruto_v0.COLUNAS`) entram na base como
**7 grupos**, um por bloco de `censo_bruto_v0.BLOCOS`, ligados no `ligados.txt` depois do `infraestrutura`:
`censo_matriculas`, `censo_docentes`, `censo_turmas_salas`, `censo_equipamentos`, `censo_oferta_turno`,
`censo_escola_indigena` e `censo_predio_servicos`. O código comum fica em `grupos/_censo_comum.py`, que não é
grupo. A revisão vem no pull request.
 
**Motivo.** Deixar as colunas do Censo disponíveis na base para a exploração e para a limpeza coluna a coluna, que
é o próximo passo. A origem é a lista fechada do estudo E, por blocos. Nenhuma coluna foi escolhida, tirada ou
transformada olhando o desfecho (regra 7). As colunas entram **brutas**. A auditoria do estudo E encontrou
sobreajuste por redundância e escala, por isso elas ainda não são lidas como fatores.
 
**Como os grupos leem o cache.**
- **Anos 2007 a 2025.** O filtro de anos é de quem usa a base.
- **2025.** O cache divide a tabela escola em escola, docente, matricula e turma. As quatro são juntadas 1:1 por
  `CO_ENTIDADE` (`how="left"` a partir da escola, `validate="1:1"`). Cada coluna é pega onde existe **com o mesmo
  nome**, sem equivalências inventadas (regra 11). A coluna que não existe com o mesmo nome fica ausente em 2025
  e vai para `saida/relatorios/grupos_censo_2025.txt`.
- **Regra "coletada"** (`grupos/README.md`, regra 4), pelo arquivo nacional da tabela de origem: `IN_` foi
  coletada se alguma escola do Brasil tem 1, e `QT_` se alguma tem valor maior que 0. Se não foi coletada, a
  coluna fica ausente no ano inteiro. A matriz coluna × ano fica em `saida/relatorios/grupos_censo_coleta.csv`.
- **Continuidade 2023 → 2024 → 2025.** A mediana e o % preenchido de cada coluna, nas públicas em funcionamento,
  ficam em `saida/relatorios/grupos_censo_continuidade.csv`, com marca de variação da mediana acima de 50%. É só
  relatório e não bloqueia.
 
**Diferença em relação ao `censo_bruto_v0`.** Por causa da regra "coletada", os valores podem diferir dos do
`censo_bruto_v0` nos anos em que uma coluna não foi coletada: lá ficava o valor do arquivo (em geral 0), e aqui
fica ausente. O `censo_bruto_v0.py` não muda e continua não ligado, para o estudo E continuar reproduzível.
 
**Consequências.**
- A `saida/base_atual.parquet` ganha as 124 colunas, com as mesmas linhas e as colunas antigas idênticas.
- O `src/dataset.py` e o `dataset/escolas_rr_v0.2.0.csv` não mudam, porque o dataset escolhe as colunas pelo nome.
 
**Evidência:** `testes/test_grupos_censo.py` e os três relatórios em `saida/relatorios/`.
 
---
 
## 2026-11-20 — Notebook de apresentação (exploratório)
 
**Decisão (Gustavo).** O `notebooks/05_apresentacao_censo.ipynb` apresenta ao professor quatro coisas:
- o pipeline com o Censo 2007–2025;
- o filtro de saúde automático, que só olha preditores;
- o resultado oficial do estudo E, lido das saídas sem rodar nada;
- uma exploração com os anos escolhidos numa célula de configuração (`ANO_INICIO`, `ANO_FIM`, `GRUPOS`,
  `REMOVER_REDUNDANTES`, `SEMENTES_MLP`).
 
As contas ficam em `notebooks/apoio_apresentacao.py`, com testes em `testes/test_apoio_apresentacao.py`. Fica
guardada a versão executada com `ANO_INICIO = 2007`.
 
**É exploração sobre anos já vistos, sem protocolo de execução única, e não decide nada.**
- O teste é t = 2022–2023 (desfechos 2023 e 2024), anos já vistos.
- Nenhuma coluna, modelo, janela ou limiar é escolhido pelo resultado (regra 7).
- A comparação 2007+ × 2019+ é descritiva: escolher a janela pelo teste já visto não vale como prova.
 
**Trava fixa do 2025**, no código e fora da configuração:
- o desfecho de 2025 (t = 2024) nunca entra em treino nem em teste;
- t = 2024 e 2025 aparecem só na coleta e na descrição (contagens e o filtro de saúde, que só olha preditores);
- a avaliação usa no máximo t = 2023, com treino até t = 2021.
 
O `test_apoio_apresentacao.py` confere a trava com uma sentinela no desfecho de t = 2024.
 
**Exceção declarada à regra 4** ("notebook exibe, não calcula") e ao `notebooks/README.md`. As células 6 e 7
ajustam modelos ao chamar o `apoio_apresentacao.py`; o número não vem de um CSV gravado antes. É a forma pedida
para que o professor mude os anos e veja o efeito. As contas ficam fora das células, num módulo com testes. A
revisão vem no pull request.
 
**Como a exploração roda.**
- **Universo e modelos:** o universo da Parte 2 do estudo E, as réguas B1R_lag e B2, e Ridge(alpha=1.0) e o MLP do
  professor nos conjuntos A, A+, B e B+.
- **Redundância:** a regra |r| > 0,90 entre preditores é calculada só nas linhas de treino, na ordem fixa: as
  quatro dimensões da infraestrutura primeiro, depois os grupos na ordem da lista e as colunas em ordem alfabética.
- **Pré-processamento:** dentro do `Pipeline`, ajustado só no treino.
- **Métricas:** Recall@20% (média dos dois anos) e MAE, com IC pelo bootstrap agrupado por escola (1.000
  reamostragens).
- **Filtro de saúde:** o preenchimento é medido nos anos escolhidos até 2024, e a informação nos anos de treino.
  Na comparação de janelas, o filtro e a redundância são refeitos com os anos de cada janela.
 
**Evidência:** `notebooks/05_apresentacao_censo.ipynb` (executado) e `testes/test_apoio_apresentacao.py`.
 
---
 
## 2026-11-20 — Notebook de apresentação simplificado
 
**Decisão (Gustavo).** O `notebooks/05_apresentacao_censo.ipynb` fica mais simples e tem quatro partes:
1. o carregamento dos dados dos anos escolhidos, que já existia;
2. a aplicação dos modelos;
3. o resultado prático de cada modelo;
4. um gráfico final com cada modelo em cada ano.
 
Saem do notebook a tabela do filtro de saúde, o resultado oficial do estudo E e a comparação 2007+ × 2019+. O
resultado do estudo E continua em `experimentos/censo_bruto_v0/saida/`.
 
**Como os modelos são aplicados: previsão ano a ano.**
- **Treino e teste.** Para cada ano t, cada modelo é treinado com todos os anos anteriores (de `ANO_INICIO` a
  t − 1) e prevê o abandono de t + 1 das escolas de t. Os anos de treino só têm desfechos já conhecidos quando se
  faz a previsão.
- **Anos de teste.** O primeiro ano de teste tem pelo menos 2 anos de treino antes, e o último é t = 2023.
- **Universo.** O da Parte 2 do estudo E, com AF e EM separados.
- **Modelos.** A régua (o abandono de t − 1), Ridge(alpha=1.0), Random Forest (300 árvores, `min_samples_leaf=5`),
  Gradient Boosting (`HistGradientBoostingRegressor`, padrão) e o MLP do professor (média de `SEMENTES_MLP`
  sementes). Os hiperparâmetros são fixos, sem ajuste.
- **Preditores.**
  - Entram sempre o abandono e a reprovação de t − 1 e a variação defasada, mais a localização e a dependência.
  - Entram também as quatro dimensões da infraestrutura e as colunas do Censo dos grupos escolhidos.
  - **Saúde e redundância**, medidas só no treino de cada ano e sem olhar o desfecho (regra 7): sai a coluna com
    menos de 95% de preenchimento ou com mais de 99% dos valores num único valor, e sai a coluna com |r| > 0,90
    com outra que veio antes. A ordem é fixa: infraestrutura, grupos na ordem da lista, colunas em ordem
    alfabética.
  - A imputação e a padronização ficam dentro do `Pipeline`, ajustadas só no treino.
- **Métricas.** As 20% das escolas com maior previsão são apontadas como de alto risco e comparadas com o
  `alto_risco_t1`: Recall@20%, Precisão@20% e F1@20%. Há também R² e MAE da previsão do abandono. A tabela mostra
  a média dos anos previstos e o gráfico mostra cada ano. Não há IC nem veredito: é descritivo.
 
**Continua valendo** o que está na entrada "Notebook de apresentação (exploratório)": é exploração sobre anos já
vistos, não decide nada, é a exceção declarada à regra 4, e a trava do 2025 fica no código (o desfecho de 2025
nunca entra em treino nem em teste).
 
**Evidência:** `notebooks/05_apresentacao_censo.ipynb` (executado com `ANO_INICIO = 2007`) e
`testes/test_apoio_apresentacao.py`.
 
**Acréscimo (Gustavo): colunas mais relevantes de cada modelo.** O notebook mostra, para cada modelo e etapa, a
importância por permutação de cada coluna de entrada: o quanto o MAE (pp) piora no último ano previsto (teste em
t = 2023, treino com os anos anteriores) quando a coluna é embaralhada. A conta usa 5 repetições, e no MLP é a
média das sementes. A tabela mostra as 10 primeiras, e a lista completa, com todas as colunas, fica na variável
`imp` (regra 7: todas reportadas, inclusive as nulas). É descrição do modelo, não causa, e não escolhe nem tira
nenhuma coluna.
 
## 2026-11-25 — Contratos `pares.csv` e `importancias.csv` (proposta da issue #15)
 
**Decisão (João, proposta; aguarda a aprovação do Gustavo e da Gabriela no pull request).** As partes do
esqueleto de previsão do ano seguinte (#16–#22) trocam dados por dois arquivos, descritos em
`experimentos/previsao_t1/CONTRATO.md` e conferidos por `experimentos/previsao_t1/contrato.py`:
- **`pares.csv`**, largo: uma linha por escola × ano t × etapa, com o alvo `abandono_t1` e uma coluna por
  preditor, com os nomes do `dataset/DICIONARIO.md`. AF e EM no mesmo arquivo, pela coluna `etapa`.
- **`importancias.csv`**, uma linha por modelo × recorte × etapa × semente × variável; as sementes não são
  agregadas no arquivo, para que quem lê veja a variação entre elas.
 
**Por quê.** Os formatos foram conversados pelos três, mas não ficaram escritos em lugar nenhum. O largo com os
nomes do dataset é o desenho do `escolas_rr_v0.2.0.csv`, então o `dados.py` (#17) só une e filtra, e o mesmo
código dos modelos roda nos pares sintéticos e nos reais. O validador transforma em erro as regras 5, 6, 8, 9 e
11 do `CLAUDE.md` que dependem só do formato: nenhuma coluna de t+1 nem `_zano` entre os preditores, nunca as três
taxas do mesmo ano juntas, `co_entidade` como texto, alvo nunca vazio.
 
**Evidência.** `testes/test_previsao_t1_contrato.py`: os exemplos do `CONTRATO.md` passam no validador; o
sintético segue o contrato, é reprodutível e recupera os efeitos plantados; cada violação é denunciada pelo motivo
certo. Nenhum dado real é lido.
 
**Revisão do PR #24 (Gustavo e Gabriela): o que mudou no contrato antes do merge.**
- **A persistência passa a ser o `abandono_tm1`** (pedido do Gustavo). A previsão de t+1 é feita no começo de t+1,
  quando o rendimento de t ainda não foi publicado (`docs/BASELINE.md`, seção 1; `docs/PROTOCOLO.md`, 4.1). As
  taxas de t (`aprovacao_t`, `reprovacao_t`, `abandono_t`) podem ficar no arquivo, mas nunca são preditoras, e o
  histórico passa a ser `abandono_tm1`, `abandono_tm2` e `variacao_abandono_defasada`, que nunca entram as três
  juntas (colineares). O sintético planta o `abandono_tm1` e vai até t = 2024, para o teste final trancado do #16.
  Fica igual ao que o `modelos.py` (#26) e o `rodar.py` (#28) já usam.
- **Tipos: exceção declarada à regra 9** (item 1 da Gabriela). No `pares.csv`, todo número que não é ano é `float64`
  com `NaN`, inclusive os indicadores 0/1, em vez de `Int8`/`Float64` nullable: o scikit-learn não aceita `pd.NA`.
  Ausente continua ausente (regra 8). O `ler_pares` aplica os tipos e o validador os exige, então a docstring
  passa a dizer a verdade. `co_entidade` e as categorias continuam texto.
- **Texto de verdade** (item 2): uma coluna `object` com inteiros não passa mais por texto; vale para o
  `co_entidade` e para as categorias.
- **`aprovacao_tm1`** (itens 3 e 4): não existe no dataset v0.2.0. Fica no contrato como coluna futura, com a regra
  de nunca entrar junto com `reprovacao_tm1`, e o comentário no `contrato.py` explica por que o abandono não pode
  ser reconstruído pelas outras taxas.
- **Ficam com a Gabriela, fora deste PR:** qual das taxas sai no `pares.csv` real (#17) e o uso, na validação, de
  anos de desfecho que já foram teste (regra 10; PROTOCOLO e revisão do #25).
 
## 2026-11-29 — Rede bipartida algoritmo–variável por recorte (issue #20)
 
**Decisão (João; revisão do Gustavo no pull request).** `experimentos/previsao_t1/redes.py` lê o `importancias.csv`
e monta uma rede por recorte × etapa × histórico (AF e EM, com e sem histórico, são modelos diferentes). O peso da
aresta algoritmo → variável sai, dentro de cada modelo, em três passos nesta ordem:
1. média do ΔMAE nas sementes de permutação;
2. média negativa truncada em zero;
3. divisão pela soma do modelo, de modo que os pesos de cada algoritmo somam 1 (se a soma for 0, todos os pesos
   ficam 0).
 
**Por quê.** A issue pede normalizar dentro de algoritmo × recorte e truncar os negativos; a ordem e a forma da
normalização não estavam escritas. Truncar depois da média evita que uma semente ruim zere uma variável que, em
média, importa. Dividir pela soma dá a cada algoritmo um voto do mesmo tamanho, sem depender da escala do ΔMAE, que
muda muito entre algoritmos. Todas as variáveis ficam na tabela, inclusive as de peso 0 (regra 7).
 
**O `supera_persistencia` não filtra modelos.** Ele vai para a tabela só para ser reportado. Filtrar a rede por ele
faria os anos de validação, que já foram teste, escolherem modelos (regra 10; ponto levantado pela Gabriela no
PR #24).
 
**Sem biblioteca de grafos.** A rede é uma tabela de arestas (`redes.csv`) com a função `matriz()` para a matriz de
adjacência; não entra pacote novo no `requirements.txt`. A multiplex e o acoplamento ficam para a R2 completa.
 
**Evidência.** `testes/test_previsao_t1_redes.py`, só com o `importancias.csv` sintético e tabelas pequenas feitas à
mão: a ordem dos passos, a independência da escala e entre recortes, o `supera_persistencia` sem efeito nos pesos e
as plantadas com os maiores pesos em todas as redes.
 
## 2026-11-29 — Rankings de variáveis: grau ponderado, Borda e média de posições (issue #21)
 
**Decisão (João; revisão do Gustavo no pull request).** `experimentos/previsao_t1/rankings.py` lê o `redes.csv` e,
para cada rede (recorte × etapa × histórico), ordena as variáveis de três formas, na mesma estrutura
(`rankings.csv`, uma linha por rede × agregador × variável, com `valor` e `posicao`):
- **grau ponderado**: a soma dos pesos da variável na rede (de 0 ao número de algoritmos);
- **Borda**: cada algoritmo ordena as variáveis pelo peso e dá `n_variaveis − posição` pontos; soma dos pontos;
- **média de posições**: a média, entre os algoritmos, da posição da variável.
 
Pesos iguais num algoritmo dividem a posição média; na posição final, valores iguais ficam com a mesma posição. O
`redes.rodar` grava os rankings junto com a rede, então o `rodar.py` (#22) os produz sem mudança.
 
**Registro.** Numa rede, todos os algoritmos usam o mesmo X, e aí Borda e média de posições dão sempre a mesma
ordem (os pontos de Borda são uma função linear da média). Eles só se separam com X diferentes entre algoritmos.
Os dois ficam porque a issue pede os três; o grau ponderado é o único que olha o tamanho do peso. A GCMN e os
rankings que juntam vários recortes ficam para a R1/R3 completas.
 
**Evidência.** `testes/test_previsao_t1_rankings.py`: as contas de cada agregador numa rede feita à mão, os
empates, a equivalência de Borda e média com o mesmo X e a separação com X diferentes, e o teste de sanidade da
issue (as plantadas do sintético no topo dos três rankings, em todas as redes).
## 2026-11-27 — Recortes da previsão de t+1: janela expansiva, folga de 1 ano e teste final trancado (issue #16)
 
**Decisão (Gustavo).** `experimentos/previsao_t1/recortes.py` divide os pares (`pares.csv`, #15) em treino e
validação por ano:
- **Folga de 1 ano.** Para validar os pares de `ano` = t_v (desfecho de t_v + 1), o treino só usa pares com
  `ano_alvo` ≤ t_v − 1, ou seja, `ano` ≤ t_v − 2. `folga=0` existe só como sensibilidade, rotulada como limite
  superior.
- **Janela expansiva**, sempre a partir do primeiro ano disponível, com pelo menos 3 anos de treino
  (`MIN_ANOS_TREINO`). Com t = 2008–2024, os recortes vão de `expansiva_2012` (treino 2008–2010) a `expansiva_2023`
  (treino 2008–2021). A janela deslizante fica para a versão completa.
- **Teste final trancado:** o par t = 2024 → desfecho de 2025 sai antes de qualquer conta e nunca aparece em recorte
  algum; um recorte que o contenha dá erro. Nenhuma função do módulo devolve essas linhas.
 
**Por quê.** A previsão do abandono de t+1 é feita no começo de t+1, e nesse momento o INEP ainda não publicou o
rendimento de t: o último desfecho conhecido é o de t − 1. É a mesma razão da régua B1R_lag (`docs/BASELINE.md`,
seção 1) e da exclusão do dado de t (`docs/PROTOCOLO.md`, 4.1). Treinar com o desfecho de t_v usaria um dado que
ainda não existia na hora da previsão. O mínimo de 3 anos é o piso da faixa de 3 a 5 anos que o professor deu para a
janela deslizante, fixado antes de rodar. Os desfechos de 2016–2019 e 2021–2024 já foram vistos (regra 10): o que
sair desses recortes é exploratório.
 
**Evidência.** `testes/test_previsao_t1_recortes.py`: regra de tempo com folga 1 e 0, recortes esperados escritos
literalmente, teste final ausente e recorte feito à mão com ele recusado, janela expansiva, partição e filtro por
etapa, mínimo de anos, entrada não modificada, nenhum arquivo aberto, determinismo. Nenhum dado real é lido.
 
## 2026-11-27 — Modelos da previsão de t+1: persistência, Ridge, Random Forest e duas MLPs (issue #18)
 
**Decisão (Gustavo).** `experimentos/previsao_t1/modelos.py` ajusta, em cada recorte do `recortes.py` (#16) e em
cada etapa, os algoritmos abaixo, com e sem histórico de abandono, e grava MAE, RMSE e R² (pontos percentuais) em
`metricas.csv`:
- **Persistência:** repete o `abandono_tm1` como previsão de t+1 (a régua B1R_lag). Não é ajustada.
- **Ridge** (`alpha=1.0`) e **Random Forest** (300 árvores, `min_samples_leaf=5`), como no notebook 05.
- **Duas MLPs:** a do exemplo do professor (50 neurônios, logistic, adam, parada antecipada), como no estudo E, e a
  compacta da proposta do professor (64 e 32 neurônios, relu, `alpha=1e-3`, parada antecipada).
- Hiperparâmetros fixos, sem ajuste; o ajuste na validação temporal fica para a versão completa.
- **Sem histórico** tira `abandono_tm1`, `abandono_tm2` e `variacao_abandono_defasada`. As taxas do próprio ano t
  (`aprovacao_t`, `reprovacao_t`, `abandono_t`) nunca entram em X.
- Imputação pela mediana com indicador de ausência, padronização e codificação das categorias ficam no `Pipeline`,
  ajustadas só no treino de cada recorte.
- Todos os algoritmos de um recorte × etapa são medidos nas mesmas linhas da validação: as que têm `abandono_tm1`.
  `supera_persistencia` = 1 quando o MAE do modelo é menor que o da persistência nessas linhas.
 
**Por quê.** É o desenho pedido na proposta metodológica do professor (persistência e regressão regularizada como
referência, Random Forest e MLP compacta, com e sem histórico, MAE como métrica principal). As taxas de t ficam de
fora pela mesma razão da folga de 1 ano (entrada de 2026-11-27 sobre os recortes). A MLP do professor entra porque é
a referência já usada no projeto; a 64-32 é a que a proposta pede.
 
**Limitação.** A parada antecipada das MLPs separa 10% do treino por sorteio, misturando os anos do treino. Não
toca a validação nem o teste final, mas não é uma separação temporal.
 
**Evidência.** `testes/test_previsao_t1_modelos.py`: preditores corretos com e sem histórico; alterar a validação e
os anos seguintes não muda o modelo ajustado; imputação pela mediana do treino; mesmas linhas para todos; métricas
iguais às do sklearn; o efeito plantado nos dados sintéticos aparece; as duas MLPs rodam; o teste final nunca
aparece; resultado determinístico. Nenhum dado real é lido.
 
## 2026-11-27 — Importância por permutação (ΔMAE) na validação de cada recorte (issue #19)
 
**Decisão (Gustavo).** `experimentos/previsao_t1/importancias.py` mede, para cada modelo do `modelos.py` (#18)
(algoritmo × histórico × recorte × etapa) e para cada variável que entrou em X, quanto o MAE da validação piora quando
a variável é embaralhada, com o modelo já ajustado (sem reajuste). São 5 sementes de permutação, uma linha por
semente, no formato do `importancias.csv` do contrato (#15), com `supera_persistencia` igual ao do `metricas.csv`.
Todas as variáveis são gravadas, inclusive as de importância nula ou negativa (regra 7). Uma só passada grava o
`metricas.csv` e o `importancias.csv`, e cada modelo é ajustado uma vez.
 
**Junto: o `abandono_tm2` sai de X no `modelos.py`.** É `abandono_tm1 − variacao_abandono_defasada` (redundância
exata, já registrada no `docs/PROTOCOLO.md`, 4.1). Com as três juntas, a importância se reparte de forma arbitrária
entre elas: nos dados sintéticos, o `abandono_tm2` aparecia no topo no lugar do `abandono_tm1`, que é a variável
plantada. A exclusão é por redundância entre preditores, não pela relação com o desfecho (regra 7).
 
**Por quê.** É a importância pedida nas duas propostas do professor (permutação medida pela variação do MAE, em dados
não usados no ajuste, em cada período de validação). Importância mede o uso da variável pelo modelo, não causa.
 
**Evidência.** `testes/test_previsao_t1_importancias.py`: formato do contrato; ΔMAE conferido à mão; nos dados
sintéticos as variáveis plantadas ficam no topo, com e sem histórico, e o ruído perto de zero; com o desfecho
embaralhado dentro do ano nenhuma variável tem importância clara; métricas iguais às do `modelos.py`; resultado
determinístico. Nenhum dado real é lido.
 
## 2026-11-28 — rodar.py da previsão de t+1: modos sintético, embaralhado e real bloqueado (issue #22)
 
**Decisão (Gustavo).** `experimentos/previsao_t1/rodar.py` encadeia recortes → modelos → importâncias → rede →
rankings, com três modos:
- **Sintético:** pares do `sintetico.py` (#15). Confere se as variáveis plantadas ocupam o topo da importância média
  de cada algoritmo × histórico. Recusa rodar se o sintético não tiver `abandono_tm1` (ajuste pedido no PR #24).
- **Embaralhado:** pares reais (`--pares`, do `dados.py`, #17) com o desfecho de t+1 embaralhado dentro de cada
  ano × etapa, 3 sementes de modelo. Um modelo "supera" a média do treino se o ganho médio sobre ela, em MAE ou
  RMSE, passa de 3 erros-padrão entre recortes × etapas (com a média das sementes tirada antes). O limiar é 3, não 2,
  porque são vários testes de uma vez: nos dados sintéticos, com 2 havia falso alarme em 1 de 8 rodadas.
- **Real:** recusa rodar enquanto `PROTOCOLO_CONGELADO` for falso; só muda numa decisão registrada aqui.
- Rede e rankings (#20, #21) rodam só se o `redes.py` existir; senão, aviso.
 
**Por quê.** É o "pronto quando" da #22: as plantadas no topo no sintético, nenhum modelo acima da média do treino no
embaralhado, e o real bloqueado até o protocolo. O teste final continua trancado pelo `recortes.py`.
 
**Limitação a acompanhar.** Embaralhar dentro do ano mantém o nível de cada ano. Se o abandono mudar muito de um ano
para outro, um modelo com histórico pode acompanhar esse nível e passar da média do treino sem que haja vazamento.
Se isso acontecer com os pares reais, comparar também com a média do próprio ano antes de concluir qualquer coisa.
 
**Evidência.** `testes/test_previsao_t1_rodar.py`: plantadas no topo, bloqueio sem `abandono_tm1`, embaralhamento só
dentro de ano × etapa, nenhum modelo acima da média com o desfecho embaralhado, o verificador acusa com o desfecho
verdadeiro, modo real recusado. Nenhum dado real é lido.
 
## 2026-11-29 — Pares reais da previsão do ano seguinte a partir do dataset v0.2.0 (issue #17, D2a)
 
**Decisão (Gabriela).** O `experimentos/previsao_t1/dados.py` gera o `pares.csv` real, no formato do
`CONTRATO.md` (#15), direto do `dataset/escolas_rr_v0.2.0.csv`, que já tem uma linha por escola × ano t × etapa com
o abandono de t+1. Não há junção nem recálculo: o módulo filtra linhas e colunas, aplica os tipos do contrato e
grava.
- **Linhas.** Entra a linha com `abandono_t1`. As outras saem por um de três motivos, contados por etapa no
  `saida/dados/fluxo_amostra.csv`: o ano t+1 está depois do último ano do dataset (`desfecho_nao_publicado`); a
  escola não aparece na base em t+1, e o dataset deixa `ano_alvo` vazio (`sem_registro_t1`); ou a escola aparece
  em t+1 sem a taxa de abandono da etapa (`sem_abandono_t1`). O desfecho nunca é imputado, e nenhuma linha sai pelo
  valor dele. Nenhum ano sai aqui: treino, validação e o teste final trancado (t = 2024) são do `recortes.py` (#16).
- **Colunas.** As preditoras são as de papel "explicativa" do `src/dataset.py` (as do `dataset/DICIONARIO.md`),
  menos:
  - as cinco `_zano`, padronizadas com todas as escolas do ano (regra 5);
  - as três taxas de t (`aprovacao_t`, `reprovacao_t`, `abandono_t`). O rendimento de t ainda não está publicado no
    começo de t+1, e o contrato nunca as aceita como preditoras (revisão do PR #24). O contrato permite deixá-las
    no arquivo para conferência, mas elas ficam de fora: assim, nenhum X montado sem o `contrato.preditores` pode
    usá-las;
  - o `abandono_tm2`, que é `abandono_tm1 − variacao_abandono_defasada` (redundância exata, `docs/PROTOCOLO.md`,
    4.1). O contrato recusa as três juntas, e sai o `tm2`, como no 4.1. O critério é a identidade entre
    preditores (regra 7), não a relação com o desfecho.
 
  O motivo de cada coluna fica no `saida/dados/colunas_pares.csv`.
- **Tipos.** O dataset é lido com os tipos da regra 9, e o `pares.csv` sai com os do contrato
  (`contrato.aplicar_tipos`): números `float64` com `NaN`, a exceção declarada no contrato. Nenhum valor muda.
- **O que fica para o protocolo (P1).** O arquivo ainda tem colunas que o PROTOCOLO 4.1 tirava por pertinência:
  `rede_publica` (constante), os 18 itens de infraestrutura ao lado das dimensões e do `iie_prop`, e os
  marcadores `infra_itens_completos` e `infra_fonte_artigo`. A lista do X da execução real é fixada no
  `docs/PROTOCOLO.md` antes de rodar (regras 7 e 10); este módulo não a antecipa.
 
**Por quê.** O esqueleto (#16–#22) precisa dos pares reais no mesmo formato dos sintéticos, para o modo
`embaralhado` do `rodar.py` (#22). Copiar as células do dataset sem transformar nada mantém uma única fonte para
cada valor, e a seleção por regras fixas, sem olhar o desfecho, segue as regras 5 a 8.
 
**Evidência.** `testes/test_previsao_t1_dados.py`: o `pares.csv` segue o contrato, tem a chave única e é
reprodutível byte a byte; nenhuma coluna `_t1` nem `_zano` entra entre os preditores, nenhuma taxa de t está no
arquivo, e as três do histórico nunca entram juntas; cada célula é igual à do dataset na mesma chave, inclusive os
vazios; os tipos são os do contrato; com
outros valores no desfecho saem as mesmas linhas e colunas; e o fluxo fecha a conta etapa por etapa. Nenhum teste
calcula estatística do desfecho.
 
**Fica para depois (D2 completa).** O calendário de publicação de cada variável (`calendario_disponibilidade.csv`)
e as ~100 variáveis novas da D1.
 
## 2026-12-10 — Diagnóstico do Random Forest na previsão de t+1, só no sintético (issue #39, B3)
 
**Sintoma (Gustavo).** No gráfico do top 20% por grau ponderado (AF, com histórico), o Random Forest dá quase todo o
seu peso à 1ª variável (o abandono do ano anterior) e quase nada às seguintes; as outras três metodologias espalham.
 
**Desenho, antes de rodar.** `experimentos/previsao_t1/diagnostico_rf.py`, só no sintético
(`sintetico.gerar_pares(0)`), nos recortes expansivos do `recortes.py` (padrões do main), AF e EM, com e sem
histórico, 3 sementes de modelo (0, 1, 2) e as sementes de permutação do `importancias.py`. Hipóteses, em ordem:
1. `max_features=1.0` (padrão do scikit-learn, o que o `modelos.py` usa): toda divisão pode escolher qualquer coluna.
   Compara-se com `max_features=1/3` trocando o parâmetro no pipeline (`pipe.set_params(m__max_features=...)`), sem
   alterar o `modelos.py`. O `"sqrt"` não entra: com as 9 ou 10 colunas que o RF vê no sintético, dá as mesmas 3
   colunas por divisão que 1/3;
2. corte em zero + normalização dentro do algoritmo (`redes.py`): guarda-se o ΔMAE antes do corte ao lado do peso;
3. sobreajuste: MAE no treino × na validação, RF × Ridge;
4. gerador linear (o sintético favorece a Ridge por construção): não se testa aqui, fica para a B1 (#37);
5. correlação entre plantadas (`dim_iib_prop` × Rural): correlação entre os preditores, sem o desfecho.
 
Ridge e as duas MLPs entram sem mudança, para montar a rede 4 × 7 com cada variante do RF e ver a posição das
plantadas no grau ponderado.
 
**O que este diagnóstico não decide.** A configuração do RF não muda aqui. Trocá-la é decisão do Gustavo e do grupo e,
se acontecer, vai para o `docs/PROTOCOLO.md` antes de qualquer rodada real, justificada pelo método (o padrão clássico
do RF de regressão é 1/3 das variáveis por divisão), nunca por um resultado com dados reais (regras 7 e 10).
 
**Resultado (rodada única de 2026-12-10).** Saídas em `experimentos/previsao_t1/saida/sintetico/diagnostico_rf/`
(fora do git; regeram com `python -m experimentos.previsao_t1.diagnostico_rf`). Leitura, hipótese por hipótese:
1. **`max_features=1.0` explica a concentração.** No AF com histórico, o RF atual dá ao `abandono_tm1` o maior peso
   entre as quatro metodologias; com 1/3 esse peso cai abaixo do da Ridge e o da `localizacao` sobe
   (`resumo_pesos.csv`, `pesos_rf.png`). O MAE de validação com 1/3 fica praticamente igual ao do RF atual: um pouco
   menor em três das quatro combinações de etapa × histórico e um pouco maior no EM sem histórico
   (`resumo_metricas.csv`). Mecanismo: com todas as colunas disponíveis em toda divisão, as árvores escolhem quase
   sempre o `abandono_tm1` primeiro, e ele já carrega boa parte da informação das outras plantadas (hipótese 5).
2. **O corte em zero e a normalização não criam a concentração.** Ela já está no ΔMAE antes do corte
   (`importancia_media` no `resumo_pesos.csv`); o corte só zera variáveis de ruído com ΔMAE perto de zero
   (`fracao_truncada`). A normalização deixa a concentração visível, porque cada algoritmo reparte um voto de 1.
3. **Há sobreajuste, e ele é maior no RF.** A razão entre o MAE de validação e o de treino é a maior das metodologias
   no RF atual e cai com 1/3; na Ridge fica perto de 1 (`razao_validacao_treino` no `resumo_metricas.csv`).
4. **O gerador linear favorece a Ridge:** ela tem o menor MAE de validação com histórico (`resumo_metricas.csv`).
   Fica registrado para a B1 (#37), que pode incluir um efeito não linear.
5. **As plantadas são correlacionadas entre si no sintético:** o `abandono_tm1` correlaciona com Rural e com a
   `dim_iib_prop`, e as duas entre si (`correlacoes_preditores.csv`, só preditores). A permutação divide a
   importância entre elas, e o RF com todas as colunas fica com a que entra primeiro nas árvores.
 
**O que não muda.** Nas redes 4 × 7, com qualquer das duas variantes do RF, as plantadas ocupam o topo do grau
ponderado em todas as redes (`resumo_grau.csv`, `posicoes_plantadas.csv`): o sintoma muda o desenho do gráfico de um
algoritmo, não o ranking da rede no sintético. Com 1/3 o RF também não fica "mais certo": ele passa a dar à
`localizacao` mais peso que a Ridge.
 
**O que fica para decidir (Gustavo e grupo).** Se o RF da execução real passa a usar `max_features=1/3` (o padrão
clássico do RF de regressão). Se sim, a mudança vai para o `docs/PROTOCOLO.md` antes de qualquer rodada real,
justificada pelo método, e nunca por um gráfico com dados reais (regras 7 e 10). Este diagnóstico não altera o
`modelos.py`.
 
## 2026-12-10 — Série de janelas deslizantes da previsão de t+1: desenho, antes de rodar (issue #40, B4)
 
**Decisão (Gustavo).** A série pedida na reunião de 03/12 ("treinar com 1, 2, 3… anos e prever o seguinte") é
desenhada assim, antes de qualquer rodada (regra 10). A B0 (#36) pode incorporar estas decisões na seção F do
`docs/PROTOCOLO.md`.
 
1. **Janela deslizante sem o ano de intervalo (`folga=0`).** Para validar os pares de `ano` = t_v (desfecho de
   t_v + 1), o treino usa os k anos t imediatamente anteriores: `ano` em [t_v − k, t_v − 1], ou seja,
   `ano_alvo` ≤ t_v. É o "treinar com 1 ou mais anos e prever o próximo" que o grupo e o professor sempre usaram.
   - **Ressalva.** O `recortes.py` (#16) usa `folga=1` por padrão porque o INEP só publica o rendimento de t durante
     t + 1 (`docs/BASELINE.md`, seção 1). Com `folga=0`, o treino usa um desfecho que, na vida real, ainda não
     estaria publicado na hora da previsão (o mesmo motivo de o `abandono_t` não entrar em X). Por isso a série é
     relatada como série de janelas, não como a previsão que se faria de verdade. **A janela expansiva principal
     não muda:** continua com `folga=1` e `MIN_ANOS_TREINO = 3`.
2. **k = 1, 2, 3, 4, 5** anos na janela deslizante. O piso `MIN_ANOS_TREINO = 3` vale só para a expansiva.
3. **Os mesmos anos de validação para todo k:** só os t_v em que a janela do maior k cabe inteira nos anos
   disponíveis (o teste final, t = 2024, continua trancado). A lista é calculada pelo código a partir dos anos dos
   pares, não digitada.
4. **3 sementes de modelo** (0, 1, 2), como no modo embaralhado do `rodar.py`. As sementes de permutação continuam
   as do `importancias.py`. Como no modo embaralhado, as métricas têm as 3 sementes e o `importancias.csv` (formato
   do contrato, uma linha por semente de permutação) tem só a semente de modelo 0.
5. **Saída separada da rede principal**, em `experimentos/previsao_t1/saida/sintetico/serie_janelas/`, para os
   recortes deslizantes não entrarem na média da rede 4 × 7 da apresentação.
 
**Onde roda.** Só no sintético (`sintetico.gerar_pares(0)`), onde as variáveis verdadeiras são conhecidas
(`sintetico.PLANTADAS`). Nada com o desfecho real; dados reais, só no modo embaralhado, e não nesta rodada.
 
**Pergunta da série.** O MAE muda com o tamanho da janela? As plantadas continuam no topo do grau ponderado em toda
janela?
 
**Resultado (rodada única de 2026-12-10).** `python -m experimentos.previsao_t1.serie_janelas`; saídas em
`experimentos/previsao_t1/saida/sintetico/serie_janelas/` (fora do git; regeram com o mesmo comando). Os anos de
validação saíram do código (`serie_janelas.csv`, coluna `ano_validacao`), os mesmos para todo k.
- **As plantadas ficam no topo em toda janela.** Em todas as redes (cada k × t_v × etapa × histórico), as plantadas
  presentes em X ocupam as primeiras posições do grau ponderado, já com k = 1 (`resumo_plantadas.csv`,
  `plantadas_por_janela.csv`).
- **O MAE cai com o tamanho da janela**, com o maior ganho de k = 1 para k = 2 e pouca mudança depois, em todos os
  algoritmos (`resumo_mae.csv`, `mae_por_janela.png`). As MLPs são as mais sensíveis a janelas curtas: com poucos anos
  de treino ficam acima da persistência, e a Ridge é a mais estável (o gerador é linear; ver a B3, hipótese 4).
- **Com histórico**, Ridge e Random Forest superam a persistência na maior parte dos recortes em todo k; as MLPs, só
  com janelas maiores. **Sem histórico**, os modelos ficam perto da persistência ou acima dela
  (`fracao_supera_persistencia` no `resumo_mae.csv`).
 
**Leitura.** No sintético, o ranking de variáveis da rede não depende do tamanho da janela; o erro depende, e janelas
de 1 ano são as piores. Vale só para o sintético atual (cenário "fácil" da B0/B1): nos cenários mais parelhos da B1
(#37) a série tem de ser repetida (B2, #38). Por causa da `folga=0`, não é a previsão que se faria de verdade.

## 2026-12-11 — Graus, rede média e arestas contra o gabarito na rede dos dados simulados (issue #41, R4)
 
**Decisão (João; revisão do Gustavo no pull request).** O `experimentos/previsao_t1/redes.py` ganha, sem mudar o
peso das arestas (#20):
- `media_recortes()` (`redes_media.csv`): a rede de cada etapa × histórico com o peso médio entre os recortes
  (`recorte` = `media`); os pesos de cada algoritmo continuam somando 1;
- `graus()` (`graus.csv`): grau simples (quantas arestas) e grau ponderado (soma dos pesos) de cada nó, por recorte
  e na rede média. Num nó de algoritmo o grau ponderado é sempre 1 (ou 0), pela normalização; nos nós de variável é
  o mesmo valor do agregador `grau_ponderado` do `rankings.csv`;
- `arestas()` (`arestas.csv`, só com gabarito): arestas observadas contra as esperadas (n_algoritmos × n_plantadas
  do modelo: 4 × 3 com histórico, 4 × 2 sem, porque o `abandono_tm1` sai de X), verdadeiras, falsas, faltantes,
  precisão, cobertura e se as plantadas ocupam o topo do grau ponderado (empate na fronteira conta como fora);
- `figuras()`: rede bipartida (espessura = peso, plantadas destacadas) e mapa de calor da matriz de adjacência da
  rede média, AF e EM lado a lado, uma figura de cada por histórico.
 
O `rodar.py --modo sintetico` passa as plantadas do `sintetico.py` como gabarito e grava as figuras; nos modos
embaralhado e real não há gabarito e o `arestas.csv` não é gravado.
 
**Por quê.** É o que a issue #41 pede para a reunião de 10/12. A rede média é a da apresentação, como na issue; a
contagem recorte a recorte fica no mesmo `arestas.csv` porque uma aresta da rede média existe se existir em pelo
menos um recorte, e a média sozinha esconderia isso.
 
**Regra de aresta: sem mudança, pendente do B0 (#36).** Continua a do #20: aresta quando o peso > 0 depois de
truncar a média das sementes. Com essa regra, uma variável de ruído com ΔMAE médio positivo por acaso vira aresta e
aparece como aresta falsa no `arestas.csv`. Exigir ΔMAE > 0 em todas as sementes, ou outro limiar, é decisão do B0,
a fixar no `docs/PROTOCOLO.md` antes de qualquer rodada da baseline (regra 10). Nada nesta entrada foi escolhido
olhando o resultado dos modelos.
 
**Fica para depois do B1 (#37).** Uma figura por cenário (fácil, parelho, difícil): hoje o `sintetico.py` só tem o
cenário atual.
 
**Evidência.** `testes/test_previsao_t1_redes.py`, seção 7: com o `importancias.csv` ideal, a rede tem exatamente
12 arestas com histórico (8 sem) e as 3 plantadas no topo do grau ponderado; um ruído com ΔMAE positivo vira uma
aresta falsa; uma plantada zerada vira aresta faltante; o grau ponderado das variáveis bate com o `rankings.csv`; a
rede média soma 1 por algoritmo; as figuras são gravadas. A contagem da execução sintética sai do `arestas.csv`.
 
## 2026-12-12 — Protocolo da baseline sintética da previsão de t+1 (issue #36, B0)
 
**Decisão (Gabriela; revisão do João e do Gustavo no pull request).** Entra no `docs/PROTOCOLO.md` a seção F: os
dados sintéticos passam a ser a baseline do método, um caso em que a resposta certa é conhecida e onde se mede se a
cadeia modelos → permutação → rede → grau ponderado recupera as variáveis plantadas. A seção fixa, antes de rodar:
- **o nome** (F.1): "baseline sintética" testa o método; "régua" continua sendo a B1R_lag do `docs/BASELINE.md`;
- **três cenários** (F.3): *fácil* (o gerador atual), *parelho* (efeitos diferentes e próximos, ruído maior, um
  ruído correlacionado com uma plantada) e *difícil* (efeitos menores, duas armadilhas de correlação e um efeito
  não linear que muda a ordem verdadeira). Sempre 7 preditoras e 3 plantadas. Os efeitos-alvo são padronizados
  (DP da parcela de cada variável no desfecho). Os coeficientes de partida saíram de uma simulação só do gerador,
  sem nenhum modelo, e o B1 (#37) pode calibrá-los até 10% do alvo antes de qualquer modelo rodar;
- **o gabarito** (F.4): 12 arestas com histórico, 8 sem;
- **a regra de aresta** (F.5), abaixo;
- **as medidas e o critério de "funciona"** (F.6, F.7): precisão, cobertura, plantadas no topo, Spearman com o
  efeito verdadeiro e ordem; veredito FUNCIONA / FUNCIONA EM PARTE / NÃO FUNCIONA no cenário *parelho*, com
  histórico, a partir de "plantadas no topo em ≥ 80% das redes por recorte";
- **a série de janelas do B4** (F.8): k = 1 a 5, folga de 1 ano, os mesmos anos de validação para todo k;
- **as sementes** (F.9): geração 0–4, modelo 0, permutação 0–4.
 
**A regra de aresta, e o que já tinha sido visto.** Na rede média do cenário *fácil*, com histórico, a rodada do
PR #49 (#41) deu muito mais arestas que as 12 do gabarito, com a rede perto de completa. A causa é a regra do #20, "peso > 0 depois
de truncar a média das sementes", aplicada à média dos recortes. Uma aresta da rede média existe se existir em
pelo menos um recorte, e então o número de arestas cresce com o número de recortes, não com o sinal. A regra nova:
1. numa rede de um recorte, há aresta quando o ΔMAE é > 0 em todas as 5 sementes de permutação (teste de sinal
   sobre o ruído da permutação, sem limiar escolhido a olho);
2. na rede média, há aresta quando ela existe em mais da metade dos recortes;
3. o peso, o grau ponderado e os rankings não mudam: a regra só define quais arestas existem.
 
A regra foi escrita **depois** de vista essa contagem, e isso fica declarado. Ela se justifica pelo método: a regra antiga
depende do número de recortes, e a nova é a opção já listada na issue #36 antes de qualquer rede média existir.
Nenhum número de nenhum modelo foi olhado para escolher o "todas as 5 sementes" nem o "mais da metade". Para que
nada se perca, o `arestas.csv` traz as duas contagens lado a lado em todos os cenários, e a conclusão usa só a
nova. Nos cenários *parelho* e *difícil*, que ainda não existem, nada foi visto.
 
**Junto: a regra de tempo do B4.** A issue #40 escreve "ano-alvo ≤ t_v", que é a folga 0. A série usa a folga 1 do
`recortes.py` (entrada de 2026-11-27 sobre os recortes); a folga 0 só existe como sensibilidade.
 
**Por quê.** Na reunião de 03/12, o grupo decidiu usar os dados fictícios como baseline para "provar que a
metodologia funciona" e pôr isso no artigo. Sem cenários, gabarito, regra de aresta e critério escritos antes, o
gerador poderia ser ajustado até o resultado "parecer bom" (regra 10). O *fácil* sozinho já tem a resposta decidida
antes de rodar (issue #37). Por isso entram o *parelho*, que decide, e o *difícil*, que mostra onde o método falha.
 
**Evidência.** `docs/PROTOCOLO.md`, seção F. A contagem de arestas do *fácil* sai do `arestas.csv` gravado pelo
`rodar.py --modo sintetico` no branch do PR #49. Nenhum dado real foi lido.
 
## 2026-12-12 — Cenários da baseline sintética no `sintetico.py` (issue #37, B1)
 
**Decisão (João; revisão do Gustavo no pull request).** `gerar_pares(cenario=...)` ganha o `parelho` e o `dificil`
da F.3 do `docs/PROTOCOLO.md`; o `facil` continua sendo o gerador anterior, sem mudança. O `gabarito(cenario)` grava
o `gabarito.csv` (F.4).
 
**Calibração (F.3), olhando só o gerador, antes de qualquer modelo.** Os coeficientes finais são os de partida do
protocolo: *parelho* com 0,3 no `abandono_tm1`, 1,8 em Rural e −3 na `dim_iib_prop`; *difícil* com 0,15, 1,0 e
b = 5. O peso da plantada na variável latente de cada ruído correlacionado foi ajustado para a correlação ficar
perto da pedida na F.3: `dim_idp_prop` com 0,49 (*parelho*) e 0,69 (*difícil*), `reprovacao_tm1` com 0,53
(*difícil*).
 
**Um ponto para o grupo decidir antes de rodar o *difícil*.** A F.3 escreve o efeito não linear como
`− b · max(0, 0,6 − dim_iib_prop) / 0,6`, e foi implementado assim. Com esse sinal, **menos** infraestrutura básica
dá **menos** abandono, ao contrário do efeito linear dos outros dois cenários. O efeito padronizado não depende do
sinal. Se a intenção era o contrário, a mudança vai primeiro para o protocolo, antes de qualquer modelo no
*difícil*.
 
**Evidência.** `testes/test_previsao_t1_contrato.py` (seção dos cenários); os efeitos medidos saem do
`gabarito.csv`. Nenhum modelo rodou no *parelho* nem no *difícil*, e nenhum dado real foi lido.
 
## 2026-12-12 — A regra de aresta da F.5 entra no `redes.py` (issue #41, R4)
 
**Decisão (João; revisão do Gustavo no pull request).** O `redes.py` passa a usar a regra de aresta do
`docs/PROTOCOLO.md`, F.5, no lugar de "peso > 0":
- numa rede de um recorte, há aresta quando o ΔMAE é > 0 em todas as sementes de permutação (coluna `aresta` do
  `redes.csv`);
- na rede média, há aresta quando ela existe em mais da metade dos recortes (`redes_media.csv`);
- o peso, o grau ponderado e os rankings não mudam.
 
O grau simples, a precisão, a cobertura e as arestas desenhadas seguem a regra nova. O `arestas.csv` traz também a
contagem pela regra antiga, nas colunas com o final `_peso`. Substitui o parágrafo "Regra de aresta: sem mudança,
pendente do B0" da entrada de 2026-12-11.
 
**Por quê.** É o que a F.10 atribui a esta issue. **Evidência.** `testes/test_previsao_t1_redes.py`, seção 7; a
contagem da execução sintética sai do `arestas.csv`.

## 2026-12-13 — Série de janelas deslizantes refeita conforme F.8/F.9, antes de rodar (issue #40, B4)

**Decisão (Gustavo).** Com a seção F do `docs/PROTOCOLO.md` no main (B0, #50), a série pedida em 2026-12-10 é refeita
para seguir a F.8 e a F.9, antes de qualquer rodada (regra 10). A rodada de 2026-12-10, registrada acima, **não é
apagada**: fica como execução anterior ao protocolo, agora lida como a sensibilidade de `folga=0` ("limite
superior"), não como a previsão principal.

1. **`folga=1` é a janela deslizante principal**, não mais `folga=0`. A F.8 define a regra de tempo da série como a
   mesma da expansiva (`recortes.py`, `folga=1`): o treino só usa `ano_alvo` ≤ t_v − 1. A `folga=0` da rodada de
   2026-12-10 usa um desfecho que ainda não estaria publicado na hora da previsão; ela continua rodando, mas só como
   sensibilidade, numa pasta separada, rotulada "limite superior, não é a previsão que se faria de verdade".
   Com `folga=1`, os anos de validação do sintético passam de 2014–2023 para **2015–2023** (calculado pelo código,
   `recortes.gerar_recortes_deslizantes`).
2. **Sementes da F.9**: geração 0–4 (cada uma gera o sintético inteiro e roda a cadeia completa), modelo 0 fixo,
   permutação 0–4 (`importancias.SEMENTES_PERMUTACAO`) — no lugar das 3 sementes de modelo (0, 1, 2) da rodada
   anterior. Para distinguir as redes de cada semente de geração sem mudar o `redes.py` nem o `rankings.py`, o
   `recorte` de cada linha ganha o prefixo `g{semente}_`; é só um rótulo, a regra de tempo não muda.
3. **Cenários**: *fácil* e *parelho* (F.3), não só o *fácil*. O *difícil* fica fora desta rodada: a F.3 deixa em
   aberto o sinal do efeito não linear da `dim_iib_prop` (entrada de 2026-12-12, B1), e isso tem de ir primeiro para
   o protocolo, antes de qualquer modelo nesse cenário.
4. **Medidas**: além do MAE, RMSE e R² (descritivos, F-d), a série passa a reportar as medidas da F.6 (precisão,
   cobertura, `plantadas_no_topo`, Spearman, `ordem_correta`), com a regra de aresta da F.5, por rede e resumidas por
   k (`medidas_f6.csv`, `resumo_f6_por_k.csv`, módulo novo `acerto_metodo.py`, compartilhado com a B2).

**Onde roda.** Só no sintético (`sintetico.gerar_pares`), nos cenários *fácil* e *parelho*. Nada com o desfecho real;
dados reais só no modo embaralhado, e não nesta rodada.

**Evidência.** `docs/PROTOCOLO.md`, seção F (F.8, F.9); `testes/test_previsao_t1_recortes.py` e
`testes/test_previsao_t1_serie_janelas.py`, atualizados para `FOLGA_DESLIZANTE=1` e para as sementes de geração.

**Resultado (rodada de 2026-12-13).** `python -m experimentos.previsao_t1.serie_janelas`; saídas em
`experimentos/previsao_t1/saida/sintetico/<facil,parelho>/serie_janelas/` (principal, `folga=1`) e
`.../serie_janelas_folga0_limite_superior/` (sensibilidade), fora do git. Os anos de validação do código
(`serie_janelas.csv`) saem 2015–2023 com `folga=1`, como esperado.
- **No *fácil*, o veredito da F.6 é perfeito em todo k:** `fracao_plantadas_no_topo` = 1,0 em toda combinação de
  k × etapa × histórico, com Spearman e cobertura no máximo (`resumo_f6_por_k.csv`). Igual com `folga=0`. Confirma a
  B0/B1: o cenário *fácil* não muda com o tamanho da janela.
- **No *parelho*, o acerto do método piora bastante em janelas curtas e sobe com k.** Com histórico, no EM, a
  fração de redes com plantadas no topo começa baixa em k=1 e sobe de forma quase monotônica até k=5
  (`resumo_f6_por_k.csv`, coluna `fracao_plantadas_no_topo`); no AF, sem histórico, o método já acerta quase sempre
  mesmo em k=1. O Spearman mediano e a cobertura mediana seguem o mesmo padrão, mais fracos em k pequeno.
  `folga=0` (sensibilidade) mostra o mesmo formato, um pouco mais alto em cada k (mais anos de treino disponíveis
  por t_v).
- **O MAE cai com o tamanho da janela**, com o maior ganho de k=1 para k=2, em todos os algoritmos
  (`resumo_mae.csv`, `mae_por_janela.png`, por cenário e `folga`). Com histórico, Ridge e Random Forest ficam
  estáveis em todo k; as MLPs são as mais sensíveis a janelas curtas, caindo bastante até k≈3–4. Sem histórico, os
  modelos ficam mais perto da persistência, principalmente no *parelho*.

**Leitura.** No *fácil*, uma janela de treino curta já basta para o método recuperar as plantadas; no *parelho*
(o cenário que decide a F.7), uma janela de 1 ano não é suficiente — o acerto só se estabiliza com k maior,
sobretudo com histórico no EM. Isso é um resultado sobre o *método*, no sintético; não diz nada sobre o tamanho de
janela certo para os dados reais.

## 2026-12-13 — Baseline sintética: fácil e parelho, antes de rodar (issue #38, B2)

**Decisão (Gustavo).** Com a F.10 (`docs/PROTOCOLO.md`) atribuindo esta issue à rodada que decide se o método
funciona, o desenho é fixado assim, antes de qualquer rodada (regra 10):

1. **Cenários: *fácil* e *parelho*, não o *difícil*.** O *fácil* é o teste de sanidade da F.7 (se o critério que
   decide falhar ali, é suspeita de defeito, não resultado); o *parelho* é o cenário que decide. O *difícil* fica de
   fora: a F.3 deixa em aberto o sinal do efeito não linear da `dim_iib_prop` (entrada de 2026-12-12, B1), e isso
   tem de ir primeiro para o protocolo.
2. **Recortes expansivos** (`recortes.py`, padrões: `folga=1`, `MIN_ANOS_TREINO=3`), não a janela deslizante (essa é
   a série do B4). **Sementes da F.9**: geração 0–4, modelo 0, permutação 0–4. Para distinguir as redes de cada
   semente de geração sem mudar o `redes.py` nem o `rankings.py`, o `recorte` de cada linha ganha o prefixo
   `g{semente}_`, igual à série do B4; a rede média de cada semente de geração vira `recorte = "gN_media"`.
3. **Medidas da F.6** (`acerto_metodo.py`, módulo novo, compartilhado com a série do B4), com a regra de aresta da
   F.5: por rede (semente de geração × recorte × etapa × histórico) **e** na rede média de cada semente de geração,
   marcadas por uma coluna `is_media` (o `arestas()`/`graus()` do `redes.py` não exige o formato completo das
   colunas de rede para a rede média, ao contrário do `rankings.py`, por isso o acerto do método usa `graus()`, não
   o `rankings.csv`).
4. **O veredito da F.7** junta as sementes de geração de cada recorte (as linhas com `is_media = 0`), por
   etapa × histórico; a rede média de cada semente **não entra** no veredito (ela resume uma semente de geração só,
   o veredito é sobre o conjunto das redes).
5. **Parada no fácil.** Se o critério que decide (F.7) falhar em qualquer etapa × histórico do *fácil*, a rodada
   para antes do *parelho*: a causa vai para este arquivo, e o Gustavo é avisado antes de continuar.

**Onde roda.** Só no sintético (`sintetico.gerar_pares`), nos cenários *fácil* e *parelho*. Nada com o desfecho
real; dados reais só no modo embaralhado, e não nesta rodada.

**Evidência.** `docs/PROTOCOLO.md`, seção F (F.2, F.6, F.7, F.9, F.10); `testes/test_previsao_t1_baseline_sintetica.py`.

**Resultado (rodada de 2026-12-13).** `python -m experimentos.previsao_t1.baseline_sintetica`; saídas em
`experimentos/previsao_t1/saida/sintetico/<facil,parelho>/baseline/`, fora do git. A rodada não parou no *fácil*: o
critério que decide (F.7) passou em toda etapa × histórico.
- **No *fácil*, o veredito é FUNCIONA em toda etapa × histórico** (precisão, cobertura e Spearman no máximo ou perto
  dele, `veredito.csv`). Confirma a B0/B1: o cenário *fácil* já tinha a resposta decidida antes de rodar.
- **No *parelho*, o veredito é FUNCIONA EM PARTE nas quatro combinações de etapa × histórico** (`veredito.csv`): o
  critério que decide passa em todas (`fracao_plantadas_no_topo` acima de 80%, pior caso no EM com histórico), mas
  nenhuma passa nos três critérios que qualificam ao mesmo tempo — cobertura e/ou precisão ficam abaixo do limiar em
  toda etapa × histórico, mesmo com o Spearman sempre qualificando (`acerto_metodo.csv`, `veredito.csv`). Ou seja: o
  método quase sempre encontra as plantadas no topo do grau ponderado, mas junto com elas aparece pelo menos uma
  aresta falsa (ou falta uma verdadeira) com frequência maior do que o limiar admite.
- **O MAE de todo algoritmo fica bem abaixo da persistência nos dois cenários**, com pouca diferença entre os 4
  algoritmos dentro de cada cenário (`metricas.csv`, `ganho_persistencia.png`). O *parelho* tem MAE maior que o
  *fácil* em todo algoritmo e etapa, como esperado (mais ruído e efeitos mais parecidos entre si).

**Leitura.** No sintético, o método recupera o conjunto de plantadas no *parelho* quase sempre, mas não com a
precisão e a cobertura perfeitas que o *fácil* mostra — o veredito intermediário (FUNCIONA EM PARTE) é consistente
com o *parelho* ter sido desenhado para ser mais difícil que o *fácil* sem ser o *difícil*. É um resultado sobre o
*método*, no sintético (F.12); não diz nada sobre os dados reais de Roraima.
 
## 2026-12-14 — O *difícil* entra na baseline sintética, com o sinal da F.3 corrigido, antes de rodar (issue #38, B2)

**Decisão (Gabriela; revisão do Gustavo e do João no pull request #53).** Dois passos, nesta ordem, antes de
qualquer modelo no cenário *difícil*:

1. **O sinal do efeito não linear da F.3 é corrigido.** A F.3 escrevia `− b · max(0, 0,6 − dim_iib_prop) / 0,6`. Com
   b = 5 > 0, menos infraestrutura básica dava **menos** abandono, o contrário do efeito linear do *fácil* e do
   *parelho* (ponto levantado pelo João na entrada de 2026-12-12, B1). Era erro de redação: a simulação só do
   gerador que deu os coeficientes de partida da F.3 usou a parcela positiva, `+ b · max(0, 0,6 − dim_iib_prop) /
   0,6`. A F.3 e o `sintetico._parcela_iib` passam a usar o `+`. O efeito padronizado não depende do sinal, e a
   calibração de 2026-12-12 continua dentro de 10% do alvo e na ordem da F.3
   (`test_efeitos_a_ate_10_por_cento_do_alvo_e_na_ordem`), então nenhum coeficiente muda. Um teste novo confere o
   sentido nos três cenários (`test_menos_infraestrutura_basica_da_mais_abandono_em_todo_cenario`).
2. **O *difícil* entra no `baseline_sintetica.py`** (`CENARIOS_PADRAO`), com o mesmo desenho do *fácil* e do
   *parelho* (entrada de 2026-12-13): sementes da F.9, recortes expansivos, medidas da F.6, regra de aresta da F.5.
   O veredito da F.7 é calculado e reportado. Pela F.7, falhar no *difícil* é resultado, não defeito, e nada da
   rodada muda por causa dele.

**Por quê.** A F.3 e a F.7 pedem os três cenários, e a entrada de 2026-12-13 deixou o *difícil* de fora só até o
sinal ir para o protocolo. Nenhum modelo rodou no *difícil* até aqui. A correção vem do texto da F.3 (o mesmo
sentido do efeito nos três cenários) e da simulação do gerador, e não de nenhum resultado.

**Junto.** O `ganho_persistencia.png` dava a mesma opacidade a todo cenário depois do primeiro. Com três cenários, a
opacidade passa a cair de um cenário para o outro.

**Rodada.** O *fácil* e o *parelho* rodam de novo, com as mesmas sementes e o mesmo código, para que os dois
gráficos comparem os três cenários. A cadeia é determinística, então os números deles não devem mudar.

**Resultado (rodada única de 2026-12-14, depois do commit `e2abb81`).** `python -m
experimentos.previsao_t1.baseline_sintetica`; saídas em
`experimentos/previsao_t1/saida/sintetico/<facil,parelho,dificil>/baseline/`, fora do git.
- **Fácil e parelho:** o mesmo veredito da rodada de 2026-12-13 em toda etapa × histórico, FUNCIONA no *fácil* e
  FUNCIONA EM PARTE no *parelho* (`veredito.csv`). A cadeia reproduz o resultado com as mesmas sementes.
- **Difícil: NÃO FUNCIONA nas quatro combinações de etapa × histórico** (`veredito.csv`). O critério que decide
  fica bem abaixo dos 80% em todas, e mais baixo com histórico que sem. A cobertura e a precisão medianas não
  qualificam em nenhuma, e o Spearman mediano só qualifica no AF com histórico (`acerto_metodo.csv`). Com
  histórico, a `ordem_correta` cai mais que sem histórico, e no EM com histórico fica na minoria das redes. Com o
  efeito não linear e as duas armadilhas de correlação, a rede perde arestas verdadeiras e ganha arestas falsas ao
  mesmo tempo (`arestas_faltantes`, `arestas_falsas`).
- **A previsão continua melhor que a persistência no *difícil*,** em todo algoritmo e etapa, com MAE maior que no
  *parelho* e pouca diferença entre os quatro algoritmos. A Ridge não fica atrás dos não lineares, apesar do
  efeito não linear (`metricas.csv`, `ganho_persistencia.png`).

**Leitura.** No sintético, o método recupera as plantadas quando os efeitos são lineares e parecidos (*parelho*),
com arestas falsas ou faltantes acima do limiar, e deixa de recuperar quando há um efeito não linear e ruído
correlacionado com as plantadas (*difícil*). Prever bem e recuperar as variáveis certas são coisas diferentes: no
*difícil* todo modelo supera a persistência, e a rede ainda assim erra o conjunto e a ordem. Pela F.7, isso é
resultado, não defeito, e nada da rodada muda por causa dele. Também não diz nada sobre os dados reais (F.12).

**Revisão da Gabriela no PR #53: a posição de cada plantada (F.6).** A F.6 pede, ao lado do `plantadas_no_topo`, a
posição de cada plantada. O `acerto_metodo.posicoes_plantadas` já existia e não era gravado pela baseline. Passa a
sair o `posicoes_plantadas.csv`, por rede e na rede média de cada semente de geração (`is_media`). Ele não muda
nenhuma medida nem nenhum veredito. Nesta rodada, foi gerado a partir dos `redes.csv` e `redes_media.csv` já
gravados, com as mesmas funções (`redes.graus`, `acerto_metodo.posicoes_plantadas`), sem rodar modelo de novo.

## 2026-12-14 — Série de janelas: o *difícil* entra, e sai a rede média que misturava sementes e janelas, antes de rodar (issue #40, B4)

**Decisão (Gabriela, na revisão do PR #52; revisão do Gustavo).** Duas mudanças no `serie_janelas.py`, antes de
qualquer modelo da série no cenário *difícil*:

1. **O *difícil* entra na série** (`CENARIOS_PRINCIPAIS`), com folga 1 (principal) e folga 0 (sensibilidade), pelo
   mesmo desenho da entrada de 2026-12-13. Ele estava fora só até o sinal do efeito não linear da F.3 ser
   corrigido, e a correção é a da entrada de 2026-12-14 da baseline (B2). Por isso este branch traz o do PR #53, que
   precisa entrar no `main` antes.
2. **A pasta da série deixa de ter `redes_media.csv` e `arestas.csv`.** O `redes.rodar` gravava uma rede média por
   cima de todas as sementes de geração e de todos os k juntos, e o próprio código dizia que isso "não tem
   sentido aqui". Mesmo assim, os arquivos eram gravados e apareciam na docstring como saídas. Agora a série grava
   só as redes de cada recorte (`redes.csv`, `rankings.csv` e `graus.csv`, este sem linha "media"). As arestas
   contra o gabarito de cada rede continuam no `medidas_f6.csv`. Nenhuma medida da F.6 nem nenhum resumo por k
   usava esses arquivos, então os resultados do *fácil* e do *parelho* não mudam.

**Por quê.** A F.8 pede a série nos três cenários. Um arquivo de saída que mistura sementes e janelas pode ser
lido como resultado, e não é.

**Evidência.** `testes/test_previsao_t1_serie_janelas.py`: a pasta tem os arquivos da série e não tem rede média.

## 2026-12-02 — Previsão de t+1: o contrato vira o portão único dos modelos (revisão dos PRs #25–#28)

**Decisão (Gabriela, na revisão dos PRs do Gustavo, mesclados antes de a revisão ser publicada).**
- **O contrato é a fonte única.** `modelos.py`, `importancias.py` e `rodar.py` deixam de ter as suas próprias cópias
  das constantes (`IDENTIFICACAO`, `ALVO`, `TAXAS_DE_T`, `HISTORICO`, `COLUNAS_IMPORTANCIAS`), do `ler_pares` e do
  `gravar`, e passam a usar as do `contrato.py`. O `M.iterar`, por onde passa todo ajuste, chama o
  `contrato.validar_pares` antes do primeiro modelo, e o `importancias.rodar` chama o `validar_importancias` antes
  de devolver a tabela. Antes, o modo embaralhado gravava o `importancias.csv` sem validação, e os pares reais
  entravam nos modelos sem passar pelo validador, ao contrário do que o `CONTRATO.md` pede.
- **O `REDUNDANTES` (o `abandono_tm2` tirado dentro do `modelos.py`) sai.** Escolher colunas é do `pares.csv`
  (`dados.py`, #17, que já tira o `tm2` pela mesma razão do PROTOCOLO 4.1), e o validador recusa as três do
  histórico juntas. Com a seleção em dois lugares, o `pares.csv` real tinha colunas que o 4.1 tirava (por exemplo,
  `rede_publica` e os marcadores `infra_*`) e que o `modelos.py` deixava entrar, enquanto tirava só o `tm2`.
- **Sobre a justificativa do `tm2` na entrada de 2026-11-27 (issue #19).** A exclusão vale só pela redundância
  exata (`abandono_tm2` = `abandono_tm1` − `variacao_abandono_defasada`). O que se viu na importância dos dados
  sintéticos não decide nada (regra 7).
- **Regra 9 no `rodar.py`:** o `merge` da média do treino com as métricas, em `verificar_embaralhado`, passa a ter
  `how="left"` e `validate="m:1"`, e um recorte × etapa sem a média é erro.
- **O modo sintético confere também os rankings.** O `verificacao_rankings.csv` diz, para cada rede × agregador,
  se as plantadas ocupam as primeiras posições. O fallback para quando o `redes.py` e o `abandono_tm1` do sintético
  não existiam sai, porque os dois estão no main. O teste passa a rodar também com o `sintetico.py`.
- **Embaralhado:** as sementes de modelo além da primeira não calculam mais a permutação, que era descartada.
- **Limiar de 3 erros-padrão:** a docstring dizia "1 de cada 6" rodadas com falso alarme, e esta entrada de
  2026-11-28 diz "1 de 8". A docstring passa a remeter a esta entrada, sem repetir o número.

**Evidência.** `testes/test_previsao_t1_modelos.py` (pares com as três do histórico recusados antes do ajuste),
`testes/test_previsao_t1_importancias.py` (o `importancias.csv` relido passa no contrato; sem sementes de
permutação, só as métricas) e `testes/test_previsao_t1_rodar.py` (as plantadas no topo dos rankings, com o gerador
dos testes e com o `sintetico.py`; o verificador dos rankings acusa uma plantada fora do topo; uma média do treino de
outros recortes é erro). Nenhum dado real é lido.

**Ao juntar com o `main` (2026-12-14).** Este PR ficou aberto enquanto o `main` ganhou a baseline sintética, a série
de janelas e o diagnóstico do Random Forest, que gravavam pelo `modelos.gravar`. Eles passam a gravar pelo
`contrato.gravar`, que faz a mesma coisa, e o `rodar.py` mantém a rede com o gabarito das plantadas e as figuras
do #41. Nenhuma medida muda: o que muda é só por onde os arquivos são lidos, gravados e validados.
**Resultado (rodado depois deste registro; os números estão nos CSVs, não aqui).** No *difícil*, a série não chega
ao critério decisivo da F.7 em nenhuma janela, nem com folga 1 nem com folga 0: a fração de redes com as três
plantadas no topo fica bem abaixo do limiar em todo k, nas duas etapas e com e sem histórico. Janelas mais longas
ajudam pouco e não mudam o veredito. O EM com histórico é a combinação mais fraca, como na baseline. A folga 0
(limite superior) não melhora de modo sistemático em relação à folga 1, então o ano de folga não é o que segura a
rede no *difícil*. Ao mesmo tempo, quase todos os modelos continuam abaixo do MAE da persistência em todas as
janelas, e o MAE cai um pouco com k: de novo, prever melhor não garante recuperar as variáveis certas. Pela F.7, o
resultado é relatado como está e não muda nada no desenho.

**Evidência do resultado.** `experimentos/previsao_t1/saida/sintetico/dificil/serie_janelas/resumo_f6_por_k.csv`
e `resumo_mae.csv`; os mesmos arquivos em `.../dificil/serie_janelas_folga0_limite_superior/`.

## 2026-12-14 — Protocolo da execução real da previsão de t+1, escrito antes de rodar (issue #46, X2)

**Decisão (Gabriela).** A seção G do `docs/PROTOCOLO.md` fixa a execução real da cadeia validada na seção F. A
metodologia (#42) fica para depois: ela documenta, não decide nada que a execução precise. As três escolhas do
grupo, feitas antes de qualquer modelo com o desfecho verdadeiro:

1. **Preditores: todas as colunas que o contrato aceita**, sem corte por redundância. Foi considerado usar só as 7
   variáveis da rede validada no sintético, ou só o nível de dimensão. A escolha foi não cortar, para que nenhuma
   variável fique fora antes de a rede ser vista. O custo fica declarado: itens, dimensões e `iie_prop` entram
   juntos, como o ruído correlacionado do *difícil*, e a leitura da G.7 passa a ser por família.
2. **Janelas: a expansiva (principal) e a deslizante de k = 1 a 5 (descritiva)**, com folga 1. A deslizante não
   escolhe janela.
3. **O teste final (t = 2024 → 2025) entra, uma vez só,** só com a janela expansiva. É o único desfecho nunca visto
   e a parte confirmatória da execução.

O controle negativo (modo embaralhado, nos mesmos pares e preditores) roda primeiro e pode parar a execução (G.6).

**Por quê.** A regra 10 pede o desenho antes da execução, e a regra 7 pede a lista de preditores fixada antes. A
baseline sintética está completa (B0–B4), e o modo real só existe travado no `rodar.py`.

**O que falta para rodar.** (1) Revisão e merge desta seção; (2) o modo `real` do `rodar.py` implementado e
testado sem dado real (recortes, teste final, controle negativo e a pasta que recusa ser regravada); (3) uma
entrada neste arquivo mudando o `PROTOCOLO_CONGELADO` para `True`.

**Evidência.** `docs/PROTOCOLO.md`, seção G. A lista de preditores é o `colunas_pares.csv` do `dados.py`.

## 2026-12-14 — O modo real do `rodar.py`, ainda travado (issue #46)

**Decisão (Gabriela).** O modo `real` passa a fazer o que a seção G do `docs/PROTOCOLO.md` descreve, mas continua
travado: o `PROTOCOLO_CONGELADO` segue `False`, e só muda numa entrada própria deste arquivo, depois de a seção G
estar no `main`.
- **Ordem:** gera os pares do dataset (`dados.py`) na pasta da execução, roda o controle negativo (o modo
  embaralhado) e **para** se ele reprovar, sem nenhum modelo com o desfecho verdadeiro (G.6); se passar, roda a
  janela expansiva, a deslizante (k = 1 a 5) e o teste final.
- **Teste final:** o `recortes.recorte_teste_final` é a única porta para o t = 2024. Ele recusa sem
  `liberado=True`, valida só em t = 2024 → 2025 e treina só com `ano_alvo` <= 2023 (folga 1). Todos os outros
  recortes continuam recusando o t = 2024.
- **Seção D:** recusa rodar com a árvore do git suja ou com `saida/real/` já existente, e cada CSV começa com uma
  linha `#` com o commit, o branch e o sha256 do dataset, como no estudo de fatores.
- **Semente de modelo 0 e permutação 0 a 4** (G.5). O controle negativo usa as sementes do `SEMENTES_EMBARALHADO`.

**Por quê.** Para que a execução, quando liberada, seja só mudar a trava e rodar um comando, sem código novo escrito
depois de o protocolo ser congelado.

**Evidência.** `testes/test_previsao_t1_rodar.py` (com pares inventados e a trava aberta só no teste: as quatro
pastas, o teste final só em 2024, o cabeçalho, a recusa com pasta existente e com git sujo, e a parada quando o
controle reprova) e `testes/test_previsao_t1_recortes.py` (o teste final trancado sem liberação, o treino até
`ano_alvo` 2023, um recorte de teste final feito à mão em outro ano recusado). Nenhum modelo rodou com o desfecho
verdadeiro: só se conferiu, sem modelo, que os pares reais passam no contrato e que os recortes saem como na G.3 e
na G.4.

## 2026-12-14 — O protocolo da execução real está congelado: o modo real é liberado (issue #46)

**Decisão (Gabriela).** O `PROTOCOLO_CONGELADO` do `rodar.py` passa a `True`. A seção G do `docs/PROTOCOLO.md`
(PR #55) e o modo real que a implementa (PR #56, levado ao `main` pelo PR #57) estão no `main`. A partir daqui, a
seção G não muda antes da execução, e a execução é única (seção D):

    python -m experimentos.previsao_t1.rodar --modo real

com a árvore do git limpa e sem `experimentos/previsao_t1/saida/real/`. As saídas entram no git no PR da
execução, congeladas, e o relato segue a leitura da G.7, inclusive os nulos.

**Por quê.** A regra 10 pede o desenho registrado antes da execução, e ele está. Nenhum modelo rodou com o
desfecho verdadeiro até aqui.

**Evidência.** `docs/PROTOCOLO.md`, seção G; `testes/test_previsao_t1_rodar.py` (a trava aberta, e fechada ela
continua recusando).

## 2026-12-14 — A figura da rede por cenário: qual semente de geração é desenhada (issue #41, R4)

**Decisão (João; revisão do Gustavo no pull request).** Fecha o "Fica para depois do B1" da entrada de 2026-12-11. O
`baseline_sintetica.py` passa a gravar, na pasta de cada cenário (*fácil*, *parelho* e *difícil*):
- `figuras/`: a rede bipartida 4 × 7 e o mapa de calor, com e sem histórico, AF e EM lado a lado, pelas mesmas
  funções do `redes.py`;
- `graus.csv`: o grau simples e o ponderado de cada nó, por rede e na rede média de cada semente de geração.

As arestas observadas contra as esperadas, pela regra da F.5 e pela antiga, já saem no `acerto_metodo.csv` (colunas do
`redes.arestas`), por isso a baseline não grava um `arestas.csv`.

**A semente desenhada é a 0, nos três cenários.** A baseline tem uma rede média por semente de geração (F.9), e a
figura mostra uma só. A 0 é a semente em que a F.3 define o efeito padronizado do gabarito e a que o `rodar.py` já
usa por padrão. Juntar as cinco sementes numa rede só fica de fora: seria uma rede que a F.6 não define.

**O que já se sabia.** A escolha foi feita depois do resultado da baseline (B2, entradas de 2026-12-13 e 2026-12-14),
mas antes de ver qualquer figura ou contagem de arestas da semente 0 no *parelho* e no *difícil*. A figura é uma
ilustração: o veredito continua sendo o da F.7, nas redes das cinco sementes, e a contagem das outras sementes fica
no `acerto_metodo.csv`. Nenhuma medida, nenhum peso e nenhum veredito muda.

**Evidência.** `testes/test_previsao_t1_baseline_sintetica.py`.

**Resultado (rodada de 2026-12-14).** `python -m experimentos.previsao_t1.baseline_sintetica --cenario <cenario>`, um
cenário por vez, com as cinco sementes; saídas fora do git. Os vereditos da F.7 são os mesmos da entrada da B2 em toda
etapa × histórico (`veredito.csv`). Na semente 0 (`acerto_metodo.csv`, linhas com `is_media` = 1):
- **fácil:** a rede média é a do gabarito, com e sem histórico, em AF e EM;
- **parelho:** as plantadas ficam no topo e não há aresta falsa, mas faltam arestas, quase todas no EM com histórico;
- **difícil:** faltam arestas em toda etapa × histórico. No EM com histórico a rede fica quase sem arestas, e a
  `reprovacao_tm1`, ruído correlacionado com o `abandono_tm1`, entra no topo do grau ponderado.

**Cuidado ao ler a figura do *difícil*.** No AF com histórico, a semente 0 é a que tem mais arestas verdadeiras entre as
cinco, e na maioria das outras as plantadas não ocupam o topo. A figura, sozinha, mostra o método melhor do que ele foi:
ela deve ser apresentada junto com o veredito (NÃO FUNCIONA). A semente não é trocada por causa disso (F.9).

## 2026-12-14 — A execução real da previsão de t+1: saídas congeladas, resumos e o notebook 04 (issue #46)

**Decisão (Gabriela).**
- **Saídas congeladas.** A execução única da seção G (`python -m experimentos.previsao_t1.rodar --modo real`, no
  commit `15469ed` do `main`, com a árvore limpa) entra inteira no git em `experimentos/previsao_t1/saida/real/`,
  como pede a seção D: os pares, o controle negativo, a janela expansiva, a deslizante e o teste final, cada CSV com
  o commit e o sha256 do dataset na primeira linha. O `.gitignore` ganha a exceção, e com a pasta versionada a trava
  "recusa se `saida/real/` existe" vale em qualquer clone.
- **Resumos.** O `experimentos/previsao_t1/resumo_real.py` calcula, a partir das saídas congeladas, as tabelas que o
  notebook desenha (`saida/real_resumo/`, também versionada e regerada pelo `rodar_tudo.py`). As famílias de
  variáveis da leitura da G.7 são fixadas por prefixo do nome. A rede média da deslizante, que mistura os k, não é
  usada: a deslizante entra por k.
- **O notebook 04 muda.** O `notebooks/04_mlp_regressao.ipynb`, esqueleto da Etapa 4 que nunca rodou (protocolo
  substituído em 2026-11-14), sai, e o `notebooks/04_previsao_t1.ipynb` entra no lugar dele, mantendo o limite de
  dois notebooks do README. Ele só lê, filtra e desenha (regra 4). O esqueleto antigo fica no histórico do git.

**Resultado (como saiu; os números estão nos CSVs, não aqui).**
- **Controle negativo:** aprovado. Nenhum algoritmo × histórico ganhou da média do treino além do limite com o
  desfecho embaralhado (`real_resumo/controle.csv`).
- **Previsão (G.1, 1 e 2):** na janela expansiva, todos os algoritmos batem a persistência na maior parte dos
  recortes, com e sem histórico, nas duas etapas, e de forma mais consistente no EM (`bate_persistencia.csv`). Isso
  **contraria duas expectativas da G.8**: a de que a persistência seria difícil de bater, mais no EM, e a de que, sem
  histórico, nenhum algoritmo a bateria na maior parte dos recortes.
- **Teste final (G.1, 5):** no t = 2024 → 2025, quase todos os modelos batem a persistência nas duas etapas; a
  exceção é a `mlp_64_32` com histórico no AF (`teste_final.csv`).
- **Consenso (G.1, 3):** com histórico, o `abandono_tm1` lidera o grau ponderado nas duas etapas. Sem histórico,
  lideram, no AF, o `reprovacao_tm1` e as variáveis de contexto (localização e rede pública) e, no EM, a dependência
  e a rede pública, que são redundantes entre si. A infraestrutura aparece espalhada entre itens, dimensões e o `iie_prop`, e as
  posições dentro dela mudam entre a expansiva e o teste final, como a G.8 esperava (`grau_rede_media.csv`,
  `grau_familia.csv`). Os marcadores da fonte têm grau zero.
- **Agregadores:** o ranking pelo grau ponderado concorda de perto com Borda e com a média das posições, e esses
  dois ordenam as variáveis da mesma forma (`concordancia.csv`).
- **Estabilidade e janela (G.1, 4):** o histórico e o contexto ficam no topo em quase todos os recortes; os itens de
  infraestrutura entram e saem do topo conforme a janela (`estabilidade.csv`). Na deslizante, o erro cai de um para
  poucos anos de treino e depois quase não muda; a série descreve e não escolhe janela.

**Leitura (G.7).** O grau diz em que os modelos se apoiam para prever, não o que causa abandono. A infraestrutura é
lida por família. O método funcionou no sintético *fácil*, em parte no *parelho* e não no *difícil*, e nada mostra a
qual deles os dados reais se parecem.

**Evidência.** `experimentos/previsao_t1/saida/real/` e `saida/real_resumo/`; `notebooks/04_previsao_t1.ipynb`;
`testes/test_previsao_t1_resumo_real.py`.

---

## 2026-12-15 — Redes e ranking separados por janela, antes de rodar (issue #62, H2)

**Decisão (João).** Na reunião de 14/12, o grupo viu que a rede da deslizante juntava k = 1 a 5 numa rede só, o que
não faz sentido. O desenho da correção está na H.2 do `docs/PROTOCOLO.md`:
1. **A rede média passa a ser por janela** no `redes.py`: os recortes de cada k têm a sua (`media_k1` a `media_k5`).
   A expansiva e o teste final continuam com uma só (`media`), com os mesmos números.
2. **O `saida/real/deslizante/redes_media.csv` mistura os k e não é lido**, nem as linhas `media` do `graus.csv` e as
   figuras da mesma pasta. Eles ficam no git, porque a execução real é congelada (seção D). As redes por janela saem
   do `redes.csv` de cada recorte, que está certo, e vão para o `saida/real_resumo/`.
3. **No sintético, uma rede média por semente de geração × k**, em cada cenário, com a folga 1. A entrada de
   2026-12-14 sobre a série tirou a rede média que misturava sementes e janelas, e ela não volta.

**O que não muda.** Nenhum modelo é ajustado com o desfecho real, nenhuma saída de `saida/real/` é regravada, e a
regra de aresta é a da F.5. No real, a leitura é exploratória: as saídas já foram vistas.

**Resultado (2026-12-15; os números estão nos CSVs, não aqui).**
- **Real, com histórico:** o `abandono_tm1` é o primeiro em toda janela, nas duas etapas (`grau_janela.csv`).
- **Real, sem histórico:** no AF, `localizacao`, `reprovacao_tm1`, `rede_publica` e `iie_prop` ficam entre as cinco
  primeiras em todo k e na expansiva; a `localizacao` lidera em todo k e o `reprovacao_tm1`, na expansiva. No EM,
  `dependencia` e `rede_publica` são a primeira e a segunda em toda janela.
- **Real, infraestrutura:** fora o `iie_prop` no AF sem histórico, nenhum item nem dimensão fica entre as cinco primeiras em
  todas as janelas. Pela G.7, são lidos como instáveis e por família.
- **Sintético, rede média de cada semente × k:** no *fácil* e no *parelho*, as plantadas ocupam o topo do grau
  ponderado em toda semente e em todo k, nas duas etapas. No *parelho*, isso não acontece em todas as redes de um
  recorte só, sobretudo no EM com k pequeno (`resumo_f6_por_k.csv`): a média entre recortes esconde essa variação. No
  *difícil*, as plantadas falham no topo em parte das sementes em todo k, mais no EM (`graus_janela.csv`).

**Leitura.** Separar as janelas não muda o que lidera nos dados reais e mostra que a infraestrutura depende da janela.
Uma rede média com as plantadas no topo não garante o mesmo em cada recorte. A série não escolhe janela.

**Evidência.** `experimentos/previsao_t1/saida/real_resumo/` (`redes_media_janela.csv`, `grau_janela.csv`); no sintético,
`saida/sintetico/<cenario>/serie_janelas/` (fora do git; `python -m experimentos.previsao_t1.serie_janelas --cenario
CENARIO --folga 1`); `notebooks/04_previsao_t1.ipynb`, seção H.2; `testes/test_previsao_t1_redes.py`,
`test_previsao_t1_serie_janelas.py` e `test_previsao_t1_resumo_real.py`.

---

## 2026-12-16 — Erro (MAE e RMSE) de cada ranking contra o gabarito sintético, antes de calcular (issue #63, H3)

**Decisão (João).** Na reunião de 14/12, faltou o erro da centralidade em cada k, comparado com o dos quatro algoritmos.
O desenho e o critério estão na H.3 do `docs/PROTOCOLO.md`, escritos antes de calcular qualquer erro:
1. **O erro é da posição**, e não da previsão: MAE e RMSE entre a posição que o ranking dá e a do gabarito, com a
   posição média nos empates dos dois lados.
2. **O critério de "melhor":** MAE médio menor e vitória em pelo menos 60% das redes (empate vale meio), contra cada
   algoritmo. Decide o grau ponderado no *parelho*, com histórico, na expansiva. Comparar com um algoritmo de cada vez, e não
   com o melhor dos quatro em cada rede, é o que corresponde à escolha de quem usa: sem gabarito, não se sabe qual
   algoritmo acertou mais naquela rede.
3. **Entradas:** as redes da baseline (B2) e da série de janelas (B4, folga 1) que já existem. Nenhum modelo é ajustado.
4. **Um resumo entra no git** (`experimentos/previsao_t1/saida/sintetico_resumo/`), para o notebook 04 abrir em qualquer clone.
   Os erros por rede ficam fora, como as outras saídas do sintético.

**Resultado (2026-12-16; os números estão nos CSVs, não aqui).**
- **O caso que decide: EM PARTE nas duas etapas.** No *parelho*, com histórico, na expansiva, o grau ponderado não é melhor que
  os quatro. No AF, vence só a `mlp_professor`. No EM, vence as duas redes neurais e o Random Forest, e não a Ridge
  (`veredito_rankings.csv`, `comparacao_rankings.csv`).
- **Em nenhum cenário, janela, etapa ou histórico um agregador é melhor que os quatro.** A Ridge nunca é vencida, por
  nenhum dos três agregadores. No *parelho*, o consenso costuma vencer as duas redes neurais.
- **Por k:** no *parelho* e no *difícil*, o erro é maior com k = 1 e cai com mais anos de treino, sobretudo no EM; no
  *fácil*, muda pouco (`erro_rankings.csv`).
- **O RMSE não muda a leitura:** o placar dele contra a Ridge também fica abaixo do limite no caso que decide.

**Leitura.** O consenso protege de escolher o pior algoritmo, mas não supera o melhor. Duas ressalvas, escritas depois
de ver o resultado, que não mudam o veredito:
- **O piso da H.3 pesa mais no consenso.** Ele soma os pesos dos quatro e quase sempre ordena o ruído, enquanto um
  algoritmo sozinho pode dar zero a várias variáveis de ruído e empatá-las, como no gabarito. Parte do erro vem daí, e
  não das plantadas: no *fácil*, as plantadas estão sempre no topo do grau ponderado e o erro não é zero.
- **O gerador é quase todo linear** (F.3), o que favorece a Ridge. Nos dados reais não se sabe se ela seria a melhor.

Medir o erro só nas plantadas separaria as duas partes, mas seria uma medida nova, escolhida depois do resultado: se o
grupo quiser, vai para o protocolo antes.

**Evidência.** `experimentos/previsao_t1/erro_rankings.py`; `experimentos/previsao_t1/saida/sintetico_resumo/`;
`notebooks/04_previsao_t1.ipynb`, seção H.3; `testes/test_previsao_t1_erro_rankings.py`.

---

## 2026-12-16 — Ranking pela posição e outras centralidades, antes de rodar (issues #61 e #65, H1 e H4)

**Decisão (Gustavo).** Os dois pedidos da reunião de 14/12 sobre o ranking entram juntos, como agregadores a mais,
com as definições fixadas na H.1 e na H.4 do `docs/PROTOCOLO.md` antes de calcular qualquer um:
1. **`grau_posicao` (H.1, proposta do professor):** em cada algoritmo de cada rede, só as n variáveis com
   `importancia_truncada` > 0 entram; a de posição p recebe (n − p + 1)/n, empate fica com a posição média, as outras
   recebem 0, e um algoritmo sem nenhuma variável > 0 dá 0 a todas. O agregador é a soma por variável.
2. **Quatro centralidades na mesma rede bipartida (H.4):** `grau_nao_ponderado` (algoritmos com `aresta` = 1),
   `pagerank` (ponderado, amortecimento 0,85), `autovetor` (ponderado) e `betweenness` (ponderada, comprimento =
   1/peso, ligação de peso 0 fora). Só o valor das variáveis entra no ranking.
3. **Formato do `rankings.csv`** (`COLUNAS_RANKINGS`, mesma regra de posição): `rankings_posicao.csv` e
   `rankings_centralidades.csv`, ao lado do `redes.csv` em `saida/sintetico/<cenario>/baseline/` e `serie_janelas/`
   (folga 1), nos três cenários; no real, em `saida/real_resumo/`, a partir dos `redes.csv` congelados.
4. **`networkx`** entra no `requirements.txt`, com a versão fixada, para o PageRank e a betweenness. O autovetor sai da
   decomposição da matriz de pesos (`numpy`), porque uma variável sem ligação deixa o grafo desconexo e a iteração do
   `networkx` passaria a depender de convergência (H.4). Os valores são arredondados em 12 casas antes da posição.

**Por quê.** O professor propôs o peso pela posição, e o grupo quis outras centralidades para quem revisar. As
definições, os cuidados (empates no grau não ponderado e na betweenness; PageRank e autovetor tendendo a acompanhar o
grau ponderado numa bipartida com só 4 algoritmos) e o critério de leitura foram escritos antes de ver qualquer
valor. Todas são reportadas, inclusive as piores, e **nenhuma substitui o grau ponderado depois de vista** (regra 7).

**O que não muda.** Nenhum modelo é ajustado, nenhuma saída de `saida/real/` é regravada, e o grau ponderado, Borda e
a média das posições continuam como estão. No real, a leitura é exploratória: as redes já foram vistas.

**Série do difícil.** A série de janelas do *difícil* (folga 1) não existia nesta máquina e foi gerada pelo
`serie_janelas.py` do `main`, sem mudança, antes de calcular os rankings novos.

**Evidência.** `docs/PROTOCOLO.md`, H.1 e H.4.

---

## 2026-12-16 — Resultado do ranking pela posição e das outras centralidades no sintético (issues #61 e #65, H1 e H4)

**O que foi feito.** O `centralidades.py` gravou o `rankings_posicao.csv` e o `rankings_centralidades.csv` nas seis
pastas do sintético (três cenários, `baseline/` e `serie_janelas/` com folga 1) e, no real, em `saida/real_resumo/`. O
`erro_rankings.py` da H.3 (#69, mesclado neste branch) foi rodado uma vez, sem mudança, e mediu os agregadores novos
contra o gabarito com o critério dos 60%. Para os quatro algoritmos, o grau ponderado, Borda e a média das posições, o
resumo regerado aqui é igual, linha a linha, ao que foi versionado no #69, inclusive no *difícil*, cuja série foi
regerada nesta máquina.

**Resultado, pelo critério da H.3** (`saida/sintetico_resumo/veredito_rankings.csv` e `comparacao_rankings.csv`;
figuras e tabelas no `notebooks/04_previsao_t1.ipynb`, seções H.1 e H.4):
- **`grau_posicao`:** no caso que decide (*parelho*, expansiva, com histórico) tem o mesmo veredito do grau ponderado,
  EM PARTE, e vence o mesmo número de algoritmos nas duas etapas. Não é melhor que os quatro em nenhum grupo.
- **`pagerank` e `autovetor`:** acompanham o grau ponderado, como a H.4 previa; no caso que decide, o mesmo veredito.
- **`grau_nao_ponderado`:** no caso que decide, NÃO É MELHOR nas duas etapas; empata muito, como previsto.
- **`betweenness`:** é o único agregador, antigo ou novo, MELHOR QUE OS QUATRO em algum grupo, e isso só acontece
  **sem histórico**, nos três cenários. Com histórico, não vence os quatro em nenhum grupo, e no *fácil* erra mais que
  todos. A leitura vem do cuidado escrito antes: a betweenness dá 0 a quem liga a um só algoritmo, e o gabarito empata
  o ruído; zerar o ruído leva o erro para perto do piso da H.3, sem dizer que as plantadas foram bem ordenadas. Ela é
  reportada e **não substitui o grau ponderado** (H.4, regra 7).

**No real.** Os dois arquivos em `saida/real_resumo/` são descritivos (G.7, por família) e não escolhem nada.

**Evidência.** `experimentos/previsao_t1/centralidades.py`, `erro_rankings.py`; `saida/sintetico_resumo/`;
`saida/real_resumo/rankings_posicao.csv` e `rankings_centralidades.csv`; `notebooks/04_previsao_t1.ipynb`, seções H.1
e H.4; `testes/test_previsao_t1_centralidades.py`.

---

## 2026-12-17 — Erro das N primeiras variáveis da centralidade no real, antes de rodar (issue #64, H5)

**Decisão (Gabriela; executada pelo Gustavo).** Das três opções da issue #64, fica a **2**: treinar um modelo com as N
primeiras variáveis da centralidade (`grau_posicao`, H.1) e comparar o erro dele com o das N primeiras de cada algoritmo
sozinho (Ridge, Random Forest, MLP Professor e MLP 64-32), com o mesmo avaliador. O `grau_ponderado` entra como fonte
extra. O desenho e o critério estão na H.5 do `docs/PROTOCOLO.md`, escritos antes de rodar.

**Exceção declarada à regra 7.** As variáveis de X são escolhidas pela importância delas para prever o desfecho.
Aceitamos porque é a própria pergunta: transformar o ranking em previsão é o único jeito de medir no real o erro de um
ranking, que não tem gabarito. O resultado não escolhe variável, modelo nem N para nenhuma outra análise, e todos os N
e todas as fontes são reportados.

**Retreino no real.** A seção H diz que nenhum modelo é ajustado de novo com o desfecho real; a H.5 retreina. Por isso
ela é **exploratória**: as saídas reais já foram vistas, e nada em `saida/real/` é regravado. O resultado é evidência
exploratória, não prova.

**Escolhas fixadas antes de rodar.**
- **k = 3** na deslizante, escolhido para reduzir o tempo de processamento, não pelo resultado.
- **Folga 0:** para prever Y (pares de `ano` = Y, desfecho de Y + 1), o ranking vem do recorte `deslizante_k3_{Y−1}`.
  Entram Y = 2014 a 2023. O 2013 sai porque não tem recorte anterior.
- **2025 fora:** nada do teste final é usado.
- N ∈ {5, 10, 15}; avaliadores Ridge e Random Forest; critério dos 60% contra cada fonte individual, como na H.3.

**Base diferente, declarada.**
1. A execução real dos modelos usou **folga 1**, então a H.5 fica numa base diferente da seção G.
2. A rede de Y − 1 já viu o **abandono de Y**, que não estaria publicado no começo de Y + 1. Por isso o resultado leva o
   rótulo **limite superior**. Nenhuma linha prevista e nenhuma variável de Y entram na rede.
3. A centralidade e os quatro rankings individuais saem da **mesma rede**, então a comparação entre eles continua
   justa. A diferença de base afeta só a comparação com "todas" e com a persistência.
4. O ranking que prevê Y = 2020 vem do recorte cujo desfecho é 2020 (pandemia). Fica anotado só para a leitura.

**Evidência.** `docs/PROTOCOLO.md`, H.5; o diagnóstico de onde as importâncias são medidas (na validação,
`experimentos/previsao_t1/importancias.py`, função `rodar`) e da folga da execução real (`rodar.py`, que chama
`recortes.gerar_recortes_deslizantes` com a folga padrão).

---

## 2026-12-17 — Resultado do erro das N primeiras variáveis da centralidade no real (issue #64, H5)

**O que foi feito.** O `topn_centralidade.py` rodou uma vez, com o desenho e o critério da H.5, e gravou
`saida/real_h5/topn_erros.csv`. Antes da execução completa, o teste pequeno (AF, com histórico, N = 10, Ridge)
conferiu que a fonte "todas" reproduz o MAE do `saida/real/deslizante/metricas.csv` em todos os anos. A mesma
conferência roda de novo, dentro do script, em todos os grupos e nos dois avaliadores. Nada em `saida/real/` mudou.
**Exploratório e limite superior** (folga 0); **não é prova**.

**Resultado, pelo critério da H.5** (`saida/real_h5/topn_veredito.csv`, `topn_placar.csv` e `topn_comparacao.csv`;
figuras e tabelas no `notebooks/04_previsao_t1.ipynb`, seção H.5):
- **`grau_posicao` (a principal):** não erra menos que os quatro algoritmos em **nenhum** grupo (avaliador × N × etapa
  × histórico). Nos demais, fica entre EM PARTE e NÃO ERRA MENOS. A resposta à pergunta da H.5 é **não**.
- **`grau_ponderado` (extra):** é ERRA MENOS em poucos grupos, todos com o avaliador Ridge, e EM PARTE ou NÃO ERRA MENOS
  no resto. Ele não substitui a principal depois de visto.
- Nas figuras, as linhas das fontes de ranking ficam muito próximas entre si, e longe da persistência na maior parte
  dos anos.

**Observação sobre o completar com zeros (regra fixada antes, não mudada).** Os rankings de algoritmo sozinho às vezes
têm menos de N variáveis com importância > 0, sobretudo com N = 15 e no MLP 64-32, e foram completados em ordem
alfabética. Os rankings de centralidade, que somam os quatro algoritmos, não precisaram disso. Então, com N grande,
parte do top-N de um algoritmo é escolhida pelo nome, e não pela importância. As contagens estão no
`topn_resumo.csv` (`n_rankings_completados` e `n_completadas_total`).

**Evidência.** `experimentos/previsao_t1/topn_centralidade.py`; `experimentos/previsao_t1/saida/real_h5/`;
`notebooks/04_previsao_t1.ipynb`, seção H.5; `testes/test_previsao_t1_topn_centralidade.py`.
