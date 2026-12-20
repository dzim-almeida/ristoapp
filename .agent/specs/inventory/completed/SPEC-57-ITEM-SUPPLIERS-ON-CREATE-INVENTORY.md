# Inventory 57 — Fornecedores no cadastro do insumo (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-20) — revisão 1 |
| Camada       | Backend (FastAPI) |
| Dependências | [Inventory 53](./SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) (`stage_link`, `apply_price`, ordem das travas); [Inventory 52](./SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) (a fachada `supplier_bridge`) |
| Bloqueia     | [Inventory 58](./SPEC-58-FRONT-ITEM-SUPPLIERS-ON-CREATE-INVENTORY.md) (a seção "Fornecedores" do cadastro) |
| Referência   | [Acordo de Compras](../../../docs/purchasing/ACORDO.md) decisões 7 e 9; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) I-02; pedido do usuário em 2026-12-20 ("falta a opção de escolher fornecedor na criação do insumo"), abordagem **atômica** escolhida por ele |

> **Revisão 1 (2026-12-20) — implementação:** (1) **A recusa de fornecedor vem antes de qualquer escrita.** `stage_item` chama `supplier_bridge.lock_new_item_suppliers` logo depois da checagem de nome e SKU e **antes** de criar o insumo: trava os fornecedores (`FOR SHARE`, por id) e recusa o inexistente (`SUPPLIER_NOT_FOUND`) e o inativo (`SUPPLIER_INACTIVE`) na linha, devolvendo os fornecedores travados (`LockedSuppliers`); depois do saldo, `stage_new_item_links` só vincula (`stage_link`). Motivo: a sessão de teste é uma só e não desfaz um erro no meio da requisição, e recusar antes de gravar é mais barato e não deixa nada para desfazer (a produção também desfaz, porque `get_db` fecha a sessão sem `commit`). §6.2 e §6.3 valem com essas duas funções no lugar de `stage_links_of_new_item` sozinha. (2) Os testes ficam em `backend/tests/modules/inventory/`. (3) O caso 16 usa um atraso depois da leitura **com trava** da gravação única (`_slow_locked_read`), porque a primeira leitura do fornecedor naquela rota não trava; provado: sem o `FOR SHARE` o caso 16 falha. (4) Verificado: suíte do backend inteira (ver o resumo); `ruff` não foi usado como critério (o repositório já tem centenas de achados anteriores).

## 1. Objetivo

`POST /api/v1/inventory/items` passa a aceitar a lista opcional `suppliers` (fornecedor e preço opcional de cada um) e grava o insumo, as embalagens, o saldo inicial **e os vínculos com os preços na mesma transação**: tudo ou nada. A tela do cadastro (Inventory 58) não precisa de uma segunda chamada, e um vínculo recusado não deixa um insumo criado pela metade.

## 2. Escopo

**Dentro do escopo**
- Campo `suppliers` no corpo do cadastro (até 20, sem fornecedor repetido), validado no schema.
- Gravação dos vínculos em `stage_item` pela fachada `supplier_bridge`, com as regras de vínculo da Inventory 53 e a primeira linha do histórico de preço (origem `manual`).
- Erros por linha (`suppliers.{i}.supplier_id`, `suppliers.{i}.price`).
- Testes, inclusive de concorrência e de que a **importação** não muda.

