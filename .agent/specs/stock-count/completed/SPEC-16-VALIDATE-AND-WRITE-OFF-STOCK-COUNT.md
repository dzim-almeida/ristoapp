# Stock-Count 16 — Pendências e "Validar e baixar"

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 28, Inventory 29, Inventory 30, Production 20, Stock-Count 15, Stock-Count 25 |
| Bloqueia     | Stock-Count 17, Stock-Count 18, Stock-Count 19 (frontend) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 109, 111 a 115, 119 a 121 e 128, e a Revisão 6 (3); [acordo da baixa](../../../docs/stock-count/ACORDO-BAIXA.md) decisões 49 a 53 (mantidas pela 114); casos C2, C9, C10, C11, C14, C15, C16 e C22; revista pela Revisão 8 do acordo (D1 a D7, 2026-12-06) |

> **Revisão 4 (2026-12-06) — conferência, validação e estorno da leitura ([Revisão 8 do acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md#revisão-8--conferência-validação-e-estorno-da-leitura-2026-12-06), D1 a D7):** revisão formal, só de documento; o código desta spec não muda aqui. O backend que muda é da [Stock-Count 31](./SPEC-31-LABELS-POTS-VALIDATION-STOCK-COUNT.md) e as telas, da [Stock-Count 32](./SPEC-32-FRONT-CLOSING-CYCLES-STOCK-COUNT.md). O que deixa de valer no texto abaixo:
> 1. **Textos (D1, D2).** "Etiqueta não lida" (e "sem leitura", quando fala da etiqueta) vira **"etiqueta não encontrada"** nas telas e nos docs; "sobra" vira **"diferença"** na resolução das pendências. Os nomes internos ficam: `LabelOutcome.MISSING`, `labels_missing`, `missing_portions`, `surplus_above_tolerance`, `accepted_surpluses`. "Saída sem leitura" continua como nome de uma das classificações (item 3).
> 2. **Pendência de diferença (D3; revisa a R3 da análise).** Só a diferença **positiva** vira pendência (`surplus_above_tolerance`, §6.4); a negativa nunca vira, como já é hoje. A resolução fica no próprio card, com duas opções: **"Entrada na sobra"** (grava `count_surplus` pelo custo médio do momento, decisão 87; sem "último preço") ou **"Manter o estoque atual"** (não grava a diferença do insumo e **não guarda motivo**). A tolerância (§6.5, decisão 50), a recontagem e a exclusão (Stock-Count 06) não foram revistas pela D3. Risco aceito pelo usuário: "Manter" não gera evento próprio na trilha (sem `SURPLUS_KEPT`; migração só se o usuário pedir).
> 3. **Etiqueta não encontrada (D4; revisa a 154 e o §6.3, item 5, "Faltou").** A baixa automática como `MISSING` sai. O validador classifica cada uma, **obrigatoriamente antes de validar** (Q4C, bloqueia), como **"Descartada"** (qualquer lote, vencido ou no prazo; linha `waste`; motivo da lista unificada: Estragou, Queda ou quebra, Contaminação, Erro de preparo, Outro e Vencida; justificativa de 10 caracteres ou mais; **sem PIN**) ou **"Saída sem leitura"**. A validade só sugere. O caso 12 (C2) muda com isso.
> 4. **Estorno da leitura (D5).** A etiqueta usada achada que saiu por leitura (`used_label_found`) é corrigida pelo admin num modal com senha, que só **registra a decisão na pendência**. O estorno e a conferência da senha saem **na validação**, junto da baixa. Se a página recarregar antes de validar, o registro se perde (risco aceito pelo usuário).
> 5. **Sem modal de movimentações (D6).** As pendências não abrem Movimentações; lançamentos só depois da validação. Na §6.4, "Lançar a compra (com recebimento antes do marco)" deixa de ser resolução da `surplus_above_tolerance`.
> 6. **Causa (D7; revisa a R14 do registro do Figma).** A coluna Causa sai da Conferência e do Resultado. `causes` (`CauseIn`, `CauseInput`, `CAUSE_ITEM_INVALID`) **continua no contrato** e na gravação, sem a tela preencher; o backend não muda por isso.
> 7. **Contrato da API: pendente de aprovação do usuário (como a Q9A).** A proposta põe em `ValidateRequest` os campos `discards` (`portion_id`, `cause`, `reason`), `read_reversals` (`portion_id`) e `password`. Nada do §5 muda até a aprovação. A proposta não cobre duas coisas que a D3 pede: como o corpo diz "Manter o estoque atual" e se "Entrada na sobra" ainda exige o motivo de `SurplusAcceptanceIn.reason`. Pendente de decisão do usuário.
> 8. **Conflito registrado, sem decisão:** `SURPLUS_WITHOUT_COST` (§4) manda "Lance a Entrada antes de validar" (decisão 87), o que contradiz a D6 ("lançamentos só após a validação") quando o validador escolhe "Entrada na sobra" num insumo sem custo médio.

> **Revisão 5 (2026-12-06) — código de D3 (parcial; sessão do Bloco 0):** `POST /executions/{id}/validate` ganha `kept_surpluses` (lista de ids de item da contagem): "Manter o estoque atual" para a diferença positiva acima da tolerância. O item sai sem gravar o "Sem lote" nem os potes (o raw não grava a sobra); as linhas de etiqueta (não encontrada e achada) seguem. Não grava motivo, `surplus_status` fica nulo e não há evento (risco aceito 178/(a)); a pendência `surplus_above_tolerance` só é resolvida por `accepted_surpluses` ou por `kept_surpluses`, e o mesmo item nos dois dá `422 VALIDATION_ERROR`; id fora da contagem dá `422 PENDING_ITEM_INVALID` (campo `kept_surpluses`). `accepted_surpluses` não mudou (o `reason` continua obrigatório). A diferença negativa nunca foi pendência (caso novo de teste). **Formato do corpo da "Manter" é escolha desta sessão** (a decisão 178 deixa os detalhes para a Stock-Count 31): confirmar ou trocar na Stock-Count 31. **Não feito, por bloqueio** (item 3 e item 4 da Revisão 4): (a) `discards` e a linha `waste` pelo `inventory` (decisão 171): o `CHECK count_origin_types` de `stock_movements` só aceita `count_consumption`, `count_surplus` e `reversal` com origem `stock_count`, então gravar `waste` com a referência da contagem (para o estorno da Stock-Count 17 desfazê-la) exige migração, que não estava prevista; (b) `read_reversals` e `password`: o `inventory` não tem o estorno da leitura (`reverse_label_use` é da Inventory 38, backlog), e a `return_label` atual é a devolução que a 152 remove. Itens 1, 5 e 6 da Revisão 4 (textos e telas) seguem para o frontend.

> **Revisão 6 (2026-12-06) — D4, lado do `inventory` (sessão do Bloco 0):** a linha `waste` da decisão 171 está pronta no `inventory`: função `post_count_discards(session, ctx, reference, discards, *, cut_at)` e DTO `CountDiscard(portion_id, cause, justification)` em `public.py` (sem PIN; causa preenchida e justificativa de 10 caracteres ou mais; razão da linha `"<causa>: <justificativa>"`; só etiqueta em estoque de lote porcionado, senão `CountLabelStateError`). Roda na transação da `post_stock_count` (chamada depois dela, com a mesma referência), e o `reverse_stock_count` desfaz a linha. Migração `9e0dff833a45` estende o `CHECK count_origin_types` com `waste`. **Ainda não ligado ao `stock_count`:** `discards` em `ValidateRequest`, a retirada da baixa automática como `MISSING` e o bloqueio "classificar antes de validar" ficam para a sessão que trouxer o `discards` (a instrução desta sessão excluiu a mudança no `stock_count`). `read_reversals` e `password` (D5) seguem pendentes da Inventory 38.

> **Revisão 7 (2026-12-06) — D4 ligado ao `stock_count` (código):** `POST /executions/{id}/validate` ganha `discards` (lista de `portion_id`, `cause`, `reason`; decisão 172): `cause` com 1 a 60 caracteres, `reason` com 10 a 500 (a justificativa do `inventory`), sem repetir etiqueta (`422 VALIDATION_ERROR`). Cada item vira uma linha `waste` pelo `post_count_discards`, na transação da validação (a mesma referência da contagem, escrita depois da `post_stock_count`; o `commit` é um só, no fim). Só vale para etiqueta não encontrada que a validação baixaria (porcionada, esperada, não lida, ainda em estoque); outra etiqueta dá `422 PENDING_ITEM_INVALID` (campo `discards`) sem escrever nada. A etiqueta descartada **sai do `MISSING`**: não entra no `missing_portions`, não conta na diferença do item, não grava `outcome` na linha da etiqueta (não há valor novo no CHECK, sem migração) e não conta em `labels_missing`; a linha `waste` entra no `written_quantity` e no `written_value` do item. **Não feito, de propósito:** as etiquetas não encontradas **sem** descarte seguem saindo como `MISSING`, porque a "Saída sem leitura" explícita e o bloqueio "classificar antes de validar" (Q4C) pertencem à Stock-Count 31; tirar a baixa automática agora deixaria a etiqueta no estoque sem classificação. Efeito conhecido: `GET /pendings` não recebe `discards`, então uma diferença positiva que só aparece depois do descarte (a etiqueta deixa de abater a diferença) só é pedida na validação (`409`, com a lista). `read_reversals` e `password` (D5) seguem pendentes da Inventory 38.

> **Revisão 8 (2026-12-07) — D5 ligado ao `stock_count` (código):** `POST /executions/{id}/validate` ganha `read_reversals` (lista de `portion_id`) e `password` (decisão 172). Os dois vêm juntos (um sem o outro: `422 VALIDATION_ERROR`), sem `portion_id` repetido e sem repetir a etiqueta em `found_labels`. A senha do admin é conferida **uma vez**, depois do atestado de compras e **antes dos locks** (`verify_user_password`, a mesma do estorno da contagem): senha errada dá `422 INVALID_PASSWORD` e nada é gravado. Cada `portion_id` precisa ser uma etiqueta **usada achada nesta contagem** (a que gera `used_label_found`) cuja última saída é uma **leitura** (`get_label_exits`); outra etiqueta, ou uma saída por perda, descarte ou contagem, dá `422 PENDING_ITEM_INVALID` (campo `read_reversals`) e nada é gravado. O estorno de cada leitura é a nova `reverse_label_reading` do `inventory` (`public.py`): o mesmo núcleo do `reverse_label_use`, sem senha e sem `commit`; os lock, as regras e a data (Inventory 37) são os do estorno da rota. **Ordem, diverge do aprovado:** o estorno é gravado **depois** da `post_stock_count` e dos descartes, e não antes do plano da baixa. Uma linha `reversal` depois do marco do item faria o `_recount_reason` devolver `"reversal"` e mandaria o item para recontagem; com o plano feito antes, a etiqueta continua sendo `used_label_found` e o estorno a resolve (ela sai de `unresolved` e de `found_labels`). Efeito na linha da etiqueta: **sem `outcome`** (a etiqueta volta ao estoque; sem valor novo no `CHECK`, sem migração); o estorno aparece na linha `reversal` do livro (razão `Contagem <código>`) e em `read_reversed` nos `details` do evento `validated` (só quando há estorno). Tudo na mesma transação: a escrita da baixa, dos descartes e dos estornos roda num savepoint (`begin_nested`), e qualquer recusa do estorno desfaz a validação inteira. Teste de contrato (`tests/test_architecture.py`) atualizado para a função nova e para o núcleo `_reverse_reading`. Nota de frontend (Stock-Count 19 e 20): o contrato do corpo é o da 172; a tela segue sem mudança.

> **Revisão 9 (2026-12-07) — decisão do usuário sobre a ordem do estorno da D5:** o usuário aceitou a ordem descrita na Revisão 8: o estorno da leitura é gravado **depois** da gravação da baixa (e dos descartes), na mesma transação, e não antes do plano da baixa. O motivo continua o da Revisão 8: uma linha `reversal` antes do plano faria o `_recount_reason` mandar o item para recontagem. A divergência com o aprovado deixa de estar aberta. Código: `3c18829` (`feat(stock-count): reverse readings of found labels in the validation`); merge no `origin`: `464b1fe`. Nenhuma outra mudança de comportamento.

> **Revisão 10 (2026-12-07) — etiqueta não encontrada classificada pelo validador, pote irregular e devolução só sem linha a estornar ([Stock-Count 31](./SPEC-31-LABELS-POTS-VALIDATION-STOCK-COUNT.md); decisões 153 a 155, 172 e 174):** `POST /executions/{id}/validate` ganha `unread_labels` (lista de `portion_id`: "Saída sem leitura", `count_consumption`) e `irregular_pots` (`portion_id`, `reason`, `reissue_label`). Etiqueta ou pote não encontrado que não está em `unread_labels` nem em `discards` ("Descartada", Revisão 7) dá `409 VALIDATION_PENDINGS` com o campo `unread_label`; pote irregular (mais de 5% acima do saldo) sem resolução dá `pot_irregular`. `found_labels` com `return` só vale para etiqueta cuja última saída foi contagem ou descarte (`422 FOUND_LABEL_REVERSAL_REQUIRED` para leitura ou perda). A pendência `surplus_above_tolerance` do semi passa a olhar só o "Sem lote". `GET /pendings` ganha `unread_labels` e, em `used_label_found`, `exit` e `use_id`. O estorno da leitura (D5, Revisão 8) segue como está.

> **Revisão 11 (2026-12-07) — teste de rollback do descarte (D4, decisão 171):** o "tudo ou nada" do `discards` agora tem teste que força a falha do descarte depois de a linha `waste` e a baixa da contagem terem sido gravadas (`test_d4_a_discard_that_fails_writes_nothing`, `test_write_off_api.py`; ver a Revisão 4 da [Stock-Count 31](./SPEC-31-LABELS-POTS-VALIDATION-STOCK-COUNT.md)). O savepoint da Revisão 7 já desfazia tudo; sem mudança de código de produção.

> **Revisão 12 (2026-12-07) — prévia das pendências com os descartes (D4; decisão do usuário, opção A):** o descarte é uma escolha do validador que só existe no corpo do `POST .../validate`: o `GET .../pendings` não tem corpo e não a vê, e gravá-la antes pediria migração (opção B, recusada). Nova rota `POST /stock-count/executions/{id}/preview-pendings` (admin; `200`; mesma regra de estado do `GET`: só `awaiting_validation`, senão `409 EXECUTION_STATUS_INVALID`; empresa de outro → `404`; estoquista → `403`). Corpo `{"discards": [{"portion_id"}]}`: só o id da etiqueta é lido (causa e justificativa podem ainda não estar escritas, e o resto é ignorado); id repetido dá `422 VALIDATION_ERROR`; id que não é etiqueta não encontrada (lida, de outra contagem, pote ou desconhecida) dá `422 PENDING_ITEM_INVALID` (campo `discards`), a mesma regra da validação. Resposta `PendingsPreviewOut` = `PendingsOut` mais `discarded_labels` (lista de `UnreadLabelOut`): `unread_labels` sai sem as descartadas, que aparecem em `discarded_labels`; `required`, `warnings` e `completeness` seguem a regra da validação. **Não grava nada** (plano sem trava, como o `GET`). `GET .../pendings` não mudou (sem `discarded_labels`). Como a pendência `surplus_above_tolerance` do semi olha só o "Sem lote" desde a Revisão 10, o descarte não cria nem tira pendência em `required`: o que a prévia mostra é o que ainda falta classificar. Sem migração; `ValidateRequest` e a validação não mudaram. Frontend: o contrato está pronto, a tela (`PendingsDrawer`, schema e service) não foi tocada.

> **Revisão 3 (2026-12-03) — migração:** `downgrade -1` da `a6c2d9e47b15` verificado no Postgres local da sessão na nuvem, com autorização do usuário: a série desceu do `37914b890e16` (head) até o `6eefddedecbd`, uma migração por vez, subiu de novo até o head e o `alembic check` ficou limpo. Banco vazio, só para a migração; os `downgrade` que recusam com dados não foram exercitados com linhas.

> **Revisão 1 (2026-12-02), na implementação:** (1) sai o `CHECK cut_consistent`: execuções enviadas antes da série e as montadas pelos testes não têm corte, e a propriedade `execution.cut` (o `cut_at`, ou o `submitted_at` sem ele) responde por elas; (2) `VALIDATION_PENDINGS` traz em `details` uma lista de `ErrorDetail` com `field` = tipo da pendência e `message` = nome do item (ou "Item: CÓDIGO-ETIQUETA"), no formato de erro da API, e não `PendingOut`, que fica só na rota de pendências; (3) causa de item fora dos contados continua `422 CAUSE_ITEM_INVALID` (campo `causes`, como na Stock-Count 06); `PENDING_ITEM_INVALID` vale para `accepted_surpluses` e `found_labels`; (4) a janela do aviso de consumo começa no marco da última contagem validada do insumo, lido no próprio `stock_count` (`repository.previous_marked_at`), e não no `last_counted_at`, que a contagem em validação ainda não mudou mas que outras rotas podem ler de outro jeito; (5) caso 25, "duas ao mesmo tempo": coberto pelo caso 54 da Stock-Count 06 (`test_validation_api.py`), que continua passando; (6) `missing_items` conta os excluídos uma vez só, mesmo que continuem contáveis; (7) o caso 22 descarta o pote pela rota do `inventory` (lote vencido), e a validação responde `COUNT_BALANCE_NEGATIVE`.

> **Revisão 2 (2026-12-02):** a [Stock-Count 17](./SPEC-17-REVERSE-STOCK-COUNT.md) faz `previous_marked_at` ignorar as contagens estornadas: a janela do aviso de consumo começa na última contagem validada **e não estornada**.

> **Revisão 4 (2026-12-05) — Stock-Count 31:** `POST /executions/{id}/submit` ganha o corpo `SubmitRequest` (`closing_day`, obrigatório no primeiro envio: o dia operacional do envio ou o anterior) e `ValidateRequest` ganha `closing_day` opcional (troca entre os dois dias do corte, `422 COUNT_CLOSING_DAY_INVALID` fora deles). A baixa e o corte não mudam.

## 1. Objetivo

A validação passa a **baixar**: grava no livro-razão, tudo ou nada, a diferença de cada insumo contado (bruto contra a referência da 109; semi por "Sem lote", potes e etiquetas). Antes de gravar, o admin resolve as **pendências** obrigatórias e lê os **avisos**, numa rota própria. A contagem passa a ter o **corte** (primeiro envio, 119) e diz se foi **completa** (115).

## 2. Escopo

**Dentro do escopo**
- Corte da contagem (`cut_at`), gravado no primeiro envio.
- `GET /stock-count/executions/{id}/pendings` e o corpo novo de `POST .../validate`.
- Referência do bruto (109), etiquetas que faltaram (111), usadas achadas (112), potes (120), "Sem lote" (100) e o que fica gravado de cada um.
- Tolerância e aceite da sobra (49, 50), atestado de compras (51), transação única (52), causas sem "Entrada não lançada" e "Erro de contagem" (53).
- Completa ou parcial (115, R18), `last_counted_at` (pela Inventory 28) e os totais "sem leitura" e "sem diferença" do resumo (R14).

**Fora do escopo**
- Estorno da contagem: Stock-Count 17. Relatório, consumo real × estimado por insumo e CMV: Stock-Count 18 e 23. Telas: Stock-Count 19 e 20. Idade da última contagem completa na Visão Geral (R19): Stock-Count 18.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/database/model.py` | alterar | §6.1 |
| `backend/alembic/versions/<rev>_stock_count_add_write_off.py` | criar | A partir de `e7b31c9d4f02` |
| `backend/src/modules/stock_count/database/repository.py` | alterar | Leituras do resumo (§6.8) |
| `backend/src/modules/stock_count/services/write_off.py` | criar | Plano da baixa: referência, etiquetas, pendências e avisos (§6.3 a §6.6), sem gravar |
| `backend/src/modules/stock_count/services/validation.py` | alterar | Pendências, validar e baixar (§6.7) |
| `backend/src/modules/stock_count/services/measurements.py` | alterar | `cut_at` no primeiro envio (§6.2) |
| `backend/src/modules/stock_count/services/executions.py`, `review.py` | alterar | Campos novos de saída (§4) |
| `backend/src/modules/stock_count/constants.py` | alterar | Tolerância e limite do consumo (§6.5) |
| `backend/src/modules/stock_count/schemas/results.py`, `executions.py` | alterar | §5 |
| `backend/src/modules/stock_count/routers/executions.py`, `errors.py`, `README.md` | alterar | §4 |
| `backend/tests/modules/stock_count/` | criar e alterar | `test_write_off_api.py`, `test_pendings_api.py`; `test_validation_api.py` e `conftest.py` ajustados |

Conferido no código (2026-12-02):
- `submit` sobrescreve `submitted_at` a cada envio (a recontagem devolve a execução a `in_progress`): o corte precisa de coluna própria.
- `post_stock_count` trava insumos, lotes e etiquetas e recusa estado de etiqueta errado; as gravações de etiqueta do `inventory` travam o insumo antes (`label_uses`): com os insumos travados, a situação lida pela validação não muda até o `commit`.
- `get_lines_since` devolve tipo, data do fato e "já estornada" das linhas depois do marcador; `get_count_labels` traz `returned_by_name` (128); `resolve_label` lê uma etiqueta em qualquer situação.
- Depois da Inventory 29 e 31, o bruto só se move por compra (e o estorno dela), saldo inicial e contagem.
- `production.public` já expõe `get_count_orders` e `get_item_estimates` (Production 20).
- Rodada sem marco só existe em contagem aberta antes da série (Stock-Count 15 §6.5).

## 4. Contrato da API

| Rota | Mudança |
|------|---------|
| `GET /stock-count/executions/{id}/pendings` (nova, admin) | `200 PendingsOut`. Só em `awaiting_validation`; senão `409 EXECUTION_STATUS_INVALID` |
| `POST /stock-count/executions/{id}/preview-pendings` (Revisão 12, admin) | `200 PendingsPreviewOut`: as pendências com os `discards` do corpo, sem gravar. Mesmo estado exigido do `GET`; id que não é etiqueta não encontrada: `422 PENDING_ITEM_INVALID` |
| `POST /stock-count/executions/{id}/validate` (admin) | Corpo novo (§5). Erros novos: `422 PURCHASES_NOT_ATTESTED`, `409 VALIDATION_PENDINGS`, `409 SURPLUS_WITHOUT_COST`, `409 COUNT_BALANCE_NEGATIVE`, `422 PENDING_ITEM_INVALID`. Sai `MOVED_ITEMS_NOT_ACKNOWLEDGED` |
| `GET /stock-count/executions`, `GET .../executions/{id}` | `ExecutionListOut` ganha `cut_at`, `completeness` (`complete`, `partial` ou `null` antes de validar) e `missing_items` (`int \| null`) |
| `GET .../result` | Cada item ganha `written_quantity` (display, assinada; `null` antes de validar); o do admin, também `written_value` (R$) e `surplus_status` |
| `GET .../result/summary` | Ganha `labels_missing` e `items_without_difference` (R14) |

Textos:

| Código | Status | Texto |
|--------|--------|-------|
| `PURCHASES_NOT_ATTESTED` | `422` | "Confirme que todas as compras da janela estão lançadas." |
| `VALIDATION_PENDINGS` | `409` | "Há pendências a resolver antes de validar." (`details`: as que faltam, `field` = tipo e `message` = item ou etiqueta; Revisão 1) |
| `SURPLUS_WITHOUT_COST` | `409` | "Há sobra em insumo sem custo médio. Lance a Entrada antes de validar." (`details.items`: nomes) |
| `COUNT_BALANCE_NEGATIVE` | `409` | "A baixa deixaria o estoque negativo. Peça a recontagem dos insumos." (`details.items`: nomes) |
| `PENDING_ITEM_INVALID` | `422` | "Resolução informada para um item ou etiqueta que não faz parte desta contagem." (`field`) |

Nenhuma mensagem nem pendência diz saldo; a rota é só do admin.

## 5. Schemas

```python
class CauseInput(StrEnum):  # what the admin can still pick (decision 53)
    BREAKAGE, WASTE, UNLOGGED_CONSUMPTION, UNIDENTIFIED

class SurplusAcceptanceIn(BaseModel):
    item_id: uuid.UUID   # the count item
    reason: Reason       # 10..500

class FoundLabelIn(BaseModel):
    portion_id: uuid.UUID
    action: Literal["return", "justify"]
    reason: Reason | None = None  # required to justify

class ValidateRequest(BaseModel):
    purchases_attested: bool = False
    causes: list[CauseIn] = []                      # CauseIn.cause: CauseInput
    accepted_surpluses: list[SurplusAcceptanceIn] = []
    found_labels: list[FoundLabelIn] = []

class PendingOut(BaseModel):
    kind: Literal["recount", "surplus_above_tolerance", "used_label_found"]
    item: RefOut                 # the count item
    label: PendingLabelOut | None  # {portion_id, lot_code, label, label_code}
    quantity: Decimal | None     # display unit: the surplus or the label
    tolerance: Decimal | None    # display unit
    reason: Literal["other_count", "reversal", "unexplained_line", "unlotted_changed", "no_marker"] | None

class WarningOut(BaseModel):
    kind: Literal["order_open_at_cut", "order_completed_while_measuring", "recounted_after_cut",
                  "consumption_below_estimate", "purchase_after_marker"]
    item: RefOut | None
    order: OrderRefOut | None     # {id, code, recipe_name}
    real: Decimal | None          # display unit
    estimated: Decimal | None
    received_at: datetime | None  # purchase_after_marker

class PendingsOut(BaseModel):
    cut_at: datetime
    required: list[PendingOut]
    warnings: list[WarningOut]
    completeness: Literal["complete", "partial"]
    missing_items: int
```

## 6. Especificação técnica

### 6.1. Models e migração

- `stock_count_executions`: `cut_at` (nula), `completeness` (`CHECK IN ('complete', 'partial')`, nula), `missing_items` (nula, `>= 0`). ~~`CHECK cut_consistent`~~ (saiu, Revisão 1). A migração preenche `cut_at = submitted_at`.
- `stock_count_items`: `tolerance` (base, nula), `surplus_status` (`within_tolerance` ou `accepted`, nula), `surplus_reason` (nula; preenchida junto de `accepted`), `written_quantity` (base, assinada) e `written_value` (R$, 2 casas), nulas juntas.
- `stock_count_labels`: `outcome` (`missing`, `found_returned`, `found_justified` ou `pot`), `outcome_quantity` (base, assinada), `outcome_reason` (só `found_justified`), `returned_by_name` (128). `CHECK`s: `outcome` nulo com a quantidade nula; `found_justified` exige motivo e os demais não o têm.
- `CauseCode` não muda: os códigos antigos ficam no histórico.

### 6.2. Corte (119)

`submit` grava `cut_at = coalesce(cut_at, now)`: a recontagem devolve a execução a `in_progress` e o reenvio não move o corte. `cut_at` sai em `ExecutionListOut`.

### 6.3. Plano da baixa (`services/write_off.py`)

```python
async def plan(session, ctx, execution, *, lock: bool) -> WriteOffPlan:
    """What validating writes now, and what stops it: read with the stock items locked when `lock`.
    Never writes."""
```

Para cada item contado (não excluído), com a rodada viva:

1. **Sem marco** (rodada de antes da série) → pendência `recount` (`no_marker`).
2. **Linhas depois do marcador** (`get_lines_since` com `marker_entry`): `count_*` de outra contagem → `recount` (`other_count`); `reversal` → `recount` (`reversal`). No bruto, toda linha que não seja `purchase` também → `recount` (`unexplained_line`).
3. **Bruto (109):** referência = `marker_balance` + Σ das `purchase` depois do marcador com `effective_at <= marked_at`. Quantidade = Σ parcelas − referência. A `purchase` com recebimento depois do marco vira aviso `purchase_after_marker` e fica para a próxima contagem (C10, C26).
4. **Semi, "Sem lote" (100):** se o "Sem lote" de agora difere de `marker_unlotted` → `recount` (`unlotted_changed`); senão quantidade = Σ parcelas − `marker_unlotted`.
5. **Semi, etiquetas** (lidas de novo, agora, com `resolve_label` e `get_count_labels`):
   - **Faltou (111):** porcionada, `expected`, não lida e ainda `stored` ou `label_pending` → `missing_portions`; `outcome = missing`, `outcome_quantity = −quantidade`, `returned_by_name` da etiqueta (128). Lida ou devolvida depois do marco, `used` ou `replaced` agora: nada (C14).
   - **Pote lido (120):** linha do lote = peso − `pot_reference`; `outcome = pot`.
   - **Pote esperado e não lido:** sai o saldo do lote agora, se maior que zero; `outcome = pot`.
   - **Usada achada (112):** porcionada, lida com `was_used` e ainda `used` → pendência `used_label_found`. Resolvida com `return` → `found_portions`, `outcome = found_returned`; com `justify` → nada gravado, `outcome = found_justified` e o motivo. Se não está mais `used` (um cozinheiro devolveu), a pendência some (C22).
6. **Diferença do item** = soma das partes acima, menos as achadas (que têm pendência própria).

### 6.4. Pendências obrigatórias e avisos (113)

| Obrigatória | Quando | Como resolve |
|-------------|--------|--------------|
| `recount` | §6.3 itens 1, 2 e 4 | Recontar o item (Stock-Count 06) ou excluí-lo; não há aceite |
| `surplus_above_tolerance` | Diferença do item > tolerância (§6.5) | Lançar a compra (com recebimento antes do marco), recontar, excluir, ou `accepted_surpluses` com motivo |
| `used_label_found` | §6.3 item 5 | `found_labels` |
| Atestado | Sempre | `purchases_attested: true` |

| Aviso | Fonte |
|-------|-------|
| `order_open_at_cut`, `order_completed_while_measuring` | `get_count_orders(measuring_from = menor marco da contagem, cut_at)` |
| `recounted_after_cut` | Rodada viva com marco depois do corte |
| `consumption_below_estimate` | Bruto: consumo real (= −quantidade, quando falta) abaixo de 85% do estimado das OPs (`get_item_estimates`, janela (marco da última contagem validada, `marked_at`]; Revisão 1), estimado > 0 |
| `purchase_after_marker` | §6.3 item 3 |

### 6.5. Tolerância (50)

`tolerance = max(1% × marker_balance, 5)` em g ou ml, arredondada para baixo ao inteiro; **zero** para `un`. Constantes `SURPLUS_TOLERANCE_PERCENT = 1`, `SURPLUS_TOLERANCE_FLOOR = 5` e `CONSUMPTION_WARNING_PERCENT = 85`, provisórias. Gravada no item na validação. Sobra dentro dela grava com `surplus_status = within_tolerance`; acima, aceita, com `accepted` e o motivo.

### 6.6. Completa ou parcial (115, R18)

Completa quando nenhum item foi excluído e todo insumo de `list_countable_item_ids` (agora) é item contado. `missing_items` = os que faltam + os excluídos. Grava as duas colunas na validação.

### 6.7. `validate` e `pendings`

`pendings`: admin, `awaiting_validation`; o plano sem trava.

`validate`:
1. Trava a execução. `completed` → devolve a mesma (T15). Fora de `awaiting_validation` → erro. Sem contados ou com pendente: os erros atuais.
2. Ids das resoluções: item de `accepted_surpluses` fora dos contados, etiqueta de `found_labels` fora das lidas da contagem → `PENDING_ITEM_INVALID`; causa de item fora → `CAUSE_ITEM_INVALID` (Revisão 1). `justify` sem motivo → `VALIDATION_ERROR`. Resolução de pendência que sumiu é ignorada.
3. `purchases_attested` falso → `PURCHASES_NOT_ATTESTED`.
4. `lock_stock_items` de todos os insumos contados; o plano com a trava.
5. Pendência sem resolução → `VALIDATION_PENDINGS` com a lista; nada gravado.
6. `post_stock_count(reference=(stock_count, execution.id, CT-NNNN), lines, reason="Contagem CT-NNNN", cut_at)`, uma `CountLine` por item contado (mesmo sem diferença, pelo `last_counted_at`), `measured_at = marked_at`. `CountSurplusWithoutCostError` → `SURPLUS_WITHOUT_COST`; `CountBalanceNegativeError` → `COUNT_BALANCE_NEGATIVE`; ambos com os nomes. `CountLabelStateError` não acontece com os insumos travados e não é tratado.
7. Grava `written_*` por item (soma das linhas gravadas dele), `tolerance`, `surplus_status`, `surplus_reason`, `outcome*` das etiquetas, causas, `completeness`, `missing_items`, `ledger_marker_end` das rodadas; execução `completed`; evento `validated` com `details = {"items", "lines", "purchases_attested": true, "accepted_surpluses", "found_returned", "found_justified", "completeness"}`; `commit`.

### 6.8. Resultado

`written_quantity` e `written_value` vêm do item; `labels_missing` conta, antes de validar, as etiquetas `expected` não lidas e, depois, as de `outcome = missing` mais os potes esperados não lidos; `items_without_difference` conta os contados com diferença zero.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | No bruto, qualquer linha depois do marco que não seja compra exige recontagem | Depois da Inventory 29 e 31 só sobra a compra como movimento explicável; uma linha antiga desconhecida somaria a diferença duas vezes |
| D2 | Rodada sem marco exige recontagem | Não tem etiquetas nem "Sem lote" do marco; gravar contra a referência antiga seria adivinhar |
| D3 | O pote de lote inteiro usado e achado não tem pendência de etiqueta: o peso dele é sobra e segue a tolerância | A sobra já pede decisão do admin; duas pendências para a mesma quantidade confundiriam |
| D4 | Resolução de pendência que sumiu é ignorada; id fora da contagem é erro | A tela pode estar desatualizada (C22); um id estranho é erro do cliente |
| D5 | `written_*` e `outcome*` ficam gravados na contagem | O estorno (Stock-Count 17) e o relatório (Stock-Count 18) precisam do que saiu, sem refazer a conta |
| D6 | O aviso de consumo abaixo do estimado vale só para o bruto | O semi é explicado etiqueta por etiqueta; a compra não lançada é do bruto |
| D7 | `measuring_from` dos avisos de OP é o menor marco da contagem | "Durante a medição" começa no primeiro salvamento |

## 8. Ajustes em outras specs

- Stock-Count 06 (concluída): nota sobre o corpo novo, a saída do `MOVED_ITEMS_NOT_ACKNOWLEDGED` e as causas.
- Stock-Count 04 (concluída): nota sobre `cut_at`.

## 9. Critérios de aceite

- [x] Validar grava a diferença de cada insumo, tudo ou nada, com a data do fato = corte.
- [x] Compra recebida antes do marco e lançada depois entra na referência; depois do marco, vira aviso.
- [x] Etiqueta que faltou baixa; lida ou devolvida depois do marco, não; usada achada só com resolução.
- [x] Pendência sem resolução, atestado ausente, sobra sem custo e saldo negativo não gravam nada.
- [x] Migração, suíte completa e `check_harness.py` verdes.

## 10. Casos de teste

**`test_write_off_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Bruto: 10 kg a R$ 20,00, contado 7 kg | `count_consumption` −3 kg, R$ −60,00, `effective_at` = corte; `written_*`; `last_counted_at` = marco |
| 02 | Sem diferença | Nenhuma linha; `last_counted_at` gravado; `items_without_difference` 1 |
| 03 | **C10:** compra recebida antes do marco e lançada depois | Diferença zero; nada gravado |
| 04 | Compra recebida depois do marco | Aviso `purchase_after_marker`; a compra fica |
| 05 | **C11:** outra contagem gravou depois do marco | `recount` (`other_count`); validar → `VALIDATION_PENDINGS` |
| 06 | Estorno de compra depois do marco | `recount` (`reversal`) |
| 07 | Rodada sem marco | `recount` (`no_marker`) |
| 08 | Sobra de 3 g em 1 kg (piso 5 g); de 200 g | `within_tolerance`; pendência até o aceite com motivo, depois `accepted` |
| 09 | Sobra em `un` | Pendência com tolerância zero |
| 10 | Sobra sem custo médio, aceita | `409 SURPLUS_WITHOUT_COST`; nada gravado |
| 11 | Sem atestado | `422 PURCHASES_NOT_ATTESTED` |
| 12 | **C2:** semi com uma porção não lida, ainda guardada | `count_consumption` da porção; etiqueta `used`; `outcome = missing`; saldo do lote = soma das etiquetas |
| 13 | Porção não lida que a cozinha leu depois do marco (**C14**) | Nada gravado para ela |
| 14 | Porção devolvida por um cozinheiro e não encontrada | `returned_by_name` gravado |
| 15 | **C15:** pote de 5 kg, 1 kg lido, pesado 3,5 kg | Linha −500 g no lote; `outcome = pot` |
| 16 | Pote esperado e não lido | Sai o saldo do lote |
| 17 | **C16:** porção usada achada, `return` | `count_surplus`; etiqueta `stored`; `found_returned` |
| 18 | O mesmo com `justify` e motivo; sem motivo | Nada no livro, `found_justified`; `VALIDATION_ERROR` |
| 19 | **C22:** usada achada e devolvida por um cozinheiro antes de validar | A pendência some; nada gravado para ela |
| 20 | Semi "Sem lote" mudado depois do marco | `recount` (`unlotted_changed`) |
| 21 | Semi sem lote, contado 0,2 kg a menos | Linha sem lote |
| 22 | Pote descartado entre a pesagem e a validação, com sobra | `409 COUNT_BALANCE_NEGATIVE` ou baixa coerente; nunca negativo |
| 23 | Completa: todos os contáveis; um excluído; um insumo novo depois do início | `complete`; `partial` com `missing_items` |
| 24 | Causa antiga (`count_error`) no corpo; causa de item fora | `422 VALIDATION_ERROR`; `PENDING_ITEM_INVALID` |
| 25 | Validar duas vezes; duas ao mesmo tempo | A mesma resposta; uma grava, sem linha em dobro |
| 26 | Estoquista; outra empresa | `403`; `404` |
| 27 | Trilha e resultado depois de validar | Evento com os totais; `written_quantity` e `labels_missing` |
| 28 | Insumo inativo contado | Grava |
| 29 | Corte: enviar, recontar, reenviar | `cut_at` do primeiro envio; linhas com ele |

**`test_pendings_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 30 | **C9:** OP aberta no corte; concluída durante a medição | Avisos com código da OP |
| 31 | Consumo real 5 kg contra 8 kg estimado das OPs; 7,5 kg | Aviso; sem aviso |
| 32 | Item recontado depois do corte | Aviso `recounted_after_cut` |
| 33 | Lista sem saldo; estoquista; contagem fora de `awaiting_validation`; outra empresa | Sem campos de saldo; `403`; `409`; `404` |
