# Inventory 62 — Base da troca de unidade: insumo novo, trava do antigo e contrato dos módulos (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-23) |
| Camada       | Backend (FastAPI) + migração |
| Dependências | [Transactions 25](../../transactions/completed/SPEC-25-REVERSAL-COST-COMPENSATION-TRANSACTIONS.md), [Inventory 53](./SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md), [Inventory 55](./SPEC-55-PURCHASING-READS-INVENTORY.md) |
| Bloqueia     | Tech-spec 23, Purchasing 20, Production 26, Stock-Count 44, Sales 22, Inventory 63 |
| Referência   | [Acordo da unidade e do custo](../../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md) decisões 23 a 40; [ADR-004](../../../docs/inventory/adr/ADR-004-TROCA-DE-UNIDADE-E-CUSTO-MANUAL.md) revisão 1 |

> **Revisão 1 (2026-12-23) — implementação:**
> 1. **Custo do novo (§6.4, passo 5):** é o custo do antigo convertido para a unidade nova. Só quando o arredondamento dele mudaria o valor do estoque em um centavo o custo sai de `unit_cost(valor, quantidade)`. Motivo, achado no teste de estresse: o último grama de um insumo barato vale R$ 0,00, e o custo por essa conta zerava o das fichas.
> 2. **Teste-guarda (caso 19):** além de `REPLACED` e `HISTORY` há `REFUSED`, para a chave que faz a troca ser recusada (a ligação do caixa, Sales 22).
> 3. `ReplacementChoices.recipe_quantities` leva as quantidades corrigidas, na ordem do pedido. `ItemLineage.replaced()` devolve todos os trocados de uma vez, para as consultas em lote.
> 4. `stage_replacement` deixa passar o erro do banco (nome ou SKU ocupado): quem traduz é a Inventory 63.
> 5. `count_ledger.py` ganhou `lock_rows`, sem a recusa, separado de `lock_items`.
> 6. **`is_reversible`** da lista de movimentações é falso em insumo trocado: a API e a tela dizem o mesmo.
> 7. Arquivos de apoio: `tests/item_replacement.py`, `tests/unit_change_world.py` e `test_item_replacement_migration.py`.

> **Revisão de 2026-12-30, [Inventory 69](./SPEC-69-DELETE-SEMI-PREPARED-INVENTORY.md):** a trava exclusiva dos vínculos (§6.2) passa a ter um segundo uso, a exclusão de ficha (Tech-spec 33), e é exportada pelo `public.py`.

---

## 1. Objetivo

Dar ao `inventory` tudo o que a troca precisa, sem abrir rota: criar o insumo novo com o valor do antigo, travar o antigo, guardar a conversão e dizer aos outros módulos como participar.

## 2. Escopo

**Dentro do escopo**
- Tabela `inventory_item_replacements`, coluna `inventory_items.replaced_by_id` e tipo de lançamento `unit_change`.
- Conversão exata (`UnitConversion`).
- Trava do insumo antigo, no código e no banco.
- Trava de vínculos da empresa (`hold_item_references`) e o contrato `ReplacementHandler`.
- Caso de uso `stage_replacement` (só a parte do `inventory`).
- Leituras com a ligação: `replaced_by` e `replaces` no insumo, última compra herdada.

**Fora do escopo**
- Rotas, prévia, senha e confirmação (Inventory 63).
- A parte de cada módulo (Tech-spec 23, Purchasing 20, Production 26, Stock-Count 44, Sales 22).

## 3. Arquivos afetados

