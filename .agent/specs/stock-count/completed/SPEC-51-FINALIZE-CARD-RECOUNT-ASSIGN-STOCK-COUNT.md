# Stock-Count 51 — Finalização pelo admin, corte na finalização, recontagem e reatribuição por cartão

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-21) |
| Camada       | Backend (FastAPI) |
| Dependências | [Stock-Count 50](./SPEC-50-COOK-CARD-ACCESS-SUBMIT-STOCK-COUNT.md) (acesso e envio por cartão), [Stock-Count 49](./SPEC-49-NAME-CARD-RESPONSIBLE-ROUTINE-ARCHIVE-STOCK-COUNT.md) |
| Bloqueia     | Stock-Count 52 (abertura com responsável em cada cartão) |
| Referência   | [Acordo da remodelagem](../../../docs/stock-count/ACORDO-REMODELAGEM-CONTAGEM.md) decisões **189** (D3: cancelar e finalizar com o admin), **193**, **195**, **196**, **204**; [ADR-004](../../../docs/stock-count/adr/ADR-004-REMODELAGEM-CONTAGEM.md) §2.3 (itens 2, 4 e 5) e §2.6, Q7; decisões 119 e 144 do [acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md). Sem frame |

> **Revisão (2026-12-30):** a finalização aceita um corpo opcional com o último dia de vendas do fechamento ([Stock-Count 59](./SPEC-59-LAST-SALES-DAY-STOCK-COUNT.md) §4.1). Sem corpo, nada muda.

> **Revisão (2026-12-31):** nos textos de tela, "cartão" passa a ser "grupo" (a parte da contagem que alguém mede e envia). Identificadores, códigos `CARD_*`, rotas e contrato não mudam.

---

## 1. Objetivo

1. **Finalização pelo admin** (193): `POST /executions/{id}/submit` passa a ser a finalização. Só o admin chama. Com cartões, só passa com **todos** enviados.
2. **Corte na finalização** (204): o corte da contagem é gravado na primeira finalização, e não mais no primeiro envio.
3. **Recontagem por cartão** (195): a recontagem reabre o cartão do item e, com outro responsável, reatribui o cartão, e não a execução inteira.
4. **Reatribuição de cartão** (196): rota nova `POST /executions/{id}/cards/{card_id}/assign`, só do admin. O admin assume com o próprio id, e o cartão pode ir para um cozinheiro.
5. **Cancelar fica com o admin** (189, resposta do usuário ao D3).

## 2. Escopo

**Dentro do escopo**
- Finalização: só admin, todos os cartões enviados, corte gravado na primeira finalização.
- O aviso `recounted_after_cut` (decisão 119) sai: com o corte na finalização, toda recontagem pedida na conferência vem depois do corte, e o livro já leva a medição ao corte (§6.2).
- Recontagem: reabre o cartão do item (limpa o envio) e reatribui o cartão quando vier `responsible_id`.
- Rota de reatribuição de cartão e o papel cozinheiro como responsável de cartão.
- `reassign` da execução deixa de levar os cartões (desfaz a D4 da Stock-Count 49).
- Cancelar: só admin.

**Fora do escopo**
- Escolha do responsável de cada cartão na abertura (199), a parcial por grupo de insumo e item único, e a contagem sem cartão: **Stock-Count 52**. Até lá, contagem por itens ou categorias segue sem cartão e é finalizada pelo admin, como qualquer outra (§6.1).
- Iniciar a execução: continua com o responsável da execução ou o admin, como hoje. A resposta do usuário ao D3 tratou de cancelar e finalizar. A D5 desta spec registra isso.
- Validação, estorno e relatório: sem mudança de regra (202, 197).
- Telas: spec de frontend.

## 3. Arquivos afetados

