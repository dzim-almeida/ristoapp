# ADR-001 — Custo médio móvel como único critério de valoração; "Última compra" vira informação

| Campo | Valor |
|-------|-------|
| Status | Aceita (2026-10-13) |
| Módulos | `inventory`, `transactions` (motor de movimentações, dentro do `inventory`) |
| Decisores | Jardel Batista |
| Substitui | Acordo do `inventory`, decisão 4 (na parte "'Última compra' continua como alternativa por insumo"), decisão 16 (troca da regra pelo admin) e decisão 23 (cartões de regra no cadastro) |
| Afeta | Plano do time ([`README.md`](../README.md)) §3 (campo "Regra de valoração"), §5 e §9 (`regra_valoracao`); [`OBJECTIVE.md`](../OBJECTIVE.md) objetivo 4; Specs 02, 03, 04, 07 e 08 do `inventory` (concluídas); [acordo do `transactions`](../../transactions/ACORDO.md), Lote 3B |

---

## 1. Contexto

A fase 1 do `inventory` deixou cada insumo escolher a regra de valoração: **custo médio** (padrão) ou **última compra** (plano do time §5: "reajuste frequente; reflete o custo de reposição"). As duas estão implementadas: coluna `inventory_items.valuation_method` com `CHECK`, rota `PATCH /items/{item_id}/valuation-method` (só admin), cartões de escolha no cadastro, troca com confirmação no detalhe e `valuation.current_cost`, que escolhe o custo pela regra.

No planejamento do motor de movimentações (acordo do `transactions`, Lote 3B), a pergunta "por qual custo sai uma baixa?" mostrou que a "Última compra" como **método de valoração** quebra a consistência do estoque:

1. **O valor do estoque deixa de fechar com o livro-razão.** Exemplo: 20 kg a R$ 45 + 4 kg a R$ 50 entram (R$ 1.100); saem 9 kg pelo custo médio (R$ 412,50). O livro-razão diz R$ 687,50 restantes; pela "Última compra", a tela mostra 15 kg × R$ 50 = R$ 750,00. Os R$ 62,50 de diferença não estão em nenhum lançamento.
2. **Cada tipo novo de lançamento exige decidir se ele "conta como última compra"** (hoje: saldo inicial sim, compra sim, estornado não; o motor traria ajuste positivo com custo; depois, Compras e Contagem).
3. **O CMV e o card "Valor total em estoque" misturam critérios entre insumos**, e o total deixa de ter significado contábil.
4. **Não é método contábil de estoque.** O CPC 16 aceita custo médio ou PEPS; "última compra" é um preço de referência gerencial (custo de reposição), não uma forma de valorar o estoque.

A necessidade por trás da regra é real: saber o preço de reposição para precificar pratos quando os insumos encarecem. O erro foi modelá-la como valoração.

## 2. Decisão

1. **O estoque é valorado sempre pelo custo médio móvel** (decisão 4 do `inventory`): a cada entrada com custo, novo custo = (saldo × custo atual + valor da entrada) ÷ (saldo + quantidade da entrada), gravado em `average_cost_after`. Não é a média de todas as compras do histórico, que dá peso a mercadoria que já saiu. Valor do estoque, lista, resumo, detalhe e as baixas do motor (Saída, Perda, Ajuste negativo) usam esse custo.
2. **"Última compra" deixa de ser regra e vira informação de todo insumo**: o custo por unidade base do lançamento mais recente (por `entry_number`) do tipo `initial_balance` ou `purchase` que não foi estornado. Ajuste positivo com custo não conta (não é preço de compra). Sem nenhum lançamento desses, o valor é `null` ("Sem compras"). Serve só como métrica gerencial: não entra em nenhum valor de estoque nem de CMV. Como todo valor em R$, fica `null` para o cozinheiro (decisão 16 do `inventory`).
3. **Some a escolha da regra**: coluna `valuation_method`, rota de troca, campo no cadastro e na resposta, cartões da tela.
4. **O histórico de auditoria não muda.** Registros antigos de troca de regra continuam no log (somente inserção) e a tela continua a descrevê-los.

## 3. Alternativas consideradas

