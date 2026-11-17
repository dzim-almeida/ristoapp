# Transactions 15 — `device_id` no livro-razão e na auditoria

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-13) |
| Camada       | Backend (FastAPI; código em `modules/inventory`) |
| Dependências | Transactions 13 |
| Bloqueia     | Inventory 22, Production 17 |
| Referência   | [acordo do `operational`](../../../docs/operational/ACORDO.md) decisão 30 (revoga a decisão 15 deste módulo); série do `operational` ([roteiro](../../operational/ROTEIRO-IMPLEMENTACAO.md)) |

> **Revisão 1 (2026-11-13):** implementação.
> - `device_id` é parâmetro só de palavra-chave (`*, device_id=None`), para nenhum chamador posicional mudar de sentido.
> - O caso 4 simula a linha gravada pelo aparelho com um `UPDATE` no teste, com o trigger append-only desligado só dentro da transação do teste (como o `purge_company` dos testes do inventory).
> - Decisão 15 do acordo do `transactions` marcada como revogada (§8).

## 1. Objetivo

Permitir que as gravações no livro-razão (`stock_movements`) e na auditoria do inventário (`inventory_audit_logs`) recebam o id do dispositivo que as fez. A coluna `device_id` já existe e está vazia desde a fase 1 (decisão 15, agora revogada).

## 2. Escopo

**Dentro do escopo**
- Parâmetro `device_id: uuid.UUID | None = None` em `ledger.append` e `audit.record`.
- Gravação como texto em `device_id`.

**Fora do escopo**
- Exibir o `device_id` em `MovementOut` ou nas telas: no MVP, fica só no banco.
- Quem passa o `device_id`: Inventory 22 e Production 17.
- Coluna nova ou chave estrangeira (a coluna já existe e fica sem FK entre módulos).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/services/ledger.py` | alterar | `append(..., device_id=None)` |
| `backend/src/modules/inventory/services/audit.py` | alterar | `record(..., device_id=None)` |
| `backend/src/modules/inventory/database/model.py` | alterar | Só o comentário da coluna ("decision 15" → "operational decision 30") |
| `backend/tests/modules/inventory/test_ledger_device.py` | criar | Testes desta spec |

## 6. Especificação técnica

- `device_id` é gravado como `str(device_id)`, e `None` mantém a coluna vazia.
- Nenhum chamador atual muda: o padrão `None` mantém o comportamento.
- Estorno: o lançamento de estorno não herda o `device_id` do original; recebe o do contexto de quem estorna (hoje, sempre `None`, porque o estorno é do app).

## 7. Decisões desta spec

1. Parâmetro explícito com padrão `None` (motivo: o caminho do valor fica visível; nenhum chamador atual muda).

## 8. Ajustes em outras specs

- Acordo do `transactions`: decisão 15 revogada pela decisão 30 do `operational`. Registrar a revisão no acordo e no `CHANGELOG.md` do `transactions` ao concluir.

## 9. Critérios de aceite

- [x] `append` e `record` gravam o `device_id` recebido e deixam vazio quando não recebem.
- [x] A suíte atual de movimentações e auditoria passa sem mudança de teste.

## 10. Casos de teste

Arquivo `backend/tests/modules/inventory/test_ledger_device.py`:

1. `append` com `device_id` grava o texto do UUID.
2. `append` sem `device_id` deixa a coluna vazia.
3. `record` com `device_id` grava na auditoria.
4. Estorno de um lançamento com `device_id` grava o estorno com `device_id` vazio.