Em `backend/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `alembic/versions/<rev>_inventory_item_replacements.py` | criar | §5, com o gatilho do livro à mão |
| `alembic/env.py` | conferir | O model novo fica em `database/model.py`, já registrado |
| `src/modules/inventory/database/model.py` | alterar | `InventoryItemReplacement`, `InventoryItem.replaced_by_id`, `MovementType.UNIT_CHANGE`, `CHECK` |
| `src/modules/inventory/conversion.py` | criar | `UnitConversion` (§6.1); pura |
| `src/modules/inventory/services/references.py` | criar | `hold_item_references` (§6.2) |
| `src/modules/inventory/services/replacement.py` | criar | Contrato, registro e `stage_replacement` (§6.3 a 6.5) |
| `src/modules/inventory/services/items.py` | alterar | `lock_item` e `lock_items` recusam o substituído; `ItemOut` com a ligação |
| `src/modules/inventory/services/{count_ledger,declared_losses,resale}.py` | alterar | Recusa do substituído (§6.6) |
| `src/modules/inventory/services/labels.py` | alterar | Nome do tipo novo no mapa |
| `src/modules/inventory/services/supplier_items.py`, `database/supplier_model.py` | alterar | `SupplierPriceSource.UNIT_CHANGE`; cópia dos vínculos |
| `src/modules/inventory/database/repository.py` | alterar | Ligações, última compra herdada; `lines_after` ignora `unit_change` |
| `src/modules/inventory/schemas/items.py`, `errors.py`, `public.py`, `README.md` | alterar | Saídas, `ITEM_REPLACED`, exports e índice |
| `tests/modules/inventory/conftest.py` | alterar | `purge_company` apaga as ligações antes dos insumos |
| `tests/modules/inventory/test_item_replacement*.py`, `test_unit_conversion.py`, `tests/test_item_references_guard.py` | criar | §10 |

## 4. Contrato da API

Nenhuma rota nova. Muda só a saída:

- `ItemOut.replaced_by: ItemLinkOut | null` e `ItemOut.replaces: ItemLinkOut | null`, com `{ "id", "name", "unit" }`. Só acrescenta.
- `ItemOut.previous_packages: list[str]`: nomes dos fardos ativos do antigo, quando o insumo novo ainda não tem nenhum fardo; senão, lista vazia.
- `409 ITEM_REPLACED`, em toda escrita do insumo antigo: "Este insumo foi substituído por {nome} ({unidade}) e não pode mais ser alterado. Use o insumo novo." `details` traz `{ "field": "replaced_by_id", "message": "<uuid>" }`, no mesmo molde do `423` (`api-contract` §5.3).
- `MovementOut.movement_type` ganha `unit_change`, nunca estornável.

## 5. Dados

**`inventory_item_replacements`** (`UUIDPrimaryKeyMixin`, `TenantMixin`, `AuditMixin`):

| Coluna | Tipo | Regra |
|--------|------|-------|
| `old_item_id`, `new_item_id` | UUID | Chave composta com `company_id` para `inventory_items (company_id, id)`, `RESTRICT`; cada uma `UNIQUE` |
| `old_name` | `String(120)` | Nome antes da troca |
| `old_base_unit`, `new_base_unit` | `String(2)` | Diferentes entre si |
| `old_quantity`, `new_quantity` | `Numeric(20,4)` | Em unidade-base, maiores que zero: a proporção exata |
| `from_balance` | `Boolean` | `true` quando a proporção veio do saldo |
| `transferred_value` | `Numeric(14,2)` | Valor que passou; `0` sem saldo |
| `review_token` | `String(64)` | Identifica a confirmação (Inventory 63); `UNIQUE` com `company_id` |
| `actor_name`, `created_at` | | Quem e quando |

Só inserção: os gatilhos `inventory_block_mutation()` barram `UPDATE` e `TRUNCATE`.

**`inventory_items.replaced_by_id`**: UUID nulo, chave para `inventory_items.id`, com:

```python
CheckConstraint(
    "replaced_by_id IS NULL OR (NOT is_active AND sku IS NULL AND normalized_sku IS NULL AND kind = 'raw')",
    name="replaced_is_locked",
)
```

Nenhum caminho reativa um insumo substituído, nem por engano: o banco recusa.

**`stock_movements`**:
- `unit_change` entra em `movement_type_valid`.
- `CHECK unit_change_shape`: valor, custo unitário e motivo preenchidos; sem documento, fardo nem estorno.
- Gatilho `BEFORE INSERT` `stock_movements_refuse_replaced_item`: recusa linha de insumo com `replaced_by_id` preenchido. É a última defesa, como o `CHECK balance_after >= 0`; a recusa amigável é a do caso de uso.

O `downgrade` recusa se houver linha em `inventory_item_replacements`.

## 6. Especificação técnica

### 6.1. `conversion.py`

```python
@dataclass(frozen=True, slots=True)
class UnitConversion:
    """The exact ratio between two base units of the same item. Never rounded (decision 27)."""

    old_base: BaseUnit
    new_base: BaseUnit
    old_quantity: Decimal  # base units of the old item...
    new_quantity: Decimal  # ...worth this many base units of the new one

    def quantity(self, old: Decimal) -> Decimal: ...    # new base; g and ml whole, un 3 places; half up
    def exact(self, old: Decimal) -> Fraction: ...
    def unit_cost(self, old: Decimal) -> Decimal: ...   # R$ per new base unit, 8 places
