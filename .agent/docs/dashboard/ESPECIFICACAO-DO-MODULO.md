# Dashboard — Especificação do módulo

_2026-12-26 · O que o módulo entrega ao cliente. É a base para o design. Não trata de layout, e relatórios ficam para depois._

> **Revisão 2 (2026-12-27):** alinhada à Proposta D, escolhida pelo usuário. Mudaram os números do topo (§3), a divisão do CMV (§4.2), a comparação entre períodos (§2.3) e os pratos (§4.3). Entraram o grupo Produção (§4.1) e os limites por bloco (§4.7).

> **Revisão 3 (2026-12-31):** trechos vencidos pela união com a `develop` e pela conferência com o código, sem mudar decisão do usuário. O grupo se chama "Preparos" (§4.1, §4.7 e §10; a parte do caminho continua "Produção"). As vendas do ciclo seguem o dia confirmado em cada contagem, com os motivos de falta que a Contagem já usa (§5 e §9). Grupo fora do CMV mostra só as compras (§4.1). Item de revenda pode ficar sem preço (§4.3). Somar ciclos do CMV % usa só os de vendas confiáveis (§2.2). "Dias sem vendas" já existe (§9). As decisões A, B e C do lote 2, tomadas pelo usuário em 2026-12-31, entraram na §4.2 ("Vencida"), na §4.3 (ciclos com vendas confiáveis) e na [visão](./VISAO-DE-NEGOCIO.md) (23 a 25).

> **Revisão 4 (2026-12-31):** o CMV % entrou no cartão do CMV (§1 e §3.2), pela decisão 27 da [visão](./VISAO-DE-NEGOCIO.md).

Motivos e alternativas de cada decisão: [`VISAO-DE-NEGOCIO.md`](./VISAO-DE-NEGOCIO.md).

## 1. O que é

O Dashboard mostra ao dono como o restaurante foi em um período e onde ele perdeu dinheiro. Todo dado tem uma referência de período.

| Pergunta do cliente | Onde está a resposta |
|---------------------|----------------------|
| Quanto gastei com insumos, e isso foi bom ou ruim? | CMV do período (§3). O CMV % aparece no cartão do CMV e, por ciclo, em Resultado por ciclo (§4.6) |
| Quanto gastei além do que deveria? | Gasto acima do previsto, por ciclo (§4.6), e o não explicado (§4.2) |
| Quanto tenho parado em estoque, e em quais grupos? | Estoque contado, por grupo (§3 e §4.1) |
| Quais grupos e insumos pesam mais? | Grupos e insumos (§4.1) |
| Quais pratos custam mais? | Pratos (§4.3) |
| O que ficou mais caro? | Preço dos insumos (§4.4) |
| De quem mais compro, e quem cobra mais caro? | Fornecedores (§4.5) |
| Estou melhorando ou piorando? | Resultado por ciclo (§4.6) |

## 2. Período

O CMV real só existe entre duas contagens completas. Esse intervalo se chama **ciclo**, e todo período do Dashboard é feito de ciclos completos ou do ciclo em aberto.

### 2.1. Opções do filtro

Um filtro só vale para todos os dados.

| Forma | Opções |
|-------|--------|
| **Por ciclo** | Último ciclo (abre aqui) · Últimos 3 ciclos · Personalizado, da contagem X até a Y |
| **Por mês** | Um mês · Últimos 3 meses · Ano |
| **Ciclo em aberto** | Da última contagem completa até hoje |

As datas reais e a quantidade de ciclos aparecem junto do período escolhido.

### 2.2. Regras

1. Só ciclos completos entram. Se uma contagem deixou insumo sem medição, os dois ciclos ligados a ela ficam fora de todos os dados, com aviso.
2. No filtro por mês, cada ciclo entra inteiro no mês em que tem mais dias. No empate, vale o mês em que termina.
3. "Ciclo em aberto" não tem CMV do período, CMV % nem gasto acima do previsto. Os demais dados são parciais.
4. Sem nenhum ciclo completo, o Dashboard abre em "Ciclo em aberto". Sem nenhuma contagem completa, o período é "Desde o início do uso", até hoje.
5. Ao somar ciclos, os percentuais são recalculados sobre os totais, e o estoque é o da última contagem. O CMV % usa só os ciclos com vendas confiáveis e diz quantos entraram.

