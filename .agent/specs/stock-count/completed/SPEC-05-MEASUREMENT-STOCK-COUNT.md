# Stock-Count 05 — Medição: parcelas, versão do item, exclusão excepcional e envio

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-25) |
| Camada       | Backend (FastAPI) |
| Dependências | [Stock-Count 04](SPEC-04-EXECUTION-LIFECYCLE-STOCK-COUNT.md), [Inventory 27](../../inventory/completed/SPEC-27-STOCK-COUNT-READS-INVENTORY.md) |
| Bloqueia     | Stock-Count 06 |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO.md) decisões 5, 6, 8, 12, 17, 24, 26, 27 e 28; proposta v2 RF-06, RF-07 e RF-08 |

> **Revisão (2026-12-31) — Stock-Count 71:** com a reabertura do grupo enviado, a mensagem do `ITEM_NOT_EDITABLE` passa a "Este item já foi enviado e não pode ser alterado agora." A antiga dizia que só itens em recontagem podiam mudar.

> **Revisão 3 (2026-12-01) — série da contagem e da etiqueta:** a [Stock-Count 15](./SPEC-15-MARKER-LABELS-STOCK-COUNT.md) muda o salvamento (marco, `restart`, recusa por movimento, parcelas vazias no semi-preparado) e o movimento durante a contagem, que se mede a partir do marco.

> **Revisão 1 (2026-11-25) — sessão de Figma:** (1) **Sem código de grupo** (acordo, decisão 18 revisada): `groups` do `ItemOut` vira `[{id, name}]`. (2) **A tela de medição precisa das unidades e dos fardos do insumo** (achado 5.2): `ItemOut.item` ganha `base_unit` e `packages` (os fardos **ativas**, lidas de `get_item_packages` na hora, não copiadas no congelamento); as unidades aceitas saem da unidade base (`g`: `kg` e `g`; `ml`: `l` e `ml`; `un`: `un`) e a tela as deriva. (3) **Evento `submitted`** gravado no envio (a trilha mostra "Contagem enviada · 15 itens, 1 excluído"; Stock-Count 01, revisão 1). O §4 a §6 valem com essas mudanças; os casos 47 a 50 são novos.

> **Revisão 2 (2026-11-25) — implementação:** (1) **Caso 09:** `0.0005` kg tem quatro casas e o schema do §5 (`decimal_places=3`) o recusa como `422 VALIDATION_ERROR`, como no caso 10; a quantidade que o estoque não representa é testada com `0.5` g → `422 MEASUREMENT_INVALID`. (2) **Exatidão na base:** `is_exact_in_base` não está no `public.py` do `inventory` (o §3 dizia que estava); para não ampliar o contrato de outro módulo além da Inventory 27, a regra (g e ml inteiros, até 3 casas em `un`) está repetida em `services/measurements.py`, com o mesmo efeito. (3) **Mensagens:** "A unidade {u} não combina com o insumo ({base})." (`L` para litro), "Fardo inválido.", "Fardo inativo.", "Use gramas ou mililitros inteiros." e, em `un`, "Use até 3 casas decimais."; `ITEMS_PENDING` traz os nomes em `details` com `field: items`. (4) `excluded.by` é o nome de quem excluiu. (5) **Envio:** fechar as rodadas, mudar a situação e gravar o evento `submitted` ficam num `begin_nested`; o caso 46 simula a falha no evento e confere tudo aberto. (6) **Lista:** a busca casa o nome congelado sem acento ou o SKU sem diferença de caixa; `moved=false` traz os itens sem movimento na rodada viva. (7) As rotas respondem `ItemOpenOut | ItemOut`; o servidor escolhe o aberto só em contagem `open` e `in_progress`. (8) **Fora da lista:** no `conftest.py`, `start_count`, `unit` e `package`. (9) **Travas:** o `PATCH` trava o item e a rodada viva (a mesma trava do envio), e a exclusão trava a execução, para medir, excluir e enviar não se cruzarem.

