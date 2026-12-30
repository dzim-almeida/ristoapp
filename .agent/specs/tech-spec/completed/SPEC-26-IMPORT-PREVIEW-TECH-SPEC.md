# Tech-spec 26 — Leitura, validação e prévia da importação de pratos e produções (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30) |
| Camada       | Backend (FastAPI) |
| Dependências | [Inventory 68](../../inventory/completed/SPEC-68-RECIPE-IMPORT-CONTRACT-INVENTORY.md), [Tech-spec 25](./SPEC-25-IMPORT-TEMPLATE-TECH-SPEC.md) |
| Bloqueia     | [Tech-spec 27](./SPEC-27-IMPORT-CONFIRM-TECH-SPEC.md) e a tela da importação |
| Referência   | [Acordo da importação](../../../docs/tech-spec/ACORDO-IMPORTACAO.md) decisões 1, 2, 4 a 6, 8 a 11, 13 a 15, 17, 18, 20 a 37; [modelo](../../../docs/tech-spec/MODELO-PLANILHA-IMPORTACAO.md) §1 e §3; [Figma](../../../docs/tech-spec/figma/LINKS.md) Importação 02 a 04 e 07 |

> **Revisão 1 (2026-12-30) — implementação:**
> - `list_recipe_names` não traz `inventory_item_id`: o insumo da produção cadastrada já vem do catálogo, pelo nome.
> - Três mensagens que o §6.10 não previa: fator que zera a líquida sem divisão ("Com este fator, a quantidade líquida fica zerada.", a mesma do cadastro), unidade do prazo desconhecida ("Use horas ou dias.") e mais de 10 modos ("A ficha aceita até 10 modos de conservação.").
> - Prato com o nome de um insumo e que usa esse insumo (ex.: uma bebida de revenda) é aceito: a linha aponta para o insumo. "A ficha não pode usar ela mesma" vale quando não há insumo com esse nome.
> - Nas fichas de um ciclo, o bloqueio pela outra produção aparece junto do erro próprio, como a regra do §6.9 diz.
> - Fora da lista: dois testes da confirmação antiga (`test_recipe_category_groups_concurrency.py` e `test_item_replacement_recipes.py`) saem aqui e voltam no formato novo na Tech-spec 27; `services/import_template.py` passa a usar `unit_label` de `import_values.py`.

> **Revisão 2 (2026-12-30) — prazo acima do teto continua em `shelf_lives`:** o frame 02 mostra "Refrigerado, 10 dias" na ficha com esse erro, e a API devolvia a lista vazia. O prazo foi lido; só passa do teto. Achado na comparação da Tech-spec 29 com o Figma.

> **Revisão 3 (2026-12-30) — [verificação da importação](../../../docs/tech-spec/VERIFICACAO-IMPORTACAO.md), aprovada pelo usuário:** (1) produções do mesmo ciclo não aparecem em `blocked_by` uma da outra: o erro do ciclo já diz tudo (achado 14; revisa o §6.9 e a Revisão 1). (2) Markup vazio deixa de ser aviso: `is_default_markup` conta que vale o padrão, e a ficha fica `ready` (achado 17; revisa o §6.5 e a tabela de avisos).

> **Revisão 4 (2026-12-30) — nomes da [ADR-005](../../../docs/inventory/adr/ADR-005-NOMENCLATURA-PREPARO.md) do `inventory`, decididos pelo usuário ([acordo](../../../docs/tech-spec/ACORDO-IMPORTACAO.md) decisões 40 a 42):** as mensagens e os títulos de aba e coluna usam os nomes novos ("Já existe um preparo com este nome.", "… não está no Estoque nem nos preparos deste arquivo.", "grupo Preparos"). O arquivo da versão 1 responde `IMPORT_TEMPLATE_INVALID`. O grupo da categoria continua lido pelo grupo do sistema, não pelo nome.

---

## 1. Objetivo

`POST /recipes/import/preview` lê o modelo novo e devolve cada produção e cada prato como seriam gravados, com **todos** os erros e avisos. Nada é gravado.

## 2. Escopo

**Dentro do escopo**
- Leitura das cinco abas pela chave técnica da linha 3.
- Validação completa, divisão pelo rendimento, dependências, ciclo e profundidade.
- Resposta tipada da prévia e códigos de erro do arquivo.
- Remoção da importação em blocos: associação de colunas, CSV, troca automática de categoria e `template()` antigo (decisões 2, 31 e 34).

