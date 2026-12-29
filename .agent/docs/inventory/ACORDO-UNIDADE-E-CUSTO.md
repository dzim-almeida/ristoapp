# Acordo — Troca de unidade e ajuste do custo médio

_Última atualização: 2026-12-23 · Status: fechado. Ajuste de custo implementado (decisões 3 a 10); estorno e troca de unidade decididos em 2026-12-23 (decisões 17 a 43), implementados no mesmo dia (Transactions 25 e 26; Inventory 62 a 64 e uma spec em cada módulo que participa)_

Decisão de arquitetura: [ADR-004](./adr/ADR-004-TROCA-DE-UNIDADE-E-CUSTO-MANUAL.md).

## 1. Contexto

### 1.1. Pedido do usuário (2026-12-22)

1. Trocar a unidade de medida, indicando quanto o estoque tem na nova unidade.
2. Mudar o custo médio do produto de forma manual.
3. Todas as alterações direto na `develop` (vale para esta série, no lugar da branch própria do `AGENT.md` §7).

**Pedido de 2026-12-23:** tratar o estorno depois de uma correção de custo; trocar a unidade de insumo já movimentado criando um **insumo novo** e travando o antigo; cada funcionalidade entregue em **um commit** (Conventional Commits, título e corpo em inglês); testes de estresse reais.

### 1.2. Fatos do sistema

Os fatos medidos em 2026-12-23 estão na §1.3.

| Fato | Fonte |
|------|-------|
| A troca de unidade-base existe, mas recusa insumo com movimentação | `backend/src/modules/inventory/services/items.py` (`change_base_unit`) |
| kg ↔ g e L ↔ ml já são livres, na edição do insumo | acordo do `inventory`, decisão 9 |
| O livro-razão recusa `UPDATE` e exige quantidade diferente de zero | `inventory/database/model.py` (`StockMovement`) |
| O CMV do ciclo soma toda linha que não é compra nem saldo inicial: um tipo novo cairia em "outros" | `stock_count/services/cmv.py` (`_ENTRIES`, `_parts_of`) |
| Linha gravada depois do marcador de uma contagem aberta força recontagem do insumo comprado | `stock_count/services/write_off.py` (`_recount_reason`) |
| Fichas, OPs, contagens e compras gravam quantidade na unidade-base | `recipe_items.gross_base`, `production_order_items.required_base`, `stock_count` e `purchase_items.quantity_base` |
| Já existe registro de função de outro módulo no `main.py`, sem import inverso | `inventory/services/conservation_modes.py` (`register_usage_check`) |

### 1.3. Medições de 2026-12-23 (testes descartáveis, no Postgres local)

| Medição | Resultado |
|---------|-----------|
| Compra de R$ 700, custo corrigido para R$ 45/kg, compra estornada | Estoque R$ 450, livro R$ 200 (faltam R$ 250) |
| Compra digitada R$ 5.000 no lugar de R$ 500, custo corrigido, compra estornada | Estoque R$ 500, livro **−R$ 4.000** |
| 100 mil livros aleatórios com as funções reais de custo, ~100 mil estornos depois de um ajuste | Sem compensar, todos divergem (até R$ 26.308); com a compensação, **erro R$ 0,00** |
| Os mesmos livros, tratando a compensação como custo digitado por uma pessoa | O custo médio sai errado em 4.800 livros: por isso ela tem marca própria (decisão 19) |
| `base-unit-change` atual num insumo com 4 fichas | Aceita (`200`) e o custo da ficha vai de R$ 25,90 para R$ 24.900,00 |
| CMV com a troca sem ligar o insumo antigo ao novo | CMV de R$ 250 vira R$ 150; com a ligação, R$ 250 |
| 40 trocas, cada uma com 22 pedidos paralelos (fichas, compras, saídas), travando só fichas, compras abertas e insumo | **147 de 232 compras criadas ficaram presas no insumo antigo** |
| O mesmo, com a trava de vínculos da empresa (decisão 38) | **0 vínculos presos**, nenhum deadlock, nenhum erro 500 |

