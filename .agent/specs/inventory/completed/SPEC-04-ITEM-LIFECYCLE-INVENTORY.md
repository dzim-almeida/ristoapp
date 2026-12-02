# Inventory 04 — Ciclo de vida do insumo, embalagens e histórico

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-08) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 02 |
| Bloqueia     | Inventory 08 |
| Referência   | [acordo do `inventory`](../../../docs/inventory/ACORDO.md) decisões 3, 9, 12, 16, 17, 19, 20; plano do time ([`README.md`](../../../docs/inventory/README.md)) §4, §7 e §8 |

> **Revisão 1 (2026-10-08) — implementação:** (1) **`PackageOut` fica em `schemas/items.py`** (aprovado pelo usuário): movê-lo para `schemas/packages.py` criaria import circular, porque o `packages.py` usa `Unit`, `UnitQuantity` e `PackageName` do `items.py`. O `packages.py` nasce só com os requests. (2) A base comum do cadastro e da troca de unidade é a classe `UnitDependentRequest` (§5: "mixin ou funções compartilhadas"). (3) `repository.delete_item` usa `DELETE` direto em vez de `session.delete`: com as embalagens carregadas, o ORM tentaria mexer nelas antes do insumo. (4) Na troca de unidade base, embalagem nova com o nome de uma antiga mantida inativa responde `409 PACKAGE_ALREADY_EXISTS` com `field: "packages.{i}.name"` (caso não previsto; mesmo código do §4.7). (5) Os casos 55 e 56 rodam com `commit` real (fixture `committed_company`, também usada na concorrência): dentro da transação única do `db_session` todos os registros têm o mesmo `created_at` e a ordem "mais recentes primeiro" não aparece. (6) **Bug da Inventory 02 corrigido aqui:** `sku` e `description` com `null` explícito respondiam `500`, porque o `StringConstraints` valia para a união com `None`; a restrição ficou só no ramo `str`, com teste de regressão em `test_items_create.py`.

> **Revisão 2 (2026-10-13) — ADR-001 (Inventory 09):** `PATCH /items/{item_id}/valuation-method` foi removida (responde o `404` padrão) e os casos 18 e 19 saíram de `test_items_update.py`.

> **Revisão 3 (2026-10-22) — Fichas técnicas (Inventory 11):** `PATCH /items/{item_id}` aceita `correction_factor` (não nulo), auditado como os outros campos; o `kind` não é editável.

> **Revisão 4 (2026-10-22) — Fichas técnicas (Inventory 12):** nome, status, troca de unidade base e embalagens de insumo semi-preparado recusados com `409 SEMI_PREPARED_MANAGED_BY_RECIPE`; exclusão de insumo referenciado por uma ficha recusada com `409 ITEM_IN_USE`; a auditoria da exclusão e o `DELETE` passam a ficar no mesmo savepoint.

> **Revisão 5 (2026-10-29) — Reservas (Inventory 14):** insumo com reserva de produção (em qualquer status) deixa de ser recém-criado: troca de unidade base e exclusão recusadas com `409 ITEM_NOT_NEWLY_CREATED` (Inventory 14 D3).

> **Revisão 6 (2026-11-19) — Insumo de revenda (Inventory 24):** `is_resale` no cadastro, na edição e na lista (com filtro); semi-preparado nunca (`CHECK resale_only_raw` e `422 RESALE_NOT_ALLOWED`).

> **Revisão 7 (2026-12-02):** [Inventory 27](./SPEC-27-SETTINGS-THRESHOLDS-INVENTORY.md): o nível "crítico" do estoque e o "vence em breve" dos lotes vêm dos parâmetros vigentes da empresa (`settings.public.get_parameters`, lidos uma vez por caso de uso). As constantes `CRITICAL_RATIO` e `EXPIRING_SOON_HOURS` saíram; sem parâmetros confirmados, os valores são os de antes (50% do mínimo e 24 h).

---

## 1. Objetivo

Completar o ciclo de vida do insumo (plano §7) e o que acontece depois do cadastro:

- **Edição dos dados cadastrais.** Inclui mínimo, máximo e a unidade de exibição dentro da mesma grandeza.
- **Troca da regra de valoração.** Só o admin.
- **Inativação e reativação.**
- **Troca de unidade base.** Só para insumo recém-criado, por estorno e novo saldo inicial (decisão 12).
- **Exclusão física.** Só para insumo recém-criado, com snapshot na auditoria.
- **Embalagens:** cadastrar, editar, inativar, reativar e excluir as sem uso.
- **Histórico de alterações do insumo** (auditoria), com as alterações das embalagens dele.

Todas as operações que dependem do livro-razão ou das embalagens travam o insumo (decisão 20), com teste de concorrência real.

## 2. Escopo