**Fora do escopo**
- Gravar (Tech-spec 27). Esta spec retira `confirm` antigo e a rota responde `404` até a 27, no mesmo PR.
- Marcar, desmarcar e filtrar fichas: é da tela (decisões 30 e 37). A API dá a dependência entre as fichas em `uses`.
- Editar dados na prévia, atualizar ficha existente (acordo §7).

## 3. Arquivos afetados

Caminhos em `backend/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/core/tabular.py` | alterar | `read_workbook` (§6.1); `read_rows` não muda |
| `src/modules/recipes/services/import_reader.py` | criar | Células em linhas por chave (§6.2) |
| `src/modules/recipes/services/import_values.py` | criar | Números, unidades, nomes e divisão: funções puras (§6.3 e 6.4) |
| `src/modules/recipes/services/import_plan.py` | criar | Validação e plano (§6.5 a 6.10) |
| `src/modules/recipes/services/imports.py` | reescrever | `preview` e a impressão digital (§6.11) |
| `src/modules/recipes/services/tree.py` | alterar | `saved_heights` (§6.9) |
| `src/modules/recipes/database/repository.py` | alterar | `list_recipe_names`, `list_categories_with_groups` |
| `src/modules/recipes/schemas/imports.py` | criar | §5 |
| `src/modules/recipes/schemas/recipes.py` | alterar | `ImportSubRecipeRequest` e `stock_range` com limites vazios (Tech-spec 27 §5) |
| `src/modules/recipes/constants.py`, `errors.py` | alterar | Limites e códigos (§4.2) |
| `src/modules/recipes/routers/recipes.py` | alterar | Envio, resposta tipada; sai `mapping` |
| `src/modules/recipes/README.md` | alterar | Linhas de `services/` e `schemas/` |
| `tests/core/test_tabular_workbook.py` | criar | Casos 1 a 5 |
| `tests/modules/recipes/import_workbook.py` | criar | Apoio: preenche o modelo gerado a partir de dicionários |
| `tests/modules/recipes/test_recipe_import_values.py` | criar | Casos 6 a 13 |
| `tests/modules/recipes/test_recipe_import_preview.py` | criar | Casos 14 a 49 |
| `tests/modules/recipes/test_recipe_import.py` | remover | Testa só o formato em blocos |

Conferido: `services/imports.py` do `recipes` só é importado pelo router e por `test_recipe_import.py`. `core/tabular.py` é usado também por `sales` e `inventory`, por isso `read_rows` fica igual.

## 4. Contrato da API

### 4.1. `POST /api/v1/recipes/recipes/import/preview`

Admin e estoquista. `multipart/form-data` com um campo, `file`. Qualquer outro campo: `422 IMPORT_REQUEST_INVALID`. O teto do envio continua em 5 MB mais 256 KB de formulário, por soma de blocos.

`200`, `SuccessResponse[ImportPreviewOut]` (§5). Ficha com erro **não** é erro HTTP. "Conferir de novo" (decisão 36) é a mesma chamada com o mesmo arquivo.

### 4.2. Erros do arquivo

Todos `422` com `field: "file"`, fábricas em `errors.py`:

| Código | Mensagem |
|--------|----------|
| `IMPORT_FILE_REQUIRED` | Selecione um arquivo Excel. |
| `IMPORT_FILE_UNSUPPORTED` | Envie um arquivo Excel (.xlsx) no modelo do RistoApp. |
| `IMPORT_FILE_TOO_LARGE` | O arquivo excede o limite de 5 MB. |
| `IMPORT_TOO_MANY_ROWS` | O arquivo tem mais de 5.000 linhas preenchidas. Divida em mais arquivos. |
| `IMPORT_TEMPLATE_INVALID` | Este arquivo não está no modelo atual. Baixe o modelo novo e copie os dados para ele. Nada foi cadastrado. |
| `IMPORT_TOO_MANY_RECIPES` | O arquivo tem {n} fichas e o limite é 200. Divida em {k} arquivos. |
| `IMPORT_EMPTY` | Nenhuma ficha preenchida nas abas Produções e Pratos. |
| `IMPORT_REQUEST_INVALID` | Envio inválido. Selecione o arquivo outra vez. |

