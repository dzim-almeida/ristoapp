# Inventory 52 — Fornecedores e vendedores

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-18) |
| Camada       | Backend (FastAPI) |
| Dependências | Nenhuma spec nova. Usa `core/validators` (`BRPhone`) e a estrutura do `inventory` (Inventory 01 a 51) |
| Bloqueia     | [Inventory 53](./SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) (vínculo e preço), [Inventory 54](./SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) (fornecedor na Entrada); spec de frontend das telas de Fornecedores (fase 4 da série, depois do design) |
| Referência   | [Acordo de Compras](../../../docs/purchasing/ACORDO.md) decisões 3, 7 e 8; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) F-01, F-02, F-05 e Q-05; [índice da série](../../purchasing/README.md). Figma: Fornecedores 01 Lista (`2083:1190`), 02 Cadastrar (`2085:1297`) e 03 Editar (`2085:1535`) ([links](../../../docs/purchasing/figma/LINKS.md)); [revisões pedidas pelo design](../../../docs/purchasing/figma/REVISOES-DAS-SPECS.md) |

> **Aprovada (2026-12-18):** o usuário aprovou a spec com as recomendações A das perguntas Q1 (FK composta), Q2 (preço volta no estorno), Q3 (fachada interna `supplier_bridge`) e Q4 (admin e estoquista mudam a situação) e as decisões leves.

> **Revisão 2 (2026-12-18) — leituras do `purchasing`:** as leituras de fornecedor para o `purchasing` previstas no §6.7 entraram na [Inventory 55](./SPEC-55-PURCHASING-READS-INVENTORY.md) (`get_item_supplier_links`, `get_last_purchases`, `get_supplier_summaries`), pela fachada `supplier_bridge`.

> **Revisão 1 (2026-12-18) — Editar em formulário único (design de Fornecedores, fase 4; aprovada em 2026-12-18):** o frame 03 grava dados, situação, vendedores, vínculos e preços num só "Salvar alterações", tudo ou nada ([revisões pedidas pelo design](../../../docs/purchasing/figma/REVISOES-DAS-SPECS.md) §2; Q1 a Q4 na recomendação A).
> - `PATCH /suppliers/{supplier_id}` vira a **gravação única** do Editar (§4.1): `expected_updated_at` obrigatório (`409 SUPPLIER_CHANGED`), `name`, `description`, `is_active` e `vendors` como **lista completa** (com `id` atualiza, sem `id` cria, ausente remove). O bloco `items` entra na [Inventory 53](./SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) (Revisão 1 dela).
> - Saem `PATCH /suppliers/{supplier_id}/status` e as quatro rotas de vendedor (Q2; Q3: o menu ⋮ da lista só abre o Editar). Saem `VENDOR_LIMIT_REACHED` e `VENDOR_IS_PRIMARY`: o limite e o principal viram validação do corpo (`422`).
> - Erro de negócio para no primeiro e traz o caminho da linha em `field` (`vendors.{i}.id`), como o `core/errors.py` já monta para o `422`.
> - Toda gravação que muda algo grava `suppliers.updated_at`; a Entrada (Inventory 54) e as rotas por par da 53 não.
> - O aviso de nome parecido saiu do design (fica o `409`). Casos 08 a 11, 17 a 27 e 29 revistos; casos 33 a 37 novos.

> **Revisão 2 (2026-12-18):** `item_count` passou a contar `supplier_items` com a [Inventory 53](./SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) (`count_items_by_supplier` real). `suppliers.updated_at` é gravado com `clock_timestamp()` (não `now()`): duas gravações na mesma transação precisam diferir. Arquivo de apoio fora da lista: `tests/modules/inventory/conftest.py` (`purge_company` apaga fornecedores). Docs do §8: `rules/backend-architecture.md` e `CODEMAP.md`.

---

## 1. Objetivo

O restaurante cadastra seus **fornecedores** (nome, descrição, Ativo/Inativo, nunca excluídos) e os **vendedores** de cada um (nome e telefone brasileiro), com **um vendedor principal**. A lista tem busca por fornecedor ou vendedor, filtro de situação, vendedor principal e número de insumos vinculados. Admin e estoquista operam; o cozinheiro não acessa. A tela de edição grava tudo num só "Salvar alterações", tudo ou nada (Revisão 1).

O fornecedor mora no `inventory` (decisão 7), em tabelas sem prefixo `inventory_` e em arquivos próprios, para uma extração futura ser barata.

## 2. Escopo