```

- `quantity` usa `Fraction` e só arredonda no fim, com o mesmo passo do `round_to_base`.
- `unit_cost(custo) = custo × old_quantity ÷ new_quantity`.
- `then(next)` compõe duas trocas seguidas (kg → un → L).

### 6.2. `services/references.py` — trava de vínculos (decisão 38)

```python
async def hold_item_references(session: AsyncSession, ctx: TenantContext) -> None:
    """Shared, until the end of the transaction. Every use case that writes a row pointing to an item
    (or reads items to write them into a document) takes it FIRST: before any row lock and before
    reading the item. Writers never block each other; only the replacement of an item waits."""

async def claim_item_references(session: AsyncSession, ctx: SecurityContext) -> None:
    """Exclusive. Only the replacement of an item (Inventory 63)."""
```

`pg_advisory_xact_lock_shared` e `pg_advisory_xact_lock` sobre `hashtextextended('item-refs:' || company_id, 0)`. A exclusiva roda com `SET LOCAL lock_timeout = '5s'`: se alguém segura a trava por mais tempo, a troca desiste com `409 UNIT_CHANGE_BUSY` em vez de deixar a empresa inteira na fila. O `lock_timeout` volta ao padrão logo depois de pegar a trava.

**Ordem única de travas:** vínculos → documento → insumo. Quem já segura uma linha nunca pede a trava de vínculos.

**Por que não basta travar os documentos:** uma compra criada durante a troca lê o insumo ainda ativo, espera na chave estrangeira e, liberada, grava com o insumo antigo. No teste, foram 147 de 232. Com a trava, 0.

As chamadas nos outros módulos estão em cada spec. No `inventory`: `mark_resale` e `link` de fornecedor não precisam (o alvo é o próprio insumo, já travado).

### 6.3. Contrato dos módulos — `services/replacement.py`

```python
@dataclass(frozen=True, slots=True)
class ReplacementBlock:
    code: str            # e.g. "ITEM_IN_OPEN_COUNT"
    message: str         # PT-BR, ready for the screen

@dataclass(frozen=True, slots=True)
class RecipeChange: ...  # Tech-spec 23 §6.1

@dataclass(frozen=True, slots=True)
class ReplacementPlan:
    blocks: tuple[ReplacementBlock, ...] = ()
    moved: Mapping[str, int] = field(default_factory=dict)   # "purchases": 2
    recipes: tuple[RecipeChange, ...] = ()
    fingerprint: str = ""    # changes whenever what the person reviewed changes

class ReplacementHandler(Protocol):
    name: str
    async def plan(self, session, ctx, item: ReplacedItem, conversion: UnitConversion) -> ReplacementPlan: ...
    async def apply(self, session, ctx, item: ReplacedItem, new_item: NewItem, conversion: UnitConversion,
                    choices: ReplacementChoices) -> None: ...

