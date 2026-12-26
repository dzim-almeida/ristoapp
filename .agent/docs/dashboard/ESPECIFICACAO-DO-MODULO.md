# Dashboard — Especificação do módulo

_2026-12-26 · O que o módulo entrega ao cliente. É a base para o design. Não trata de layout, e relatórios ficam para depois._

Motivos e alternativas de cada decisão: [`VISAO-DE-NEGOCIO.md`](./VISAO-DE-NEGOCIO.md).

## 1. O que é

O Dashboard mostra ao dono como o restaurante foi em um período e onde ele perdeu dinheiro. Todo dado tem uma referência de período.

| Pergunta do cliente | Onde está a resposta |
|---------------------|----------------------|
| Quanto gastei com insumos, e isso foi bom ou ruim? | CMV do período e CMV % (§3) |
| Quanto gastei além do que deveria? | Gasto acima do previsto (§3) e Previsto e gasto (§4.2) |
| Quanto tenho parado em estoque, e em quais grupos? | Estoque contado (§3) e Grupos e insumos (§4.1) |
| Quais grupos e insumos pesam mais? | Grupos e insumos (§4.1) |
| Quais pratos custam mais? | Pratos (§4.3) |
| O que ficou mais caro? | Preço dos insumos (§4.4) |
| De quem mais compro, e quem cobra mais caro? | Fornecedores (§4.5) |
| Estou melhorando ou piorando? | Variação (§2.3) e Resultado por ciclo (§4.6) |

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
4. Sem nenhum ciclo completo, o Dashboard abre em "Ciclo em aberto".
5. Ao somar ciclos, os percentuais são recalculados sobre os totais, e o estoque é o da última contagem.

### 2.3. Variação

Só quatro dados mostram aumento ou baixa: **CMV %**, **gasto acima do previsto** (em % do CMV), **estoque contado** e **preço dos insumos**.

- Mês compara com o mês anterior. Ciclos comparam com a mesma quantidade de ciclos anteriores.
- Percentual varia em pontos: de 30,8% para 32,0% é +1,2 ponto
- Subir é ruim no CMV %, no gasto acima do previsto e nos preços. No estoque, a variação é neutra.
- "Ciclo em aberto" só mostra variação de preços.

## 3. Números principais

### 3.1. Nomes na tela

Os nomes usam o vocabulário do restaurante e, quando o app já tem um termo, repetem o do app. O texto de apoio explica o número sem precisar de ajuda.

| Nome na tela | Texto de apoio | Nome anterior |
|--------------|----------------|---------------|
| **CMV do período** | Custo dos insumos que saíram do estoque | CMV total |
| **CMV %** | R$ 32 em insumos a cada R$ 100 vendidos | Mantido: é o termo das fichas |
| **Gasto acima do previsto** | A mais do que as fichas técnicas previam | Valor mal aproveitado |
| **Estoque contado** | Na contagem de 03/12 | Valor em estoque |
| **Vendas** | 38 de 38 dias lançados | Faturamento |
| **Compras recebidas** | Insumos que entraram no período | Compras |
| **Previsto e gasto** | O que as fichas previam e o que foi gasto | Origem do CMV |
| **Previsto pelas fichas** · **Perdas registradas** · **Não explicado** | As três partes do CMV do período | Custo teórico · Perda registrada · Diferença sem explicação |
| **Custo pela ficha** · **CMV % do prato** | Nos pratos | Custo teórico · % da venda |
| **Preço dos insumos** · **Diferença paga** | R$ 420,00 a mais do que no preço anterior | Preços · Impacto |
| **Pago acima do menor preço** | Pelo mesmo insumo, comparado com outro fornecedor | Pago a mais |
| **Resultado por ciclo** | Cada linha vai de uma contagem completa à outra | Contagens do período |
| **Ciclo em aberto** | Desde a última contagem completa | Em andamento |

Não usar na tela: "teórico", "mal aproveitado", "desvio", "p.p." e "impacto". Variação de percentual é escrita em pontos: "+1,2 ponto".

### 3.2. O que cada número mostra