**Dentro:** tabelas `suppliers` e `supplier_vendors`, com a migração; rotas de fornecedor: lista, cadastro (com vendedores), detalhe e a **gravação única** do Editar (dados, situação e vendedores, Revisão 1; a Inventory 53 acrescenta o bloco `items`); `item_count` na lista e no detalhe, contado de `supplier_items` (tabela da [Inventory 53](./SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md); nesta spec é sempre `0` e a 53 liga a contagem, §6.4); a fachada interna `services/supplier_bridge.py` nasce aqui, vazia de regra, com o teste de arquitetura que a protege (§6.7; Q3).

**Fora:** vínculo insumo × fornecedor e preço ([53](./SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md)); fornecedor na Entrada ([54](./SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md)); telas (spec de frontend, depois do design); auditoria das edições de fornecedor e vendedor (o documento original pedia; a V2 não traz, e "tudo que o escopo não cita saiu do MVP"; D9); aviso de nome parecido (o design o removeu, [links do Figma](../../../docs/purchasing/figma/LINKS.md); o backend recusa só o nome igual, D4); rotas por ação de vendedor e de situação (removidas na Revisão 1); busca por telefone (dado pessoal não vai em query string, `api-contract.md` §1.5; D6); exclusão de fornecedor (nunca, decisão 8: inativar é o caminho); compra avulsa a partir do fornecedor, WhatsApp e "insumos abaixo dos limites" na lista (fora do MVP, V2 §11).

## 3. Arquivos afetados

Em `backend/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/inventory/database/supplier_model.py` | criar | `Supplier`, `SupplierVendor` (§6.1) |
| `.../database/supplier_repository.py` | criar | Consultas e escritas de fornecedor e vendedor, todas por `company_id` (§6.3) |
| `.../schemas/suppliers.py` | criar | Requests, query e `Out` (§5) |
| `.../services/suppliers.py` | criar | Casos de uso (§6.4) |
| `.../services/supplier_bridge.py` | criar | Fachada interna, vazia nesta spec (§6.7) |
| `.../routers/suppliers.py` | criar | Rotas do §4 |
| `.../errors.py`, `constants.py` | alterar | Bloco `# --- suppliers (Inventory 52)` (§6.5); limites (§6.6) |
| `src/main.py` | alterar | `include_router` (composição) |
| `alembic/env.py` | alterar | `import src.modules.inventory.database.supplier_model  # noqa: F401` (sem isso o autogenerate tenta apagar as tabelas) |
| `alembic/versions/<rev>_inventory_create_suppliers.py` | criar | §6.8 |
| `src/modules/inventory/README.md` | alterar | Linhas de `routers/`, `schemas/`, `services/` e `database/` citam fornecedores e a fachada |
| `tests/test_architecture.py` | alterar | Teste novo da fachada (§6.7, caso 30) |
| `tests/modules/inventory/conftest.py` | alterar | Fixtures `make_supplier` e `make_vendor` (empresa A por padrão) |
| `tests/modules/inventory/test_suppliers.py` | criar | Casos 01 a 17 e 33 a 37 |
| `.../test_supplier_vendors.py` | criar | Casos 18 a 27 (bloco `vendors` da gravação única) |
| `.../test_suppliers_concurrency.py` | criar | Casos 28 e 29 (`committed_company`) |
| `.../test_suppliers_migration.py` | criar | Casos 31 e 32 (Postgres local, padrão de `test_item_groups_cmv_migration.py`) |

Conferido no código (2026-12-18): `src/main.py` já aplica `Cache-Control: no-store` a todo `/api/v1/inventory` (`NO_STORE_PREFIXES`): as rotas novas herdam e o telefone não fica em cache. `BRPhone` (`core/validators/types.py`) normaliza para só dígitos (DDD + 8 ou 9 dígitos, aceita `+55`) e recusa com "Telefone inválido. Informe DDD e número."; o `users.phone` usa o `CHECK phone ~ '^[0-9]{10,11}$'`, repetido aqui. `clean_name`/`normalize_name` e `escape_like` são os da busca de categorias e grupos (`normalized_name ILIKE`). `InventoryWriterContext` é admin e estoquista (`require_roles` recusa com `403 FORBIDDEN_ROLE`). Head do Alembic: `da9b1aaa41cd` (encadear no head do momento se outra migração entrar antes). Nenhum teste de hoje quebra (tabelas e rotas novas; nada entra no `public.py`).

## 4. Contrato da API

Prefixo `/api/v1/inventory`. Todas: `InventoryWriterContext` (admin e estoquista; **cozinheiro `403 FORBIDDEN_ROLE`**, decisão 3). Rotas estáticas antes das com `{supplier_id}`.

| Método e rota | Sucesso | Corpo |
|---------------|---------|-------|
| `GET /suppliers` | `200` | `PaginatedResponse[SupplierListOut]`; query `ListSuppliersQuery` |
| `POST /suppliers` | `201` | `SuccessResponse[SupplierOut]` |
| `GET /suppliers/{supplier_id}` | `200` | `SuccessResponse[SupplierOut]` |
| `PATCH /suppliers/{supplier_id}` | `200` | `SuccessResponse[SupplierOut]`; gravação única do Editar (§4.1, Revisão 1) |