### 2.3. Comparação entre períodos

Só dois blocos comparam com outro período: **Resultado por ciclo** (§4.6), quando houver período anterior, e **Preço dos insumos** (§4.4). O resto da tela mostra só o período escolhido, sem setas nem "vs. outubro".

- Mês compara com o mês anterior. Ciclos comparam com a mesma quantidade de ciclos anteriores.
- "Ciclo em aberto" só compara preços.

## 3. Números principais

### 3.1. Nomes na tela

Os nomes usam o vocabulário do restaurante e, quando o app já tem um termo, repetem o do app. O texto de apoio explica o número sem precisar de ajuda.

| Nome na tela | Texto de apoio | Nome anterior |
|--------------|----------------|---------------|
| **CMV do período** | Custo dos insumos que saíram do estoque | CMV total |
| **CMV %** | Quanto das vendas foi gasto com insumos | Mantido: é o termo das fichas |
| **Gasto acima do previsto** | A mais do que as fichas técnicas previam | Valor mal aproveitado |
| **Estoque contado** | Na contagem de 03/12 | Valor em estoque |
| **Compras recebidas** | Insumos que entraram no período | Compras |
| **CMV do período por caminho** | Por onde os insumos saíram do estoque | Previsto e gasto |
| **Vendas** · **Produção** · **Perdas registradas** · **Não explicado** | As partes do CMV do período (§4.2) | Previsto pelas fichas · Perdas registradas · Não explicado |
| **Saída sem registro** | No lugar de "Não explicado", para quem não lança vendas | — |
| **Custo do prato** · **CMV % do prato** | Nos pratos, pela ficha técnica | Custo teórico · % da venda |
| **Preço dos insumos** · **Diferença paga** | R$ 420,00 a mais do que no preço anterior | Preços · Impacto |
| **Pago acima do menor preço** | Pelo mesmo insumo, comparado com outro fornecedor | Pago a mais |
| **Resultado por ciclo** | Cada linha vai de uma contagem completa à outra | Contagens do período |
| **Ciclo em aberto** | Desde a última contagem completa | Em andamento |

Não usar na tela: "teórico", "mal aproveitado", "desvio", "p.p." e "impacto". Diferença entre percentuais é escrita em pontos: "+1,2 ponto".

### 3.2. O que cada número mostra

Quatro números no topo, simples, sem comparação. Com todas as vendas do período lançadas, o CMV do período diz também quanto foi do faturamento ("32,0% do faturamento").

| Dado | O que mostra | Como é calculado | Leva a |
|------|--------------|------------------|--------|
| **CMV do período** | Custo dos insumos que saíram do estoque, em R$ | Estoque inicial + compras − estoque final | CMV por período, na Contagem |
| **Estoque contado** | Valor dos insumos na contagem, em R$ | Última contagem completa do período | Grupos e insumos |
| **Compras recebidas** | Insumos que entraram, em R$ | Soma das entradas | Compras |
| **Perdas registradas** | Perdas lançadas no período, em R$ | Soma das perdas, com ou sem causa | Perdas por causa |

Os totais de CMV, estoque e compras usam só os grupos que contam no CMV.

Dois dados aparecem por ciclo, em Resultado por ciclo (§4.6):

- **CMV %**: CMV do ciclo ÷ vendas dos mesmos dias.
- **Gasto acima do previsto**: CMV do ciclo − o que as fichas previam para o que foi vendido, em % do CMV. Se for negativo, o nome vira **Gasto abaixo do previsto**.

O total de vendas do período não aparece no Painel.

## 4. Análises

Todo ranking é ordenado por R$, com o percentual ao lado.

### 4.1. Grupos e insumos

**Responde:** quais grupos e insumos têm maior CMV e mais dinheiro em estoque.

| Informação | Detalhe |
|------------|---------|
| Por grupo | Estoque inicial, compras, estoque final, CMV em R$ e % do CMV do período |
| Por insumo, ao abrir o grupo | Os mesmos dados |
| Grupos fora do CMV | À parte, só com as compras. A contagem completa não conta esses grupos |

