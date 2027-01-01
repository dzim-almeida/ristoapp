# Acordo — Revisão das fichas técnicas (`tech-spec`, `inventory` e telas dos demais módulos)

_Última atualização: 2026-12-30 · Status: recomendações da análise aceitas pelo usuário em 2026-12-30; perguntas da §6 respondidas no mesmo dia; as dez specs aprovadas em 2026-12-30._

Complementa o [acordo do módulo](./ACORDO.md). Ordem e passos no [roteiro](../../specs/tech-spec/ROTEIRO-REVISAO-FICHAS.md). Nomes na [ADR-005](../inventory/adr/ADR-005-NOMENCLATURA-PREPARO.md).

## 1. Contexto

### 1.1. Pedido do usuário

Escrever as specs de todas as recomendações da análise das fichas técnicas (custo, dados, exclusão, padrão visual, nomes e outras correções). "Cuidado ao mudar nomeclaturas que podem ter efeitos no módulo de estoque, mude nos dois locais."

### 1.2. Trabalho já feito em outras branches

A análise leu só a `develop` (`45f0734e`). Duas branches ainda não integradas já resolvem o erro A1 e ocupam números de spec:

| Branch | O que já resolve | Specs |
|--------|------------------|-------|
| `feat/recipes-import-remodel` | A importação divide quantidades, mão de obra e gastos pelo rendimento e grava 1 prato; importa também produções; o prato antigo com mais de 1 porção ganha um aviso com "Dividir por N" ou "Já são de 1 prato" | Inventory 68, Tech-spec 25 a 30 |
| `feat/dashboard` | Uma venda é uma porção: o consumo esperado divide por `portions` e ignora o rendimento antigo do prato | Sales 23 e 24, Tech-spec 24, Inventory 66 e 67, Production 27 |

Por isso esta série **não tem spec para A1**, começa na Tech-spec 31 e na Inventory 69 e **só começa depois das duas branches na `develop`**.

**Contradição entre as duas:** a Tech-spec 30 escreve na ficha que "o consumo esperado sai N vezes maior" e que o rendimento antigo "divide o consumo esperado das vendas". Com a Sales 24 as duas frases deixam de ser verdade. A Tech-spec 37 (§6.7) corrige os textos.

### 1.3. Fatos do sistema

| # | Fato | Fonte |
|---|------|-------|
| F1 | A venda não baixa estoque desde a Sales 20: grava o consumo **esperado**. O efeito de A1 é na comparação com a contagem, não no saldo | `sales/services/planning.py`, `sales/database/model.py` (`SalePostingLine`) |
| F2 | Insumo sem custo médio conta como zero, no custo, no CMV, na saúde e nas médias; a linha só leva `missing_cost` | `recipes/costing.py` (`line_cost`), `services/listing.py` |
| F3 | `production_orders`, `sale_posting_products` e `sale_product_links` apontam para `recipes` com `RESTRICT`; itens, passos e validades com `CASCADE` | `database/model.py` dos três módulos |
| F4 | `stock_movements` e `stock_lots` apagam em `CASCADE` com o insumo. O banco **não** protege o histórico: a regra "só saldo inicial e estorno" precisa ser conferida no código | `inventory/database/model.py`, `items.is_newly_created` |
| F5 | Ordens, vendas, contagens e fichas pegam primeiro a trava compartilhada `hold_item_references`; `claim_item_references` é a exclusiva | `inventory/services/references.py` |
| F6 | O grupo de sistema é achado por `is_system`, não pelo nome; o nome "Produção" está gravado por empresa e é reservado | `inventory/services/groups.py` |
| F7 | A rota `ficha-tecnica` é usada por nome no Estoque e em Produções, e tem par no aparelho | `ItemDetailView.vue`, `production/constants.ts`, `useProductionApi.ts` |
| F8 | Não há frame da página de detalhe da ficha: as páginas do Figma foram varridas por nome em 2026-12-30. O mais próximo é "Ficha do prato 08" (`2271:6030`), com os insumos só para leitura | Figma, arquivo `uQ1EIUdvEy6pG1Uu570cXb` |

## 2. Decisões

Prefixo `R` para não colidir com as decisões do acordo do módulo.

### Custo e dados