## 2. Decisões

### Fechadas pelo usuário

1. **Fichas técnicas são convertidas sozinhas**, pela proporção do estoque, com prévia do antes e do depois.
2. **Documentos em andamento também são convertidos** (OP pendente, contagem aberta, compra não recebida).
3. **O ajuste de custo fica fora do CMV**, em linha própria "Ajuste de custo".
4. **Ajuste de custo: admin e estoquista**, com motivo obrigatório.

### Ajuste de custo (aprovado pelo usuário em 2026-12-22)

5. O usuário informa o **novo custo por unidade de exibição** (R$/kg) e o motivo (3 a 200 caracteres). O valor do estoque passa a ser saldo × custo novo.
6. **Dali em diante** o custo médio segue a conta normal: a próxima compra pondera a partir do custo ajustado. Saídas já lançadas não mudam.
7. **Sem saldo também pode**: serve para dar custo às fichas. Nesse caso a próxima compra define o custo sozinha, como hoje.
8. **Insumo produzido e insumo inativo são recusados.** O custo do produzido vem da produção.
9. **Não tem estorno.** Errou: faz outro ajuste. Os dois ficam no histórico de movimentações.
10. Ajustar o custo **não** força recontagem numa contagem aberta.

### Troca de unidade, primeira versão (revista em 2026-12-23)

> As decisões 11 a 16 descreviam a troca **no mesmo insumo**. O usuário decidiu criar um insumo novo. Cada uma indica o que a substitui.

11. Vale para insumo comprado e ativo, com ou sem movimentação. **Com saldo**, o usuário informa a quantidade na unidade nova (10 kg = 50 un, logo 1 un = 200 g). **Sem saldo**, informa a equivalência (1 un = 200 g). _(vale; ver 24 a 26)_
12. **O valor do estoque não muda**; o custo por unidade é recalculado (R$ 50/kg vira R$ 10/un). _(vale; ver 27)_
13. ~~**Fardos, mínimo, máximo e preços de fornecedor** são convertidos pela mesma proporção.~~ Revista pela 30: os fardos **não** são convertidos.
14. ~~Se uma quantidade de ficha arredondar para zero, a troca é recusada e lista as fichas.~~ Revista pela 32: a pessoa corrige a quantidade na conferência.
15. **Lançamento anterior à troca não pode mais ser estornado** (ADR-004 §4). _(vale; ver 35)_
16. ~~A tabela `inventory_unit_changes` guarda cada troca.~~ Substituída pela 23 (`inventory_item_replacements`).

### Estorno depois de um ajuste de custo (fechadas pelo usuário em 2026-12-23)

17. **O estorno compensa, não bloqueia.** O custo corrigido continua valendo. Junto do estorno, o sistema grava uma linha "Ajuste de custo" com a diferença que faltaria: `(valor do estoque depois − antes) − valor do estorno`.
18. Só quando há ajuste de custo feito por uma pessoa **depois** do lançamento estornado. Estorno de lançamento posterior ao ajuste já fecha hoje. A divergência aceita da decisão 13 do `transactions` (saída entre a compra e o estorno, sem ajuste) não muda.
19. A linha de compensação aponta para o estorno e **não conta como custo digitado** nos cálculos seguintes.
20. A data da compensação é a **mais recente** entre a do estorno e a do último ajuste: o valor não entra num ciclo em que o custo ainda não tinha sido corrigido.
21. Vale para o estorno manual, o de compra recebida e o de contagem. A leitura de etiqueta fica de fora: só existe em insumo produzido, que não aceita ajuste de custo (decisão 8).
22. O diálogo de estorno mostra o custo e o valor que ficam. Estornos já feitos em produção são conferidos por um relatório de leitura; a correção é um comando que **o usuário** roda.

### Troca de unidade com insumo novo (fechadas pelo usuário em 2026-12-23)