`{k}` é `ceil(n / 200)`, por extenso até dez ("dois", "três"...) e em algarismos acima. CSV cai em `IMPORT_FILE_UNSUPPORTED`; o modelo em blocos, em `IMPORT_TEMPLATE_INVALID`.

A importação antiga respondia `400`. Os códigos novos seguem o `api-contract` §7.1.

## 5. Schemas

`schemas/imports.py`. Decimais em texto, como no resto da API.

```python
class ImportStatus(StrEnum):
    READY = "ready"
    WARNING = "warning"  # enters, worth a look
    ERROR = "error"  # does not enter
    EXISTING = "existing"  # ignored


class ImportIssueOut(BaseModel):
    sheet: str  # "Ingredientes"
    lines: list[int]  # spreadsheet lines, ascending
    field: str | None  # column title; None = the whole line
    message: str


class ImportBlockOut(BaseModel):
    """A production of the file this recipe uses and that can't enter."""

    id: int
    name: str
    line: int  # line of Ingredientes
    error_count: int  # its own errors; 0 = it is blocked by another production


class ImportLineOut(BaseModel):
    name: str
    from_file: bool
    sheet_quantity: Decimal  # gross as in the spreadsheet, 3 places
    sheet_unit: Unit
    unit: Unit
    gross_quantity: Decimal  # as it will be saved
    net_quantity: Decimal
    correction_factor: Decimal  # 2 places


class ImportSplitMoneyOut(BaseModel):
    sheet: Decimal
    value: Decimal  # as it will be saved


class ImportShelfLifeOut(BaseModel):
    mode: str
    shelf_life: ShelfLifeOut
    is_mode_default: bool  # the period was empty


class ImportExistingOut(BaseModel):
    id: uuid.UUID
    is_active: bool


class ImportRecipeOut(BaseModel):
    id: int  # 1.. in the order of the file, productions first
    line: int
    name: str
    category: str | None  # name in the system when found, else as typed
    status: ImportStatus
    items_count: int
    items: list[ImportLineOut]  # only the lines that could be read
    uses: list[int]  # ids of the productions of the file, direct
    errors: list[ImportIssueOut]
    blocked_by: list[ImportBlockOut]
    warnings: list[ImportIssueOut]
    existing: ImportExistingOut | None


class ImportProductionOut(ImportRecipeOut):
    yield_quantity: Decimal | None
    control_unit: Unit | None
    portions: int | None
    shelf_lives: list[ImportShelfLifeOut]
    labor_cost: Decimal | None
    losses_cost: Decimal | None
    min_stock: Decimal | None
    max_stock: Decimal | None


class ImportDishOut(ImportRecipeOut):
    batch_dishes: int | None  # "Rende quantos pratos"
    menu_price: Decimal | None
    markup: Decimal | None
    is_default_markup: bool
    labor_cost: ImportSplitMoneyOut | None
    additional_costs: ImportSplitMoneyOut | None


class ImportMissingItemOut(BaseModel):
    name: str  # as first typed
    recipes: list[str]
    lines: list[int]


class ImportPreviewOut(BaseModel):
    file_hash: str
    productions: list[ImportProductionOut]
    dishes: list[ImportDishOut]
    missing_items: list[ImportMissingItemOut]
    unassigned: list[ImportIssueOut]  # lines that belong to no recipe of the file (D4)
```

Campo ilegível vem `null`, com o erro em `errors`. Os totais por situação a tela conta.

## 6. Especificação técnica

### 6.1. `core/tabular.py`

```python
SheetRows = list[tuple[int, list[Cell]]]  # (spreadsheet line, cells)


def read_workbook(data: bytes, errors: FileErrors, sheets: Collection[str]) -> dict[str, SheetRows]:
    """The named sheets of an .xlsx, without empty rows but with their real line numbers."""
```

- Mesmas defesas do `_read_xlsx`: assinatura do ZIP, tamanho descompactado de 50 MB antes de abrir, qualquer falha de leitura vira `import_file_unsupported`. Extraia o trecho comum para uma função privada.
- Aba ausente não entra no dicionário. No máximo 128 colunas. Mais de 5.000 linhas preenchidas na soma das abas pedidas: `import_too_many_rows`.
- `data_only=True`: célula com fórmula vale o resultado salvo pelo Excel; sem resultado salvo, vale vazia.

### 6.2. `import_reader.py`

