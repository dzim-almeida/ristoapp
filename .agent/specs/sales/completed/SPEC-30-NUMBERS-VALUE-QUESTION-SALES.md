# Sales 30 — Números do relatório e a pergunta do "Valor" (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Backend (FastAPI), com migração |
| Dependências | — (Sales 02 e 03 concluídas) |
| Bloqueia     | [Sales 31](./SPEC-31-INCOMPLETE-REVENUE-SALES.md), [Sales 32](./SPEC-32-FRONT-READ-REVENUE-SALES.md) |
| Referência   | [Acordo](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) decisões **229 a 233**, 269; fatos F1, F2, F4, F5 |

> **Revisão 1 (2026-12-31), implementação.** (1) Ao detectar de novo (§6.4), o preço escolhido no perfil fica quando o cabeçalho não tem coluna de preço conhecida, para um perfil antigo com um nome de coluna próprio não perder o faturamento em silêncio; cabeçalhos já usados por código, nome ou quantidade não viram preço nem total. (2) Número do Excel grande demais para as casas decimais é "não lido" (antes dava `500`). (3) Os espaços repetidos de um texto não lido viram um só antes do corte em 40 caracteres, para a mensagem do `IMPORT_NUMBERS_AMBIGUOUS` não quebrar. (4) Arquivo de apoio a mais: `tests/modules/sales/test_sales_value_confirmed_migration.py`, que sobe e desce a migração num banco próprio; o `downgrade` pela linha de comando não foi rodado. (5) A suíte completa fica para o fim do grupo C ([roteiro](../ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md) §4).

---

## 1. Objetivo

O relatório do caixa é lido com os números que ele traz. O que não dá para saber vira pergunta ou "não lido", nunca palpite.

## 2. Escopo

**Dentro do escopo:** `R$`, milhar e número ambíguo; texto do que não foi lido; dúvida do "Valor"; a resposta guardada no perfil de colunas.

**Fora do escopo:** faturamento de parte dos produtos (Sales 31); telas (Sales 32); colunas reconhecidas no erro de cabeçalho (Sales 35).

## 3. Arquivos afetados

Conferidos em 2026-12-31. Caminhos em `backend/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/sales/services/numbers.py` | criar | Leitura de um número e a pista do arquivo (§6.1) |
| `src/modules/sales/services/importing.py` | alterar | Sai `parse_number`; `parse_rows`, `choose_columns`, `_profile_mapping`, `import_file` (§6.2 a §6.4) |
| `src/modules/sales/schemas/imports.py` | alterar | §5 |
| `src/modules/sales/constants.py` | alterar | `AMBIGUOUS_VALUE_HEADERS` |
| `src/modules/sales/errors.py` | alterar | `import_numbers_ambiguous` |
| `src/modules/sales/router.py` | alterar | `value_confirmed` no formulário e no `MULTIPART_OPENAPI` |
| `src/modules/sales/database/model.py` | alterar | `SaleColumnProfile.value_confirmed` |
| `src/modules/sales/database/repository.py` | alterar | `save_column_profile` recebe e grava `value_confirmed` |
| `alembic/versions/<rev>_sales_add_value_confirmed_to_column_profiles.py` | criar | §6.5 |
| `src/modules/sales/README.md` | alterar | `numbers` na linha de `services/` |
| `tests/modules/sales/test_sales_numbers.py`, `test_sales_value_question_api.py` | criar | §10 |
| `tests/modules/sales/test_sales_import_reading.py`, `test_sales_import_api.py` | alterar | §8 |

`parse_number` só é usado em `importing.py` e em `test_sales_import_reading.py`. `recipes/services/import_values.py` é a referência da regra, mas **não** é importado: não faz parte do `public.py` do `recipes`.

## 4. Contrato da API

`POST /api/v1/sales/imports`, multipart, só admin.

