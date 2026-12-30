# Tech-spec 25 — Modelo de planilha da importação, com as listas da empresa (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30) |
| Camada       | Backend (FastAPI) |
| Dependências | [Inventory 68](../../inventory/completed/SPEC-68-RECIPE-IMPORT-CONTRACT-INVENTORY.md) |
| Bloqueia     | [Tech-spec 26](./SPEC-26-IMPORT-PREVIEW-TECH-SPEC.md) |
| Referência   | [Acordo da importação](../../../docs/tech-spec/ACORDO-IMPORTACAO.md) decisões 1, 2, 3, 15, 22, 27, 33 e 39; [modelo aprovado](../../../docs/tech-spec/MODELO-PLANILHA-IMPORTACAO.md), versão 1 |

> **Revisão 1 (2026-12-30) — conclusão:** a abertura no Excel ficou **não verificada** (sem Excel nesta máquina), como o §9 prevê: o arquivo gerado foi enviado ao usuário e a resposta é esperada antes do merge. No LibreOffice, sem erro de fórmula, vazio e com uma ficha de cada tipo. Com 2.000 insumos, 0,8 s. Textos, chaves, larguras, limites e fórmulas conferidos por script contra o modelo aprovado. Caracteres de controle em nomes da empresa são tirados do arquivo, porque o `openpyxl` recusa a célula e o download falharia.

> **Revisão 2 (2026-12-30) — [verificação da importação](../../../docs/tech-spec/VERIFICACAO-IMPORTACAO.md), aprovada pelo usuário:** (1) a coluna Conferência de Ingredientes só diz "A ficha não pode usar ela mesma" quando o nome é de uma produção: prato com o nome do insumo que usa é aceito, como na prévia (achado 4). (2) As quantidades passam do formato `0.###` para "Geral", porque o Excel mostraria 8 como "8," (achado 15; revisa a tabela do §6).

> **Revisão 3 (2026-12-30) — nomes da [ADR-005](../../../docs/inventory/adr/ADR-005-NOMENCLATURA-PREPARO.md) do `inventory`, decididos pelo usuário ([acordo](../../../docs/tech-spec/ACORDO-IMPORTACAO.md) decisões 40 a 42):** `TEMPLATE_VERSION = 2`. Abas "Preparos" e "Insumos", "Preço de venda (R$)", "Recipiente de serviço", "Categorias de Preparos", e as dicas e instruções com os mesmos nomes. Chaves, limites e aparência não mudam. O texto do modelo está em [MODELO-PLANILHA-IMPORTACAO](../../../docs/tech-spec/MODELO-PLANILHA-IMPORTACAO.md).

---

## 1. Objetivo

`GET /recipes/import/template` passa a gerar o Excel aprovado, vazio e com os insumos, as categorias e os modos de conservação **ativos** da empresa.

## 2. Escopo

**Dentro do escopo**
- Definição única das abas e colunas, usada para gerar (esta spec) e para ler (Tech-spec 26).
- Gerador do arquivo e a rota.

**Fora do escopo**
- Leitura do arquivo (Tech-spec 26). Até ela, a prévia antiga recusa o modelo novo: as duas specs vão no mesmo PR.
- Custos, saldos e linhas de exemplo no arquivo (decisões 3 e 39).

## 3. Arquivos afetados

Caminhos em `backend/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/recipes/services/import_layout.py` | criar | Abas, colunas, chaves, títulos, dicas e limites (§6.1) |
| `src/modules/recipes/services/import_template.py` | criar | `load_lists` e `build_template` (§6.2 a 6.4) |
| `src/modules/recipes/routers/recipes.py` | alterar | A rota do modelo (§4) |
| `src/modules/recipes/README.md` | alterar | Linha de `services/` cita os dois arquivos |
| `tests/modules/recipes/test_recipe_import_template.py` | criar | §10 |

`services/imports.py` fica como está. A função `template()` dele só continua para os testes antigos e sai na Tech-spec 26.

## 4. Contrato da API

`GET /api/v1/recipes/recipes/import/template`, admin e estoquista (`RecipeWriterContext`).

- `200`, `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`.
- `Content-Disposition: attachment; filename="modelo-fichas-tecnicas.xlsx"`.
- Cozinheiro: `403`, como hoje.

## 5. Schemas

Nenhum schema HTTP.

