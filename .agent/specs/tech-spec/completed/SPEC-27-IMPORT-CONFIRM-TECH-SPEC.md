# Tech-spec 27 — Confirmação da importação: tudo ou nada (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30) |
| Camada       | Backend (FastAPI) |
| Dependências | [Inventory 68](../../inventory/completed/SPEC-68-RECIPE-IMPORT-CONTRACT-INVENTORY.md), [Tech-spec 26](./SPEC-26-IMPORT-PREVIEW-TECH-SPEC.md) |
| Bloqueia     | Tela da importação |
| Referência   | [Acordo da importação](../../../docs/tech-spec/ACORDO-IMPORTACAO.md) decisões 1, 6, 11, 12, 14 a 16, 19, 33 e 38; [Figma](../../../docs/tech-spec/figma/LINKS.md) Importação 05 a 07 |

> **Revisão 1 (2026-12-30) — implementação:**
> - `write_recipe` devolve `WrittenRecipe(recipe, item)` em vez de `Recipe`: a importação precisa do insumo criado para as fichas seguintes.
> - `write_recipe` grava passos e validades sem o `DELETE` que a edição faz antes (`add_steps` e `add_shelf_lives`): uma ficha nova não tem nenhum.
> - Medido com 80 produções, 120 pratos e 1.000 insumos: **2.309 consultas e 3,4 s**. No extremo de 200 produções e nenhum prato: 4.229 consultas e 6,0 s, dentro do tempo e acima das 3.000 consultas. Reduzir mais exige mudar `create_semi_prepared`, no `inventory`. Decisão do usuário registrada como pendente no acordo §6.
> - Fora da lista: `composition.py` (`valid_line`, a conta da linha num lugar só), `shelf_lives.py` (`add_shelf_lives`) e os dois testes da confirmação que a Tech-spec 26 tirou. A categoria que saiu do grupo durante a confirmação responde `IMPORT_CHANGED`, e não mais `CATEGORY_NOT_IN_RECIPE_GROUP`.

> **Revisão 2 (2026-12-30) — nomes da [ADR-005](../../../docs/inventory/adr/ADR-005-NOMENCLATURA-PREPARO.md) do `inventory`, decididos pelo usuário ([acordo](../../../docs/tech-spec/ACORDO-IMPORTACAO.md) decisões 40 a 42):** `IMPORT_SELECTION_INVALID` passa a "Marque ao menos uma ficha pronta, junto com os preparos que ela usa."

---

## 1. Objetivo

`POST /recipes/import/confirm` confere o arquivo outra vez e grava as fichas marcadas em uma transação: entram todas ou nenhuma.

## 2. Escopo

**Dentro do escopo**
- Rota, regras da seleção e gravação em ordem de dependência.
- Separar, em `recipes.py`, a gravação da ficha das conferências feitas antes dela (§6.2).
- Produção sem limites de estoque, só pela importação.
- Resposta com o que falta completar e log técnico.

**Fora do escopo**
- Desfazer (decisão 19), saldo inicial (decisão 12).
- Trilha de auditoria: ficha não tem (Tech-spec decisão 33). O insumo produzido continua com a dele.

## 3. Arquivos afetados

Caminhos em `backend/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/recipes/services/recipes.py` | alterar | Extrai `write_recipe` de `stage_recipe` (§6.2) |
| `src/modules/recipes/services/imports.py` | alterar | `confirm` (§6.1) |
| `src/modules/recipes/schemas/imports.py` | alterar | Resposta da confirmação (§5) |
| `src/modules/recipes/database/repository.py` | alterar | `lock_category_links_for_share` |
| `src/modules/recipes/errors.py` | alterar | Dois códigos (§4) |
| `src/modules/recipes/routers/recipes.py` | alterar | Rota |
| `tests/modules/recipes/test_recipe_import_confirm.py` | criar | Casos 1 a 17 |
| `tests/modules/recipes/test_recipe_import_volume.py` | criar | Caso 18 |

`stage_recipe` é chamado por `create_recipe` e pela importação antiga, que sai na Tech-spec 26. `create_recipe` não muda de comportamento.

## 4. Contrato da API

`POST /api/v1/recipes/recipes/import/confirm`, admin e estoquista, `multipart/form-data`:

| Campo | Valor |
|-------|-------|
| `file` | O mesmo arquivo da prévia |
| `file_hash` | O da prévia, 64 caracteres |
| `ids` | JSON com os ids das fichas marcadas, inteiros a partir de 1 |