```python
@dataclass(frozen=True, slots=True)
class SheetRow:
    line: int
    values: dict[str, Cell]  # key without the sheet prefix: "gross"


def read_import(data: bytes) -> dict[str, list[SheetRow]]: ...
```

1. Lê `_ristoapp` e as cinco abas de `import_layout.SHEETS`. Falta de aba, `template` diferente ou `version` diferente de 1: `IMPORT_TEMPLATE_INVALID`.
2. Mapeia as colunas pela chave da linha 3, em qualquer posição. Falta de chave que não seja `auto`, ou chave repetida: `IMPORT_TEMPLATE_INVALID`.
3. Dados da linha 5 em diante, inclusive abaixo da última linha formatada. Colunas `auto` e colunas sem chave são ignoradas. Linha só com elas não conta.

O serviço chama `await asyncio.to_thread(read_import, data)`.

### 6.3. Valores (`import_values.py`)

**Texto:** número sem casas vira inteiro em texto (`7.0` → `7`). Nomes passam por `clean_name` e ficam como digitados (decisão 25).

**Número em célula numérica:** `Decimal(format(value, ".15g"))`.

**Número em célula de texto** (tira `R$` e espaços), na ordem:

| Forma | Exemplo | Resultado |
|-------|---------|-----------|
| Inteiro | `12` | 12 |
| Vírgula decimal, com ou sem milhar | `1,5`, `1.500,25` | 1,5; 1500,25 |
| Um ponto, 1 a 3 dígitos sem zero à esquerda, e 3 dígitos | `1.500` | **ambíguo**, recusado (decisão 21) |
| Dois ou mais pontos de milhar | `1.234.567` | 1234567 |
| Outro ponto decimal | `1.5`, `0.500` | 1,5; 0,5 |
| Resto | `abc`, `1,234.50` | não é número |

Depois do arredondamento (decisão 20: dinheiro e markup em 2 casas, quantidade em 3, metade para cima) vem o limite do campo. Os limites são os da coluna em `import_layout` (Tech-spec 25 §6.1), os mesmos da validação do Excel. O fator digitado não é arredondado: entra na conta e quem arredonda é a líquida. Inteiros recusam casas decimais.

**Vazios com padrão:** porções do lote = 1 (decisão 26), rende quantos pratos = 1 (decisão 6), markup = `DEFAULT_MARKUP` com aviso (decisão 8), mão de obra, gastos e perdas = 0.

**Unidades:** `normalize_name` e a tabela: `kg`, `quilo(s)`, `kilo(s)`; `g`, `gr`, `grs`, `grama(s)`; `l`, `lt`, `litro(s)`; `ml`; `un`, `und`, `unid`, `unidade(s)`. Prazo: `h`, `hora(s)`; `d`, `dia(s)`.

**Singular e plural** (`singular_key`, categorias): por palavra com mais de 3 letras do nome normalizado, a primeira regra que servir: `oes`/`aes` → `ao`; `ais` → `al`; `eis` → `el`; `ois` → `ol`; `ns` → `m`; `res`/`zes` → tira `es`; `s` → tira. Vale o nome exato; sem ele, a categoria que for a **única** com a mesma chave.

### 6.4. Divisão pelo rendimento

```python
def split_line(gross: Decimal, net: Decimal, unit: Unit, count: int) -> tuple[Unit, Decimal, Decimal]:
    """Quantities of one dish, 3 places. In kg or L, a division that would lose precision goes to g or ml."""
```

- `count == 1`: só arredonda, na unidade digitada.
- Divide a bruta e a líquida **sem** arredondar antes. Se a unidade é `kg` ou `l` e a bruta dividida não cabe em 3 casas, as duas passam para `g` ou `ml` (×1000). Só depois arredonda.
- Se em `g` ou `ml` a bruta passaria de 999.999,999, fica na unidade digitada.
- Resultado zerado é erro da linha.

Exemplos: 1,2 kg por 8 = 0,150 kg. 0,05 kg por 8 = 6,25 g (em kg seria 0,006, erro de 4%).

Mão de obra e gastos adicionais: valor dividido e arredondado em 2 casas. O preço no cardápio não é dividido (decisão 6). O prato é gravado com `portions = 1`.

### 6.5. Consultas

Tudo em lote, uma vez por prévia, com número **fixo** de consultas:

