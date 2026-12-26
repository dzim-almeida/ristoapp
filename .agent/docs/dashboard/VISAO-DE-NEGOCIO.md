# Dashboard — Visão de negócio

_2026-12-26 · Status: dados, filtro, nomes e organização da tela decididos com o usuário; design em andamento; relatório adiado. Não é acordo nem spec._

O que o módulo entrega, em detalhe: [`ESPECIFICACAO-DO-MODULO.md`](./ESPECIFICACAO-DO-MODULO.md). Este documento guarda os motivos.

## 1. Em resumo

O Dashboard ocupa o **Painel** (`/painel`), hoje provisório, e responde a duas perguntas:

1. **Como fui no período?** CMV, faturamento, compras e estoque contado.
2. **Onde está o problema?** Pratos, insumos, perdas, preços e fornecedores que explicam o resultado.

**Todo dado tem referência de período.** Avisos do momento atual ficaram para depois ou saíram (§6).

O maior obstáculo é que o CMV real só existe **entre duas contagens completas**, e elas não coincidem com a virada do mês. Por isso o período do Dashboard é sempre feito de **ciclos** (de uma contagem completa até a próxima). O mês é um rótulo que agrupa ciclos.

## 2. Período e filtro

Um filtro só vale para a tela inteira. Não há filtro por grupo de insumo, porque vendas e pratos não se dividem por grupo.

| Forma de escolher | Opções | O que mostra |
|-------------------|--------|--------------|
| **Por ciclo** | Último ciclo (abre aqui) · Últimos 3 ciclos · Personalizado, da contagem X até a Y | Todos os dados |
| **Por mês** | Um mês · Últimos 3 meses · Ano | Todos os dados, somando os ciclos do grupo |
| **Ciclo em aberto** | Da última contagem completa até hoje | Sem CMV do período, CMV % e gasto acima do previsto |

Sem nenhum ciclo completo, a tela abre em "Ciclo em aberto".

### 2.1. Regras dos ciclos

- **Só ciclos completos entram.** Um ciclo incompleto (insumo sem medição) fica fora de **todos** os dados, com aviso.
- Uma contagem incompleta tira **dois** ciclos: o que termina nela e o que começa nela. A contagem tardia recupera os dois, enquanto nenhuma outra contagem completa tiver começado depois.
- Contagens parciais não fecham ciclo e não aparecem no filtro.
- Compras, vendas, perdas e preços usam as mesmas datas dos ciclos. Assim, estoque inicial + compras − estoque final explica o CMV.
- Um lançamento de vendas que cruza o início ou o fim do período conta, nas vendas, onde termina. O CMV % e o gasto acima do previsto ficam vazios, porque não dá para separar os dias.

### 2.2. Agrupar ciclos em meses

**Cada ciclo entra inteiro no mês em que tem mais dias.** No empate, vale o mês em que termina. Os dias contam do seguinte à contagem inicial até o da final.

| Ciclo | Dias em cada mês | Mês |
|-------|------------------|-----|
| 26/10 a 09/11 | 5 em outubro, 9 em novembro | Novembro |
| 09/11 a 03/12 | 21 em novembro, 3 em dezembro | Novembro |

- Percentuais são recalculados sobre os totais do grupo, nunca a média dos ciclos.
- O estoque não é somado: vale a última contagem do grupo.
- Os dias após a última contagem completa ficam em "Ciclo em aberto" até o ciclo fechar.
- Mês sem ciclo aparece como "sem ciclo completo", sem valores.
- As datas reais ficam sempre visíveis. O total de compras do mês pode diferir do módulo Compras.

### 2.3. Aumento ou baixa

Só aparece no que é essencial e comparável entre períodos de durações diferentes.

| Dado | Motivo |
|------|--------|
| CMV % | Subir é ruim, e não depende da duração |
| Gasto acima do previsto, em % do CMV | Mostra se o controle melhorou |
| Estoque contado, sem indicar bom ou ruim | É a oscilação que o usuário quer acompanhar |
| Preço dos insumos | A variação é o próprio dado |

Mês compara com o mês anterior; ciclos comparam com a mesma quantidade de ciclos anteriores. "Ciclo em aberto" só mostra variação de preços. CMV em R$, vendas, compras, perdas, pratos e fornecedores não mostram variação.

## 3. Dados

### 3.1. Números principais

| Dado | Cálculo |
|------|---------|
| **CMV do período (R$)** | Soma dos ciclos, com a quantidade de contagens |
| **CMV %** | CMV ÷ vendas dos mesmos dias |
| **Gasto acima do previsto (R$)** | CMV real − CMV teórico |
| **Estoque contado (R$)** | Foto da última contagem completa do período, com a data |
| **Vendas (R$)** | Vendas lançadas, com os dias cobertos |
| **Compras recebidas (R$)** | Entradas recebidas |