> **Revisão (2026-12-21) — Stock-Count 50:** nos itens de um cartão, `require_responsible` dá lugar a `require_card_responsible`: só o responsável do cartão do item mede (admin incluído). Itens sem cartão seguem o responsável da execução. Ver [Stock-Count 50](./SPEC-50-COOK-CARD-ACCESS-SUBMIT-STOCK-COUNT.md).

> **Revisão (2026-12-21) — Stock-Count 51:** o envio da execução (`POST .../submit`) vira a finalização do admin: só o admin chama, com todos os cartões enviados (`COUNT_NOT_ALL_CARDS_SENT`); o corte é gravado na primeira finalização. Ver [Stock-Count 51](./SPEC-51-FINALIZE-CARD-RECOUNT-ASSIGN-STOCK-COUNT.md).

---

## 1. Objetivo

Deixar o responsável **medir** (por insumo, uma ou mais **parcelas** físicas, em unidade ou fardo, com zero explícito, controle de versão e salvamento seguro); deixar o admin **excluir** um item de forma excepcional; e **enviar** a contagem para validação, fechando as rodadas e conferindo movimento pelo marcador do livro-razão (decisão 6).

## 2. Escopo

**Dentro:** `GET` da lista e do item; `PATCH` das medições; `POST .../exclude`; `POST /executions/{id}/submit`; `movement_check`; erros; testes.

