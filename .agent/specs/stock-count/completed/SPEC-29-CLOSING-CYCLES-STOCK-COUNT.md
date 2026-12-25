# Stock-Count 29 — Fechamento de ciclo e contagem tardia

> **Revisão 2 (2026-12-06) — decisão do usuário sobre o caso 23 e o `downgrade`:** (1) o caso 23 foi conferido com a decisão 169 do acordo (Revisão 9): o fechamento considera os insumos ativos mais os inativos com saldo (regra 150), e a composição dos grupos (decisão 16) **não muda**. O código já está de acordo: `covers_all` e a composição de `scope = all` e de rotina `all_items` usam `list_countable_item_ids`. O caso 24 e uma asserção nova mostram que o fechamento por `scope = all` exige o inativo com saldo; o item 1 e o item 5 da Revisão 1 ficam como limite conhecido, sem pendência. (2) O `downgrade -1` e o caso 22 ficam **não verificados**, e o usuário aceita isso.

> **Revisão 1 (2026-12-06) — o que a implementação decidiu ou desviou:**
> 1. **Caso 23 (divergência, aguardando o usuário):** a composição por grupos, categorias e itens **nunca traz o insumo inativo**, mesmo com saldo (decisão 16, `_from_ids` pula e conta em `skipped_inactive`; testado desde a Stock-Count 04). Logo, uma seleção por grupos não cobre os insumos contáveis quando existe um inativo com saldo (150): só `scope = all` e a rotina `all_items` o trazem. O caso 23 foi escrito com os grupos que cobrem todos os insumos ativos e **nenhum inativo com saldo**; o caso 24 mostra o outro lado (com o inativo com saldo, os mesmos grupos dão `regular`, e `scope = all`, `closing`). Para o caso 23 valer como está escrito, é preciso decidir se o grupo passa a trazer o inativo com saldo: muda a decisão 16 e o `skipped_inactive` da prévia. Não alterado.
> 2. **`covers_all`:** além da função da spec (que recebe a `Composition`), existe `covers_all_ids`, que recebe os ids dos insumos. O início usa a segunda, porque o rascunho só tem os itens congelados (caso 25).
> 3. **`CHECK late_consistent`:** as duas regras do §6.1 (`kind = 'late'` se e só se há `closing_execution_id`; e `closing_execution_id <> id`) estão numa só constraint.
> 4. **Migração, preenchimento:** a spec manda marcar `closing` toda contagem `scope = 'all'` ou de rotina `all_items`. Dados antigos podiam ter **mais de um fechamento aberto** na mesma empresa, o que o índice único novo recusaria: só o aberto mais antigo de cada empresa fica `closing`; os outros abertos ficam `regular`. Os concluídos ficam todos `closing`.
> 5. **Insumo inativo com saldo na tardia:** a tardia nasce por `create_ad_hoc` com `scope = 'items'`, que pula insumo inativo. Um fechamento que exigiu um inativo com saldo (`scope = all`) e o deixou sem medição não consegue ter a tardia dele (`SELECTION_EMPTY` se for o único). Mesma raiz do item 1.
> 6. **Testes:** `test_closings_api.py` tem 24 testes (os casos 01 a 20 e 23 a 25 e o filtro `kind`); `test_closings_migration.py` tem os casos 21 e 22 e roda só com `TEST_DB=local`. O `purge_stock_count` do `conftest.py` apaga `stock_count_closing_items` e desfaz `closing_execution_id`.
> 7. **Verificação do `downgrade`:** o classificador de permissões da sessão recusou o `downgrade -1` (a ação do caso 22 e a do critério de aceite da migração), mesmo com a autorização do usuário na tarefa. O `upgrade` foi verificado com dados (caso 21, num banco de rascunho) e `alembic check` não acusa diferença; o `downgrade` e o caso 22 ficam **não verificados**.

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-06) |
| Camada       | Backend (FastAPI) + migração |
| Dependências | Inventory 37; Stock-Count 16, 17 e 25 (concluídas) |
| Bloqueia     | Stock-Count 30, Stock-Count 31, Stock-Count 32 |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 136, 142 a 145, 150 e D7 (Revisão 7); [ADR-003](../../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.1, §4 e §8 (3 e 4); [planejamento do CMV](../../../docs/stock-count/archive/PLANEJAMENTO-CMV.md) §12.2, §13 e §9 (T7, T10, T11); respostas do usuário de 2026-12-06: Q1A (aplicada), Q9A (aplicada) |

> **Revisão 4 (2026-12-23) — Troca de unidade ([Stock-Count 44](./SPEC-44-ITEM-REPLACEMENT-STOCK-COUNT.md)):** o insumo antigo e o novo contam como um só no ciclo, com o nome e a unidade do mais novo. As linhas `unit_change` não entram em nenhuma parte do CMV.

> **Revisão (2026-12-21) — remodelagem da contagem:** a [Stock-Count 49](./SPEC-49-NAME-CARD-RESPONSIBLE-ROUTINE-ARCHIVE-STOCK-COUNT.md) exige `name` no corpo de `POST /executions/{id}/late-counts`.

> **Revisão 3 (2026-12-13) — grupos que contam no CMV ([Stock-Count 36](./SPEC-36-CMV-CLOSING-CYCLES-STOCK-COUNT.md)):** a cobertura e os itens do fechamento passam a seguir os insumos dos grupos que contam no CMV (`covers_cmv*`, `record_closing(required=...)`); `covers_all*` foram renomeadas.

> **Revisão (2026-12-21) — Stock-Count 51:** o corte do fechamento é a primeira finalização pelo admin (204), e não o primeiro envio; a conta do livro (diferença a partir do marco do item, datada no corte) não muda. Ver [Stock-Count 51](./SPEC-51-FINALIZE-CARD-RECOUNT-ASSIGN-STOCK-COUNT.md).

---

## 1. Objetivo

Dar ao sistema a noção de **fechamento**: a contagem de todos os insumos ativos que separa um ciclo do seguinte (142). **Qualquer** contagem que cubra todos os insumos ativos fecha o ciclo, em qualquer dia; a segunda-feira é a rotina de referência (resposta Q1A, 2026-12-06, registrada na 142). O corte é o primeiro envio (144, já no código). A contagem **parcial** atualiza o estoque com a data dela e não fecha ciclo (143, D7). O insumo que ficou sem medição no fechamento deixa o ciclo **incompleto**, aparece como pendência sem bloquear a validação, e uma **contagem tardia**, gravada com a data do fechamento, completa o ciclo (145).

Esta spec grava a estrutura do fechamento (quais insumos ele exige e quem mediu cada um), que é o snapshot proposto na ADR-003 §8 (4). Os valores do ciclo são lidos do livro na Stock-Count 30.

## 2. Escopo

**Dentro do escopo**
- Tipo da contagem: `closing` (fechamento), `regular` (parcial ou corretiva) e `late` (tardia, ligada a um fechamento).
- Insumos exigidos por fechamento e quem mediu cada um (tabela nova).
- Rota da contagem tardia; validação dela com a data do corte do fechamento.
- Pendência não bloqueante "sem medição no fechamento".
- Efeito do estorno (Stock-Count 17) de um fechamento e de uma tardia.
- Um fechamento aberto por vez na empresa.

**Fora do escopo**
- CMV por ciclo, relatório e "revisado em": Stock-Count 30.
- Etiqueta não lida, pote irregular e etiqueta usada achada: Stock-Count 31.
- Telas: Stock-Count 32.
- Exigir a segunda-feira: a rotina "Todos os insumos" semanal na segunda é a referência, configurada pelo cliente; o sistema aceita o fechamento em qualquer dia (Q1A; D1).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/database/model.py` | alterar | `ExecutionKind`; colunas `kind` e `closing_execution_id`; índices; `StockCountClosingItem` (§6.1) |
| `backend/alembic/versions/<rev>_stock_count_closing_cycles.py` | criar | Migração nova com preenchimento dos dados existentes (§6.1), `down_revision` = `76c98ea50f7d` |
| `backend/src/modules/stock_count/database/repository.py` | alterar | Leituras e gravações de §6.3 a §6.7 |
| `backend/src/modules/stock_count/services/executions.py` | alterar | Tipo na criação (§6.2) e na saída (§6.8); `closing` na prévia |
| `backend/src/modules/stock_count/services/composition.py` | alterar | `covers_all` (§6.2) |
| `backend/src/modules/stock_count/services/closings.py` | criar | Fechamento, tardia e estorno (§6.4 a §6.7) |
| `backend/src/modules/stock_count/services/validation.py` | alterar | Chama `closings` e passa o corte do fechamento na tardia (§6.6) |
| `backend/src/modules/stock_count/services/reversal.py` | alterar | Chama `closings.on_reversal` (§6.7) |
| `backend/src/modules/stock_count/services/write_off.py` | alterar | `missing_at_closing` no plano (§6.4) |
| `backend/src/modules/stock_count/schemas/executions.py` | alterar | `kind`, `closing`, `closing_missing_items`; filtro `kind` em `ListExecutionsQuery`; `PreviewOut.closing` |
| `backend/src/modules/stock_count/schemas/results.py` | alterar | `LateCountRequest` (ao lado de `CorrectionRequest`); `PendingsOut.missing_at_closing` e `PendingsOut.closing` |
| `backend/src/modules/stock_count/routers/executions.py` | alterar | `POST /executions/{id}/late-counts` |
| `backend/src/modules/stock_count/errors.py` | alterar | Erros de §4 |
| `backend/src/modules/stock_count/README.md` | alterar | `services/closings` na linha de `services/` |
| `backend/tests/modules/stock_count/test_closings_api.py` | criar | §10, casos 01 a 20 e 23 a 25 |
| `backend/tests/modules/stock_count/test_closings_migration.py` | criar | §10, casos 21 e 22 |

**Testes existentes conferidos:** nenhum quebra. `ExecutionOut` só ganha campos; o corte e a completude seguem como estão (D7).

## 4. Contrato da API

Prefixo `/api/v1/stock-count`, sem cache. Papéis como hoje (admin e estoquista entram; o cozinheiro recebe `403 FORBIDDEN_ROLE`).

> **Contrato aprovado (Q9A, 2026-12-06):** as mudanças de contrato desta seção estão aprovadas pelo usuário, como listadas na tabela "Endpoints da série" do índice do `stock-count`.

| Rota | Papéis | O que muda |
|------|--------|------------|
| `POST /executions/preview` | admin, estoquista | `closing`: a seleção cobre todos os insumos contáveis (§6.2) |
| `POST /executions` (avulsa) | admin, estoquista | Seleção que cobre todos os insumos contáveis (`scope=all` ou não) cria um fechamento (D1). Iniciar com outro fechamento aberto: `409 CLOSING_ALREADY_OPEN` |
| `POST /routines/{id}/occurrences` | admin, estoquista | Rotina com `all_items`, ou com grupos que cobrem todos os insumos contáveis, inicia um fechamento. Mesmo erro |
| `GET /executions` | admin, estoquista | Filtro opcional `kind` (`closing`, `regular`, `late`) |
| `GET /executions/{id}` e listas | admin, estoquista | `kind`, `closing` e `closing_missing_items` (§5) |
| `POST /executions/{id}/late-counts` | admin | **Nova.** Cria a contagem tardia de um fechamento (§6.5). `201` com `ExecutionOut` |
| `GET /executions/{id}/pendings` | admin | `missing_at_closing` e `closing` (§5) |
| `POST /executions/{id}/validate` | admin | Na tardia, as linhas levam a data do corte do fechamento (§6.6) |
| `POST /executions/{id}/reversal` | admin | Sem mudança no corpo; efeito no fechamento (§6.7) |

**Erros novos**

| Código | Status | Mensagem (tela) | Quando |
|--------|--------|-----------------|--------|
| `CLOSING_ALREADY_OPEN` | 409 | "Já há um fechamento em andamento ({code}). Termine ou cancele antes de iniciar outro." | Iniciar fechamento com outro em andamento ou aguardando validação |
| `LATE_COUNT_NOT_ALLOWED` | 409 | "Só um fechamento concluído, sem outro fechamento iniciado depois, aceita contagem tardia." | A contagem não é fechamento, não está concluída ou já há fechamento iniciado depois do corte dela |
| `LATE_COUNT_ALREADY_OPEN` | 409 | "Já há uma contagem tardia aberta para este fechamento ({code})." | Outra tardia do mesmo fechamento em rascunho, andamento ou aguardando validação |
| `LATE_ITEM_COUNTED_AFTER` | 409 | "Estes insumos já foram contados depois do fechamento. A contagem tardia não vale para eles." | Na criação ou na validação, um insumo tem contagem validada e não estornada com marco depois do corte do fechamento. `details` com os nomes |
| `SELECTION_INVALID` (existente) | 422 | Como hoje | `item_ids` com insumo que não falta no fechamento |

## 5. Schemas

```python
class ExecutionKind(StrEnum):
    CLOSING = "closing"  # every item, closes a cycle (count decisions 142 and 144)
    REGULAR = "regular"  # partial or corrective: updates the stock, never closes a cycle (143)
    LATE = "late"  # an item missed by a closing, dated at its cut (145)


class LateCountRequest(BaseModel):
    """Same fields as CorrectionRequest (schemas/results.py), next to it."""

    model_config = ConfigDict(extra="forbid")

    # Count items of the closing that miss a measurement; default: every one of them
    item_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=EXECUTION_ITEMS_MAX)] | None = None
    responsible_id: uuid.UUID | None = None
    modality: Modality | None = None
    instructions: Instructions = None
    start: bool = False
