# Inventory 53 — Vínculo insumo × fornecedor, preço e histórico

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-18) |
| Camada       | Backend (FastAPI) |
| Dependências | [Inventory 52](./SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) (fornecedores e a fachada `supplier_bridge`) |
| Bloqueia     | [Inventory 54](./SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) (fornecedor na Entrada); specs de frontend de Fornecedores e do detalhe do insumo (fase 4) |
| Referência   | [Acordo de Compras](../../../docs/purchasing/ACORDO.md) decisões 3, 7 e 9; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) F-03, F-04, I-01, I-02, I-05 e §12 ("o último valor vence"); [índice da série](../../purchasing/README.md) (pendência da constraint composta); Figma Fornecedores 03 Editar (`2085:1535`, [links](../../../docs/purchasing/figma/LINKS.md)); [revisões pedidas pelo design](../../../docs/purchasing/figma/REVISOES-DAS-SPECS.md) |

> **Revisão 4 (2026-12-23) — Troca de unidade ([Inventory 62](./SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) e [63](./SPEC-63-UNIT-CHANGE-ROUTES-INVENTORY.md)):** D7 mudou. A troca não limpa mais os preços: o insumo novo recebe os mesmos fornecedores, com o preço convertido e a origem `unit_change`. A origem `base_unit_change` só existe em linhas antigas do histórico.

> **Aprovada (2026-12-18):** o usuário aprovou a spec com as recomendações A das perguntas Q1 (FK composta), Q2 (preço volta no estorno), Q3 (fachada interna `supplier_bridge`) e Q4 (admin e estoquista mudam a situação) e as decisões leves.

> **Revisão 1 (2026-12-18) — vínculos no Salvar único do Editar (design de Fornecedores, fase 4; aprovada em 2026-12-18):** ([revisões pedidas pelo design](../../../docs/purchasing/figma/REVISOES-DAS-SPECS.md) §3; Q4 na recomendação A)
> - A gravação única da [Inventory 52](./SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) (`PATCH /suppliers/{supplier_id}`, Revisão 1 dela) ganha o bloco `items` como **diferença** (a tabela do Editar é paginada): `link`, `set_price`, `unlink`, até 100 operações, cada insumo uma vez (§4.1). As regras de cada operação são as das rotas por par; o primeiro erro desfaz tudo, com `field = items.{bloco}.{i}.item_id`.
> - Regras do vínculo avaliadas contra a **situação final** do fornecedor na gravação (inativar e vincular juntos → `409 SUPPLIER_INACTIVE`).
> - Ordem de travas para vários insumos: insumos por `id` (`lock_items`, nova em `services/items.py`) → fornecedor → vínculos (§6.2.5).
> - Rota nova `GET /suppliers/{supplier_id}/item-options` (busca para vincular, até 20, com `is_linked` e `at_supplier_limit`).
> - As rotas de escrita por par ficam para o detalhe do insumo e usam as mesmas funções do bloco `items`, sem `commit` dentro (§6.4).
> - Sai o `search` de `GET /suppliers/{supplier_id}/items`: a busca do Editar não filtra mais a tabela.
> - Caso 16 revisto; casos 31 a 43 novos.

> **Revisão 2 (2026-12-18) — `apply_price` com dono do preço (Revisão 1 da [Inventory 54](./SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md); Q6 A da Onda 2 de Compras, aprovada):** `apply_price` (§6.4) ganha `take_ownership: bool = False`. Com o mesmo valor e `take_ownership=True` (só a Entrada usa), passa `price_source` e `price_movement_id` para a Entrada nova, sem histórico e sem mudar `price_updated_at`; devolve `False` como hoje. Sem o parâmetro, nada muda aqui.

> **Revisão 3 (2026-12-20) — cadastro do insumo ([Inventory 58](./SPEC-58-ITEM-SUPPLIERS-ON-CREATE-INVENTORY.md)):** `POST /items` também vincula fornecedores (com preço) na mesma transação do insumo, pelas mesmas regras de `stage_link`; as rotas por par e a gravação única não mudam.

---

## 1. Objetivo

Um insumo pode ter **vários fornecedores**, e cada vínculo guarda o **preço daquele fornecedor**, em R$ por **unidade-base**, exibido na **unidade de exibição** (decisão 9). O preço é informado ou corrigido à mão na tela do fornecedor e no detalhe do insumo; toda mudança vira **histórico** com valor, data e origem (I-05). O último valor vence.

Esta spec decide a pendência do índice: `inventory_items` ganha `UNIQUE (company_id, id)`, alvo das FKs compostas que impedem, no banco, vínculo entre empresas diferentes (Q1).

## 2. Escopo

**Dentro:** tabelas `supplier_items` (vínculo e preço atual) e `supplier_price_history`, e `uq_inventory_items_company_id`, com a migração; rotas do vínculo pelo fornecedor (lista paginada, vincular, corrigir preço, desvincular; as de escrita servem ao detalhe do insumo) e a leitura dos fornecedores de um insumo; bloco `items` da gravação única do Editar ([Inventory 52](./SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) §4.1) e a busca de insumo para vincular (`item-options`), Revisão 1; `item_count` real na lista e no detalhe do fornecedor (troca a função provisória da 52); a troca de unidade base do insumo limpa o preço dos vínculos (D7), pela fachada.

