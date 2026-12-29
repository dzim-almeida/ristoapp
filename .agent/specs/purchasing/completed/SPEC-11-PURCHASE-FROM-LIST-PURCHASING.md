# Purchasing 11 — Compra a partir da lista: a origem da compra

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Backend (FastAPI) |
| Dependências | [Purchasing 10](./SPEC-10-PURCHASE-LISTS-PURCHASING.md) (lista, colunas `source_list_*`, migração); [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (compra e rascunho) |
| Bloqueia     | Frontend da Onda 3: "Fazer compra" na lista, linha "CP-0047 · da lista {nome}", aviso "Criada a partir da lista {nome}" |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 10 e 13; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) R-03, R-06; design em [`LINKS.md`](../../../docs/purchasing/figma/LINKS.md) ("Listas de compra 04") e [`REVISOES-ONDA-3.md`](../../../docs/purchasing/figma/REVISOES-ONDA-3.md) |

> **Revisão 1 (2026-12-19):** a recorrência virou **lista de compra** e **não gera rascunho** (decisão 1 do `LINKS.md`). Saíram `POST /recurrences/generate`, `GenerationOut`, o status `expired`, `PURCHASE_EXPIRED`, a expiração do rascunho e a concorrência da geração. Fica só a **origem** da compra (`source_list`). Montar as linhas da Nova compra é **só da tela**, a partir do detalhe da lista (Purchasing 10 §6.7); nenhuma rota nova.

## 1. Objetivo

"Fazer compra" na lista abre a Nova compra montada só na tela (fornecedor da última compra ou o de menor preço; quantidade zerada); nada é gravado até salvar. No **primeiro salvamento** (`POST /purchases`) a compra guarda a **origem** (`source_list_id` e cópia do nome) e as leituras a devolvem.

## 2. Escopo

**Dentro:** `source_list_id` opcional no `POST /purchases` (com a cópia do nome); `source_list` (`id`, `name`) em `PurchaseOut` e `PurchaseListOut`; teste de que o `PATCH` não muda a origem.

