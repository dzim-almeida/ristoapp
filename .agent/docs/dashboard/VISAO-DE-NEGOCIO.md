# Dashboard — Visão de negócio

_2026-12-26 · Status: dados e filtro decididos com o usuário; tela em aberto; relatório adiado. Não é acordo nem spec._

O que o módulo entrega, em detalhe: [`ESPECIFICACAO-DO-MODULO.md`](./ESPECIFICACAO-DO-MODULO.md). Este documento guarda os motivos.

## 1. Em resumo

O Dashboard ocupa o **Painel** (`/painel`), hoje provisório, e responde a duas perguntas:

1. **Como fui no período?** CMV, faturamento, compras e valor em estoque.
2. **Onde está o problema?** Pratos, insumos, perdas, preços e fornecedores que explicam o resultado.

**Todo dado tem referência de período.** Avisos do momento atual ficaram para depois ou saíram (§6).

O maior obstáculo é que o CMV real só existe **entre duas contagens completas**, e elas não coincidem com a virada do mês. Por isso o período do Dashboard é sempre feito de **ciclos** (de uma contagem completa até a próxima). O mês é um rótulo que agrupa ciclos.

## 2. Período e filtro

Um filtro só vale para a tela inteira. Não há filtro por grupo de insumo, porque faturamento e pratos não se dividem por grupo.

| Forma de escolher | Opções | O que mostra |
|-------------------|--------|--------------|
| **Por ciclo** | Último ciclo (abre aqui) · Últimos 3 ciclos · Personalizado, da contagem X até a Y | Todos os dados |
| **Por mês** | Um mês · Últimos 3 meses · Ano | Todos os dados, somando os ciclos do grupo |
| **Em andamento** | Da última contagem completa até hoje | Sem CMV real, CMV % e valor mal aproveitado |

Sem nenhum ciclo completo, a tela abre em "Em andamento".

### 2.1. Regras dos ciclos

- **Só ciclos completos entram.** Um ciclo incompleto (insumo sem medição) fica fora de **todos** os dados, com aviso.
- Uma contagem incompleta tira **dois** ciclos: o que termina nela e o que começa nela. A contagem tardia recupera os dois, enquanto nenhuma outra contagem completa tiver começado depois.
- Contagens parciais não fecham ciclo e não aparecem no filtro.
- Compras, vendas, perdas e preços usam as mesmas datas dos ciclos. Assim, estoque inicial + compras − estoque final explica o CMV.
- Um lançamento de vendas que cruza o início ou o fim do período conta, no faturamento, onde termina. O CMV % e o valor mal aproveitado ficam vazios, porque não dá para separar os dias.

### 2.2. Agrupar ciclos em meses

**Cada ciclo entra inteiro no mês em que tem mais dias.** No empate, vale o mês em que termina. Os dias contam do seguinte à contagem inicial até o da final.

| Ciclo | Dias em cada mês | Mês |
|-------|------------------|-----|
| 26/10 a 09/11 | 5 em outubro, 9 em novembro | Novembro |
| 09/11 a 03/12 | 21 em novembro, 3 em dezembro | Novembro |

- Percentuais são recalculados sobre os totais do grupo, nunca a média dos ciclos.
- O estoque não é somado: vale a última contagem do grupo.
- Os dias após a última contagem completa ficam em "Em andamento" até o ciclo fechar.
- Mês sem ciclo aparece como "sem ciclo completo", sem valores.
- As datas reais ficam sempre visíveis. O total de compras do mês pode diferir do módulo Compras.

### 2.3. Aumento ou baixa

Só aparece no que é essencial e comparável entre períodos de durações diferentes.

| Dado | Motivo |
|------|--------|
| CMV % | Subir é ruim, e não depende da duração |
| Valor mal aproveitado, em % do CMV | Mostra se o controle melhorou |
| Valor em estoque, sem indicar bom ou ruim | É a oscilação que o usuário quer acompanhar |
| Preços dos insumos | A variação é o próprio dado |

Mês compara com o mês anterior; ciclos comparam com a mesma quantidade de ciclos anteriores. "Em andamento" só mostra variação de preços. CMV em R$, faturamento, compras, perdas, pratos e fornecedores não mostram variação.

## 3. Dados

### 3.1. Números principais

| Dado | Cálculo |
|------|---------|
| **CMV total (R$)** | Soma dos ciclos, com a quantidade de contagens |
| **CMV %** | CMV ÷ vendas dos mesmos dias |
| **Valor mal aproveitado (R$)** | CMV real − CMV teórico |
| **Valor em estoque (R$)** | Foto da última contagem completa do período, com a data |
| **Faturamento (R$)** | Vendas lançadas, com os dias cobertos |
| **Compras (R$)** | Entradas recebidas |

