# Inventory 63 — Prévia e confirmação da troca de unidade (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-23) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Inventory 62](./SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md), [Tech-spec 23](../../tech-spec/completed/SPEC-23-ITEM-REPLACEMENT-TECH-SPEC.md), [Purchasing 20](../../purchasing/completed/SPEC-20-ITEM-REPLACEMENT-PURCHASING.md), [Production 26](../../production/completed/SPEC-26-ITEM-REPLACEMENT-PRODUCTION.md), [Stock-Count 44](../../stock-count/completed/SPEC-44-ITEM-REPLACEMENT-STOCK-COUNT.md), [Sales 22](../../sales/completed/SPEC-22-ITEM-REPLACEMENT-SALES.md) |
| Bloqueia     | [Inventory 64](./SPEC-64-FRONT-UNIT-CHANGE-INVENTORY.md) |
| Referência   | [Acordo da unidade e do custo](../../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md) decisões 23 a 43; [ADR-004](../../../docs/inventory/adr/ADR-004-TROCA-DE-UNIDADE-E-CUSTO-MANUAL.md) |

> **Revisão 1 (2026-12-23) — implementação:**
> 1. **`equivalent_quantity`** usa mais casas que o passo da unidade quando o arredondamento esconderia mais de 1%: num insumo em `un`, "1 g = 0 un" não diria nada.
> 2. **Token (§6.2):** o que a pessoa digitou entra pela conversão já normalizada; `1 kg` e `1000 g` dão o mesmo token.
> 3. Ficha repetida em `recipes` é recusada pelo schema (`VALIDATION_ERROR`).
> 4. Conversão que faria um valor passar do limite da coluna responde `VALIDATION_ERROR` no campo `unit`, em vez de `500`.
> 5. Deadlock detectado pelo banco também vira `UNIT_CHANGE_BUSY`.
> 6. Caso 7: o aparelho compartilhado recebe `401`, não `403`: o token dele não vale nas rotas da pessoa.
> 7. Excluir o insumo antigo depois da troca responde `ITEM_REPLACED`.
> 8. Os corpos e as saídas ficam em `schemas/unit_change.py`, novo, e não em `schemas/items.py`.
> 9. **Estresse:** no caso 17, os pedidos são distribuídos em volta da confirmação (antes, durante e logo depois). Sem isso, a corrida quase não acontecia. Cinco rodadas seguidas: 40 trocas com 967 a 996 pedidos em 112 a 129 s cada, sem `500` nem deadlock.

---

## 1. Objetivo

Abrir as duas rotas da troca, garantir que o que foi confirmado é exatamente o que foi conferido, e aposentar o `base-unit-change`. É aqui que a série inteira passa pelo teste de estresse.

## 2. Escopo

**Dentro do escopo**
- `POST .../unit-change/preview` e `POST .../unit-change`.
- Remoção da rota `base-unit-change`, do caso de uso e do schema.
- Testes de estresse da troca com todos os módulos.

**Fora do escopo**
- Tela (Inventory 64).
- Desfazer a troca (decisão 29).

## 3. Arquivos afetados

Em `backend/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/inventory/services/unit_change.py` | criar | `preview_unit_change` e `change_unit` |
| `src/modules/inventory/routers/items.py`, `schemas/items.py`, `errors.py` | alterar | Rotas, corpos, saídas e erros; sai o `base-unit-change` |
| `src/modules/inventory/services/items.py` | alterar | Sai `change_base_unit` |
| `src/modules/inventory/services/supplier_bridge.py` | alterar | Sai a parte do `base_unit_change`; o valor continua no enum por causa do histórico gravado |
| `src/main.py` | conferir | Os cinco participantes registrados |
| `tests/modules/inventory/test_unit_change.py`, `tests/test_unit_change_stress.py` | criar | §10 |
| `tests/modules/inventory/test_items_base_unit.py` | remover | Cobria a rota que sai |
| `tests/modules/inventory/test_items_concurrency.py`, `test_ledger.py`, `test_supplier_items.py`, `test_effective_at.py`, `test_items_delete.py`, `test_movements_list.py`, `test_movements_summary.py`, `test_semi_prepared_rules.py`, `tests/test_architecture.py` | alterar | Só os casos que chamam `base-unit-change`. O que testava outra regra passa a montar o cenário com a troca nova ou direto no livro |