| Dado | O que mostra | Como é calculado | Informação junto do número | Leva a |
|------|--------------|------------------|----------------------------|--------|
| **CMV do período** | Custo dos insumos que saíram do estoque, em R$ | Estoque inicial + compras − estoque final | Quantidade de ciclos | CMV por período, na Contagem |
| **CMV %** | Quanto das vendas foi gasto com insumos | CMV do período ÷ vendas dos mesmos dias | Variação | CMV por período, na Contagem |
| **Gasto acima do previsto** | Quanto se gastou além do que as fichas técnicas previam para o que foi vendido, em R$. Se for negativo, o nome vira **Gasto abaixo do previsto** | CMV do período − previsto pelas fichas | % do CMV e variação | Previsto e gasto |
| **Estoque contado** | Valor dos insumos na contagem, em R$ | Última contagem completa do período | Data da contagem e variação | Grupos e insumos |
| **Vendas** | Total vendido, em R$ | Soma dos lançamentos de vendas | Dias cobertos | Vendas |
| **Compras recebidas** | Insumos que entraram, em R$ | Soma das entradas | — | Compras |

Os totais de CMV, estoque e compras usam só os grupos que contam no CMV.

## 4. Análises

Todo ranking é ordenado por R$, com o percentual ao lado.

### 4.1. Grupos e insumos

**Responde:** quais grupos e insumos têm maior CMV e mais dinheiro em estoque.

| Informação | Detalhe |
|------------|---------|
| Por grupo | Estoque inicial, compras, estoque final, CMV em R$ e % do CMV do período |
| Por insumo, ao abrir o grupo | Os mesmos dados |
| Grupos fora do CMV | À parte, só com as compras. O estoque aparece se tiver sido contado |

- Quando houver ajuste de custo no período, ele aparece na conta do grupo.
- Insumo com CMV negativo (contou mais do que deveria haver) aparece com aviso.
- O insumo que virou preparo na cozinha não conta duas vezes.

### 4.2. Previsto e gasto

**Responde:** quanto as fichas previam gastar, quanto se gastou e de onde vem a diferença.

**Previsto pelas fichas + perdas registradas + não explicado = CMV do período**

| Parte | O que é |
|-------|---------|
| **Previsto pelas fichas** | O que as fichas técnicas previam gastar para o que foi vendido |
| **Perdas registradas** | Por causa: Estragou · Queda ou quebra · Contaminação · Erro de preparo · Outro · Sem causa informada |
| **Não explicado** | O restante: porção maior, ficha desatualizada, erro de contagem ou saída não registrada |

- As duas últimas partes somam o gasto acima do previsto.
- O "não explicado" nunca é chamado de desvio ou furto.
- "Sem causa informada" reúne as perdas lançadas em Movimentações, que têm motivo em texto livre.
- O "não explicado" pode ser negativo, quando saiu menos do que as fichas previam. Nesse caso, o texto sugere revisar as fichas e a contagem.

### 4.3. Pratos

**Responde:** quais itens do cardápio concentram o custo e quais têm custo alto para o preço.

| Informação | Detalhe |
|------------|---------|
| Quantidade vendida | No período |
| Custo pela ficha | Em R$, custo do prato × quantidade |
| CMV % do prato | Custo ÷ valor vendido, com os selos que as fichas já usam: Lucrativo (até 28%), Equilibrado (28% a 35%) e Alerta (acima de 35%) |

- O nome é "custo pela ficha", porque a contagem não mostra em qual prato o insumo foi usado.
- Vendas anteriores à gravação do custo do prato aparecem como "estimado", com o custo atual da ficha.
- Prato sem preço próprio, como o de rodízio, fica com o % vazio.
- Itens de revenda, como bebidas, também entram.
- **Leva a:** ficha técnica do prato ou insumo de revenda.

### 4.4. Preço dos insumos

**Responde:** quais insumos ficaram mais caros e quanto isso custou.

| Informação | Detalhe |
|------------|---------|
| Preço médio pago | No período e no período anterior |
| Variação | Em % |
| Diferença paga | Em R$: diferença de preço × quantidade comprada. "R$ 420,00 a mais" ou "a menos" |

- Mostra aumentos e baixas, com os maiores aumentos primeiro.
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
- Não mostra setas de variação: a sequência já indica a evolução.
- **Leva a:** detalhe do ciclo, na Contagem.

## 5. Quando falta dado