- `repository.list_recipe_names`: id, nome normalizado, tipo, situação e `inventory_item_id` de todas as fichas;
- `repository.list_categories_with_groups`: todas as categorias da empresa com os grupos de cada uma;
- `get_item_catalog` e `get_conservation_mode_catalog`;
- `cost_lines`, uma chamada com todos os insumos usados que existem, só pelo `missing_cost`;
- `tree.saved_heights`, com os insumos produzidos usados.

### 6.6. Situação da ficha e nomes

Na ordem:

1. **Já cadastrada** (`existing`): há ficha do **mesmo tipo** com o nome normalizado, ativa ou não. É ignorada (decisão 5): sem erros, sem avisos e fora de `missing_items`. As outras fichas do arquivo usam a que está cadastrada.
2. **Erro de nome:** repetido no arquivo, nas duas abas (decisão 29); igual ao de ficha do outro tipo; na produção, igual ao de um insumo (decisão 10); vazio ou fora de 2 a 120 letras.
3. **Erro:** algum erro próprio ou alguma produção em `blocked_by`.
4. **Com aviso** ou **pronta**.

Linha sem nome mas com outro campo preenchido conta como ficha, com o nome `(sem nome)`.

As linhas de Ingredientes, Conservação e Modo de preparo se ligam à ficha pelo nome normalizado. Com nome repetido, ficam com a primeira.

### 6.7. Ingredientes

O nome da linha procura, nesta ordem: produção do arquivo que não esteja `existing`; insumo do catálogo. Então:

| Caso | Resultado |
|------|-----------|
| Produção do arquivo | Entra em `uses`; unidade-base pela unidade da produção; fator padrão 1,00 |
| Insumo ativo | Vale |
| Insumo inativo | Erro, fora de `missing_items` |
| Nome de um prato | Erro, fora de `missing_items` |
| Nada | Erro e entra em `missing_items` (decisão 4) |

`missing_items` junta por nome normalizado, na ordem do arquivo.

**Líquida e fator** (decisões 9 e 23):

- só a líquida: vale ela, menor ou igual à bruta;
- só o fator: líquida = bruta ÷ fator, a partir de 1,00;
- nenhum: fator do cadastro do insumo;
- os dois: erro quando `abs(bruta ÷ líquida − fator) > 0,01`; senão vale a líquida.

**Repetido na ficha** (decisão 24): soma bruta e líquida, na unidade das linhas quando for a mesma, senão na unidade-base. A soma vem antes da divisão. O limite de 50 insumos vale depois da soma.

### 6.8. Conservação e passos

- Modo pelo nome normalizado. Prazo e unidade vazios: padrão do modo, com aviso. Só um dos dois: erro.
- Prazo de 1 hora a 365 dias e até o teto do modo (decisão 13).
- Mesmo modo duas vezes: erro. A primeira linha é o modo padrão. Até 10 modos.
- Linha de Conservação de um **prato**: erro no prato, "Só produção tem modo de conservação."
- Passos na ordem das linhas; até 50, com até 2.000 letras.

### 6.9. Dependências, ciclo e profundidade

1. **Ciclo** entre produções do arquivo: cada produção do ciclo ganha o erro com o caminho a partir dela e as linhas de Ingredientes que o formam. Um só ciclo por produção, o primeiro na ordem das linhas.
2. **Profundidade:** a mesma conta de `check_depth`, com as alturas das produções já cadastradas:

```python
async def saved_heights(
    session: AsyncSession, ctx: SecurityContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, int]:
    """Height of the sub-recipe of each produced item; raw items are absent. Fixed number of queries."""
```

   Prato: altura até 5. Produção: altura + 1 até 5.
3. **Bloqueio** (decisão 14), em ordem de dependência: produção em erro bloqueia quem a usa **direto**. O efeito desce sozinho, porque a ficha bloqueada também fica em erro.

### 6.10. Mensagens

`field` é o título da coluna em `import_layout`. Aspas curvas em volta do que a pessoa digitou.

**Erros**