- **Estoque contado por grupo** tem seção própria, antes das outras: o valor total e a divisão pelos grupos. A cor é do grupo e não muda com a posição.
- **Grupo Preparos** (chamado "Produção" até 2026-12-30, inclusive nas contagens antigas): reúne os preparos da cozinha. Os insumos usados neles já estão nos outros grupos. Por isso, só a variação do estoque de preparos entra no CMV (estoque inicial − estoque final), e o valor pode ser negativo. A linha mostra estoque inicial, quanto foi produzido, quanto saiu e estoque final.
- Quando houver ajuste de custo no período, ele aparece na conta do grupo.
- Insumo com CMV negativo (contou mais do que deveria haver) aparece com aviso.

### 4.2. CMV do período por caminho

**Responde:** por onde o CMV saiu do estoque. Só valores em R$, sem destaque para nenhuma parte.

**Vendas + produção + perdas registradas + não explicado = CMV do período**

| Parte | O que é |
|-------|---------|
| **Vendas** | Insumos que vão direto ao prato, mais os itens de revenda, pelas fichas do que foi vendido. Não inclui os preparos |
| **Produção** | Preparos da cozinha que saíram do estoque, medidos pela etiqueta ou pela contagem |
| **Perdas registradas** | Por causa: Estragou · Queda ou quebra · Contaminação · Erro de preparo · Outro · Vencida · Sem causa informada |
| **Não explicado** | O restante: porção maior, ficha desatualizada, erro de contagem ou saída não registrada |

- A venda não baixa estoque no sistema: ela registra o que as fichas previam. Por isso, os preparos do prato ficam só em Produção, sem contar duas vezes.
- Preparo feito com outro preparo também não pode contar duas vezes em Produção. O valor dos preparos usados em outros preparos sai de Produção e volta em "Não explicado": o total do CMV não muda.
- Ajustes de estoque, sobras de contagem e outras saídas formam a linha "Ajustes e outras saídas", que só aparece quando existe.
- Perdas + não explicado **não é sempre igual** ao gasto acima do previsto (§3.2): o preparo usado além da ficha fica em Produção.
- **Sem vendas**, "Vendas" fica vazia e o restante se chama "Saída sem registro". Inclui o uso normal nos pratos e não é um problema em si.
- O "não explicado" nunca é chamado de desvio ou furto.
- "Sem causa informada" reúne as perdas lançadas em Movimentações, que têm motivo em texto livre.
- O "não explicado" pode ser negativo, quando saiu menos do que o registrado. Nesse caso, o texto sugere revisar as fichas e a contagem.

### 4.3. Pratos

**Responde:** quais pratos têm custo alto para o preço e, com vendas, quais mais saem. Funciona com e sem vendas.

| Informação | Detalhe |
|------------|---------|
| Pratos mostrados | Todos os pratos ativos com ficha técnica |
| CMV % do prato | Custo ÷ preço, com os selos que as fichas já usam: Lucrativo (menos de 28%), Equilibrado (28% a 35%) e Alerta (acima de 35%) |
| Custo do prato | Em R$, de uma unidade |
| Quantidade vendida | Nos ciclos do período com vendas confiáveis, dizendo quantos entraram. Só com vendas: quanto mais vendido, maior o prato aparece no gráfico |

- Nome, custo, CMV % e quantidade aparecem ao passar o mouse ou tocar no prato.
- Sem vendas, custo e preço são os das fichas de hoje, e a tela diz isso. É o único dado fora do período escolhido.
- Vendas anteriores à gravação do custo do prato aparecem como "estimado", com o custo atual da ficha.
- Prato sem custo completo fica fora do gráfico e entra em uma linha com a quantidade deles. Todo prato tem preço na ficha. Item de revenda usa o preço cobrado: vendido sem valor em R$, também fica fora.
- Itens de revenda, como bebidas, entram quando foram vendidos no período.
- **Leva a:** ficha técnica do prato ou insumo de revenda.

### 4.4. Preço dos insumos

**Responde:** quais insumos ficaram mais caros e quanto isso custou.

| Informação | Detalhe |
|------------|---------|
| Preço médio pago | No período e no período anterior |
| Variação | Em % |
| Diferença paga | Em R$: diferença de preço × quantidade comprada. "R$ 420,00 a mais" ou "a menos" |