### 3.2. Detalhamentos

| Bloco | O que mostra |
|-------|--------------|
| **Grupos e insumos** | Estoque, compras e CMV real na mesma tabela |
| **Previsto e gasto** | Previsto pelas fichas + perdas registradas, por causa + não explicado = CMV real |
| **Pratos** | Custo pela ficha, em R$, e CMV % do prato |
| **Preço dos insumos** | Insumos que mais subiram, com a diferença paga em R$ |
| **Fornecedores** | Quanto cada um vendeu e quanto cobrou a mais pelo mesmo insumo |
| **Resultado por ciclo** | Contagem final, datas do ciclo, estoque contado, CMV, CMV % e gasto acima do previsto em % do CMV. O clique abre o detalhe do ciclo na Contagem |

A lista de contagens e o agrupamento por mês atendem à evolução pedida pelo piloto.

### 3.3. Regras dos dados

- **Mesmos grupos em todas as contas:** os totais usam só os grupos que contam no CMV. Os demais aparecem à parte, como "fora do CMV".
- **Rankings em R$**, com o % ao lado.
- **Prato só tem o custo da ficha.** A contagem mostra quanto filé saiu, não em qual prato. Por isso o nome é "Custo pela ficha", e não "CMV por prato".
- **Preço:** média paga por insumo contra o período anterior. Sem compra nele, vale a última compra antes dele, com a data.
- **Fornecedor mais caro:** compara só compras feitas do mesmo insumo. Se o outro fornecedor não vendeu no período, vale a última compra dele, com a data. Entrada sem fornecedor fica fora da comparação.
- **Não explicado** não é desvio: inclui porção maior, erro de ficha e erro de contagem.
- **Perda** lançada em Movimentações tem motivo em texto livre e aparece como "Sem causa informada". Vencimento não é uma causa separada no sistema.

## 4. Mensagens e falta de dado

> **Dados de 09/11 a 03/12**
> O CMV só pode ser calculado entre duas contagens completas. Por isso, o período segue as datas das contagens, e não o mês.

> **Novembro · 2 ciclos completos**
> Dados de 26/10 a 03/12. Cada ciclo entra no mês em que tem mais dias.

> **Dados desde 03/12**
> Este ciclo ainda não fechou. Compras, vendas e perdas são parciais, e o CMV aparece depois da próxima contagem completa.

| Situação | O que aparece |
|----------|---------------|
| Contagem incompleta | "Dois ciclos ficaram fora dos dados, de 09/11 a 30/11: 3 insumos não foram contados em 16/11." |
| Só uma contagem completa | "Esta é a sua primeira contagem completa. O CMV começa a ser calculado na próxima." |
| Vendas não cobrem o período | CMV em R$ aparece. "Faltam vendas de 4 dias. O CMV % e o gasto acima do previsto aparecem quando todas forem lançadas." |
| Sem período anterior | Valor sem variação |

## 5. O que precisa ser criado

| Item | Motivo | Complexidade |
|------|--------|--------------|
| **Custo do prato em cada lançamento de vendas** | Hoje a venda guarda o custo teórico por insumo, não por prato. É o mais urgente: só vale daqui para frente. Lançamentos antigos aparecem como "estimado", com o custo atual da ficha | Média |
| **Foto do valor em estoque por grupo**, a cada contagem completa validada | O histórico recalcula valores antigos, mas só conhece o grupo atual do insumo. Contagem tardia e estorno atualizam a foto. As contagens antigas são preenchidas uma vez, pelo histórico | Média |
| **Religar a comparação com vendas** | Base do CMV % e do gasto acima do previsto. Revê a decisão 147 da Contagem | Média a alta |
| **Agrupamento dos ciclos por mês** | Regra de leitura, sem tabela | Baixa |

O resto é consulta sobre dados já gravados.

**Conferir ao detalhar:** o CMV por insumo não pode contar duas vezes o que virou preparo; o custo do prato precisa separar a parte dos grupos fora do CMV; as vendas do ciclo vão do dia seguinte à contagem inicial até o dia da final, o que desloca um dia se a contagem for feita de manhã.

## 6. Fora do escopo

| Item | Situação |
|------|----------|
| Insumos que vão faltar · lotes vencidos ou a vencer | Para depois |
| Compras aguardando recebimento · contagem atrasada ou aguardando validação | Não entra |
| Valor em estoque de hoje | Continua no módulo Estoque |
| Lucro, ticket médio, horário de pico e vendas por mesa | O sistema não tem os dados |

Os avisos atuais eram um pedido do piloto: **avisar a equipe** de que não entram na primeira versão.

## 7. Decisões tomadas

