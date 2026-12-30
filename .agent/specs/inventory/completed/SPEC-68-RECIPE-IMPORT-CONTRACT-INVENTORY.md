# Inventory 68 — Contrato para a importação de fichas: limites opcionais no produzido e catálogos

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30) |
| Camada       | Backend (FastAPI) |
| Dependências | Nenhuma em aberto (Inventory 12, 16 e 43 concluídas) |
| Bloqueia     | [Tech-spec 25](../../tech-spec/completed/SPEC-25-IMPORT-TEMPLATE-TECH-SPEC.md), [Tech-spec 26](../../tech-spec/completed/SPEC-26-IMPORT-PREVIEW-TECH-SPEC.md), [Tech-spec 27](../../tech-spec/completed/SPEC-27-IMPORT-CONFIRM-TECH-SPEC.md) |
| Referência   | [Acordo da importação](../../../docs/tech-spec/ACORDO-IMPORTACAO.md) decisões 3, 4, 11 e 12, §3 |

---

## 1. Objetivo

Dar ao módulo `recipes`, pelo `public.py`, o que a importação de fichas precisa do estoque:

1. Criar o insumo produzido **sem** estoque mínimo ou máximo (decisão 11).
2. Ler, em uma consulta cada, todos os insumos e todos os modos de conservação da empresa.

## 2. Escopo

**Dentro do escopo**
- `SemiPreparedRequest.min_stock` e `max_stock` opcionais.
- `get_item_catalog` e `get_conservation_mode_catalog`.

**Fora do escopo**
- Rota HTTP: nenhuma muda. `POST /recipes` continua exigindo os dois limites (Tech-spec 27 D2).
- Migração: as colunas já aceitam vazio (Inventory 43).
- Telas: o insumo sem limites já aparece como "limites pendentes" e o cadastro dele já aceita definir os dois (`update_item` não trava `min_stock` nem `max_stock` no produzido).

## 3. Arquivos afetados

Conferidos no código em 2026-12-30. Caminhos em `backend/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/inventory/services/semi_prepared.py` | alterar | Tipos opcionais, `_check_request` e a conversão (§6.1) |
| `src/modules/inventory/services/catalog.py` | criar | Os dois catálogos (§6.2) |
| `src/modules/inventory/database/repository.py` | alterar | `list_item_catalog` e `list_all_conservation_modes` |
| `src/modules/inventory/public.py` | alterar | Import e `__all__` dos três nomes novos |
| `src/modules/inventory/README.md` | alterar | Linha de `services/` cita `catalog` |
| `.agent/rules/backend-architecture.md` (raiz do repositório) | alterar | Contrato do `inventory` com os três nomes novos |
| `tests/test_architecture.py` | alterar | `INVENTORY_PUBLIC_API` com os três nomes |
| `tests/modules/inventory/test_inventory_public.py` | alterar | Casos 1 a 5 |
| `tests/modules/inventory/test_recipe_import_catalogs.py` | criar | Casos 6 a 10 |

Quem monta `SemiPreparedRequest` hoje (`recipes/services/recipes.py` e cinco arquivos de teste) sempre envia os dois limites: nada quebra.

## 4. Contrato da API

Sem rota nem mudança de rota.

## 5. Schemas

Nenhum schema HTTP.

## 6. Especificação técnica

### 6.1. `services/semi_prepared.py`

```python
    min_stock: Decimal | None  # None = to be defined later ("limites pendentes")
    max_stock: Decimal | None
```

`_check_request` passa a recusar, com `InventoryContractError`:

- mínimo informado e menor que zero;
- máximo informado e menor ou igual a zero;
- os dois informados e máximo menor ou igual ao mínimo.

Um limite sozinho é aceito, como em `ImportItemRequest`. Em `create_semi_prepared`, cada limite só passa por `to_base` quando informado; senão grava `NULL`.

### 6.2. `services/catalog.py`

```python
@dataclass(frozen=True, slots=True)
class ItemCatalogEntry:
    """What a spreadsheet needs to match an item by name. No balance and no cost."""

    id: uuid.UUID
    name: str
    normalized_name: str
    kind: ItemKind
    unit: Unit
    base_unit: BaseUnit
    correction_factor: Decimal  # default FC, 2 places
    is_active: bool


async def get_item_catalog(session: AsyncSession, ctx: TenantContext) -> list[ItemCatalogEntry]:
    """Every item of the company, any kind and status, by normalized name then id. One query."""


async def get_conservation_mode_catalog(session: AsyncSession, ctx: TenantContext) -> list[ConservationModeInfo]:
    """Every conservation mode of the company, active or not, by normalized name then id. One query."""
```

O repositório seleciona só as colunas do `ItemCatalogEntry`, sem carregar categoria, grupo nem saldo. `get_conservation_mode_catalog` reaproveita `_info` de `conservation_modes.py`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O catálogo traz também os inativos | A prévia precisa dizer "está inativo" em vez de "não existe" (Tech-spec 26 §6.6) |
| D2 | Sem limite de linhas | É leitura interna de uma empresa, só com colunas curtas. Cortar a lista faria um insumo existente aparecer como faltando |
| D3 | O custo não entra no catálogo | O modelo baixado sai sem custos (decisão 3); quem precisa de custo usa `get_stock_items` |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] O insumo produzido é criado sem nenhum limite, só com o mínimo ou só com o máximo.
- [x] Um limite inválido continua recusado com `InventoryContractError`.
- [x] Cada catálogo faz uma consulta e só devolve dados da empresa do contexto.
- [x] Nenhuma migração criada (`uv run alembic check` sem diferença).
- [x] Suíte completa do backend verde.

## 10. Casos de teste

**`test_inventory_public.py`**

1. Criar sem mínimo e sem máximo: as duas colunas ficam `NULL` e o insumo conta em `pending_limits` do resumo.
2. Criar só com o mínimo, e só com o máximo: o outro fica `NULL`; o informado vai na unidade-base.
3. Máximo igual ao mínimo, mínimo negativo e máximo zero: `InventoryContractError`.
4. Os dois informados: mesmo resultado de hoje (regressão).
5. Depois de criado sem limites, `PATCH /inventory/items/{id}` com os dois grava os valores.

**`test_recipe_import_catalogs.py`**

6. `get_item_catalog` traz insumo comum, produzido e inativo, na ordem do nome normalizado.
7. Insumo da empresa B não aparece para a empresa A.
8. `get_conservation_mode_catalog` traz ativos e inativos com prazo padrão e teto.
9. Modo da empresa B não aparece para a empresa A.
10. Com 30 insumos, cada catálogo faz uma consulta só.