## 4. Contrato da API

### 4.1. `POST /api/v1/inventory/items/{item_id}/unit-change/preview`

`AdminContext`. Só lê: é `POST` porque leva corpo. `200`, `SuccessResponse[UnitChangePreviewOut]`.

Com saldo: `{ "unit": "un", "new_quantity": "50" }`. Sem saldo: `{ "unit": "un", "equivalent": { "quantity": "200", "unit": "g" } }` ("1 un equivale a 200 g").

```json
{
  "review_token": "9f2c…",
  "item": { "id": "…", "name": "Queijo", "unit": "kg", "stock": "10.000", "average_cost": "50.0000", "stock_value": "500.00" },
  "new_item": { "name": "Queijo", "unit": "un", "stock": "50.000", "average_cost": "10.0000", "stock_value": "500.00", "min_stock": "10.000", "max_stock": null },
  "conversion": { "new_unit": "un", "equivalent_quantity": "200", "equivalent_unit": "g", "is_exact": true },
  "old_item_name": "Queijo (antigo, kg, 23/12/2026)",
  "lost_packages": ["Peça 5 kg"],
  "suppliers": [{ "name": "Laticínios Sul", "old_price": "50.0000", "new_price": "10.0000" }],
  "recipes": [{
    "recipe_id": "…", "code": "FT-0012", "name": "Pizza", "is_active": true,
    "old_quantity": "0.200", "old_unit": "kg", "new_quantity": "1.000", "new_unit": "un",
    "old_line_cost": "10.00", "new_line_cost": "10.00", "deviation_percent": "0.0", "is_zero": false
  }],
  "moved": { "purchases": 1, "purchase_lists": 2, "count_groups": 1, "open_counts": 0, "production_orders": 3 },
  "blocks": []
}
```

- `equivalent_quantity`: quanto vale **1** da unidade nova, arredondado ao passo da unidade antiga. `is_exact = false` quando houve arredondamento.
- `blocks`: `[{ "code", "message" }]`. Com bloqueio, `review_token` é `null` e a troca não pode ser confirmada.
- `recipes` não é paginada: é a conferência inteira, uma linha por ficha que usa o insumo.

### 4.2. `POST /api/v1/inventory/items/{item_id}/unit-change`

`AdminContext` e senha. Corpo da prévia mais:

```json
{ "review_token": "9f2c…", "recipes": [{ "recipe_id": "…", "quantity": "2.000" }], "password": "…" }
```

`recipes` traz **só** as quantidades que a pessoa mudou (até 500). Resposta `201`: `{ "old_item_id": "…", "item": ItemOut }`, com o insumo novo.

### 4.3. Erros

| Código | Status | Quando |
|--------|--------|--------|
| `ITEM_NOT_FOUND` | 404 | Não existe ou é de outra empresa |
| `INVALID_PASSWORD` | 422, campo `password` | Senha errada, com o mesmo registro em log do estorno |
| `ITEM_REPLACED` | 409 | Já foi trocado por outra confirmação |
| `ITEM_INACTIVE` | 409 | Insumo inativo |
| `SEMI_PREPARED_MANAGED_BY_RECIPE` | 409 | Insumo produzido (o código que as outras ações já usam) |
| `UNIT_CHANGE_SAME_BASE` | 422, campo `unit` | "Escolha uma unidade de outra grandeza. Para trocar kg por g ou L por ml, edite o insumo." |
| `UNIT_CHANGE_QUANTITY_MISMATCH` | 422, campo `new_quantity` ou `equivalent` | Veio um campo no lugar do outro: o saldo zerou ou passou a existir. "O saldo deste insumo mudou. Confira de novo." |
| `UNIT_CHANGE_BLOCKED` | 409 | Algum bloqueio; `details` com os códigos e mensagens |
| `UNIT_CHANGE_ZERO_QUANTITY` | 409 | Tech-spec 23 |
| `UNIT_CHANGE_RECIPE_INVALID` | 422 | Tech-spec 23 |
| `UNIT_CHANGE_REVIEW_STALE` | 409 | "Algo mudou neste insumo desde a conferência. Confira de novo antes de trocar." |
| `UNIT_CHANGE_BUSY` | 409 | "O sistema está gravando outras alterações agora. Tente de novo em alguns segundos." |
| `VALIDATION_ERROR` | 422 | Quantidade ≤ 0, fora do passo da unidade ou acima do limite do módulo |