**Fora:** fornecedor na Entrada e preço atualizado pela Entrada ([Inventory 54](./SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md)); leitura do histórico de preço por rota (quando uma tela precisar; o vínculo já devolve a última mudança, `price_updated_at` e `price_source`; D9); fornecedor sugerido e preço de referência do pedido (decisão 11, Onda 2); telas.

## 3. Arquivos afetados

Todos em `backend/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/inventory/database/supplier_model.py` | alterar | `SupplierItem`, `SupplierPriceHistory`, enum `SupplierPriceSource` (§6.1) |
| `.../database/model.py` | alterar | `UniqueConstraint("company_id", "id", name="uq_inventory_items_company_id")` em `InventoryItem` |
| `.../database/supplier_repository.py` | alterar | Consultas do vínculo e do histórico; `count_items_by_supplier` passa a contar `supplier_items` (§6.3) |
| `.../schemas/suppliers.py` | alterar | Requests, query e `Out` do vínculo (§5) |
| `.../services/supplier_items.py` | criar | Casos de uso do vínculo e do preço (§6.4) |
| `.../services/supplier_bridge.py` | alterar | `clear_item_prices` (§6.5) |
| `.../services/items.py` | alterar | `change_base_unit` chama `supplier_bridge.clear_item_prices` (§6.5); `lock_items` (trava em lote, §6.4, Revisão 1) |
| `.../routers/suppliers.py`, `errors.py`, `constants.py` | alterar | Rotas do §4; erros do vínculo; `SUPPLIERS_PER_ITEM_MAX = 20` |
| `alembic/versions/<rev>_inventory_create_supplier_items.py` | criar | §6.6 |
| `src/modules/inventory/README.md` | alterar | `services/supplier_items.py` na linha de `services/` |
| `tests/modules/inventory/conftest.py` | alterar | Fixture `link_supplier(supplier, item, price=None)` |
| `tests/modules/inventory/test_supplier_items.py` | criar | Casos 01 a 20 |
| `.../test_item_suppliers_api.py` | criar | Casos 21 a 25 |
| `.../test_supplier_save_items.py` | criar | Casos 31 a 40 (bloco `items` da gravação única) |
| `.../test_supplier_item_options.py` | criar | Casos 41 e 42 |
| `.../test_supplier_items_concurrency.py` | criar | Casos 26 a 28 e 43 (`committed_company`) |
| `.../test_supplier_items_migration.py` | criar | Casos 29 e 30 (Postgres local) |

Conferido no código (2026-12-18): `InventoryItem` tem `UNIQUE (company_id, normalized_name)` e `(company_id, normalized_sku)`, não `(company_id, id)`; o `test_item_models.py` confere só os nomes das duas que existem, então nenhum teste quebra. `lock_item` (`services/items.py:554`) trava com `FOR UPDATE` e `populate_existing`; a Entrada (`stage_movement`) e a troca de unidade base já começam por ele. `delete_item` só apaga insumo recém-criado e traduz FK `RESTRICT` em `409 ITEM_IN_USE`; as FKs novas para o insumo são `CASCADE` (D6), então o insumo recém-criado com vínculo segue excluível. `change_base_unit` (`:672`) trava, troca e faz `commit` no fim: a limpeza dos preços entra antes do `commit`. `display_cost` (`:338`) converte custo por base em custo por unidade de exibição com 4 casas; `factor_to_base` dá 1 ou 1000. `UnitPrice` (`schemas/items.py:40`): decimal em texto, `> 0`, até `99999.9999`, 4 casas.

## 4. Contrato da API

Prefixo `/api/v1/inventory`. Todas: `InventoryWriterContext` (admin e estoquista; **cozinheiro `403 FORBIDDEN_ROLE`**).

| Método e rota | Sucesso | Corpo |
|---------------|---------|-------|
| `GET /suppliers/{supplier_id}/items` | `200` | `PaginatedResponse[SupplierItemOut]`; query `ListSupplierItemsQuery` |
| `POST /suppliers/{supplier_id}/items` | `201` | `SuccessResponse[SupplierItemOut]` |
| `PATCH /suppliers/{supplier_id}/items/{item_id}` | `200` | `SuccessResponse[SupplierItemOut]` |
| `DELETE /suppliers/{supplier_id}/items/{item_id}` | `204` | Sem corpo |
| `GET /items/{item_id}/suppliers` | `200` | `SuccessResponse[list[ItemSupplierOut]]` (sem paginação: até 20 por insumo, `api-contract.md` §4.7) |
| `GET /suppliers/{supplier_id}/item-options` | `200` | `SuccessResponse[list[SupplierItemOptionOut]]`; query `SupplierItemOptionsQuery`; até 20 (`api-contract.md` §4.7; Revisão 1) |
| `PATCH /suppliers/{supplier_id}` | `200` | Bloco `items` da gravação única da Inventory 52 (§4.1) |