Ordem fixa da lista: `normalized_name`, depois `id`. Sem `sort` (D5).

### 4.1. Gravação única do Editar (Revisão 1)

Forma de `PATCH` com listas: `api-contract.md` §2 (sem `PUT`) e o precedente `PATCH /recipes/{recipe_id}` (Tech-spec 03 §4.6). Exemplo fictício: `{ "expected_updated_at": "2026-12-15T14:03:11.204Z", "name": "Distribuidora Alvorada", "is_active": true, "vendors": [{ "id": "8b0e…", "name": "Mariana Souza", "phone": "11912345678", "is_primary": true }, { "name": "Renata Faria", "phone": "11974560011", "is_primary": false }] }`.

| Campo | Ausente | Enviado |
|-------|---------|---------|
| `expected_updated_at` | `422` (obrigatório, Q1) | Igual ao `updated_at` atual do fornecedor; senão `409 SUPPLIER_CHANGED` |
| `name`, `description` | Não muda | `name: null` → `422`; `description: null` limpa |
| `is_active` | Não muda | Grava a situação (o mesmo valor não muda nada); `null` → `422` |
| `vendors` | Vendedores não mudam | **Lista completa**, até 10: linha com `id` atualiza aquele vendedor; sem `id` cria; vendedor atual cujo `id` não veio é removido. `[]` remove todos; `null` → `422` |
| `items` | Vínculos não mudam | Bloco da [Inventory 53](./SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) §4.1 |

Tudo numa transação: o primeiro erro desfaz tudo. Corpo sem mudança efetiva (só o `expected_updated_at`, ou tudo igual ao gravado) → `200`, nada gravado, `updated_at` igual. Regras e ordem no §6.2.

Erros:

| Código | Status | `field` | Quando |
|--------|--------|---------|--------|
| `SUPPLIER_NOT_FOUND` | `404` | — | Fornecedor inexistente ou de outra empresa |
| `SUPPLIER_ALREADY_EXISTS` | `409` | `name` | Mesmo nome normalizado na empresa (ativo ou inativo; a mensagem diz qual) |
| `VENDOR_NOT_FOUND` | `404` | `vendors.{i}.id` | `id` de vendedor inexistente, de outro fornecedor ou de outra empresa, na gravação única |
| `SUPPLIER_CHANGED` | `409` | — | `expected_updated_at` diferente do `updated_at` atual (outra pessoa salvou antes) |
| `VALIDATION_ERROR` | `422` | por campo (caminho, `vendors.1.phone`) | Corpo inválido: nome curto ou longo, telefone inválido, mais de um principal, mais de 10 vendedores, `id` de vendedor repetido, `expected_updated_at` ausente, `name`/`is_active`/`vendors` `null`, campo extra, `status` fora do enum |
| `FORBIDDEN_ROLE` | `403` | — | Cozinheiro, em qualquer rota |

Mensagens (texto de tela, PT-BR): `SUPPLIER_NOT_FOUND` "Fornecedor não encontrado."; `SUPPLIER_ALREADY_EXISTS` "Já existe um fornecedor com este nome." · inativo: "Já existe um fornecedor inativo com este nome. Reative-o em vez de cadastrar outro."; `VENDOR_NOT_FOUND` "Vendedor não encontrado."; `SUPPLIER_CHANGED` "Este fornecedor foi alterado por outra pessoa depois que você abriu a tela. Recarregue para ver as mudanças."

## 5. Schemas (`schemas/suppliers.py`)

Mensagens de validação vão ao usuário final (`422 error.details`): PT-BR. Identificadores e comentários em inglês.