`201`, `SuccessResponse[ImportConfirmOut]`.

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `IMPORT_CHANGED` | `409` | `file_hash` diferente, ou um cadastro mudou durante a gravação | Os cadastros mudaram desde a conferência. Nada foi cadastrado. Confira de novo para ver o que mudou. |
| `IMPORT_SELECTION_INVALID` | `422`, `field: "ids"` | Lista vazia, id repetido, ficha que não pode entrar, ou ficha marcada sem uma produção do arquivo que ela usa | Marque ao menos uma ficha pronta, junto com as produções que ela usa. |
| `IMPORT_REQUEST_INVALID` | `422` | Campo ausente, extra ou malformado | (Tech-spec 26 §4.2) |

Os erros de arquivo são os da Tech-spec 26 §4.2.

## 5. Schemas

`schemas/recipes.py` (criado já na Tech-spec 26, que valida os corpos com ele):

```python
class ImportSubRecipeRequest(CreateSubRecipeRequest):
    """A spreadsheet can leave the stock limits for later (import decision 11)."""

    min_stock: StockQuantity | None = None
    max_stock: StockQuantity | None = None
```

`CreateSubRecipeRequest.stock_range` só compara quando os dois limites existem. Em `POST /recipes` eles continuam obrigatórios.

`schemas/imports.py`:

```python
class ImportPendingLimitsOut(BaseModel):
    item_id: uuid.UUID
    name: str
    missing_min: bool
    missing_max: bool


class ImportPendingCostOut(BaseModel):
    item_id: uuid.UUID
    name: str
    recipes: list[str]  # created recipes that use it directly


class ImportConfirmOut(BaseModel):
    productions_created: int
    dishes_created: int
    pending_limits: list[ImportPendingLimitsOut]
    pending_costs: list[ImportPendingCostOut]
```

`pending_costs` traz só insumos sem custo médio, não as produções. As fichas que ficaram de fora a tela já conhece pela prévia (D4).

## 6. Especificação técnica

### 6.1. `imports.confirm`

1. `hold_item_references`, depois `lock_company_recipes`, **antes** de qualquer leitura (Inventory 62 §6.2).
2. Lê o arquivo e refaz o plano da Tech-spec 26 §6.11.
3. `file_hash` diferente: `IMPORT_CHANGED`. Só depois confere a seleção.
4. `lock_category_links_for_share` com os pares categoria e grupo das fichas marcadas, numa consulta. Faltou um vínculo: `IMPORT_CHANGED`.
5. Dentro de um `session.begin_nested()`, grava em ordem de dependência: produções (uma usada vem antes de quem a usa; empate pela ordem do arquivo) e depois pratos. Cada produção gravada devolve o insumo que as fichas seguintes usam.
6. `commit` e o log. Um `AppError` no passo 5 (ex.: insumo de mesmo nome criado ao mesmo tempo) vira `IMPORT_CHANGED`; qualquer outra exceção sobe. Nos dois casos nada fica gravado.

A leitura do arquivo no passo 2 roda em `asyncio.to_thread`, com as travas já seguras. É rápida (0,04 s para 2.000 linhas) e evita conferir um cadastro que ainda pode mudar.

### 6.2. `recipes.write_recipe`

Gravar 200 fichas chamando `stage_recipe` em cada uma foi medido em 2026-12-30, com Postgres local: **6.606 consultas e 10,6 s** (79 produções e 120 pratos, 10 ingredientes cada). São 33 consultas por ficha, a maior parte refazendo conferências que o plano já fez. Com o banco na rede, cada consulta paga a ida e a volta.

```python
async def write_recipe(
    session: AsyncSession,
    ctx: SecurityContext,
    payload: CreateRecipeRequest | ImportSubRecipeRequest,
    *,
    category: RecipeCategory,
    lines: list[ValidLine],
    shelf_lives: list[ValidShelfLife],
) -> Recipe:
    """Write one recipe already checked. The caller holds the locks of stage_recipe, made its checks in
    the same transaction, and owns the commit."""
```

- `stage_recipe` fica com as travas, `_check_category`, `_check_name_free`, `validate_shelf_lives`, `validate_lines` e `check_depth`, e termina chamando `write_recipe`.
- `write_recipe` fica com o que vem depois: rendimento, `_create_semi_prepared`, código, `Recipe`, linhas, passos e validades.
- `_create_semi_prepared` só chama `cost_lines` quando há saldo inicial. Sem saldo, o custo calculado não é usado hoje.
- A importação monta `ValidLine` com o `StockItemInfo` dos insumos lidos em lote. O da produção criada no arquivo vem do retorno de `create_semi_prepared`, que passa a ser guardado junto da ficha gravada.

