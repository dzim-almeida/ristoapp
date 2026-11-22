# Sales 16 — Ignorar vários produtos de uma vez

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-20) — revisão 2 |
| Camada       | Backend (FastAPI) |
| Dependências | Sales 03 |
| Bloqueia     | Sales 17 |
| Referência   | [Acordo](../../../docs/sales/ACORDO.md) decisões 9 e 25; [Sales 03](./SPEC-03-PAIRING-SALES.md) §4 a §6.6; relatório "Correções para Vendas" (2026-11-20) item 3, aprovado pelo usuário na conversa de 2026-11-20 com o [mockup](https://claude.ai/artifact/U8kdhTeoLaUTTi4xAJP4sE) |

> **Revisão 1 (2026-11-20) — implementação:** o código que não está nas linhas passa a ser desconsiderado (D6), em vez de `422`. Conferir a chave normalizada no schema faria o `schemas/links.py` importar de `services/codes.py`, contra a direção das camadas (`rules/backend-architecture.md`); a tela só manda códigos das linhas, e `applied` diz quantos entraram. Caso 04 dividido: corpo inválido (`422`) e código fora das linhas (`200`, `applied` 0).

> **Revisão 2 (2026-11-20) — conclusão:** 11 testes em `test_sales_ignore_api.py` (o caso 04 virou quatro parametrizações e um teste à parte) e a suíte do backend com `TEST_DB=local` verde (2109 testes). Os testes foram escritos antes do código e falharam pela rota inexistente. O arquivo de teste reaproveita as fixtures `menu` e `four_rows` do `test_sales_pairing_api.py` por atribuição no módulo. Revisão `code-review`: sem achados bloqueantes; como `accept-suggestions`, grava um vínculo por comando (até 5.000), aceito pelo mesmo motivo. Fora da lista: nenhum arquivo de produção.

> **Revisão 3 (2026-11-22) — Sales 18:** o schema `IgnoreProductsIn` passou a se chamar `LinkCodesIn` e serve também a `POST /links/undo` ([Sales 18](./SPEC-18-UNDO-LINKS-SALES.md)); o corpo e a resposta desta rota não mudam.

---

## 1. Objetivo

Dar ao pareamento uma rota que ignora vários produtos do relatório numa só chamada, **tudo ou nada**, para os botões "Ignorar selecionados" e "Ignorar restantes" da Sales 17. Com dezenas de produtos, uma chamada `POST /links` por linha pode falhar pela metade e deixar a tela num estado que o admin não pediu.

## 2. Escopo

**Dentro do escopo**
- `POST /sales/links/ignore`: recebe as linhas do relatório e os códigos a ignorar; grava um vínculo `ignore` para cada código sem vínculo; devolve o pareamento recalculado.

**Fora do escopo**
- Desfazer vários de uma vez (aba Ignorados): adiado pelo usuário em 2026-11-20 (pergunta 4 do mockup). Registrado nas pendências do `SUMMARY.md`.
- Mudanças em `POST /links`, `DELETE /links/{link_id}` e `accept-suggestions`.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/sales/schemas/links.py` | alterar | `IgnoreProductsIn` |
| `backend/src/modules/sales/services/links.py` | alterar | `ignore_products` |
| `backend/src/modules/sales/router.py` | alterar | Rota `POST /links/ignore` |
| `backend/tests/modules/sales/test_sales_ignore_api.py` | criar | Casos da §10 |

## 4. Contrato da API

Prefixo `/api/v1/sales`, só admin (`AdminContext`), `no-store`, envelope padrão.

| Rota | Corpo | Resposta |
|------|-------|----------|
| `POST /links/ignore` | `IgnoreProductsIn` | `200` `AcceptedOut` (`applied`: vínculos `ignore` criados; `result`: o `resolve` já com eles) |

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `VALIDATION_ERROR` | 422 | `rows` ou `codes` vazios ou acima de 5.000; campos extras | Padrão de validação |
| `IMPORT_DUPLICATED_CODES` | 422 | `rows` com a mesma chave depois de normalizar | Mesma da Sales 02 |
| `FORBIDDEN_ROLE` / `401` | 403 / 401 | Estoquista, cozinheiro ou sem token | Padrão |

## 5. Schemas

```python
class IgnoreProductsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rows: list[ProductRowIn] = Field(min_length=1, max_length=RESOLVE_MAX_ROWS)  # the whole report, for the result
    codes: list[ProductCode] = Field(min_length=1, max_length=RESOLVE_MAX_ROWS)  # the products to ignore
```

A resposta reaproveita `AcceptedOut` (`applied` + `result`), a mesma forma de `accept-suggestions`.

## 6. Especificação técnica

### 6.1. `services/links.py` — `ignore_products(session, ctx, rows, codes) -> AcceptedOut`

1. `resolved = await pairing.resolve_products(session, ctx, rows)` (recusa chaves repetidas com `IMPORT_DUPLICATED_CODES`).
2. `wanted = {normalize_product_code(code) for code in codes}`; `chosen` = produtos de `resolved` com `key in wanted` e `link is None` (`pending` ou `suggested`).
3. Dentro de `session.begin_nested()`, `_write_link(..., kind=LinkTarget.IGNORE, recipe_id=None, item_id=None, mark_as_resale=False)` para cada um; depois `commit` (tudo ou nada, como `accept_suggestions`).
4. Log `sales_products_ignored` (`company_id`, `actor_id`, `count`), sem nomes.
5. Devolve `AcceptedOut(applied=len(chosen), result=await pairing.resolve_products(session, ctx, rows))`.

### 6.2. `router.py`

```python
@router.post("/links/ignore", response_model=SuccessResponse[AcceptedOut])
async def ignore_link_products(
    payload: IgnoreProductsIn, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[AcceptedOut]:
    return SuccessResponse(data=await links.ignore_products(session, ctx, payload.rows, payload.codes))
```

Declarada antes de `POST /links` e ao lado de `accept-suggestions`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Uma rota em lote, tudo ou nada | Aprovado pelo usuário (pergunta 2 do mockup): 50 chamadas separadas podem falhar pela metade |
| D2 | Código que já tem vínculo (ficha, revenda ou ignorar) fica como está e não conta em `applied` | A tela pode estar velha (outra aba ligou o produto): ignorar em lote não desfaz uma escolha feita. Para trocar um vínculo, `POST /links` continua sendo o caminho |
| D3 | O corpo leva todas as linhas além dos códigos | O resultado é o pareamento inteiro recalculado, como em `accept-suggestions` (Sales 03 D4: nenhum estado no servidor entre os passos) |
| D4 | Ignorar inclui produtos com sugestão de ficha, quando a tela os manda | Aprovado pelo usuário (pergunta 1 do mockup): "Ignorar restantes" leva todos os pendentes; o diálogo da tela avisa quantos têm sugestão |
| D5 | Resposta `AcceptedOut`, sem schema novo | Mesma forma de `accept-suggestions`; a tela reaproveita o schema zod |
| D6 | Código que não está nas linhas é desconsiderado (revisão 1) | Conferir no schema exigiria a normalização do serviço; `applied` conta só o que entrou |

## 8. Ajustes em outras specs

- **Sales 03:** nota de revisão citando a rota nova na tabela do §4.
- **Índice `specs/sales/README.md`:** linha da Sales 16 e a rota na tabela de endpoints.
- **Testes existentes:** nenhum quebra (rota nova).

## 9. Critérios de aceite

- [x] `POST /links/ignore` cria um vínculo `ignore` para cada código pedido sem vínculo e devolve `applied` e o pareamento recalculado.
- [x] Códigos já vinculados não mudam (D2).
- [x] Tudo ou nada: uma falha no meio não deixa nenhum vínculo novo.
- [x] Listas vazias ou grandes demais: `422 VALIDATION_ERROR`; chaves repetidas nas linhas: `422 IMPORT_DUPLICATED_CODES`; código fora das linhas é desconsiderado (D6).
- [x] Estoquista e cozinheiro recebem `403`; sem token, `401`; a empresa B não toca os vínculos da A.
- [x] Casos da §10 e a suíte do backend verdes (`TEST_DB=local`).

## 10. Casos de teste

**`test_sales_ignore_api.py`** (cliente HTTP; fixtures `menu` e `four_rows` como na Sales 03: "10" ligado à Parmegiana, "20" ignorado, "30" com sugestão alta, "40" pendente)

| # | Caso | Esperado |
|---|------|----------|
| 01 | Ignorar "30" e "40" | `200`; `applied` 2; `result.counts` `ignored` 3, `suggested` 0, `pending` 0; dois registros `ignore` novos no banco |
| 02 | Ignorar "10" (ligado à ficha) e "20" (já ignorado) com "40" | `applied` 1; "10" continua `linked` com a mesma ficha; um registro novo só |
| 03 | Código "0040" para a linha "40" (mesma chave normalizada) | `applied` 1; o vínculo tem `product_key` "40" |
| 04 | `codes` vazio; `rows` vazio; 5.001 códigos · e, à parte, o código "99" que não está nas linhas | `422 VALIDATION_ERROR` · `200` com `applied` 0 e nenhum vínculo |
| 05 | Linhas "001577" e "1577" | `422 IMPORT_DUPLICATED_CODES` |
| 06 | Falha forçada no segundo `upsert_link` (`monkeypatch` que levanta um erro do módulo, como o caso 20 da Sales 03) | A resposta de erro; nenhum vínculo novo no banco |
| 07 | Estoquista e cozinheiro; sem token | `403 FORBIDDEN_ROLE`; `401` |
| 08 | A empresa B ignora o código "1577" que a A ligou a uma ficha | `applied` 1 na B; o vínculo da A não muda |