- **Formulário:** campo opcional `value_confirmed` (`"true"`; outro valor é tratado como ausente). Quer dizer "o admin decidiu o que são as colunas de valor". Cabe no `max_fields=8` atual (seis campos).
- **Resposta:** campos novos da §5. Nenhum campo sai nem muda de tipo, e `SkipReason` não ganha valor novo, porque o frontend atual recusa valor desconhecido.

| Código | Status | Mensagem |
|--------|--------|----------|
| `IMPORT_NUMBERS_AMBIGUOUS` (novo) | 422, `field="file"` | "As quantidades estão como texto e podem ser lidas de dois jeitos (“1.200” é 1200 ou 1,2). Salve a coluna de quantidade como número e envie de novo." |

Sai quando nenhuma linha foi aceita e pelo menos uma ficou de fora por número ambíguo. Sem ambíguo, continua `IMPORT_EMPTY`. O exemplo da mensagem é o texto da primeira célula ambígua e os dois valores dela.

## 5. Schemas

```python
class ValueQuestionOut(BaseModel):
    """The value column may be per unit or the total sold, and the file does not say (decision 231)."""

    column: str  # the header, "Valor"
    code: str  # the example: the product where the two answers differ the most
    name: str
    quantity: Decimal  # 3 places
    value: Decimal  # 2 places, as the file has it
    example_as_unit: Decimal  # value x quantity
    revenue_as_unit: Decimal  # of the whole file, 2 places
    revenue_as_total: Decimal


class ImportRowOut(BaseModel):
    ...
    unread_value: str | None  # the text of a value that is there and could not be read (decision 230)


class SkippedRowOut(BaseModel):
    ...
    value: str | None  # the text of the quantity, when it is the reason
    ambiguous: bool  # INVALID_QUANTITY that could be two numbers


class ImportOut(BaseModel):
    ...
    value_question: ValueQuestionOut | None  # None = nothing to ask


class ImportColumnsOut(BaseModel):
    ...
    value_confirmed: bool  # the admin decided what the value columns are
```

Os textos (`unread_value`, `value`) são cortados em 40 caracteres.

## 6. Especificação técnica

### 6.1. `services/numbers.py`

Funções puras.

```python
class DecimalMark(StrEnum):
    COMMA = ","
    POINT = "."


@dataclass(frozen=True, slots=True)
class Unread:
    text: str
    ambiguous: bool


def decimal_mark(cells: Iterable[object]) -> DecimalMark | None:
    """What the text cells of the quantity and value columns say about the decimal mark. None without evidence,
    or with evidence of both."""


def read_number(value: object, places: int, mark: DecimalMark | None) -> Decimal | Unread | None:
    """None = blank. Text loses "R$" and spaces first. Excel numbers go through repr, as before."""
```

| Texto, já sem `R$` e espaços | Formato | Valor | Pista |
|---|---|---|---|
| `1200`, `-3` | inteiro | ele mesmo | — |
| `49,00`, `2.058,00` | vírgula decimal, com ou sem milhar | 49; 2058 | vírgula |
| `1.234.567` | dois ou mais grupos de milhar | 1234567 | vírgula |
| `6.5`, `3180.3199999999997`, `0.500` | ponto decimal inconfundível | ele mesmo | ponto |
| `1.200`, `12.500` | 1 a 3 dígitos sem zero à esquerda, ponto, 3 dígitos | **ambíguo:** 1200 com pista de vírgula, 1.2 com pista de ponto, senão `Unread(ambiguous=True)` | não conta |
| `1,234.50`, `abc` | outro | `Unread(ambiguous=False)` | — |

As expressões são as de `import_values.py` (`_INTEGER`, `_COMMA`, `_AMBIGUOUS`, `_THOUSANDS`, `_POINT`), testadas nessa ordem. A pista sai das células de **texto** das colunas de quantidade, preço e total, juntas: um caixa exporta todas com a mesma configuração.

Arredondamento half up para `places`, como hoje. Não finito é `Unread`.

### 6.2. Linhas (`parse_rows`)

