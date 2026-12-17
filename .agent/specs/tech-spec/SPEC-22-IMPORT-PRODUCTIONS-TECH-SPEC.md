# Tech-spec 22 — Importação de produções pelo template (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (escrita em 2026-12-17, revisão 1 no mesmo dia; aguardando aprovação) |
| Camada       | Backend (FastAPI) |
| Dependências | [Tech-spec 17](./completed/SPEC-17-IMPORT-TECH-SPEC.md) e [Tech-spec 21](./completed/SPEC-21-FRONT-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md) (concluídas); **Inventory 52** (a escrever: `list_active_conservation_modes` no `public.py`, §4.4) |
| Bloqueia     | Tech-spec 23 (tela da importação com pratos e produções; a escrever) |
| Referência   | [Tech-spec 03](./completed/SPEC-03-RECIPE-CRUD-SUB-RECIPE-TECH-SPEC.md) (sub-receita e insumo semi-preparado); [Tech-spec 10](./completed/SPEC-10-SHELF-LIFE-TECH-SPEC.md) (validade obrigatória, decisão 56 do `production`); [Tech-spec 20](./completed/SPEC-20-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md) (categoria por grupo); [acordo dos grupos](../../docs/inventory/ACORDO-GRUPOS.md) decisão 21 |

> **Revisão 1 (2026-12-17) — tipo do bloco (pedida pelo usuário):** o tipo deixa de depender só do `Tipo:`. Sem ele, a `Unidade de controle:` preenchida indica produção, e campos só de produção sem nenhum sinal de tipo **travam** a linha (§4.5, §6.2, §6.6, D1, D14; casos 1, 22 e 30 a 34). `Porções` não decide o tipo: na produção ela é opcional e vale 1 quando a produção não se divide (caldos, molhos).

## 1. Objetivo

Hoje a importação de fichas cria só **pratos finais** (`services/imports.py` monta tudo como `final_dish` e só procura categorias do grupo Pratos). Esta spec faz o mesmo fluxo (arquivo → prévia → seleção → confirmação) criar também **produções** (`sub_recipe`), no mesmo arquivo e na mesma transação.

Ao fim, um arquivo pode trazer blocos de prato e blocos de produção. Cada bloco vira uma ficha pelas **mesmas regras do cadastro** (`recipes.stage_recipe`), sem regra duplicada.

## 2. Escopo

**Dentro do escopo**
- Tipo do bloco: `Tipo:` (Prato ou Produção) ou, sem ele, a `Unidade de controle:` preenchida (produção); sem nenhum dos dois, o bloco é Prato (arquivos de hoje continuam iguais). Campos só de produção sem sinal de tipo travam a linha.
- Campos próprios da produção no bloco: unidade de controle, rendimento do lote, porções, estoque mínimo e máximo, modo de conservação, validade, perdas.
- Categoria do grupo **Produção** para a produção; a importação continua sem criar categoria.
- Modo de conservação lido pelo nome, entre os modos **ativos** da empresa; a importação não cria modo.
- Checagem, na prévia, do nome da produção contra os insumos do estoque (a produção cria um insumo semi-preparado com o mesmo nome).
- Avisos na prévia para campos do outro tipo que vieram preenchidos.
- Linhas da prévia com `type`, `yield` e `shelf_life` (só acréscimos).
- Modelo Excel de produção: `GET /recipes/import/template?type=sub_recipe`.
- Testes.