| Situação | Mensagem |
|----------|----------|
| Obrigatório vazio | Preencha este campo. |
| Texto longo | Use até {n} letras. |
| Nome curto | Use pelo menos 2 letras. |
| Não é número | “{texto}” não é um número. Digite só o número. |
| Ambíguo | “{texto}” foi digitado como texto e pode ser {a} ou {b}. Digite o número outra vez. |
| Não é inteiro | Digite um número inteiro. |
| Zero ou negativo onde não pode | Digite um valor maior que zero. |
| Fora do limite | Digite um valor de {min} a {max}. |
| Unidade da linha | “{texto}” não é uma unidade aceita. Use kg, g, L, ml ou un. |
| Unidade da produção | Use kg, L ou un. |
| Unidade não combina | {insumo} é medido em {unidade} no Estoque. Use {opções}. |
| Nome repetido | “{nome}” se repete na linha {n} de {aba}. Cada ficha precisa de um nome só dela. |
| Nome de ficha do outro tipo | Já existe um prato com este nome. · Já existe uma produção com este nome. |
| Produção com nome de insumo | Já existe um insumo com este nome no Estoque. |
| Insumo que falta | “{nome}” não está no Estoque nem nas produções deste arquivo. |
| Insumo inativo | “{nome}” está inativo. Reative no Estoque ou use outro insumo. |
| Produção cadastrada e inativa | “{nome}” está inativa. Reative a ficha dela ou use outro insumo. |
| Prato como ingrediente | “{nome}” é um prato e não pode entrar em outra ficha. |
| Usa ela mesma | A ficha não pode usar ela mesma. |
| Líquida maior | A quantidade líquida não pode ser maior que a bruta. |
| Líquida e fator | Bruta de {b} com líquida de {l} dá fator {f}, mas a planilha tem {g}. Deixe só um dos dois. |
| Divisão zerada | Dividida por {n}, a quantidade fica zerada. |
| Sem ingredientes | Lance ao menos 1 ingrediente na aba Ingredientes. |
| Muitos ingredientes | A ficha aceita até 50 insumos. |
| Sem conservação | Lance ao menos 1 modo na aba Conservação. |
| Modo que não existe | “{nome}” não é um modo de conservação da sua empresa. Escolha um da lista. |
| Modo inativo | “{nome}” está inativo. Escolha outro modo ou reative este. |
| Modo repetido | Este modo já está na linha {n}. |
| Prazo sem unidade, ou o contrário | Preencha o prazo e a unidade juntos, ou deixe os dois vazios. |
| Prazo acima do teto | {modo} aceita até {teto}. A planilha tem {prazo}. |
| Máximo e mínimo | O estoque máximo deve ser maior que o mínimo. |
| Passo sem texto | Escreva o passo ou apague a linha. |
| Muitos passos | A ficha aceita até 50 passos. |
| Ciclo de dois | {A} usa {B}, que usa {A}. Tire um dos dois para fechar a conta. |
| Ciclo maior | {A} usa {B}, que usa {C}, que usa {A}. Tire um deles para fechar a conta. |
| Profundidade | A composição passa do limite de 5 níveis de produções. |

**Categoria** (campo "Categoria"; `{grupo}` é Pratos ou Produção):

| Situação | Admin | Estoquista |
|----------|-------|------------|
| Não existe, com sugestão | “{x}” não existe no grupo {grupo}. Use “{s}” ou cadastre a categoria. | “{x}” não existe no grupo {grupo}. Use “{s}” ou peça a um administrador para cadastrar a categoria. |
| Não existe, sem sugestão | “{x}” não existe no grupo {grupo}. Cadastre a categoria em Categorias de Ficha. | “{x}” não existe no grupo {grupo}. Peça a um administrador para cadastrar a categoria. |
| Existe fora do grupo | “{x}” não está no grupo {grupo}. Escolha outra ou vincule a categoria em Categorias de Ficha. | “{x}” não está no grupo {grupo}. Escolha outra ou peça a um administrador para vincular a categoria. |
| Inativa | “{x}” está inativa. Reative em Categorias de Ficha ou escolha outra. | “{x}” está inativa. Peça a um administrador para reativar ou escolha outra. |

A sugestão é a primeira categoria ativa do grupo, por nome, com uma palavra de 4 letras ou mais em comum pela `singular_key`. Nunca é aplicada sozinha.

**Avisos**

| Situação | Mensagem |
|----------|----------|
| Markup vazio | Markup: está vazio. Vale o padrão do sistema, 2,80. |
| Prazo vazio | Prazo vazio. Vale o padrão de {modo}, {prazo}. |
| Insumo sem custo | {insumo} não tem custo no Estoque. O custo {do prato/da produção} fica incompleto. |
| Produção cadastrada com custo incompleto | {produção} está com o custo incompleto. O custo {do prato/da produção} também fica. |
| Repetido, duas linhas | {insumo} aparece duas vezes. As quantidades foram somadas: {total}. |
| Repetido, mais linhas | {insumo} aparece {n} vezes. As quantidades foram somadas: {total}. |