- **Quantidade:** `Unread`, vazia, zero ou negativa → linha não lida, `INVALID_QUANTITY`, com o texto em `value` e `ambiguous`.
- **Valores:** negativo vira `Unread(ambiguous=False)` com o texto da célula. Hoje ele passa e derruba o pareamento com `422` (F5).
- `unread_value`: texto do **total**, se o total não foi lido; senão, texto do preço, se não há total e o preço não foi lido.
- `revenue`: o total; sem total na linha **e sem `unread_value`**, preço × quantidade. Total ilegível nunca é trocado pela conta: fica nulo.
- Com `value_question`, todas as linhas saem com `unit_price`, `total` e `revenue` nulos, e `total_revenue` nulo (233).

### 6.3. A pergunta

```python
AMBIGUOUS_VALUE_HEADERS = ("valor", "valores", "vlr")  # normalized headers
```

`vlr` e `valores` entram também em `COLUMN_SYNONYMS["price"]`. Em `COLUMN_SYNONYMS["total"]` entram `totalvendido`, `valortotalvendido` e `faturamento`: com eles, menos arquivos perguntam.

Há pergunta quando **todas** valem:
1. a coluna de preço escolhida tem cabeçalho em `AMBIGUOUS_VALUE_HEADERS`;
2. não há coluna de total;
3. a escolha não está confirmada (formulário ou perfil);
4. algum produto com valor lido tem quantidade diferente de 1.

O exemplo é o produto com a maior diferença entre `valor × quantidade` e `valor`; no empate, o primeiro do arquivo.

**Resposta:** o frontend reenvia o arquivo com as cinco colunas e `value_confirmed=true`. "Por unidade": `price_column` = a coluna, `total_column` vazio. "Total": `price_column` vazio, `total_column` = a coluna. A API não precisa de campo próprio para cada resposta.

### 6.4. Colunas (`choose_columns`)

- `value_confirmed` efetivo: `true` no formulário; ou perfil usado **sem** mudança nas colunas de valor e com `value_confirmed` gravado.
- Perfil não confirmado e sem total: preço e total são **detectados de novo** no cabeçalho, e as outras colunas ficam com o perfil. Assim um arquivo que passou a trazer `total` não herda a falta dele.
- Mudar só o nome ou o código não confirma o valor.
- O perfil continua gravado depois de todas as checagens, agora com `value_confirmed`. Com pergunta aberta, grava `false`.

### 6.5. Migração

`sales: add value confirmed to column profiles`. `value_confirmed boolean NOT NULL DEFAULT false` em `sale_column_profiles`. Perfis existentes ficam `false`: perguntam uma vez, se houver dúvida (232). `down_revision` = a ponta no momento (hoje `c8ffefdd8a8c`); rodar `uv run alembic heads` antes. O `downgrade` tira a coluna e perde só a resposta guardada; rodar pela linha de comando pede confirmação do usuário.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A pista vem do arquivo inteiro, não da coluna | Uma coluna de quantidade só com inteiros e `1.200` não tem pista própria; a de valor, com `49,00`, tem |
| D2 | Pistas contrárias valem como falta de pista | Planilha montada à mão mistura formatos; adivinhar é o defeito |
| D3 | Sem valor novo em `SkipReason` | O frontend no ar recusaria a resposta inteira durante a troca |
| D4 | Módulo próprio, sem mover a regra das fichas para `core` | As duas regras diferem na pista; juntar agora mudaria as fichas |
| D5 | Total ilegível não usa preço × quantidade | Desconto e gorjeta fazem os dois divergirem. Perguntar é mais seguro |

## 8. Ajustes em outras specs e testes

| Teste existente | O que fazer |
|-----------------|-------------|
| `test_sales_import_reading.py`, `test_numbers` | Passa a chamar `read_number`; `"1.234,50"` deixa de ser inválido e vale `1234.500` |
| `test_sales_import_reading.py`, `test_invalid_quantities_are_skipped` | Confere também `value` e `ambiguous` |
| `test_sales_import_api.py` | Chaves novas na resposta |
| Casos com cabeçalho `valor` sem `total` nesses arquivos | Procurar com `grep -n "valor" `; os que esperam faturamento passam a mandar `value_confirmed` ou a ter coluna `total` |