O vínculo é identificado pelo par fornecedor × insumo. O detalhe do insumo (I-01, I-02) grava pelas rotas por par; a tela do fornecedor (F-03, F-04), pelo bloco `items` da gravação única (§4.1, Revisão 1); as duas chegam às mesmas funções (§6.4).

Ordens fixas: `GET /suppliers/{id}/items`: nome normalizado do insumo, depois `id`; `GET /items/{id}/suppliers`: fornecedores ativos primeiro, nome normalizado, `id`; `GET /suppliers/{id}/item-options`: nome normalizado do insumo, `id`, só insumos brutos e ativos da empresa cujo nome ou SKU normalizado contém o `search` (sem acento), os 20 primeiros.

### 4.1. Bloco `items` da gravação única (Revisão 1)

Diferença, não lista completa: a tabela do Editar é paginada e a tela não tem todos os vínculos. Dentro do corpo do `PATCH /suppliers/{supplier_id}` da Inventory 52: `"items": { "link": [{ "item_id": "3c2a…", "price": "38.9000" }], "set_price": [{ "item_id": "91fd…", "price": "24.5000" }, { "item_id": "a7e0…", "price": null }], "unlink": ["5d44…"] }`.

| Operação | Regra | Erros |
|----------|-------|-------|
| `link` `{item_id, price?}` | A do vincular (§6.2.1), com o fornecedor na situação final da gravação | `404 ITEM_NOT_FOUND`, `409 ITEM_INACTIVE`, `409 SEMI_PREPARED_SUPPLIER_NOT_ALLOWED`, `409 SUPPLIER_ITEM_ALREADY_LINKED`, `409 ITEM_SUPPLIER_LIMIT_REACHED`, `409 SUPPLIER_INACTIVE` |
| `set_price` `{item_id, price}` | A do corrigir (§6.2.3): `null` limpa; o mesmo valor não grava nada; aceita inativos | `404 ITEM_NOT_FOUND`, `404 SUPPLIER_ITEM_NOT_FOUND` |
| `unlink` `item_id` | A do desvincular (§6.2.4): o histórico do par fica | `404 ITEM_NOT_FOUND`, `404 SUPPLIER_ITEM_NOT_FOUND` |

- Cada `item_id` aparece uma vez somando as três listas; até 100 operações (`SUPPLIER_SAVE_ITEM_CHANGES_MAX`). Fora disso → `422`, `field=items`.
- Todo erro de uma operação traz `field = items.{bloco}.{i}.item_id` (`items.link.0.item_id`), exceto `SUPPLIER_INACTIVE`: `field=is_active` quando a própria gravação inativa o fornecedor, `—` quando ele já estava inativo.
- `null` explícito em `items` → `422`. Bloco vazio não muda nada.

Erros:

| Código | Status | `field` | Quando |
|--------|--------|---------|--------|
| `SUPPLIER_NOT_FOUND` | `404` | — | Fornecedor do path inexistente ou de outra empresa |
| `ITEM_NOT_FOUND` | `404` | `item_id` no corpo; — no path | Insumo inexistente ou de outra empresa (no corpo, como `CATEGORY_NOT_FOUND` com `field`) |
| `SUPPLIER_ITEM_NOT_FOUND` | `404` | — | `PATCH`/`DELETE` de um par sem vínculo |
| `SUPPLIER_ITEM_ALREADY_LINKED` | `409` | `item_id` | Par já vinculado (também sob corrida) |
| `SUPPLIER_INACTIVE` | `409` | — | Vincular a um fornecedor inativo |
| `ITEM_INACTIVE` | `409` | — | Vincular um insumo inativo (o código de hoje) |
| `SEMI_PREPARED_SUPPLIER_NOT_ALLOWED` | `409` | `item_id` | Vincular um insumo produzido |
| `ITEM_SUPPLIER_LIMIT_REACHED` | `409` | — | O insumo já tem 20 fornecedores |
| `VALIDATION_ERROR` | `422` | por campo | Preço como número JSON, zero, negativo, com mais de 4 casas ou acima do teto; `PATCH` sem a chave `price`; campo extra; `item-options` sem `search`; na gravação, `item_id` repetido entre as listas ou mais de 100 operações (Revisão 1) |
| `FORBIDDEN_ROLE` | `403` | — | Cozinheiro |

Mensagens novas: `SUPPLIER_ITEM_NOT_FOUND` "Este insumo não está vinculado ao fornecedor."; `SUPPLIER_ITEM_ALREADY_LINKED` "Este insumo já está vinculado ao fornecedor."; `SUPPLIER_INACTIVE` "Este fornecedor está inativo. Reative-o antes de continuar."; `SEMI_PREPARED_SUPPLIER_NOT_ALLOWED` "Insumos produzidos não têm fornecedor."; `ITEM_SUPPLIER_LIMIT_REACHED` "Limite de 20 fornecedores por insumo atingido."

## 5. Schemas (`schemas/suppliers.py`)

