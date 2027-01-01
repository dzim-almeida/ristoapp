# Inventory 72 — Grupo no CMV, número de compras e compra anterior (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Backend (FastAPI), sem migração e sem rota |
| Dependências | [Inventory 66](./SPEC-66-GROUP-COLOR-POSITION-INVENTORY.md), [Inventory 67](./SPEC-67-PURCHASE-TOTALS-REFERENCE-PRICE-INVENTORY.md) |
| Bloqueia     | [Dashboard 02](../../dashboard/completed/SPEC-02-CMV-DASHBOARD.md), [Dashboard 05](../../dashboard/completed/SPEC-05-PURCHASES-DASHBOARD.md) |
| Referência   | [Especificação do Painel](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §4.1, §4.4 e §5; Figma telas 3, 4 e 9 ([`LINKS.md`](../../../docs/dashboard/figma/LINKS.md)) |

---

## 1. Objetivo

Três dados pequenos que as telas do Painel pedem e o contrato do `inventory` ainda não traz:

1. se o grupo conta no CMV e se é o grupo Preparos ("Limpeza: fora do CMV", na tela 1);
2. em quantas compras um fornecedor cobrou mais ("em 3 compras", na tela 3);
3. a última compra e a anterior de cada insumo, para quem nunca fez uma contagem completa ("Comparado com a compra anterior", na tela 9).

## 2. Escopo

**Dentro do escopo:** os campos e a função da §5.
**Fora do escopo:** contas de preço e de fornecedor (Dashboard 05).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/services/count_reads.py` | alterar | `ItemGroupRef` com `counts_in_cmv` e `is_system` |
| `backend/src/modules/inventory/services/purchase_reads.py` | alterar | `PurchaseTotal.purchases`; `RecentPurchase` e `get_recent_purchases` |
| `backend/src/modules/inventory/database/repository.py` | alterar | `get_group_refs`, `get_item_group_refs`, `PurchaseTotalRow`, `purchase_totals`; `recent_purchases` |
| `backend/src/modules/inventory/public.py`, `README.md` | alterar | Exporta `RecentPurchase` e `get_recent_purchases`; índice |
| `backend/tests/test_architecture.py` | alterar | `INVENTORY_PUBLIC_API` |
| `.agent/rules/backend-architecture.md` | alterar | §4, contrato do `inventory` |
| `backend/tests/modules/inventory/test_count_reads.py`, `test_item_group_colors.py` | alterar | As quatro construções de `ItemGroupRef` ganham os dois campos |
| `backend/tests/modules/inventory/test_recent_purchases_public.py` | criar | §10 |
| `backend/tests/modules/inventory/test_purchase_totals_public.py` | alterar | Casos 18 e 19 |

## 4. Contrato da API

Nenhuma rota.

## 5. Tipos e função pública

```python
@dataclass(frozen=True, slots=True)
class ItemGroupRef:
    id: uuid.UUID
    name: str
    color_position: int | None
    counts_in_cmv: bool  # the mark of now
    is_system: bool  # the group of the semi-prepared items (Preparos)


# PurchaseTotal gains:
    purchases: int  # how many Entradas never reversed are in priced_*


@dataclass(frozen=True, slots=True)
class RecentPurchase:
    item_id: uuid.UUID  # the newest item of the family
    unit_cost: Decimal  # R$ per base unit of item_id, 8 places
    quantity_base: Decimal
    received_at: datetime  # date of the fact


async def get_recent_purchases(
    session: AsyncSession, ctx: TenantContext
) -> dict[uuid.UUID, tuple[RecentPurchase, ...]]:
    """The two latest Entradas never reversed of each item ever bought, latest first."""
```

## 6. Especificação técnica

- `ItemGroupRef`: os campos novos são obrigatórios, como `color_position`. Quem constrói o tipo é só `count_reads.py`; o `stock_count` lê `id` e `name`.
- `PurchaseTotal.purchases`: `count(*)` com o mesmo filtro de `priced_quantity`. Somado entre as linhas da família.
- `get_recent_purchases`: ordem pela data do fato e, no empate, por `entry_number`. A consulta usa `row_number()` por insumo e traz até 2 linhas de cada; a família trocada de unidade junta as linhas, converte (`conversion.unit_cost`, `quantity_above_zero`) e fica com as 2 mais novas. Duas consultas, sem trava.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Todos os insumos comprados, sem lista de ids | O único leitor quer todos, e só na situação sem contagem |
| D2 | Função nova em vez de mudar `get_last_purchases` | Aquela segue a ordem do livro e é de Compras (Inventory 67 D3) |

## 8. Ajustes em outras specs

Nota de revisão na Inventory 66 (`ItemGroupRef`) e na 67 (`PurchaseTotal`) ao concluir.

## 9. Critérios de aceite

- [x] Casos da §10 verdes, com `test_count_reads.py`, `test_item_group_colors.py`, `test_purchase_totals_public.py` e `test_architecture.py` (só estes; a suíte completa roda no fim do lote).
- [x] `get_recent_purchases` faz o mesmo número de consultas com 3 e com 40 insumos.

## 10. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 1 | `test_count_reads.py` | Grupo comum, grupo desmarcado do CMV e Preparos | `counts_in_cmv` e `is_system` certos nas duas leituras |
| 18 | `test_purchase_totals_public.py` | Três entradas, uma estornada depois | `purchases` 2 |
| 19 | `test_purchase_totals_public.py` | Compras antes e depois da troca de unidade | Somadas na mesma linha |
| 2 | `test_recent_purchases_public.py` | Três compras | As duas mais novas, a última primeiro |
| 3 | idem | Uma compra só; insumo nunca comprado | Uma; ausente |
| 4 | idem | A última foi estornada | Valem a segunda e a terceira |
| 5 | idem | A mais nova pela data foi lançada antes | Vale a data do fato |
| 6 | idem | Uma compra na unidade antiga e uma na nova | As duas na unidade nova |
| 7 | idem | Empresa B | Nada aparece para A |
| 8 | idem | 3 e 40 insumos | Mesmo número de consultas, sem `FOR UPDATE` |