### 3.2. Detalhamentos

| Bloco | O que mostra |
|-------|--------------|
| **Grupos e insumos** | Estoque, compras e CMV real na mesma tabela |
| **Origem do CMV** | Custo teórico dos pratos + perda registrada, por causa + diferença sem explicação = CMV real |
| **Pratos** | Custo teórico em R$ e em % da venda |
| **Preços** | Insumos que mais subiram, com o impacto em R$ |
| **Fornecedores** | Quanto cada um vendeu e quanto cobrou a mais pelo mesmo insumo |
| **Contagens do período** | Contagem final, datas do ciclo, estoque contado, CMV, CMV % e valor mal aproveitado em % do CMV. O clique abre o detalhe do ciclo na Contagem |

A lista de contagens e o agrupamento por mês atendem à evolução pedida pelo piloto.

### 3.3. Regras dos dados

- **Mesmos grupos em todas as contas:** os totais usam só os grupos que contam no CMV. Os demais aparecem à parte, como "fora do CMV".
- **Rankings em R$**, com o % ao lado.
- **Prato só tem custo teórico.** A contagem mostra quanto filé saiu, não em qual prato. Por isso o nome é "Custo teórico dos pratos", e não "CMV por prato".
- **Preço:** média paga por insumo contra o período anterior. Sem compra nele, vale a última compra antes dele, com a data.
- **Fornecedor mais caro:** compara só compras feitas do mesmo insumo. Se o outro fornecedor não vendeu no período, vale a última compra dele, com a data. Entrada sem fornecedor fica fora da comparação.
- **Diferença sem explicação** não é desvio: inclui porção maior, erro de ficha e erro de contagem.
- **Perda** lançada em Movimentações tem motivo em texto livre e aparece como "Sem causa". Vencimento não é uma causa separada no sistema.

## 4. Mensagens e falta de dado

> **Dados de 09/11 a 03/12**
> O CMV real só pode ser calculado entre duas contagens completas. Por isso, o período segue as datas das contagens, e não o mês.

> **Novembro · 2 ciclos completos**
> Dados de 26/10 a 03/12. Cada ciclo entra no mês em que tem mais dias.

> **Dados desde 03/12**
> Este ciclo ainda não fechou. Compras, vendas e perdas são parciais, e o CMV aparece depois da próxima contagem completa.

| Situação | O que aparece |
|----------|---------------|
| Contagem incompleta | "Dois ciclos ficaram fora dos dados, de 09/11 a 30/11: 3 insumos não foram contados em 16/11." |
| Só uma contagem completa | "Esta é a sua primeira contagem completa. O CMV começa a ser calculado na próxima." |
| Vendas não cobrem o período | CMV em R$ aparece. "Faltam vendas de 4 dias. O CMV % e o valor mal aproveitado aparecem quando todas forem lançadas." |
| Sem período anterior | Valor sem variação |

## 5. O que precisa ser criado

| Item | Motivo | Complexidade |
|------|--------|--------------|
| **Custo do prato em cada lançamento de vendas** | Hoje a venda guarda o custo teórico por insumo, não por prato. É o mais urgente: só vale daqui para frente. Lançamentos antigos aparecem como "estimado", com o custo atual da ficha | Média |
| **Foto do valor em estoque por grupo**, a cada contagem completa validada | O histórico recalcula valores antigos, mas só conhece o grupo atual do insumo. Contagem tardia e estorno atualizam a foto. As contagens antigas são preenchidas uma vez, pelo histórico | Média |
| **Religar a comparação com vendas** | Base do CMV % e do valor mal aproveitado. Revê a decisão 147 da Contagem | Média a alta |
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
| 7 | Valor mal aproveitado = CMV real − teórico | — |
| 8 | Variação só em quatro dados | Em todos |
| 9 | Só o admin acessa, na primeira versão | Estoquista com uma parte dos dados |

## 8. Em aberto

1. **Tela.** Próximo passo: o design, a partir da [especificação do módulo](./ESPECIFICACAO-DO-MODULO.md) (§10).
2. **Primeira tela dos outros papéis.** Só o admin vê o Dashboard (decisão 9). Proposta: o estoquista abre em Estoque, e o cozinheiro, em Produções.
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

## 10. Tela (em stand-by)

O usuário não aprovou a organização da primeira versão. O wireframe [`previews/painel.html`](./previews/painel.html) e os elementos gráficos propostos seguem o escopo antigo (zona "Agora", avisos e filtro por mês) e **não são referência**. O texto daquela proposta está no commit `adb3d13c`.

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