| Tipo / schema | Campos e regras |
|---------------|-----------------|
| `SupplierName` | `clean_name` + 2 a `SUPPLIER_NAME_MAX_LENGTH` |
| `SupplierDescription` | até `SUPPLIER_DESCRIPTION_MAX_LENGTH`, `blank_to_none` (de `schemas/items.py`): texto vazio = não informado |
| `VendorName` | `clean_name` + 2 a `VENDOR_NAME_MAX_LENGTH` |
| `SupplierStatusFilter` | `StrEnum`: `active`, `inactive` |
| `ListSuppliersQuery(PaginationParams)` | `extra="forbid"`; `search` (aparado, até `SUPPLIER_NAME_MAX_LENGTH`; vazio vira `None`; nome do fornecedor ou do vendedor, sem acento, D6; nunca o telefone, `api-contract` §1.5), `status` (`None` = todos) |
| `VendorRequest` | `extra="forbid"`; `name`, `phone: BRPhone` (só dígitos depois da validação: DDD + número), `is_primary = False` |
| `CreateSupplierRequest` | `extra="forbid"`; sem `company_id`, `created_by` nem `is_active` (nasce ativo, documento original §3); `name`, `description`, `vendors` (até `VENDORS_PER_SUPPLIER_MAX`, `[]`); validador: mais de um principal → "Escolha um só vendedor principal." (`field_error`, `field vendors`) |
| `VendorUpsertRequest(VendorRequest)` | `id: UUID \| None`: linha da lista do Editar (com `id` atualiza, sem `id` cria) |
| `UpdateSupplierRequest` | A gravação única (Revisão 1), `extra="forbid"`: só os campos enviados mudam (`model_fields_set`); `expected_updated_at: datetime` (token de concorrência otimista: o `updated_at` que o formulário carregou, Q1), `name` (`None` = não muda), `description` (`null` limpa), `is_active: StrictBool \| None`, `vendors` (lista completa, até 10, ou `None`); a 53 acrescenta `items: SupplierItemChanges \| None`. Validador `check_vendors`: um só principal e "Vendedor repetido na lista." (`id` duplicado) |
| `VendorOut` | `id`, `name`, `phone` (só dígitos; a tela formata), `is_primary` |
| `SupplierListOut` | `id`, `name`, `is_active`, `primary_vendor` (`VendorOut \| None`), `vendor_count`, `item_count` (vinculados, ativos e inativos, Inventory 53), `updated_at` |
| `SupplierOut` | `id`, `name`, `description`, `is_active`, `vendors` (principal primeiro, depois por nome), `item_count`, `created_at`, `updated_at` |

- `UpdateSupplierRequest.name: null` explícito → `422` ("Informe o nome."): o nome nunca é apagado. Mesmo padrão para `is_active` e `vendors` (`null` → `422`; `vendors: []` remove todos). Seguir o aprendizado `_shared/2026-10-08-pydantic-optional-string-constraints.md` (restrições só no ramo `str`).
- `field_error` e `blank_to_none` vêm de `schemas/items.py` (já usados por `schemas/movements.py`).

## 6. Especificação técnica

### 6.1. Models (`database/supplier_model.py`)

Separado do `model.py` para que uma extração futura mova arquivos, não linhas.

- **`Supplier`** (`suppliers`; mixins UUID, timestamp, tenant e audit; nunca excluído: inativado, decisão 8 de Compras): `UniqueConstraint(company_id, normalized_name)` (`SUPPLIER_UNIQUE_NAME_CONSTRAINT = "uq_suppliers_company_normalized_name"`), `UniqueConstraint(company_id, id)` (`uq_suppliers_company_id`, alvo das FKs compostas que mantêm vendedor, vínculo e preço numa só empresa, Q1), `CHECK name <> ''`; `name`, `normalized_name` (`SUPPLIER_NAME_MAX_LENGTH`), `description` (`SUPPLIER_DESCRIPTION_MAX_LENGTH`, nulo), `is_active` (`server_default true`); `vendors` (`relationship`, `lazy="raise"`, `passive_deletes`).
- **`SupplierVendor`** (`supplier_vendors`): FK composta `(company_id, supplier_id) → suppliers (company_id, id)` `RESTRICT` (`fk_supplier_vendors_supplier_suppliers`, nome explícito: o `NAMING_CONVENTION` usa só a primeira coluna e daria nome enganoso); índice parcial único `VENDOR_PRIMARY_INDEX = "uq_supplier_vendors_primary"` em `supplier_id WHERE is_primary` (um principal por fornecedor, mesmo sob concorrência, decisão 8); `CHECK phone ~ '^[0-9]{10,11}$'` e `name <> ''`; `supplier_id` (indexado), `name`, `normalized_name` (busca, D6), `phone` (`String(11)`, só dígitos), `is_primary` (`server_default false`).

As constantes de nome de constraint ficam no `supplier_model.py`, como as do `model.py`, para o service reconhecer a corrida pelo nome (`categories.constraint_name`). Sem índice extra de lista: `uq_suppliers_company_normalized_name` já serve a ordem e o filtro por empresa.

### 6.2. Regras de negócio