**Dentro do escopo**
- As 9 rotas do acordo §4.2 e §4.3 que faltam (§4).
- `is_newly_created` no `ItemOut`.
- Teste de concorrência e limpeza de dados commitados com o log somente-inserção.

**Fora do escopo**
- Alterar quantidade ou custo inicial pelo formulário: o plano §7 proíbe. Correção é lançamento de ajuste, no motor transacional.
- Tela de detalhe: Inventory 08.

---

## 3. Arquivos afetados

```
backend/src/modules/inventory/
├── errors.py                    # ALTERAR — códigos novos (§4.10)
├── schemas/items.py             # ALTERAR — requests de edição, troca, status; is_newly_created (§5)
├── schemas/packages.py          # CRIAR — requests e PackageOut movido de items.py (§5)
├── schemas/history.py           # CRIAR — HistoryEntryOut (§5)
├── routers/items.py             # ALTERAR — 5 rotas de insumo + histórico (§6.8)
├── routers/packages.py          # CRIAR — 4 rotas de embalagem (§6.8)
├── services/items.py            # ALTERAR — update, valuation, status, base unit change, delete (§6.2 a §6.5)
├── services/packages.py         # CRIAR — §6.6
├── services/history.py          # CRIAR — §6.7
└── database/repository.py       # ALTERAR — §6.1
backend/src/main.py              # ALTERAR — registra o router de embalagens
backend/tests/modules/inventory/
├── conftest.py                  # ALTERAR — purge_company (§10)
├── test_items_update.py         # CRIAR — edição, regra, status
├── test_items_base_unit.py      # CRIAR — troca de unidade base
├── test_items_delete.py         # CRIAR
├── test_packages.py             # CRIAR
├── test_items_history.py        # CRIAR
└── test_items_concurrency.py    # CRIAR — exclusão × troca de unidade (commits reais)
```

- `PackageOut` sai de `schemas/items.py` para `schemas/packages.py`; `items.py` passa a importá-lo. O formato não muda.
- Depende das **notas de revisão** propostas por esta spec para a Inventory 01 (revisão 2) e a Inventory 02 (revisão 1): colunas `item_id` e `entity_name` no log de auditoria (§8). Sem elas, o histórico do insumo não alcança as embalagens excluídas.
- **Testes existentes que mudam:** os da Inventory 02 que comparam o `ItemOut` campo a campo (casos 28 e 49) ganham `is_newly_created`.

---

## 4. Contrato da API

Prefixo `/api/v1/inventory`, `Authorization: Bearer`, `Cache-Control: no-store`.

Papéis:
- **Escrita** (todas, menos a troca de regra): admin e estoquista (`InventoryWriterContext`).
- **Troca de regra de valoração:** só admin (decisão 16).
- **Histórico:** todos os papéis.

Insumo ou embalagem inexistente ou de outra empresa: `404 ITEM_NOT_FOUND` / `PACKAGE_NOT_FOUND`.

Toda rota de alteração devolve o insumo inteiro (`ItemOut`, Inventory 02 §4.3) já alterado, menos os `DELETE` (`204`). Quando nada muda (mesmos valores), a resposta é `200` sem auditoria.

### 4.1. `ItemOut` ganha `is_newly_created`

`true` quando todos os lançamentos do insumo são `initial_balance` ou `reversal`, ou quando não há lançamento (decisão 12). A tela usa o campo para mostrar "Excluir" e "Trocar unidade base".

### 4.2. `PATCH /items/{item_id}` — dados cadastrais

```json
{
  "name": "Milho verde em conserva",
  "sku": null,
  "category_id": "…",
  "description": "Peso drenado.",
  "unit": "g",
  "min_stock": "4000",
  "max_stock": "25000"
}
```

| Regra | Detalhe |
|-------|---------|
| Parcial | Todos opcionais, pelo menos um. `sku` e `description` aceitam `null` para limpar |
| `min_stock` e `max_stock` | **Sempre juntos** (o schema exige os dois ou nenhum), na unidade `unit` enviada ou, sem ela, na unidade atual; `max_stock > min_stock` |
| `unit` | Só da mesma grandeza (`kg` ↔ `g`, `l` ↔ `ml`). Outra grandeza: `422 UNIT_NOT_ALLOWED`, `field: "unit"`, "Para mudar de grandeza, use a troca de unidade base." Mudar só a unidade não altera mínimo e máximo na base |
| `category_id` | Categoria da empresa (`404 CATEGORY_NOT_FOUND`); trocar para uma inativa: `422 CATEGORY_INACTIVE`. Manter a atual, mesmo inativa, é permitido |
| `name`, `sku` | Mesmas validações e `409` do cadastro (Inventory 02 §4.2), sem contar o próprio insumo |
| Insumo inativo | Pode ser editado (plano §7: "Sempre") |

Auditoria `update` com o diff dos campos alterados (mínimo e máximo na base).

### 4.3. `PATCH /items/{item_id}/valuation-method` — só admin

