# Sales 35 — Consumo com produtos a ligar e colunas reconhecidas no erro (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Sales 31](./SPEC-31-INCOMPLETE-REVENUE-SALES.md) |
| Bloqueia     | [Sales 37](./SPEC-37-FRONT-ONE-PAGE-POSTING-SALES.md) |
| Referência   | [Acordo](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) decisões **242, 249**, 269; fatos F8, F12, F13 |

> **Revisão 1 (2026-12-31), implementação.** (1) `Plan.pending` é uma lista de `Unlinked` (em `missing_values.py`), e não de `ProductRowIn`: a regra de "sem valor" precisa da chave do produto. (2) Numa coluna do formulário que não existe, a mensagem continua a de antes, e os `detected.*` só vêm quando falta coluna obrigatória. (3) Só os testes de vendas foram rodados; a suíte completa fica para o fim do grupo C.

---

## 1. Objetivo

A página única mostra o consumo esperado enquanto ainda há produtos a ligar, e um arquivo recusado por falta de coluna abre a escolha já com o que foi reconhecido.

## 2. Escopo

**Dentro do escopo:** `?partial=true` na conferência; detalhes de `IMPORT_COLUMNS_NOT_FOUND`. **Fora do escopo:** lançar com produto a ligar (continua `409 PRODUCT_NOT_LINKED`); telas.

## 3. Arquivos afetados

| Arquivo (em `backend/`) | Ação | O quê |
|---------|------|-------|
| `src/modules/sales/services/planning.py` | alterar | `build_plan(..., partial=False)`, `Plan.pending` |
| `src/modules/sales/services/review.py` | alterar | Repassa `partial`; `pending_products` |
| `src/modules/sales/schemas/postings.py` | alterar | `PreviewOut.pending_products` |
| `src/modules/sales/services/importing.py`, `errors.py` | alterar | §6.2 |
| `src/modules/sales/router.py` | alterar | `partial: Annotated[bool, Query()] = False` na rota da conferência |
| `tests/modules/sales/test_sales_review_api.py`, `test_sales_review_plan.py`, `test_sales_import_api.py` | alterar | §10 |

`build_plan` é chamado só por `review.py` e `confirming.py`. A confirmação **não** passa `partial`.

## 4. Contrato da API

### 4.1. `POST /postings/preview?partial=true`

| Situação | Sem `partial` (como hoje) | Com `partial=true` |
|----------|---------------------------|--------------------|
| Produto sem ligação | `409 PRODUCT_NOT_LINKED` | `200`; fica fora do consumo e conta em `pending_products` |
| Nada a lançar | `422 NOTHING_TO_POST` | `200` com `items` vazio e consumo `0.00` |
| Registro manual | igual | igual: não há produto a ligar |

Vai na URL, não no corpo, porque a API anterior recusa campo desconhecido e ignora parâmetro desconhecido (medido, F13): o frontend novo contra a API antiga recebe o `409` de hoje e trata.

### 4.2. `422 IMPORT_COLUMNS_NOT_FOUND`

- `message` diz o que falta: "Não encontramos a coluna de quantidade. Gere o relatório agrupado por Produto/Serviço." Várias: "Não encontramos as colunas de código e quantidade. …", na ordem código, nome, quantidade.
- `details` mantém uma entrada `headers` por cabeçalho e ganha `detected.code_column`, `detected.name_column`, `detected.quantity_column`, `detected.price_column` e `detected.total_column`, só para as reconhecidas.

O prefixo `detected.` é obrigatório: `toApiError` junta os campos num mapa, e o frontend atual trataria `code_column` como erro daquele campo, sem mostrar mensagem. No intervalo da publicação, a tela antiga só repete esses nomes na lista de cabeçalhos.

## 5. Schemas

```python
class PreviewOut(BaseModel):
    ...
    pending_products: int  # not linked yet: out of the expected consumption (decision 249). 0 without `partial`
```

## 6. Especificação técnica

### 6.1. Plano parcial

`_file_products(..., partial)` devolve os produtos ligados e as linhas sem ligação (`Plan.pending: list[ProductRowIn]`). Com pendentes:

- a cobertura inclui as linhas pendentes como não cobertas: a porcentagem é do relatório inteiro;
- `missing_value` (Sales 31) olha ligados e pendentes;
- `summary.products` conta todos; `posted_products` e `ignored_products`, só os ligados.

Nada é gravado, como hoje.

### 6.2. Colunas

`choose_columns` acumula as obrigatórias que faltam em vez de parar na primeira, e chama `import_columns_not_found(headers, missing=..., detected=...)`. Coluna escolhida no formulário que não existe no arquivo continua com `field` próprio.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Só a conferência aceita parcial | Lançar parcial gravaria consumo menor que o real |
| D2 | Sem rota nova | A resposta é a mesma, com um campo a mais |
| D3 | Parâmetro solto, sem schema de query com `extra="forbid"` | Parâmetro desconhecido ignorado é o que deixa frontend novo e API antiga conversarem |

## 8. Ajustes em outras specs e testes

Notas já aplicadas: Sales [02](./SPEC-02-IMPORT-FILE-SALES.md) e [05](./SPEC-05-REVIEW-SALES.md). `test_sales_import_api.py`: a mensagem e os `details` de coluna ausente mudam.

**Conflito com a `feat/dashboard`:** `planning.py` (`_requirements`, a divisão por porções) é vizinho e se une sozinho hoje; conferir depois da união que o parcial também divide por porções.

## 9. Critérios de aceite

- [x] Sem `partial`, respostas iguais às de hoje, com `pending_products` 0.
- [x] Ligando tudo, a conferência parcial e a completa dão os mesmos itens e valores.
- [x] `POST /postings` com produto sem ligação continua `409`.
- [x] Suíte inteira verde com `TEST_DB=local`. Suíte completa verde em 2026-12-31, no fim do grupo C: backend 4588, frontend 4167, `vue-tsc`, lint, build e `alembic check`.

## 10. Casos de teste

| # | Caso | Esperado |
|---|------|----------|
| 01 | 3 produtos, 1 sem ligação, parcial | `pending_products=1`; itens dos outros dois; cobertura sobre os três |
| 02 | Nenhum ligado, parcial | `items` vazio, `200` |
| 03 | Todos ignorados, parcial e completo | `200` vazio; `422 NOTHING_TO_POST` |
| 04 | Tudo ligado, parcial e completo | Respostas iguais |
| 05 | Pendente sem valor | Entra em `missing_value` |
| 06 | Mesmo corpo sem `partial` e no `POST /postings` | `409 PRODUCT_NOT_LINKED` nos dois |
| 07 | `?partial=talvez`; `?outro=1` | `422 VALIDATION_ERROR`; `200`, ignorado |
| 08 | Ligação só na empresa B, parcial na A | Pendente na A |
| 09 | Estoquista e cozinheiro | `403` |
| 10 | Falta só a quantidade; faltam código e quantidade | Mensagens da §4.2; `detected.*` das outras |
| 11 | Coluna do formulário inexistente | `field` dela, como hoje |
| 12 | Número de consultas com 0 e com 50 pendentes | Igual |