**Fora:** montar linhas a partir da lista (só a tela); gerar/expirar/agendar rascunho (não existem); mudar a origem depois ou ligar compra existente a lista; filtro de compras por lista e histórico da lista; a regra "quantidade > 0" da linha **fica** (`ck_purchase_items_quantity_positive`; a Nova compra pede para trocar o 0 antes de salvar, Purchasing 06 D8, caso 17).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/purchasing/schemas/purchases.py` | alterar | `CreatePurchaseRequest.source_list_id`; `PurchaseSourceListOut`; `source_list` nas saídas (§5) |
| `backend/src/modules/purchasing/services/purchases.py` | alterar | `create_purchase` valida e grava a origem (§6.1) |
| `backend/src/modules/purchasing/services/purchase_reads.py` | alterar | `source_list` nas leituras (§6.2) |
| `backend/src/modules/purchasing/database/repository.py` | alterar | `get_purchase_list_for_share(...)` (§6.1) |
| `backend/src/modules/purchasing/errors.py` | alterar | Reaproveita `purchase_list_not_found` (Purchasing 10), com `field="source_list_id"` |
| `backend/tests/modules/purchasing/test_purchase_origin.py` | criar | Casos 01 a 14 |

As colunas novas vêm da própria linha de `purchases` (nenhuma consulta a mais). Sem status novo, o `z.enum` do frontend não quebra; `source_list` é campo novo e opcional.

## 4. Contrato da API

Prefixo `/api/v1/purchasing`; `PurchasingContext` (admin e estoquista; cozinheiro `403 FORBIDDEN_ROLE`).

| Rota | Mudança |
|------|---------|
| `POST /purchases` | Aceita `source_list_id` (opcional). Lista de outra empresa ou inexistente: `404 PURCHASE_LIST_NOT_FOUND`, `field=source_list_id`, nada gravado. Lista **Inativa** é aceita (D2) |
| `PATCH /purchases/{purchase_id}` | **Não** aceita `source_list_id` (`extra="forbid"` → `422`): a origem não muda |
| `GET /purchases` e `GET /purchases/{purchase_id}` | Trazem `source_list` (`null` se a compra não veio de lista) |
| `confirm`, `cancel`, `DELETE`, entrega, Concluir, estornar, corrigir | Sem mudança; a origem acompanha a compra |

Sem código de erro novo (reaproveita `PURCHASE_LIST_NOT_FOUND`, Purchasing 10 §4.6).

## 5. Schemas

- `CreatePurchaseRequest` (Purchasing 02 §5) ganha `source_list_id: uuid | None = None` (só na criação).
- `PurchaseSourceListOut`: `id: uuid | None` (`None` após a exclusão da lista, Purchasing 10 §6.6) e `name: str` (cópia do nome na criação).
- `PurchaseOut` e `PurchaseListOut` ganham `source_list: PurchaseSourceListOut | None`.

## 6. Especificação técnica

### 6.1. Criar com origem (`purchases.create_purchase`)

Com `source_list_id`: lê a lista da empresa com **`FOR KEY SHARE`** (`repository.get_purchase_list_for_share`; a exclusão da lista a trava com `FOR UPDATE` antes de limpar a origem e apagar: as duas começam pela lista, então uma espera a outra, sem deadlock) → inexistente ou de outra empresa → `404 PURCHASE_LIST_NOT_FOUND` (`field=source_list_id`) → grava `source_list_id` e `source_list_name = list.name` (nome **de agora**) junto com o rascunho. Sem `source_list_id`, as duas colunas ficam `NULL`. Lista excluída entre a leitura e o `INSERT` cai na FK composta: o `IntegrityError` vira o mesmo `404` (dentro de `begin_nested`).

### 6.2. Leituras

`source_list = None` se `source_list_name IS NULL`; senão `PurchaseSourceListOut(id=source_list_id, name=source_list_name)`. Renomear a lista **não** muda o nome copiado; excluí-la deixa `id = None` e o nome. O nome copiado vira "CP-0047 · da lista {nome}" e "Criada a partir da lista {nome}".

### 6.3. O que a tela faz (contrato com o frontend)

1. "Fazer compra" navega para a Nova compra levando só o `id` da lista; a tela lê `GET /purchase-lists/{list_id}` (Purchasing 10) ou o cache.
2. Cada insumo **sem** `problem = item_inactive` vira linha local (`item`, `category`, `balance`, `packages`, unidade, **quantidade em branco**); o fornecedor entra só se `problem` é `null` (com `supplier_unavailable`, entra **sem fornecedor** e usa a referência da última compra).
3. Nada é gravado; o aviso "Criada a partir da lista {nome} · ainda não salva" some no primeiro salvamento (`POST /purchases` com `source_list_id`).

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Montar as linhas é só da tela; nenhuma rota nova (o detalhe da lista já traz tudo, `REVISOES-ONDA-3.md` §4 item 3) |
| D2 | A lista Inativa pode ser origem; "Fazer compra" em lista inativa é regra de tela, a API só confere que a lista existe e é da empresa |
| D3 | A origem nasce na criação e não muda (fato do momento da criação, T-02) |
| D4 | Nome copiado na compra: lista renomeada ou excluída não muda o histórico (padrão do nome do fornecedor na linha, Purchasing 01 D6) |
| D5 | Uma lista pode originar várias compras (sem índice único) |
| D6 | Sem status "Expirado" nem `PURCHASE_EXPIRED` (decisão 1 do design); a Purchasing 01 e o `CHECK` de status não mudam |

## 8. Ajustes em outras specs e docs (ao concluir)

[Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (nota: `source_list_id`, `source_list`); `docs/purchasing/ACORDO.md` §4 ("Expirado" e `PURCHASE_EXPIRED` ficam como **cancelados**); `SUMMARY.md`, `CHANGELOG.md`; [índice](../README.md).

## 9. Critérios de aceite

- [x] `POST /purchases` com `source_list_id` grava a origem e a cópia do nome; sem ele, a compra fica sem origem (casos 01 a 03).
- [x] Lista de outra empresa ou inexistente: `404`, nada gravado; lista Inativa aceita (casos 04 a 06).
- [x] O `PATCH` não muda a origem (caso 07).
- [x] As leituras trazem `source_list`, com o nome copiado depois de renomear e `id = null` depois de excluir (casos 08 a 10).
- [x] Mesma lista origina várias compras (caso 11); sem consulta a mais nas listas (caso 12); concorrência com a exclusão da lista sem `500` (caso 13); cozinheiro `403` (caso 14).
- [x] Suíte completa do backend verde.

## 10. Casos de teste

### `test_purchase_origin.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | `POST /purchases` com `source_list_id` de uma lista da empresa | `201`; `source_list={id, name}` com o nome da lista |
| 02 | `POST /purchases` sem `source_list_id` | `201`; `source_list=null` |
| 03 | `POST /purchases` com origem e com linhas | Linhas validadas como sempre; origem gravada na mesma transação |
| 04 | `source_list_id` inexistente | `404 PURCHASE_LIST_NOT_FOUND`, `field=source_list_id`; nenhuma compra gravada; o contador `CP-` não avança |
| 05 | `source_list_id` de uma lista da empresa B | O mesmo do caso 04 (nada vaza) |
| 06 | Lista Inativa como origem | `201` |
| 07 | `PATCH` com `source_list_id` | `422` (campo desconhecido); a origem não muda |
| 08 | `GET /purchases/{purchase_id}` e `GET /purchases` | `source_list` igual nas duas leituras |
| 09 | Renomear a lista depois | A compra continua com o nome antigo |
| 10 | Excluir a lista depois | A compra fica com `source_list={id: null, name}` |
| 11 | Duas compras da mesma lista | As duas aceitas, com códigos diferentes |
| 12 | Lista de compras com 1 e 20 compras, com e sem origem | Mesmo número de consultas |
| 13 | Criar com origem e excluir a lista ao mesmo tempo (`committed_company`) | Ou a compra nasce e a exclusão limpa a origem, ou o `POST` dá `404`; nunca `500` |
| 14 | Cozinheiro em `POST /purchases` | `403 FORBIDDEN_ROLE` (regressão) |

> **Revisão 2 (2026-12-19) — notas da implementação (sem mudar contrato):**
> 1. `get_purchase_list_for_share` trava a lista com `FOR KEY SHARE` **antes** de `build_lines`; com a trava, a lista não some entre a leitura e o `INSERT`, então o `IntegrityError` da FK que o §6.1 previa como rede de segurança não é capturado (não há como acontecer). A concorrência com a exclusão (caso 13) é coberta pela trava: o `DELETE` espera a criação.
> 2. `errors.purchase_list_not_found` ganhou o parâmetro opcional `field` (Purchasing 10 o usava sem campo).
> 3. Caso 13 roda sem monkeypatch de atraso: aceita `201` ou `404` e nunca `500`.