`SupplierPriceSource` (`StrEnum`, mora no `supplier_model.py`, reexportado aqui): `manual`; `entry` (uma Entrada com este fornecedor, Inventory 54); `reversal` (o estorno dessa Entrada devolveu o preço, Inventory 54, Q2); `base_unit_change` (a unidade base mudou: o preço perdeu o sentido, D7).

| Schema | Campos |
|--------|--------|
| `ListSupplierItemsQuery(PaginationParams)` | `extra="forbid"`; sem `search` (Revisão 1: a busca do Editar acha insumos a vincular, não vinculados) |
| `LinkSupplierItemRequest` | `item_id`; `price: UnitPrice \| None = None` (R$ por unidade de exibição, decisão 9; `None` = sem preço ainda) |
| `SupplierPriceRequest` | `price: UnitPrice \| None` **sem padrão**: a chave é obrigatória, `null` limpa de propósito |
| `SupplierItemPriceChange` | `item_id`, `price: UnitPrice \| None` (chave obrigatória, como acima) |
| `SupplierItemChanges` | `link`, `set_price`, `unlink` (`[]`); validador `each_item_once`: mais de `SUPPLIER_SAVE_ITEM_CHANGES_MAX` → "Salve até 100 alterações de insumos por vez."; id repetido → "Cada insumo pode aparecer uma vez só." (`field_error` com `loc ()`: sai com `field "items"`, conferido com pydantic 2.13) |
| `SupplierItemOptionsQuery` | `extra="forbid"`; `search` (aparado, 1 a `ITEM_NAME_MAX_LENGTH`; nome ou SKU) |
| `SupplierItemRefOut` | `id`, `name`, `sku`, `category_name` (o nome do grupo se não há categoria, como `MovementItemOut`), `unit` (de exibição: a do `price`), `base_unit`, `is_active` |
| `SupplierRefOut` | `id`, `name`, `is_active` |
| `SupplierPriceOut` | `price` (R$ por unidade de exibição, 4 casas; `None` sem preço), `price_updated_at` (última mudança; `None` se nunca teve), `price_source` |
| `SupplierItemOut(SupplierPriceOut)` | `item: SupplierItemRefOut`, `linked_at` (linha da tela do fornecedor) |
| `ItemSupplierOut(SupplierPriceOut)` | `supplier: SupplierRefOut`, `primary_vendor_name` (quem chamar; o telefone fica no detalhe do fornecedor), `unit` (de exibição do insumo: a do `price`), `linked_at` (linha do detalhe do insumo) |
| `SupplierItemOptionOut` | `item: SupplierItemRefOut`, `is_linked` ("Já vinculado"), `at_supplier_limit` (o insumo já tem 20 fornecedores); resultado da busca do Editar (Revisão 1) |

`UpdateSupplierRequest` (Inventory 52 §5) ganha `items: SupplierItemChanges | None = None`; `null` explícito → `422`. `SUPPLIER_SAVE_ITEM_CHANGES_MAX = 100` entra no `constants.py`, ao lado de `SUPPLIERS_PER_ITEM_MAX` (o mesmo teto do `page_size`). `SupplierPriceRequest` sem a chave `price` → `422` ("Informe o preço."): a chave é obrigatória para `null` ser uma escolha, não um esquecimento.

## 6. Especificação técnica

### 6.1. Models

`database/model.py`: só `UniqueConstraint("company_id", "id", name="uq_inventory_items_company_id")` no `InventoryItem` (alvo das FKs compostas das tabelas de fornecedor, Q1).

`database/supplier_model.py` (`SUPPLIER_ITEM_UNIQUE_CONSTRAINT = "uq_supplier_items_supplier_item"`, ao lado das constantes da 52; `_values` vem do `model.py`; o enum fica aqui):

- **`SupplierItem`** (`supplier_items`; mixins UUID, timestamp, tenant, audit): o item que o fornecedor vende, com o preço atual por unidade-base (decisão 9 de Compras); o único elo das tabelas de fornecedor com o estoque é `item_id` (decisão 7). Colunas: `supplier_id`, `item_id` (UUID), `price` (`Numeric(20,8)`, R$ por unidade-base, como `unit_cost`), `price_source` (`String(20)`), `price_movement_id` (UUID, a Entrada que o definiu, Inventory 54; opaco, sem FK), `price_updated_at`. Constraints: FK composta `(company_id, supplier_id) → suppliers (company_id, id)` `RESTRICT` (`fk_supplier_items_supplier_suppliers`); FK composta `(company_id, item_id) → inventory_items (company_id, id)` `CASCADE` (`fk_supplier_items_item_inventory_items`; insumo recém-criado é excluído, D6); `uq_supplier_items_supplier_item (supplier_id, item_id)`; índice `ix_supplier_items_company_item`; `CHECK`s `price_positive` (`price IS NULL OR price > 0`), `price_change_consistent` (`(price_source IS NULL) = (price_updated_at IS NULL)`) e `price_source_valid`.
- **`SupplierPriceHistory`** (`supplier_price_history`; UUID, tenant, audit): toda mudança de preço (I-05), chaveada por fornecedor e insumo, **não** pelo vínculo: sobrevive a desvincular e vincular de novo (D5); só inserção. Colunas: `supplier_id`, `item_id`, `price` (`Numeric(20,8)`, `None` = limpo), `source` (`String(20)`), `movement_id` (a Entrada ou o estorno, Inventory 54), `actor_name` (`ACTOR_NAME_MAX_LENGTH`, o nome na hora), `created_at` (preenchido pela aplicação com `datetime.now(UTC)`, **sem** `server_default`: `now()` empata na transação, aprendizado `_shared/2026-11-25-same-transaction-now-ties.md`). FKs compostas com os mesmos nomes de padrão (`fk_supplier_price_history_supplier_suppliers` `RESTRICT`, `..._item_inventory_items` `CASCADE`), índice `ix_supplier_price_history_pair (company_id, supplier_id, item_id, created_at)`, `CHECK`s `price_positive` e `source_valid`.