```json
{ "valuation_method": "last_purchase" }
```

Muda o valor do estoque na hora, sem lançamento (plano §5). Auditoria `update` com `{"valuation_method": {"from": "moving_average", "to": "last_purchase"}}`. Estoquista e cozinheiro: `403 FORBIDDEN_ROLE`.

### 4.4. `PATCH /items/{item_id}/status`

```json
{ "is_active": false }
```

Auditoria `deactivate` ou `reactivate`. Saldo e histórico ficam intactos (plano §7).

### 4.5. `POST /items/{item_id}/base-unit-change`

Troca a grandeza do insumo (por exemplo, `g` → `un`), só com o insumo **recém-criado** e **ativo**. O corpo repete a parte do cadastro que depende da unidade, porque os valores antigos perdem o sentido (plano §7):

```json
{
  "unit": "un",
  "min_stock": "10",
  "max_stock": "60",
  "packages": [ { "name": "Caixa", "factor": { "quantity": "12", "unit": "un" } } ],
  "initial_stock": { "quantity": "2", "package_index": 0 },
  "initial_cost": { "total_value": "96.00" }
}
```

Validações dos campos: as mesmas do cadastro (Inventory 02 §4.2 e §5).

| Situação | Resposta |
|----------|----------|
| Sucesso | `200` com o `ItemOut` na unidade nova |
| `unit` da **mesma** grandeza da base atual | `422 UNIT_NOT_ALLOWED`, `field: "unit"`, "A unidade nova é da mesma grandeza. Use a edição do insumo." |
| Insumo com lançamento além de saldo inicial e estorno | `409 ITEM_NOT_NEWLY_CREATED` |
| Insumo inativo | `409 ITEM_INACTIVE` |
| Quantidade > 0 sem custo; unidade ou embalagem incompatível | `422 INITIAL_COST_REQUIRED`; `422 UNIT_NOT_ALLOWED` (como no cadastro) |

O que acontece está no §6.4.

### 4.6. `DELETE /items/{item_id}`

`204`. Só para insumo recém-criado (ativo ou inativo). Senão: `409 ITEM_NOT_NEWLY_CREATED`. Exclusão física em cascata das embalagens e dos lançamentos (a exceção do trigger, Inventory 02 §6.4), com o snapshot completo na auditoria (§6.5).

### 4.7. Embalagens

| Método e rota | Corpo | Sucesso | Regras |
|---------------|-------|---------|--------|
| `POST /items/{item_id}/packages` | `{ "name", "factor": { "quantity", "unit" } }` | `201` com `ItemOut` | Unidade da grandeza do insumo (`422 UNIT_NOT_ALLOWED`, `field: "factor.unit"`); nome único no insumo, inativas incluídas (`409 PACKAGE_ALREADY_EXISTS`, `field: "name"`); até 20 por insumo (`409 PACKAGE_LIMIT_REACHED`) |
| `PATCH /items/{item_id}/packages/{package_id}` | `{ "name"?, "factor"? }`, pelo menos um | `200` com `ItemOut` | Mesmas regras. O fator novo vale só para lançamentos futuros: cada lançamento guarda o fator aplicado (plano §4) |
| `PATCH /items/{item_id}/packages/{package_id}/status` | `{ "is_active": bool }` | `200` com `ItemOut` | Embalagem inativa não aparece para lançamentos novos |
| `DELETE /items/{item_id}/packages/{package_id}` | — | `204` | Só sem uso: com lançamento, `409 PACKAGE_IN_USE` ("Esta embalagem já foi usada em lançamentos. Inative-a.") |

Embalagem de outro insumo, mesmo da mesma empresa, é `404 PACKAGE_NOT_FOUND`. Embalagens podem ser mexidas com o insumo inativo: são dado cadastral.

### 4.8. `GET /items/{item_id}/history` — todos os papéis

| Parâmetro | Padrão | Regra |
|-----------|--------|-------|
| `page`, `page_size` | `1`, `20` | `PaginationParams` |

Resposta `200`: `PaginatedResponse[HistoryEntryOut]`, do mais recente para o mais antigo. Traz os registros do insumo **e** das embalagens dele, inclusive as já excluídas:

```json
{
  "id": "…",
  "entity_type": "package",
  "entity_id": "…",
  "entity_name": "Lata",
  "action": "update",
  "changes": { "factor": { "from": "1200.0000", "to": "1250.0000" } },
  "actor_name": "Beatriz Helena Lima",
  "created_at": "2026-10-07T14:12:00Z"
}
```

Insumo excluído não tem histórico por esta rota (`404`): o snapshot fica no log, para consulta direta no banco.

### 4.9. Ordem das rotas

No `routers/items.py`:
1. `/items`, `/items/summary`, `/items/similar`;
2. `POST /items`;
3. `/items/{item_id}`;
4. `/items/{item_id}/history`, `/valuation-method`, `/status`, `/base-unit-change`.