**Fora:** conferência, diferença, valor, recontagem e validação (06); desfazer exclusão (fora da V1); salvamento offline (acordo §7.2); tela (10).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/routers/items.py` | criar | Rotas dos itens e do envio (§4) |
| `backend/src/modules/stock_count/schemas/items.py` | criar | Requests e `*Out` (§5) |
| `backend/src/modules/stock_count/services/measurements.py` | criar | Salvar medições, excluir item, enviar (§6.1 a §6.3) |
| `backend/src/modules/stock_count/services/movement_check.py` | criar | Compara marcadores (§6.4) |
| `backend/src/modules/stock_count/database/repository.py` | alterar | Itens, rodadas e medições (§6.5) |
| `backend/src/modules/stock_count/errors.py` | alterar | Fábricas de erro (§6.6) |
| `backend/src/main.py` | alterar | `include_router(stock_count_items_router)` |
| `backend/src/modules/stock_count/README.md` | alterar | Resumo das pastas, se mudar |
| `backend/tests/modules/stock_count/test_measurements_api.py` | criar | Casos 01 a 30 |
| `backend/tests/modules/stock_count/test_submit_api.py` | criar | Casos 31 a 46 |

Reaproveitado de `inventory.public`: `to_base` (4 casas), `is_exact_in_base` (g/ml inteiro, até 3 casas em `un`; ver R2), `is_compatible(unit, base)`, `factor_to_base(unit)`, `get_item_packages` (`factor` na unidade base, `is_active`; fardo inativo não aceita medição nova), `get_stock_markers` (o marcador é o `entry_number` da última linha do insumo; a diferença início×envio é desigualdade de inteiros, sem relógio). Quantidade decimal na entrada: `Annotated[Decimal, DecimalText, Field(...)]` (número JSON é recusado). Travar a linha antes de comparar a versão é o padrão do projeto (`lock_item`).

## 4. Contrato da API

Prefixo `/api/v1/stock-count`, `no-store`, `member_dependency`. `{item_id}` é o id do **item da contagem** (`stock_count_items.id`), não o do insumo; `groups[].id` é o do **grupo congelado**.

| Método e rota | Quem | Sucesso | Corpo |
|---------------|------|---------|-------|
| `GET /executions/{execution_id}/items` | admin, estoquista | `200` | `PaginatedResponse[ItemOut]` (ou `ItemOpenOut`, §5) |
| `GET /executions/{execution_id}/items/{item_id}` | admin, estoquista | `200` | `SuccessResponse[ItemOut]` |
| `PATCH /executions/{execution_id}/items/{item_id}` | responsável | `200` | `SuccessResponse[ItemOut]` (o conjunto de parcelas é **substituído**) |
| `POST /executions/{execution_id}/items/{item_id}/exclude` | admin | `200` | `SuccessResponse[ItemOut]` |
| `POST /executions/{execution_id}/submit` | responsável ou admin | `200` | `SuccessResponse[ExecutionOut]` |

**Erros** (além de `EXECUTION_NOT_FOUND`, `EXECUTION_STATUS_INVALID` e `NOT_RESPONSIBLE` da Stock-Count 04):

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `ITEM_NOT_FOUND` | `404` | Item inexistente, de outra execução ou empresa | "Item não encontrado nesta contagem." |
| `ITEM_VERSION_CONFLICT` | `409` | A `version` enviada não é a atual | "Este item foi alterado por outra pessoa. Recarregue para ver o valor atual." |
| `ITEM_EXCLUDED` | `409` | Medir item excluído | "Este item foi excluído da contagem." |
| `ITEM_NOT_EDITABLE` | `409` | Item já enviado e fora de recontagem | "Este item já foi enviado. Só os itens em recontagem podem ser alterados." |
| `MEASUREMENT_INVALID` | `422` | Unidade incompatível, fardo inválido ou inativo, quantidade não representável (`field: measurements.N.quantity`, `.unit` ou `.package_id`) | Texto por caso (§6.1) |
| `ITEMS_PENDING` | `422` | Envio com item sem medição; `details` lista até 20 nomes | "Há itens sem medição. Conte todos ou peça ao administrador para excluir." |
| `ALL_ITEMS_EXCLUDED` | `422` | Envio sem nenhum item contável | "Todos os itens foram excluídos. Cancele a contagem." |
| `VALIDATION_ERROR` | `422` | Corpo fora do schema (lista vazia, mais de 20 parcelas, `unit` e `package_id` juntos ou nenhum) | (do `core`) |

## 5. Schemas (`schemas/items.py`, `extra="forbid"`)

- `MeasurementQuantity = Annotated[Decimal, DecimalText, Field(ge=0, le=99999999.999, decimal_places=3)]` (zero é medição válida e explícita).
- `MeasurementIn`: `quantity`, `unit` (`Unit` ou nulo), `package_id` (ou nulo); exatamente um de `unit` e `package_id`.
- `SaveMeasurementsRequest`: `version` (≥ 1), `measurements` (1 a `MEASUREMENTS_PER_ITEM_MAX`).
- `ExcludeItemRequest`: `version`, `reason` (strip, `REASON_MIN_LENGTH` a `REASON_MAX_LENGTH`).
- `ListItemsQuery(PaginationParams)` (ordem `position`): `group_id` (grupo congelado), `status`, `search` (nome sem acento ou SKU da cópia congelada), `moved`.

| Saída | Campos |
|-------|--------|
| `MeasurementOut` | `id`, `position`, `quantity` (como digitada, 3 casas), `unit` (ou `null`), `package` (`{id, name}` ou `null`), `applied_factor`, `created_by_name`, `created_at` |
| `PackageOut` | `id`, `name`, `factor` (unidades base por fardo, 4 casas) |
| `ItemOut` | `id`, `position`, `item` (`{id, name, sku, category, kind, unit, base_unit, packages}`; cópias do congelamento, `packages` = `list[PackageOut]` só ativos, lidos na hora), `status`, `version`, `groups` (`[{id, name}]`), `measurements`, `total` (soma na unidade de exibição, 3 casas; `null` sem parcelas), `excluded` (`{reason, by, at}` ou `null`), `moved_during_count`, `other_executions` (`[{id, code, status}]`: outras abertas com o mesmo insumo) |
| `ItemOpenOut` | `ItemOut` + `expected` (saldo de referência na unidade de exibição, 3 casas) |

**Contagem cega (decisão 8):** `ItemOpenOut` só sai quando a execução é `open`, está `in_progress` e o chamador é admin ou estoquista. Em qualquer outro caso (inclusive a recontagem de execução cega) o schema é `ItemOut`, que **não tem** `expected`, saldo, custo nem diferença (o campo não existe, não vem `null`).

## 6. Especificação técnica

### 6.1. `PATCH` das medições (`save_measurements`)

1. Execução `in_progress`, senão `EXECUTION_STATUS_INVALID`. Só o **responsável efetivo** mede (decisão 12): quem não é o `responsible_id`, inclusive admin, recebe `NOT_RESPONSIBLE` ("assuma a contagem antes").
2. Trava o item (`FOR UPDATE`): `ITEM_EXCLUDED`; `version` diferente → `ITEM_VERSION_CONFLICT`. A rodada **viva** precisa estar `open`; `submitted` → `ITEM_NOT_EDITABLE`.
3. Valida as parcelas (a primeira falha responde, com `field` na posição): com `unit`, `is_compatible(unit, base_unit)`, senão "A unidade {u} não combina com o insumo ({base})."; fator = `factor_to_base(unit)`. Com `package_id`, precisa estar entre os fardos **do insumo** e **ativo**, senão "Fardo inválido." ou "Fardo inativo."; fator = o `factor` do fardo. `base_quantity = to_base(quantity, fator)`; se `not is_exact_in_base`, "Use gramas ou mililitros inteiros" (ou "até 3 casas" em `un`). Sem arredondamento silencioso (decisão 28).
4. Substitui as parcelas da rodada aberta (apaga e insere com `position` 0..n-1, `applied_factor`, `base_quantity`, `package_name` copiado, `created_by`/`created_by_name`); item `counted`, `version + 1`, `updated_at`; `commit`. O total pode ser zero.
5. Devolve o item. O `409` não traz o valor atual: a tela relê `GET .../items/{item_id}` (decisão 26).

### 6.2. `exclude` (só admin)

Situações `in_progress` e `awaiting_validation`; item já excluído → `200` sem novo evento; `version` confere. Define `status=excluded`, `excluded_at/by/by_name/reason`, `version + 1`; parcelas e rodadas ficam; evento `item_excluded` com `count_item_id`, `reason` e `details={"name": <insumo>}`. O item sai dos totais e do envio.

### 6.3. `submit`

1. `in_progress` (já `awaiting_validation` → `200` com a execução, idempotente). Responsável ou admin.
2. Sem item **contável** (não excluído): `ALL_ITEMS_EXCLUDED`. Item não excluído em `pending`: `ITEMS_PENDING` com os nomes em `details` (até 20).
3. Para as rodadas `open` dos itens contáveis, `movement_check` lê os marcadores atuais; cada rodada recebe `ledger_marker_end`, `moved_during_count = (marcador atual != ledger_marker_start)`, `status = submitted`, `submitted_at = now`. Rodadas já `submitted` ficam como estão.
4. A execução vai a `awaiting_validation` com `submitted_at`; evento `submitted` (`details = {"items": <contáveis>, "excluded": <excluídos>}`); `commit`. Movimento não impede o envio (decisão 6).

### 6.4. `services/movement_check.py`

`check(session, ctx, rounds) -> dict[uuid.UUID, MarkerCheck]`: chama `get_stock_markers` **uma vez** e devolve, por rodada, `MarkerCheck(marker_now, moved)` com `moved = marker_now != round.ledger_marker_start`. Reaproveitada pela validação (06). Insumo sem marcador conta como `moved = True`.

### 6.5. `database/repository.py`

`list_items(execution_id, filters, offset, limit)`, `get_item(..., for_update)`, `get_live_round(count_item_id, for_update)`, `replace_measurements(round_id, rows)`, `groups_of_items(item_ids)`, `other_open_executions(company_id, inventory_item_ids, except_execution_id)`, `count_pending(execution_id)`, `open_rounds_of(execution_id)`. Todas filtram por `company_id`; nenhuma faz `commit`.

### 6.6. `errors.py`

`item_not_found()`, `item_version_conflict()` (`ConflictError`), `item_excluded()`, `item_not_editable()`, `measurement_invalid(message, field)`, `items_pending(names)`, `all_items_excluded()`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `PATCH` substitui o conjunto de parcelas (não `PUT`) | `api-contract` §2 só admite `PUT` no PIN; a tela salva o item inteiro (revisão do acordo §4) |
| D2 | Só o responsável efetivo mede, inclusive o admin | Decisão 12: o admin "assume" antes; a autoria nunca é reescrita |
| D3 | A versão sobe em medir, excluir e (06) recontar | Qualquer escrita invalida a leitura de quem está com a tela aberta |
| D4 | Item enviado só é editável em recontagem | A rodada enviada é a resposta; mudar sem recontar fraudaria o marcador |
| D5 | `expected` só no schema aberto, só durante o preenchimento | O servidor omite o campo (T24) |
| D6 | O `409` de versão não carrega o valor atual | O contrato de erro do `core` não carrega dados |
| D7 | Excluir não apaga parcelas nem rodadas | Preserva o registro (RF-06) e a auditoria |
| D8 | No envio, o movimento marca mas não bloqueia | Decisão 6: sinal de qualidade; o admin decide na validação |

## 8. Ajustes em outras specs e regras

Acordo §4: a rota das medições é `PATCH /executions/{id}/items/{item_id}` (o acordo dizia `PUT .../measurements`); entram `ITEM_NOT_EDITABLE`, `ITEM_EXCLUDED`, `ITEM_NOT_FOUND` e `ALL_ITEMS_EXCLUDED`. Nenhum teste existente quebra.

## 9. Critérios de aceite

- [x] O responsável registra parcelas por unidade e por fardo, inclusive zero; o total e o `applied_factor` batem com a conversão do estoque.
- [x] Quantidade não representável, unidade incompatível e fardo inválida ou inativa são recusadas, sem arredondar.
- [x] A versão impede perda silenciosa: duas escritas com a mesma versão, uma vence e a outra recebe `409`.
- [x] O admin só mede depois de assumir; o estoquista que não é o responsável não mede.
- [x] Exclusão exige admin e justificativa, aparece nos totais e grava o evento.
- [x] O envio bloqueia item pendente e execução sem item contável; marca o movimento por insumo (inclusive o T21).
- [x] Na contagem cega nenhuma resposta traz saldo esperado, custo ou diferença.
- [x] Casos da §10 e suíte completa do backend verdes.

## 10. Casos de teste

**`test_measurements_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Responsável envia uma parcela em kg para insumo em g | `200`, `base_quantity` em g inteiros, `applied_factor` 1000, `total` na unidade de exibição, `status counted`, `version` 2 |
| 02 | Duas parcelas (2 caixas de 5 kg + 500 g) | `total` = 10,5 kg; `position` 0 e 1 |
| 03 | Parcela por fardo do insumo | `package` com nome, `applied_factor` = fator do fardo |
| 04 | Zero explícito | `200`, item `counted`, `total` 0 |
| 05 | `unit` e `package_id` juntos; nenhum dos dois | `422 VALIDATION_ERROR` |
| 06 | Unidade de volume em insumo de peso | `422 MEASUREMENT_INVALID`, `field: measurements.0.unit` |
| 07 | Fardo de outro insumo; fardo inexistente | `422 MEASUREMENT_INVALID` (`measurements.0.package_id`) |
| 08 | Fardo inativo | `422 MEASUREMENT_INVALID` |
| 09 | `0.0005` kg (0,5 g) | `422 MEASUREMENT_INVALID` (quantidade não representável) |
| 10 | Insumo em `un` com `1.25` | `200`; com `1.2345` → `422 VALIDATION_ERROR` (mais de 3 casas) |
| 11 | Quantidade negativa; número JSON em vez de texto | `422 VALIDATION_ERROR` |
| 12 | Lista vazia; 21 parcelas | `422 VALIDATION_ERROR` |
| 13 | `version` atrasada | `409 ITEM_VERSION_CONFLICT`; nada gravado |
| 14 | Duas escritas simultâneas com a mesma `version` (duas sessões) | Uma `200`, a outra `409` |
| 15 | Mesmo usuário, duas abas, a segunda com versão velha | `409`; ao reler, vê o valor da primeira |
| 16 | Admin que não é o responsável mede | `403 NOT_RESPONSIBLE` |
| 17 | Depois de `assign` ao admin, ele mede | `200`; `created_by_name` é o do admin; parcelas anteriores mantêm o autor original em outra rodada |
| 18 | Estoquista que não é o responsável mede | `403 NOT_RESPONSIBLE` |
| 19 | Execução `draft`, `awaiting_validation`, `completed`, `cancelled` | `409 EXECUTION_STATUS_INVALID` |
| 20 | Item excluído | `409 ITEM_EXCLUDED` |
| 21 | Item com rodada `submitted` (execução voltou a `in_progress` por recontagem) | `409 ITEM_NOT_EDITABLE` |
| 22 | Substituir parcelas | As antigas somem, as novas entram; a rodada continua uma só |
| 23 | Item de outra execução ou de outra empresa | `404 ITEM_NOT_FOUND` |
| 24 | Contagem cega: `GET` de itens e de um item | Sem a chave `expected`, nem saldo, custo ou diferença em nenhum nível do JSON |
| 25 | Contagem aberta: `GET` durante o preenchimento | `expected` na unidade de exibição |
| 26 | `GET` filtrado por `group_id`, `status`, `search` (sem acento e por SKU) e `moved` | Filtros certos; `groups[]` com o grupo congelado |
| 27 | Insumo que também está em outra contagem aberta | `other_executions` traz o código dela |
| 28 | Insumo renomeado no estoque depois do congelamento | O item mostra o nome congelado |
| 29 | Cozinheiro em qualquer rota | `403 FORBIDDEN_ROLE` |
| 30 | Empresa B em itens da A | `404` |