### 6.2. Regras de negócio

1. **Vincular** (`POST /suppliers/{id}/items`): o insumo é da empresa, bruto (`kind = raw`) e ativo; o fornecedor é da empresa e ativo; o par não existe; o insumo tem menos de 20 fornecedores. Com `price`, o vínculo nasce com preço (`price_source = manual`) e uma linha de histórico.
2. **Preço informado** em R$ por **unidade de exibição** (o que a tela mostra, "R$ 32,90 / kg"). Gravado na base: `price / factor_to_base(unit)`, 8 casas (exato: o fator é 1 ou 1000 e a entrada tem até 4 casas). Devolvido na unidade de exibição com 4 casas (`display_cost`). Se a unidade de exibição mudar (kg → g), o preço exibido acompanha.
3. **Corrigir** (`PATCH`): grava o preço novo (`source = manual`, `price_movement_id = null`) e uma linha de histórico. **O mesmo valor não muda nada** (nem histórico, nem `price_updated_at`). `null` limpa o preço, com histórico (`price = null`). Fornecedor inativo e insumo inativo **aceitam** a correção (só vínculo novo é recusado).
4. **Desvincular** (`DELETE`): apaga o vínculo; o histórico do par fica (D5). Vincular de novo começa sem preço, ou com o `price` enviado.
5. **Toda escrita trava na mesma ordem: insumo → fornecedor → vínculo.** Na gravação única (Revisão 1), **todos** os insumos do bloco `items` primeiro, por `id` (`lock_items`), depois o fornecedor com `FOR NO KEY UPDATE` (Inventory 52 §6.2.7, que também cobre a leitura da situação), depois os vínculos; a ordem por `id` evita impasse entre gravações. Nas rotas por par: `lock_item` (`FOR UPDATE`); o fornecedor com `FOR SHARE` quando a regra lê a situação (vincular); o vínculo com `FOR NO KEY UPDATE` + `populate_existing` (corrigir, desvincular). A Entrada da Inventory 54 segue a mesma ordem. Motivo: a Entrada trava o insumo e atualiza o vínculo; se a correção manual travasse o vínculo antes do insumo, as duas se esperariam (aprendizado `_shared/2026-12-12-for-update-parent-deadlocks-fk-insert.md`). A trava do insumo também serializa o limite de 20.
6. Corrida no par → `IntegrityError` em `uq_supplier_items_supplier_item` → `409 SUPPLIER_ITEM_ALREADY_LINKED`, como sem corrida.
7. `actor_name` do histórico é `ctx.name`, como no livro-razão.
8. **Gravação única** (Revisão 1): as regras de `link` avaliam a situação **final** do fornecedor (inativar e vincular juntos → `409 SUPPLIER_INACTIVE`; reativar e vincular → aceito). Vincular com preço gera uma linha de histórico só. Qualquer mudança em `items` faz a Inventory 52 gravar `suppliers.updated_at` (52 §6.2.6); as rotas por par não.
9. **`item-options`**: só leitura, sem trava; `is_linked` pelo par em `supplier_items`; `at_supplier_limit` quando o insumo já tem 20 vínculos. Fornecedor de outra empresa → `404 SUPPLIER_NOT_FOUND`.

### 6.3. `database/supplier_repository.py`

| Função | O que faz |
|--------|-----------|
| `list_supplier_items(..., supplier_id, search, offset, limit) -> (list[SupplierItemRow], total)` | Vínculos de um fornecedor com o insumo, sua categoria e grupo (o rótulo do `MovementItemOut`), em número fixo de consultas. `search`: `normalized_name ILIKE` ou `normalized_sku ILIKE` do insumo |
| `list_item_suppliers(..., item_id) -> list[ItemSupplierRow]` | Vínculos de um insumo com o fornecedor e o nome do vendedor principal |
| `get_link(..., supplier_id, item_id, lock=False)` | Vínculo do par |
| `count_item_links(..., item_id)` | Para o limite de 20 |
| `count_items_by_supplier(..., supplier_ids)` | Agora de `supplier_items` (troca o provisório da 52) |
| `priced_links_of_item(..., item_id)` | Vínculos com preço |
| `add_link`, `delete_link`, `add_price_history` | Escritas |

### 6.4. `services/supplier_items.py`