| Alternativa | Por que não |
|-------------|-------------|
| **Manter as duas regras** e valorar só as baixas pelo custo médio | O valor do estoque continua sem fechar com o livro-razão para quem escolhe "Última compra" (problemas 1 a 4) e o motor precisa dos casos especiais |
| **Remover a "Última compra" por completo** | Perde a referência de preço de reposição, útil para precificar; a consulta já existe e custa pouco manter |
| **Média de todas as compras do histórico** (plano original, §5) | Dá peso a mercadoria já consumida e também não fecha com o livro-razão (exemplo: R$ 47,50/kg contra R$ 49,55/kg do custo médio móvel, com 2 kg restantes de uma compra a R$ 45 e 20 kg novos a R$ 50) |

## 4. Consequências

### 4.1. Positivas

- **Entradas − saídas = valor do estoque**, para todo insumo e no total.
- O motor de movimentações nasce com um critério só: as baixas gravam o custo médio do momento e não alteram a média; entradas e ajuste positivo com custo atualizam a média; o estorno recalcula como se o lançamento não existisse (acordo do `transactions`, decisão 13).
- Menos código e menos testes: some `valuation.current_cost`, a rota de troca e o ramo da regra na lista e no resumo.
- A "Última compra" pode ajudar a pegar erro de digitação no modal de Entrada (preço muito diferente do último pago).

### 4.2. Negativas e limitações conhecidas

- **Insumos que hoje usam "Última compra" mudam de valor na tela** assim que a migração rodar. O `inventory` já está na `main`; a quantidade desses insumos em produção precisa ser conferida pelo usuário antes do deploy (o agente não acessa a produção) e, se houver, avisada aos restaurantes.
- **Contrato da API muda**: `valuation_method` sai do cadastro e da resposta; `current_cost` dá lugar a `average_cost` e `last_purchase_cost`. Frontend e backend vão juntos na série; a ordem de publicação (o frontend atual envia `valuation_method`) é fechada na Inventory 09.
- O restaurante perde a possibilidade de valorar o estoque pelo preço de reposição. A informação continua visível, mas não muda o valor.

## 5. O que muda

| Onde | Mudança | Spec |
|------|---------|------|
| Banco | Migração nova remove `valuation_method` e o `CHECK valuation_method_valid`; downgrade recria a coluna com `moving_average` para todos | Inventory 09 |
| API | Sai `PATCH /items/{item_id}/valuation-method`; sai `valuation_method` de `CreateItemRequest` e `ItemOut`; `ItemOut` troca `current_cost` por `average_cost` e `last_purchase_cost` (ambos `null` para o cozinheiro); lista, resumo e detalhe valoram pelo custo médio | Inventory 09 |
| Frontend | Saem os cartões "Custo médio / Última compra" do cadastro e a troca de regra do detalhe; o detalhe mostra "Última compra: R$ X / {unidade}" (ou "Sem compras"); a tabela mostra sempre "Custo médio"; o histórico continua descrevendo trocas antigas de regra | Inventory 10 |
| Docs | Notas de revisão nas Specs 02, 03, 04, 07 e 08; `SUMMARY.md` e `CHANGELOG.md` do `inventory` ao concluir as Inventory 09 e 10 | Inventory 09 e 10 |

As Inventory 09 e 10 entram na série do motor, **antes** das specs do motor (acordo do `transactions`, decisão 24).

## 6. Proposta de revisão do plano do time

O plano ([`README.md`](../README.md)) e o [`OBJECTIVE.md`](../OBJECTIVE.md) são do time; o agente só propõe. Texto sugerido:

- **README §3, tabela do cadastro:** remover a linha "Regra de valoração".
- **README §5:** trocar "Cada insumo tem sua própria regra de valoração, escolhida no cadastro" e a tabela "Regras de valoração" por: "O estoque é valorado pelo custo médio móvel: a cada entrada com custo, novo custo = (saldo × custo atual + valor da entrada) ÷ (saldo + quantidade da entrada). Saídas e ajustes negativos saem pelo custo médio do momento e não alteram a média. O preço da última compra é exibido como informação de apoio à precificação e não entra no valor do estoque." Remover o parágrafo "Trocar a regra de um insumo muda o valor do estoque na hora".
- **README §9:** remover `regra_valoracao` de `insumos`.
- **OBJECTIVE, objetivo 4:** entrega "Custo inicial obrigatório e valoração por custo médio móvel"; critério "listagem mostra valor em R$ pelo custo médio".

## 7. Como reverter

Uma migração nova recria `valuation_method` (`moving_average` para todos) e o `CHECK`; a rota de troca e os cartões voltam como nas Specs 04, 07 e 08 (código no histórico do git). `last_purchase_cost` pode continuar na resposta. O motor teria de voltar a decidir, por tipo de lançamento, o que conta como última compra.