1. **Cadastro** (`POST /suppliers`): nasce ativo. Com vendedores e nenhum principal, o **primeiro** vira principal (documento original §4: "o primeiro contato pode vir marcado"); com um marcado, ele é o principal. Fornecedor sem vendedor é válido (D3).
2. **Nome único** por empresa, pela forma normalizada (sem acento, sem caixa, espaços colapsados), ativo ou inativo (D4).
3. **Situação:** `is_active` na gravação única (Revisão 1); o mesmo valor não muda nada (`updated_at` igual). Inativo continua editável (dados e vendedores); só deixa de aparecer em novas escolhas, regra que a Inventory 53 e a 54 aplicam (vínculo novo e Entrada).
4. **Vendedores na gravação** (`vendors`, Revisão 1): lista completa, até 10. Com `id` atualiza nome, telefone e principal; sem `id` cria; vendedor atual cujo `id` não veio é removido (exclusão física: nada referencia vendedor na Onda 1). `[]` remove todos (o fornecedor pode ficar sem vendedores). Com vendedores e nenhum principal, o **primeiro** vira principal (regra do cadastro). `id` de outro fornecedor ou empresa → `404 VENDOR_NOT_FOUND`, `field=vendors.{i}.id`.
5. **Ordem de escrita dos vendedores:** remove os que saíram, `clear_primary`, `flush`, atualiza e cria; o índice parcial nunca vê dois principais.
6. **Gravação única, tudo ou nada** (Revisão 1), numa transação, nesta ordem: fornecedor do path sem trava (`404 SUPPLIER_NOT_FOUND`) → insumos do bloco `items` (Inventory 53 §6.2.5) → fornecedor travado (regra 7) e `expected_updated_at` (`409 SUPPLIER_CHANGED`) → dados e situação (`409 SUPPLIER_ALREADY_EXISTS`) → vendedores → vínculos (Inventory 53) → `updated_at` → `commit`. O primeiro erro de negócio desfaz tudo e traz o caminho da linha em `field`. Se algo mudou, `suppliers.updated_at = now` explícito (vendedor e vínculo não tocam a linha do fornecedor, e o `TimestampMixin` não perceberia). A Entrada (Inventory 54) e as rotas por par da 53 **não** mudam o `updated_at` do fornecedor: preço de vínculo não é edição do cadastro e segue "o último valor vence" (decisão 9).
7. **A gravação única trava o fornecedor** com `FOR NO KEY UPDATE` (`with_for_update(key_share=True)`, aprendizado `_shared/2026-12-12-for-update-parent-deadlocks-fk-insert.md`) e `populate_existing=True` (aprendizado `_shared/2026-11-05-for-update-returns-stale-identity-map.md`) antes de conferir o `expected_updated_at` e mexer nos vendedores. A trava serializa duas gravações; o índice parcial do principal é a última defesa.
8. `created_by` vem do contexto; `company_id` só do `SecurityContext`. Toda leitura por id filtra `company_id`; fornecedor ou vendedor de outra empresa → `404`.

### 6.3. `database/supplier_repository.py`

| Função | O que faz |
|--------|-----------|
| `get_supplier(..., lock=False)` | Com os vendedores (`selectinload`); `lock`: `FOR NO KEY UPDATE` só da linha do fornecedor (§6.2.7) |
| `find_supplier_by_name(..., normalized_name)` | Para dizer ativo ou inativo no `409` |
| `list_suppliers(..., search, status, offset, limit) -> (list[SupplierListRow], total)` | Uma página mais o total; `SupplierListRow`: fornecedor, vendedor principal (ou `None`), contagem de vendedores e de insumos, em número fixo de consultas (nunca uma por linha). `search`: `normalized_name ILIKE` do fornecedor, ou `EXISTS` vendedor do fornecedor com `normalized_name ILIKE` (`escape_like`) |
| `clear_primary(..., supplier_id)` | `UPDATE ... SET is_primary = false WHERE company_id AND supplier_id AND is_primary` |
| `add_supplier`, `add_vendor`, `delete_vendor` | Escritas (os vendedores vêm com `get_supplier`: a gravação única os casa por `id` em memória, Revisão 1) |

`item_count` desta spec vem de `count_items_by_supplier(..., supplier_ids) -> dict` que devolve `{}` até a Inventory 53 criar `supplier_items` e trocar o corpo (§6.4). `escape_like` é o do `database/repository.py`, importado de lá (mesmo módulo, camada igual).

### 6.4. `services/suppliers.py`

`list_suppliers(session, ctx, query)`, `create_supplier(session, ctx, payload)`, `get_supplier_out(session, ctx, supplier_id)` e `save_supplier(session, ctx, supplier_id, payload)` (a gravação única, na ordem do §6.2.6; tudo ou nada).

- Cada caso de uso faz um `commit` e devolve o `Out` relido (`get_supplier_out`).
- Nome duplicado: confere antes (`find_supplier_by_name`, para dizer ativo ou inativo) e trata a corrida pelo `IntegrityError` com o nome da constraint (`categories.constraint_name`), com a mesma resposta (`409 SUPPLIER_ALREADY_EXISTS`).
- Troca do principal: `clear_primary` e depois marca o escolhido, com `session.flush()` entre os dois.
- Logs só com ids e contagens (`company_id`, `supplier_id`, `actor_id`; vendedores criados, atualizados e removidos): nunca nome nem telefone (`backend-architecture.md` §6, "Logs").