**Fora do escopo**
- A tela (Tech-spec 23, a escrever): o botão de modelo, as colunas "Tipo" e "Validade" da prévia e o texto de apoio. Até lá o backend é compatível com a tela atual: ela ignora as chaves novas e mostra as mensagens de erro e de aviso.
- O contrato do estoque (Inventory 52, a escrever, §4.4).
- **Estoque inicial** da produção: a importação grava sempre `0` (D5).
- Mais de um modo de conservação por produção: a produção importada nasce com **um** modo; os outros se acrescentam na ficha (D6).
- Criar ou reativar categoria ou modo de conservação pela importação (D7, D6).
- Produção que usa, na composição, outra produção **do mesmo arquivo** (D9). Pratos que usam produções do mesmo arquivo: idem.
- Atualizar ficha existente: a importação só cria. Nome já existente continua sendo `duplicate`.
- Migração, model, `stage_recipe` e o schema `CreateSubRecipeRequest`: nada muda.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/recipes/services/imports.py` | alterar | Rótulos novos, tipo do bloco, `_production_payload`, composição compartilhada, verificações da prévia e linhas novas, `template(kind)` |
| `backend/src/modules/recipes/routers/recipes.py` | alterar | `GET /recipes/import/template` aceita `type` |
| `backend/tests/modules/recipes/test_recipe_import_productions.py` | criar | Casos do §10 (nome único na pasta, aprendizado `2026-10-07-pytest-unique-test-basenames`) |

**Conferido no código** (skill `spec` §4):
- `stage_recipe` já cria a sub-receita completa (insumo semi-preparado via `create_semi_prepared`, validade, passos, composição). A `confirm` já recebe qualquer `CreateRecipeRequest` e grava tudo numa transação (`imports.py`, `confirm`).
- `FIELDS` e a validação do `mapping` no router (`key not in imports.FIELDS`) falam só das colunas de ingredientes, que não mudam.
- `public.py` do estoque **não** tem busca de modo de conservação por nome nem listagem (só `get_conservation_modes` por id): por isso o Inventory 52 (§4.4).

**Testes existentes que a mudança quebra:** nenhum, desde que estes quatro pontos sejam mantidos (cada um tem caso de regressão no §10):
1. `_payload(...)` mantém a assinatura de 9 argumentos posicionais (`test_recipe_import.py:166`).
2. `template()` sem argumento devolve o modelo de hoje, com um prato "Exemplo de prato" (os testes de `test_recipe_import.py` e `test_recipe_category_groups_concurrency.py` carregam o modelo e esperam esse único prato).
3. Cada linha da prévia só **ganha** chaves.
4. Bloco sem `Tipo:` é prato, com as mesmas mensagens (inclusive a de categoria do grupo Pratos, `test_recipe_import.py:222`).

## 4. Contrato da API

### 4.1. `GET /api/v1/recipes/recipes/import/template`

| | |
|---|---|
| Papéis | admin, estoquista (como hoje; cozinheiro: 403) |
| Query | `type` opcional: `final_dish` (padrão) ou `sub_recipe`. Outro valor: `422 VALIDATION_ERROR` |
| Resposta | `.xlsx`. `final_dish`: igual a hoje (`modelo-ficha-tecnica.xlsx`). `sub_recipe`: `modelo-producao.xlsx` (§6.8) |

### 4.2. `POST /api/v1/recipes/recipes/import/preview`

Corpo e erros de arquivo iguais aos de hoje (multipart `file` e `mapping`; limite 5 MB e 5.000 linhas). Cada item de `data.rows` **ganha** três chaves:

| Chave | Tipo | Significado |
|-------|------|-------------|
| `type` | `"final_dish"` · `"sub_recipe"` · `null` | Tipo do bloco; `null` quando o `Tipo:` é inválido |
| `yield` | `{quantity: string, unit: string}` · `null` | Rendimento do lote (`"1.5"`, `"kg"`). `null` no prato e na produção que ainda não leu o rendimento |
| `shelf_life` | `{mode: string, value: int, unit: "hours"\|"days"}` · `null` | Modo e validade escolhidos (a do modo, quando o arquivo não traz). `null` no prato e na produção que não chegou a ler o modo |

Nas linhas de produção, `portions` traz o texto das **Porções** do arquivo (vazio se não informado) e `price` é `""`. As demais chaves (`id`, `name`, `category`, `items`, `status`, `errors`, `warnings`, `composition`) mantêm o significado de hoje. `composition` da produção traz os mesmos campos do prato.

### 4.3. `POST /api/v1/recipes/recipes/import/confirm`

Sem mudança de contrato. Resposta `{created: n}` conta pratos e produções. Qualquer falha na gravação desfaz o lote inteiro (como hoje). A confirmação refaz a prévia e recusa com `409` ("A seleção mudou...") se a impressão digital mudou, o que cobre um insumo, uma categoria ou um modo alterado depois da conferência.

### 4.4. Contrato consumido do estoque (Inventory 52, a escrever)

O Inventory 52 acrescenta ao `inventory/public.py` uma única função, sem mexer em rota, model nem migração:

```python
async def list_active_conservation_modes(
    session: AsyncSession, ctx: SecurityContext
) -> list[ConservationModeInfo]:
    """Active conservation modes of the context's company, by normalized name (at most 10)."""