```

`ExecutionListOut` ganha:

```python
    kind: ExecutionKind
    closing: CodeRefOut | None  # the closing a late count completes
    closing_missing_items: int | None  # closings only, after the validation: items still unmeasured
```

`PreviewOut` ganha `closing: bool` (a seleção cobre todos os insumos contáveis: a contagem será um fechamento).

`PendingsOut` ganha:

```python
    missing_at_closing: list[RefOut]  # closing only: excluded items, never blocking (145)
    closing: CodeRefOut | None  # late count only: the closing it completes
```

## 6. Especificação técnica

### 6.1. Model e migração

- `stock_count_executions.kind` `String(10)` NOT NULL, `server_default 'regular'`, `CHECK kind IN (...)`.
- `stock_count_executions.closing_execution_id` FK para a própria tabela, `RESTRICT`, nulo. `CHECK (kind = 'late') = (closing_execution_id IS NOT NULL)` e `closing_execution_id <> id`.
- Índice único parcial `uq_stock_count_executions_open_closing` em `company_id` onde `kind = 'closing' AND status IN ('in_progress', 'awaiting_validation')` (D4).
- Índice único parcial `uq_stock_count_executions_open_late` em `closing_execution_id` onde `closing_execution_id IS NOT NULL AND status IN ('draft', 'in_progress', 'awaiting_validation')`.
- Tabela `stock_count_closing_items` (`UUIDPrimaryKeyMixin`, `TenantMixin`): `closing_execution_id` (FK, `RESTRICT`), `count_item_id` (FK do item da contagem de fechamento, `RESTRICT`), `item_id` (FK `inventory_items`, `RESTRICT`), `measured_by_execution_id` (FK, nulo), `UniqueConstraint(closing_execution_id, item_id)`, índice `(company_id, item_id)`.
- **Preenchimento:** `kind = 'closing'` para `scope = 'all'` e para ocorrências de rotina com `all_items`; o resto `regular`. Para cada fechamento concluído, uma linha por item da composição: contado e não estornado → `measured_by_execution_id` = a própria contagem; excluído ou estornado → nulo. O `downgrade` apaga a tabela, os índices e as colunas.

### 6.2. Tipo na criação (D1; Q1A)

```python
async def covers_all(session: AsyncSession, ctx: SecurityContext, composition: Composition) -> bool:
    """Count decision 142 (Q1A): a count of every countable item closes a cycle, whatever its scope
    and day. Countable: the active items and the inactive ones with a balance (150)."""
    countable = await list_countable_item_ids(session, ctx, limit=EXECUTION_ITEMS_MAX + 1)
    return set(countable) <= {item.id for item in composition.items}