Notas de revisão já aplicadas: [Sales 02](./SPEC-02-IMPORT-FILE-SALES.md) e decisões 18 e 19 do acordo de vendas.

## 9. Critérios de aceite

- [x] Nenhuma célula preenchida e não lida some sem aparecer na resposta.
- [x] Nenhum arquivo com dúvida no "Valor" devolve faturamento.
- [x] A amostra do caixa (`sales_sample.py`) dá o mesmo resultado de hoje: 169 produtos, 15 sem valor, R$ 9.266,92, sem pergunta.
- [x] `alembic upgrade head` e `alembic check` limpos, com uma ponta.
- [x] `TEST_DB=local uv run pytest` verde. Suíte completa verde em 2026-12-31, no fim do grupo C: backend 4588, frontend 4167, `vue-tsc`, lint, build e `alembic check`.

## 10. Casos de teste

`test_sales_numbers.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | Cada linha da tabela da §6.1, sem pista | Valor, ambíguo ou não lido |
| 02 | `R$ 49,00`, `R$2.058,00`, com espaço comum e com espaço rígido | 49 e 2058 |
| 03 | `1.200` com pista de vírgula, de ponto e sem pista | 1200; 1,2; ambíguo |
| 04 | `decimal_mark` com `6.5`, com `49,00`, com os dois, só com inteiros, só com `1.200` | ponto; vírgula; nenhum; nenhum; nenhum |
| 05 | `0.500` | Nunca ambíguo, e é pista de ponto |
| 06 | Números do Excel (`1.2`, `3180.3199999999997`), `True`, infinito | Como hoje; `True` e infinito não lidos |

`test_sales_import_reading.py`

| # | Caso | Esperado |
|---|------|----------|
| 07 | Quantidade `1.050,00` | 1050 |
| 08 | Quantidade ambígua sem pista, com outra linha boa | Linha não lida, `value="1.200"`, `ambiguous=True` |
| 09 | Preço `R$ 10,00` × 3, sem total na linha, coluna de total no arquivo | 30,00 |
| 10 | Total `abc` com preço 10 | `revenue` nulo e `unread_value="abc"` |
| 11 | Total `-5,00` | Não lido, com o texto |
| 12 | Amostra do caixa, CSV e `.xlsx` | Critério da §9 |

`test_sales_value_question_api.py`

| # | Caso | Esperado |
|---|------|----------|
| 13 | `Valor` sem total, 42 × `2058,00` | Pergunta com o exemplo, R$ 86.436,00 e R$ 2.058,00; linhas sem valor; `total_revenue` nulo |
| 14 | Resposta "por unidade" e, depois, o mesmo formato de novo | Faturamento multiplicado; segunda vez sem pergunta, `source="profile"` |
| 15 | Resposta "total" e reenvio | Faturamento somado; perfil com `total_column="Valor"` |
| 16 | `valor` e `total`; `Preço unitário` sem total; todas as quantidades iguais a 1 | Nunca pergunta |
| 17 | Perfil antigo (`value_confirmed=false`, sem total): arquivo sem total; arquivo com total | Pergunta; usa o total, sem pergunta |
| 18 | Trocar só a coluna do nome, sem `value_confirmed` | Continua perguntando |
| 19 | Todas as quantidades ambíguas | `422 IMPORT_NUMBERS_AMBIGUOUS`; o perfil não muda |
| 20 | Empresa B depois de a A responder | Pergunta para a B; perfil da A intacto |
| 21 | Estoquista e cozinheiro | `403` |
| 22 | Dois envios simultâneos da mesma empresa | Um perfil só, sem erro |
| 23 | Sem `value_confirmed` no formulário (frontend atual) | `200`, com os campos de antes |