## 5. Schemas

`UnitChangePreviewIn` com `unit` e **um** entre `new_quantity` e `equivalent` (validador do Pydantic); `UnitChangeIn(UnitChangePreviewIn)`. `extra="forbid"` e senha com `repr=False`, como no `ReversalRequest`. A unidade de `equivalent` tem de ser da mesma grandeza do insumo.

## 6. Especificação técnica

### 6.1. Conversão a partir do corpo

- **Com saldo:** `old_quantity = saldo` (base), `new_quantity = to_base(new_quantity, unit)`.
- **Sem saldo:** `old_quantity = to_base(equivalent)`, `new_quantity = to_base(1, unit)`.

### 6.2. `review_token`

SHA-256, em hexadecimal, de um JSON com chaves ordenadas: id, `updated_at`, saldo, custo médio e último `entry_number` do insumo; corpo da prévia; ids e preços de fornecedores; fardos; e o `fingerprint` de cada participante. Não é segredo: só diz se a conferência ainda vale. O dia usado no nome do antigo **não** entra, senão a conferência feita às 23h59 venceria à toa.

### 6.3. Confirmação

1. Insumo da empresa, sem trava → 404.
2. Senha (`verify_user_password`), sem segurar trava nenhuma.
3. `claim_item_references` (exclusiva). Estourou o prazo → `UNIT_CHANGE_BUSY`.
4. Trava o insumo. Já substituído? Se a ligação tem o **mesmo** `review_token`, devolve a troca já feita com `201`; senão, `ITEM_REPLACED`.
5. Inativo, produzido, mesma grandeza, campo trocado.
6. `plan` de todos. Bloqueio → `UNIT_CHANGE_BLOCKED`. Token diferente → `UNIT_CHANGE_REVIEW_STALE`.
7. `stage_replacement` (Inventory 62 §6.4).
8. `apply` de cada participante, na ordem do registro.
9. Log `inventory_unit_changed` (ids, unidades, contagens; sem nome nem senha) e **um** `commit`.

Qualquer erro entre 3 e 9 desfaz tudo. Erro de restrição que os passos deixarem passar também é traduzido: `lock_not_available` → `UNIT_CHANGE_BUSY`; nome ou SKU ocupado por um cadastro simultâneo → `UNIT_CHANGE_REVIEW_STALE`.

### 6.4. Isolamento

Todas as consultas filtram por `company_id` do contexto, e a trava é por empresa: a troca de uma não segura a outra.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A API recalcula tudo na confirmação e compara o token | O cliente nunca manda conversão, custo nem valor |
| D2 | Repetição devolve a troca já feita, sem cabeçalho de idempotência | A ligação já guarda o token; a resposta perdida deixa de ser um susto |
| D3 | Senha antes da trava | O Argon2 leva dezenas de milissegundos e seguraria a empresa inteira |
| D4 | `base_unit_change` continua no enum de preço | Há linhas gravadas com ele |

## 8. Ajustes em outras specs

- [Inventory 04](./SPEC-04-ITEM-LIFECYCLE-INVENTORY.md): nota de revisão (rota removida).
- [Inventory 53](./SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md): nota de revisão (origem do preço).
- `ACORDO.md` do `inventory`: nota na decisão 12.

## 9. Critérios de aceite

- [x] Uma troca com ficha, compra, lista, grupo, contagem e ordem abertas deixa **zero** vínculo vivo no insumo antigo.
- [x] O que a prévia mostra é o que fica gravado, campo a campo.
- [x] Os testes de estresse passam **5 vezes seguidas** no Postgres, sem `500`, sem deadlock e sem vazamento, e o resultado (rodadas, pedidos, tempo) vai no corpo do commit.
- [x] Nenhuma referência a `base-unit-change` em `src/`, fora do enum de preço.
- [x] `TEST_DB=local uv run pytest` verde.

