# Inventory 22 — Contrato do estoque para o Modo Operacional

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-13) |
| Camada       | Backend (FastAPI) |
| Dependências | CORE-02, Transactions 15 |
| Bloqueia     | Operational 03, Operational 04, Operational 05 |
| Referência   | [acordo do `operational`](../../../docs/operational/ACORDO.md) decisões 28, 29, 30, 42, 50, 53; série do `operational` ([roteiro](../../operational/ROTEIRO-IMPLEMENTACAO.md)) |

> **Revisão 2 (2026-12-01) — série da contagem e da etiqueta:** a [Inventory 33](./SPEC-33-COOK-READS-MOVEMENTS-INVENTORY.md) faz o aparelho responder com os schemas do cozinheiro e tira dele o histórico do lote.

> **Revisão 1 (2026-11-13):** implementação, com decisão do usuário.
> - **`device_id` só onde há linha no livro-razão** (decisão do usuário, 2026-11-13). `separate`, `return_separated` e `register_label_prints` não gravam linha no livro-razão nem na auditoria, e `stock_separations` e `stock_lot_label_prints` não têm coluna de dispositivo. Essas três funções não ganham `device_id`: o rastro do aparelho delas é o evento `declared_action` em `operational_device_events` (Operational 04). Os casos 3 e 4 passam a conferir que a separação e a devolução gravam o cozinheiro do contexto como autor, sem linha no livro-razão.
> - **Descarte e perda de vencidos** não gravam auditoria hoje (só a linha de Perda). O `device_id` vai na linha do livro-razão; nenhuma auditoria nova foi criada.
> - **Lançamentos da produção:** `post_production_completion` e `post_production_loss` ganham `device_id` (repassado às Saídas, à Entrada de produção e às Perdas), para a Production 17 gravar o aparelho nos lançamentos da OP. É código do `inventory`, então entra aqui.
> - **Leituras com `TenantContext`** (lista conferida contra as chamadas das telas): lotes (`list_lots`, `get_lots_summary`, `get_lot_out`, `get_lot_by_code_out`, `get_lot_labels`, `list_lot_movements`, `list_lot_inputs`), separação (`list_separations`, `get_separations_summary`), `list_items` e `list_category_options`. Também as leituras que a produção chama ao ler e prever OPs: `get_lots`, `get_reference_allocations`, `get_separation_coverage`, `suggest_lots_to_separate`, `get_stock_items`, `search_item_ids` e `get_free_stock`. Nenhuma delas usa `user_id` ou `name`.
> - **`public.py`** exporta as leituras, as gravações e os schemas de entrada e saída que as rotas do aparelho usam. Os dois `get_summary` saem com nome próprio (`get_lots_summary`, `get_separations_summary`).
> - Fora da lista: `services/reservations.py`, `services/stock_items.py` e `services/production_ledger.py` (tipagem e `device_id` acima); `tests/test_architecture.py` (contrato do `inventory`).

## 1. Objetivo

Preparar o `inventory` para ser chamado pelo módulo `operational` sem mudar regra de negócio:
- as leituras usadas pelo aparelho tipam `TenantContext`;
- o `public.py` exporta essas leituras e as gravações do aparelho;
- as gravações aceitam `device_id`.

## 2. Escopo

**Dentro do escopo**
- Tipagem `TenantContext` nas leituras de lotes, separação, insumos e categorias que o aparelho usa.
- `device_id: uuid.UUID | None = None` em `separate`, `return_separated`, `register_label_prints`, `discard_lot` e `register_expired_loss`, repassado ao livro-razão e à auditoria (Transactions 15).
- Exportação no `public.py`.

**Fora do escopo**
- Rotas do aparelho: Operational 03 a 05.
- Rotas atuais do `inventory`: não mudam.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/services/lots.py` | alterar | Leituras com `TenantContext`; `discard_lot(..., device_id=None)` |
| `backend/src/modules/inventory/services/separations.py` | alterar | Leituras com `TenantContext`; `separate`, `return_separated` e `register_expired_loss` com `device_id` |
| `backend/src/modules/inventory/services/labels.py` | alterar | Leituras com `TenantContext`; `register_label_prints(..., device_id=None)` |
| `backend/src/modules/inventory/services/items.py`, `categories.py` | alterar | Leituras usadas pela separação sem lote com `TenantContext` |
| `backend/src/modules/inventory/public.py` | alterar | Exportar as leituras e as gravações acima |
| `backend/tests/modules/inventory/test_inventory_device_contract.py` | criar | Testes desta spec |

A lista exata de leituras é conferida contra as chamadas das telas de produção no início da spec, e registrada aqui como revisão.

## 6. Especificação técnica

- **Leituras:** trocar a anotação `ctx: SecurityContext` por `ctx: TenantContext` onde a função só usa `company_id` e `role`. Se uma leitura usar `user_id` ou `name`, ela fica fora e a divergência é registrada.
- **Gravações:** o autor continua vindo do `ctx` (`SecurityContext`). O `device_id` é só repassado a `ledger.append` e `audit.record`.
- **Rotas atuais:** chamam as mesmas funções sem `device_id`. Nada muda para o app.

## 7. Decisões desta spec

1. Tipagem por `Protocol` e não por cópia de funções (motivo: decisão 29; uma regra só para o app e o aparelho).

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] As leituras exportadas aceitam um contexto sem `user_id` (dataclass com `company_id` e `role`).
- [x] As gravações exportadas gravam o `device_id` nas movimentações e na auditoria quando recebem.
- [x] A suíte atual do `inventory` passa sem mudança de teste.

## 10. Casos de teste

Arquivo `backend/tests/modules/inventory/test_inventory_device_contract.py`:

1. Lista de lotes com um contexto só de `company_id` e `role = cook` devolve o mesmo que com `SecurityContext` de cozinheiro.
2. Lista de separação idem.
3. `separate` com `device_id` grava o `device_id` na movimentação.
4. `return_separated` com `device_id` idem.
5. `discard_lot` com `device_id` grava na movimentação e na auditoria.
6. `register_expired_loss` com `device_id` idem.
7. `register_label_prints` com contexto de cozinheiro grava `printed_by_name`.
8. Sem `device_id`, as gravações ficam como hoje.