**Fora do escopo**
- Fornecedor na importação por planilha: segue sem fornecedor (`ImportItemRequest` herda o campo, mas a importação nunca o preenche).
- Mudança do `ItemOut` (a resposta é a de hoje; os vínculos se leem em `GET /items/{id}/suppliers`).
- Rotas por par e a gravação única do fornecedor: não mudam (Inventory 53).
- Tela: [Inventory 58](./SPEC-58-FRONT-ITEM-SUPPLIERS-ON-CREATE-INVENTORY.md).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/schemas/items.py` | alterar | `NewItemSupplierRequest` e o campo `CreateItemRequest.suppliers` com a validação de repetidos (§5) |
| `backend/src/modules/inventory/services/items.py` | alterar | `stage_item` chama `supplier_bridge.stage_new_item_links` depois do saldo inicial; o log `inventory_item_created` ganha `suppliers` (§6.1) |
| `backend/src/modules/inventory/services/supplier_bridge.py` | alterar | `stage_new_item_links` (e em `__all__`) (§6.2) |
| `backend/src/modules/inventory/services/supplier_items.py` | alterar | `stage_links_of_new_item`, que trava os fornecedores e chama `stage_link` (§6.3) |
| `backend/src/modules/inventory/errors.py` | alterar | `supplier_not_found` aceita `field` opcional (§6.3) |
| `backend/tests/modules/inventory/test_item_suppliers_on_create.py` | criar | Casos 1 a 14 |
| `backend/tests/modules/inventory/test_item_suppliers_on_create_concurrency.py` | criar | Casos 15 e 16 (`committed_company`) |
| `.agent/docs/inventory/CHANGELOG.md`, `SUMMARY.md` | alterar | Ao concluir |

**Testes existentes a conferir:** `tests/test_inventory_imports.py` (usa `ImportItemRequest`, que herda o campo novo com padrão `[]`: nada muda, e o caso 13 prova); `tests/test_architecture.py` (linhas ~519 a 527 restringem quem importa os arquivos de fornecedor: `NewItemSupplierRequest` mora em `schemas/items.py` e `items.py` só usa a fachada `supplier_bridge`, então o teste segue passando). Nenhum teste existente deve quebrar: o campo é opcional e a resposta não muda.

**Divergência registrada:** muda o **contrato da API** (`POST /items`), o que o `AGENT.md` §7 trata como divergência; é a decisão do usuário (2026-12-20), por isso entra com spec própria.

## 4. Contrato da API

`POST /api/v1/inventory/items` (admin e estoquista, como hoje). Corpo de hoje, mais:

```json
{ "suppliers": [ { "supplier_id": "6f1c…", "price": "24.5000" }, { "supplier_id": "7a2d…", "price": null } ] }
```

- `suppliers` é opcional (ausente ou `[]` = sem fornecedor, como hoje). Até **20** itens, cada fornecedor **uma vez**.
- `price` (R$ por **unidade de exibição** do insumo, a `unit` do corpo): texto de ponto fixo até 4 casas, maior que zero, até `99999.9999` (`UnitPrice`); `null` ou ausente = vínculo sem preço.
- Resposta: `201` com o `ItemOut` de hoje.

Erros novos (os de hoje seguem), todos **desfazem o insumo inteiro**:

| Código | Status | `field` | Quando |
|--------|--------|---------|--------|
| `SUPPLIER_NOT_FOUND` | `404` | `suppliers.{i}.supplier_id` | Fornecedor inexistente ou de outra empresa |
| `SUPPLIER_INACTIVE` | `409` | `suppliers.{i}.supplier_id` | Fornecedor inativo |
| `VALIDATION_ERROR` | `422` | `suppliers` | Fornecedor repetido ("Cada fornecedor pode aparecer uma vez só.") ou mais de 20 |
| `VALIDATION_ERROR` | `422` | `suppliers.{i}.price` | Preço zero, negativo, com mais de 4 casas ou acima do teto; `supplier_id` que não é UUID em `suppliers.{i}.supplier_id` |

Ordem das recusas: as de hoje (unidades, estoque inicial, grupo e categoria, nome e SKU repetidos) primeiro; depois os fornecedores, na ordem da lista (a primeira linha com problema responde).

## 5. Schemas (`schemas/items.py`)

```python
class NewItemSupplierRequest(BaseModel):
    """A supplier to link to the item being registered (Inventory 57)."""

    model_config = ConfigDict(extra="forbid")

    supplier_id: uuid.UUID
    price: UnitPrice | None = None  # R$ per display unit of the item; None = no price yet