## 10. Casos de teste

`test_unit_change.py`

| # | Caso | Esperado |
|---|------|----------|
| 1 | Prévia e confirmação com tudo aberto em todos os módulos | `201`; prévia igual ao gravado; varredura das chaves `REPLACED` (Inventory 62, caso 19) sem o antigo |
| 2 | Prévia | Nenhuma escrita no banco |
| 3 | Sem saldo, com equivalência | Conversão certa; custo no novo |
| 4 | Um campo no lugar do outro; os dois; nenhum | `UNIT_CHANGE_QUANTITY_MISMATCH`; `VALIDATION_ERROR` |
| 5 | kg → g; mesma unidade | `UNIT_CHANGE_SAME_BASE` |
| 6 | Inativo; produzido; já substituído | Códigos da §4.3 |
| 7 | Estoquista, cozinheiro e dispositivo | `403` |
| 8 | Senha errada, na ordem certa | Recusa; nada travado nem gravado |
| 9 | Entre prévia e confirmação: lançamento; ficha; compra; grupo; ordem; preço; fardo (parametrizado) | `UNIT_CHANGE_REVIEW_STALE`; nada gravado |
| 10 | Mudança em outro insumo ou em outra empresa | Confirma normalmente |
| 11 | Mesma confirmação repetida; outra confirmação depois | `201` com o mesmo insumo; `ITEM_REPLACED` |
| 12 | Cada bloqueio da Stock-Count 44 e da Sales 22 | `review_token` nulo na prévia; `UNIT_CHANGE_BLOCKED` |
| 13 | Falha provocada em cada participante e no `commit` (parametrizado) | Banco idêntico ao de antes, tabela por tabela |
| 14 | Insumo e ficha de outra empresa | `404`; `UNIT_CHANGE_RECIPE_INVALID` |
| 15 | Participantes registrados | Os cinco, na ordem |
| 16 | Nome "Queijo" cadastrado de novo depois da troca | `409` de nome repetido, como hoje: o novo é o dono do nome |

`tests/test_unit_change_stress.py` — sessões e commits reais, pedidos pela API

| # | Caso | Esperado |
|---|------|----------|
| 17 | **40 trocas**, cada uma com **20 a 30 pedidos paralelos**: criar e editar ficha, criar, editar e receber compra, listas, grupos, abrir e concluir ordem, lançamento, preço de fornecedor | Nenhum vínculo vivo no antigo; nenhum `500` nem deadlock; só os `409` e `422` esperados; `balance_after` contínuo; soma dos valores dos dois insumos = valor de antes + lançamentos aceitos |
| 18 | 20 confirmações iguais ao mesmo tempo | Um insumo novo; todas `201` com o mesmo id |
| 19 | 10 confirmações diferentes (un e L) ao mesmo tempo | Uma vence; as outras `ITEM_REPLACED` |
| 20 | Troca contra estorno, recebimento, cancelamento de recebimento e validação de contagem do mesmo insumo, 20 rodadas cada | Um dos dois recusado ou os dois válidos em sequência; livro contínuo |
| 21 | Trocas de insumos diferentes da mesma ficha ao mesmo tempo | As duas passam, ou uma pede nova conferência; a ficha fica com os dois novos |
| 22 | Duas empresas trocando ao mesmo tempo, com pedidos nas duas | Nenhuma espera pela outra; nada cruza |
| 23 | **Volume:** 1.000 fichas, 200 compras, 100 listas, 50 grupos e 5.000 lançamentos no mesmo insumo | Prévia e confirmação em até 5 s cada, com número de consultas que não cresce por ficha |
| 24 | Cadeia kg → un → L → kg, com lançamentos no meio | Valor final = valor inicial + lançamentos; três ligações; CMV e consumo somam os quatro insumos |
| 25 | 300 cenários aleatórios (semente fixa) de saldo, custo, unidade e quantidade | Valor do novo = valor do antigo, ao centavo; custo das fichas dentro do desvio mostrado |
