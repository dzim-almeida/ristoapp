# Stock-Count 06 — Conferência, recontagem, validação, contagem corretiva e trilha

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-25) |
| Camada       | Backend (FastAPI) |
| Dependências | [Stock-Count 05](SPEC-05-MEASUREMENT-STOCK-COUNT.md), [Inventory 27](../../inventory/completed/SPEC-27-STOCK-COUNT-READS-INVENTORY.md) |
| Bloqueia     | Stock-Count 11, Stock-Count 12 |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO.md) decisões 1, 3, 6, 7, 8, 13, 14, 29, 30, 31 e 33; proposta v2 RF-09 a RF-12 |

> **Revisão (2026-12-21) — remodelagem da contagem:** a [Stock-Count 49](./SPEC-49-NAME-CARD-RESPONSIBLE-ROUTINE-ARCHIVE-STOCK-COUNT.md) exige `name` no corpo de `POST /executions/{id}/corrections`.

> **Revisão 5 (2026-12-02) — série da contagem e da etiqueta:** a [Stock-Count 16](./SPEC-16-VALIDATE-AND-WRITE-OFF-STOCK-COUNT.md) faz a validação **gravar no livro-razão**, tudo ou nada. O corpo de `POST .../validate` passa a ser `purchases_attested`, `causes`, `accepted_surpluses` e `found_labels`; sai `accepted_moved_item_ids` e o erro `MOVED_ITEMS_NOT_ACKNOWLEDGED` (o movimento durante a contagem agora é pendência de recontagem ou aviso). As causas perdem `unlogged_entry` e `count_error` (decisão 53 da baixa). O resumo ganha `labels_missing` e `items_without_difference`, e o resultado ganha `written_quantity`, `written_value` e `surplus_status`. A frase "a validação nunca escreve no livro-razão" deixa de valer.

> **Revisão 4 (2026-12-01) — série da contagem e da etiqueta:** a [Stock-Count 15](./SPEC-15-MARKER-LABELS-STOCK-COUNT.md) muda o resultado e a acurácia, comparados com o marco e, no semi-preparado, com as etiquetas.

> **Revisão 1 (2026-11-25) — sessão de Figma:** (1) **O estoquista não vê valores em R$ nem custo** (achado 6.1; acordo, decisão 13 esclarecida): `GET /result` e `/result/summary` têm dois formatos, como a contagem cega; o do estoquista **não tem** `estimated_value`, `cost_missing`, `shortage_value`, `surplus_value`, `net_value` nem `items_without_cost`, e o filtro `divergence=no_cost` lhe responde `422 RESULT_FILTER_NOT_ALLOWED`. Ele continua vendo esperado, físico, diferença, percentual e acuracidade. O caso 16 muda; os casos 63 a 67 são novos. (2) **Causa em lista fechada** (acordo, decisão 34; Stock-Count 01, revisão 1): `CauseIn.cause` é um `CauseCode` (`breakage`, `waste`, `unlogged_consumption`, `unlogged_entry`, `count_error`, `unidentified`); `ResultItemOut.cause` devolve o código; o rótulo é da tela. (3) **`ResultSummaryOut`** ganha `shortage_count` e `surplus_count` (a tela mostra "3 itens" nas faltas e "1 item" nas sobras e "2 faltas e 1 sobra" ao estoquista). (4) **`GET /result` lista só os itens contados**; os excluídos saem do bloco "Itens excluídos" da tela, lido de `GET /executions/{id}/items?status=excluded` (Stock-Count 05). (5) **`ExecutionListOut.accuracy`** (Stock-Count 04), para a coluna Acurácia do histórico da rotina e para a lista de execuções. (6) A trilha ganha os eventos `started` e `submitted`. O §4 a §7 e os casos valem com essas mudanças; os casos 68 a 72 são novos.

