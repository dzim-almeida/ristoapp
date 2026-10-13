# Specs das Movimentações (`transactions`) — RistoApp

Índice das specs do motor de movimentações: entradas, saídas, perdas, ajustes e estornos sobre o livro-razão do `inventory`. As decisões numeradas estão no [acordo](../../docs/transactions/ACORDO.md); o funcionamento do módulo, no [documento do módulo](../../docs/transactions/README.md).

**Como usar este índice:** encontre a spec na tabela abaixo e abra só ela. As specs são escritas e aprovadas **uma por vez**, na ordem do [roteiro](./ROTEIRO-IMPLEMENTACAO.md); a coluna "Situação" mostra até onde a série chegou. O código do motor fica dentro do módulo `inventory` do backend e na feature `movements` do frontend (acordo, decisão 5).

---

## 1. Mapa das specs

A série cruza módulos: as specs de `auth`, `inventory` e `components` ficam na pasta do próprio módulo (acordo §5).

| Ordem | Spec | Arquivo | Camada | Situação | O que entrega |
|-------|------|---------|--------|----------|---------------|
| 1 | Auth 16 | `auth/SPEC-16-PASSWORD-CHECK-AUTH.md` | Backend | A escrever | Função pública que confere a senha do usuário |
| 2 | Inventory 09 | `inventory/SPEC-09-SINGLE-VALUATION-INVENTORY.md` | Backend | A escrever | Custo médio como único critério; `average_cost` e `last_purchase_cost` (ADR-001) |
| 3 | Inventory 10 | `inventory/SPEC-10-FRONT-SINGLE-VALUATION-INVENTORY.md` | Frontend | A escrever | Telas do estoque sem regra de valoração; última compra como informação |
| 4 | Transactions 01 | `transactions/SPEC-01-LEDGER-BALANCE-TRANSACTIONS.md` | Backend | A escrever | Colunas novas do livro-razão, `balance_after`, índices e migração das linhas existentes |
| 5 | Transactions 02 | `transactions/SPEC-02-CREATE-MOVEMENT-TRANSACTIONS.md` | Backend | A escrever | `POST /movements` |
| 6 | Transactions 03 | `transactions/SPEC-03-HISTORY-SUMMARY-TRANSACTIONS.md` | Backend | A escrever | `GET /movements` e `GET /movements/summary` |
| 7 | Transactions 04 | `transactions/SPEC-04-REVERSAL-TRANSACTIONS.md` | Backend | A escrever | `POST /movements/{movement_id}/reversal` |
| 8 | UI-06 | `components/SPEC-06-DATE-RANGE-COMBOBOX-UI.md` | Frontend | A escrever | `BaseDateRangePicker` e `BaseCombobox` |
| 9 | Transactions 05 | `transactions/SPEC-05-FRONT-MOVEMENTS-PAGE-TRANSACTIONS.md` | Frontend | A escrever | Página `/movimentacoes` |
| 10 | Transactions 06 | `transactions/SPEC-06-FRONT-MOVEMENT-DRAWER-TRANSACTIONS.md` | Frontend | A escrever | Modal "Nova Movimentação" |
| 11 | Transactions 07 | `transactions/SPEC-07-FRONT-REVERSAL-TRANSACTIONS.md` | Frontend | A escrever | Diálogo de estorno |

Os caminhos viram links quando cada arquivo for criado.

## 2. Dependências

```mermaid
flowchart LR
  A16["Auth 16<br/>conferir senha"] --> T04
  I09["Inventory 09<br/>custo médio único"] --> I10["Inventory 10<br/>telas do estoque"]
  I09 --> T01["Transactions 01<br/>livro-razão e saldo"]
  T01 --> T02["Transactions 02<br/>lançar"]
  T02 --> T03["Transactions 03<br/>histórico e cards"]
  T02 --> T04["Transactions 04<br/>estorno"]
  UI06["UI-06<br/>período e busca"] --> T05 & T06
  T03 --> T05["Transactions 05<br/>página"]
  T02 & T05 & I10 --> T06["Transactions 06<br/>modal"]
  T04 & T05 --> T07["Transactions 07<br/>estorno na tela"]
```

## 3. Endpoints

Prefixo `/api/v1/inventory`, com `Cache-Control: no-store`. Papéis pelas decisões 8, 18 e 32 do acordo.

| Método e rota | Papéis | Spec |
|---------------|--------|------|
| `POST /movements` | admin, estoquista | Transactions 02 |
| `GET /movements` | admin, estoquista | Transactions 03 |
| `GET /movements/summary` | admin, estoquista | Transactions 03 |
| `POST /movements/{movement_id}/reversal` | admin | Transactions 04 |
| ~~`PATCH /items/{item_id}/valuation-method`~~ | — | Removida pela Inventory 09 |

## 4. Referências

- [Acordo](../../docs/transactions/ACORDO.md): decisões 1 a 40, endpoints e erros (§4), mapeamento (§5), fora do escopo (§7).
- [Documento do módulo](../../docs/transactions/README.md).
- [ADR-001 do `inventory`](../../docs/inventory/adr/ADR-001-CUSTO-MEDIO-UNICO.md): custo médio móvel como único critério.
- Figma: [`docs/transactions/figma/LINKS.md`](../../docs/transactions/figma/LINKS.md).