Funções: `list_supplier_items`, `link_item`, `set_price`, `unlink_item`, `list_item_suppliers`, `list_item_options`, `apply_item_changes(session, ctx, supplier, items, changes) -> bool` e `apply_price(session, ctx, link, price, *, source, movement_id=None) -> bool`.

- `apply_item_changes` (Revisão 1) é o bloco `items` da gravação única: o chamador (`services/suppliers.save_supplier`) travou insumos e fornecedor e faz o `commit`; roda `link`, `set_price` e `unlink` com as mesmas funções das rotas por par, com o caminho da linha no `field`; devolve se algo mudou.
- `apply_price` é o único lugar onde um preço muda: grava o vínculo e a linha de histórico (`created_at = datetime.now(UTC)`); devolve `False` e não grava se o preço é o mesmo. Usada pela edição manual, pela troca de unidade base e pela Entrada (Inventory 54). Sem `commit`.
- Ordem das recusas em toda escrita: fornecedor do path (`404 SUPPLIER_NOT_FOUND`, leitura sem trava) → insumo → vínculo. A leitura sem trava só responde o `404`; a trava vem depois, na ordem do §6.2.5, com `populate_existing` (o objeto já está na sessão).
- `link_item`: fornecedor (`404`) → `lock_item` (`404 ITEM_NOT_FOUND` com `field=item_id`) → regras do insumo (§6.2.1) → fornecedor `FOR SHARE` e situação → conta vínculos do insumo → insere o vínculo (savepoint para traduzir a corrida) → `apply_price` se veio `price` → `commit`.
- `set_price` e `unlink_item`: fornecedor (`404`) → `lock_item` (`404 ITEM_NOT_FOUND`) → vínculo `FOR NO KEY UPDATE` (`404 SUPPLIER_ITEM_NOT_FOUND`) → muda → `commit`.
- **Revisão 1:** a regra de cada operação mora numa função sem `commit`, que recebe insumo e fornecedor já travados e um `field` opcional para o erro. A rota por par trava, chama e faz `commit`; `apply_item_changes` chama a mesma função por linha: uma regra só para as duas portas.
- `lock_items(session, ctx, item_ids) -> dict[uuid, InventoryItem]` (`services/items.py`, Revisão 1): `FOR UPDATE` + `populate_existing` numa consulta, `ORDER BY id`, filtrada por `company_id`. Id que não voltou → `404 ITEM_NOT_FOUND` com o `field` da primeira linha que o usa. Não usa fornecedor (a fachada da 52 §6.7 continua valendo).
- `list_item_suppliers`: `404 ITEM_NOT_FOUND` para insumo de outra empresa; insumo produzido devolve lista vazia. Logs só com ids.

### 6.5. Fachada e troca de unidade base

`supplier_bridge.clear_item_prices(session, ctx, item_id)`: a unidade base do insumo mudou (Inventory 04), então preço por grama não vale por mililitro; todo vínculo com preço vai a `None`, `source = base_unit_change`, com histórico. O chamador travou o insumo e faz o `commit`. `change_base_unit` (`services/items.py`) a chama antes do `commit`, depois da troca; é o único ponto de `items.py` que usa fornecedor.

### 6.6. Migração (`inventory: create supplier items`)

`upgrade()`: cria `uq_inventory_items_company_id` (`UNIQUE (company_id, id)`; sem dados a conferir: `id` já é único), `supplier_items` e `supplier_price_history` com as FKs compostas nomeadas, os índices e os `CHECK` do §6.1. `downgrade()`: apaga `supplier_price_history`, `supplier_items` e a constraint, nessa ordem; **apaga os dados das duas tabelas** (confirmação do usuário antes de validar). Encadeada na migração da Inventory 52.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `UNIQUE (company_id, id)` em `inventory_items` e FKs compostas nas tabelas de fornecedor | **Q1**, recomendação A (aprovada); resolve a pendência do índice da série. O banco recusa vínculo e histórico entre empresas; a checagem no service continua (`backend-architecture.md` §5.6) |
| D2 | O vínculo é endereçado pelo par (`/suppliers/{supplier_id}/items/{item_id}`), e as duas telas usam as mesmas rotas de escrita | Um vínculo por par (unicidade); evita duas rotas para a mesma escrita |
| D3 | Preço opcional no vínculo (`null` = sem preço) | F-03 pede preço, mas o fornecedor pode ser vinculado antes da primeira compra; a primeira Entrada com fornecedor preenche (Inventory 54) |
| D4 | Preço em `Numeric(20, 8)` por unidade-base, recebido e devolvido por unidade de exibição com 4 casas | Decisão 9; mesma precisão do `unit_cost` do livro e do `display_cost` |
| D5 | Histórico pelo par fornecedor × insumo, sobrevive ao desvínculo; só inserção | I-05 é base da análise de preços; desvincular e vincular de novo não apaga o passado |
| D6 | FKs para o insumo com `CASCADE` (vínculo e histórico); para o fornecedor, `RESTRICT` | Insumo recém-criado é excluível (Inventory 04); fornecedor nunca é excluído (decisão 8) |
| D7 | Troca de unidade base limpa o preço dos vínculos (histórico `base_unit_change`) | Preço por grama não vale por mililitro; a troca só existe em insumo recém-criado, sem compras |
| D8 | Vínculo novo recusa insumo produzido, insumo inativo e fornecedor inativo; correção de preço aceita inativos | Produzido não é comprado (`SEMI_PREPARED_PURCHASE_NOT_ALLOWED`); inativo "não fica disponível para novas seleções" (documento original §6 e §9) |
| D9 | Sem rota de leitura do histórico nesta spec | YAGNI: nenhuma tela da V2 lista o histórico; o vínculo devolve a última mudança. O design pode pedir a rota (revisão na fase 4) |
| D10 | Até 20 fornecedores por insumo; lista do insumo sem paginação | `api-contract.md` §4.7 exige limite de negócio para lista sem paginação; 20 é o teto dos fardos |
| D11 | Ordem das travas insumo → fornecedor → vínculo em toda escrita de preço | Evita o impasse com a Entrada (§6.2.5) |
| D12 | Bloco `items` da gravação única como diferença, até 100 operações, com as funções das rotas por par (Revisão 1) | Decisão do usuário no design (formulário único); a tabela do Editar é paginada; uma regra para as duas portas |
| D13 | Rota `item-options` com `is_linked` e `at_supplier_limit`, até 20 resultados (Revisão 1) | Q4 do design, recomendação A: a tela não sabe quais insumos já estão vinculados; o `GET /items` não pode usar fornecedor fora da fachada (52 §6.7) |
| D14 | Sem `search` na lista de vínculos do fornecedor (Revisão 1) | A busca do Editar procura insumos para vincular, não filtra a tabela (design, Rodada 1) |

