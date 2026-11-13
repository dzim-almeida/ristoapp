# Production 17 — Contrato da produção para o Modo Operacional

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI) |
| Dependências | CORE-02, Transactions 15, Inventory 22 |
| Bloqueia     | Operational 03, Operational 04, Operational 05 |
| Referência   | [acordo do `operational`](../../docs/operational/ACORDO.md) decisões 28, 29, 30, 47, 48, 52; série do `operational` ([roteiro](../operational/ROTEIRO-IMPLEMENTACAO.md)) |

> Numeração: a Production 16 está reservada pelo redesenho da devolução, na branch `feat/production-return-redesign`.

## 1. Objetivo

Preparar o `production` para ser chamado pelo módulo `operational` sem mudar regra de negócio:
- as leituras tipam `TenantContext`;
- a abertura e o encerramento aceitam `device_id`, guardado nas colunas novas `opened_device_id` e `closed_device_id`;
- as respostas de OP ganham o campo derivado `responsible_name`;
- o `public.py` exporta o que o aparelho usa.

## 2. Escopo

**Dentro do escopo**
- Tipagem `TenantContext` em `list_orders`, `get_summary`, `get_order_out` e `preview_orders`.
- `device_id: uuid.UUID | None = None` em `open_orders`, `complete_order` e `cancel_order`, gravado na OP e repassado ao livro-razão (Transactions 15).
- Colunas `opened_device_id` e `closed_device_id` (UUID nulo, sem FK entre módulos).
- `responsible_name` em `OrderOut` e `OrderListOut`.
- Exportação no `public.py` (hoje vazio).

**Fora do escopo**
- Rotas do aparelho: Operational 03 a 05.
- Tela do app com o "Responsável": Production 18.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/production/database/model.py` | alterar | `opened_device_id`, `closed_device_id` |
| `backend/src/modules/production/services/reading.py` | alterar | Leituras com `TenantContext`; `responsible_name` |
| `backend/src/modules/production/services/opening.py` | alterar | `preview_orders` com `TenantContext`; `open_orders(..., device_id=None)` |
| `backend/src/modules/production/services/closing.py` | alterar | `complete_order` e `cancel_order` com `device_id` |
| `backend/src/modules/production/schemas/orders.py` | alterar | `responsible_name` |
| `backend/src/modules/production/public.py` | alterar | Exportar leituras, prévia, abertura, conclusão, cancelamento e schemas usados |
| `backend/alembic/versions/*_production_device_columns.py` | criar | Duas colunas nulas |
| `backend/tests/modules/production/test_production_device_contract.py` | criar | Testes desta spec |

## 4. Contrato

- `responsible_name`: `closed_by_name` quando a OP está concluída ou cancelada, senão `created_by_name` (decisão 48). Campo derivado, sem coluna.
- As rotas atuais (`/api/v1/production/...`) não mudam de corpo; a resposta só ganha `responsible_name`.

## 6. Especificação técnica

- `open_orders` grava `opened_device_id` e repassa o `device_id` às reservas e aos lançamentos.
- `complete_order` e `cancel_order` gravam `closed_device_id` e repassam o `device_id`. A trava `_lock_pending` não muda (decisão 32).
- O autor continua vindo do `ctx` (`SecurityContext`): o `operational` monta esse contexto com o cozinheiro declarado ou validado.

## 7. Decisões desta spec

1. `responsible_name` derivado na leitura (motivo: decisão 48; sem coluna nem backfill).
2. Colunas sem FK para `operational_devices` (motivo: `production` não depende do `operational`).

## 8. Ajustes em outras specs

- Production 18 mostra o `responsible_name` no app.

## 9. Critérios de aceite

- [ ] As leituras exportadas aceitam um contexto só com `company_id` e `role`.
- [ ] Abertura e encerramento com `device_id` gravam as colunas e o `device_id` nos lançamentos.
- [ ] `responsible_name` segue a regra da decisão 48 na lista e no detalhe.
- [ ] As rotas atuais funcionam como antes, e a suíte atual passa sem mudança de teste além do campo novo.
- [ ] A migração sobe e desce no banco local, e `alembic check` não aponta diferenças.

## 10. Casos de teste

Arquivo `backend/tests/modules/production/test_production_device_contract.py`:

1. Lista e detalhe com contexto mínimo de cozinheiro iguais aos de um `SecurityContext` de cozinheiro.
2. `open_orders` com `device_id` grava `opened_device_id` e o `device_id` das reservas.
3. `complete_order` com `device_id` grava `closed_device_id` e o `device_id` dos lançamentos.
4. `cancel_order` (os dois tipos) com `device_id` idem.
5. `responsible_name` de OP pendente é quem abriu; de OP encerrada é quem encerrou.
6. Sem `device_id`, as colunas ficam vazias.
