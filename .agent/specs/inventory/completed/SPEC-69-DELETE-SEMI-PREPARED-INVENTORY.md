# Inventory 69 — Excluir o insumo produzido pelo contrato público (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | Inventory 12, 47 e 62 |
| Bloqueia     | [Tech-spec 33](../../tech-spec/completed/SPEC-33-DELETE-RECIPE-TECH-SPEC.md) |
| Referência   | [Acordo da revisão](../../../docs/tech-spec/ACORDO-REVISAO-FICHAS.md) R9 e R10 |

> **Revisão 1 (2026-12-30), implementação:** (1) `_drop_unused_link` só audita o grupo quando havia o vínculo (na troca de categoria, auditava mesmo sem ele). (2) `delete_newly_created` sinaliza a recusa com `HistoryKeepsItemError` e `ItemReferencedError`, de `services/items.py`, que `delete_item` traduz. (3) Os casos 5 e 6 usam as fábricas de `tests/modules/stock_count/conftest.py`.

---

## 1. Objetivo

Dar ao módulo de fichas uma função que apaga o insumo de um preparo que nunca foi usado, com a mesma segurança da exclusão de insumo comum.

## 2. Escopo

**Dentro do escopo:** `delete_semi_prepared` e `claim_item_references` no `public.py`.

**Fora do escopo:** a rota `DELETE /items/{id}` e a tela do Estoque: o insumo produzido continua sem exclusão por lá, porque a ficha dele o segura (`ITEM_IN_USE`).

## 3. Arquivos afetados

Caminhos em `backend/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/inventory/services/items.py` | alterar | Extrair `delete_newly_created` de `delete_item` (§6.1) |
| `src/modules/inventory/services/semi_prepared.py` | alterar | `delete_semi_prepared`, `SemiPreparedInUseError`; extrair `_drop_unused_link` de `set_semi_prepared_category` |
| `src/modules/inventory/public.py` | alterar | Exporta os três nomes |
| `src/modules/inventory/services/references.py` | alterar | Docstring de `claim_item_references`: também a exclusão de ficha |
| `tests/test_architecture.py` | alterar | Lista de nomes do contrato (linha 222 em diante) |
| `tests/modules/inventory/test_delete_semi_prepared.py` | criar | §10 |
| `.agent/rules/backend-architecture.md` | alterar | §4, contrato do `inventory` |

## 4. Contrato público

```python
class SemiPreparedInUseError(InventoryContractError):
    """It has more than an initial balance and reversals, or another table points to it."""


async def delete_semi_prepared(session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID) -> None: ...
async def claim_item_references(session: AsyncSession, ctx: TenantContext) -> None: ...  # already exists
```

Nenhuma rota muda.

## 6. Especificação técnica

### 6.1. `delete_newly_created(session, ctx, item)`

O miolo atual de `delete_item`, sem travar, sem `commit` e sem log: confere `is_newly_created`, monta o retrato com fardos e lançamentos e, num savepoint, grava a auditoria `delete` e apaga. Devolve erro próprio para "tem histórico" e para violação de FK (`23503`); `delete_item` os traduz para `ITEM_NOT_NEWLY_CREATED` e `ITEM_IN_USE`, como hoje.

### 6.2. `delete_semi_prepared`

1. `_lock_semi_prepared`.
2. `delete_newly_created`. Qualquer um dos dois erros vira `SemiPreparedInUseError`.
3. `_drop_unused_link`: se nenhum outro insumo produzido usa a categoria, ela sai do grupo de sistema, com auditoria do grupo (a regra que já vale na troca de categoria).
4. Log `inventory_semi_prepared_deleted`, só com ids.

**Lote:** `stock_lots` apaga em cascata com o insumo, então o banco não protege. A proteção é o tipo do lançamento: todo lote nasce de um `production_output`, que não está nos tipos aceitos. O caso 3 prova isso. **Contagem, grupo de contagem e perda declarada** são `RESTRICT`: a FK recusa.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Um erro só para "tem histórico" e "alguém aponta" | A ficha responde a mesma coisa nos dois casos |
| D2 | Expor a trava exclusiva | Quem abre ordem, liga produto do caixa ou monta contagem pega a compartilhada antes de ler. Com a exclusiva, ninguém grava uma referência nova no meio da exclusão ([aprendizado](../../../docs/inventory/learn/2026-12-23-row-locks-miss-new-references.md)) |
| D3 | O código do erro de espera continua `UNIT_CHANGE_BUSY` | É contrato publicado e a mensagem é genérica |

## 8. Ajustes em outras specs

Nota de revisão na [Inventory 12](./SPEC-12-PUBLIC-CONTRACT-SEMI-PREPARED-INVENTORY.md) (contrato) e na [Inventory 62](./SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) §6.2 (segundo uso da trava exclusiva).

## 9. Critérios de aceite

- [x] Os testes de `delete_item` passam sem alteração.
- [x] Nada é apagado quando a função recusa, e a sessão continua utilizável.
- [x] O saldo inicial sai junto, e a auditoria guarda o retrato dele.
- [x] Suíte completa do backend verde.

## 10. Casos de teste

1. Sem lançamento: apaga; a auditoria `delete` fica.
2. Só saldo inicial, e saldo inicial estornado: apaga com os lançamentos no retrato.
3. Com ordem concluída (lote): recusa; lote e saldo intactos.
4. Com perda, ajuste, leitura de etiqueta ou ajuste de custo: recusa.
5. Em grupo de contagem, sem ter sido contado: recusa pela FK.
6. Contado numa contagem aberta: recusa.
7. Insumo comprado: `InventoryContractError`; de outra empresa: idem.
8. Última ficha da categoria: a categoria sai do grupo de sistema; havendo outra, fica.
9. A função não faz `commit`: um `rollback` devolve tudo.