```

`ConservationModeInfo` já existe no `public.py` (`id`, `name`, `temperature_range`, `default_shelf_life.hours`, `max_shelf_life`, `is_active`). O limite de 10 modos ativos por empresa (`CONSERVATION_MODES_ACTIVE_MAX`) torna a lista pequena: uma consulta por prévia. Esta spec só pode ser implementada depois do Inventory 52.

### 4.5. Erros e avisos por linha (texto exibido ao usuário)

Os erros do bloco aparecem em `rows[].errors` (status `invalid`), como hoje. Textos novos:

| Situação | Mensagem |
|----------|----------|
| `Tipo:` fora de Prato e Produção | `Tipo inválido: use Prato ou Produção.` |
| Sem `Tipo:` nem unidade de controle, mas com estoque mínimo, estoque máximo, modo de conservação, validade ou perdas | `Tipo da ficha não identificado: informe «Tipo: Prato» ou «Tipo: Produção».` |
| Unidade de controle vazia | `Informe a unidade de controle (kg, L ou un).` |
| Unidade de controle desconhecida | `Unidade de controle inválida: use kg, L ou un.` |
| Rendimento inválido (vazio, ≤ 0, mais de 3 casas, acima de 999.999,999, com texto) | `Informe o rendimento do lote como um número maior que zero, com até 3 casas decimais.` |
| Porções fora de 1 a 9999 ou fracionada | `Informe um número de porções entre 1 e 9999.` |
| Estoque mínimo ou máximo vazio | `Informe o estoque mínimo.` · `Informe o estoque máximo.` |
| Estoque inválido (negativo, mais de 3 casas, acima de 999.999,999, com texto) | `Informe o estoque mínimo como um número válido.` · idem para o máximo |
| Máximo menor ou igual ao mínimo | `O estoque máximo deve ser maior que o mínimo.` |
| Modo de conservação vazio | `Informe o modo de conservação.` |
| Modo ausente ou inativo (admin) | `Cadastre ou reative o modo de conservação «{texto da planilha}» em Modos de conservação para importar esta ficha.` |
| Idem (estoquista) | `Peça a um administrador. ` + a frase acima |
| Validade mal escrita | `Validade inválida: use um número de horas ou dias, como «3 dias» ou «72 horas».` |
| Validade fora de 1 hora a 365 dias | `A validade vai de 1 hora a 365 dias.` |
| Validade acima do teto do modo | a do cadastro: `Acima do teto do modo (5 dias).` |
| Categoria sem vínculo ao grupo Produção | as da importação de pratos, com «Produção» no lugar de «Pratos» (§6.6) |
| Insumo do estoque com o nome da produção | `Já existe um insumo com este nome.` · `Já existe um insumo inativo com este nome.` (as do cadastro, `ITEM_ALREADY_EXISTS`) |

Avisos (`rows[].warnings`, não impedem a seleção):
- Produção com campos de prato preenchidos: `Campos de prato ignorados: Markup, Preço de venda.`
- Prato com campos de produção preenchidos (quando o bloco é prato por `Tipo: Prato` ou porque nada indica produção): `Campos de produção ignorados: Modo de conservação, Validade.`

## 5. Schemas

Nenhum schema novo. A produção é montada em `CreateSubRecipeRequest` (já existente); a resposta da prévia continua um `dict` (`SuccessResponse[dict]`), com as chaves do §4.2.

## 6. Especificação técnica

> Todos os trechos seguem o `AGENT.md` §7: identificadores, comentários e logs em inglês; só o texto exibido ao usuário em PT-BR.

### 6.1. Rótulos novos (`LABELS`)

```python
LABELS |= {
    "tipo": "type", "unidade de controle": "control_unit", "porcoes": "doses", "doses": "doses",
    "perdas": "losses", "estoque minimo": "min_stock", "estoque maximo": "max_stock",
    "modo de conservacao": "conservation_mode", "validade": "shelf_life",
}
```

`_label` e `_blocks` não mudam: um rótulo novo cai em `meta[kind]` como os outros. A chave `Rendimento` continua `portions` no `meta`; é o **tipo do bloco** que decide o que ela significa (§6.4).

### 6.2. Tipo do bloco

Ordem dos sinais: (1) o `Tipo:` escrito; (2) a `Unidade de controle:` preenchida (toda produção tem uma, o prato nunca); (3) nenhum dos dois: prato, como os arquivos de hoje. O `Tipo:` escrito vale mais que os outros campos. `Porções:` **não** é sinal (D14).

```python
_DISH_TYPES = {"prato", "prato final"}
_PRODUCTION_TYPES = {"producao", "sub-receita", "sub receita", "subreceita"}
# Only a production uses them; without a type signal they block the row (D1)
_PRODUCTION_ONLY_KINDS = ("min_stock", "max_stock", "conservation_mode", "shelf_life", "losses")


def _informed(value: str) -> bool:
    """Not blank, not «-» or «R$ -», and, when a number, not zero (a copied model with zeros is empty)."""


def _block_type(meta: dict[str, str]) -> RecipeType | None:
    """None = the type cannot be told: unknown «Tipo:» text, or production-only fields with no signal."""
    written = _key(meta.get("type", ""))
    if written:
        if written in _DISH_TYPES:
            return RecipeType.FINAL_DISH
        return RecipeType.SUB_RECIPE if written in _PRODUCTION_TYPES else None
    if _informed(meta.get("control_unit", "")):
        return RecipeType.SUB_RECIPE
    if any(_informed(meta.get(kind, "")) for kind in _PRODUCTION_ONLY_KINDS):
        return None
    return RecipeType.FINAL_DISH