- Mostra aumentos e baixas, com a maior diferença paga primeiro.
- Sem compra no período anterior, compara com a última compra antes dele e mostra a data.
- Insumo comprado pela primeira vez não entra.
- **Leva a:** detalhe do insumo.

### 4.5. Fornecedores

**Responde:** de quem o restaurante mais compra e quem cobra mais caro.

| Informação | Detalhe |
|------------|---------|
| Total comprado | Em R$ e % das compras |
| Pago acima do menor preço | Em R$: diferença para o menor preço pago pelo **mesmo insumo** a outro fornecedor × quantidade |
| Insumos mais caros, ao abrir o fornecedor | Preço dele, menor preço e quem o praticou |

- Só compara insumo comprado de dois ou mais fornecedores. Sem isso, aparece "sem comparação".
- Se o outro fornecedor não vendeu no período, vale a última compra dele, com a data.
- Compras sem fornecedor aparecem em "Sem fornecedor" e ficam fora da comparação.
- **Leva a:** detalhe do fornecedor.

### 4.6. Resultado por ciclo

**Responde:** de quais contagens vêm os números e como o resultado evoluiu.

| Informação | Detalhe |
|------------|---------|
| Contagem final e datas do ciclo | Código e intervalo |
| Resultado do ciclo | Estoque contado, CMV em R$, CMV % e gasto acima do previsto em % do CMV |
| Ciclo incompleto | Aparece sem valores, com a quantidade de insumos não contados |

- No filtro por mês com mais de um mês, os ciclos aparecem agrupados por mês, com o total de cada um.
- É aqui que a tela compara períodos: os ciclos do período anterior aparecem ao lado, quando existem.
- Sem vendas, mostra o CMV em R$ e o estoque de cada ciclo, com a quantidade de dias, sem os percentuais.
- **Leva a:** detalhe do ciclo, na Contagem.

### 4.7. Limites e saídas

| Dado | Máximo no sistema | Na tela | O resto |
|------|-------------------|---------|---------|
| Grupos, no Estoque contado | 10 por empresa. O grupo Preparos, criado pelo sistema, pode ser o 11º | Todos | — |
| Grupos, em Grupos e insumos | Os mesmos 11 | Até 6, todos. Com mais de 6, os 5 maiores e Preparos | "Outros N grupos" e "Ver todos" |
| Insumos do grupo aberto | Sem limite | 5 maiores | "Ver os N insumos" |
| Pratos | Sem limite | Todos com custo e preço, no gráfico | "Ver todos os pratos" e "Ver quais" ficaram fora |
| Preço dos insumos | Sem limite | 5 maiores diferenças | "Ver todos" |
| Fornecedores | Sem limite | 5 maiores | "Outros N", "Sem fornecedor" e "Ver todos" |
| Causas de perda | 7 | Todas as que têm valor | Movimentações |
| Ciclos | Sem limite | Até 12 pontos. Acima disso, um por mês | CMV por período |

"Ver todos" abre uma página com o mesmo período, busca, ordenação e 20 linhas por página. O detalhe de cada bloco está em [`figma/LINKS.md`](./figma/LINKS.md).

## 5. Quando falta dado

O número afetado fica vazio e diz o motivo. Os demais continuam.

| Situação | Efeito |
|----------|--------|
| Há dias sem venda lançada | Sem CMV % e gasto acima do previsto no ciclo. O CMV por caminho usa a forma sem vendas, com o motivo |
| Um lançamento de vendas cruza o começo ou o fim dos dias de um ciclo | O mesmo da linha acima |
| O último dia de vendas de uma das contagens não foi confirmado, ou um período foi lançado duas vezes sem confirmar | O mesmo da linha acima |
| Vendas lançadas sem valor em R$, ou com o faturamento a confirmar | Sem CMV %; o gasto acima do previsto continua |
| Produto vendido marcado como "Ignorar", ou ficha com insumo sem custo | O gasto acima do previsto aparece, com aviso de que pode estar maior que o real |
| O restaurante nunca lançou vendas | CMV % e gasto acima do previsto não aparecem. O CMV por caminho usa a forma sem vendas (§4.2), e os pratos vêm só das fichas (§4.3) |
| Nenhuma contagem completa | Sem CMV nem estoque contado. Os demais dados vão desde o início do uso até hoje, e os preços comparam com a compra anterior |
| Sem período anterior | Resultado por ciclo só com o período escolhido. Os preços comparam com a última compra anterior, com a data |