O número afetado fica vazio e diz o motivo. Os demais continuam.

| Situação | Efeito |
|----------|--------|
| Há dias sem venda lançada | Sem CMV % e gasto acima do previsto |
| Um lançamento de vendas cruza o início ou o fim do período | Sem CMV % e gasto acima do previsto. As vendas contam no período em que o lançamento termina |
| Vendas lançadas sem valor em R$ | Sem CMV %; o gasto acima do previsto continua |
| Produto vendido marcado como "Ignorar", ou ficha com insumo sem custo | O gasto acima do previsto aparece, com aviso de que pode estar maior que o real |
| O restaurante nunca lançou vendas | Os dados que dependem de vendas não aparecem: CMV %, gasto acima do previsto, vendas, previsto e gasto, e pratos. As perdas registradas continuam |
| Nenhuma contagem completa | Sem estoque contado |
| Sem período anterior | Valor sem variação |

Se só um dos ciclos do período tiver vendas incompletas, o total fica vazio, mas a lista de contagens (§4.6) mostra os percentuais dos outros ciclos.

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
| Lançar vendas de todos os dias, sem cruzar a data da contagem | Não há CMV % nem gasto acima do previsto |
| Manter as fichas técnicas atualizadas | O previsto pelas fichas fica errado |
| Informar o fornecedor na entrada | A compra aparece em "Sem fornecedor" |
| Registrar as perdas com causa | A perda vira "Sem causa informada" ou não explicado |

**Ponto a resolver antes do desenvolvimento:** hoje, um dia em que o restaurante não abre e não tem lançamento conta como dia sem venda. É preciso uma forma de tratar o dia fechado, ou o CMV % ficará vazio com frequência.

## 10. Exemplo completo

Dados fictícios, com contas que fecham. Servem de conteúdo para o design.

**Novembro · 2 ciclos completos · 26/10 a 03/12** (comparado com outubro)

| CMV do período | CMV % | Gasto acima do previsto | Estoque contado | Vendas | Compras recebidas |
|---|---|---|---|---|---|
| R$ 43.100 | 32,0% (+1,2 ponto) | R$ 4.200 · 9,7% do CMV (+1,3 ponto) | R$ 20.500 em 03/12 (+1,5%) | R$ 134.700 · 38 de 38 dias | R$ 43.400 |

**Grupos**

| Grupo | Estoque inicial | Compras | Estoque final | CMV | % do CMV |
|---|---|---|---|---|---|
| Carnes | R$ 8.200 | R$ 19.400 | R$ 7.900 | R$ 19.700 | 45,7% |
| Bebidas | R$ 4.100 | R$ 7.600 | R$ 4.500 | R$ 7.200 | 16,7% |
| Hortifrúti | R$ 1.900 | R$ 6.800 | R$ 2.100 | R$ 6.600 | 15,3% |
| Laticínios | R$ 2.600 | R$ 5.900 | R$ 2.400 | R$ 6.100 | 14,2% |
| Secos | R$ 3.400 | R$ 3.700 | R$ 3.600 | R$ 3.500 | 8,1% |
| **Total** | **R$ 20.200** | **R$ 43.400** | **R$ 20.500** | **R$ 43.100** | **100%** |
| Limpeza (fora do CMV) | Não contado | R$ 2.300 | Não contado | — | — |

**Previsto e gasto**

| Parte | Valor |
|---|---|
| Previsto pelas fichas | R$ 38.900 |
| Perdas registradas | R$ 1.500 (Estragou 520 · Erro de preparo 340 · Sem causa informada 220 · Queda ou quebra 210 · Outro 130 · Contaminação 80) |
| Não explicado | R$ 2.700 |
| **CMV do período** | **R$ 43.100** |

**Pratos (5 maiores)**

| Prato | Vendidos | Custo pela ficha | CMV % do prato |
|---|---|---|---|
| Filé à parmegiana | 312 | R$ 6.708,00 | 34,7% |
| Picanha na chapa | 148 | R$ 5.624,00 | 38,8% |
| Risoto de camarão | 121 | R$ 3.315,40 | 34,7% |
| Hambúrguer da casa | 286 | R$ 3.203,20 | 28,7% |
| Salada Caesar | 198 | R$ 1.603,80 | 23,8% |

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