## 8. Ajustes em outras specs e docs (ao concluir)

- [Inventory 52](./SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md): revisão — `item_count` real. [Inventory 04](./SPEC-04-ITEM-LIFECYCLE-INVENTORY.md): revisão — a troca de unidade base limpa o preço dos fornecedores. `docs/inventory/SUMMARY.md` e `CHANGELOG.md`.

## 9. Critérios de aceite

- [x] Vincular, corrigir preço e desvincular pelas rotas do fornecedor, com as recusas do §4 (casos 01 a 16).
- [x] Preço recebido e devolvido na unidade de exibição, gravado na base, com histórico de toda mudança e sem histórico para o mesmo valor (casos 05 a 10).
- [x] Fornecedores do insumo no detalhe, com ordem e preço (casos 21 a 25).
- [x] Troca de unidade base limpa os preços com histórico; exclusão de insumo recém-criado leva vínculos e histórico (casos 17 e 18).
- [x] Isolamento por empresa no service e no banco (casos 19, 20, 25, 38 e 42).
- [x] Bloco `items` da gravação única, tudo ou nada, e busca para vincular (casos 31 a 43).
- [x] Concorrência sem impasse e sem duplicidade (casos 26 a 28).
- [x] Migração sobe e desce; `alembic check` limpo (casos 29 e 30).
- [x] Suíte completa do backend verde.

## 10. Casos de teste

### `test_supplier_items.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | Vincular insumo (base g, exibição kg) sem preço | `201`, `price=null`, `price_source=null`; `item_count=1` no fornecedor |
| 02 | Vincular com `price: "32.9000"` | `201`, `price="32.9000"`, `price_source=manual`; no banco `0.03290000` por g; uma linha de histórico com `actor_name` |
| 03 | Vincular o mesmo par de novo | `409 SUPPLIER_ITEM_ALREADY_LINKED`, `field=item_id` |
| 04 | Vincular a fornecedor inativo; insumo inativo; insumo produzido | `409 SUPPLIER_INACTIVE`; `409 ITEM_INACTIVE`; `409 SEMI_PREPARED_SUPPLIER_NOT_ALLOWED` |
| 05 | `PATCH` com preço novo | `200`, preço e `price_updated_at` novos; segunda linha de histórico |
| 06 | `PATCH` com o mesmo preço | `200`, sem linha nova e `price_updated_at` igual |
| 07 | `PATCH` com `price: null` | `200`, `price=null`, `price_source=manual`; histórico com `price=null` |
| 08 | `PATCH` sem a chave `price`; preço como número JSON; `"0"`; `"-1"`; `"1.12345"`; `"100000"` | `422 VALIDATION_ERROR` |
| 09 | Insumo com exibição em g: vincular a `"0.0329"` | Na base `0.03290000`; devolve `"0.0329"` |
| 10 | Trocar a exibição do insumo de kg para g depois de vincular a `"32.9000"` / kg | `GET` devolve `"0.0329"` e `unit=g` |
| 11 | `PATCH` de preço com fornecedor inativo e com insumo inativo | `200` (D8) |
| 12 | `DELETE` do vínculo | `204`; some da lista; `item_count=0`; histórico do par continua no banco |
| 13 | Vincular de novo depois do `DELETE`, sem preço | `price=null`; o histórico antigo continua |
| 14 | `PATCH`/`DELETE` de par sem vínculo | `404 SUPPLIER_ITEM_NOT_FOUND` |
| 15 | 21º fornecedor do mesmo insumo | `409 ITEM_SUPPLIER_LIMIT_REACHED` |
| 16 | `GET /suppliers/{id}/items` com paginação; com `search` (Revisão 1) | Só os do fornecedor, em ordem de nome; `meta` certo; `search` → `422` (campo extra) |
| 17 | Troca de unidade base de insumo recém-criado com dois vínculos com preço e um sem | Os dois com preço ficam `null`, `price_source=base_unit_change`, duas linhas de histórico; o sem preço não muda |
| 18 | Excluir insumo recém-criado com vínculo e histórico | `204`; vínculo e histórico apagados |
| 19 | Isolamento: insumo da empresa B no corpo; fornecedor da B no path | `404 ITEM_NOT_FOUND` com `field=item_id`; `404 SUPPLIER_NOT_FOUND` |
| 20 | Isolamento no banco: inserir direto um `SupplierItem` com `company_id` da A, fornecedor da A e insumo da B (com `begin_nested`) | `IntegrityError` da FK composta |