As restrições do banco (nome único da ficha e do insumo) seguem como última defesa.

### 6.3. Log

`recipes_import_confirmed`, nível `INFO`, depois do `commit`: `company_id`, `actor_id`, `productions_created`, `dishes_created`, `warning_count`, `file_hash` e `duration_ms`. Sem nomes e sem valores em R$. Recusa por mudança: `recipes_import_changed`, com `company_id` e `actor_id`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `write_recipe` separado, em vez de repetir as conferências | A medição do §6.2. A regra continua num lugar só: o cadastro comum usa a mesma função |
| D2 | Limites opcionais num schema próprio da importação | A decisão 11 fala da importação. O formulário continua pedindo os dois |
| D3 | `ids` com a produção obrigatória, em vez de o servidor incluí-la | A pessoa confirma exatamente o que o resumo mostrou (decisões 14 e 19) |
| D4 | O servidor não devolve as fichas que ficaram de fora | Estão na prévia que a tela ainda tem |
| D5 | `201` | A ação cria registros (`api-contract` §2). O contrato já muda nesta série |
| D6 | O código `REC-` segue a ordem de gravação | Produções primeiro, depois pratos, na ordem do arquivo |

**Para a spec da tela:** se a resposta se perder (tempo esgotado ou queda de rede), a gravação pode ter terminado. O texto "nenhuma ficha entrou" só vale quando o servidor respondeu com erro. Sem resposta, a tela confere de novo: as que entraram aparecem como já cadastradas.

## 8. Ajustes em outras specs

[Tech-spec 03](./SPEC-03-RECIPE-CRUD-SUB-RECIPE-TECH-SPEC.md): nota de revisão com a separação de `write_recipe`, sem mudança de comportamento.

## 9. Critérios de aceite

- [x] Entram todas as fichas marcadas ou nenhuma, inclusive com falha na última.
- [x] As fichas gravadas têm os valores da prévia.
- [x] A produção nasce sem saldo e, sem limites na planilha, com "limites pendentes".
- [x] Mudança em um cadastro usado, entre a prévia e a confirmação, devolve `IMPORT_CHANGED` e não grava nada.
- [x] 200 fichas de 10 ingredientes: até 3.000 consultas e até 15 s nesta máquina. Os números vão para o acordo §6. Acima disso, pare e pergunte ao usuário o limite (decisão 33).
- [x] Todos os testes de cadastro e edição de ficha continuam passando sem alteração.
- [x] Suíte completa do backend verde.

## 10. Casos de teste

**`test_recipe_import_confirm.py`**

1. Produção A, produção B que usa A e prato que usa B, fora de ordem na planilha: `201`, três fichas ligadas pelos insumos criados.
2. Prato que rende 8: gravado com `portions` 1, rendimento 1 un e as quantidades da prévia.
3. Produção sem limites: colunas `NULL`, sem lançamento no livro, em `pending_limits`; só com o mínimo, `missing_max`.
4. Conservação, passos, embalagem, descrição e tempo gravados; o primeiro modo na posição 0.
5. Insumo sem custo usado por duas fichas: uma entrada em `pending_costs` com as duas.
6. Só parte das fichas marcada: só elas entram.
7. Prato marcado sem a produção do arquivo que ele usa: `IMPORT_SELECTION_INVALID`.
8. Lista vazia, id repetido, id inexistente, ficha em erro e ficha já cadastrada: `IMPORT_SELECTION_INVALID`.
9. Fator de um insumo usado muda depois da prévia: `IMPORT_CHANGED`, nada gravado.
10. Insumo usado é inativado depois da prévia: `IMPORT_CHANGED`.
11. Outro arquivo com o `file_hash` antigo: `IMPORT_CHANGED`.
12. Falha forçada na última ficha: nenhuma ficha, insumo, categoria de estoque ou validade nova no banco.
13. Mesma importação enviada duas vezes: a segunda recebe `IMPORT_CHANGED` e nada duplica.
14. Duas confirmações ao mesmo tempo, com commits reais: uma grava, a outra recebe `IMPORT_CHANGED`; sem deadlock.
15. Reenvio do mesmo arquivo depois de corrigir um prato: a produção aparece como já cadastrada e o prato entra usando o insumo dela.
16. Empresa B confirma o mesmo arquivo: usa os cadastros dela. Cozinheiro: `403`.
17. Log com contagens e sem nomes nem valores; `POST /recipes` sem limites continua `422`.

**`test_recipe_import_volume.py`**

18. 80 produções e 120 pratos com 10 ingredientes: confere o número de consultas (não o tempo, que varia no CI).