Se só um dos ciclos do período tiver vendas incompletas, a lista de contagens (§4.6) mostra os percentuais dos outros ciclos.

## 6. Mensagens

| Momento | Texto |
|---------|-------|
| Período por ciclo | **Dados de 09/11 a 03/12.** O CMV só pode ser calculado entre duas contagens completas. Por isso, o período segue as datas das contagens, e não o mês. |
| Período por mês | **Novembro · 2 ciclos completos.** Dados de 26/10 a 03/12. Cada ciclo entra no mês em que tem mais dias. |
| Ciclo em aberto | **Dados desde 03/12.** Este ciclo ainda não fechou. Compras, vendas e perdas são parciais, e o CMV aparece depois da próxima contagem completa. |
| Só uma contagem completa | Esta é a sua primeira contagem completa. O CMV começa a ser calculado na próxima. |
| Nenhuma contagem completa | Faça uma contagem completa para começar a acompanhar o CMV. |
| Contagem incompleta | Dois ciclos ficaram fora dos dados, de 09/11 a 30/11: 3 insumos não foram contados em 16/11. |
| Mês sem ciclo | Nenhum ciclo completo em outubro. |
| Faltam vendas | Faltam vendas de 4 dias. O CMV % e o gasto acima do previsto aparecem quando todas forem lançadas. |
| Lançamento cruza o período | Um lançamento de vendas cobre dias de dois períodos. Por isso, o CMV % e o gasto acima do previsto não aparecem. |

## 7. Quem acessa

Nesta primeira versão, só o **admin** vê o Dashboard, como já acontece com CMV e Vendas.

Hoje o Painel é a primeira tela de todos. O **estoquista** passa a abrir em Estoque, e o **cozinheiro**, em Produções.

## 8. O que não faz parte

- Relatórios, em PDF ou planilha: próxima etapa.
- Avisos de estoque baixo e de lotes vencidos ou a vencer: para depois.
- Compras a receber e contagens atrasadas ou aguardando validação.
- Estoque de hoje: continua no módulo Estoque.
- Lucro, ticket médio, horário de pico e vendas por mesa: o sistema não tem esses dados.

## 9. Do que os dados dependem

| Hábito do restaurante | Sem ele |
|-----------------------|---------|
| Fazer contagens completas com regularidade | Não há CMV nem estoque contado atualizado |
| Lançar vendas de todos os dias ou marcar os dias sem vendas, e confirmar o último dia de vendas em cada contagem | Não há CMV % nem gasto acima do previsto |
| Manter as fichas técnicas atualizadas | O previsto pelas fichas fica errado |
| Informar o fornecedor na entrada | A compra aparece em "Sem fornecedor" |
| Registrar as perdas com causa | A perda vira "Sem causa informada" ou não explicado |

**Dias do ciclo:** as vendas de um ciclo vão do dia seguinte ao último dia de vendas confirmado na primeira contagem até o confirmado na segunda.

**Dia fechado:** pronto em Vendas, como "Dias sem vendas" (Sales 26). O dia marcado não conta como venda que falta.

## 10. Exemplo completo

Dados fictícios, com contas que fecham. Servem de conteúdo para o design.

**Novembro · 2 ciclos completos · 26/10 a 03/12**

| CMV do período | Estoque contado | Compras recebidas | Perdas registradas |
|---|---|---|---|
| R$ 43.100 | R$ 20.500 em 03/12 | R$ 43.400 | R$ 1.500 |

**Grupos**

