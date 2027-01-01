# Dashboard — Visão de negócio

_2026-12-26 · Status: dados, filtro, nomes e organização da tela decididos com o usuário; design em andamento; relatório adiado. Não é acordo nem spec._

> **Revisão (2026-12-31):** corrigidos os trechos que a `develop` e o código mudaram (§2.1, §3.1 e §5). Na §7, o usuário mudou a decisão 20 e tomou as 23 a 25.

O que o módulo entrega, em detalhe: [`ESPECIFICACAO-DO-MODULO.md`](./ESPECIFICACAO-DO-MODULO.md). Este documento guarda os motivos.

## 1. Em resumo

O Dashboard ocupa o **Painel** (`/painel`) e responde a duas perguntas:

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
- Compras, perdas e preços usam as mesmas datas dos ciclos; as vendas, os dias confirmados em cada contagem completa ([ADR-003 de vendas](../sales/adr/ADR-003-DIA-DE-VENDAS-DO-FECHAMENTO.md)). Assim, estoque inicial + compras − estoque final explica o CMV.
- Um lançamento de vendas que cruza o começo ou o fim dos dias de um ciclo não conta em nenhum dos dois. O CMV % e o gasto acima do previsto ficam vazios, porque não dá para separar os dias.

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

### 2.3. Comparação entre períodos

Só em **Resultado por ciclo**, quando houver período anterior, e em **Preço dos insumos**, em que a mudança é o próprio dado (decisão 14).

Mês compara com o mês anterior; ciclos comparam com a mesma quantidade de ciclos anteriores. "Ciclo em aberto" só compara preços.

## 3. Dados