Conferidos no código em 2026-12-20 (branch `feat/stock-count-remodel`, com as Stock-Count 49 e 50 aprovadas e ainda não implementadas).

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/routers/items.py` | alterar | `submit_execution` com `AdminContext`; rota nova `assign_card` (§6.4) |
| `backend/src/modules/stock_count/routers/executions.py` | alterar | `cancel` com `AdminContext` (§6.6) |
| `backend/src/modules/stock_count/services/measurements.py` | alterar | `submit` vira a finalização (§6.1) |
| `backend/src/modules/stock_count/services/cards.py` | alterar | `assign_card`, `reopen_cards`, `reassign_cards` (§6.3 e §6.4) |
| `backend/src/modules/stock_count/services/recount.py` | alterar | Recontagem por cartão (§6.3) |
| `backend/src/modules/stock_count/services/executions/life_cycle.py` | alterar | `reassign` volta a tocar só a execução; `cancel` sem `require_can_cancel` (§6.5 e §6.6) |
| `backend/src/modules/stock_count/services/executions/writing.py` | alterar | `card_responsible_name` (admin, estoquista ou cozinheiro) (§6.4) |
| `backend/src/modules/stock_count/services/executions/common.py` | alterar | `CARD_RESPONSIBLE_ROLES` (§6.4) |
| `backend/src/modules/stock_count/services/access.py` | alterar | Remove `require_can_cancel`; `require_responsible_or_admin` fica só para o início (§6.6) |
| `backend/src/modules/stock_count/services/write_off.py` | alterar | Não emite mais `recounted_after_cut` (§6.2) |
| `backend/src/modules/stock_count/schemas/results.py` | alterar | Tira `recounted_after_cut` do `Literal` de `WarningOut.kind`; comentário de `responsible_id` nas recontagens (§5) |
| `backend/src/modules/stock_count/schemas/executions.py` | alterar | `AssignCardRequest`; comentário de `cut_at` (§5) |
| `backend/src/modules/stock_count/database/model/executions.py` | alterar | Só os comentários de `submitted_at` e `cut_at` (sem coluna nova, sem migração) |
| `backend/src/modules/stock_count/errors.py` | alterar | `not_all_cards_submitted`, `card_already_submitted`, `card_responsible_invalid` (§4.4) |
| `backend/src/modules/stock_count/README.md` | alterar | `services/cards` descreve a reatribuição e a reabertura |
| `backend/tests/modules/stock_count/test_finalize_api.py` | criar | Casos 01 a 11 |
| `backend/tests/modules/stock_count/test_card_recount_assign_api.py` | criar | Casos 12 a 25 |
| `backend/tests/modules/stock_count/test_cut_rolling.py` | criar | Casos 26 a 29 |
| Testes existentes da §8 | alterar | Conforme a tabela |

**Sem mudança:** model e migração (nenhuma coluna nova), `services/validation.py` (usa `execution.cut`, que agora nasce na finalização), `services/closings.py`, `services/cmv.py`, `services/report.py`, `inventory` (a linha da contagem já é datada no corte e calculada a partir do marco do item), `public.py`.

## 4. Contrato da API

### 4.1. `POST /stock-count/executions/{execution_id}/submit` (finalização)

Mesmo caminho e mesma resposta (`SuccessResponse[ExecutionOut]`). Muda quem chama e o que exige.

| Situação | Resposta |
|----------|----------|
| Estoquista ou cozinheiro | `403 FORBIDDEN_ROLE` (era o responsável ou o admin) |
| Execução já em `awaiting_validation` | `200`, sem gravar nada (como hoje) |
| Execução fora de `in_progress` | `409 EXECUTION_STATUS_INVALID` (como hoje) |
| Algum cartão não enviado | `409 COUNT_NOT_ALL_CARDS_SENT`, com o nome de cada cartão pendente em `details` |
| Item sem cartão e sem medição (contagem sem cartão) | `422 ITEMS_PENDING` (como hoje) |
| Todos os itens excluídos | `422 ALL_ITEMS_EXCLUDED` (como hoje) |

### 4.2. `POST /stock-count/executions/{execution_id}/cards/{card_id}/assign` (nova)

Corpo `{"responsible_id": "<uuid>"}`. Só admin. Resposta `SuccessResponse[ExecutionOut]`.

| Situação | Resposta |
|----------|----------|
| Cartão de outra execução ou empresa, ou inexistente | `404 CARD_NOT_FOUND` |
| Execução fora de `draft`, `in_progress` ou `awaiting_validation` | `409 EXECUTION_STATUS_INVALID` |
| Cartão já enviado | `409 CARD_ALREADY_SUBMITTED` (correção depois do envio é a recontagem, 194) |
| `responsible_id` que não é membro ativo admin, estoquista ou cozinheiro da empresa | `422 CARD_RESPONSIBLE_INVALID`, `field = "responsible_id"` |
| Mesmo responsável | `200`, sem evento |

### 4.3. Recontagem (`POST .../items/{item_id}/recount` e `POST .../recount`)

Mesmos corpos. `responsible_id` passa a reatribuir **o cartão** de cada item pedido, e não a execução. Item sem cartão continua reatribuindo a execução, como hoje. Responsável inválido para cartão: `422 RECOUNT_RESPONSIBLE_INVALID` (fábrica atual, com a mensagem que inclui o cozinheiro).

### 4.4. `POST /stock-count/executions/{execution_id}/cancel`

Só admin. Estoquista recebe `403 FORBIDDEN_ROLE` (antes cancelava a contagem de que era responsável, decisão 25).

### 4.5. Erros novos

```python
def not_all_cards_submitted(names: list[str]) -> AppError:
    return ConflictError(
        code="COUNT_NOT_ALL_CARDS_SENT",
        message="Ainda há cartões não enviados. Finalize depois que todos forem enviados.",
        details=[ErrorDetail(field="cards", message=name) for name in names],
    )