**`unassigned`** (D4): "“{nome}” não está nas abas Produções nem Pratos. Esta linha não entra em nenhuma ficha." Sem nome: "Escolha a ficha desta linha." Em Conservação: "“{nome}” não está na aba Produções. Esta linha não entra em nenhuma ficha."

Quantidades com `format_quantity`; prazos com `describe_shelf_life`.

### 6.11. Plano e impressão digital

`build_plan` devolve as linhas da resposta e, para cada ficha que pode entrar, o corpo pronto para gravar, com cada ingrediente apontando para um insumo ou para o id de uma produção do arquivo. A Tech-spec 27 consome esse plano.

`file_hash` = SHA-256 do arquivo mais o JSON ordenado dos corpos de **todas** as fichas que podem entrar. Muda quando o arquivo, um cadastro usado, um fator ou um prazo padrão muda. Custo não entra.

Os corpos dos pratos passam por `CreateFinalDishRequest`; os das produções, por `ImportSubRecipeRequest`, que nasce nesta spec (o formato está na [Tech-spec 27](./SPEC-27-IMPORT-CONFIRM-TECH-SPEC.md) §5). Ingrediente do arquivo ainda não tem insumo: a validação usa um UUID provisório no lugar. Uma recusa do Pydantic aqui é falha do planejador: a ficha fica em erro com "Confira os dados desta ficha." e o log `recipes_import_plan_rejected` registra só os campos e os tipos de erro.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Produção com o nome de uma **produção** já cadastrada é ignorada; com o nome de insumo ou de prato, é erro | Concilia as decisões 5 e 10. O frame 06 manda corrigir e reenviar o mesmo arquivo, "as já cadastradas são ignoradas": sem isso, os pratos que faltaram ficariam bloqueados pela produção que entrou na primeira vez |
| D2 | A divisão passa de kg para g (e de L para ml) quando 3 casas não bastam | Com 3 casas em kg, um tempero de 5 g para 8 pratos seria gravado como 1 g |
| D3 | Prazos no formato do sistema ("3 dias"), não em horas como no frame ("72 horas") | `describe_shelf_life` já é usado na ficha e na etiqueta |
| D4 | Linha que não pertence a nenhuma ficha é listada à parte e **não bloqueia** | Um nome digitado errado em Ingredientes tiraria o insumo da ficha sem ninguém ver. Não dá para saber qual ficha bloquear |
| D5 | O aviso de custo não sobe da produção do arquivo para o prato | A produção já mostra o aviso; repetir em cada prato esconderia os outros |
| D6 | Abas procuradas pelo nome; colunas, pela chave | "Não renomeie as abas" está na aba Comece aqui |
| D7 | Erros próprios e bloqueio em campos separados | O frame 04 mostra os dois de formas diferentes |

## 8. Ajustes em outras specs

Notas de revisão, sem mudar o texto antigo:

- [Tech-spec 17 (importação)](./SPEC-17-IMPORT-TECH-SPEC.md): formato em blocos, CSV e associação de colunas substituídos por esta série.
- [Tech-spec 20](./SPEC-20-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md): §6.7 (importação) substituída.

## 9. Critérios de aceite

- [x] A prévia devolve todos os erros de cada ficha de uma vez, com aba, linha e campo.
- [x] Os valores devolvidos são os que a Tech-spec 27 grava.
- [x] A prévia não grava nada e faz o mesmo número de consultas com 10 e com 200 fichas, no máximo 30.
- [x] Com 200 fichas de 10 ingredientes e 1.000 insumos cadastrados, a prévia responde em até 5 s nesta máquina. O tempo medido vai para o acordo §6.
- [x] Modelo em blocos, CSV e planilha qualquer são recusados com o código certo.
- [x] Nenhuma mensagem em inglês ou com nome técnico de campo.
- [x] Nenhum dado de outra empresa muda a prévia.
- [x] Suíte completa do backend verde.

## 10. Casos de teste

**`tests/core/test_tabular_workbook.py`**