23. **A troca cria um insumo novo e trava o antigo.** O novo herda nome, SKU, descrição, categoria, grupo, FC e a data da última contagem. O antigo passa a "Queijo (antigo, kg, 23/12/2026)", sem SKU e inativo. A ligação entre os dois e a conversão ficam guardadas para sempre.
24. A pergunta é sobre **o saldo que o sistema mostra**: "10 kg de Queijo equivalem a quantas unidades?". A conversão nasce dessa resposta (10 kg = 50 un, logo 1 un = 200 g) e é imutável: não há campo de equivalência à parte nem ajuste automático de diferença.
25. A tela pede para conferir: "1 un tem mesmo 333 g?". Diferença entre o sistema e a prateleira se acerta na contagem.
26. Sem saldo, a pergunta vira "1 un equivale a quanto?".
27. **O valor do estoque passa inteiro** para o insumo novo. A conta usa a proporção exata (saldo ÷ quantidade nova), nunca o número arredondado da tela.
28. Só insumo **comprado e ativo**, e só entre grandezas (kg ↔ un, L ↔ un, kg ↔ L). kg ↔ g e L ↔ ml continuam na edição do insumo.
29. **Não há desfazer.** Errou: troca de novo ou ajusta o insumo novo.
30. **O insumo novo começa sem fardos** e a tela pede para cadastrá-los de novo, com os nomes antigos à vista. Linha de compra aberta que usava fardo vira quantidade na unidade nova.
31. Mínimo, máximo e preços de fornecedor são convertidos; os vínculos com fornecedor continuam.
32. **Fichas:** a tela mostra quantidade e custo antes e depois. A quantidade nova pode ser corrigida ficha a ficha (só para o arredondamento; não muda a conversão nem o valor do estoque). Quantidade que arredonda para zero impede a troca até ser corrigida.
33. Também passam para o insumo novo: compras não recebidas, listas de compra, grupos de contagem, contagem aberta em que o insumo ainda não foi medido e ordens de produção pendentes. O que já fechou fica com o antigo.
34. **Recusada** quando: o insumo já foi medido numa contagem aberta; ficou sem medição no último fechamento e ainda cabe contagem atrasada; ou é revenda ligada a um produto do caixa (venda só baixa em `un`).
35. **O antigo tem trava própria**, além de inativo: nada de editar, movimentar, reativar, mexer em fardo ou preço, estornar lançamento, cancelar recebimento nem estornar contagem. A página dele leva ao novo.
36. **Só o admin, com a senha**, como no estorno. Revê a decisão 12 do acordo do `inventory` nesta ação.
37. Mudou algo entre a conferência e a confirmação (saldo, ficha, compra...)? A troca é recusada e pede nova conferência. Repetir a mesma confirmação (duplo clique, resposta perdida) devolve a troca já feita.
38. **Trava de vínculos por empresa:** quem grava algo que aponta para um insumo pega a trava compartilhada; a troca pega a exclusiva, antes de qualquer outra. Provada na §1.3.
39. CMV, consumo e Sugestão de Compras somam antigo e novo como um insumo só. Ciclo já fechado não muda.
40. Tudo numa transação: ou troca em todo lugar, ou em nenhum.
41. **Substitui o `base-unit-change`** (tela e rota), que tem o defeito das fichas medido na §1.3.
42. Duas telas: aviso e campos; conferência das fichas. Sem terceira etapa.
43. Insumo sem movimentação e sem vínculo continua podendo ser excluído; a mensagem de recusa deixa de culpar só as fichas.

## 3. Endpoints

| Método | Rota | Papel | Spec |
|--------|------|-------|------|
| `POST` | `/api/v1/inventory/items/{item_id}/cost-adjustment` | admin, estoquista | Inventory 60 |
| `GET` | `/api/v1/inventory/movements/{movement_id}/reversal/preview` | admin | Transactions 25 |
| `POST` | `/api/v1/inventory/items/{item_id}/unit-change/preview` | admin | Inventory 63 |
| `POST` | `/api/v1/inventory/items/{item_id}/unit-change` | admin, com senha | Inventory 63 |
| ~~`POST`~~ | ~~`/api/v1/inventory/items/{item_id}/base-unit-change`~~ | — | Removida pela Inventory 63 |