### 6.5. `errors.py`

Bloco novo `# --- suppliers (Inventory 52)` com `supplier_not_found()`, `supplier_already_exists(*, inactive: bool)`, `vendor_not_found(field)` e `supplier_changed()`, nos códigos e mensagens do §4. A Inventory 53 e a 54 acrescentam no mesmo bloco.

### 6.6. `constants.py`

Bloco `# --- suppliers (Inventory 52) ---`: `SUPPLIER_NAME_MAX_LENGTH = 120` (2 a 120, documento original §3), `SUPPLIER_DESCRIPTION_MAX_LENGTH = 500`, `VENDOR_NAME_MAX_LENGTH = 150` (como `PersonName`), `VENDORS_PER_SUPPLIER_MAX = 10`.

### 6.7. Fachada interna (`services/supplier_bridge.py`) e teste de arquitetura (Q3, recomendação A)

A decisão 7 pede que "o resto do `inventory` use fornecedor só por funções de um bloco dedicado". Importar o `public.py` de dentro do próprio módulo cria import circular (`public.py` importa `services/movements.py`). Por isso:

- `services/supplier_bridge.py` é a **única porta** pela qual o resto do `inventory` (insumos, movimentações, livro-razão) usa fornecedor. Nasce só com a docstring e `__all__ = []`; a 53 e a 54 acrescentam as funções.
- Os **arquivos de fornecedor** são `database/supplier_model.py`, `database/supplier_repository.py`, `schemas/suppliers.py`, `services/suppliers.py`, `services/supplier_items.py` (Inventory 53), `services/supplier_bridge.py` e `routers/suppliers.py`.
- Teste novo em `tests/test_architecture.py` (caso 30): nenhum arquivo de `src/modules/inventory/` **fora** desse conjunto importa arquivo de fornecedor que não seja `services/supplier_bridge.py`. Exceção: `public.py`, que pode reexportar da fachada.
- Os arquivos de fornecedor podem importar o resto do `inventory` (insumos, unidades, erros, `lock_item`): a direção é fornecedor → estoque, como será depois da extração (`purchasing → inventory`).
- O `public.py` só ganha o que outro módulo usa (YAGNI, `backend-architecture.md` §4.2): na Onda 1, as duas funções da decisão 5 ([Inventory 54](./SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md)); as leituras de fornecedor para o `purchasing` entram nas specs da Onda 2.

### 6.8. Migração (`inventory: create suppliers`)