| Grupo | Estoque inicial | Compras | Estoque final | CMV | % do CMV | % do estoque |
|---|---|---|---|---|---|---|
| Carnes | R$ 7.700 | R$ 19.400 | R$ 7.400 | R$ 19.700 | 45,7% | 36,1% |
| Bebidas | R$ 4.100 | R$ 7.600 | R$ 4.500 | R$ 7.200 | 16,7% | 22,0% |
| Hortifrúti | R$ 1.900 | R$ 6.800 | R$ 2.100 | R$ 6.600 | 15,3% | 10,2% |
| Laticínios | R$ 2.100 | R$ 5.900 | R$ 2.100 | R$ 5.900 | 13,7% | 10,2% |
| Secos | R$ 3.100 | R$ 3.700 | R$ 3.300 | R$ 3.500 | 8,1% | 16,1% |
| Preparos (produzido R$ 9.100, saiu R$ 9.300) | R$ 1.300 | — | R$ 1.100 | R$ 200 | 0,5% | 5,4% |
| **Total** | **R$ 20.200** | **R$ 43.400** | **R$ 20.500** | **R$ 43.100** | **100%** | **100%** |
| Limpeza (fora do CMV) | Não contado | R$ 2.300 | Não contado | — | — | — |

**CMV do período por caminho**

| Parte | Com vendas | Sem vendas |
|---|---|---|
| Vendas | R$ 29.600 | — |
| Produção | R$ 9.300 | R$ 9.300 |
| Perdas registradas | R$ 1.500 (Estragou 520 · Erro de preparo 340 · Sem causa informada 220 · Queda ou quebra 210 · Outro 130 · Contaminação 80) | R$ 1.500 |
| Não explicado | R$ 2.700 | R$ 32.300 (Saída sem registro) |
| **CMV do período** | **R$ 43.100** | **R$ 43.100** |

**Pratos (5 dos ativos)**

| Prato | Vendidos | Custo do prato | CMV % do prato |
|---|---|---|---|
| Filé à parmegiana | 312 | R$ 21,50 | 34,7% |
| Picanha na chapa | 148 | R$ 38,00 | 38,8% |
| Risoto de camarão | 121 | R$ 27,40 | 34,7% |
| Hambúrguer da casa | 286 | R$ 11,20 | 28,7% |
| Salada Caesar | 198 | R$ 8,10 | 23,8% |

**Preço dos insumos (3 maiores aumentos)**

| Insumo | Antes | Agora | Variação | Diferença paga |
|---|---|---|---|---|
| Filé mignon | R$ 62,00/kg | R$ 67,00/kg | +8,1% | R$ 420,00 (84 kg) |
| Muçarela | R$ 34,50/kg | R$ 38,00/kg | +10,1% | R$ 210,00 (60 kg) |
| Tomate | R$ 6,20/kg | R$ 8,10/kg | +30,6% | R$ 180,50 (95 kg) |

**Fornecedores**

| Fornecedor | Comprado | % | Pago acima do menor preço |
|---|---|---|---|
| Boi Bom | R$ 17.200 | 39,6% | Sem comparação |
| Distribuidora Norte | R$ 7.600 | 17,5% | R$ 0 |
| Hortifrúti Serra | R$ 6.800 | 15,7% | Sem comparação |
| Laticínios Vale | R$ 5.100 | 11,8% | R$ 120 (muçarela: R$ 39,00/kg × R$ 36,00/kg da Distribuidora Norte, 40 kg) |
| Outros | R$ 4.800 | 11,1% | Sem comparação |
| Sem fornecedor | R$ 1.900 | 4,4% | — |

**Resultado por ciclo**

| Contagem final | Ciclo | Estoque contado | CMV | CMV % | Gasto acima do previsto (% do CMV) |
|---|---|---|---|---|---|
| CT-0021 · 03/12 | 09/11 a 03/12 | R$ 20.500 | R$ 27.200 | 32,2% | 10,7% |
| CT-0018 · 09/11 | 26/10 a 09/11 | R$ 19.600 | R$ 15.900 | 31,7% | 8,2% |

## 11. Glossário

| Termo | Significado |
|-------|-------------|
| **Contagem completa** | Contagem de todos os insumos dos grupos que contam no CMV |
| **Ciclo** | Intervalo entre duas contagens completas seguidas |
| **CMV do período** | Custo do que saiu do estoque, medido pelas contagens. Nos documentos internos, também "CMV real" |
| **CMV %** | CMV do período dividido pelas vendas dos mesmos dias |
| **Previsto pelas fichas** | Custo que as fichas técnicas previam para o que foi vendido |
| **Gasto acima do previsto** | CMV do período menos o previsto pelas fichas |
