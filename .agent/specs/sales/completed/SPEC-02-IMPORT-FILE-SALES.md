# Sales 02 — Importação do arquivo do caixa (CSV e `.xlsx`)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-19) |
| Camada       | Backend (FastAPI) |
| Dependências | Sales 01 |
| Bloqueia     | Sales 03 |
| Referência   | [Acordo](../../../docs/sales/ACORDO.md) decisões 9, 18 a 21 e 23, fatos F11 e F12 e achados A1 a A7; [ADR-002](../../../docs/sales/adr/ADR-002-IMPORTACAO-DE-ARQUIVO-NO-SERVIDOR.md); [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3.7; amostras em [`anexos/`](../../../docs/sales/anexos/) |

> **Revisão (2026-12-31) — planejada, ainda não implementada ([acordo da remodelagem](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md)):** a leitura passa a aceitar `R$` e milhar e a recusar o número ambíguo, e a coluna "Valor" sem total vira pergunta ([Sales 30](../SPEC-30-NUMBERS-VALUE-QUESTION-SALES.md), decisões 229 a 233). O erro de coluna ausente traz o que foi reconhecido ([Sales 35](../SPEC-35-PARTIAL-PREVIEW-COLUMNS-SALES.md)).

> **Revisão 2 (2026-12-21) — amostra sem arquivos:** o CSV e o `.xlsx` da amostra saíram de `.agent/docs/sales/anexos/` (só `.md` em `.agent/docs`). As fixtures `CSV_SAMPLE` e `XLSX_SAMPLE` da §10 passam a ser montadas em memória por `backend/tests/modules/sales/sales_sample.py`, com as mesmas linhas: o CSV igual byte a byte ao exportado pelo caixa e o `.xlsx` pelo `openpyxl`, com os tipos e os valores do original (0 células diferentes). Os casos e o esperado da §10 não mudam; muda só de onde a fixture vem.

> **Revisão 1 (2026-11-19) — implementação:** (1) Teste descartável do §6.1 (venv no scratchpad, `openpyxl` 3.1.5): a amostra `.xlsx` (`read_only=True, data_only=True`) dá 170 linhas, códigos como texto (`001577`) e 0 células diferentes do CSV; números `float` lidos por `Decimal(repr(valor))`; tamanho descompactado de `ZipFile.infolist()` antes de abrir; **sem `defusedxml`** o expat do Python recusa "billion laughs" e entidade externa (cai em `IMPORT_FILE_UNSUPPORTED`), sem dependência nova. Só então `uv add openpyxl` (traz `et-xmlfile`). (2) Campo enviado vazio para código, nome ou quantidade também responde `IMPORT_COLUMNS_NOT_FOUND` com o `field`; campos não enviados vêm do perfil ou da detecção (caso 21). (3) `SalePosting.code` virou propriedade do model (`format_code`), usada nas specs seguintes. (4) Critério "sem ler o corpo por inteiro" ganhou teste próprio do `_bounded`. (5) Fora da lista: `database/model.py` (propriedade `code`). `IMPORT_FILE_NAME_MAX_LENGTH` reaproveita `FILE_NAME_MAX_LENGTH` da Sales 01.

## 1. Objetivo

`POST /api/v1/sales/imports`: recebe o relatório de vendas do caixa (CSV ou `.xlsx`), **lê no servidor sem guardar o arquivo** e devolve as linhas normalizadas, o hash, o nome, a hora do envio e os avisos (ADR-002). Primeira rota multipart do projeto. Formatos e limites: CSV e `.xlsx` de até 5 MB e 5.000 linhas (PDF, `.xls` e o resto recusados com orientação). Colunas pelo cabeçalho (código, nome, quantidade; valor e total opcionais), com perfil guardado por empresa. Código normalizado (chave do vínculo da Sales 03); código repetido recusa o arquivo. Mesmo arquivo: bloqueado se já lançado e não estornado; aviso se lançado e estornado (decisão 23).

## 2. Escopo

**Dentro:** rota, leitura de CSV e `.xlsx`, detecção de colunas, perfil, normalização do código, hash, erros e a dependência `openpyxl`.

**Fora:** vínculos, sugestões e cobertura (Sales 03); período (Sales 04); confirmação, que repete a checagem do hash (Sales 06); a tela (Sales 11); `.xls`, PDF, relatório agrupado por categoria (acordo §6.3).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/pyproject.toml`, `backend/uv.lock` | alterar | Dependência `openpyxl` (§6.1) |
| `backend/src/modules/sales/constants.py` | alterar | Limites e sinônimos de coluna (§6.2) |
| `backend/src/modules/sales/errors.py` | alterar | Erros da importação (§6.3) |
| `backend/src/modules/sales/schemas/imports.py` | criar | Corpo de saída (§5) |
| `backend/src/modules/sales/services/codes.py` | criar | `normalize_product_code` (§6.4) |
| `backend/src/modules/sales/services/readers.py` | criar | Leitura de CSV e `.xlsx` (§6.5) |
| `backend/src/modules/sales/services/importing.py` | criar | `import_file` (§6.6) |
| `backend/src/modules/sales/database/repository.py` | alterar | Perfil de colunas e lançamentos por hash (§6.7) |
| `backend/src/modules/sales/router.py` | alterar | `POST /imports` (§6.8) |
| `backend/tests/modules/sales/test_sales_import_reading.py` | criar | Casos 01 a 17 |
| `backend/tests/modules/sales/test_sales_import_api.py` | criar | Casos 18 a 33 |

Fatos conferidos: `python-multipart` já está no `uv.lock`; o backend não limitava corpo e todo corpo era JSON (ADR-002 §1); FastAPI lê o formulário inteiro antes da rota quando ela declara `UploadFile`. **Teste descartável (`starlette` 1.6.0):** `request.form(max_part_size=...)` **não** limita o arquivo; funciona a rota receber só `request: Request` e ler com `MultiPartParser(request.headers, bounded(request.stream()), max_files=1, max_fields=8).parse()` (`bounded` levanta o erro do módulo quando a soma dos blocos passa do teto; vale com `Content-Length` e com `chunked`; corpo não multipart levanta `MultiPartException`, traduzida em `IMPORT_FILE_UNSUPPORTED`). **Amostra** (`anexos/amostra-curva-abc-2026-11-17.csv` e `.xlsx`): 169 linhas, cabeçalho `codigo,nome,valor,quantidade,total,ordem,percentual,classe,acumuladoTotal,acumuladoPercentual`, ponto decimal, UTF-8; 25 códigos com zero à esquerda, 1 com letra (`394O`); 17 linhas sem `valor` (15 também sem `total`); 5 com `valor` 0.01; 3 nomes entre parênteses; 17 nomes "1/2 ..."; soma das quantidades **499**; `.xlsx` com uma aba, cabeçalho na linha 1, códigos como texto.

## 4. Contrato da API

`POST /api/v1/sales/imports`, `multipart/form-data`, só admin, `Cache-Control: no-store`.

| Campo do formulário | Obrigatório | O quê |
|---------------------|-------------|-------|
| `file` | sim | O arquivo (`.csv` ou `.xlsx`) |
| `code_column`, `name_column`, `quantity_column` | não | Nome exato do cabeçalho; sem eles vale o perfil guardado ou a detecção |
| `price_column`, `total_column` | não | Idem; vazio = coluna ausente |

`200` com `SuccessResponse[ImportOut]` (§5). Erros:

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `IMPORT_FILE_UNSUPPORTED` | 422 | Extensão fora de `.csv`/`.xlsx`; conteúdo que não bate (PDF, `.xls`, `.xlsx` corrompido); corpo não multipart ou sem `file` | "Use um arquivo CSV ou Excel (.xlsx) do relatório de vendas do caixa." |
| `IMPORT_FILE_TOO_LARGE` | 422 | Corpo acima de 5 MB (lido com teto) ou `.xlsx` que descompacta acima de 50 MB | "O arquivo passa de 5 MB. Gere o relatório de um período menor." |
| `IMPORT_TOO_MANY_ROWS` | 422 | Mais de 5.000 linhas de dados | "O arquivo tem mais de 5.000 linhas. Gere o relatório de um período menor." |
| `IMPORT_COLUMNS_NOT_FOUND` | 422 | Faltam código, nome ou quantidade; ou um nome de coluna do formulário não existe no arquivo (`field` = campo do formulário) | "Não encontramos as colunas de código e quantidade. Gere o relatório agrupado por Produto/Serviço." |
| `IMPORT_DUPLICATED_CODES` | 422 | Código repetido depois de normalizar | "O relatório repete códigos de produto. Gere o relatório agrupado por Produto/Serviço." |
| `IMPORT_EMPTY` | 422 | Nenhuma linha válida | "O arquivo não tem nenhuma venda para lançar." |
| `FILE_ALREADY_POSTED` | 409 | Já existe lançamento **confirmado e não estornado** com o mesmo hash | "Este arquivo já foi lançado em 15/11/2026 (VD-2026-004)." |

`IMPORT_DUPLICATED_CODES` e `IMPORT_COLUMNS_NOT_FOUND` trazem `details`: os primeiros 10 códigos repetidos, ou os cabeçalhos lidos (`field: "headers"`). `FILE_ALREADY_POSTED` traz o `posting_id` em `details[0].field` e o código na mensagem.

## 5. Schemas

| Schema | Campos |
|--------|--------|
| `ImportedFileOut` | `name` (como enviado, até 200), `size` (bytes), `sha256` (64 hex minúsculos), `uploaded_at` (UTC, do servidor), `format` (`csv`·`xlsx`) |
| `ImportColumnsOut` | `headers` (linha de cabeçalho lida), `code`, `name`, `quantity`, `price` (ou `None`), `total` (ou `None`), `source` (`profile`·`detected`·`form`; a tela pede confirmação, a menos que seja `profile`) |
| `ImportRowOut` | `line` (linha do arquivo, 1 = cabeçalho), `code` (como no arquivo, "001577"), `key` (normalizado, "1577", decisão 20), `name`, `quantity` (> 0, 3 casas), `unit_price` (2 casas ou `None`), `total` (2 casas ou `None`), `revenue` (total, ou `unit_price × quantity`; `None` sem nenhum dos dois) |
| `SkippedRowOut` | `line`, `code`, `name`, `reason` (`INVALID_QUANTITY`·`MISSING_CODE`·`MISSING_NAME`) |
| `PostingNoticeOut` | `posting_id`, `code` ("VD-2026-004"), `confirmed_at`, `reversed_at` |
| `ImportOut` | `file`, `columns`, `rows` (ordem do arquivo), `skipped`, `total_units` (soma das quantidades, 3 casas), `total_revenue` (soma das receitas presentes; `None` se nenhuma), `reversed_postings` (mesmo arquivo lançado e estornado, decisão 23) |

## 6. Especificação técnica

### 6.1. Dependência

Antes de instalar, o teste descartável no scratchpad (venv **fora do projeto**): abrir a amostra `.xlsx` em `read_only=True, data_only=True` e conferir (a) 169 linhas e códigos como texto, (b) números `float` (`Decimal(repr(value))`, arredondado), (c) tamanho descompactado por `zipfile.infolist()` antes de abrir (teto 50 MB), (d) arquivo gerado por `Workbook()`, (e) XML malicioso (entidades) e presença de `defusedxml`; se (e) falhar, parar e perguntar. Só então `uv add openpyxl` em `backend/`. O resultado é a nota de revisão 1.

### 6.2. `constants.py`

`IMPORT_MAX_BYTES = 5 * 1024 * 1024`; `IMPORT_MAX_ROWS = 5_000`; `IMPORT_MAX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024`; `IMPORT_MULTIPART_OVERHEAD = 64 * 1024`; `IMPORT_FILE_NAME_MAX_LENGTH = 200`; `IMPORT_ENCODINGS = ("utf-8-sig", "cp1252")` (decisão 18). `COLUMN_SYNONYMS` (cabeçalho normalizado: sem acento, minúsculas, só letras e dígitos): `code` = `codigo`, `cod`, `codproduto`, `codigodoproduto`, `sku`; `name` = `nome`, `descricao`, `produto`, `nomedoproduto`, `item`; `quantity` = `quantidade`, `qtd`, `qtde`, `quant`, `qtdvendida`; `price` = `valor`, `valorunitario`, `preco`, `precounitario`, `vlrunit`; `total` = `total`, `valortotal`, `vlrtotal`.

### 6.3. `errors.py`

`import_file_unsupported()`, `import_file_too_large()`, `import_too_many_rows()`, `import_columns_not_found(headers, field=None)`, `import_duplicated_codes(codes)`, `import_empty()` (todas `422` pelo auxiliar `_unprocessable(code, message, field)`, repetido do `production/errors.py`) e `file_already_posted(posting_id, code, confirmed_at)` (`ConflictError`, `409`). Mensagens do §4.

### 6.4. `services/codes.py`

`normalize_product_code(code)`: sem espaços, sem zeros à esquerda, maiúsculas (`"001577"` → `"1577"`, `"394o"` → `"394O"`, `"000"` → `"0"`); vazio continua vazio (linha descartada como `MISSING_CODE`).

### 6.5. `services/readers.py`

Funções puras: `read_rows(data, extension) -> (formato, linhas)`; a primeira linha é o cabeçalho.

- **Formato:** `.xlsx` exige `PK\x03\x04`; `.csv` não pode começar com `PK`, `%PDF` nem `\xd0\xcf\x11\xe0` (`.xls`). Outra extensão ou conteúdo que não bate → `import_file_unsupported()`.
- **CSV:** `utf-8-sig`, com fallback `cp1252` (falha → `unsupported`). Separador: o que mais aparece na primeira linha entre `,` e `;`. `csv.reader`. Linhas vazias ignoradas.
- **`.xlsx`:** soma de `file_size` acima do teto → `too_large`; `BadZipFile` ou erro do `openpyxl` → `unsupported`. `load_workbook(read_only=True, data_only=True)`, **primeira aba**, `iter_rows(values_only=True)`; vazias ignoradas; pára ao passar de `IMPORT_MAX_ROWS + 1` linhas (sem confiar em `max_row`); datas e outros tipos viram `str`; `wb.close()` sempre roda.
- As duas leituras recusam mais de `IMPORT_MAX_ROWS` linhas de dados (`import_too_many_rows`).

### 6.6. `services/importing.py`

`import_file(session, ctx, *, name, data, mapping) -> ImportOut`:

1. Extensão fora de `.csv`/`.xlsx` → `unsupported`; `name` truncado a 200.
2. `sha256` hexadecimal e `uploaded_at = now(UTC)`.
3. `read_rows`; sem linhas ou dados → `import_empty()`.
4. **Colunas:** cabeçalhos normalizados (NFKD, sem acento, minúsculas, letras e dígitos). Ordem: (a) `mapping` do formulário (cada nome existe exatamente em `headers`, senão `import_columns_not_found(headers, field=<campo>)`), `source = "form"`; (b) perfil guardado se **todos** os seus cabeçalhos existem, `source = "profile"`; (c) detecção por sinônimos (primeira coluna que casa, sem reutilizar), `source = "detected"`. Sem código, nome ou quantidade → `import_columns_not_found(headers)`.
5. **Linhas** (da linha 2): `code` e `name` aparados; `code` vazio → `MISSING_CODE`; `name` vazio → `MISSING_NAME`. `quantity`: texto com ponto ou vírgula decimal **sem separador de milhar**, ou número do Excel via `Decimal(repr(valor))`, 3 casas (half up); inválido ou ≤ 0 → `INVALID_QUANTITY`. `price` e `total`: 2 casas; inválido ou ausente → `None`. `revenue = total`, ou `price × quantity` (2 casas) com só o preço, ou `None`.
6. Chaves repetidas entre as linhas **aceitas** → `import_duplicated_codes(...)`.
7. Sem linha aceita → `import_empty()`.
8. **Mesmo arquivo** (`postings_by_hash`): algum `confirmed` → `file_already_posted(...)` (409); os `reversed` vão em `reversed_postings`.
9. **Perfil:** grava o mapeamento efetivo (`save_column_profile`, upsert por empresa) **depois** de todas as validações; o `commit` é da rota. Arquivo recusado não altera o perfil.
10. Totais `total_units` e `total_revenue`. Log `sales_import_read` com `company_id`, `actor_id`, `format`, linhas lidas, aceitas e ignoradas (sem nomes nem valores).

### 6.7. `database/repository.py`

`get_column_profile(session, *, company_id)`; `save_column_profile(session, *, company_id, actor_id, mapping)` (`INSERT ... ON CONFLICT (company_id) DO UPDATE`); `postings_by_hash(session, *, company_id, file_hash)` (do mais recente, índice `ix_sale_postings_company_hash`).

### 6.8. `router.py`

`POST /imports` (`response_model=SuccessResponse[ImportOut]`, `openapi_extra=MULTIPART_OPENAPI`) recebe `request: Request`, `ctx: AdminContext`, `session`. `content-type` que não começa com `multipart/form-data` → `unsupported`. Lê com `bounded(request.stream())` (teto `IMPORT_MAX_BYTES + IMPORT_MULTIPART_OVERHEAD`, soma dos blocos; acima → `import_file_too_large()`), `MultiPartParser(..., max_files=1, max_fields=8).parse()`, `MultiPartException` → `unsupported`. Sem `file` → `unsupported`; `len(await file.read()) > IMPORT_MAX_BYTES` → `too_large`. Os cinco campos de texto viram `ColumnMapping`. Depois de `import_file`, `await session.commit()`. `MULTIPART_OPENAPI` documenta o corpo (a rota não declara `File()`).

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Corpo lido com `MultiPartParser` próprio e teto por soma de blocos (`request.form(max_part_size=)` não limita o arquivo; `UploadFile` lê tudo antes da rota) |
| D2 | O perfil efetivo é guardado a cada importação válida (decisão 19); na primeira vez a tela mostra o detectado (`source != "profile"`) e o admin pode reenviar com o mapeamento do formulário |
| D3 | Linha sem quantidade válida vai para `skipped`, sem recusar o arquivo (relatórios reais têm linhas de ajuste); a tela mostra "N linhas ignoradas" |
| D4 | Preço ou total inválidos viram `None` (decisão 25: o valor só importa para a cobertura) |
| D5 | Separador `,` ou `;` pelo cabeçalho: **estende a decisão 18** (o CSV do Excel em português usa `;`); registrar no acordo |
| D6 | `IMPORT_EMPTY` e `MISSING_CODE`/`MISSING_NAME` são novos (fora do acordo §4.3); registrar no acordo |
| D7 | Linha duplicada só conta entre as **aceitas** |
| D8 | `FILE_ALREADY_POSTED` já na importação; a confirmação repete a checagem por causa da corrida (Sales 06) |

## 8. Ajustes em outras specs e regras

- **Acordo:** nota de revisão: decisão 18 (separador `;`, D5), §4.3 (`IMPORT_EMPTY`), decisão 9 (parser próprio, D1) e §6.1 (instalação feita).
- `rules/api-contract.md`: **proposta** da seção "Upload de arquivo" (ADR-002 §5): só `POST /sales/imports`, teto de 5 MB, erro `422` com `IMPORT_*`, sem `File()` na assinatura (D1). `rules/backend-architecture.md`: sem mudança. Nenhum teste existente quebra. ADR-002: "Atualizações propostas" cumprida na dependência.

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