## 6. Especificação técnica

A fonte da estrutura e dos textos é o [modelo aprovado](../../../docs/tech-spec/MODELO-PLANILHA-IMPORTACAO.md): copie de lá as chaves, os títulos, as dicas, as validações, as larguras, as cores, as fórmulas e a aba "Comece aqui". Esta seção só fecha o que ele deixa em aberto.

### 6.1. `import_layout.py`

Dados puros, sem `openpyxl` e sem banco:

```python
TEMPLATE_ID = "ristoapp-recipes"
TEMPLATE_VERSION = 1
KEY_ROW = 3
HEADER_ROW = 4
FIRST_ROW = 5
META_SHEET = "_ristoapp"


@dataclass(frozen=True, slots=True)
class Column:
    key: str  # "lines.gross"; "lines.auto_7" for a calculated one
    title: str  # as shown, without the " *"
    kind: Literal["required", "optional", "auto"]
    width: int
    hint: str = ""
    # Limits of the approved model, for the Excel validation and for the preview (Tech-spec 26 §6.3)
    minimum: Decimal | None = None
    maximum: Decimal | None = None
    places: int | None = None  # 0 = whole number; None = text
    max_length: int | None = None
    options: str | None = None  # defined name or literal list
    options_warn_only: bool = False


@dataclass(frozen=True, slots=True)
class Sheet:
    title: str
    intro: str
    columns: tuple[Column, ...]
    last_row: int


SHEETS: tuple[Sheet, ...]  # Produções, Pratos, Ingredientes, Conservação, Modo de preparo
```

O `title` é o nome do campo que a prévia cita nos erros (decisão 32).

### 6.2. Listas da empresa

```python
@dataclass(frozen=True, slots=True)
class TemplateLists:
    items: list[tuple[str, str]]  # (name, unit label)
    dish_categories: list[str]
    production_categories: list[str]
    modes: list[tuple[str, str, str, str]]  # (name, temperature, default period, ceiling)


async def load_lists(session: AsyncSession, ctx: SecurityContext) -> TemplateLists: ...


def build_template(lists: TemplateLists) -> bytes: ...
```

- **Insumos:** `get_item_catalog`, só ativos, comuns e produzidos.
- **Categorias:** `repository.list_active_categories` com o grupo `dish` e com o grupo `production`.
- **Modos:** `get_conservation_mode_catalog`, só ativos. Prazos com `describe_shelf_life`; sem teto, `Sem limite`.
- **Unidades:** `kg`, `g`, `L`, `ml`, `un`, nesta ordem.

A rota lê as listas e depois chama `await asyncio.to_thread(build_template, lists)`: montar o arquivo é CPU e não pode parar as outras requisições.

### 6.3. Texto vindo da empresa nunca vira fórmula

O `openpyxl` grava como fórmula todo texto que começa com `=`, e como erro textos como `#N/A`. Um insumo com esse nome executaria no Excel de quem baixou. Todo valor da empresa passa por:

```python
def write_text(cell: Cell, value: str) -> None:
    """Company data is always text: a name such as "=1+1" must never run as a formula."""
    cell.value = value
    cell.data_type = "s"
```

Conferido em 2026-12-30 com o `openpyxl` 3.1.5: o valor volta como texto, com `data_type` `s`.

### 6.4. O que o modelo deixa em aberto

| Ponto | Regra |
|-------|-------|
| Fim dos intervalos | Última linha de cada lista em `Listas`, no mínimo a linha 5. Nenhum intervalo do exemplo (`$A$18`, `$F$7`) é copiado |
| `Listas!K` | 400 linhas (5 a 404), compactadas para a lista não ter buraco no fim da aba Produções |
| `Listas!L` | Uma linha por insumo e mais 200 para as produções do arquivo |
| Colunas `K` e `L` | Ocultas, com os cabeçalhos "Fichas (auxiliar)" e "Insumos e produções (auxiliar)" |
| Larguras de `Listas` | A 32, B 12, C e D 25, E 11, F 24, G a I 16 |
| Dica da célula | Mensagem de entrada da validação, com o título da coluna |
| Erro da validação | Título "Confira este campo" e a dica como texto. `stop` em geral; `warning` onde o modelo diz "só avisa" |
| Formato dos números | Quantidades `0.###`, dinheiro e markup `#,##0.00`, inteiros `0` |
| Proteção | "Comece aqui" e "Listas" protegidas, sem senha |
| Recálculo | `workbook.calculation.fullCalcOnLoad = True`: o arquivo sai sem valores calculados |