```

- Ao iniciar uma avulsa (inclusive a corretiva) ou uma ocorrência de rotina: `covers_all` → `closing`; senão, `regular`. `scope == "all"` e a rotina `all_items` dão sempre `closing`, porque a composição deles é a contável inteira.
- Rascunho avulso: o tipo é calculado ao iniciar, não ao salvar o rascunho; a prévia mostra `closing` com a composição de agora.
- A tardia nasce só pela rota de §6.5, com `kind = 'late'` e `scope = 'items'`.
- A composição do fechamento já atende à 150 sem mudança: `_of_all` usa `list_countable_item_ids`, que traz os ativos e os inativos com saldo (`or_(is_active, balance > 0)`). Acima de 1.000 insumos, o início continua recusado com `COUNT_TOO_MANY_ITEMS` (136; P25 com o cliente).

### 6.3. Um fechamento aberto por vez (D4)

Antes de iniciar (avulsa com `start` ou ocorrência), procurar fechamento da empresa em `in_progress` ou `awaiting_validation`; havendo, `CLOSING_ALREADY_OPEN` com o código dele. O índice de §6.1 cobre a corrida: o `IntegrityError` dele vira o mesmo erro.

### 6.4. Validação do fechamento

Em `validation.validate`, depois de `post_stock_count` e antes do commit, `closings.record_closing` grava uma linha por item da composição (D2): contado → `measured_by_execution_id` = o fechamento; excluído → nulo. `write_off.plan` devolve `missing_at_closing` (os excluídos) e `get_pendings` mostra a lista, que nunca bloqueia.

### 6.5. Criar a contagem tardia

`closings.create_late_count(session, ctx, closing_id, body)`, só admin:

1. Trava o fechamento (`for_update`). Não é `closing`, não está `completed`, ou existe outro `closing` com `started_at` depois do corte dele, fora de `cancelled`: `LATE_COUNT_NOT_ALLOWED`.
2. Itens: os da composição do fechamento sem medição (`measured_by_execution_id` nulo). `item_ids` com item fora dessa lista: `SELECTION_INVALID` (`field = "item_ids"`).
3. Insumo com contagem validada, não estornada, com marco depois do corte do fechamento: `LATE_ITEM_COUNTED_AFTER` (D3).
4. Cria pela `create_ad_hoc` com `scope = "items"`, `kind = 'late'` e `closing_execution_id`. Tardia aberta para o mesmo fechamento: `LATE_COUNT_ALREADY_OPEN` (pelo índice de §6.1).

### 6.6. Validar a tardia

Mesmo fluxo da Stock-Count 16, com três diferenças:

```python
cut_at = closing.cut if execution.kind == ExecutionKind.LATE else execution.cut
```

- `post_stock_count(..., cut_at=cut_at)`: as linhas entram na data do corte do fechamento (145). O marco de cada item continua o da tardia, e `last_counted_at` recebe esse marco (Inventory 28).
- Antes de gravar, refaz as checagens 1 e 3 de §6.5 (outro fechamento iniciado; insumo contado depois), com o fechamento travado. Falhou: nada é gravado.
- Depois de gravar, `closings.record_late` põe `measured_by_execution_id` = a tardia nos itens contados dela.

### 6.7. Estorno (Stock-Count 17)

`closings.on_reversal(execution)`: fechamento estornado → zera `measured_by_execution_id` das linhas que ele mediu; tardia estornada → zera as linhas que ela mediu. O fechamento continua sendo a fronteira do ciclo, agora incompleto, até uma tardia medir de novo (D5; T5). Uma tardia já validada **não** impede estornar o fechamento: ela mediu itens que o fechamento excluiu, e `later_counts` (`repository.py:1199`) só olha os itens que a contagem estornada contou. As linhas da tardia ficam, e os itens dela continuam medidos.

### 6.8. Saída

`closing_missing_items` = linhas do fechamento sem medição, numa consulta por página (agrupada). `closing` da tardia: código e id do fechamento.

### 6.9. Parcial datada na própria contagem (D7)

Já é o comportamento: `post_stock_count` recebe o corte da própria contagem. Esta spec só acrescenta o teste (caso 13).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Fechamento = qualquer contagem cuja composição, ao iniciar, cobre todos os insumos contáveis (`covers_all`), em qualquer dia | Resposta Q1A do usuário (2026-12-06), registrada na decisão 142: "qualquer contagem completa de todos os insumos ativos fecha o ciclo, em qualquer dia"; a segunda-feira é a rotina de referência |
| D2 | Os insumos exigidos são os da composição do fechamento, congelada ao iniciar; excluído = sem medição | A 136 calcula a composição ao iniciar. O insumo criado depois entra no fechamento seguinte, com o saldo do livro |
| D3 | A tardia só vale antes de outro fechamento começar e para insumo não contado depois do corte | Depois disso a medição já não reconstrói o saldo do fechamento |
| D4 | Um fechamento aberto por empresa; uma tardia aberta por fechamento | Dois fechamentos em paralelo criariam um ciclo de minutos |
| D5 | Fechamento estornado continua fronteira, com os insumos sem medição | O ciclo fica incompleto e some do relatório até a tardia; o "revisado em" vem na Stock-Count 30 |
| D6 | A migração classifica as contagens que já existem | Sem isso o histórico ficaria sem fechamento |
| D7 | `completeness` e `missing_items` da execução ficam como estão | A Visão Geral (R19) e a Inventory 32 usam; o CMV passa a usar só os fechamentos |

## 8. Ajustes em outras specs

- **Stock-Count 16** (concluída): nota de revisão "na contagem tardia, a validação grava com o corte do fechamento (Stock-Count 29 §6.6)".
- **Stock-Count 17** (concluída): nota de revisão "o estorno de fechamento e de tardia mexe em `stock_count_closing_items` (Stock-Count 29 §6.7)".
- **Stock-Count 25** (concluída): nota de revisão "a rotina 'Todos os insumos' inicia fechamentos (Stock-Count 29 D1)".

## 9. Critérios de aceite

- [x] Toda contagem que cobre todos os insumos contáveis ao iniciar é fechamento, em qualquer dia e escopo; as demais, `regular`; a prévia avisa.
- [x] Segundo fechamento aberto é recusado, inclusive na corrida.
- [x] A validação do fechamento grava os insumos exigidos e quem mediu; os excluídos aparecem como pendência que não bloqueia.
- [x] A tardia só nasce para itens sem medição, antes de outro fechamento, e grava com a data do corte do fechamento.
- [x] Estorno de fechamento ou de tardia volta os insumos a "sem medição".
- [x] Parcial grava com a data do próprio corte.
- [~] Migração sobe e classifica os dados existentes (caso 21 verificado); o `downgrade -1` (caso 22) ficou **não verificado**: recusado pelo classificador da sessão (Revisão 1, item 7).
- [x] Nada de outra empresa entra; suíte completa e `check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/stock_count/test_closings_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Avulsa `scope=all` iniciada | `kind = closing` |
| 02 | Avulsa por grupos, categorias e itens que não cobrem todos os insumos; corretiva de parte dos itens | `kind = regular` |
| 03 | Ocorrência de rotina `all_items` e de rotina por grupos | `closing` e `regular` |
| 04 | Iniciar fechamento com outro em andamento | `409 CLOSING_ALREADY_OPEN` com o código do aberto |
| 05 | Dois inícios de fechamento em paralelo | Um `201`, um `409 CLOSING_ALREADY_OPEN` |
| 06 | Fechamento com 3 insumos, 1 excluído, validado | 3 linhas em `stock_count_closing_items`, 1 sem medição; `closing_missing_items = 1` |
| 07 | Pendências do fechamento do caso 06 | `missing_at_closing` com o excluído; validar não pede nada para ele |
| 08 | Tardia sem `item_ids` | `201`, `kind = late`, `closing` = o fechamento, itens = os sem medição |
| 09 | Tardia com item já medido no fechamento | `422 SELECTION_INVALID` |
| 10 | Tardia de contagem `regular`; de fechamento ainda aguardando validação | `409 LATE_COUNT_NOT_ALLOWED` |
| 11 | Tardia depois de outro fechamento iniciado | `409 LATE_COUNT_NOT_ALLOWED` |
| 12 | Segunda tardia aberta do mesmo fechamento | `409 LATE_COUNT_ALREADY_OPEN` |
| 13 | Parcial validada no dia 5 (D7) | Linhas com `effective_at` = corte da parcial |
| 14 | Exemplo do planejamento §12.2: queijo excluído no fechamento do dia 8, tardia no dia 9 com 50 kg | Linha de −8 kg com `effective_at` = corte do dia 8; `closing_missing_items = 0` |
| 15 | Insumo contado numa parcial validada depois do corte do fechamento, e a tardia dele | `409 LATE_ITEM_COUNTED_AFTER`, na criação e na validação |
| 16 | Tardia aberta e outro fechamento iniciado antes de validar a tardia | Validar a tardia: `409 LATE_COUNT_NOT_ALLOWED`, nada gravado |
| 17 | Estorno do fechamento validado (sem tardia) | Linhas dele sem medição; `closing_missing_items` = todos |
| 18 | Estorno da tardia | O item volta a "sem medição"; o fechamento continua |
| 19 | Estorno do fechamento com tardia validada depois | `200`; os itens do fechamento ficam sem medição; o item da tardia continua medido, com as linhas dela |
| 20 | Estoquista cria tardia; dados de outra empresa | `403`; `404 EXECUTION_NOT_FOUND` |

**`tests/modules/stock_count/test_closings_migration.py`**

| # | Caso | Esperado |
|---|------|----------|
| 21 | Banco com avulsa `all` concluída, uma estornada e uma por grupos; `upgrade` | `closing` com as linhas de medição (a estornada sem medição); a por grupos `regular` |
| 22 | `downgrade -1` | Tabela, índices e colunas removidos; dados das execuções intactos |

**`tests/modules/stock_count/test_closings_api.py`** (Q1A, acrescentados em 2026-12-06)

| # | Caso | Esperado |
|---|------|----------|
| 23 | Avulsa por grupos que, juntos, têm todos os insumos contáveis (um inativo com saldo incluído), iniciada numa quinta-feira | Prévia com `closing = true`; iniciada como `closing` |
| 24 | A mesma seleção sem o inativo com saldo | Prévia com `closing = false`; `regular` |
| 25 | Rascunho salvo com todos os insumos; um insumo novo é criado antes de iniciar | Ao iniciar, `regular` (a composição já não cobre todos) |