`upgrade()`: cria `suppliers` (com `uq_suppliers_company_normalized_name`, `uq_suppliers_company_id`, `ck_suppliers_name_not_blank`, FKs de `TenantMixin`/`AuditMixin`) e `supplier_vendors` (FK composta, índice parcial `uq_supplier_vendors_primary`, `ck_supplier_vendors_phone_digits`, `ck_supplier_vendors_name_not_blank`, índices em `supplier_id` e `company_id`). `downgrade()`: apaga `supplier_vendors` e `suppliers`, nessa ordem; **apaga os dados das duas tabelas** (a validação pede confirmação do usuário, `AGENT.md` §6.2). Revisar o autogenerate à mão (skill `migration`): nomes das constraints, a FK composta e o índice parcial com `postgresql_where`; depois, `uv run alembic check` sem operações pendentes.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Rotas em `/api/v1/inventory/suppliers` e arquivos próprios (`*_model`, `*_repository`, `schemas/suppliers.py`, `services/suppliers.py`, `routers/suppliers.py`) | Decisão 7 e §3 do acordo: fornecedor no `inventory`, pronto para extração |
| D2 | Todas as rotas para admin e estoquista, inclusive a situação; cozinheiro `403` | Decisão 3 (admin e estoquista operam Compras; o cozinheiro não acessa). O documento original reservava a inativação ao gerente "até validação final": **Q4**, recomendação A (aprovada) |
| D3 | Fornecedor pode existir sem vendedor e sem insumo | Decisão 8 e Q-05 da V2 (sem insumo); sem vendedor pela mesma lógica: o contato não é necessário para receber |
| D4 | Nome único por empresa pela forma normalizada, ativo ou inativo; nome parecido fica para a tela | Evita dois cadastros do mesmo fornecedor; o aviso de "possível duplicado" do documento original é de interface |
| D5 | Lista em ordem fixa (nome, depois id), sem `sort` | A V2 (F-05) não pede ordenação; o documento original pedia, mas saiu do MVP |
| D6 | Busca pelo nome do fornecedor ou do vendedor, sem acento, com `normalized_name` também no vendedor; nunca pelo telefone | F-05; telefone em query string é proibido (`api-contract.md` §1.5) |
| D7 | Primeiro vendedor vira principal; principal único por índice parcial e trava do fornecedor | Decisão 8 ("um principal") e documento original §4 |
| D8 | Vendedor sai por exclusão física (ausente da lista da gravação única); o principal é sempre um quando há vendedores (Revisão 1) | Nada referencia vendedor na Onda 1; o pedido (Onda 2) guarda o fornecedor, não o vendedor (decisão 10) |
| D9 | Sem trilha de auditoria de fornecedor e vendedor no MVP; `created_by` e `updated_at` ficam nas linhas | A V2 não traz auditoria de fornecedor; o `inventory_audit_logs` é do insumo (índice por `item_id`, `CHECK` de `entity_type`) e misturá-lo encareceria a extração. O preço tem histórico próprio (Inventory 53) |
| D10 | FK composta `(company_id, supplier_id)` → `suppliers(company_id, id)` | **Q1**, recomendação A (aprovada): o banco garante que vendedor, vínculo e preço nunca cruzam empresas; a checagem no service continua |
| D11 | Fachada interna `services/supplier_bridge.py` com teste de arquitetura | **Q3**, recomendação A (aprovada) (§6.7) |
| D12 | Editar grava por uma rota única, tudo ou nada; saem as rotas de vendedor e de situação (Revisão 1) | Decisão do usuário no design (formulário único) e Q2/Q3, recomendação A: uma porta só para a mesma escrita |
| D13 | `expected_updated_at` obrigatório na gravação única (Revisão 1) | Q1 do design, recomendação A: `vendors` é lista completa, e salvar um formulário velho apagaria o vendedor que outra pessoa incluiu |
| D14 | `updated_at` do fornecedor muda em toda gravação que altera algo; Entrada e rotas por par da 53 não mudam (Revisão 1) | O "Atualizado em" do frame 03 e o token da D13 precisam refletir vendedores e vínculos; o preço segue "o último valor vence" (decisão 9) |

## 8. Ajustes em outras specs e docs (ao concluir)

`docs/inventory/SUMMARY.md` e `CHANGELOG.md` (fornecedores e vendedores); `rules/backend-architecture.md` §4: parágrafo "Fornecedores (Inventory 52 a 54)" com a fachada e o conjunto de arquivos; `CODEMAP.md`: a linha do `purchasing` cita o backend de fornecedores no `inventory`; `specs/purchasing/README.md`: situação da spec.

## 9. Critérios de aceite

- [x] Admin e estoquista cadastram, leem, editam, inativam e reativam fornecedores; o cozinheiro recebe `403` em toda rota (casos 01 a 12).
- [x] Nome único por empresa, também sob corrida (casos 04, 05 e 28).
- [x] Lista com busca por fornecedor ou vendedor, filtro de situação, vendedor principal, `vendor_count` e `item_count`, paginada (casos 13 a 16).
- [x] Vendedores pela gravação única: telefone brasileiro, até 10, um principal, criar, atualizar e remover numa gravação, também sob corrida (casos 18 a 27 e 29).
- [x] Gravação única tudo ou nada, com `expected_updated_at` e `updated_at` (casos 33 a 37).
- [x] Isolamento: nada de outra empresa é lido ou alterado (casos 17 e 27).
- [x] Fachada protegida pelo teste de arquitetura (caso 30).
- [x] Migração sobe e desce (casos 31 e 32); `uv run alembic check` sem pendências.
- [x] Suíte completa do backend verde (`TEST_DB=local uv run pytest`).

## 10. Casos de teste

Todo `PATCH /suppliers/{supplier_id}` dos casos leva o `expected_updated_at` do último `GET` (Revisão 1), salvo onde o caso diz outra coisa.