Os números do topo, os blocos e os cálculos estão na [especificação, §3 e §4](./ESPECIFICACAO-DO-MODULO.md#3-números-principais). A lista de contagens e o agrupamento por mês atendem à evolução pedida pelo piloto.

### 3.1. Regras dos dados

- **Mesmos grupos em todas as contas:** os totais usam só os grupos que contam no CMV. Os demais aparecem à parte, como "fora do CMV".
- **Rankings em R$**, com o % ao lado.
- **Prato só tem o custo da ficha.** A contagem mostra quanto filé saiu, não em qual prato. Por isso o CMV % do prato vem da ficha, e não da contagem.
- **Preço:** média paga por insumo contra o período anterior. Sem compra nele, vale a última compra antes dele, com a data.
- **Fornecedor mais caro:** compara só compras feitas do mesmo insumo. Se o outro fornecedor não vendeu no período, vale a última compra dele, com a data. Entrada sem fornecedor fica fora da comparação.
- **Não explicado** não é desvio: inclui porção maior, erro de ficha e erro de contagem.
- **Perda** lançada em Movimentações tem motivo em texto livre e aparece como "Sem causa informada". O vencimento é gravado como causa ("Vencida") no descarte de lote e na conferência da contagem, e aparece como causa própria (decisão 25).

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
| Sem período anterior | Resultado por ciclo só com o período escolhido |

## 5. O que precisa ser criado

| Item | Motivo | Complexidade |
|------|--------|--------------|
| **Custo do prato em cada lançamento de vendas** | Hoje a venda guarda o custo teórico por insumo, não por prato. É o mais urgente: só vale daqui para frente. Lançamentos antigos aparecem como "estimado", com o custo atual da ficha | Média |
| ~~Foto do valor em estoque por grupo~~ | Não é mais necessária: a contagem completa já grava o grupo de cada insumo (decisão 22) | — |
| ~~Religar a comparação com vendas~~ (feito, Stock-Count 62) | Base do CMV % e do gasto acima do previsto. Revê a decisão 147 da Contagem | Média a alta |
| **Agrupamento dos ciclos por mês** | Regra de leitura, sem tabela | Baixa |

O resto é consulta sobre dados já gravados.

**Conferir ao detalhar:** o CMV por insumo não pode contar duas vezes o que virou preparo; o custo do prato precisa separar a parte dos grupos fora do CMV. ~~As vendas do ciclo podiam deslocar um dia se a contagem fosse de manhã~~: resolvido pelo dia de vendas confirmado (Stock-Count 59).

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
| 12 | A tela é a Proposta D (2026-12-27), com quatro números no topo: CMV do período, estoque contado, compras recebidas e perdas registradas | Propostas A, B e C. CMV %, gasto acima do previsto e vendas no topo |
| 13 | O CMV se divide por caminho, com **preparos reais**: Vendas é o que vai direto ao prato, e Produção são os preparos que saíram do estoque. Substitui "Previsto e gasto" | Dividir só o previsto pelas fichas: a conta sempre bate, mas não funciona sem vendas |
| 14 | Comparação com outro período só em Resultado por ciclo e em Preço dos insumos. **Substitui a decisão 8** | Preço comparado dentro do próprio período |
| 15 | O gráfico de pratos funciona sem vendas, com todos os pratos ativos. Com o gráfico por caminho, **muda a decisão 11**: esses dois blocos ficam para quem não lança vendas | Tirar os pratos para quem não lança vendas |
| 16 | O grupo Produção, hoje chamado **"Preparos"** no sistema ([ADR-005](../inventory/adr/ADR-005-NOMENCLATURA-PREPARO.md)), aparece no estoque e em Grupos e insumos | Deixar os preparos fora: o total não fecharia |
| 17 | Gráficos em SVG próprio, sem biblioteca nova (2026-12-27) | D3, Unovis e ECharts: as partes difíceis seriam código próprio de qualquer forma |
| 18 | Conformidade com o Figma no conteúdo do Painel. No menu, no topo e no rodapé, só os textos | Copiar tudo: o sino e o "Servidor Online" não têm função real por trás |
| 19 | O custo do prato na venda sai antes do resto, como entrega separada | Junto com o Painel: mais vendas ficariam "estimadas" |
| 20 | **Religada em 2026-12-31.** A comparação com vendas volta no fim do lote 2 ([Stock-Count 62](../../specs/stock-count/completed/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md)), junto com o Painel. **Liberada pelo usuário em 2026-12-31** ("Sim eu libero a religacao"); muda a decisão de 2026-12-27, que a deixava para o futuro. A versão "Sem vendas" continua para quem não lança vendas ou não confirmou os dias | Painel sem vendas para todos no começo |
| 21 | O dia sem funcionamento é marcado em Vendas. **Pronto** como "Dias sem vendas" (Sales 26) | Cadastrar as folgas fixas da semana |
| 22 | O grupo de cada insumo no passado vem do que a contagem completa já grava. Nas contagens antigas, vale o grupo atual. **Substitui a tabela das decisões 5 e 6** | Tabela nova com a foto do estoque |
| 23 | "Produção" tem o mesmo valor na Contagem e no Painel, sem o preparo usado em outro preparo (decisão A do lote 2; usuário, 2026-12-31: "Aprovo tudo") | Só o Painel descontar: dois valores para o mesmo nome |
| 24 | O gráfico de pratos soma só os ciclos com vendas confiáveis e diz quantos entraram. Sem nenhum, a ficha de hoje (decisão B; idem) | Tudo ou nada; somar tudo o que foi lançado, que conta em dobro semana repetida |
| 25 | "Vencida" é uma causa de perda própria no Painel, só quando existir (decisão C; idem). O desenho ganha uma sétima cor | Dentro de "Estragou" ou de "Sem causa informada" |
| 26 | Nada a fazer com as vendas antigas de pratos com mais de uma porção (decisão D do lote 2; usuário, 2026-12-31: "Não se preocupa com isso, tá? Porque isso já foi corrigido no sistema e não tem nenhum restaurante hoje que tem esse problema."). Informação dele, não conferida em banco | Relançar desde a última contagem completa, ou todo o histórico |
| 27 | O CMV % aparece também no topo, no cartão do CMV ("32,0% do faturamento"), só com todas as vendas do período lançadas e confiáveis (usuário, 2026-12-31: "Aprovo sim", revisão do lote 4, item 6). **Muda a decisão 12** | Só em Resultado por ciclo: a resposta a "gastei muito ou pouco?" ficava no fim da página |
| 28 | A tabela de Resultado por mês mostra até 12 meses (idem, item 14). **Muda a D3 da Dashboard 14** | Os 5 mais novos: as linhas não fechavam com o total |

## 8. Em aberto

1. **Design.** Fechado em 2026-12-27 ([`figma/LINKS.md`](./figma/LINKS.md)).
2. **Implementação.** Do zero, com specs novas, na `feat/dashboard` (o Painel anterior foi descartado). Lotes e regras no [plano dos lotes](./PLANO-DOS-LOTES.md).
3. **Dia fechado.** Pronto em Vendas (decisão 21).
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

Aprovada pelo usuário em 2026-12-26 e atualizada em 2026-12-27 com a Proposta D. Uma página, com um filtro no cabeçalho.

| Ordem | Seção | Blocos |
|-------|-------|--------|
| 1 | Cabeçalho | Período, datas reais e quantidade de ciclos |
| 2 | Números principais | CMV do período · Estoque contado · Compras recebidas · Perdas registradas |
| 3 | Estoque contado | Valor total e divisão por grupo |
| 4 | Onde foi gasto | CMV do período por caminho · Perdas por causa |
| 5 | O que pesou | Grupos e insumos · Pratos |
| 6 | Por que encareceu | Preço dos insumos · Fornecedores, com o total de compras recebidas |
| 7 | Como evoluiu | Resultado por ciclo: gráfico e tabela |

- Cada lista mostra os 5 maiores; o gráfico de pratos mostra todos. "Ver todos" abre uma página de detalhe, no mesmo modelo para Grupos e insumos, Pratos, Preço dos insumos e Fornecedores.
- Um ciclo abre o detalhe do ciclo, que já existe na Contagem.
- Os nomes na tela estão na especificação, §3.1.

## 11. Fontes no código

Conferido em 2026-12-26, só por leitura do código.

| Fato | Onde |
|------|------|
| Ciclos, ciclo incompleto e contagem incompleta tirando dois ciclos | `backend/src/modules/stock_count/services/cmv.py` (`build_cycles`, `Cycle.closed`) |
| Contagem tardia e registro do fechamento | `backend/src/modules/stock_count/services/closings.py` |
| Comparação com vendas (religada em 2026-12-31) | `backend/src/modules/stock_count/constants.py` (`SALES_COMPARISON_ENABLED`) |
| Consumo teórico por insumo gravado na venda | `backend/src/modules/sales/database/model.py` (`SalePostingLine`) |
| Venda sem custo por prato | `backend/src/modules/sales/database/model.py` (`SalePostingProduct`) |
| Preço pago, fornecedor e data do fato | `backend/src/modules/inventory/database/model.py` (`StockMovement`) |
| Preço do fornecedor sem histórico | `backend/src/modules/inventory/database/supplier_model.py` (`SupplierItem`) |
| Decisões 146 e 147 | [ADR-003 da Contagem](../stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) |