> **Revisão 2 (2026-11-25) — implementação:** (1) **Caso 20 × Revisão 1 (4):** o caso 20 ainda pedia o item excluído em `/result` com `expected` e `physical` nulos; pela Revisão 1 e pelo caso 67, `/result` lista só os contados. O caso 20 confere que o excluído fica de fora e aparece em `GET .../items?status=excluded`. (2) **Caso 41 × caso 58:** o 41 pedia `RECOUNT_NOT_ALLOWED` para recontar numa execução `completed`; o 58 (imutabilidade) pede `EXECUTION_STATUS_INVALID` para toda escrita depois de concluída. Vale o 58 para `completed` e `cancelled` (o mesmo código em todas as rotas de escrita, decisão 7); `RECOUNT_NOT_ALLOWED` fica para item excluído, item sem rodada enviada e execução em rascunho. (3) **Resultado:** os filtros e a paginação correm sobre as linhas lidas numa consulta só (item, rodada viva e soma das parcelas); a execução tem no máximo 1.000 itens. A busca casa nome congelado ou SKU sem acento. (4) **Trilha:** `record_event` grava `created_at` com o relógio da aplicação, para manter a ordem de eventos da mesma transação; a lista vem do mais novo ao mais antigo. (5) **Validação:** a causa de item excluído ou de outra contagem responde `CAUSE_ITEM_INVALID` antes da conferência do movimento; `MOVED_ITEMS_NOT_ACKNOWLEDGED` traz os nomes em `details` (`field: accepted_moved_item_ids`); `details.accepted_moved` do evento `validated` conta os itens movidos (todos aceitos). (6) **Correção:** a original fica travada (`FOR UPDATE`) enquanto a correção nasce; um id que não é item não excluído da original é `SELECTION_INVALID`; a corrida no índice único vira `ALREADY_CORRECTED`. (7) `ExecutionListOut.accuracy` é `null` antes de `awaiting_validation`. (8) **Fora da lista:** no `conftest.py`, `save_parts` e `counted`.

---

## 1. Objetivo

Mostrar ao admin (e ao estoquista, depois do envio) a **divergência** de cada item contra o saldo de referência, deixá-lo **pedir recontagem**, **validar** a contagem (conclusão imutável e sem efeito no saldo), abrir uma **contagem corretiva** vinculada e consultar a **trilha** e as rodadas. Nenhuma rota desta spec escreve no livro-razão (decisão 1).

## 2. Escopo

**Dentro do escopo**
- `GET /executions/{id}/result` (itens) e `/result/summary` (totais); `GET .../items/{item_id}/lots` (leitura); `POST .../items/{item_id}/recount`; `POST /executions/{id}/validate`; `POST /executions/{id}/corrections`; `GET /executions/{id}/events`; `GET .../items/{item_id}/rounds`; cálculo da divergência; erros; testes.