def card_already_submitted() -> AppError:
    return ConflictError(
        code="CARD_ALREADY_SUBMITTED",
        message="Este cartão já foi enviado. Para corrigir, peça a recontagem dos itens.",
    )


def card_responsible_invalid() -> AppError:
    return _unprocessable(
        "CARD_RESPONSIBLE_INVALID",
        "Escolha um responsável ativo (administrador, estoquista ou cozinheiro).",
        "responsible_id",
    )
```

`ConflictError` aceita `details` (`src/core/errors.py`, `_DefaultAppError.__init__`, conferido em 2026-12-20). O `409` segue o `api-contract`: a contagem está num estado que não permite finalizar. O código preliminar `CARD_NOT_SUBMITTED` do acordo §4 não é usado: a recontagem de item não enviado já responde `RECOUNT_NOT_ALLOWED`.

## 5. Schemas

```python
# schemas/executions.py
class AssignCardRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    responsible_id: uuid.UUID  # the admin assumes with his own id (decision 196)
```

- `ExecutionListOut.cut_at`: comentário passa a "the first finalization (remodeling decision 204)".
- `WarningOut.kind`: sai `"recounted_after_cut"`.
- `RecountRequest.responsible_id` e `BatchRecountRequest.responsible_id`: comentário passa a "reassigns the card of each item; default: keeps it".

## 6. Especificação técnica

### 6.1. Finalização (`measurements.submit`)

```python
async def submit(session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID) -> ExecutionOut:
    """The admin's finalization (remodeling decision 193): every card submitted, then the open rounds
    left (items without a card) close with the marker of now and the count goes to validation. The cut
    is the first finalization (204); a recount never moves it (119)."""
