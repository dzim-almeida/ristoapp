# Inventory 40 — Período de Movimentações pela data do fato e estornos no filtro por tipo

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-05) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 29 (`effective_at` em `MovementOut`), na `feat/count-and-label` que entra na `develop` (acordo do dashboard, decisão 38) |
| Bloqueia     | Transactions 21 (frontend), Dashboard 02 (atalho "Compras recebidas") |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 3, 27, 30 e 58; fatos F12, F18 e F25 |

> **Revisão 1 (2026-12-04) — estornos no atalho de compras (conferência com a `feat/count-and-label`):** o filtro `movement_type=purchase` deixa as linhas de estorno de fora, então a lista não conferia com o card. Entra o parâmetro `include_reversals`.

> **Revisão 2 (2026-12-05) — implementação:** (1) A ordem da lista é a da F13 (2026-12-04, Inventory 29 Revisão 4): data do fato decrescente e depois `entry_number`, como o roteiro diz ("a Inventory 40 muda o filtro do período, não a ordem"); a D2 e o caso 4 valem com essa ordem. (2) O caso 19 da Transactions 03 foi reescrito: o estorno conta na data do fato da original (D3). (3) Os testes antigos que gravam linhas com `created_at` fixo passam a gravar `effective_at` igual (caso 6, como a migração da Inventory 28 fez). (4) O caso 5 (`created_from >= created_to`) já era coberto pelo `test_invalid_period_or_parameter`. (5) A F18 (um estorno por documento no card) segue verde. Fora da lista: as notas de revisão da Transactions 02 e 03 e da Inventory 29, pedidas pela §8.

---

## 1. Objetivo

O card "Compras recebidas" e o atalho que abre Movimentações no mesmo período precisam dar o mesmo número. O card conta pela data em que a mercadoria chegou (`effective_at`), mas o filtro de período de `GET /inventory/movements` e os cards de `GET /inventory/movements/summary` ainda filtram pela data do **lançamento** (`created_at`). Uma compra recebida em 20/11 e lançada em 25/11 aparece em períodos diferentes. Esta spec troca a coluna do filtro para a data do fato (decisão 30).

O atalho também filtra por tipo (`movement_type=purchase`), e o estorno de uma compra é uma linha do tipo `reversal`: sem ele, a lista mostra a compra estornada como se valesse. O parâmetro `include_reversals` traz as duas (decisão 58).

## 2. Escopo

**Dentro do escopo**
- `list_ledger` (repositório): `created_from` e `created_to` passam a filtrar `effective_at`.
- `ListMovementsQuery.include_reversals`: com `movement_type`, a lista traz também os estornos de linhas daquele tipo.
- `summary_totals`: os quatro cards passam a somar pela data do fato.
- Documentar a mudança nos schemas, nos erros de validação e no README do módulo.

**Fora do escopo**
- **Renomear** `created_from` e `created_to`: seria mudança que quebra o contrato (`api-contract` §7). Os nomes ficam (D1) e a Transactions 21 muda só o rótulo da tela.
- A ordem da lista (continua `entry_number` decrescente, ordem de gravação).
- A aba "Perdas declaradas": já filtra por `occurred_at` (Inventory 35).
- O filtro da lista "Minhas movimentações" do cozinheiro (Inventory 33, não usa período).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/database/repository.py` | alterar | `list_ledger`: `StockMovement.effective_at` e `include_reversals`; `summary_totals`: `effective_at` e o docstring |
| `backend/src/modules/inventory/schemas/movements.py` | alterar | `ListMovementsQuery.include_reversals`; docstring de `MovementPeriod` e `MovementsSummaryOut` (a coluna agora é a data do fato) |
| `backend/src/modules/inventory/services/movements.py` | alterar | Nada de lógica; só o comentário da linha que passa `created_from` e `created_to` ao repositório |
| `backend/src/modules/inventory/README.md` | alterar | Linha da rota de Movimentações |
| `backend/tests/modules/inventory/test_movements_list.py`, `test_movements_summary.py` | alterar | §10 |

Conferido no código de `origin/feat/count-and-label` (2026-12-03):
- O filtro está em `repository.list_ledger` e `repository.summary_totals`; o serviço do resumo chama só com os dois campos (`services/movements.py`).
- `list_ledger` filtra o tipo com `StockMovement.movement_type == query.movement_type`; `summary_totals` já usa o tipo da original no estorno, por isso o card é líquido e a lista não era. O frontend usa os dois parâmetros em `features/movements/service.ts`.
- `effective_at` existe em toda linha (Inventory 28); o estorno **copia** o `effective_at` da original, então original e estorno caem no mesmo período e se anulam nos cards.
- O índice `ix_stock_movements_company_effective` (`company_id`, `effective_at`) existe.
- A única outra tela que filtra por `created_from` é a de Produções (`production/database/repository.py`), que **não muda** aqui (Production 23).

## 4. Contrato da API

| Rota | Mudança |
|------|---------|
| `GET /inventory/movements?created_from&created_to` | O intervalo `[created_from, created_to)` passa a ser da **data do fato** (`effective_at`) |
| `GET /inventory/movements/summary?created_from&created_to` | Idem. Os cards (`purchases_value`, `production_use_value`, `waste_value`) somam as linhas **líquidas de estorno** pela data do fato; `reversals_count` conta os estornos pela data do fato da original (D3) |

| `GET /inventory/movements?movement_type=<tipo>&include_reversals=true` | Além das linhas do tipo, traz as linhas `reversal` cuja original é desse tipo. Padrão `false`; sem `movement_type`, não muda nada |

Sem erro novo. O corpo de `MovementOut` não muda (`effective_at` já existe).

## 5. Schemas

`ListMovementsQuery` ganha `include_reversals: bool = False`. Nenhum campo de resposta muda. Os comentários e a documentação OpenAPI dizem que o período é da data do fato.

## 6. Especificação técnica

### 6.1. `list_ledger`

```python
if query.created_from is not None:
    stmt = stmt.where(StockMovement.effective_at >= query.created_from)