class CreateItemRequest(UnitDependentRequest):
    ...  # fields of today
    suppliers: Annotated[list[NewItemSupplierRequest], Field(max_length=SUPPLIERS_PER_ITEM_MAX)] = []

    @model_validator(mode="after")
    def suppliers_once(self) -> Self:
        ids = [row.supplier_id for row in self.suppliers]
        if len(ids) != len(set(ids)):
            raise field_error(type(self).__name__, ("suppliers",), "Cada fornecedor pode aparecer uma vez só.", None)
        return self
```

O `UnitPrice` e o `field_error` já vivem em `schemas/items.py`; `SUPPLIERS_PER_ITEM_MAX` (já em `constants.py`) entra no import de constantes do arquivo. O limite de 20 usa `max_length` como o de `packages` (mensagem padrão do Pydantic): a tela não deixa passar de 20, então o texto nunca chega ao usuário.

## 6. Especificação técnica

### 6.1. `services/items.py`

`stage_item`, depois de `_add_requested_balance`:

```python
    if payload.suppliers:
        await supplier_bridge.stage_new_item_links(session, ctx, item, payload.suppliers)
    return item
```

O log `inventory_item_created` ganha `"suppliers": len(payload.suppliers)` (só a contagem). A importação chama `stage_item` com `suppliers == []`: nenhum efeito.

### 6.2. `services/supplier_bridge.py`

```python
async def stage_new_item_links(
    session: AsyncSession, ctx: SecurityContext, item: InventoryItem, suppliers: Sequence[NewItemSupplierRequest]
) -> None:
    """Inventory 57: the suppliers of the item being registered, in its transaction; the caller commits."""
    from src.modules.inventory.services import supplier_items  # as clear_item_prices: avoids the import cycle

    await supplier_items.stage_links_of_new_item(session, ctx, item, suppliers)
```

Entra em `__all__`.

### 6.3. `services/supplier_items.py` e `errors.py`

```python
async def stage_links_of_new_item(session, ctx, item, suppliers) -> None:
    """Locks the suppliers (FOR SHARE, by id: the order of the single save) and links each one in the order
    of the list. The item is new: nobody else holds it, so item -> supplier -> link (Inventory 53 §6.2.5) holds."""
    ordered = sorted({row.supplier_id for row in suppliers}, key=str)
    locked = {}
    for supplier_id in ordered:
        found = await supplier_repository.get_supplier(session, company_id=ctx.company_id, supplier_id=supplier_id, share=True)
        locked[supplier_id] = found
    for index, row in enumerate(suppliers):
        field = f"suppliers.{index}.supplier_id"
        supplier = locked[row.supplier_id]
        if supplier is None:
            raise errors.supplier_not_found(field)
        await stage_link(session, ctx, supplier, item, row.price, supplier_field=field)