### `test_suppliers.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | Admin `POST /suppliers` só com nome | `201`, `is_active=true`, `vendors=[]`, `item_count=0`, `description=null` |
| 02 | Estoquista `POST /suppliers` com dois vendedores, nenhum principal | `201`; o primeiro da lista é o principal; `vendors` com o principal primeiro |
| 03 | Cadastro com o segundo vendedor marcado como principal | Só ele é principal |
| 04 | Nome igual a um existente com acento e caixa diferentes ("Açougue  Bom" × "acougue bom") | `409 SUPPLIER_ALREADY_EXISTS`, `field=name`, mensagem do ativo |
| 05 | Nome igual a um inativo | `409`, mensagem do inativo |
| 06 | Corpo inválido: nome com 1 caractere ou 121; telefone "123"; dois principais; 11 vendedores; `is_active` no corpo; `company_id` no corpo | `422 VALIDATION_ERROR` com o campo |
| 07 | `GET /suppliers/{id}` | `200` com vendedores (principal primeiro, depois por nome) e telefone só dígitos (`"+55 (11) 98765-4321"` entra como `"11987654321"`) |
| 08 | `PATCH /suppliers/{id}` com `description: null` | Descrição apagada; nome igual |
| 09 | `PATCH` com `name: null` | `422` |
| 10 | `PATCH` com `is_active: false`, depois `true` | `200` em cada; o mesmo valor de novo não muda `updated_at` |
| 11 | Fornecedor inativo: `PATCH` com nome novo e um vendedor novo | `200` (inativo continua editável) |
| 12 | Cozinheiro em cada rota do §4 | `403 FORBIDDEN_ROLE` |
| 13 | `GET /suppliers` sem filtro | Todos, em ordem de nome; `meta` certo; `primary_vendor`, `vendor_count`, `item_count=0` |
| 14 | `search` pelo nome do fornecedor sem acento e pelo nome de um vendedor | Acha nos dois casos; `search` em branco é ignorado |
| 15 | `status=active` e `status=inactive`; `status=outro` | Só os pedidos; `422` no valor fora do enum |
| 16 | Página 2 com `page_size=1` | Um fornecedor, `total_items` certo |
| 17 | Isolamento: fornecedor da empresa B em `GET`, `PATCH` e na lista da empresa A | `404 SUPPLIER_NOT_FOUND`; fora da lista |
| 33 | `PATCH` com `expected_updated_at` antigo | `409 SUPPLIER_CHANGED`; nada gravado |
| 34 | `PATCH` sem `expected_updated_at`; com `is_active: null`; com `vendors: null` | `422` |
| 35 | `PATCH` só com o `expected_updated_at`; com tudo igual ao gravado | `200`; `updated_at` igual |
| 36 | `PATCH` que muda só `vendors` | `updated_at` do fornecedor novo; o `GET` devolve o novo |
| 37 | Tudo ou nada: nome novo válido + `vendors` com `id` de outro fornecedor | `404 VENDOR_NOT_FOUND`; nome igual ao de antes |

### `test_supplier_vendors.py`

| # | Caso | Esperado |
|---|------|----------|
| 18 | `vendors` com um vendedor novo, `is_primary=false`, num fornecedor sem vendedores | `200`, vira principal |
| 19 | `vendors` com o atual (`id`) e um novo com `is_primary=true` | O novo é o principal; o anterior não |
| 20 | `vendors` com 11 linhas; com dois principais; com `id` repetido | `422` com `field=vendors` |
| 21 | Linha com `id` muda nome e telefone; telefone inválido | `200`; `422` com `field=vendors.0.phone` |
| 22 | Trocar o principal entre dois atuais; reenviar a mesma lista | Troca; a mesma lista não muda nada (`updated_at` igual) |
| 23 | Omitir um vendedor não principal | Removido do detalhe |
| 24 | Omitir o principal e marcar outro como principal | `200`; o outro é o principal |
| 25 | `vendors: []` | Todos removidos; `primary_vendor=null` na lista |
| 26 | `id` de vendedor de outro fornecedor da mesma empresa | `404 VENDOR_NOT_FOUND`, `field=vendors.{i}.id`; nada gravado |
| 27 | Isolamento: `id` de vendedor da empresa B; fornecedor da B | `404` |

### `test_suppliers_concurrency.py` (`committed_company`, provado com as travas desligadas por um plugin no scratchpad)

| # | Caso | Esperado |
|---|------|----------|
| 28 | Dois `POST /suppliers` com o mesmo nome ao mesmo tempo | Um `201` e um `409 SUPPLIER_ALREADY_EXISTS`, nunca `500` |
| 29 | Duas gravações com o mesmo `expected_updated_at`, cada uma com um principal diferente | Um `200` e um `409 SUPPLIER_CHANGED`; sempre um só principal |

### `tests/test_architecture.py`

| # | Caso | Esperado |
|---|------|----------|
| 30 | Arquivos do `inventory` fora do conjunto de fornecedor (§6.7) | Nenhum importa arquivo de fornecedor além de `services/supplier_bridge.py`; `public.py` é a exceção |

### `test_suppliers_migration.py` (Postgres local, `skipif TEST_DB != "local"`)

| # | Caso | Esperado |
|---|------|----------|
| 31 | `upgrade` a partir de `da9b1aaa41cd` | Tabelas, constraints com os nomes do §6.1, índice parcial do principal |
| 32 | `downgrade` | Tabelas removidas; o resto do schema igual ao de antes (diff do schema, aprendizado `_shared/2026-12-04-downgrade-checked-by-schema-diff.md`) |