As rotas de embalagem ficam em `routers/packages.py`.

### 4.10. Códigos de erro novos

| Código | Status | Mensagem (tela) | `field` |
|--------|--------|-----------------|---------|
| `ITEM_NOT_NEWLY_CREATED` | `409` | "Este insumo já tem movimentações. Ele só pode ser inativado." | — |
| `ITEM_INACTIVE` | `409` | "Este insumo está inativo. Reative-o antes de continuar." | — |
| `PACKAGE_NOT_FOUND` | `404` | "Embalagem não encontrada." | — |
| `PACKAGE_ALREADY_EXISTS` | `409` | "Este insumo já tem uma embalagem com este nome." | `name` |
| `PACKAGE_IN_USE` | `409` | "Esta embalagem já foi usada em lançamentos. Inative-a." | — |
| `PACKAGE_LIMIT_REACHED` | `409` | "Limite de 20 embalagens por insumo atingido." | — |

`PACKAGE_LIMIT_REACHED` é novo em relação ao acordo §4.4: o cadastro já limita a 20 (Inventory 02), e a rota de embalagem precisa do mesmo limite.

---

## 5. Schemas

```python
# schemas/items.py
class UpdateItemRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: ItemName | None = None
    sku: SkuText | None = None              # explicit null clears it
    category_id: uuid.UUID | None = None
    description: DescriptionText | None = None  # explicit null clears it
    unit: Unit | None = None
    min_stock: Quantity | None = None
    max_stock: Quantity | None = None

    # model validators: at least one field sent (model_fields_set); min_stock and max_stock
    # both or neither (field max_stock); when both, max_stock > min_stock;
    # name and category_id cannot be null


class UpdateValuationMethodRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    valuation_method: ValuationMethod


class UpdateItemStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: StrictBool


class BaseUnitChangeRequest(BaseModel):
    """The unit-dependent part of CreateItemRequest, with the same validators."""

    model_config = ConfigDict(extra="forbid")

    unit: Unit
    min_stock: Quantity
    max_stock: Quantity
    packages: Annotated[list[PackageRequest], Field(max_length=PACKAGES_PER_ITEM_MAX)] = []
    initial_stock: InitialStockRequest
    initial_cost: InitialCostRequest | None = None


# ItemOut gains:
#     is_newly_created: bool


# schemas/packages.py
class CreatePackageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PackageName
    factor: UnitQuantity


class UpdatePackageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PackageName | None = None
    factor: UnitQuantity | None = None
    # model validator: at least one; neither can be null


class UpdatePackageStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: StrictBool


# schemas/history.py
class HistoryEntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    entity_type: AuditEntityType
    entity_id: uuid.UUID
    entity_name: str
    action: AuditAction
    changes: dict[str, dict[str, Any]] | None
    actor_name: str
    created_at: datetime
```

- O `CreateItemRequest` (Inventory 02) e o `BaseUnitChangeRequest` usam os mesmos `model_validator`. Na implementação, eles ficam num mixin ou em funções compartilhadas, para não duplicar a regra.
- `PackageName`, `UnitQuantity`, `Quantity`, `InitialStockRequest` e `InitialCostRequest` são os da Inventory 02. `SkuText` e `DescriptionText` são os tipos de `sku` e `description` do cadastro, extraídos com nome.

---

## 6. Especificação técnica

### 6.1. `database/repository.py`

| Função | O que faz |
|--------|-----------|
| `get_item(..., for_update=True)` (Inventory 02) | Trava o insumo. Ponto de entrada de **toda** escrita desta spec (decisão 20) |
| `movement_types(session, *, company_id, item_id) -> set[str]` | Tipos distintos de lançamento do insumo |
| `current_initial_balance(session, *, company_id, item_id) -> StockMovement \| None` | O `initial_balance` mais recente (maior `entry_number`) sem estorno apontando para ele |
| `get_package(session, *, company_id, item_id, package_id) -> InventoryItemPackage \| None` | Por id, insumo **e** empresa |
| `count_packages(session, *, company_id, item_id) -> int` | Para o limite de 20 |
| `delete_package(session, package)`, `delete_item(session, item)` | `delete` + `flush` |
| `list_item_history(session, *, company_id, item_id, params) -> tuple[list[InventoryAuditLog], int]` | `item_id` (coluna da revisão 2 da Inventory 01) e empresa; ordem `created_at DESC, id DESC` |

**Recém-criado:** `movement_types(...) <= {"initial_balance", "reversal"}`. O conjunto vazio também conta. Calculado no service, depois de travar o insumo.

### 6.2. `update_item`