if query.created_to is not None:
    stmt = stmt.where(StockMovement.effective_at < query.created_to)
```

### 6.2. `summary_totals`

`in_period` usa `StockMovement.effective_at` nas duas pontas. O restante da consulta (tipo efetivo da original no estorno, exclusão do saldo inicial e do estorno de saldo inicial, estorno de lançamento de venda fora) **não muda**.

### 6.3. `include_reversals`

Só com `movement_type` e `include_reversals`, a condição de tipo passa a ser "a linha é do tipo **ou** é um estorno de linha do tipo":

```python
if query.movement_type is not None:
    of_type = StockMovement.movement_type == query.movement_type
    if query.include_reversals:
        original = aliased(StockMovement)
        stmt = stmt.outerjoin(original, original.id == StockMovement.reversal_of_id)
        of_type = or_(of_type, original.movement_type == query.movement_type)
    stmt = stmt.where(of_type)
```

Os outros filtros (item, categoria, origem, tipo de insumo, busca e período) continuam valendo sobre a própria linha. A contagem total e a paginação saem da mesma consulta.

### 6.4. Compatibilidade

Linhas anteriores à Inventory 28 foram preenchidas com `effective_at = created_at` na migração, então o histórico antigo responde igual a antes. Só muda o resultado de compras lançadas com recebimento retroativo (Inventory 29) e das linhas de contagem (`effective_at` = o corte).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `created_from` e `created_to` mantêm o nome | Renomear quebra o contrato; a mudança é de significado, e a tela diz "período do fato" |
| D2 | A ordem da lista continua `entry_number` decrescente | A ordem de gravação é a única estável; ordenar por data do fato embaralharia a paginação |
| D3 | `reversals_count` conta o estorno pela data do fato da original | O estorno copia o `effective_at`; é o mesmo critério dos outros cards e o par original + estorno fica sempre no mesmo período |
| D4 | A lista mostra as linhas da data do fato, mesmo gravadas depois | É o que o atalho do painel precisa para bater com "Compras recebidas" |
| D5 | Os estornos entram por um parâmetro que o chamador pede, não por mudança no filtro de tipo | O filtro de tipo de hoje segue igual para quem já o usa; só o atalho do painel precisa da população líquida |

## 8. Ajustes em outras specs

- **Transactions 02 e 03** (lista e cards de Movimentações), nota de revisão a aplicar: "o período filtra pela data do fato (`effective_at`), não pela do lançamento (Inventory 40)".
- **Inventory 29**, §4, linha de `GET /inventory/movements`: o trecho "O período filtra por lançamento, como hoje" deixa de valer.

## 9. Critérios de aceite

- [x] Uma compra lançada hoje com recebimento em 20/11 aparece no período de 20/11 e não no de hoje.
- [x] Os três cards de valor e `reversals_count` seguem o mesmo critério da lista.
- [x] Original e estorno com a mesma data do fato se anulam nos cards do período.
- [x] Com `movement_type=purchase&include_reversals=true`, a soma de `total_value` das linhas do período é igual ao `purchases_value` do resumo.
- [x] Sem `include_reversals`, o filtro por tipo responde como antes.
- [x] O histórico anterior à Inventory 28 responde como antes.
- [x] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`test_movements_list.py`** (alterar)

1. Compra com `received_at` em 20/11 e lançada hoje: o filtro `created_from=20/11, created_to=21/11` a encontra; o filtro de hoje não.
2. Limite inclusivo no início e exclusivo no fim: linha com `effective_at` exatamente em `created_from` entra; em `created_to`, não.
3. O estorno de uma compra de 20/11, feito hoje, aparece no período de 20/11 (e não no de hoje).
4. A ordem continua `entry_number` decrescente com o filtro ativo.
5. `created_from >= created_to` segue `422 VALIDATION_ERROR`.
6. Os testes que filtram por lançamento sem recebimento retroativo passam como antes (`effective_at` igual a `created_at`).

**`test_movements_summary.py`** (alterar)

7. `purchases_value` do período de 20/11 inclui a compra de 20/11 lançada depois, e o do dia do lançamento não.
8. Original e estorno com a mesma data do fato: `purchases_value` zera e `reversals_count` é 1 no período da original.
9. `purchases_value` é igual à soma de `total_value` das linhas de `movement_type=purchase&include_reversals=true` no mesmo período.
10. Saldo inicial e seu estorno continuam fora dos cards.
11. Empresa B não entra nos cards.

**`test_movements_list.py`** (estornos no filtro por tipo)

12. Compra estornada: `movement_type=purchase` devolve só a compra; com `include_reversals=true`, a compra e o estorno, e `total` conta os dois.
13. `include_reversals=true` não traz o estorno de linha de outro tipo.
14. `include_reversals=true` sem `movement_type` devolve o mesmo que sem ele.
15. Com `item_id` e `include_reversals=true`, só o par daquele insumo; a empresa B não entra.