## 4. Mapeamento das specs

| Ordem | Spec | Camada | Conteúdo | Depende de |
|-------|------|--------|----------|------------|
| 1 | [Inventory 60](../../specs/inventory/completed/SPEC-60-COST-ADJUSTMENT-INVENTORY.md) | Backend | Lançamento e rota do ajuste de custo | — |
| 2 | Stock-Count 42 | Backend | Parcela "Ajuste de custo" no CMV do ciclo | 1 |
| 3 | Inventory 61, Transactions 24, Stock-Count 43 | Frontend | Diálogo no detalhe do insumo, tipo novo no histórico, linha no cartão do CMV | 1, 2 |
| 4 | [Transactions 25](../../specs/transactions/completed/SPEC-25-REVERSAL-COST-COMPENSATION-TRANSACTIONS.md) | Backend | Compensação no estorno, prévia do estorno e relatório dos já afetados | 1 |
| 5 | [Transactions 26](../../specs/transactions/completed/SPEC-26-FRONT-REVERSAL-COST-NOTICE-TRANSACTIONS.md) | Frontend | Aviso no diálogo de estorno e linha de compensação no histórico | 4 |
| 6 | [Inventory 62](../../specs/inventory/completed/SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) | Backend | Ligação antigo → novo, trava do antigo, trava de vínculos, contrato dos módulos | 4 |
| 7 | [Tech-spec 23](../../specs/tech-spec/completed/SPEC-23-ITEM-REPLACEMENT-TECH-SPEC.md) | Backend | Fichas | 6 |
| 8 | [Purchasing 20](../../specs/purchasing/completed/SPEC-20-ITEM-REPLACEMENT-PURCHASING.md) | Backend | Compras abertas e listas | 6 |
| 9 | [Production 26](../../specs/production/completed/SPEC-26-ITEM-REPLACEMENT-PRODUCTION.md) | Backend | Ordens pendentes | 6 |
| 10 | [Stock-Count 44](../../specs/stock-count/completed/SPEC-44-ITEM-REPLACEMENT-STOCK-COUNT.md) | Backend | Grupos, contagem aberta, CMV e consumo | 6 |
| 11 | [Sales 22](../../specs/sales/completed/SPEC-22-ITEM-REPLACEMENT-SALES.md) | Backend | Recusa da revenda ligada ao caixa | 6 |
| 12 | [Inventory 63](../../specs/inventory/completed/SPEC-63-UNIT-CHANGE-ROUTES-INVENTORY.md) | Backend | Prévia, confirmação, remoção da rota antiga e testes de estresse | 7 a 11 |
| 13 | [Inventory 64](../../specs/inventory/completed/SPEC-64-FRONT-UNIT-CHANGE-INVENTORY.md) | Frontend | As duas telas, insumo antigo travado, recadastro dos fardos | 12 |

Ordem, commits e verificação final: [roteiro](../../specs/inventory/ROTEIRO-IMPLEMENTACAO-TROCA-DE-UNIDADE.md).

**Publicação:** as ordens 1 a 3 já estão na `main`. O estorno (4 e 5) pode ir sozinho. A troca só vai para a `main` com as ordens 6 a 13 completas: a rota só abre quando todos os módulos sabem substituir o insumo.

## 5. Pontos que estavam pendentes

- **Vendas antigas** (`requested` na unidade da época): resolvido por não mexer nelas. Elas apontam para o insumo antigo, que mantém a unidade.
- **OPs concluídas e última compra:** as OPs ficam com o antigo, na unidade certa. A última compra do insumo novo vem do antigo, convertida, até haver uma compra nova (Inventory 62).
- **Relatório de contagem que atravessa uma troca:** a janela junta os dois insumos com a conversão (Stock-Count 44).

## 6. Fora do escopo

- Ajuste de custo em lote ou por importação.
- Troca de unidade de insumo produzido (a unidade vem da ficha).