1. Trava o insumo (`404` se não houver).
2. Se veio `unit`, ela precisa ser da mesma grandeza (`units.base_unit_of(unit) == item.base_unit`). Senão, `UNIT_NOT_ALLOWED`.
3. Se veio `category_id` diferente da atual, valida a categoria como no cadastro, com `FOR SHARE`.
4. Nome e SKU: mesmas checagens e capturas de corrida do cadastro, excluindo o próprio id.
5. Mínimo e máximo, quando vierem, são convertidos com o fator da unidade final (`unit` enviada ou a atual).
6. Calcula o diff sobre `name`, `sku`, `category_id`, `description`, `unit`, `min_stock`, `max_stock` (base, como string). Diff vazio: devolve o `ItemOut` sem gravar.
7. Grava, audita `update`, faz `commit`, faz `refresh` do `updated_at` (Inventory 01 §6.7) e devolve o `ItemOut`.

### 6.3. `set_valuation_method` e `set_item_status`

Travam o insumo, devolvem sem gravar se o valor for o mesmo, gravam, auditam (`update` / `deactivate` / `reactivate`), fazem `commit` e `refresh` e devolvem o `ItemOut`.

### 6.4. `change_base_unit`

Uma transação, com o insumo travado do começo ao fim:

1. **Pré-condições.**
   - O insumo está ativo (`ITEM_INACTIVE`).
   - O insumo é recém-criado (`ITEM_NOT_NEWLY_CREATED`).
   - `base_unit_of(payload.unit) != item.base_unit` (`UNIT_NOT_ALLOWED`).
   - As unidades das embalagens e do estoque são compatíveis com a base **nova**.
   - Há custo quando a quantidade é > 0.
2. **Estorno.** Se existir `current_initial_balance`, grava um `reversal` com:
   - `reversal_of_id` apontando para ele;
   - `input_quantity`, `quantity` e `total_value` com sinal invertido;
   - `input_unit`/`package_id` e `applied_factor` copiados;
   - `unit_cost` copiado;
   - `average_cost_after = NULL`, porque o saldo na base antiga volta a zero.

   A linha original fica intacta (plano §7).
3. **Embalagens antigas.** As usadas por algum lançamento são inativadas (auditoria `deactivate`). As outras são apagadas (auditoria `delete` com snapshot).
4. **Insumo.** Grava `base_unit`, `unit`, `min_stock` e `max_stock` novos (base nova). Auditoria `update` com o diff desses quatro campos.
5. **Embalagens novas.** Grava cada uma, com auditoria `create`.
6. **Novo saldo inicial.** Só com quantidade > 0, como no cadastro (Inventory 02 §6.7.1, passo 7). O saldo na base nova é zero, então `average_cost_after` é o custo da entrada.
7. **Fim.** `commit`, log `inventory_item_base_unit_changed company_id=… item_id=… user_id=… from=… to=…`, e devolve o `ItemOut`.

**Por que a soma continua certa.** O saldo é `SUM(quantity)` sobre todos os lançamentos, mesmo de bases diferentes. O par original + estorno soma zero, então só o novo saldo conta. O "última compra" ignora o original, que tem estorno, e o estorno, que não é compra. O custo médio é o `average_cost_after` do último lançamento.

**Segunda troca.** O `current_initial_balance` é o saldo inicial mais recente sem estorno, então a regra se repete sem casos especiais. O insumo continua recém-criado, porque só tem `initial_balance` e `reversal`.

### 6.5. `delete_item`

1. Trava o insumo e exige que seja recém-criado (`ITEM_NOT_NEWLY_CREATED`).
2. Grava a auditoria `delete` **antes** do `DELETE`, com `changes` contendo o snapshot:
   - os campos do insumo, como no `create` da Inventory 02;
   - `packages`: lista com `id`, `name`, `factor` e `is_active` de cada embalagem;
   - `movements`: lista com `id`, `movement_type`, `input_quantity`, `input_unit`, `package_id`, `applied_factor`, `quantity`, `total_value` e `unit_cost` de cada lançamento.

   Tudo como string ou `null`, cada valor no formato `{"from": valor, "to": null}`. O plano §7 pede "snapshot completo do insumo e do lançamento".
3. Apaga o insumo. O cascade apaga embalagens e lançamentos, e o trigger permite porque o insumo já não existe (conferido na Inventory 02 §6.4).
4. `commit` e log `inventory_item_deleted`.

As embalagens apagadas pelo cascade não ganham registros próprios: o snapshot do insumo já as contém.

### 6.6. `services/packages.py`

| Caso de uso | Regra |
|-------------|-------|
| `create_package` | Trava o insumo. Valida a unidade e o limite de 20. Grava; a corrida em `uq_inventory_item_packages_item_normalized_name` vira `PACKAGE_ALREADY_EXISTS`. Audita `create` |
| `update_package` | Trava o insumo e lê a embalagem (`404`). Valida nome e fator como no `create`. Sem mudança: devolve sem gravar. Audita `update` com o diff (fator na base, como string) |
| `set_package_status` | Trava o insumo. Mesmo estado: devolve sem gravar. Audita `deactivate`/`reactivate` |
| `delete_package` | Trava o insumo. Embalagem usada: `PACKAGE_IN_USE`. Audita `delete` com snapshot e apaga. A FK `NO ACTION` também barra; o `IntegrityError` com a FK de `package_id` vira `PACKAGE_IN_USE` |