| # | Decisão | Alternativa descartada |
|---|---------|------------------------|
| 1 | Todo dado tem referência de período | Zona "Agora" separada |
| 2 | O período é feito de ciclos | Datas do mês: compras não explicariam o CMV |
| 3 | O ciclo entra no mês em que tem mais dias | Mês em que termina: três dias de atraso jogariam novembro em dezembro. Dividir por dias: é estimativa |
| 4 | Só ciclos completos entram | Tirar só do CMV: os dados cobririam dias diferentes |
| 5 | CMV calculado na leitura; só o estoque ganha tabela | Gravar cada ciclo: ele ainda muda com contagem tardia e estorno |
| 6 | Foto do estoque por contagem | Foto diária: exige agendador e é menos confiável |
| 7 | Gasto acima do previsto = CMV real − teórico | — |
| 8 | Variação só em quatro dados | Em todos |
| 9 | Só o admin acessa, na primeira versão. O estoquista abre em Estoque, e o cozinheiro, em Produções | Estoquista com uma parte dos dados |
| 10 | Uma página, com seções por pergunta do dono (§10) | Seções por módulo do sistema, como na versão do Figma de 07/12 |
| 11 | Quem nunca lançou vendas não vê os blocos que dependem delas | Blocos vazios ou convite para lançar vendas |

## 8. Em aberto

1. **Design.** Três alternativas em produção, a partir da organização aprovada (§10).
2. **Reaproveitar a `feat/dashboard`.** A branch remota tem um Painel implementado (Dashboard 01 a 15) sobre outro escopo e fora da `develop`. Avaliar antes de escrever as specs; ela também usa a pasta `.agent/docs/dashboard/`.
3. **Dia fechado.** Hoje, dia sem lançamento conta como dia sem venda e deixa o CMV % vazio. Resolver antes do desenvolvimento.
4. **Relatório.** Adiado pelo usuário para depois do Dashboard.

**A confirmar com o piloto:**

1. Com que frequência faz contagem completa, e em que horário?
2. Lança vendas sem deixar dias de fora?
3. Aceita "novembro" com datas aproximadas, como 26/10 a 03/12?
4. Trabalha com uma meta de CMV? Qual?

## 9. Como saber que deu certo

- O gestor diz o CMV do período e o principal problema em até 1 minuto.
- Até 2 cliques do Painel à causa de um número.
- As contagens completas e os lançamentos de vendas ficam em dia, porque o Painel depende deles.

## 10. Organização da tela

Aprovada pelo usuário em 2026-12-26. Uma página, com um filtro no cabeçalho e cada número principal uma vez só.

| Ordem | Seção | Blocos |
|-------|-------|--------|
| 1 | Cabeçalho | Período, datas reais e quantidade de ciclos |
| 2 | Números principais | CMV % com o CMV em R$ · Gasto acima do previsto · Estoque contado · Vendas |
| 3 | Onde foi gasto | Previsto e gasto · Perdas por causa |
| 4 | O que pesou | Grupos e insumos · Pratos |
| 5 | Por que encareceu | Preço dos insumos · Fornecedores, com o total de compras recebidas |
| 6 | Como evoluiu | Resultado por ciclo: gráfico e tabela |

- Cada lista mostra os 5 maiores. "Ver todos" abre uma página de detalhe, no mesmo modelo para Grupos e insumos, Pratos, Preço dos insumos e Fornecedores.
- Um ciclo abre o detalhe do ciclo, que já existe na Contagem.
- Os nomes na tela estão na especificação, §3.1.

O wireframe [`previews/painel.html`](./previews/painel.html) segue o escopo antigo e **não é referência**.

## 11. Fontes no código

Conferido em 2026-12-26, só por leitura do código.

| Fato | Onde |
|------|------|
| Ciclos, ciclo incompleto e contagem incompleta tirando dois ciclos | `backend/src/modules/stock_count/services/cmv.py` (`build_cycles`, `Cycle.closed`) |
| Contagem tardia e registro do fechamento | `backend/src/modules/stock_count/services/closings.py` |
| Comparação com vendas desligada | `backend/src/modules/stock_count/constants.py` (`SALES_COMPARISON_ENABLED`) |
| Consumo teórico por insumo gravado na venda | `backend/src/modules/sales/database/model.py` (`SalePostingLine`) |
| Venda sem custo por prato | `backend/src/modules/sales/database/model.py` (`SalePostingProduct`) |
| Preço pago, fornecedor e data do fato | `backend/src/modules/inventory/database/model.py` (`StockMovement`) |
| Preço do fornecedor sem histórico | `backend/src/modules/inventory/database/supplier_model.py` (`SupplierItem`) |
| Decisões 146 e 147 | [ADR-003 da Contagem](../stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) |