```

A prévia escolhe a mensagem de `None`: com `Tipo:` escrito, "Tipo inválido: use Prato ou Produção."; sem ele, "Tipo da ficha não identificado: informe «Tipo: Prato» ou «Tipo: Produção»." (§4.5).

### 6.3. Composição compartilhada

O laço que hoje está dentro de `_payload` (linhas de insumo: busca no estoque, unidade, bruta, líquida, fator, consolidação de repetidos, avisos) vira `_merge_items(session, ctx, headers, raw_items, mapping, cache, warnings) -> dict`, sem mudar uma linha de comportamento. `_payload` (prato) chama `_merge_items` e mantém assinatura e resultado. A montagem da lista `items` do corpo (`inventory_item_id`, `unit`, `gross_quantity`, `net_quantity` com 3 casas) vira `_items_body(merged)`, usada pelos dois.

### 6.4. Produção: `_production_payload`

```python
async def _production_payload(session, ctx, meta, headers, raw_items, mapping, categories, mode, cache, warnings):
    """CreateSubRecipeRequest of one block; ValueError carries the text shown in the preview."""
```

Passos, nesta ordem (o primeiro erro vence, como no prato):

1. **Unidade de controle** (`_control_unit`): `_key` do texto; `kg`, `quilograma(s)`, `quilo(s)` → `kg`; `l`, `litro(s)` → `l`; `un`, `und`, `unid`, `unidade(s)` → `un`. Vazio e desconhecido: mensagens do §4.5.
2. **Rendimento** (`_batch_quantity`): `_number` e depois as regras de `Quantity3` (> 0, ≤ 999999,999, no máximo 3 casas, conferido por `as_tuple().exponent`). Aqui a chave `Rendimento` é a **quantidade do lote na unidade de controle**, nunca "porções" (D4).
3. **Porções** (`meta["doses"]`): vazio vale `1` (o mesmo padrão do formulário, `recipe-form.schema.ts`); senão inteiro de 1 a 9999 (`_integer`, que já recusa fração).
4. **Estoque mínimo e máximo** (`_stock_quantity`): obrigatórios, ≥ 0, ≤ 999999,999, no máximo 3 casas; depois máximo > mínimo.
5. **Mão de obra** e **perdas**: opcionais (`_optional`), `Money` do schema.
6. **Composição** (`_merge_items`), como no prato.
7. **Validade** (`_shelf_life_of`): ver §6.5.
8. **Corpo**:

```python
CreateSubRecipeRequest.model_validate({
    "recipe_type": "sub_recipe", "name": _format_name(meta["name"]), "category_id": category.id,
    "control_unit": control_unit, "yield_quantity": _decimal(batch), "portions": doses,
    "prep_time_minutes": ..., "description": ..., "steps": ..., "items": _items_body(merged),
    "labor_cost": ..., "losses_cost": ..., "min_stock": ..., "max_stock": ...,
    "initial_stock": "0",  # D5
    "shelf_lives": [{"conservation_mode_id": mode.id, "value": value, "unit": unit}],
})
```

`description` e `prep_time_minutes` usam as mesmas regras do prato (Detalhes, Peso, Código do produto e Tamanho compõem a descrição; tempo de preparo em minutos).

### 6.5. Modo de conservação e validade

- **Modo**: `modes` = `inventory.list_active_conservation_modes(...)`, lido **uma vez** por prévia e indexado por `_key(mode.name)`. O texto da planilha é comparado pelo mesmo `_key` (caixa e acento não importam, como a categoria). Ausente do índice: mensagem do §4.5 (admin ou estoquista, `ctx.role`).
- **Validade** (`_shelf_life_of(text, mode)`):
  - vazia: usa `mode.default_shelf_life.hours`, convertida por `inventory.shelf_life_out` (`value`, `unit`); `shelf_life` da linha mostra esse valor;
  - preenchida: `^(\d+)\s*(h|hora|horas|d|dia|dias)$` sobre o `_key` do texto; dia vira `ShelfLifeUnit.DAYS`, hora `HOURS`; sem unidade, fracionada ou não casada → "Validade inválida..."; fora de 1 hora a 365 dias (`inventory.check_shelf_life_hours(inventory.to_hours(...))`, que lança `ValueError`) → "A validade vai de 1 hora a 365 dias.";
  - o teto do modo e a regra "modo ativo" são conferidos por `recipes.shelf_lives.validate_shelf_lives` (a mesma da criação), chamada pela prévia com a linha montada. O `AppError` dela (`Acima do teto do modo (N).`) já é tratado pelo `except (ValueError, AppError)` da prévia.

### 6.6. Prévia (`preview`)

Mudanças, com o fluxo do prato intacto:

1. **Categorias por grupo.** `categories` deixa de ser um único dicionário: `categories_by_group = {}` preenchido sob demanda com `repository.list_active_categories(group=...)` — `RecipeGroup.DISH` para prato, `RecipeGroup.PRODUCTION` para produção — e só consultado quando o arquivo tem um bloco daquele tipo. `_category_guidance` e `_existing_category` recebem o grupo e escrevem «Pratos» ou «Produção» na frase (`errors._GROUP_LABEL` é privado do `errors.py`; o `imports.py` mantém o próprio mapa de dois rótulos). A frase para o prato não muda um caractere.
2. **Linha do bloco.** A linha nasce com `type` (`_block_type`), `yield` e `shelf_life` em `None`. Bloco cujo tipo não se identifica (`_block_type` devolveu `None`): `status="invalid"`, o erro do §4.5 que couber, `type=None`, sem as checagens seguintes.
3. **Nome.** Duplicado no arquivo ou no sistema (`find_recipe_by_normalized_name`): `duplicate`, como hoje, para os dois tipos. **Só na produção**, depois disso: `_find_any_item_named` (busca `inventory.search_item_ids` + `get_stock_items`, compara `_key(name)` e **não** filtra por `is_active`) → se achar, `invalid` com `ITEM_ALREADY_EXISTS` (`inactive` conforme o insumo). Sem essa checagem, o erro só apareceria na confirmação e derrubaria o lote inteiro.
4. **Categoria, depois composição e demais campos**, na ordem do §6.4, com `check_depth(recipe_type=SUB_RECIPE)` e `validate_lines` (já usados pelo prato).
5. **Avisos de campos do outro tipo** (`_ignored_fields`): campo "preenchido" é o de `_informed` (§6.2). Produção: Markup, Preço de venda, Preço de venda ideal, Tipo de embalagem, Gastos adicionais, Preço da embalagem, Outros valores. Prato: Unidade de controle, Porções, Estoque mínimo, Estoque máximo, Modo de conservação, Validade, Perdas (a unidade de controle só aparece aqui com `Tipo: Prato` escrito; sem ele ela já faz o bloco ser produção). Um aviso por linha, com os nomes na ordem desta lista.
6. **Linha pronta.** Produção válida preenche `yield` e `shelf_life` e `composition`; `payloads[index]` guarda o `CreateSubRecipeRequest`. O restante (`snapshot`, `file_hash`, `confirm`) já serve a qualquer `CreateRecipeRequest` (`payload.model_dump(mode="json")`).

### 6.7. Confirmação

`confirm` não muda: `recipes.stage_recipe` aceita as duas formas. O insumo semi-preparado, a categoria do insumo produzido, o código `REC-NNN` e a validade nascem exatamente como no cadastro. A ordem de cadastro é a do arquivo (os ids da seleção, sem repetição).

### 6.8. Modelo Excel

`template(kind: RecipeType = RecipeType.FINAL_DISH) -> bytes`. O prato devolve **os mesmos bytes de hoje** (casos 23 e 29). A produção devolve um `.xlsx` com **uma aba**, "Produção" (a importação lê só a primeira aba, Revisão de 2026-12-11), neste bloco:

```
Ficha técnica:        Exemplo de produção
Tipo:                 Produção
Rendimento:           2
Unidade de controle:  kg
Porções:              10
Categoria:            Bases, Molhos & Caldos
Estoque mínimo:       1
Estoque máximo:       5
Modo de conservação:  Refrigerado
Validade:             3 dias
Mão de obra:          0
Perdas:               0
Tempo de preparo:     20
Detalhes:
Item Insumo | Marca | Unidade de Medida | Quantidade Bruta | Quantidade Líquida | Fator de Correção | Custo Unitário | Custo Total
Farinha de trigo | | g | 100 | 100
Modo de preparo:      Misture os ingredientes.
```

Largura e estilo do cabeçalho iguais aos do modelo de prato.

### 6.9. Rota

```python
@router.get("/recipes/import/template")
async def recipe_import_template(_: RecipeWriterContext, type: Annotated[RecipeType, Query()] = RecipeType.FINAL_DISH) -> Response:
```

O nome do arquivo e o conteúdo mudam pelo tipo (§4.1). `RecipeType` já existe e tem os valores `final_dish` e `sub_recipe`; valor desconhecido dá o `422` padrão do FastAPI no envelope do projeto.

### 6.10. O que não muda

`FIELDS`, `_header`, `_column_indices`, `_find_item`, `_integer`, `_number`, o leitor tabular (`core/tabular.py`), `confirm`, `stage_recipe`, a validação do `mapping` no router, a primeira aba apenas.

## 7. Decisões desta spec

Cada uma é uma recomendação para aprovação (skill `spec` §0).

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O tipo vem, nesta ordem, do `Tipo:` escrito (Prato ou Produção), da `Unidade de controle:` preenchida (produção) ou, sem nenhum dos dois, é Prato. O `Tipo:` escrito vale mais que os outros campos. Estoque mínimo, estoque máximo, modo de conservação, validade ou perdas **sem** sinal de tipo bloqueiam a linha | A unidade de controle é obrigatória em toda produção e não existe no prato; os arquivos de hoje seguem iguais; a trava impede que um campo esquecido crie o tipo errado em silêncio (**revisão 1**) |
| D2 | Pratos e produções convivem no mesmo arquivo, na primeira aba, na mesma prévia e na mesma transação | Um fluxo só; o `confirm` já é genérico |
| D3 | Campos próprios da produção: **obrigatórios** unidade de controle, rendimento, estoque mínimo e máximo, modo de conservação; **opcionais** porções (padrão 1), validade (padrão do modo), mão de obra, perdas, tempo de preparo | São os campos que o formulário da sub-receita exige (`recipe-form.schema.ts`); a validade tem padrão porque o modo já traz uma |
| D4 | Na produção, `Rendimento` é a quantidade do lote na unidade de controle e `Porções` são as doses | Espelha o formulário ("Rendimento total (lote padrão)" e "Nº estimado de porções / doses"). No prato, `Rendimento` continua sendo porções |
| D5 | Estoque inicial não é importável: a produção nasce com saldo 0 | Saldo inicial exige custo e vira movimentação; o saldo nasce pela Ordem de Produção |
| D6 | Um modo de conservação por produção, só entre os ativos; a importação não cria nem reativa modo | Uma coluna a mais por modo não cabe no bloco; os demais modos entram na ficha. Mesma regra da categoria |
| D7 | A categoria da produção é do grupo Produção, ativa; a importação não cria categoria | Estende a decisão 21 dos grupos ao outro grupo |
| D8 | O nome da produção não pode ser o de nenhum insumo do estoque (ativo ou inativo); a prévia avisa antes | A produção cria o insumo com esse nome; o erro só na confirmação derrubaria o lote |
| D9 | Composição como no prato: insumos já existentes e ativos (brutos ou semi-preparados). Produção do mesmo arquivo não serve de insumo: importar em duas rodadas | Evita ordem de dependência e ciclo dentro do arquivo; se for necessário, vira spec própria |
| D10 | Campo do outro tipo preenchido vira **aviso**, não erro (a exceção é a falta de sinal de tipo, D1) | O modelo é copiado inteiro; o aviso aparece antes de confirmar |
| D11 | Modelo de produção em download próprio (`?type=sub_recipe`); o modelo de prato não muda | Os testes e os arquivos em uso dependem do modelo atual; a importação lê só a primeira aba, então dois exemplos em abas diferentes não funcionariam |
| D12 | A prévia só ganha chaves (`type`, `yield`, `shelf_life`) | A tela atual continua funcionando até a Tech-spec 23 |
| D13 | A busca de modo por nome entra no `inventory/public.py` (Inventory 52), não por acesso direto ao repositório | `backend-architecture` §4: entre módulos, só por `public.py`; mudança de contrato é spec do módulo dono |
| D14 | `Porções` não decide o tipo e é opcional na produção (padrão 1) | Há produções que não se dividem em porções (caldos, molhos); o formulário também começa em 1 (**revisão 1**) |

## 8. Ajustes em outras specs

Aplicar como nota de revisão ao concluir (nunca em silêncio):
- [Tech-spec 17](./completed/SPEC-17-IMPORT-TECH-SPEC.md): a importação também cria produções (Tech-spec 22).
- [Tech-spec 21](./completed/SPEC-21-FRONT-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md) §10: o texto de apoio "A categoria precisa estar ativa e no grupo Pratos" muda na Tech-spec 23.
- [Acordo dos grupos](../../docs/inventory/ACORDO-GRUPOS.md) decisão 21: acrescentar "e, para produções, ao grupo Produção" (proposta ao dono do acordo; o agente não edita o acordo sem aprovação).

Docs ao concluir: `CHANGELOG.md` e `SUMMARY.md` do `tech-spec` (a seção "Importação de pratos finais" passa a falar de produções). **Divergência a corrigir junto:** o `SUMMARY.md` diz "na mesma aba ou em abas separadas", mas a importação lê só a primeira aba desde 2026-12-11 (CHANGELOG daquela data e `core/tabular.py`).

## 9. Critérios de aceite

- [ ] Um arquivo com um bloco de prato (sem `Tipo:`) e um de produção gera duas linhas válidas na prévia, com `type` correto, e a confirmação cria as duas fichas.
- [ ] A produção importada é igual à cadastrada pelo formulário: ficha `sub_recipe`, insumo semi-preparado com o mesmo nome e categoria do insumo produzido acompanhando a da ficha, saldo `0`, código `REC-NNN`, validade gravada com o modo e o prazo.
- [ ] Rendimento, unidade de controle, porções, estoques, perdas e mão de obra são lidos como no §6.4, com as mensagens do §4.5.
- [ ] Modo ausente ou inativo, categoria fora do grupo Produção e nome de insumo repetido bloqueiam a linha na **prévia**, com orientação diferente para admin e estoquista.
- [ ] Validade vazia usa a do modo; acima do teto ou mal escrita bloqueia a linha.
- [ ] Campos do outro tipo preenchidos geram o aviso; vazios ou zerados não.
- [ ] O tipo vem do `Tipo:` ou da unidade de controle; campos só de produção sem sinal de tipo bloqueiam a linha, e `Porções` sozinho não faz a ficha virar produção.
- [ ] O modelo `?type=sub_recipe` importa sozinho, sem erro de estrutura (os erros de categoria e de modo, esperados num cadastro novo, são só de dados). O modelo de prato é byte a byte o de hoje.
- [ ] Nada é gravado quando a confirmação falha (atomicidade) e nada vaza entre empresas (modo, categoria e insumo de outra empresa não são aceitos).
- [ ] A suíte inteira do backend passa (`TEST_DB=local uv run pytest`), incluindo o `test_architecture.py`.
- [ ] `python3 .agent/tools/check_harness.py` sem achados.

## 10. Casos de teste

Arquivo `backend/tests/modules/recipes/test_recipe_import_productions.py` (usa os fixtures do `conftest.py` da pasta; os modos de conservação vêm do estoque).

**Leitura do bloco (puros, sem banco)**
1. `Tipo:` vazio (sem unidade de controle e sem campos de produção), `Prato` e `Prato final` → `final_dish`.
2. `Produção`, `producao` (sem acento, maiúsculas) e `Sub-receita` → `sub_recipe`.
3. `Tipo:` com `Sobremesa` → `None`; a linha do bloco fica `invalid` com "Tipo inválido: use Prato ou Produção."
4. `_blocks` lê `control_unit`, `min_stock`, `max_stock`, `conservation_mode`, `shelf_life`, `losses` e `doses` num bloco de produção; um bloco de prato do modelo atual segue com as mesmas chaves de antes (regressão).
5. O modelo de produção (`template(RecipeType.SUB_RECIPE)`) tem uma aba "Produção" e `_blocks` lê **um** bloco de produção com os campos do §6.8.

**Campos da produção**
6. Produção válida → `CreateSubRecipeRequest` com `control_unit`, `yield_quantity` e `portions` como no arquivo, `initial_stock == "0"` e `shelf_lives` com o modo.
7. Unidade de controle: `kg`, `Quilograma`, `L`, `litro`, `un`, `Unidade` aceitas; `g` e `ml` → "Unidade de controle inválida"; vazia → "Informe a unidade de controle".
8. Rendimento: `1,5` e `12` aceitos; `0`, `-1`, `abc`, `1,2345`, `1.000.000` e vazio → a mensagem do §4.5; `12 porções` → a mesma mensagem (na produção a unidade não vem no rendimento).
9. Porções: vazio → 1; `0`, `10000` e `2,5` → "Informe um número de porções entre 1 e 9999."
10. Estoque: mínimo e máximo ausentes → duas mensagens, uma por campo, na ordem mínimo e máximo; máximo igual ou menor que o mínimo → "O estoque máximo deve ser maior que o mínimo."; `0` como mínimo é aceito.
11. Mão de obra e perdas opcionais; `R$ 10,50` e `10,5` leem 10.50; texto inválido → "Informe um valor válido para mão de obra." (e para perdas).

**Modo de conservação e validade**
12. O nome do modo casa por caixa e acento (`refrigerado`, `REFRIGERADO`); modo inexistente e modo inativo → o erro do §4.5, com "Peça a um administrador." para o estoquista e sem o prefixo para o admin; vazio → "Informe o modo de conservação."
13. Validade `3 dias`, `72 horas`, `72h`, `3d`, `1 dia`, `1 hora` aceitas, com o valor e a unidade certos; `3`, `0 dias`, `1,5 dias`, `três dias` → "Validade inválida"; `366 dias` → "A validade vai de 1 hora a 365 dias."
14. Validade acima do teto do modo (modo com teto de 5 dias, arquivo com `6 dias`) → "Acima do teto do modo (5 dias)."
15. Validade vazia: a linha usa o padrão do modo (`shelf_life` na prévia igual a `default_shelf_life`) e a ficha cadastrada guarda essas horas.

**Categoria, nome e composição**
16. Categoria ativa do grupo Produção → válida; categoria só de Pratos num bloco de produção → "Vincule a categoria «...» ao grupo Produção em Categorias de Ficha para importar esta ficha."; inexistente → "Cadastre a categoria «...» no grupo Produção ..."; estoquista → com "Peça a um administrador. ".
17. Categoria do grupo Produção num bloco de **prato** continua rejeitada com a frase do grupo Pratos (regressão do caso 37 a 41 da Tech-spec 20).
18. Nome igual ao de outra ficha no arquivo ou no sistema → `duplicate` (os dois tipos); nome igual ao de um insumo bruto ativo → `invalid` "Já existe um insumo com este nome."; ao de um insumo inativo → "Já existe um insumo inativo com este nome."
19. Composição: insumo bruto e insumo semi-preparado já existentes aceitos; insumo inexistente → "Insumo ativo não encontrado no Estoque: X."; composição que passa de 5 níveis → o erro de profundidade do cadastro; repetições consolidam e avisam, como no prato.
20. Produção que usa, na composição, outra produção do **mesmo arquivo** → "Insumo ativo não encontrado no Estoque: X." (D9).

**Avisos**
21. Produção com `Markup:` e `Preço de venda:` preenchidos → `Campos de prato ignorados: Markup, Preço de venda.`; com os mesmos rótulos vazios ou `0` → sem aviso.
22. `Tipo: Prato` escrito, com `Modo de conservação:` e `Validade:` → ficha de prato com o aviso `Campos de produção ignorados: Modo de conservação, Validade.` (o `Tipo:` escrito vale mais que os campos).

**Rotas**
23. `GET .../import/template` sem `type` e com `type=final_dish` → mesmos bytes de `template()`; `type=sub_recipe` → `.xlsx` com `Content-Disposition` `modelo-producao.xlsx`; `type=x` → 422; cozinheiro → 403.
24. `POST .../import/preview` com arquivo misto (um prato, uma produção, uma produção inválida): `status` `["valid", "valid", "invalid"]`; as linhas trazem `type`, e a produção válida traz `yield` e `shelf_life`; o prato traz `yield` e `shelf_life` `null`.
25. `POST .../import/confirm` com a seleção do caso 24: devolve `{created: 2}`; `GET /recipes` lista as duas fichas; a produção tem `recipe_type == "sub_recipe"`, o insumo semi-preparado existe no estoque com saldo 0, e a validade guardada é a do arquivo.
26. Confirmação com a produção que deixou de valer entre a prévia e a confirmação (por exemplo, o insumo de mesmo nome foi criado): `409` "A seleção mudou...", e **nada** gravado (nem o prato selecionado junto).
27. Duas confirmações simultâneas do mesmo arquivo com uma produção: uma cria, a outra falha sem duplicar a ficha nem o insumo (o `lock_company_recipes` serializa).
28. Isolamento de tenant: um modo, uma categoria e um insumo da empresa B com o mesmo nome do arquivo **não** são aceitos para um admin da empresa A (linha `invalid`); nenhuma ficha da empresa B muda.

**Regressão**
29. Um arquivo só de pratos produz as mesmas linhas de antes (mesmos `status`, `errors`, `warnings`), só com `type == "final_dish"`, `yield` e `shelf_life` `null`; `template()` não muda (caso 23).

**Tipo do bloco (revisão 1)**
30. `Tipo:` vazio e `Unidade de controle:` preenchida (`kg`, `L` e `un`) → `sub_recipe`.
31. `Tipo:` vazio, sem unidade de controle e com **um só** de `Modo de conservação:`, `Estoque mínimo:` (não zero), `Estoque máximo:`, `Validade:` ou `Perdas:` (não zero) → linha `invalid` com "Tipo da ficha não identificado: informe «Tipo: Prato» ou «Tipo: Produção».", `type` `null`, sem outras checagens. Com todos zerados ou vazios → prato, sem erro nem aviso.
32. `Tipo: Produção` com `Unidade de controle:` vazia → produção, com o erro "Informe a unidade de controle (kg, L ou un)." (o tipo escrito vale).
33. `Tipo: Prato` com `Unidade de controle: kg` → prato, com o aviso `Campos de produção ignorados: Unidade de controle.`
34. `Porções: 4` sozinho (sem `Tipo:` e sem unidade de controle) → **prato**, com o aviso `Campos de produção ignorados: Porções.`; uma produção sem `Porções:` → porções 1 (caso 9).