Todos devolvem o `ItemOut` do insumo depois do `commit`, menos o `delete` (`204`).

### 6.7. `services/history.py`

`list_history(session, ctx, item_id, params)`:
1. Confere que o insumo existe na empresa (`404 ITEM_NOT_FOUND`).
2. Lista os registros com `item_id` igual ao insumo.

Para o cozinheiro também: o log de auditoria não guarda valores em R$ do insumo vivo. O único registro com custo é o snapshot de exclusão, que esta rota nunca alcança.

### 6.8. Routers

- `routers/items.py` ganha `PATCH /items/{item_id}`, `PATCH /items/{item_id}/valuation-method` (`AdminContext`), `PATCH /items/{item_id}/status`, `POST /items/{item_id}/base-unit-change`, `DELETE /items/{item_id}` e `GET /items/{item_id}/history` (`CurrentContext`).
- `routers/packages.py`: as 4 rotas do §4.7, com `InventoryWriterContext`.
- `main.py` registra o router de embalagens.

---

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `min_stock` e `max_stock` sempre juntos no `PATCH` | O schema valida `max > min` sem consultar o banco, e a tela sempre envia os dois |
| D2 | Troca de unidade base com corpo completo da parte que depende da unidade | Plano §7: quantidade, custo e embalagens precisam ser reinformados |
| D3 | Troca de unidade base só com insumo ativo; exclusão vale para ativo ou inativo | Inativo não recebe lançamento (plano §7); excluir não lança nada |
| D4 | Embalagens antigas na troca: apaga as sem uso e inativa as usadas | Decisão 12; as usadas são referenciadas pelo estorno |
| D5 | Exclusão de insumo com snapshot único (insumo + embalagens + lançamentos) | Um registro conta a história completa do que foi apagado |
| D6 | `PACKAGE_LIMIT_REACHED` com 20 embalagens | Mesmo limite do cadastro |
| D7 | Histórico do insumo pela coluna `item_id` do log (revisão 2 da Inventory 01) | Alcança embalagens já excluídas, sem procurar dentro do JSON |
| D8 | Histórico visível ao cozinheiro | Decisão 16 (ver histórico: todos); não há valor em R$ no que a rota devolve |
| D9 | Respostas de alteração de embalagem devolvem o insumo inteiro | A tela de detalhe atualiza tudo de uma vez (saldo, embalagens, `in_use`) |

---

## 8. Ajustes em outras specs

Notas de revisão a aplicar **antes** de implementar a Inventory 01 (as três specs estão em backlog, nada implementado):

- **Inventory 01, revisão 2 — log de auditoria ligado ao insumo:**
  - `InventoryAuditLog` ganha `item_id UUID NULL` (sem FK, como `entity_id`), preenchido com o próprio insumo (`entity_type = item`) ou com o insumo dono (`package`); fica `NULL` para categoria.
  - Ganha também `entity_name VARCHAR(120) NOT NULL`: o nome da entidade no momento da ação (categoria, insumo ou embalagem), para o histórico mostrar "Lata" mesmo depois da exclusão.
  - O índice `ix_inventory_audit_logs_entity` dá lugar a `ix_inventory_audit_logs_item` (`company_id`, `item_id`, `created_at`), o único usado por uma leitura.
  - `audit.record` ganha os parâmetros `item_id` e `entity_name`. As categorias passam `item_id=None` e `entity_name` com o nome atual (na exclusão, o nome apagado).
  - Casos 08 e 09 inserem os campos novos.
- **Inventory 02, revisão 1:** o `create_item` passa `item_id` e `entity_name` nos registros de insumo e de embalagem.
- **Inventory 02:** casos 28 e 49 passam a esperar `is_newly_created`.

---

## 9. Critérios de aceite

- [x] As 9 rotas seguem o §4: papéis, `404` por empresa, validações, códigos e respostas.
- [x] Toda escrita trava o insumo antes de ler o estado do livro-razão ou das embalagens.
- [x] A troca de unidade base deixa a linha original intacta, grava o estorno e o novo saldo, trata as embalagens antigas e devolve saldo, custo e nível certos na unidade nova; uma segunda troca funciona igual.
- [x] A exclusão só vale para recém-criado e deixa o snapshot completo no log; nada sobra de embalagens e lançamentos.
- [x] O histórico traz insumo e embalagens (inclusive excluídas), mais recentes primeiro, para os três papéis.
- [x] Alterações sem mudança não gravam nem auditam.
- [x] O teste de concorrência passa com a trava e **falha sem ela** (prova da skill `tdd` §5.1).
- [x] A limpeza dos testes com `commit` não deixa dados no banco de testes.
- [x] Suíte completa verde.