**Fora do escopo**
- Qualquer escrita de estoque, estorno ou aprovação com ajuste (acordo §7.1); o atalho "Ajustar estoque" (é frontend: Transactions 19 e Stock-Count 12); exportação (acordo §7.2); tolerâncias (acordo §7.2).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/routers/executions.py` | alterar | Rotas de resultado, validação, correção, trilha (§4) |
| `backend/src/modules/stock_count/routers/items.py` | alterar | Rotas de recontagem, rodadas e lotes (§4) |
| `backend/src/modules/stock_count/schemas/results.py` | criar | `*Out` da conferência e requests (§5) |
| `backend/src/modules/stock_count/services/divergence.py` | criar | Funções puras do cálculo (§6.1) |
| `backend/src/modules/stock_count/services/review.py` | criar | Resultado, totais, lotes, rodadas e trilha (§6.2) |
| `backend/src/modules/stock_count/services/recount.py` | criar | Pedir recontagem (§6.3) |
| `backend/src/modules/stock_count/services/validation.py` | criar | Validar e corrigir (§6.4, §6.5) |
| `backend/src/modules/stock_count/database/repository.py` | alterar | Consultas de resultado, rodadas e eventos (§6.6) |
| `backend/src/modules/stock_count/errors.py` | alterar | Fábricas de erro (§6.7) |
| `backend/src/modules/stock_count/README.md` | alterar | Resumo das pastas, se mudar |
| `backend/tests/modules/stock_count/test_divergence.py` | criar | Casos 01 a 14 (funções puras) |
| `backend/tests/modules/stock_count/test_review_api.py` | criar | Casos 15 a 34 |
| `backend/tests/modules/stock_count/test_validation_api.py` | criar | Casos 35 a 62 |

Conferido no código (2026-11-24):
- Dinheiro e quantidades: custo médio por unidade base com 8 casas (`StockItemInfo.average_cost`, `valuation.py`), `MONEY_PLACES = 0.01` (`inventory/constants.py:15`), `to_display` com 3 casas (`units.py:39`) e `round_half_up` em `valuation.py`. O módulo reaproveita as funções públicas de unidade; o arredondamento de dinheiro usa `Decimal.quantize(..., ROUND_HALF_UP)` com `Decimal("0.01")` (a constante do estoque não é pública).
- Lotes de leitura: `list_lots(session, ctx, ListLotsQuery(item_id=...))` devolve `(list[LotListOut], total)` e já é público (`inventory/public.py`; `services/lots.py:557-577`), ordenado por validade (PVPS).
- Estorno em Movimentações recusa linha com origem (`movements.py:412`) e a Contagem não grava linha nenhuma: nada nesta spec toca a tabela `stock_movements`.
- Reautenticação por senha existe (`verify_user_password`), mas **não** é usada aqui: validar não mexe em estoque, então basta o papel de admin (D4).
- Eventos só de inserção: `services/events.record_event` (Stock-Count 04).
- O cozinheiro nunca chega aqui: `member_dependency` em todos os routers.

## 4. Contrato da API

Prefixo `/api/v1/stock-count`, `no-store`, `member_dependency`.

| Método e rota | Quem | Sucesso | Corpo |
|---------------|------|---------|-------|
| `GET /executions/{execution_id}/result/summary` | admin, estoquista | `200` | `SuccessResponse[ResultSummaryOut]` |
| `GET /executions/{execution_id}/result` | admin, estoquista | `200` | `PaginatedResponse[ResultItemOut]` |
| `GET /executions/{execution_id}/items/{item_id}/lots` | admin, estoquista | `200` | `SuccessResponse[list[LotListOut]]` (só leitura) |
| `GET /executions/{execution_id}/items/{item_id}/rounds` | admin | `200` | `SuccessResponse[list[RoundOut]]` |
| `POST /executions/{execution_id}/items/{item_id}/recount` | admin | `200` | `SuccessResponse[ItemOut]` |
| `POST /executions/{execution_id}/validate` | admin | `200` | `SuccessResponse[ExecutionOut]` |
| `POST /executions/{execution_id}/corrections` | admin | `201` | `SuccessResponse[ExecutionOut]` (nova `draft`, ou `in_progress` com `start`) |
| `GET /executions/{execution_id}/events` | admin, estoquista | `200` | `PaginatedResponse[EventOut]` |

`/result/summary` é declarada antes de `/result` por clareza; as duas têm sufixo fixo e não colidem com `/{item_id}`.

**Erros** (além dos já definidos):

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `RESULT_NOT_AVAILABLE` | `409` | Resultado pedido antes do envio (execução `draft`, `in_progress` ou `cancelled` sem envio) | "O resultado só aparece depois que a contagem é enviada." |
| `RESULT_FILTER_NOT_ALLOWED` | `422` | O estoquista pede `divergence=no_cost` (`field: divergence`) | "Este filtro não está disponível para o seu perfil." |
| `RECOUNT_NOT_ALLOWED` | `409` | Item sem rodada enviada, excluído, ou execução fora de `in_progress`/`awaiting_validation` | "Este item não pode ser recontado agora." |
| `RECOUNT_RESPONSIBLE_INVALID` | `422` | `responsible_id` inexistente, inativo ou cozinheiro (`field: responsible_id`) | "Escolha um responsável ativo (administrador ou estoquista)." |
| `MOVED_ITEMS_NOT_ACKNOWLEDGED` | `409` | Há item com movimento durante a contagem fora de `accepted_moved_item_ids`; `details` lista até 20 nomes | "Há itens com movimento durante a contagem. Aceite-os ou peça recontagem." |
| `CAUSE_ITEM_INVALID` | `422` | Causa informada para item excluído ou de outra contagem (`field: causes`) | "Causa informada para um item que não faz parte do resultado." |
| `ALREADY_CORRECTED` | `409` | A contagem já tem uma correção ativa | "Esta contagem já foi corrigida por {código}." |
| `CORRECTION_NOT_ALLOWED` | `409` | Corrigir uma contagem que não está `completed` | "Só uma contagem concluída pode ser corrigida." |
| `ALL_ITEMS_EXCLUDED`, `ITEMS_PENDING` | `422` | Validar sem item contável ou com item sem medição | (da Stock-Count 05) |

## 5. Schemas (`schemas/results.py`, `extra="forbid"`)

```python
class RecountRequest(BaseModel):
    version: int = Field(ge=1)
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=REASON_MIN_LENGTH, max_length=REASON_MAX_LENGTH)]
    responsible_id: uuid.UUID | None = None      # default: the execution's responsible

class CauseIn(BaseModel):
    item_id: uuid.UUID                           # the count item
    cause: CauseCode                             # breakage, waste, unlogged_consumption, unlogged_entry, count_error, unidentified

class ValidateRequest(BaseModel):
    accepted_moved_item_ids: list[uuid.UUID] = []
    causes: Annotated[list[CauseIn], Field(max_length=EXECUTION_ITEMS_MAX)] = []