| # | Decisão |
|---|---------|
| R1 | **Custo incompleto.** Com algum insumo sem custo, a API devolve `null` em preço sugerido, lucro, margem, faixa, CMV e saúde. O custo parcial continua, com aviso. A ficha sai das médias, que dizem quantas ficaram fora. Custo médio **R$ 0,00** gravado não é "sem custo": continua valendo (água, brinde) |
| R2 | **Lista de preparos:** custo total da ficha, rendimento e custo por kg, L ou un, todos com mão de obra e perdas: é o que o preparo repassa às fichas que o usam. Sai "Custo por dose" |
| R3 | **"Por porção" tem um só significado no preparo:** custo total ÷ porções. O valor só dos insumos passa a se chamar "Insumos por porção" |
| R4 | **Prazo de validade na lista** (o modo padrão e quantos outros), no lugar de só "Sem validade" |
| R5 | **Cards dizem "médio"**: "CMV médio dos pratos" e "Lucro médio por prato" |
| R6 | **"Outros valores" aparece quando existe** (> 0), para a soma fechar; pode ser editado ou zerado. Ficha nova não oferece o campo |
| R7 | **CMV e margem continuam duas medidas**, porque respondem perguntas diferentes (insumos × preço; todos os custos × preço). A tela mostra as duas juntas e, quando discordam, explica por quê. As faixas não mudam |
| R8 | **Composição:** linha de total; sai o selo de nível de estoque |

### Exclusão

| # | Decisão |
|---|---------|
| R9 | **Exclusão física só de ficha que nunca foi usada.** Bloqueiam: ordem de produção em qualquer situação, venda lançada ou produto do caixa ligado, uso na composição de outra ficha (ativa ou não) e, no preparo, insumo produzido com qualquer lançamento além de saldo inicial e estorno, lote, contagem ou grupo de contagem |
| R10 | O insumo produzido e o saldo inicial saem na mesma transação |
| R11 | Só o admin exclui. O código `REC-NNN` não volta a ser usado; o nome fica livre |
| R12 | Recusa: `409` com o motivo; a tela oferece "Inativar" |

**R9 a R12 revisam a decisão 6** ("a ficha nunca é apagada"). O resto da 6 continua: sem rascunho, e o tipo não muda.

### Histórico e duplicação

| # | Decisão |
|---|---------|
| R13 | **Histórico da ficha:** quem mudou o quê, em todos os campos, inclusive preço e composição. Vale do dia da publicação em diante. Só admin e estoquista leem. **Revisa a decisão 33** |
| R14 | **Duplicar** abre o cadastro preenchido, sem gravar nada. O preparo copiado não leva estoque. **Revisa a decisão 6** |

### Telas

| # | Decisão |
|---|---------|
| R15 | **Página de detalhe** em `/fichas-tecnicas/:recipeId`, mantendo o nome da rota; a edição vai para `/fichas-tecnicas/:recipeId/editar`. O cozinheiro e o aparelho usam o detalhe |
| R16 | **Lista no padrão das outras:** `BaseTableFooter`, erro dentro da tabela, cartões no celular, situação e saúde em colunas separadas, código embaixo do nome |
| R17 | **Equilibrado em cinza** (`neutral`) na lista e no detalhe, como o texto do CMV % e o gráfico do painel. Revisa a escolha registrada no design do painel (branch `feat/dashboard`), que mantinha o selo verde na ficha |
| R18 | Sair do formulário com alterações sempre pergunta, por qualquer caminho |

### Nomes

R19: vale a [ADR-005](../inventory/adr/ADR-005-NOMENCLATURA-PREPARO.md). Tudo o que toca o Estoque muda no mesmo PR.

## 3. O que sai do pedido, e por quê

| Recomendação | Situação |
|--------------|----------|
| A1, importação e pratos antigos | Feito nas branches de §1.2. Revisa a ADR-002 do `inventory` §5.2 (nota lá). O risco de mexer em dado real fica com a pessoa: ficha a ficha, com prévia, sem migração. Vendas já lançadas não são recalculadas. Dividir não tem desfazer: a volta é editar a ficha |
| "Importação só aceita pratos: dizer isso" | Perdeu o sentido: a importação passa a aceitar preparos |