def register_replacement_handler(handler: ReplacementHandler) -> None: ...
```

- `plan` só lê. `apply` grava, sem `commit`, já com a trava exclusiva.
- `ReplacedItem` e `NewItem` são dataclasses com id, nome, SKU, unidades, saldo e custo. Nenhum model sai do módulo.
- Registro no `main.py`, na ordem: fichas, compras, produção, contagem, vendas. Registrar duas vezes o mesmo `name` não duplica (o `create_app` roda mais de uma vez nos testes).

### 6.4. `stage_replacement`

Com a trava exclusiva e o insumo antigo travado, sem `commit`:

1. **Saída do antigo**, se há saldo: `unit_change` de `−saldo`, valor `−stock_value(saldo, custo médio)`, motivo "Troca de unidade: passou para {nome} em {unidade nova}".
2. **Antigo:** nome novo (§6.5), SKU nulo, inativo. `flush`, para liberar nome e SKU.
3. **Novo:** herda nome, SKU, descrição, categoria, grupo, FC, `last_counted_at`; mínimo e máximo convertidos (mínimo maior que zero nunca vira zero); `is_resale` só se a unidade nova é `un`; sem fardos.
4. **Ligação** em `inventory_item_replacements` e `replaced_by_id` no antigo. Daqui em diante o banco recusa lançamento nele.
5. **Entrada do novo:**
   - com saldo: `unit_change` de `+quantidade nova`, valor igual ao da saída, custo `unit_cost(valor, quantidade)`;
   - sem saldo e com custo conhecido: `cost_adjustment` de valor zero com o custo convertido, motivo "Custo trazido de {nome antigo}", para as fichas não perderem o custo;
   - sem saldo e sem custo: nenhuma linha.
6. **Fornecedores:** um vínculo por fornecedor do antigo, com o preço convertido, e a linha do histórico com `source = unit_change`. Os vínculos do antigo ficam como estão.
7. **Auditoria:** `UPDATE` no antigo (nome, SKU, situação, `replaced_by_id`) e `CREATE` no novo com `replaces`.

As duas linhas do livro levam o mesmo `effective_at` (agora).

### 6.5. Nome do antigo

`{nome} (antigo, {unidade}, {dd/mm/aaaa})`, com a data no fuso da empresa (`DEFAULT_TIMEZONE`). O nome é cortado para caber em 120 caracteres com o sufixo inteiro. Já existe (troca de ida e volta no mesmo dia)? Acrescenta " 2", " 3"... antes do parêntese final.

### 6.6. Trava do antigo

| Ponto | Mudança |
|-------|---------|
| `lock_item`, `lock_items` | Recusam com `ITEM_REPLACED`. Cobre edição, situação, fardos, lançamento, ajuste de custo, estorno manual, recebimento e cancelamento de compra, fornecedor, preço e perda declarada |
| `count_ledger.lock_items` | `CountItemReplacedError` com os insumos; o `stock_count` traduz (Stock-Count 44) |
| `declared_losses.post_order_loss`, `resale.mark_resale`, `production_output` | `InventoryContractError`: com a trava de vínculos, só chega aqui um erro de programação |
| `delete_item` | O antigo recusa com `ITEM_REPLACED`. O novo sem movimentação é barrado pela chave da ligação (`ITEM_IN_USE`) |

A ordem das recusas do estorno manual muda só neste caso: senha primeiro, como hoje, depois `ITEM_REPLACED`.

### 6.7. Leituras

- `get_item_lineage(session, ctx) -> ItemLineage` no `public.py`: todas as ligações da empresa numa consulta. `newest(item_id)`, `family(item_id)` e `conversion(from_id, to_id)`.
- **Última compra:** insumo sem Entrada própria herda a do antigo, com custo e quantidade convertidos e o mesmo fornecedor e data. Vale para `get_last_purchases` e `last_purchase_cost`, seguindo a cadeia até achar uma.
- **Importação de insumos e movimentações:** nenhuma mudança. O nome e o SKU já apontam para o novo.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Coluna no insumo **e** tabela | A coluna permite o `CHECK` e o gatilho; a tabela guarda a conversão |
| D2 | Tipo `unit_change`, não Entrada e Saída comuns | Entrada comum viraria compra de R$ 500 no CMV |
| D3 | Proporção guardada como duas quantidades | 10 kg em 30 un é 333,33... g por unidade: um número só perderia o resto |
| D4 | Gatilho além da recusa no código | Uma escrita nova que esqueça a trava não estraga o livro |
| D5 | Trava com prazo de 5 s | Pedido exclusivo na fila segura os compartilhados que chegam depois |
| D6 | O nome livre fica com o novo | Quem procura "Queijo" acha o insumo certo |

## 8. Ajustes em outras specs

- [Inventory 53](./SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) D7 e [Inventory 55](./SPEC-55-PURCHASING-READS-INVENTORY.md) §6.2: notas de revisão (preço convertido na troca; última compra herdada).
- [Transactions 04](../../transactions/completed/SPEC-04-REVERSAL-TRANSACTIONS.md): `ITEM_REPLACED` entre as recusas.

## 9. Critérios de aceite

- [x] Valor do estoque do antigo antes = valor do novo depois, ao centavo, até 1.000 kg (1.000.000 g).
- [x] Nenhuma escrita passa no insumo antigo: código e banco.
- [x] Toda chave estrangeira para `inventory_items` está classificada no teste-guarda.
- [x] A migração sobe e desce no banco local (o `downgrade` pede confirmação); `alembic check` limpo.
- [x] `TEST_DB=local uv run pytest` verde.

## 10. Casos de teste

`test_unit_conversion.py`

| # | Caso | Esperado |
|---|------|----------|
| 1 | 10 kg = 50 un; 200 g | 1 un |
| 2 | 10 kg = 30 un; 1.000 g | 3 un exatas (sem acumular o 333 g arredondado) |
| 3 | 10 kg = 2 un; 3 g, 7 g, 1 g | 0,001, 0,001 e 0 |
| 4 | L → kg; kg → un → L em cadeia | Passo inteiro em g e ml; `then` igual à conta direta |
| 5 | 10 mil conversões aleatórias | Erro de cada quantidade ≤ meio passo; custo × quantidade fecha com o valor |

`test_item_replacement.py`

| # | Caso | Esperado |
|---|------|----------|
| 6 | 10 kg, R$ 500 → 50 un | Antigo com saldo 0; novo com 50 un, R$ 10/un, R$ 500,00 |
| 7 | 7, 30, 47 e 333 un para R$ 500,00 | Valor do novo sempre R$ 500,00 |
| 8 | Sem saldo com custo; sem saldo e sem custo | Custo convertido no novo; nenhuma linha |
| 9 | Nome, SKU, categoria, grupo, FC, mínimo e máximo | Herdados e convertidos; antigo sem SKU e com o nome da §6.5 |
| 10 | Nome de 120 caracteres; duas trocas no mesmo dia | Cabe em 120; sufixo " 2" |
| 11 | Dois fornecedores, um sem preço | R$ 50/kg vira R$ 10/un; o sem preço continua sem; histórico com `unit_change` |
| 12 | Fardos do antigo | Novo sem fardos; `previous_packages` com os nomes, vazio depois de cadastrar um |
| 13 | Cada escrita da §6.6 no antigo (parametrizado) | `409 ITEM_REPLACED` com o id do novo; nada gravado |
| 14 | `INSERT` direto no livro e `UPDATE is_active` direto no antigo | Recusados pelo banco |
| 15 | Última compra: só no antigo; no novo; duas trocas | Herdada e convertida; própria; pela cadeia |
| 16 | Excluir o novo sem saldo | `409 ITEM_IN_USE` |
| 17 | Ligações de outra empresa | Não aparecem em `get_item_lineage` |
| 18 | Recálculo de custo do novo depois de uma compra estornada | Média certa a partir da linha `unit_change` |

`test_item_references_guard.py`

| # | Caso | Esperado |
|---|------|----------|
| 19 | Percorre `Base.metadata` atrás de chaves para `inventory_items` | Cada coluna está em `REPLACED` (passa para o novo) ou `HISTORY` (fica com o antigo). Coluna nova sem classificação falha com a instrução do que fazer |

`test_item_replacement_concurrency.py` (commits reais)

| # | Caso | Esperado |
|---|------|----------|
| 20 | Trava compartilhada em 20 sessões ao mesmo tempo | Nenhuma espera pela outra |
| 21 | Exclusiva com uma compartilhada presa por mais de 5 s | `UNIT_CHANGE_BUSY`; os outros pedidos seguem |