## 10. Casos de teste

**Fixtures.** As das Inventory 01 a 03, mais `created_item` (cadastrado pela rota, com Lata 1,2 kg e 10 latas por R$ 129,00, como no exemplo da Inventory 02).

**Limpeza dos testes com `commit` (`purge_company`).** O log de auditoria recusa `DELETE`. A limpeza, que roda numa transação própria:
1. faz `ALTER TABLE inventory_audit_logs DISABLE TRIGGER USER`;
2. apaga os registros de auditoria, os insumos (cascade) e as categorias da empresa;
3. faz `ENABLE TRIGGER USER`;
4. faz `commit`;
5. apaga usuários e empresa, como no `team`.

O dono da tabela pode desligar os próprios triggers (conferido na Inventory 01 §6.3). O comando só existe no código de teste.

### 10.1. `test_items_update.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 01 | `PATCH /items/{id}` com cozinheiro; sem token | `403`; `401` |
| 02 | Estoquista troca nome, SKU, descrição e categoria | `200` com os valores novos; auditoria `update` com o diff dos quatro |
| 03 | `{"unit": "g"}` num insumo `kg` com mínimo 5 kg | `200`; `unit = "g"`, `min_stock = "5000.000"`; base inalterada; diff só de `unit` |
| 04 | `{"unit": "un"}` num insumo de base `g` | `422 UNIT_NOT_ALLOWED`, `field = "unit"` |
| 05 | `{"min_stock": "2"}` sem `max_stock` | `422 VALIDATION_ERROR` |
| 06 | `{"min_stock": "2", "max_stock": "2"}` | `422 VALIDATION_ERROR` |
| 07 | `{"unit": "g", "min_stock": "2000", "max_stock": "20000"}` | Mínimo e máximo interpretados em `g` |
| 08 | `{}` | `422` |
| 09 | `{"sku": null}` e `{"description": null}` | Limpam os campos |
| 10 | `{"name": null}` ou `{"category_id": null}` | `422` |
| 11 | Nome ou SKU de outro insumo | `409 ITEM_ALREADY_EXISTS` / `SKU_ALREADY_EXISTS` |
| 12 | Mesmo nome com outra grafia ("milho EM conserva") | `200`, nome trocado |
| 13 | Categoria inativa nova; manter a atual que foi inativada | `422 CATEGORY_INACTIVE`; `200` |
| 14 | Categoria de B | `404 CATEGORY_NOT_FOUND` |
| 15 | Mesmos valores atuais | `200`, nenhuma auditoria nova |
| 16 | Insumo inativo | Edição aceita |
| 17 | Insumo de B; id inexistente | `404 ITEM_NOT_FOUND` |
| 18 | `PATCH /valuation-method` com admin | `200`; `current_cost` e `stock_value` pela regra nova; auditoria com o diff |
| 19 | `PATCH /valuation-method` com estoquista e cozinheiro | `403 FORBIDDEN_ROLE` |
| 20 | `PATCH /status` `false`, depois `true` | `200`; auditoria `deactivate` e `reactivate` |
| 21 | `PATCH /status` com o estado atual; com `"false"` (string) | `200` sem auditoria; `422` |
| 22 | `is_newly_created` após o cadastro, com saldo zero e com uma `purchase` direta | `true`, `true`, `false` |

### 10.2. `test_items_base_unit.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 23 | Corpo do §4.5 no insumo "Milho em conserva" | `200`; `unit = "un"`, `base_unit = "un"`, `stock = "24.000"` (2 caixas × 12), `current_cost = "4.0000"`, `stock_value = "96.00"`, `is_newly_created = true`; Lata inativa (usada no saldo inicial), Caixa antiga apagada, Caixa nova ativa |
| 24 | Livro-razão depois do 23 | Três lançamentos por `entry_number`: o `initial_balance` original intacto; o `reversal` com `reversal_of_id`, `quantity = -12000.0000`, `total_value = -129.00`, `package_id` da Lata e `average_cost_after` nulo; o novo `initial_balance` em `un` |
| 25 | Auditoria do 23 | `update` do insumo (base, unidade, mínimo, máximo), `deactivate` da Lata, `delete` da Caixa antiga, `create` da Caixa nova, todos com `item_id` do insumo |
| 26 | Segunda troca (`un` → `ml`) | Estorna o saldo do 23, não o original; saldo e custo da terceira base corretos |
| 27 | Troca com `initial_stock.quantity = "0"` | Estorno feito, nenhum saldo novo; `stock = "0.000"`, `current_cost = null` |
| 28 | Insumo cadastrado com estoque zero (sem lançamento) | Troca sem estorno |
| 29 | Insumo com `purchase` direta | `409 ITEM_NOT_NEWLY_CREATED`; nada muda |
| 30 | Insumo inativo | `409 ITEM_INACTIVE` |
| 31 | `unit` da mesma grandeza (`g` num insumo `kg`) | `422 UNIT_NOT_ALLOWED` |
| 32 | Embalagem nova em `kg` para a base nova `un`; quantidade > 0 sem custo | `422 UNIT_NOT_ALLOWED`; `422 INITIAL_COST_REQUIRED`; nada gravado |
| 33 | Cozinheiro | `403` |
| 34 | `last_purchase` depois do 23 | Custo do novo saldo inicial (o original está estornado) |