### `test_item_suppliers_api.py`

| # | Caso | Esperado |
|---|------|----------|
| 21 | `GET /items/{id}/suppliers` com fornecedores ativo e inativo, com e sem preço | Ativos primeiro, depois nome; `unit` do insumo; `primary_vendor_name` |
| 22 | Insumo sem fornecedores; insumo produzido | `200`, `[]` |
| 23 | Insumo de outra empresa | `404 ITEM_NOT_FOUND` |
| 24 | Cozinheiro | `403 FORBIDDEN_ROLE` |
| 25 | Vínculos da empresa B ao mesmo nome de insumo | Fora da lista da A |

### `test_supplier_save_items.py` (Revisão 1; todo `PATCH` com o `expected_updated_at` do último `GET`)

| # | Caso | Esperado |
|---|------|----------|
| 31 | `link` sem preço e com `"38.9000"` | `200`; dois vínculos; uma linha de histórico só, a do com preço |
| 32 | `set_price` com valor novo, com o mesmo valor e com `null` | Histórico só no novo e no `null` |
| 33 | `unlink` | Vínculo some; histórico do par fica |
| 34 | `item_id` em `link` e em `unlink`; 101 operações; `items: null` | `422` com `field=items` |
| 35 | Cada recusa de `link` (insumo inexistente, inativo, produzido, já vinculado, com 20 fornecedores) e de `set_price`/`unlink` (par sem vínculo) | O código do §4.1 com `field=items.{bloco}.{i}.item_id` |
| 36 | `is_active: false` e `link` na mesma gravação; `is_active: true` e `link` num fornecedor inativo | `409 SUPPLIER_INACTIVE`, `field=is_active`; `200` |
| 37 | Tudo ou nada: dois `link` válidos e um terceiro inválido, mais nome novo | Erro do terceiro; nenhum vínculo novo; nome igual |
| 38 | Isolamento: insumo da empresa B em `link` | `404 ITEM_NOT_FOUND`, `field=items.link.0.item_id` |
| 39 | Gravação só com `items` | `updated_at` do fornecedor novo; `item_count` certo |
| 40 | `set_price` com fornecedor inativo e insumo inativo | `200` (D8) |

### `test_supplier_item_options.py` (Revisão 1)

| # | Caso | Esperado |
|---|------|----------|
| 41 | `search` por nome sem acento e por SKU, com insumos vinculado, com 20 fornecedores, inativo e produzido; 25 resultados possíveis | Só brutos e ativos, em ordem de nome, no máximo 20; `is_linked` e `at_supplier_limit` certos |
| 42 | Fornecedor da empresa B; cozinheiro; sem `search` | `404 SUPPLIER_NOT_FOUND`; `403 FORBIDDEN_ROLE`; `422` |

### `test_supplier_items_concurrency.py` (`committed_company`, provado com as travas desligadas)

| # | Caso | Esperado |
|---|------|----------|
| 26 | Dois `POST` do mesmo par ao mesmo tempo | Um `201`, um `409 SUPPLIER_ITEM_ALREADY_LINKED` |
| 27 | Dois `POST` de fornecedores diferentes para um insumo com 19 vínculos | Um `201`, um `409 ITEM_SUPPLIER_LIMIT_REACHED` |
| 28 | Dois `PATCH` de preço do mesmo vínculo ao mesmo tempo | Os dois `200`; o preço final é o do segundo a gravar; duas linhas de histórico, sem `DeadlockDetected` |
| 43 | Gravações de dois fornecedores que vinculam os mesmos dois insumos, enviados em ordens opostas; e uma gravação com `set_price` ao mesmo tempo que o `PATCH` por par do mesmo vínculo | Sem `DeadlockDetected`; todos `200` |

### `test_supplier_items_migration.py` (Postgres local)

| # | Caso | Esperado |
|---|------|----------|
| 29 | `upgrade` com insumos existentes | `uq_inventory_items_company_id` criada; tabelas e FKs compostas com os nomes do §6.1 |
| 30 | `downgrade` | Tabelas e constraint removidas; schema igual ao da Inventory 52 (diff) |