class CorrectionRequest(BaseModel):
    item_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=EXECUTION_ITEMS_MAX)] | None = None  # count items of the original; default: every non-excluded one
    responsible_id: uuid.UUID | None = None      # admin only creates, so any valid member
    modality: Modality | None = None
    instructions: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=TEXT_MAX_LENGTH)] = None
    start: bool = False

class ResultQuery(PaginationParams):             # order: position
    group_id: uuid.UUID | None = None
    divergence: Literal["all", "shortage", "surplus", "zero", "moved", "no_cost"] = "all"
    search: SearchText | None = None
```

Saídas (`*Out`):

| Schema | Campos |
|--------|--------|
| `ResultItemReadOut` (estoquista) | `id`, `position`, `item` (`{id, name, sku, category, kind, unit}`), `groups` (`[{id, name}]`), `expected` (display), `physical` (display), `difference` (display, assinada), `percent` (2 casas, `null` se esperado = 0), `moved_during_count`, `round_number`, `recount_count`, `cause` (`CauseCode` ou `null`) |
| `ResultItemOut` (admin) | `ResultItemReadOut` + `estimated_value` (R$, 2 casas, assinado, `null` sem custo) e `cost_missing`. Só itens contados: o item excluído não entra |
| `ResultSummaryReadOut` (estoquista) | `items_total`, `items_counted`, `items_excluded`, `items_with_difference`, `shortage_count`, `surplus_count`, `accuracy` (%, 2 casas, `null` sem item contado), `moved_items` |
| `ResultSummaryOut` (admin) | `ResultSummaryReadOut` + `shortage_value`, `surplus_value`, `net_value` (R$, assinados), `items_without_cost` |
| `RoundOut` | `number`, `kind`, `status`, `reference_balance` (display), `reference_taken_at`, `moved_during_count`, `requested_by_name`, `request_reason`, `started_at`, `submitted_at`, `measurements: list[MeasurementOut]` |
| `EventOut` | `id`, `event_type` (`started` · `submitted` · `assigned` · `item_excluded` · `recount_requested` · `validated` · `cancelled` · `day_cancelled`), `item` (`{id, name}` ou `null`), `actor_name`, `reason`, `details`, `created_at` |

A `ExecutionListOut` (Stock-Count 04) ganha `accuracy` (a mesma conta do resumo; `null` fora de `awaiting_validation` e `completed`), para os dois papéis.

`ItemOut`, `ExecutionOut`, `MeasurementOut` e `LotListOut` vêm das Stock-Count 04 e 05 e da Inventory 17. Sem `company_id`.

## 6. Especificação técnica

### 6.1. `services/divergence.py` (funções puras, `Decimal`)

Todas em **unidade base**; a conversão para exibição é feita fora, por `to_display`.

```python
def difference(physical_base: Decimal, expected_base: Decimal) -> Decimal:        # physical − expected (decision 29)
def percent(difference_base: Decimal, expected_base: Decimal) -> Decimal | None:  # None when expected == 0; difference / expected × 100, 2 places, half up
def estimated_value(difference_base: Decimal, average_cost: Decimal | None) -> Decimal | None:  # None without cost; difference × cost per base unit, 2 places, half up
def accuracy(counted: int, with_difference: int) -> Decimal | None:               # (counted − with_difference) / counted × 100, 2 places; None when counted == 0
```

Sem tolerância: qualquer diferença diferente de zero é divergência (decisão 29). `shortage_value` soma os valores negativos, `surplus_value` os positivos e `net_value` os dois; itens sem custo ficam fora das somas e entram em `items_without_cost` (custo ausente nunca vira zero, decisão 28).

### 6.2. `services/review.py`

- `get_result(session, ctx, execution_id, query)` e `get_summary`: situação `awaiting_validation` ou `completed`, senão `RESULT_NOT_AVAILABLE`. Cada item usa a **rodada viva** (a `submitted`, a mais nova): `expected = reference_balance`, `physical = soma das base_quantity`, `average_cost = reference_average_cost`. Filtros no SQL; `divergence` filtra por sinal da diferença, `moved` e `no_cost`. **O formato depende do papel:** o admin recebe `ResultItemOut` e `ResultSummaryOut`; o estoquista, `ResultItemReadOut` e `ResultSummaryReadOut`, sem nenhum campo de valor ou custo (o servidor monta o schema certo, como na contagem cega da Stock-Count 05). A lista traz só os itens `counted`; o resumo conta todos (`items_total`) e separa os excluídos.
- `list_lots(session, ctx, execution_id, item_id)`: insumo `semi_prepared` → `inventory.public.list_lots(ListLotsQuery(item_id=<insumo>, page_size=100))`; insumo `raw` → `[]`. Só leitura, sem comparação (decisão 5).
- `list_rounds(...)` (só admin): todas as rodadas do item, da mais nova à mais antiga, com as parcelas.
- `list_events(...)`: eventos da execução, do mais novo ao mais antigo, paginados.

### 6.3. `services/recount.py` (`request_recount`, só admin)

1. Execução em `awaiting_validation` ou `in_progress`; item não excluído **com rodada `submitted`** e `version` conferida; senão `RECOUNT_NOT_ALLOWED` ou `ITEM_VERSION_CONFLICT`.
2. `responsible_id`, se veio e difere do atual, é validado (`RECOUNT_RESPONSIBLE_INVALID`) e **reatribui a execução** (mesmo efeito do `assign`, com evento `assigned`) antes da recontagem (D2).
3. A rodada viva vira `superseded`; nasce a rodada `number + 1` (`kind=recount`, `status=open`, `requested_by`, `request_reason`) com **nova referência**: `get_stock_markers` do insumo grava `reference_balance`, `reference_average_cost` e `ledger_marker_start` de agora; o item volta a `pending`, `version + 1`.
4. A execução vai (ou continua) em `in_progress`; evento `recount_requested` com `count_item_id`, `reason` e `details = {"round": <nº novo>, "responsible": <nome>}`; `commit`. Na execução cega, a nova rodada nunca mostra diferença nem saldo (Stock-Count 05, schema `ItemOut`).
5. As parcelas da rodada anterior continuam consultáveis (`/rounds`); o executor refaz **todo** o conjunto do item (nenhuma soma com a anterior).

### 6.4. `services/validation.py` (`validate`, só admin)

1. Trava a execução; situação `awaiting_validation` (se já `completed`, devolve a execução com `200`, idempotente, T15).
2. Sem item contável: `ALL_ITEMS_EXCLUDED`; qualquer item não excluído `pending`: `ITEMS_PENDING`.
3. Reavalia o movimento de **todas** as rodadas vivas contra o estoque **agora** (`movement_check`), atualizando `ledger_marker_end` e `moved_during_count`. Os itens com `moved_during_count` verdadeiro precisam estar todos em `accepted_moved_item_ids`; senão `MOVED_ITEMS_NOT_ACKNOWLEDGED` e **nada é gravado**. Ids aceitos que não estão movidos são ignorados.
4. `causes` só para itens contados (`CAUSE_ITEM_INVALID` nos demais); grava o `CauseCode` em cada um; a causa é opcional e `unidentified` é a "Não identificada" (decisão 30). Um código fora da lista é `VALIDATION_ERROR`.
5. Execução `completed`, com `validated_at`, `validated_by` e `validated_by_name`; evento `validated` com `details = {"accepted_moved": <n>, "items": <n>}`; `commit`. A partir daqui nenhuma rota de escrita aceita a execução (`EXECUTION_STATUS_INVALID`): ela é imutável (decisão 7).

### 6.5. `services/validation.py` (`create_correction`, só admin)

1. A original precisa estar `completed` (`CORRECTION_NOT_ALLOWED`) e sem correção ativa (`ALREADY_CORRECTED` com o código; a corrida cai em `uq_stock_count_executions_correction`).
2. `item_ids` (itens da contagem original, não excluídos) ou, se omitido, todos os não excluídos; um id que não é da original: `SELECTION_INVALID`.
3. Cria uma execução **avulsa** (`scope=items`, `corrects_execution_id = original`) pelo mesmo caminho da Stock-Count 04 (`create_ad_hoc` com a lista dos **insumos** correspondentes, inativos pulados e contados; `SELECTION_EMPTY` se nada sobra), com o responsável, a modalidade e as instruções do corpo (padrão: o admin, `blind`). A original **não muda**; passa a mostrar `corrected_by`.

### 6.6. `database/repository.py`

`list_result_rows(execution_id, filters, offset, limit)` (item + rodada viva + soma das parcelas, uma consulta), `result_totals(execution_id)`, `get_rounds_of_item`, `supersede_round`, `add_round`, `list_events`, `get_correction_of`, `moved_rounds(execution_id)`. Toda função filtra por `company_id`; nenhuma faz `commit`.

### 6.7. `errors.py`

`result_not_available()`, `recount_not_allowed()`, `recount_responsible_invalid()`, `moved_items_not_acknowledged(names)`, `cause_item_invalid()`, `already_corrected(code)`, `correction_not_allowed()`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O resultado só existe de `awaiting_validation` em diante, para qualquer papel e modalidade | A contagem cega não mostra diferença enquanto se mede (decisão 8); a recontagem devolve a execução a `in_progress` e fecha o resultado de novo |
| D2 | O "responsável" da recontagem é o da execução; informar outro **reatribui a execução** | A decisão 30 diz "motivo e responsável"; como só o responsável da execução mede (decisão 12), reatribuir mantém uma regra só. Confirmada pelo usuário em 2026-11-24 |
| D3 | A validação exige aceitar **explicitamente** os itens movidos (`accepted_moved_item_ids`) | A decisão 6 diz que o admin "aceita ou pede recontagem"; um campo explícito torna o aceite auditável e testável (T04, T21). Confirmada pelo usuário em 2026-11-24 |
| D4 | Validar e corrigir não pedem senha | Nenhum efeito no estoque (decisão 1); o estorno com senha do acordo original saiu junto da conciliação |
| D5 | A correção sempre é nova execução avulsa vinculada; a original não muda | Decisão 7; a restrição única parcial garante uma correção ativa |
| D6 | Percentual, valor e acurácia calculados no servidor, com `Decimal` e meio para cima | Decisão 29 e RNF-04; o frontend só formata |
| D7 | O resultado usa a referência **da rodada viva** (inclusive de recontagem) | A recontagem refaz a referência (decisão 6); compará-la com o saldo antigo esconderia a falta original |
| D8 | Itens sem custo ficam fora das somas e são contados à parte | Custo ausente não vira zero (decisão 28) |
| D9 | O resultado do estoquista é outro schema, sem os campos de valor | Decisão do usuário em 2026-11-25 (decisão 13): valores em R$ só do admin; o servidor omite, não esconde (padrão da contagem cega) |
| D10 | A causa é um código de lista fechada, o rótulo é da tela | A tela é um seletor (tela 21); o código serve a relatórios futuros de CMV e não muda com o texto. Confirmada pelo usuário em 2026-11-25 (era texto livre) |
| D11 | `GET /result` lista só os itens contados | Os excluídos aparecem à parte e ficam fora dos totais (decisão 24); paginar os dois juntos misturaria o que entra na conta |

## 8. Ajustes em outras specs e regras

- **Revisão do acordo §4:** `/result` e `/result/summary`, `/items/{id}/lots`, `/items/{id}/rounds`, `/items/{id}/recount` (o acordo listava `.../recount` sob "Itens") e `/events` ficam como acima; `MOVED_ITEMS_NOT_ACKNOWLEDGED`, `RECOUNT_*`, `CORRECTION_NOT_ALLOWED`, `CAUSE_ITEM_INVALID`, `RESULT_NOT_AVAILABLE` entram; `ALREADY_CORRECTED` já constava.
- **Testes existentes:** nenhum quebra.
- Stock-Count 04: `assign` já aceita `awaiting_validation` (D7 dela), que a recontagem usa.

## 9. Critérios de aceite

- [x] O resultado traz esperado, físico, diferença, percentual e valor estimado corretos, com custo ausente sinalizado e fora das somas; faltas, sobras e líquido separados; acurácia sem tolerância.
- [x] A recontagem preserva as rodadas anteriores, refaz a referência, devolve só o item afetado e não mostra diferença na execução cega.
- [x] A validação exige aceitar os itens movidos, grava as causas opcionais e torna a execução imutável; repetir devolve a mesma.
- [x] A correção cria uma execução avulsa vinculada, uma só ativa por contagem, sem alterar a original.
- [x] Nenhuma rota desta spec escreve em `stock_movements` ou em qualquer tabela de outro módulo.
- [x] Casos da §10 e suíte completa do backend verdes.

## 10. Casos de teste

**`test_divergence.py`** (puros)

| # | Caso | Esperado |
|---|------|----------|
| 01 | `difference(8000, 10000)` e `difference(13000, 12000)` | −2000 e +1000 |
| 02 | `percent(-2000, 10000)` | −20,00 |
| 03 | `percent(500, 0)` | `None` |
| 04 | `percent(1, 3)` | 33,33 (meio para cima) |
| 05 | `estimated_value(-2000, Decimal("0.08"))` (R$ 80/kg) | −160,00 |
| 06 | `estimated_value(1000, Decimal("0.04"))` | 40,00 |
| 07 | `estimated_value(-1, None)` | `None` |
| 08 | `estimated_value` com custo de 8 casas e arredondamento de centavo | Meio para cima, 2 casas |
| 09 | `accuracy(3, 2)`; `accuracy(3, 0)`; `accuracy(0, 0)` | 33,33; 100,00; `None` |
| 10 | Exemplo do acordo: carne −160, queijo +40, arroz 0 | Faltas −160, sobras +40, líquido −120, acurácia 33,33 |
| 11 | Diferença zero | `difference` 0; `estimated_value` 0,00; não é divergência |
| 12 | Diferença minúscula (0,0001 em base) | É divergência (sem tolerância) |
| 13 | Diferença negativa com custo zero | Valor 0,00 (custo zero é custo, não ausente) |
| 14 | Quantidades com 4 casas | Sem perda de precisão antes do arredondamento final |

**`test_review_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 15 | `GET /result` com a execução em `in_progress` | `409 RESULT_NOT_AVAILABLE` |
| 16 | `GET /result` em `awaiting_validation` (admin e estoquista) | `200` nos dois; mesmos itens, esperado, físico e diferença; só o admin recebe valores (ver 63) |
| 17 | Item faltante: esperado 10 kg, contado 8 kg, custo R$ 80/kg | `difference` −2,000, `percent` −20,00, `estimated_value` −160,00 |
| 18 | Item com esperado 0 e físico positivo | `percent` `null`; valor só se há custo |
| 19 | Item sem custo | `cost_missing` verdadeiro, `estimated_value` `null` |
| 20 | Item excluído | `expected` e `physical` `null`; `excluded` preenchido |
| 21 | `GET /result/summary` com faltas, sobras e zero | Totais separados, líquido e acurácia certos |
| 22 | Itens sem custo ficam fora das somas | `items_without_cost` conta; somas não os incluem |
| 23 | Filtros `divergence=shortage`, `surplus`, `zero`, `moved`, `no_cost`; `search`; `group_id` | Cada um certo |
| 24 | Quantidade na unidade de exibição do insumo (kg) | Três casas |
| 25 | Item contado por fardo | `physical` soma na base e converte |
| 26 | Resultado usa a referência da rodada de recontagem | Compara com o saldo da nova referência |
| 27 | `GET /items/{id}/lots` de semi-preparado com dois lotes | Lotes por validade, como `list_lots` |
| 28 | `GET /items/{id}/lots` de insumo bruto | `[]` |
| 29 | `GET /items/{id}/rounds` pelo admin; pelo estoquista | `200` com todas as rodadas; `403 FORBIDDEN_ROLE` |
| 30 | `GET /events` | Eventos do mais novo ao mais antigo, paginados, com autor e motivo |
| 31 | Contagem cega: nenhuma resposta de itens (Stock-Count 05) traz saldo, custo ou diferença, mas `/result` traz depois do envio | Verificado nos dois momentos |
| 32 | Cozinheiro em qualquer rota | `403 FORBIDDEN_ROLE` |
| 33 | Empresa B lendo resultado, lotes, rodadas e eventos da A | `404` |
| 34 | Nenhuma rota desta spec grava em `stock_movements` | Contagem de linhas do livro igual antes e depois de tudo |