### 10.3. `test_items_delete.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 35 | `DELETE` de insumo recém-criado com saldo e duas embalagens | `204`; insumo, embalagens e lançamentos sumiram; `GET` dá `404` |
| 36 | Auditoria do 35 | Um `delete` com o snapshot do §6.5 (campos, `packages`, `movements`), `entity_name` do insumo e `item_id` do insumo |
| 37 | `DELETE` depois de uma troca de unidade base | `204`; os três lançamentos apagados |
| 38 | Insumo inativo recém-criado | `204` |
| 39 | Insumo com `purchase` direta | `409 ITEM_NOT_NEWLY_CREATED`; nada apagado |
| 40 | Cozinheiro; insumo de B | `403`; `404` |
| 41 | Categoria do insumo excluído | Pode ser excluída em seguida (`item_count` volta a 0) |

### 10.4. `test_packages.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 42 | `POST /packages` "Fardo" com 6 kg num insumo `kg` | `201`; `ItemOut` com a embalagem (`factor = "6000.0000"`, `in_use = false`); auditoria `create` |
| 43 | Unidade `un` num insumo `kg`; nome "LATA" já existente (inativo incluído) | `422 UNIT_NOT_ALLOWED`; `409 PACKAGE_ALREADY_EXISTS` |
| 44 | 21ª embalagem | `409 PACKAGE_LIMIT_REACHED` |
| 45 | `PATCH` do fator da Lata (usada) para 1,25 kg | `200`; `factor = "1250.0000"`; o lançamento antigo continua com `applied_factor = 1200.0000`; o saldo não muda |
| 46 | `PATCH` sem campos; com o mesmo nome e fator | `422`; `200` sem auditoria |
| 47 | `PATCH /status` da Lata | Inativa; auditoria `deactivate` |
| 48 | `DELETE` da Caixa (sem uso) | `204`; auditoria `delete` com snapshot |
| 49 | `DELETE` da Lata (usada) | `409 PACKAGE_IN_USE` |
| 50 | Contagem de uso contornada (`monkeypatch`) com a Lata usada | `409 PACKAGE_IN_USE` vindo da FK |
| 51 | Embalagem de outro insumo da mesma empresa; de B | `404 PACKAGE_NOT_FOUND` |
| 52 | Cozinheiro nas 4 rotas | `403` |
| 53 | Embalagem em insumo inativo | Aceito |

### 10.5. `test_items_history.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 54 | Histórico do `created_item` | `create` do insumo e da Lata, com `entity_name`, `actor_name` e `changes` |
| 55 | Edição, troca de regra, nova embalagem e exclusão dela | Todos os registros, mais recentes primeiro; o `delete` da embalagem com `entity_name` dela |
| 56 | Cozinheiro | `200` com os mesmos registros |
| 57 | Paginação (`page_size=2`) | `meta` correto |
| 58 | Insumo de B; insumo excluído | `404 ITEM_NOT_FOUND` |
| 59 | Registros de outro insumo e de categorias | Não aparecem |

### 10.6. `test_items_concurrency.py`

Sessões reais (`async_sessionmaker(db_engine)`), `commit` de verdade e `purge_company` no fim (skill `tdd` §5.1). Um `monkeypatch` no `repository.get_item` faz a **primeira** chamada com `for_update=True` segurar a trava por 0,3 s.

| # | Cenário | Esperado |
|---|---------|----------|
| 60 | Troca de unidade base segura a trava; a exclusão chega logo depois | A troca termina; a exclusão espera, encontra o insumo ainda recém-criado e apaga; no fim não sobra insumo, embalagem nem lançamento |
| 61 | Exclusão segura a trava; a troca chega logo depois | A exclusão termina; a troca espera e recebe `404 ITEM_NOT_FOUND`; nada fica gravado da troca |
| 62 | Duas trocas de unidade base simultâneas para `un` | Uma `200`; a outra espera e recebe `422 UNIT_NOT_ALLOWED` (já está em `un`); o livro-razão tem um só estorno |
| 63 | Prova: com o `for_update` desligado no 62 | O teste falha (dois estornos do mesmo saldo inicial). Feito uma vez durante a implementação, não fica na suíte |