```

- `stage_link` já recusa fornecedor inativo (`SUPPLIER_INACTIVE` com `supplier_field`), vínculo repetido e o 21º vínculo; o insumo é bruto e ativo, então as regras de insumo não disparam. O `price` vira preço por unidade-base e a primeira linha de histórico (origem `manual`) por `apply_price`, como no vínculo por par.
- O erro de preço por linha (`suppliers.{i}.price`) vem do schema (`loc` com o índice).
- `errors.supplier_not_found(field: str | None = None)` passa o `field` ao `NotFoundError`; sem argumento nada muda (as rotas de hoje).
- Nenhum commit aqui: o `create_item` confirma tudo junto; qualquer `AppError` desfaz o insumo (a sessão não confirma).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Vínculos na mesma transação do insumo (atômico) | Escolha do usuário (2026-12-20): evita insumo criado com vínculo perdido e deixa a tela com uma só chamada |
| D2 | `stage_link` reaproveitado, sem regra nova de vínculo | Uma só definição de "pode vincular" (Inventory 53 §6.2) |
| D3 | `suppliers` fica no `CreateItemRequest`; a importação o herda vazio | Uma só rota de cadastro; a planilha não tem coluna de fornecedor e `stage_item` não muda para ela |
| D4 | Fornecedores travados `FOR SHARE` em ordem de id antes de vincular | A mesma ordem da gravação única (Inventory 52 §6.2.7): sem impasse entre dois cadastros e um Editar fornecedor |
| D5 | O `ItemOut` não ganha fornecedores | Nenhuma tela precisa agora; a leitura por insumo já existe |
| D6 | Fornecedor repetido é erro da requisição (422), não duplicata silenciosa | O pedido deixa de ser ambíguo (qual preço vale?) |

## 8. Ajustes em outras specs e docs (ao concluir)

- [Inventory 53](./SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) §4: nota de revisão "o cadastro do insumo também vincula (Inventory 57)".
- `docs/inventory/CHANGELOG.md` e `SUMMARY.md`; `AGENT.md` §1 (`inventory` até 58, junto da spec de frontend).

## 9. Critérios de aceite

- [ ] `POST /items` com `suppliers` cria o insumo e os vínculos (com o preço na unidade-base e uma linha de histórico por preço informado) em uma transação.
- [ ] Sem `suppliers`, ou com `[]`, o comportamento é o de hoje (mesma resposta, sem vínculo).
- [ ] Qualquer erro de fornecedor responde com o `field` da linha e **não deixa insumo, embalagem, saldo, vínculo nem histórico**.
- [ ] Fornecedor de outra empresa responde `404 SUPPLIER_NOT_FOUND` (sem revelar a existência).
- [ ] A importação por planilha segue igual.
- [ ] `TEST_DB=local uv run pytest` inteiro sem falhas; `uv run alembic check` sem diferença (não há migração).

## 10. Casos de teste (`tests/modules/inventory/test_item_suppliers_on_create.py`; dados fictícios)

| # | Caso | Esperado |
|---|------|----------|
| 1 | Cadastro com 2 fornecedores, um com preço `24.5000` e outro sem | `201`; `GET /items/{id}/suppliers` traz os dois; o preço sai na unidade de exibição |
| 2 | Cadastro sem `suppliers`, e com `[]` | `201`; nenhum vínculo |
| 3 | Preço com unidade `g` (`0.0100`) | Gravado por unidade-base e lido de volta como `0.0100` na unidade de exibição |
| 4 | Histórico: um fornecedor com preço, outro sem | Uma linha de `supplier_price_history` (origem `manual`) só para o que tem preço |
| 5 | Fornecedor repetido | `422 VALIDATION_ERROR`, `field = suppliers`; nenhum insumo criado |
| 6 | 21 fornecedores | `422`; nenhum insumo criado |
| 7 | Fornecedor inexistente na linha 1 | `404 SUPPLIER_NOT_FOUND`, `field = suppliers.1.supplier_id`; nenhum insumo criado |
| 8 | Fornecedor de outra empresa | `404 SUPPLIER_NOT_FOUND` |
| 9 | Fornecedor inativo | `409 SUPPLIER_INACTIVE`, `field = suppliers.0.supplier_id`; nenhum insumo, embalagem, saldo ou movimentação criados |
| 10 | Preço `0`, `-1`, `1.23456`, `100000` e número JSON | `422` com `field = suppliers.{i}.price` |
| 11 | Insumo com embalagem e saldo inicial + fornecedor inválido | Tudo desfeito (insumo, embalagem, `stock_movements`, auditoria) |
| 12 | Cozinheiro | `403 FORBIDDEN_ROLE` |
| 13 | Importação por planilha de insumos | Igual a hoje; nenhum vínculo |
| 14 | Nome repetido + fornecedor inválido | Responde o erro do nome (as regras de hoje vêm primeiro) |

`test_item_suppliers_on_create_concurrency.py` (`committed_company`, provado com as travas desligadas):

| # | Caso | Esperado |
|---|------|----------|
| 15 | Dois cadastros ao mesmo tempo, com os mesmos dois fornecedores em ordens opostas | Os dois `201` (nomes diferentes), sem `DeadlockDetected` |
| 16 | Cadastro com um fornecedor ao mesmo tempo em que o Editar fornecedor o inativa | Um `409 SUPPLIER_INACTIVE` ou os dois bem-sucedidos pela ordem das travas; nunca vínculo com fornecedor inativo gravado depois da inativação, nem impasse |