**`test_validation_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 35 | Recontagem de um item enviado, motivo válido | `200`, rodada 1 `superseded`, rodada 2 `open` com `recount`, item `pending`, `version + 1`, execução `in_progress`, evento `recount_requested` |
| 36 | A nova rodada tem referência nova | `ledger_marker_start` e saldo atuais, não os da rodada 1 |
| 37 | Os outros itens continuam `counted` e a execução só pede o recontado | Progresso certo |
| 38 | O responsável refaz todo o conjunto do item | Parcelas novas; as antigas só em `/rounds` |
| 39 | Recontagem com `responsible_id` de outro estoquista | Execução reatribuída (evento `assigned`) |
| 40 | `responsible_id` cozinheiro ou inativo | `422 RECOUNT_RESPONSIBLE_INVALID` |
| 41 | Recontagem de item excluído, sem rodada enviada, ou em execução `completed` | `409 RECOUNT_NOT_ALLOWED` |
| 42 | `version` velha | `409 ITEM_VERSION_CONFLICT` |
| 43 | Recontar um segundo item com a execução já `in_progress` | `200` |
| 44 | Na execução cega, `ItemOut` da recontagem | Sem saldo nem diferença |
| 45 | Estoquista pede recontagem | `403 FORBIDDEN_ROLE` |
| 46 | Validar com tudo medido e sem movimento | `200 completed`, `validated_by_name`, evento `validated` |
| 47 | Validar com item movido sem aceitar | `409 MOVED_ITEMS_NOT_ACKNOWLEDGED` com o nome; nada gravado |
| 48 | Validar aceitando o item movido | `200` |
| 49 | Movimento **depois do envio** e antes da validação | O marcador é reavaliado: `409` até aceitar |
| 50 | Entrada e saída que voltam ao mesmo saldo (T21) | Detectado como movido |
| 51 | Validar com causas (`breakage` e `unidentified`) | `cause` gravada como código por item; causa para item excluído → `422 CAUSE_ITEM_INVALID`; código fora da lista → `422 VALIDATION_ERROR` |
| 52 | Validar sem causas | `200`; `cause` `null` |
| 53 | Validar repetido (resposta perdida, T15) | `200`, mesma execução, nenhum evento novo |
| 54 | Duas validações simultâneas | Uma grava, a outra recebe a mesma execução ou `409`; um só evento |
| 55 | Validar sem item contável; com item pendente | `422 ALL_ITEMS_EXCLUDED`; `422 ITEMS_PENDING` |
| 56 | Validar fora de `awaiting_validation` | `409 EXECUTION_STATUS_INVALID` |
| 57 | Estoquista tenta validar via API (T16) | `403 FORBIDDEN_ROLE`; nenhuma mudança |
| 58 | Depois de `completed`, medir, excluir, recontar, enviar, atribuir e cancelar | `409 EXECUTION_STATUS_INVALID` em todos (imutável) |
| 59 | Corrigir uma `completed` com os itens padrão | `201` avulsa `draft`, `scope=items`, `corrects` com o código da original, itens não excluídos |
| 60 | Corrigir com `item_ids` de um subconjunto; com id de outra contagem | Só o subconjunto; `422 SELECTION_INVALID` |
| 61 | Segunda correção ativa; correção cancelada e nova | `409 ALREADY_CORRECTED` com o código; a nova passa |
| 62 | Corrigir uma contagem `awaiting_validation` | `409 CORRECTION_NOT_ALLOWED` |
| 63 | Estoquista lê `/result` e `/result/summary`; admin lê os mesmos | Estoquista: nenhum `estimated_value`, `cost_missing`, `shortage_value`, `surplus_value`, `net_value` nem `items_without_cost` em nenhum nível do JSON; admin: todos presentes |
| 64 | `accuracy`, `shortage_count`, `surplus_count`, `items_with_difference` para o estoquista | Presentes e iguais aos do admin |
| 65 | Estoquista com `divergence=no_cost` | `422 RESULT_FILTER_NOT_ALLOWED` |
| 66 | Resumo com 2 faltas, 1 sobra e 11 sem diferença em 14 contados e 1 excluído | `shortage_count` 2, `surplus_count` 1, `items_counted` 14, `items_excluded` 1, `accuracy` 78,57 |
| 67 | `GET /result` com 15 itens (1 excluído) | `meta.total_items` 14; o excluído só aparece em `GET /executions/{id}/items?status=excluded` |
| 68 | `ExecutionListOut.accuracy` em `completed`, `awaiting_validation` e `in_progress` | Valor, valor, `null`; igual para admin e estoquista |
| 69 | `GET /events` de uma execução com início, envio, exclusão, recontagem e validação | Cinco eventos, do mais novo ao mais antigo, com `started` e `submitted` e seus `details` |
| 70 | `ResultItemOut.cause` depois de validar | O código gravado (ou `null`) |
| 71 | `GET /result` antes do envio pelo estoquista | `409 RESULT_NOT_AVAILABLE` |
| 72 | Texto de `RESULT_FILTER_NOT_ALLOWED` e de `MOVED_ITEMS_NOT_ACKNOWLEDGED` | Os textos do §4 |

> **Revisão 3 (2026-11-26), correções do usuário ([Stock-Count 14](./SPEC-14-FRONT-CORRECTIONS-STOCK-COUNT.md), itens 1 e 2):** o evento `started` guarda também `details.responsible` (nome de quem conta quando a contagem inicia; eventos antigos não têm a chave). `GET .../items/{item_id}/lots` deixa de devolver os lotes esgotados (`depleted`, saldo zero): lê por situação (`valid`, `expiring`, `expired`) pelo `ListLotsQuery` do Inventory e devolve na ordem PVPS. Testes: `test_occurrences_api.py::test_started_event`, `test_validation_api.py::test_the_trail` e `test_review_api.py::test_lots_without_the_depleted`.

> **Revisão (2026-12-21) — Stock-Count 51:** a recontagem reabre o cartão do item e, com `responsible_id`, reatribui só esse cartão (o responsável da execução muda apenas para item sem cartão, D2); o aviso `recounted_after_cut` sai. Ver [Stock-Count 51](./SPEC-51-FINALIZE-CARD-RECOUNT-ASSIGN-STOCK-COUNT.md).