Fórmula de `K{r}`:

```text
=IF(ROW()-4<=COUNTIF('Produções'!$A$5:$A$204,"?*"),INDEX('Produções'!$A$5:$A$204,ROW()-4)&"",IF(ROW()-4<=COUNTIF('Produções'!$A$5:$A$204,"?*")+COUNTIF('Pratos'!$A$5:$A$204,"?*"),INDEX('Pratos'!$A$5:$A$204,ROW()-4-COUNTIF('Produções'!$A$5:$A$204,"?*"))&"",""))
```

`L{r}` com `n` insumos: `=A{r}` nas `n` primeiras linhas; nas 200 seguintes:

```text
=IF(ROW()-4-n<=COUNTIF('Produções'!$A$5:$A$204,"?*"),INDEX('Produções'!$A$5:$A$204,ROW()-4-n)&"","")
```

As fórmulas de cada aba são gravadas em todas as linhas de dados. Fórmulas em inglês e com vírgula, como o formato do arquivo exige; o Excel em português traduz ao abrir.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Uma definição só para gerar e ler | Título, chave e limite não podem divergir entre o arquivo e a prévia |
| D2 | Arquivo gerado a cada download, sem cache | As listas mudam a qualquer cadastro; gerar 2.000 linhas com fórmulas levou 0,16 s em 2026-12-30 |
| D3 | Lista vazia não impede o download | A empresa nova baixa o modelo e vê o que falta cadastrar |
| D4 | Nome do arquivo no plural, `modelo-fichas-tecnicas.xlsx` | Distingue do modelo antigo, que era `modelo-ficha-tecnica.xlsx` |

## 8. Ajustes em outras specs

[Tech-spec 17 (importação)](./SPEC-17-IMPORT-TECH-SPEC.md) e [Tech-spec 20](./SPEC-20-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md) ganham a nota de revisão na Tech-spec 26, quando a leitura antiga sai.

## 9. Critérios de aceite

- [x] O arquivo tem as oito abas na ordem do modelo, com chaves, títulos, cores, larguras, painéis e proteção conferidos por teste.
- [x] As listas trazem só os registros ativos da empresa, sem custo e sem saldo.
- [x] Nenhum dado da empresa vira fórmula.
- [x] As abas de preenchimento saem sem linha de exemplo.
- [x] Com 2.000 insumos, o arquivo é gerado em até 3 s nesta máquina.
- [x] Recalculado no LibreOffice, nenhuma fórmula dá erro, com a planilha vazia e com uma ficha de cada tipo.
- [x] **Verificação do usuário (aprovada em 2026-12-30):** o arquivo gerado abre no Excel sem aviso de reparo, com listas, dicas e coluna Conferência funcionando (acordo §6). Sem Excel na máquina, registrar como "não verificado" e pedir ao usuário antes do merge.
- [x] Suíte completa do backend verde.

## 10. Casos de teste

**`test_recipe_import_template.py`**

1. Admin e estoquista baixam (`200`, tipo e nome do arquivo); cozinheiro recebe `403`; sem login, `401`.
2. Ordem das abas; `_ristoapp` em `veryHidden` com os quatro pares.
3. Em cada aba, linha 3 oculta com as chaves e linha 4 com os títulos de `import_layout`.
4. `Listas` traz insumos comuns e produzidos ativos, com a unidade (`l` vira `L`); inativo não entra.
5. Categorias de cada grupo na sua coluna; categoria inativa ou sem grupo não entra.
6. Modos com temperatura, prazo padrão e teto; modo sem teto mostra `Sem limite`.
7. Dado da empresa B não aparece no arquivo da empresa A.
8. Insumo chamado `=1+1` e outro `#N/A` voltam como texto (`data_type` `s`).
9. Empresa sem nenhum cadastro: o arquivo abre e todo intervalo tem ao menos uma linha.
10. Com 30 insumos, fórmulas e nomes definidos terminam na linha 34 de `Listas`.
11. Validações: obrigatórias com `stop`; ficha, insumo e produção com `warning`.
12. Nenhuma célula de dado preenchida nas colunas que não são `auto`.
