# Sales 02 — Importação do arquivo do caixa (CSV e `.xlsx`)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-19) |
| Camada       | Backend (FastAPI) |
| Dependências | Sales 01 |
| Bloqueia     | Sales 03 |
| Referência   | [Acordo](../../../docs/sales/ACORDO.md) decisões 9, 18 a 21 e 23, fatos F11 e F12 e achados A1 a A7; [ADR-002](../../../docs/sales/adr/ADR-002-IMPORTACAO-DE-ARQUIVO-NO-SERVIDOR.md); [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3.7; amostras em [`anexos/`](../../../docs/sales/anexos/) |

> **Revisão 1 (2026-11-19) — implementação:** (1) **Teste descartável (§6.1)**, num ambiente virtual no scratchpad, fora do projeto, com `openpyxl` 3.1.5: (a) a amostra `.xlsx` em `read_only=True, data_only=True` dá 170 linhas (cabeçalho + 169), códigos como texto (`001577`) e **0 células diferentes** do CSV; (b) números como `float`, lidos por `Decimal(repr(valor))`; (c) o tamanho descompactado sai de `ZipFile.infolist()` antes de abrir (70.933 bytes na amostra); (d) um arquivo gerado por `Workbook()` e salvo é lido; (e) **sem `defusedxml`** (nem `lxml`), o expat 2.8.1 do Python recusa a "billion laughs" (`limit on input amplification factor`) e não resolve entidade externa (`undefined entity`): a leitura cai em `IMPORT_FILE_UNSUPPORTED`, sem dependência nova. Só então `uv add openpyxl` (traz `et-xmlfile` 2.0.0). (2) Formulário: campo enviado vazio para código, nome ou quantidade também responde `IMPORT_COLUMNS_NOT_FOUND` com o `field` do campo; campos não enviados vêm do perfil ou da detecção (caso 21). (3) `SalePosting.code` virou propriedade do model (`format_code`), usada aqui e nas specs seguintes. (4) Os testes foram escritos antes do código, mas o código foi escrito inteiro antes da primeira rodada (sem ciclo vermelho por caso); o critério "sem ler o corpo por inteiro" ganhou um teste próprio do `_bounded`, provado falhando com o teto desligado. (5) Fora da lista: `database/model.py` (propriedade `code`). `IMPORT_FILE_NAME_MAX_LENGTH` reaproveita o `FILE_NAME_MAX_LENGTH` da Sales 01.

---

## 1. Objetivo

`POST /api/v1/sales/imports`: recebe o relatório de vendas do caixa (CSV ou `.xlsx`), **lê no servidor, sem guardar o arquivo**, e devolve as linhas já normalizadas, o hash, o nome, a hora do envio e os avisos (ADR-002). É a primeira rota multipart do projeto.

1. Formatos e limites: CSV e `.xlsx` de até 5 MB e 5.000 linhas; PDF, `.xls` e o resto são recusados com orientação.
2. Colunas pelo cabeçalho (código, nome, quantidade; valor e total opcionais), com o perfil escolhido guardado por empresa.
3. Código do produto normalizado (chave do vínculo da Sales 03); código repetido recusa o arquivo.
4. Mesmo arquivo: bloqueado se já foi lançado e não estornado; aviso se foi lançado e estornado (decisão 23).

## 2. Escopo

**Dentro do escopo**
- Rota, leitura de CSV e `.xlsx`, detecção de colunas, perfil, normalização do código, hash, erros e a dependência `openpyxl`.

**Fora do escopo**
- Vínculos, sugestões e cobertura: Sales 03. Período: Sales 04. Confirmação (que repete a checagem do hash): Sales 06.
- A tela: Sales 11.
- `.xls`, PDF, relatório agrupado por categoria (só há a amostra por produto; acordo §6.3).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/pyproject.toml` | alterar | Dependência `openpyxl` (§6.1) |
| `backend/uv.lock` | alterar | Resultado do `uv add openpyxl` |
| `backend/src/modules/sales/constants.py` | alterar | Limites e sinônimos de coluna (§6.2) |
| `backend/src/modules/sales/errors.py` | alterar | Erros da importação (§6.3) |
| `backend/src/modules/sales/schemas/imports.py` | criar | Corpo de saída (§5) |
| `backend/src/modules/sales/services/codes.py` | criar | `normalize_product_code` (§6.4) |
| `backend/src/modules/sales/services/readers.py` | criar | Leitura de CSV e `.xlsx` em linhas brutas (§6.5) |
| `backend/src/modules/sales/services/importing.py` | criar | `import_file`: validação, colunas, linhas, perfil, hash (§6.6) |
| `backend/src/modules/sales/database/repository.py` | alterar | Perfil de colunas e lançamentos por hash (§6.7) |
| `backend/src/modules/sales/router.py` | alterar | `POST /imports` (§6.8) |
| `backend/tests/modules/sales/test_sales_import_reading.py` | criar | Casos 01 a 17 |
| `backend/tests/modules/sales/test_sales_import_api.py` | criar | Casos 18 a 33 |

Conferido no código (2026-11-18):
- `python-multipart` está no `uv.lock` (linha 917, via `fastapi[standard]`); `openpyxl` **não** está (`uv run python -c "import openpyxl"` → `ModuleNotFoundError`). Nada foi instalado nesta spec.
- O backend não limita o tamanho do corpo e todo corpo é JSON (`api-contract` §3; ADR-002 §1). FastAPI **lê o formulário inteiro antes** de chamar o endpoint quando a rota declara `UploadFile`/`File`.
- **Teste descartável (2026-11-18, `starlette` 1.6.0):** `await request.form(max_part_size=...)` **não** limita o arquivo (só campos de texto): 5000 bytes passaram com o teto de 1024. O que funciona: a rota recebe só `request: Request` e lê o corpo com `MultiPartParser(request.headers, bounded(request.stream()), max_files=1, max_fields=8).parse()`, onde `bounded` levanta o erro do módulo quando a soma dos blocos passa do teto. Confirmado: corpo com 5000 bytes e teto 1500 recusado, tanto com `Content-Length` quanto em `Transfer-Encoding: chunked`; corpo que não é multipart levanta `MultiPartException` ("Missing boundary in multipart."), que a rota traduz em `IMPORT_FILE_UNSUPPORTED`.
- **Amostra** (`anexos/amostra-curva-abc-2026-11-17.csv` e `.xlsx`, lidas em 2026-11-18): 169 linhas de dados, cabeçalho `codigo,nome,valor,quantidade,total,ordem,percentual,classe,acumuladoTotal,acumuladoPercentual`, ponto decimal, UTF-8; 25 códigos com zero à esquerda, 1 com letra (`394O`); 17 linhas sem `valor`, 15 também sem `total`; 5 com `valor` 0.01; 3 nomes entre parênteses; 17 nomes "1/2 ..."; soma das quantidades **499**. O `.xlsx` tem uma aba ("Curva ABC de Vendas_17-11-2026"), cabeçalho na linha 1, textos como `t="str"` (códigos como texto) e números como `<v>` simples.
- `api-contract` não define upload; esta spec **propõe** a seção (§8).

## 4. Contrato da API

`POST /api/v1/sales/imports`, `Content-Type: multipart/form-data`, só admin (`AdminContext` do router), `Cache-Control: no-store`.

| Campo do formulário | Obrigatório | O quê |
|---------------------|-------------|-------|
| `file` | sim | O arquivo (`.csv` ou `.xlsx`) |
| `code_column`, `name_column`, `quantity_column` | não | Nome exato do cabeçalho a usar; sem eles vale o perfil guardado ou a detecção |
| `price_column`, `total_column` | não | Idem; vazio = coluna ausente |

`200` com `SuccessResponse[ImportOut]` (§5). Erros:

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `IMPORT_FILE_UNSUPPORTED` | 422 | Extensão fora de `.csv`/`.xlsx`; conteúdo que não bate (PDF, `.xls`, `.xlsx` corrompido ou que não abre); corpo que não é multipart ou sem `file` | "Use um arquivo CSV ou Excel (.xlsx) do relatório de vendas do caixa." |
| `IMPORT_FILE_TOO_LARGE` | 422 | Corpo acima de 5 MB (lido com teto) ou `.xlsx` que descompacta acima de 50 MB | "O arquivo passa de 5 MB. Gere o relatório de um período menor." |
| `IMPORT_TOO_MANY_ROWS` | 422 | Mais de 5.000 linhas de dados | "O arquivo tem mais de 5.000 linhas. Gere o relatório de um período menor." |
| `IMPORT_COLUMNS_NOT_FOUND` | 422 | Faltam código, nome ou quantidade; ou um nome de coluna do formulário não existe no arquivo (`field` = o campo do formulário) | "Não encontramos as colunas de código e quantidade. Gere o relatório agrupado por Produto/Serviço." |
| `IMPORT_DUPLICATED_CODES` | 422 | Código repetido depois de normalizar | "O relatório repete códigos de produto. Gere o relatório agrupado por Produto/Serviço." |
| `IMPORT_EMPTY` | 422 | Nenhuma linha válida | "O arquivo não tem nenhuma venda para lançar." |
| `FILE_ALREADY_POSTED` | 409 | Já existe lançamento **confirmado e não estornado** com o mesmo hash | "Este arquivo já foi lançado em 15/11/2026 (VD-2026-004)." |

`IMPORT_DUPLICATED_CODES` e `IMPORT_COLUMNS_NOT_FOUND` trazem `details` (`ErrorDetail`): os primeiros 10 códigos repetidos, ou os cabeçalhos lidos (`field: "headers"`). `FILE_ALREADY_POSTED` traz o `posting_id` em `details[0].field` e o código do lançamento na mensagem.

## 5. Schemas

```python
class ImportedFileOut(BaseModel):
    name: str  # as sent, up to 200 characters
    size: int  # bytes
    sha256: str  # 64 lowercase hex characters
    uploaded_at: datetime  # UTC, set by the server
    format: Literal["csv", "xlsx"]


class ImportColumnsOut(BaseModel):
    headers: list[str]  # the header row, as read
    code: str  # header chosen for each field
    name: str
    quantity: str
    price: str | None
    total: str | None
    source: Literal["profile", "detected", "form"]  # the screen asks to confirm unless "profile"


class ImportRowOut(BaseModel):
    line: int  # row of the file, 1 = header, so the first product is 2
    code: str  # as the file has it ("001577")
    key: str  # normalized, the link key ("1577"), decision 20
    name: str
    quantity: Decimal  # > 0, 3 places
    unit_price: Decimal | None  # 2 places
    total: Decimal | None  # 2 places
    revenue: Decimal | None  # total, or unit_price x quantity; None when the file has neither


class SkippedRowOut(BaseModel):
    line: int
    code: str
    name: str
    reason: Literal["INVALID_QUANTITY", "MISSING_CODE", "MISSING_NAME"]


class PostingNoticeOut(BaseModel):
    posting_id: uuid.UUID
    code: str  # "VD-2026-004"
    confirmed_at: datetime
    reversed_at: datetime


class ImportOut(BaseModel):
    file: ImportedFileOut
    columns: ImportColumnsOut
    rows: list[ImportRowOut]  # file order
    skipped: list[SkippedRowOut]
    total_units: Decimal  # sum of the quantities of rows, 3 places
    total_revenue: Decimal | None  # sum of the revenues present; None when no row has one
    reversed_postings: list[PostingNoticeOut]  # the same file was posted and reversed (decision 23)
```

## 6. Especificação técnica

### 6.1. Dependência

**Antes de instalar (passo da própria spec, decisão do acordo §6.1):** teste descartável no scratchpad, num ambiente virtual **fora do projeto** (`uv venv` e `uv pip install openpyxl` ali): abrir a amostra `.xlsx` em `read_only=True, data_only=True` e conferir (a) as 169 linhas e os códigos como texto (`001577`), (b) números como `float` (por exemplo `3180.3199999999997`; a leitura usa `Decimal(repr(value))` e arredonda), (c) o tamanho descompactado lido de `zipfile.ZipFile(...).infolist()` antes de abrir (teto de 50 MB), (d) um arquivo gerado com `Workbook()` e salvo, (e) o comportamento com XML malicioso (entidades) e se `defusedxml` está presente; se (e) falhar, a spec Sales 02 pára e pergunta (nova dependência). Só então `uv add openpyxl` em `backend/` (já autorizado, `AGENT.md` §6.2). Resultado do teste vira nota de revisão desta spec.

### 6.2. `constants.py`

```python
IMPORT_MAX_BYTES = 5 * 1024 * 1024
IMPORT_MAX_ROWS = 5_000
IMPORT_MAX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024  # .xlsx inflated size
IMPORT_MULTIPART_OVERHEAD = 64 * 1024  # boundaries and text fields around the file
IMPORT_FILE_NAME_MAX_LENGTH = 200
IMPORT_ENCODINGS = ("utf-8-sig", "cp1252")  # decision 18; the second is the Windows fallback
COLUMN_SYNONYMS = {  # normalized header (no accent, lowercase, only letters and digits) -> field
    "code": ("codigo", "cod", "codproduto", "codigodoproduto", "sku"),
    "name": ("nome", "descricao", "produto", "nomedoproduto", "item"),
    "quantity": ("quantidade", "qtd", "qtde", "quant", "qtdvendida"),
    "price": ("valor", "valorunitario", "preco", "precounitario", "vlrunit"),
    "total": ("total", "valortotal", "vlrtotal"),
}
```

### 6.3. `errors.py`

Fábricas `import_file_unsupported()`, `import_file_too_large()`, `import_too_many_rows()`, `import_columns_not_found(headers, field=None)`, `import_duplicated_codes(codes)`, `import_empty()` (todas `422` pelo auxiliar `_unprocessable(code, message, field)` do `production/errors.py`, repetido aqui) e `file_already_posted(posting_id, code, confirmed_at)` (`ConflictError`, `409`). Mensagens do §4.

### 6.4. `services/codes.py`

```python
def normalize_product_code(code: str) -> str:
    """The link key (decision 20): no spaces, no leading zeros, uppercase. "001577" -> "1577", "394o" -> "394O", "000" -> "0"."""
    text = "".join(code.split()).upper()
    stripped = text.lstrip("0")
    return stripped or ("0" if text else "")
```

Vazio continua vazio (a linha é descartada como `MISSING_CODE`).

### 6.5. `services/readers.py`

Funções puras, sem banco: `read_rows(data: bytes, extension: str) -> tuple[Literal["csv","xlsx"], list[list[str | float | int | None]]]`, a primeira linha é o cabeçalho.

- **Formato:** `.xlsx` exige o cabeçalho de arquivo `PK\x03\x04`; `.csv` não pode começar com `PK`, `%PDF` nem `\xd0\xcf\x11\xe0` (assinatura do `.xls`). Qualquer outra extensão ou conteúdo que não bate → `import_file_unsupported()`.
- **CSV:** decodifica com `utf-8-sig` e, se falhar, `cp1252` (`UnicodeDecodeError` do segundo → `unsupported`). Separador: o que mais aparece na primeira linha entre `,` e `;`. Usa `csv.reader`. Linhas totalmente vazias são ignoradas.
- **`.xlsx`:** `zipfile.ZipFile(BytesIO(data))`; soma de `file_size` acima de `IMPORT_MAX_UNCOMPRESSED_BYTES` → `too_large`; `BadZipFile` ou erro do `openpyxl` → `unsupported`. `load_workbook(BytesIO(data), read_only=True, data_only=True)`, **primeira aba**, `iter_rows(values_only=True)`; linhas totalmente vazias ignoradas; o laço **pára** ao passar de `IMPORT_MAX_ROWS + 1` linhas de dados (`too_many_rows`), sem confiar em `max_row`. Datas e outros tipos viram `str`. O `wb.close()` sempre roda.
- As duas leituras recusam mais de `IMPORT_MAX_ROWS` linhas de dados (`import_too_many_rows`).

### 6.6. `services/importing.py`

```python
async def import_file(session, ctx: SecurityContext, *, name: str, data: bytes, mapping: ColumnMapping | None) -> ImportOut
```

1. `extension = Path(name).suffix.lower()`; fora de `.csv`/`.xlsx` → `unsupported`. `name` truncado a 200 caracteres.
2. `sha256 = hashlib.sha256(data).hexdigest()`; `uploaded_at = datetime.now(UTC)`.
3. `format, table = readers.read_rows(data, extension)`; sem linhas ou sem dados → `import_empty()`.
4. **Colunas:** normaliza cada cabeçalho (`unicodedata.normalize("NFKD")`, sem acento, minúsculas, só letras e dígitos). Ordem de escolha: (a) `mapping` do formulário (cada nome tem de existir exatamente em `headers`; senão `import_columns_not_found(headers, field=<campo do formulário>)`), `source = "form"`; (b) o perfil guardado da empresa, se **todos** os seus cabeçalhos existem no arquivo, `source = "profile"`; (c) a detecção pelos sinônimos (a primeira coluna que casa com cada campo, sem reutilizar coluna), `source = "detected"`. Sem código, nome ou quantidade → `import_columns_not_found(headers)`.
5. **Linhas** (a partir da linha 2 do arquivo): `code` e `name` em texto sem espaços nas pontas; `code` vazio → `skipped` `MISSING_CODE`; `name` vazio → `MISSING_NAME`. `quantity`: número (texto com ponto ou vírgula decimal, **sem separador de milhar**, ou `int`/`float`/`Decimal` do Excel via `Decimal(repr(valor))`), arredondado a 3 casas (half up); inválido ou ≤ 0 → `INVALID_QUANTITY`. `price` e `total`: mesmo número, 2 casas; inválido ou ausente → `None`. `revenue = total`, ou `price × quantity` (2 casas) quando só há o preço, ou `None`.
6. **Código repetido:** chaves repetidas entre as linhas **aceitas** → `import_duplicated_codes(...)`.
7. Sem nenhuma linha aceita → `import_empty()`.
8. **Mesmo arquivo** (`repository.postings_by_hash`): algum `confirmed` → `file_already_posted(...)` (409); os `reversed` vão em `reversed_postings`.
9. **Perfil:** grava o mapeamento efetivo (`repository.save_column_profile`, upsert por empresa) **depois** de todas as validações e antes de responder; o `commit` é da rota (§6.8). Um arquivo recusado não altera o perfil.
10. Totais: `total_units` (soma de `quantity`, 3 casas) e `total_revenue` (soma das `revenue` presentes, 2 casas, `None` se nenhuma). Log `sales_import_read` com `company_id`, `actor_id`, `format`, linhas lidas, aceitas e ignoradas (sem nomes de produto nem valores).

### 6.7. `database/repository.py`

- `get_column_profile(session, *, company_id) -> SaleColumnProfile | None`.
- `save_column_profile(session, *, company_id, actor_id, mapping)`: `INSERT ... ON CONFLICT (company_id) DO UPDATE`.
- `postings_by_hash(session, *, company_id, file_hash) -> list[SalePosting]`: do mais recente para o mais antigo, índice `ix_sale_postings_company_hash`.

### 6.8. `router.py`

```python
@router.post("/imports", response_model=SuccessResponse[ImportOut], openapi_extra=MULTIPART_OPENAPI)
async def import_sales_file(request: Request, ctx: AdminContext, session: AsyncSession = Depends(get_db)):
```

(O `AdminContext` já vem do router; repete-se o parâmetro para o `ctx`.) Corpo: se `request.headers["content-type"]` não começa com `multipart/form-data` → `unsupported`. Lê com `bounded(request.stream())` (teto `IMPORT_MAX_BYTES + IMPORT_MULTIPART_OVERHEAD`, soma dos blocos; acima → `import_file_too_large()`), passa a `MultiPartParser(request.headers, stream, max_files=1, max_fields=8).parse()` e traduz `MultiPartException` em `unsupported`. Falta `file` ou `len(await file.read()) > IMPORT_MAX_BYTES` → `unsupported` ou `too_large`. Os cinco campos de texto viram `ColumnMapping`. Depois de `import_file`, `await session.commit()`. `MULTIPART_OPENAPI` documenta o corpo no OpenAPI (a rota não declara `File()`).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Corpo lido com `MultiPartParser` próprio e teto por soma de blocos | O teste descartável mostrou que `request.form(max_part_size=)` não limita o arquivo e que `UploadFile` lê tudo antes da rota |
| D2 | O perfil efetivo é guardado a cada importação válida | Decisão 19: a escolha fica por empresa; a primeira vez a tela mostra o que foi detectado (`source != "profile"`) e o admin pode refazer o envio com o mapeamento do formulário |
| D3 | Linha sem quantidade válida vai para `skipped`, não recusa o arquivo | Relatórios reais trazem linhas de ajuste; recusar tudo bloquearia o uso. A tela mostra "N linhas ignoradas" |
| D4 | Preço ou total inválidos viram `None` | Decisão 25: as linhas sem valor são tratadas à parte; o valor só importa para a cobertura |
| D5 | Separador `,` ou `;` pelo cabeçalho | **Estende a decisão 18** (que cita só a vírgula): o CSV do Excel em português usa `;`. Registrar a revisão no acordo |
| D6 | `IMPORT_EMPTY` e o código `MISSING_CODE`/`MISSING_NAME` são novos | Não estão na lista do acordo §4.3; sem eles o arquivo só de linhas inválidas viraria sucesso vazio. Registrar no acordo |
| D7 | Linha duplicada só conta entre as **aceitas** | Uma linha ignorada não deve recusar o arquivo |
| D8 | `FILE_ALREADY_POSTED` já na importação | O admin descobre antes de parear; a confirmação repete a checagem (Sales 06) por causa da corrida |

## 8. Ajustes em outras specs e regras

- **Acordo (`docs/sales/ACORDO.md`):** nota de revisão: decisão 18 (separador `;` aceito, D5), §4.3 (`IMPORT_EMPTY`), decisão 9 (rota multipart lida por parser próprio, D1) e §6.1 (instalação feita).
- `rules/api-contract.md`: **proposta** de seção "Upload de arquivo" (ADR-002 §5): rota multipart só `POST /sales/imports`, teto de 5 MB, formato de erro `422` com os códigos `IMPORT_*`, sem `File()` na assinatura (por D1).
- `rules/backend-architecture.md`: sem mudança.
- **Testes existentes:** nenhum quebra (módulo novo, dependência nova).
- `ADR-002`: nota "Atualizações propostas" cumprida na parte da dependência.

## 9. Critérios de aceite

- [x] O teste descartável do §6.1 foi feito e registrado; `openpyxl` instalado só depois.
- [x] A amostra CSV e a `.xlsx` produzem **as mesmas 169 linhas** e as mesmas colunas detectadas.
- [x] 5 MB e 5.000 linhas respeitados; o corpo maior que o teto é recusado **sem** ser lido por inteiro.
- [x] PDF, `.xls`, `.xlsx` malformado e corpo não multipart → `IMPORT_FILE_UNSUPPORTED`.
- [x] Código repetido, colunas ausentes e arquivo já lançado respondem como o §4; arquivo estornado devolve o aviso.
- [x] O arquivo não é guardado: o app não o grava (só o spool temporário do parser, apagado ao fim da requisição) e o banco recebe, na confirmação, só o hash, o nome e o tamanho.
- [x] Casos da §10 e a suíte completa do backend verdes.

## 10. Casos de teste

Fixtures: `CSV_SAMPLE` e `XLSX_SAMPLE` lidos de `.agent/docs/sales/anexos/` (caminho a partir da raiz do repositório); arquivos pequenos montados em memória (CSV por `str.encode`, `.xlsx` por `openpyxl.Workbook`).

**`test_sales_import_reading.py`** (funções puras)

| # | Caso | Esperado |
|---|------|----------|
| 01 | `readers.read_rows` do CSV da amostra | 170 linhas (cabeçalho + 169), formato `csv` |
| 02 | Mesmo para o `.xlsx` da amostra | 170 linhas; as 169 de dados são **iguais** às do CSV (comparadas como `Decimal` e texto: 0 células diferentes) |
| 03 | CSV em `cp1252` com "Açaí" e CSV UTF-8 com BOM | Os dois leem o nome certo; o BOM não vai para o cabeçalho |
| 04 | Separador `;` com decimal vírgula ("12,5") | Colunas separadas e quantidade 12.500 |
| 05 | Detecção dos cabeçalhos da amostra | `codigo`, `nome`, `quantidade`, `valor`, `total`; `ordem`, `percentual`, `classe`, `acumulado*` ignorados |
| 06 | Cabeçalhos "Código", "Descrição", "Qtd", "Vlr Unit" | Detectados como código, nome, quantidade e valor |
| 07 | `normalize_product_code`: "001577", " 768 ", "394o", "000", "" | "1577", "768", "394O", "0", "" |
| 08 | Números: "6.5", "6,5", 6.5 (float), 3180.3199999999997 (float), "1.234,50", "abc", "" | 6.500; 6.500; 6.500; 3180.320 (3 casas) e 3180.32 (2 casas); inválido; inválido; ausente |
| 09 | Linha com quantidade 0, -1 e "x" | `skipped` `INVALID_QUANTITY` |
| 10 | `revenue` com só `unit_price` 10,00 e quantidade 2,5; com `total` 30,00 e preço 10,00; sem nenhum | 25.00; 30.00; `None` |
| 11 | A amostra: contagem de linhas sem `unit_price`, com preço 0.01 e nomes entre parênteses | 17; 5; 3 (os dados que o §3 registra) |
| 12 | Soma de quantidades da amostra | `total_units` 499.000 |
| 13 | Códigos repetidos depois de normalizar ("001" e "1") | `import_duplicated_codes`; um "ABC" e "abc" também |
| 14 | Mais de 5.000 linhas de dados (CSV e `.xlsx`) | `import_too_many_rows`; o `.xlsx` pára de ler ao passar do limite |
| 15 | `.xlsx` cuja soma de `file_size` passa de 50 MB (zip montado com `zipfile` e um bloco de zeros) | `import_file_too_large` sem abrir no `openpyxl` |
| 16 | Conteúdo: PDF (`%PDF-1.4`), `.xls` (`\xd0\xcf\x11\xe0...`), zip que não é `.xlsx`, `.xlsx` truncado | `import_file_unsupported` nos quatro |
| 17 | Só cabeçalho; arquivo vazio | `import_empty` |

**`test_sales_import_api.py`** (cliente HTTP, empresa A)

| # | Caso | Esperado |
|---|------|----------|
| 18 | `POST /imports` com o CSV da amostra (admin) | `200`; `file.sha256` igual ao de `hashlib`; `file.format` "csv"; 169 linhas; `columns.source` "detected"; `uploaded_at` recente; `Cache-Control: no-store` |
| 19 | O mesmo com o `.xlsx` | `200`; `rows` iguais às do caso 18 (todos os campos, menos `file`); `format` "xlsx" |
| 20 | Segunda importação do mesmo arquivo (sem lançamento) | `columns.source` "profile"; perfil gravado uma única vez |
| 21 | Campos do formulário `quantity_column=percentual` | `columns.source` "form" e a quantidade vem da coluna `percentual`; o perfil é atualizado |
| 22 | `code_column=nao_existe` | `422 IMPORT_COLUMNS_NOT_FOUND`, `field` "code_column"; o perfil não muda |
| 23 | Arquivo sem colunas de código e quantidade (cabeçalho `a,b,c`) | `422 IMPORT_COLUMNS_NOT_FOUND` com os cabeçalhos em `details` |
| 24 | Corpo de 5 MB + 1 byte (e o mesmo em `Transfer-Encoding: chunked`) | `422 IMPORT_FILE_TOO_LARGE` |
| 25 | 5.001 linhas | `422 IMPORT_TOO_MANY_ROWS` |
| 26 | PDF; `.xls`; extensão `.txt`; corpo JSON em vez de multipart; multipart sem `file` | `422 IMPORT_FILE_UNSUPPORTED` nos cinco |
| 27 | CSV com código repetido | `422 IMPORT_DUPLICATED_CODES`, `details` com o código |
| 28 | Arquivo cujo hash já tem um `SalePosting` `confirmed` (`make_posting` com `file_hash`) | `409 FILE_ALREADY_POSTED` com o código `VD-...` na mensagem |
| 29 | Mesmo hash com o lançamento `reversed` | `200` com `reversed_postings` com o código, `confirmed_at` e `reversed_at` |
| 30 | Estoquista e cozinheiro | `403 FORBIDDEN_ROLE`; sem token: `401` |
| 31 | Lançamento com o mesmo hash na **empresa B** | Não bloqueia a empresa A (`200`) |
| 32 | Perfil da empresa A | A empresa B não o vê: a importação dela volta `source` "detected" |
| 33 | Arquivo recusado (caso 27) depois de um perfil novo | O perfil continua o anterior |