## 4. Endpoints novos ou alterados

| Rota | Quem | Spec |
|------|------|------|
| `GET /recipes/recipes` (campos e filtro novos), `GET /recipes/recipes/summary` | todos | Tech-spec 31 |
| `GET /recipes/recipes/{id}`, `POST /recipes/recipes/costing` (nulos com custo incompleto) | como hoje | Tech-spec 31 |
| `GET /recipes/recipes/{id}/history` | admin e estoquista | Tech-spec 32 |
| `DELETE /recipes/recipes/{id}` | admin | Tech-spec 33 |

Códigos novos: `RECIPE_USED_IN_COMPOSITION`, `RECIPE_ITEM_IN_USE`, `RECIPE_IN_USE`.

## 5. Mapeamento das specs

| Ordem | Spec | Camada | Decisões |
|-------|------|--------|----------|
| 1 | [Tech-spec 31](../../specs/tech-spec/completed/SPEC-31-INCOMPLETE-COST-LIST-DATA-TECH-SPEC.md) | Backend | R1, R2, R4, R5 |
| 2 | [Tech-spec 32](../../specs/tech-spec/completed/SPEC-32-RECIPE-HISTORY-TECH-SPEC.md) | Backend, com migração | R13 |
| 3 | [Inventory 69](../../specs/inventory/completed/SPEC-69-DELETE-SEMI-PREPARED-INVENTORY.md) | Backend | R9, R10 |
| 4 | [Tech-spec 33](../../specs/tech-spec/completed/SPEC-33-DELETE-RECIPE-TECH-SPEC.md) | Backend | R9 a R12 |
| 5 | [Inventory 70](../../specs/inventory/completed/SPEC-70-PREPARO-NAMING-INVENTORY.md) | Backend, com migração de dados | R19 |
| 6 | [Tech-spec 34](../../specs/tech-spec/completed/SPEC-34-IMPORT-WORKBOOK-NAMING-TECH-SPEC.md) | Backend | R19 |
| 7 | [Tech-spec 35](../../specs/tech-spec/completed/SPEC-35-FRONT-NAMING-TECH-SPEC.md) | Frontend, todos os módulos | R19 |
| 8 | [Tech-spec 36](../../specs/tech-spec/completed/SPEC-36-FRONT-LIST-TECH-SPEC.md) | Frontend | R1, R2, R4, R5, R16, R17 |
| 9 | [Tech-spec 37](../../specs/tech-spec/completed/SPEC-37-FRONT-FORM-TECH-SPEC.md) | Frontend | R1, R3, R6, R7, R8, R14, R18 |
| 10 | [Tech-spec 38](../../specs/tech-spec/completed/SPEC-38-FRONT-DETAIL-TECH-SPEC.md) | Frontend | R9 a R15 |

## 6. Perguntas respondidas pelo usuário (2026-12-30)

| # | Pergunta | Resposta | Onde |
|---|----------|----------|------|
| P1 | "Status" ou "Situação" em todo o sistema? | **Situação** | Tech-spec 35 §6.4, 36 e 38 |
| P2 | A planilha e as telas de importação, aprovadas com "Produções", "Ingredientes" e "Preço no cardápio", mudam para os nomes novos? | **Sim, depois.** A importação está sendo implementada agora com os nomes atuais; esta série corrige tudo quando ela estiver na `develop`. ~~A planilha já baixada continua aceita~~. **Revisto pelo usuário em 2026-12-30:** a planilha antiga é recusada, com o modelo novo oferecido ([acordo da importação](./ACORDO-IMPORTACAO.md) decisão 41) | Tech-spec 34 e 35 §6.3 |
| P3 | O detalhe da ficha passa antes pelo Figma? | **Não.** Segue o detalhe do insumo e o da ordem | Tech-spec 38 |

## 7. Fora do escopo

- Trocar o tipo de uma ficha já criada; rascunho; versões da ficha com volta ao estado anterior.
- Recalcular o consumo esperado de vendas já lançadas.
- Mudar as faixas de saúde e de margem ou deixá-las por empresa (a branch `feat/settings`, não integrada, faz isso; nada aqui escreve os números das faixas em texto novo).
- Exclusão em lote.