```

Passos, nesta ordem:
1. Trava a execução. `awaiting_validation` devolve a execução; fora de `in_progress`, `execution_status_invalid`.
2. Cartões da execução (`cards_of_execution`, Stock-Count 49). Algum com `submitted_at` nulo: `not_all_cards_submitted([nomes na ordem])`.
3. Itens contáveis (não excluídos). Nenhum: `all_items_excluded`. Os itens sem cartão com status `pending`: `items_pending`. (Item com cartão nunca está pendente aqui: o envio do cartão já exigiu.)
4. Fecha as rodadas ainda abertas com `movement_check`, como hoje. Com cartões, normalmente não há nenhuma.
5. `status = awaiting_validation`, `submitted_at = now`, `cut_at = cut_at or now`.
6. Evento `submitted` com `details = {"items": n, "excluded": m, "cards": k}`.

A remoção de `access.require_responsible_or_admin` fica no router (`AdminContext`), sem regra no serviço.

### 6.2. Corte na finalização e rolagem pelo livro (204)

**Sem cálculo novo.** A linha da contagem já faz a rolagem que a decisão 204 pede:

- A diferença do item é `medição − saldo no marco` (`write_off._raw`: `parts - (round_.marker_balance + late)`; `_semi`: pelo "Sem lote" no marco). O marco é a primeira gravação do item (decisão 108), feita antes do envio do cartão.
- O inventory grava essa diferença **datada no corte** (`count_ledger._write_part`, `effective_at=cut_at`).
- Então o saldo do insumo no corte = saldo do livro no corte + (medição − saldo no marco) = **medição + movimentos com data do fato entre o marco e o corte**. É a rolagem: o cartão enviado cedo é levado ao corte pelos lançamentos posteriores, sem remedir.
- Movimento lançado depois da finalização, mas com data do fato antes do corte, entra na rolagem (130). Movimento que não foi lançado não entra, e a diferença aparece na contagem seguinte, como falta ou sobra (Q7, confirmada pelo usuário em 2026-12-20).

Por isso mudar o momento do corte (do primeiro envio para a primeira finalização) implementa a rolagem da 204. O saldo levado ao corte é gravado pelo livro na validação, como hoje. Não há coluna nova (pergunta P1).

**Limite da rolagem: a decisão 109 continua valendo (pergunta P2).** Na validação, `write_off` lê os lançamentos do insumo feitos depois do marco (`get_lines_since(marker_entry)`, até agora) e pede recontagem quando há:
- no bruto, lançamento que não seja Entrada (`unexplained_line`), outra contagem (`other_count`) ou estorno (`reversal`) — `_recount_reason`;
- no semipronto, "Sem lote" diferente do marco (`unlotted_changed`).

Então a rolagem que acontece sem recontagem é a das **Entradas** no bruto (e das etiquetas e lotes no semipronto, que têm regra própria, decisões 110 a 112). Uma perda ou ajuste lançado entre o marco e a validação continua mandando o insumo para recontagem, como hoje. Com o envio por cartão, a janela entre o marco e a validação tende a ser maior, e essa recontagem tende a aparecer mais. A recomendação é manter a 109 nesta spec (decisão 202: as regras da medição não mudam). Limitar a janela da 109 ao envio do cartão exigiria ler o livro até um número de lançamento e o "Sem lote" num momento passado, o que é leitura nova do `inventory` (spec própria daquele módulo).

**Recontagem depois da finalização.** O marco da rodada nova vem depois do corte, e a mesma conta leva a medição de volta ao corte: saldo no corte = medição − movimentos entre o corte e o marco. Por isso o aviso `recounted_after_cut` (decisão 119) deixa de ter motivo. `write_off.py` não o emite, e o valor sai do `Literal` (D2). O corte continua fixo na primeira finalização (119, parte que fica).

### 6.3. Recontagem por cartão (`recount.py`, `cards.py`)

Em `request_recount` e `request_recount_batch`, depois das checagens que já existem:

```python
    cards = await cards_service.home_cards(session, ctx, execution.id, [item.id for item in items])
    carded = {card.id: card for card in cards.values() if card is not None}
    if body.responsible_id is not None:
        if carded:
            await cards_service.reassign_cards(session, ctx, execution, list(carded.values()), body.responsible_id,
                                               invalid=errors.recount_responsible_invalid)
        if any(card is None for card in cards.values()):  # items without a card keep the execution rule
            await reassign(session, ctx, execution, body.responsible_id, invalid=errors.recount_responsible_invalid)
    await cards_service.reopen_cards(session, ctx, list(carded.values()))
```

- `reopen_cards`: limpa `submitted_at`, `submitted_by` e `submitted_by_name` de cada cartão (os três juntos, CHECK `submitted_triple`). Os outros cartões não mudam (195).
- `reassign_cards(...)`: para cada cartão com outro responsável, troca o par `responsible_id`/`responsible_name` e grava um evento `assigned` com `details = {"card": nome, "from": anterior, "to": novo}`. Valida o responsável com `card_responsible_name` (admin, estoquista ou cozinheiro).
- O detalhe `responsible` do evento `recount_requested` passa a ser o responsável do cartão do item (ou da execução, sem cartão).
- A execução volta para `in_progress`, como hoje. O cartão reaberto precisa ser enviado de novo, e o admin finaliza de novo.
- A mensagem de `recount_responsible_invalid` passa a "Escolha um responsável ativo (administrador, estoquista ou cozinheiro)." quando o item tem cartão. A fábrica ganha um parâmetro `message`, como `responsible_invalid`.

### 6.4. Reatribuição de cartão (`cards.assign_card`)

```python
# services/executions/common.py
CARD_RESPONSIBLE_ROLES = (CompanyRole.ADMIN, CompanyRole.STOCKIST, CompanyRole.COOK)  # decision 189