1. Linhas com o número real, pulando as vazias.
2. Aba pedida que não existe fica fora; aba não pedida não é lida nem contada.
3. 5.001 linhas preenchidas na soma das abas: `import_too_many_rows`.
4. ZIP inválido, PDF e arquivo que descompacta acima de 50 MB: o erro certo.
5. Fórmula sem resultado salvo vem vazia.

**`test_recipe_import_values.py`**

6. Cada forma da tabela de números, em célula de texto.
7. `1.500` é ambíguo; `0.500` e `1500.5` não; a mensagem traz 1500 e 1,5.
8. Célula numérica `0.1 + 0.2` vale 0,300.
9. Arredondamento: 10,005 → 10,01; 0,0004 → recusado como zero.
10. Variações de unidade; `cx` recusada.
11. `singular_key`: Massas/Massa, Prato Principal/Pratos Principais, Porções/Porção.
12. `split_line`: 1,2 kg por 8 fica 0,150 kg; 0,05 kg por 8 vira 6,25 g; 1 un por 3 vira 0,333.
13. `split_line`: líquida nunca passa da bruta depois de arredondar; `count` 1 não troca a unidade.

**`test_recipe_import_preview.py`**

14. Arquivo com 1 produção e 1 prato que a usa: as duas prontas, `uses` com o id, `from_file` na linha.
15. Prato que rende 8: linhas, mão de obra e gastos divididos; preço igual; valores da planilha preservados.
16. Colunas em outra ordem e com título trocado: mesma leitura.
17. Chave obrigatória apagada, versão 2, aba faltando, modelo em blocos: `IMPORT_TEMPLATE_INVALID`.
18. CSV; arquivo acima de 5 MB; sem arquivo; campo extra no formulário: o código certo.
19. 201 fichas: `IMPORT_TOO_MANY_RECIPES`, "Divida em dois arquivos."; 200 passam.
20. Modelo vazio: `IMPORT_EMPTY`.
21. Ficha com cinco problemas devolve os cinco erros.
22. Obrigatórios vazios em cada aba.
23. Insumo que falta em duas fichas: um item em `missing_items`, com as duas fichas e as linhas.
24. Insumo inativo: erro e fora de `missing_items`.
25. Prato usado como ingrediente: erro próprio.
26. Líquida, fator, nenhum dos dois e os dois de acordo: a líquida certa em cada caso.
27. Bruta 500 g, líquida 435 g e fator 1,30: o texto do frame 04.
28. Fator 0,90: recusado.
29. Insumo repetido em g e kg: soma na base, aviso com as duas linhas.
30. Unidade incompatível.
31. Categoria em singular e em plural; duas candidatas com a mesma chave não casam.
32. "Molhos" em Produção com "Bases, Molhos & Caldos" ativa: erro com sugestão, sem troca automática.
33. Categoria inativa, de outro grupo e inexistente, como admin e como estoquista.
34. Conservação: prazo vazio com aviso; só a unidade; acima do teto; modo repetido, inativo e inexistente.
35. A primeira linha de Conservação é a primeira da lista.
36. Mínimo e máximo vazios, só um, e máximo menor que o mínimo.
37. Prato já cadastrado: `existing`, com id; ficha inativa também, com `is_active` falso.
38. Produção já cadastrada: `existing`, e o prato que a usa fica pronto com o insumo dela.
39. Produção com nome de insumo comum: erro. Produção com nome de prato e prato com nome de produção: erro.
40. Nome repetido entre abas, com diferença só de acento: as duas em erro.
41. Produção em erro bloqueia o prato: `blocked_by` com a linha e o número de erros.
42. Bloqueio em cadeia: C usa B, que usa A com erro; B tem `error_count` 0 em C.
43. Ciclo de duas e de três produções: caminho e linhas; ficha que usa ela mesma.
44. Cinco níveis passam; seis não; a conta inclui níveis já cadastrados.
45. Insumo sem custo e produção cadastrada com custo incompleto: aviso, ficha entra.
46. Linha de Ingredientes com ficha desconhecida: em `unassigned`, nenhuma ficha bloqueada.
47. Dados da empresa B (insumo, categoria, modo e ficha de mesmo nome) não mudam a prévia da empresa A.
48. Cozinheiro: `403`. Duas prévias iguais têm o mesmo `file_hash`; mudar o fator de um insumo usado muda o `file_hash`.
49. Número de consultas igual com 10 e com 200 fichas.