**`test_submit_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 31 | `exclude` pelo admin com motivo | `200`, `status excluded`, `excluded.by`, `version + 1`, evento `item_excluded` com o nome |
| 32 | `exclude` por estoquista | `403 FORBIDDEN_ROLE` |
| 33 | `exclude` com motivo curto; `version` velha | `422 VALIDATION_ERROR`; `409 ITEM_VERSION_CONFLICT` |
| 34 | `exclude` repetido | `200`, nenhum evento novo |
| 35 | `exclude` em `awaiting_validation` | `200` |
| 36 | Parcelas e rodada de item excluído | Continuam no banco |
| 37 | `submit` com todos os itens medidos | `200 awaiting_validation`, `submitted_at`, rodadas `submitted` com `ledger_marker_end` |
| 38 | `submit` com um item `pending` | `422 ITEMS_PENDING` com o nome em `details` |
| 39 | `submit` com item pendente que foi excluído | `200` |
| 40 | `submit` com todos os itens excluídos | `422 ALL_ITEMS_EXCLUDED` |
| 41 | `submit` repetido | `200`, mesma execução, nenhuma rodada alterada |
| 42 | `submit` por estoquista que não é o responsável; pelo admin | `403 NOT_RESPONSIBLE`; `200` |
| 43 | Movimento no insumo entre o início e o envio | `moved_during_count` verdadeiro naquele item e falso nos demais |
| 44 | Entrada de 2 kg e saída de 2 kg entre o início e o envio (saldo igual) | `moved_during_count` verdadeiro (T21) |
| 45 | Envio de `draft`, `completed`, `cancelled` | `409 EXECUTION_STATUS_INVALID` |
| 46 | Falha ao fechar a última rodada (simulada em `begin_nested`) | Nenhuma rodada fechada, execução ainda `in_progress` |
| 47 | `item.packages` de um insumo com duas fardos ativas e uma inativa | Só as duas ativas, com `id`, `name` e `factor`; `item.base_unit` correto |
| 48 | Fardo criada depois do congelamento | Aparece em `item.packages` (leitura na hora); a unidade e o nome do insumo continuam os congelados |
| 49 | `submit` com 15 itens e 1 excluído | Evento `submitted` com `items` 14 e `excluded` 1; repetir o envio não grava outro |
| 50 | `ItemOut.groups` | Só `id` e `name`, sem `code` |