# services/executions/writing.py
async def card_responsible_name(session, ctx, user_id, *, invalid=errors.card_responsible_invalid) -> str:
    """The name of an able admin, stockist or cook of the company (decision 189)."""
```

```python
@router.post("/{execution_id}/cards/{card_id}/assign", response_model=SuccessResponse[ExecutionOut])
async def assign_card(
    execution_id: uuid.UUID, card_id: uuid.UUID, body: AssignCardRequest, ctx: AdminContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[ExecutionOut]:
    return SuccessResponse(data=await cards.assign_card(session, ctx, execution_id, card_id, body))
```

Passos: trava a execução (serializa com a finalização e o envio do cartão); status em `WORKING_STATUSES`; cartão com trava (`card_not_found`); enviado → `card_already_submitted`; `reassign_cards(..., [card], body.responsible_id, invalid=errors.card_responsible_invalid)`; `commit`; log `stock_count_card_assigned` (com `execution_id` e `card_id`).

As medições já gravadas no cartão mantêm o autor (decisão 12). O novo responsável continua de onde parou.

### 6.5. `reassign` da execução (`life_cycle.py`)

Volta ao comportamento anterior à Stock-Count 49: troca só o responsável da execução, com o evento `assigned`. A propagação aos cartões (D4 da 49) sai, porque agora cada cartão tem a própria reatribuição. O responsável da execução passa a valer para: iniciar, e os itens sem cartão (até a 52).

### 6.6. Cancelar (`life_cycle.cancel`, `routers/executions.py`)

`cancel` com `AdminContext`. `access.require_can_cancel` é removida (sem outro uso).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A rolagem da 204 é a conta que o livro já faz (diferença a partir do marco do item, datada no corte). Só muda o momento do corte | A linha da contagem já é `medição − saldo no marco`, gravada em `effective_at = cut_at` (§6.2). Uma coluna com o "saldo do corte" duplicaria o que o livro calcula e poderia divergir dele. Pergunta P1 |
| D8 | A recontagem da decisão 109 (lançamento sem explicação depois do marco) não muda | Decisão 202: as regras da medição não mudam. Pergunta P2 |
| D2 | O aviso `recounted_after_cut` sai do cálculo e do contrato | Com o corte na finalização, toda recontagem da conferência vem depois do corte, e a conta do livro já a traz ao corte. A 204 diz "sem alerta de medido depois do corte" |
| D3 | A finalização é só do admin, também na contagem sem cartão | Resposta do usuário ao D3: finalizar fica com o admin. Até a 52, a contagem por itens também é finalizada por ele |
| D4 | Cartão enviado não é reatribuído (`CARD_ALREADY_SUBMITTED`); a correção é a recontagem, que reabre e pode reatribuir | 194 e 197: sem reabertura fora da recontagem |
| D5 | Iniciar continua com o responsável da execução ou o admin | A resposta do usuário ao D3 citou cancelar e finalizar. Mudar o início fica para quando ele pedir |
| D6 | O cozinheiro pode ser responsável de cartão (`CARD_RESPONSIBLE_ROLES`), mas não da execução (`RESPONSIBLE_ROLES` não muda) | 189: o cartão pode ser do cozinheiro; o responsável da execução ainda inicia a contagem, o que o cozinheiro não faz (190) |
| D7 | Reatribuir o cartão grava `assigned` com `card` nos detalhes | Mesmo padrão do envio do cartão (Stock-Count 50 D3), sem migração do CHECK de `event_type` |

## 8. Ajustes em outras specs e testes existentes

**Testes que a mudança quebra** (conferido com `grep` em 2026-12-20). Antes de implementar, `grep -rn "submit\|cancel\|recounted_after_cut" backend/tests/modules/stock_count/` de novo, porque helpers recebem `headers` de quem chama:

| Teste | Hoje | Depois |
|-------|------|--------|
| `test_submit_api.py::test_who_submits` | Estoquista não responsável: `403 NOT_RESPONSIBLE`; admin: `200` | Estoquista (qualquer um): `403 FORBIDDEN_ROLE`; admin: `200` |
| `test_executions_api.py` (cancelar, linhas 334 e 349) | O estoquista cancela a contagem de que é responsável; a de outro, `403` | Estoquista: `403 FORBIDDEN_ROLE` nos dois casos |
| `test_pendings_api.py` (linha 93) | Aviso `recounted_after_cut` | Lista de avisos sem ele |
| Testes da Stock-Count 49, casos 13 e 14 | `assign` e recontagem levam os cartões | Caso 13: `assign` da execução não muda os cartões; caso 14 passa a ser coberto pelos casos 13 e 14 desta spec |
| Testes da Stock-Count 50 que enviam cartão e depois chamam `submit` como estoquista | — | Chamar `submit` como admin |
| Qualquer helper que finaliza com cabeçalho de estoquista | `200` | Trocar para `as_admin` |

**Notas de revisão a aplicar ao concluir:**
- [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md): decisão 144 (corte no primeiro envio → na primeira finalização) e 119 (o aviso sai; o corte continua fixo), citando a 204.
- [ACORDO](../../../docs/stock-count/ACORDO.md), decisão 25 (o estoquista cancelava a própria contagem): só o admin cancela.
- [Stock-Count 04](./SPEC-04-EXECUTION-LIFECYCLE-STOCK-COUNT.md) (cancelar), [Stock-Count 05](./SPEC-05-MEASUREMENT-STOCK-COUNT.md) (envio), [Stock-Count 06](./SPEC-06-REVIEW-VALIDATION-STOCK-COUNT.md) (recontagem e D2) e [Stock-Count 29](./SPEC-29-CLOSING-CYCLES-STOCK-COUNT.md) (corte): revisões com a regra nova.
- Stock-Count 49: revisão da D4 (a propagação aos cartões sai na 51).
- [ADR-004](../../../docs/stock-count/adr/ADR-004-REMODELAGEM-CONTAGEM.md) §5.3: a linha "corte… rolagem a confirmar" passa a "rolagem pela diferença a partir do marco, já feita pelo livro".

## 9. Critérios de aceite

- [x] Só o admin finaliza; com cartão pendente, `409 COUNT_NOT_ALL_CARDS_SENT` com os nomes; com todos enviados, a execução vai para aguardando validação.
- [x] `cut_at` é gravado na primeira finalização e não muda numa finalização depois de recontagem.
- [x] O envio do cartão não grava corte (regressão da Stock-Count 50).
- [x] Na validação, o saldo do insumo bruto no corte é igual a medição + Entradas com data do fato entre o marco e o corte (casos 26 a 29); um lançamento sem explicação depois do marco continua pedindo recontagem (caso 28).
- [x] O aviso `recounted_after_cut` não aparece em nenhuma resposta.
- [x] A recontagem reabre só o cartão do item e, com `responsible_id`, reatribui só esse cartão, com evento `assigned`.
- [x] O admin reatribui cartão não enviado a admin, estoquista ou cozinheiro; cartão enviado, `409`; responsável inválido, `422`.
- [x] O cozinheiro reatribuído mede e envia o cartão (fluxo completo com a Stock-Count 50).
- [x] Só o admin cancela.
- [x] Isolamento: cartão e contagem de outra empresa respondem `404`.
- [x] Suíte completa do backend (`TEST_DB=local uv run pytest`) verde.

## 10. Casos de teste

Base comum: contagem completa com dois grupos de insumo (cartões A e B), cozinheiro no cartão A e estoquista no cartão B, pela rota de reatribuição desta spec.

**`tests/modules/stock_count/test_finalize_api.py`**

1. Admin finaliza com os dois cartões enviados: `200`, `status = awaiting_validation`, `submitted_at` e `cut_at` iguais ao momento da finalização.
2. Admin finaliza com o cartão B pendente: `409 COUNT_NOT_ALL_CARDS_SENT`, `details` com o nome do cartão B; nada gravado.
3. Estoquista e cozinheiro chamam a finalização: `403 FORBIDDEN_ROLE`.
4. Reenvio da finalização em `awaiting_validation`: `200`, sem segundo evento e sem mudar `cut_at`.
5. Contagem por itens (sem cartão): o admin finaliza com tudo medido; com item pendente, `422 ITEMS_PENDING`.
6. O envio do cartão A (Stock-Count 50) deixa `cut_at` nulo; só a finalização o grava.
7. Recontagem de um item do cartão A depois da finalização, novo envio e nova finalização: `cut_at` igual ao da primeira.
8. Evento `submitted` da finalização com `details.cards = 2`.
9. Corrida: finalização e envio do último cartão ao mesmo tempo terminam numa ordem só (a finalização ou passa depois do envio ou responde `409`), sem estado misto.
10. Admin cancela: `200`. Estoquista responsável da execução tenta cancelar: `403 FORBIDDEN_ROLE`.
11. Contagem de outra empresa: finalizar e cancelar respondem `404`.

**`tests/modules/stock_count/test_card_recount_assign_api.py`**

12. Admin reatribui o cartão A ao cozinheiro: `200`, `responsible` do cartão A é o cozinheiro, cartão B não muda, um evento `assigned` com `details.card`.
13. Reatribuição ao mesmo responsável: `200`, sem evento.
14. Admin assume o cartão A (o próprio id) e mede um item dele.
15. Responsável de outra empresa, inativo ou inexistente: `422 CARD_RESPONSIBLE_INVALID`.
16. Cartão já enviado: `409 CARD_ALREADY_SUBMITTED`.
17. Execução concluída ou cancelada: `409 EXECUTION_STATUS_INVALID`. Cartão de outra execução: `404 CARD_NOT_FOUND`.
18. Estoquista e cozinheiro chamam a reatribuição: `403 FORBIDDEN_ROLE`.
19. As medições já feitas no cartão mantêm `created_by_name` do autor depois da reatribuição.
20. Recontagem de um item do cartão A (já finalizada): o cartão A volta a `submitted_at` nulo, o cartão B continua enviado, a execução volta para `in_progress`.
21. Recontagem com `responsible_id` do estoquista num item do cartão A: só o cartão A muda de responsável; o responsável da execução não muda; um evento `assigned` com `details.card`.
22. Recontagem em lote com itens dos cartões A e B e `responsible_id`: os dois cartões são reatribuídos e reabertos, um evento `assigned` por cartão.
23. Recontagem com `responsible_id` de cozinheiro num item do cartão: aceita. Num item sem cartão: `422 RECOUNT_RESPONSIBLE_INVALID` (o responsável da execução continua admin ou estoquista).
24. `POST /executions/{id}/assign` (da execução) não muda o responsável dos cartões.
25. Fluxo completo: cozinheiro mede e envia o cartão A, estoquista o B, admin finaliza e valida; a contagem fica `completed`.

**`tests/modules/stock_count/test_cut_rolling.py`** (casos com o livro; `cycle_world` para datas)

26. Insumo bruto: marco no dia 1 com 10 kg no livro, medição de 8 kg, envio do cartão no dia 1, Entrada de 5 kg com data do fato no dia 2, finalização no dia 3. Validação: saldo no corte = 13 kg (8 + 5).
27. Mesma base, com a Entrada de 5 kg lançada depois da finalização, mas com data do fato no dia 2: saldo no corte = 13 kg.
28. Mesma base, com uma perda de 2 kg lançada no dia 2: a validação pede recontagem do insumo (`unexplained_line`, decisão 109, regra que não muda).
29. Recontagem depois da finalização: marco novo no dia 4 com uma Entrada de 1 kg datada no dia 4 (depois do corte), medição de 14 kg. Saldo no corte = 13 kg (14 − 1), e a lista de avisos não tem `recounted_after_cut`.
