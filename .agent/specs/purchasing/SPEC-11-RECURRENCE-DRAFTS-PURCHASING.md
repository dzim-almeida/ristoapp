# Purchasing 11 — Rascunho gerado pela recorrência e o status "Expirado"

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI) |
| Dependências | [Purchasing 10](./SPEC-10-RECURRENCES-PURCHASING.md) (recorrência, colunas e migração); [Purchasing 02](./completed/SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (rascunho, `pricing`, `BuiltLine`) |
| Bloqueia     | Specs de frontend da Onda 3 (fase 4): a tela chama a geração ao abrir Compras e mostra o "Expirado" |
| Referência   | [Acordo](../../docs/purchasing/ACORDO.md) decisões 10, 12, 13 (corrigida) e 14; [V2](../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) R-02 a R-06, §10, §12 (recorrência idempotente), Q-01, Q-06. Sem frame |

> **Aprovada pelo usuário em 2026-12-19**, com as recomendações A de Q1 a Q4 e as decisões leves da Onda 3. **Q2 A** (como a geração é chamada) (rota própria `POST /recurrences/generate`, chamada pela tela ao abrir Compras). Ver o índice, [perguntas da Onda 3](./README.md#perguntas-da-onda-3).

---

## 1. Objetivo

Ao abrir Compras, gerar o **rascunho** de cada recorrência ativa com ocorrência vencida (R-02), **só a mais recente** quando várias passaram sem acesso (R-05), sem agendador e sem notificação (decisão 14). Na **mesma transação**, o rascunho ainda não enviado da ocorrência anterior da mesma recorrência **expira** (R-04, Q-01): status **"Expirado"**, terminal, sem edição, confirmação, cancelamento nem descarte (decisão 13 corrigida, Q-06). "Enviado" é a compra "Feita" (P-05). Rascunho comum (sem recorrência) **não** expira (Q3′ A). O rascunho gerado é um rascunho como os outros: aceita insumos a mais e se edita, confirma e descarta pela Purchasing 02 (R-03, R-06).

## 2. Escopo

**Dentro do escopo**
- `POST /api/v1/purchasing/recurrences/generate` (idempotente).
- `PurchaseDisplayStatus.EXPIRED`; `recurrence` e `expired_at` em `PurchaseOut` e `PurchaseListOut`; filtro `status=expired` na lista.
- Recusas `PURCHASE_EXPIRED` em editar, confirmar, descartar e cancelar.
- Linhas do rascunho gerado (§6.3) e a concorrência da geração (§6.4).

**Fora do escopo**
- Cadastro, calendário, pausar e excluir: [Purchasing 10](./SPEC-10-RECURRENCES-PURCHASING.md).
- Reabrir um expirado: não existe (acordo §7; Q-06). Para continuar, cria-se outra compra.
- Expirar rascunho por prazo: não existe (Q3′ A).
- Avisar alguém (notificação, WhatsApp): fora (acordo §7).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/purchasing/routers/recurrences.py` | alterar | `POST /recurrences/generate`, antes de `/{recurrence_id}` |
| `backend/src/modules/purchasing/schemas/recurrences.py` | alterar | `GenerationOut` e afins (§5.1) |
| `backend/src/modules/purchasing/schemas/purchases.py` | alterar | `PurchaseDisplayStatus.EXPIRED`, `PurchaseRecurrenceRefOut`, `recurrence` e `expired_at` em `PurchaseOut` e `PurchaseListOut` (§5.2) |
| `backend/src/modules/purchasing/services/recurrence_generation.py` | criar | A geração (§6.1 a §6.4) |
| `backend/src/modules/purchasing/services/purchase_lines.py` | alterar | `build_generated_lines` (§6.3), ao lado de `build_lines` |
| `backend/src/modules/purchasing/services/purchases.py` | alterar | `PURCHASE_EXPIRED` em editar, confirmar, descartar e cancelar (§6.5) |
| `backend/src/modules/purchasing/services/purchase_reads.py` | alterar | `recurrence`, `expired_at`; ordem da lista com `status=expired` (§6.6) |
| `backend/src/modules/purchasing/database/repository.py` | alterar | Vencidas com trava, rascunhos a expirar, ordem da lista (§6.7) |
| `backend/src/modules/purchasing/errors.py` | alterar | `purchase_expired` |
| `backend/src/modules/purchasing/README.md` | alterar | `services/recurrence_generation.py` |
| `backend/tests/modules/purchasing/test_recurrence_generation.py` | criar | Casos 01 a 28 |
| `backend/tests/modules/purchasing/test_expired_purchases.py` | criar | Casos 29 a 38 |
| `backend/tests/modules/purchasing/test_recurrence_generation_concurrency.py` | criar | Casos 39 a 44 (`committed_company`) |

Conferido no código (2026-12-19):
- `purchases._lock_draft` (`services/purchases.py`) recusa `PURCHASE_NOT_DRAFT` para todo status que não é rascunho; `cancel_purchase` cancela qualquer não rascunho sem recebimento ativo. Os dois ganham o ramo `expired` **antes** das recusas atuais (§6.5).
- `receipts.receive_delivery`, `close_purchase`, `cancel_receipt` e `correct_receipt` já recusam o que não é `placed`/`completed` com `PURCHASE_NOT_PLACED`: o expirado cai nessa recusa sem mudança.
- `repository.list_purchases` ordena por `updated_at` desc só com `status == "draft"`; ganha `expired` (§6.7).
- `PurchaseDisplayStatus` é um `StrEnum` do schema; o frontend valida a situação com `z.enum(['draft','placed','completed','cancelled'])` (`frontend/src/features/purchasing/schemas/purchase.schema.ts:16`). Com a geração só chamada pela tela nova, nenhuma tela da Onda 2 recebe `expired` antes da spec de frontend da Onda 3 (ver §8; aprendizado `learn/2026-12-18-frame-fields-missing-from-api.md`).
- Aprendizados aplicados: trava com `FOR NO KEY UPDATE` + `populate_existing` (`_shared/2026-11-05`, `_shared/2026-12-12`); desfazer parte com `begin_nested` (`_shared/2026-10-29`); colunas amarradas por `CHECK` preenchidas depois das leituras (`_shared/2026-10-29-autoflush-check-by-status.md`); datas comparadas como instantes (`_shared/2026-12-16`).

## 4. Contrato da API

Prefixo `/api/v1/purchasing`. `PurchasingContext` (admin e estoquista; cozinheiro `403 FORBIDDEN_ROLE`).

### 4.1. `POST /recurrences/generate` — gerar os rascunhos vencidos

Sem corpo. `200 SuccessResponse[GenerationOut]` (o mesmo status com ou sem rascunho novo: a chamada é idempotente). A tela chama ao abrir qualquer tela de Compras (lista, Visão Geral, rascunho por link direto), antes de ler; erro na geração não impede a tela de seguir (T-03).

Sem erros de negócio: linha que não pode entrar no rascunho fica de fora e é relatada (§6.3); nenhuma recorrência impede a geração das outras.

### 4.2. Mudanças nas rotas da Purchasing 02

| Rota | Mudança |
|------|---------|
| `GET /purchases` | `status=expired` aceito (ordem `updated_at` desc, como os rascunhos). Sem `status`: continua Feito, Concluído e Cancelado (expirado só pelo filtro) |
| `GET /purchases/{purchase_id}` | `status="expired"`, `expired_at`, `recurrence` |
| `PATCH /purchases/{purchase_id}`, `POST .../confirm` | Expirado → `409 PURCHASE_EXPIRED` |
| `DELETE /purchases/{purchase_id}` | Expirado → `409 PURCHASE_EXPIRED` (expirado é terminal e fica no histórico) |
| `POST .../cancel` | Expirado → `409 PURCHASE_EXPIRED` |
| Entrega, Concluir, estornar, corrigir (Purchasing 04) | Sem mudança: `409 PURCHASE_NOT_PLACED` |

| Código | Status | Quando |
|--------|--------|--------|
| `PURCHASE_EXPIRED` (do acordo §4) | `409` | Editar, confirmar, descartar ou cancelar um rascunho expirado |

Mensagem (texto de tela, aguarda o design): "Este rascunho expirou porque a recorrência gerou o rascunho da ocorrência seguinte."

## 5. Schemas

### 5.1. `schemas/recurrences.py`

```python
class RecurrenceRefOut(BaseModel):
    id: uuid.UUID
    name: str


class GeneratedDraftOut(BaseModel):
    purchase: GeneratedPurchaseRefOut  # Purchasing 10 §5: id, code, status ("draft"), occurrence_on
    recurrence: RecurrenceRefOut
    items_count: int
    estimated_total: Decimal  # 2 places
    skipped_items: list[str]  # names of the lines left out (inactive or semi-prepared item, package unavailable)
    without_supplier_items: list[str]  # names of the lines that went without their supplier (unlinked or inactive)


class ExpiredDraftOut(BaseModel):
    purchase: GeneratedPurchaseRefOut  # status "expired"
    recurrence: RecurrenceRefOut


class GenerationOut(BaseModel):
    generated: list[GeneratedDraftOut]  # by recurrence name
    expired: list[ExpiredDraftOut]  # by recurrence name
```

### 5.2. `schemas/purchases.py`

```python
class PurchaseDisplayStatus(StrEnum):  # decision 12
    DRAFT = "draft"
    EXPIRED = "expired"  # a recurrence draft replaced by the next occurrence (R-04); terminal
    PLACED = "placed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class PurchaseRecurrenceRefOut(BaseModel):
    id: uuid.UUID | None  # None once the recurrence was deleted (Purchasing 10 §6.7)
    name: str  # copy of when it generated
    occurrence_on: date
```

`PurchaseOut` e `PurchaseListOut` ganham `recurrence: PurchaseRecurrenceRefOut | None` (compra que não veio de recorrência: `None`) e `expired_at: datetime | None`. Campos acrescentados: não quebra o contrato (`api-contract.md` §7.2).

## 6. Especificação técnica

### 6.1. A geração (`recurrence_generation.generate_drafts`)

Com `now = datetime.now(UTC)` lido uma vez e `today = local_today(DEFAULT_TIMEZONE, now)` (Purchasing 10 §6.4, D4):

1. **Vencidas, sem trava:** `repository.due_recurrence_ids(company_id, today)`: `status = 'active' AND next_occurrence_on <= today`, pelo índice `ix_purchase_recurrences_company_status_next`. Nenhuma → `GenerationOut([], [])`, sem escrita (o caso comum: uma consulta).
2. **Trava as vencidas**, `FOR NO KEY UPDATE` + `populate_existing`, **por `id`**, e confere de novo com o fuso de cada uma (`local_today(recurrence.timezone, now)`): a que deixou de estar vencida (outra geração, pausa ou edição comitada antes) sai.
3. **Ocorrência a gerar** de cada uma: `occurrence = max(occurrences(next_occurrence_on .. today))` (R-05: só a mais recente; as anteriores não geram nada).
4. **Expira** os rascunhos da mesma recorrência com `occurrence_on < occurrence` e `status = 'draft'`, travados (`FOR NO KEY UPDATE`, por `id`): `status = 'expired'`, `expired_at = now`, `updated_at = now`. As linhas ficam como estão. Compra Feita, Concluída ou Cancelada não muda (R-04: "enviado" não expira).
5. **Linhas** de todas as recorrências travadas numa passada (§6.3), com leituras em lote do `inventory` para a união dos insumos.
6. Para cada recorrência, em `session.begin_nested()`: `next_code_number` → compra `draft` com `name = recurrence.name`, `normalized_name`, `description = recurrence.description`, `created_by = ctx.user_id`, `created_by_name = ctx.name`, `recurrence_id`, `recurrence_name = recurrence.name`, `occurrence_on = occurrence`, `created_at = updated_at = now` → linhas (`position` = índice). `IntegrityError` em `uq_purchases_recurrence_occurrence` (rede de segurança; sob a trava não acontece) → desfaz o savepoint e segue sem esta recorrência.
7. Recorrência: `last_occurrence_on = occurrence`; `next_occurrence_on` pela fórmula da Purchasing 10 §6.4 (com `last_occurrence_on + 1`, sempre depois de hoje). `updated_at` **não** muda (gerar não é editar; o token de quem está editando a recorrência continua valendo).
8. Um `commit` para tudo. Logs (§6.8). Devolve `GenerationOut`.

Ordem e tamanho: até 50 recorrências por empresa (Purchasing 10 D7), cada uma com até 100 linhas. Uma consulta de recorrências, uma de linhas, uma de rascunhos a expirar e quatro leituras do `inventory`, fixas; o contador e os `INSERT` crescem com o número de rascunhos gerados.

### 6.2. Exemplos (para os testes)

| Recorrência | Hoje (São Paulo) | `next_occurrence_on` antes | Gera | Expira | `next_occurrence_on` depois |
|-------------|------------------|----------------------------|------|--------|-----------------------------|
| Semanal seg, rascunho de 15/12 aberto | seg 22/12, 08:00 | 22/12 | 22/12 | o de 15/12 | 29/12 |
| Semanal seg, rascunho de 15/12 já Feito | seg 22/12 | 22/12 | 22/12 | nada | 29/12 |
| Semanal seg, sem acesso desde 01/12 | qua 24/12 | 08/12 | 22/12 (só) | o de 01/12, se aberto | 29/12 |
| Semanal seg | dom 21/12, 23:30 (02:30 UTC de seg) | 22/12 | nada | nada | 22/12 |
| Mensal dia 31 | 28/02/2027 | 28/02/2027 | 28/02 | o de 31/01, se aberto | 31/03 |
| Pausada com rascunho de 15/12 aberto | 22/12 | `NULL` | nada | nada (pausa não expira) | `NULL` |

### 6.3. Linhas do rascunho gerado (`purchase_lines.build_generated_lines`)

O rascunho gerado já nasce **válido para salvar e confirmar** (as mesmas regras da Purchasing 02 §4.8), sem recusar a geração. Para cada linha da recorrência, com o estado de agora:

| Situação | O que a linha vira |
|----------|--------------------|
| Insumo inativo ou semi-preparado | Fica **de fora**; o nome vai para `skipped_items` |
| Embalagem que não está entre as ativas do insumo (inativa ou apagada) | Fica **de fora** (`skipped_items`): trocar por unidade mudaria a quantidade |
| Unidade incompatível com a base do insumo | Fica de fora (`skipped_items`) |
| Fornecedor sem vínculo com o insumo, ou inativo | Entra **sem fornecedor** (o preço de referência cai para a última compra); o nome vai para `without_supplier_items` |
| O resto | Entra como na recorrência |

As linhas que entram são `BuiltLine` (Purchasing 02 §6.2): cópia do insumo de agora, embalagem com o nome e o fator **atuais**, `quantity_base`, fornecedor, preço de referência pelo `pricing` (decisão 11) e `estimated_total`. Mesmas leituras em lote do `build_lines` (`get_stock_items`, `get_item_packages`, `get_item_supplier_links`, `get_last_purchases`), uma vez para todas as recorrências travadas. Recorrência com todas as linhas de fora gera um **rascunho vazio** (válido, R-03: a equipe inclui os insumos), relatado em `skipped_items`.

A Purchasing 10 §6.9 (`problem`) mostra a mesma regra na tela da recorrência antes da geração.

### 6.4. Concorrência e idempotência

- **Idempotência:** a geração só olha `next_occurrence_on <= today`, e a própria geração empurra `next_occurrence_on` para depois de hoje no mesmo `commit`. A segunda chamada (outra aba, outro usuário) espera a trava, relê (`populate_existing`) e não acha nada vencido. Rede de segurança: `uq_purchases_recurrence_occurrence` (decisão 14). Descartar o rascunho gerado **não** o faz voltar: a recorrência lembra `last_occurrence_on`.
- **Ordem das travas:** recorrências (por `id`) → contador (`next_code_number`, upsert) → rascunhos a expirar (por `id`). Nenhum outro caso de uso trava compra e depois recorrência: editar e confirmar o rascunho travam só a compra; editar, pausar e excluir a recorrência travam a recorrência e, no excluir, atualizam as compras dela depois (mesma ordem). Sem ciclo.
- **Geração × confirmar o rascunho antigo:** serializados pela trava da compra. Confirmar antes: a geração acha `placed` e não expira. Gerar antes: o confirmar acha `expired` → `409 PURCHASE_EXPIRED`.
- **Geração × editar a recorrência:** serializados pela trava da recorrência; o rascunho sai com as linhas de antes ou de depois, nunca uma mistura.
- **Geração × pausar ou excluir:** a geração que trava depois da pausa ou da exclusão não acha a recorrência vencida (ou não a acha), e não gera.
- **Geração × criar compra comum:** o contador é por upsert (Purchasing 01 §6.4): números distintos.
- **Atomicidade:** expirar o antigo e criar o novo no mesmo `commit` (decisão 14); qualquer falha inesperada desfaz tudo e responde `500` (nada fica meio gerado).

### 6.5. Recusas do expirado (`services/purchases.py`)

| Caso de uso | Ordem das recusas |
|-------------|-------------------|
| `_lock_draft` (editar, confirmar) | não encontrada → **`PURCHASE_EXPIRED`** → `PURCHASE_NOT_DRAFT` → `PURCHASE_CHANGED` |
| `discard_purchase` | não encontrada → **`PURCHASE_EXPIRED`** → `PURCHASE_NOT_DRAFT` |
| `cancel_purchase` | não encontrada → `PURCHASE_ALREADY_CANCELLED` → **`PURCHASE_EXPIRED`** → `PURCHASE_IS_DRAFT` → `PURCHASE_HAS_RECEIPTS` |

### 6.6. Leituras (`purchase_reads`)

- `PurchaseOut` e `PurchaseListOut`: `recurrence` montado das cópias (`recurrence_name`, `occurrence_on`) e do `recurrence_id` (pode ser `None`), sem consulta a mais. `expired_at` da coluna.
- Expirado no detalhe: como o rascunho (`orders = []`), **sem** o contexto de estoque das linhas (Purchasing 02 §6.7b é só do rascunho editável: o expirado mostra a cópia, como a compra Feita).
- `estimated_total` do expirado: a soma das linhas (como o rascunho; nunca foi congelado).

### 6.7. Repository

`due_recurrence_ids(...)`, `lock_recurrences(..., ids)` (por `id`, `FOR NO KEY UPDATE`, `populate_existing`), `get_recurrence_items_of(..., recurrence_ids)` (uma consulta), `lock_drafts_to_expire(..., pairs)` (os rascunhos `draft` das recorrências com `occurrence_on` menor que a da geração, por `id`, `FOR NO KEY UPDATE`), e a ordem `updated_at` desc também para `status == "expired"` em `list_purchases`. Todos com `company_id` no `where`.

### 6.8. Logs

`purchase_recurrence_draft_generated` (`recurrence_id`, `purchase_id`, `purchase_number`, linhas, linhas de fora, linhas sem fornecedor), `purchase_expired` (`recurrence_id`, `purchase_id`, `purchase_number`). Nunca nome, valores em R$ ou nome de insumo.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A geração é uma rota própria (`POST /recurrences/generate`), chamada pela tela ao abrir Compras | **Q2 A (aprovada em 2026-12-19).** "Ao acessar Compras" (R-02) sem escrever dentro de um `GET` (leitura sem efeito colateral); a tela da Onda 2, que não chama a rota, nunca vê `expired` |
| D2 | Só a ocorrência mais recente gera; as anteriores não viram nada | R-05 |
| D3 | O rascunho anterior da mesma recorrência expira na transação que gera o novo; pausa, edição e exclusão não expiram | Decisão 14 e R-04: o que expira é a chegada da próxima ocorrência |
| D4 | Expirado é terminal: não edita, não confirma, não cancela, não se descarta | Decisão 13 corrigida e Q-06 ("Expirado é terminal"); descartar apagaria o registro de que a ocorrência passou sem compra |
| D5 | Linha que não pode entrar fica de fora (ou entra sem fornecedor), relatada na resposta; a geração nunca falha por regra de negócio | Uma recorrência com um insumo inativado não pode travar as outras nem o acesso a Compras; o rascunho nasce confirmável |
| D6 | Nome e descrição do rascunho = os da recorrência; quem gera é quem abriu Compras | O rascunho é a compra daquela ocorrência; `AuditMixin` exige um usuário, e quem abriu Compras é quem disparou a geração |
| D7 | Gerar não muda o `updated_at` da recorrência | Não é edição: quem está com a tela de edição aberta não pode receber `RECURRENCE_CHANGED` por causa de um acesso a Compras |
| D8 | Expirado fora da lista padrão, por filtro (`status=expired`), por `updated_at` desc | Como os rascunhos (Q-04): a lista padrão é das compras feitas |
| D9 | Expirado mostra a cópia das linhas, sem o contexto de estoque | Não se edita mais; ler estoque seria custo sem uso |

## 8. Ajustes em outras specs e docs (ao concluir)

- [Purchasing 02](./completed/SPEC-02-PURCHASES-DRAFTS-PURCHASING.md): nota de revisão — `expired` em `PurchaseDisplayStatus`, `recurrence` e `expired_at` na saída, `PURCHASE_EXPIRED` nas recusas (§6.5).
- **Spec de frontend da Onda 3 (fase 4):** o `purchaseStatusSchema` passa a aceitar `expired`, os schemas ganham `recurrence` e `expired_at`, e a tela chama `POST /recurrences/generate` ao entrar em `/compras` (o enum fechado do frontend quebraria com um `expired` vindo do detalhe: aprendizado `learn/2026-12-18-frame-fields-missing-from-api.md`). Backend e frontend da Onda 3 sobem juntos na `feat/purchasing`.
- `docs/purchasing/ACORDO.md` §4: `PURCHASE_EXPIRED` sai do "só na Onda 3" e ganha a rota de geração (nota, ao concluir).
- `docs/purchasing/SUMMARY.md`, `CHANGELOG.md`; [índice](./README.md).

## 9. Critérios de aceite

- [ ] Geração do rascunho da ocorrência vencida, só a mais recente, com o anterior expirado na mesma transação (casos 01 a 12).
- [ ] Fuso e virada do dia em São Paulo, independentes do fuso da sessão do banco (casos 13 a 15).
- [ ] Linhas de fora e sem fornecedor relatadas; rascunho gerado confirmável sem erro (casos 16 a 22).
- [ ] Idempotência: chamar de novo, descartar o gerado, pausar e excluir não geram de novo (casos 23 a 26).
- [ ] Cozinheiro `403`; nada de outra empresa é gerado, expirado ou lido (casos 27, 28).
- [ ] Expirado terminal com `409 PURCHASE_EXPIRED`, na lista só pelo filtro, com `recurrence` e `expired_at` (casos 29 a 38).
- [ ] Concorrência sem `500`, sem rascunho dobrado e sem `DeadlockDetected` (casos 39 a 44).
- [ ] Suíte completa do backend verde.

## 10. Casos de teste

`now` fixo nos testes (o serviço recebe `now` por parâmetro interno, padrão o relógio), em UTC.

### `test_recurrence_generation.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | Nenhuma recorrência vencida | `200`, `generated=[]`, `expired=[]`; nada gravado; uma consulta |
| 02 | Semanal seg vencida hoje, 2 linhas | Um rascunho `CP-NNNN` com o nome e a descrição da recorrência, `recurrence` (id, nome, `occurrence_on` hoje), 2 linhas com preço de referência; `next_occurrence_on` = próxima seg; `last_occurrence_on` = hoje |
| 03 | Mesma chamada de novo | `generated=[]`; um rascunho só |
| 04 | Rascunho de 15/12 aberto, nova ocorrência 22/12 | O de 15/12 `status="expired"`, `expired_at`; o de 22/12 `draft`; os dois em `GenerationOut` |
| 05 | Rascunho de 15/12 já Feito | Não expira; o de 22/12 é gerado |
| 06 | Rascunho de 15/12 descartado | Nada a expirar; o de 22/12 é gerado |
| 07 | Sem acesso de 01/12 a 24/12 (semanal seg) | Só o de 22/12 (R-05); o de 01/12, se aberto, expira; 08/12 e 15/12 não existem |
| 08 | Duas recorrências vencidas e uma não | Dois rascunhos, por nome em `generated` |
| 09 | Recorrência pausada com rascunho aberto e data vencida | Nada gerado nem expirado |
| 10 | Mensal dia 31 em 28/02/2027 | Gera 28/02; `next_occurrence_on = 31/03` |
| 11 | Rascunho gerado editado com um insumo a mais (`PATCH`) e confirmado | `200` nos dois (R-03); compra Feita com `recurrence` |
| 12 | Rascunho comum (sem recorrência) muito antigo | Nunca expira |
| 13 | Semanal seg, `now` = dom 23:30 em São Paulo (seg 02:30 UTC) | Nada gerado |
| 14 | Semanal seg, `now` = seg 00:05 em São Paulo (03:05 UTC) | Gerado, `occurrence_on` = seg |
| 15 | Caso 14 com a sessão do banco em `America/Sao_Paulo` (`PGTZ`) | Mesmo resultado |
| 16 | Linha com insumo inativado depois de salvar a recorrência | Fora do rascunho; nome em `skipped_items` |
| 17 | Linha com embalagem inativada; com embalagem apagada | Fora; `skipped_items` |
| 18 | Linha com fornecedor desvinculado; com fornecedor inativo | Linha sem fornecedor, referência da última compra; nome em `without_supplier_items` |
| 19 | Embalagem com o fator mudado depois de salvar a recorrência | Linha com o fator atual e a `quantity_base` refeita |
| 20 | Todas as linhas de fora | Rascunho vazio gerado (`items=[]`), relatado |
| 21 | Rascunho gerado com linhas fora e sem fornecedor, confirmado direto | `200`, `placed` (nasce válido) |
| 22 | Preço do fornecedor mudou entre salvar a recorrência e a geração | O rascunho tem o preço do dia da geração |
| 23 | Descartar o rascunho gerado e chamar a geração de novo no mesmo dia | Não gera de novo |
| 24 | Pausar e reativar no mesmo dia depois da geração | `next_occurrence_on` > hoje; nada gerado |
| 25 | Excluir a recorrência com rascunho aberto; chamar a geração | O rascunho fica `draft`, `recurrence.id=null`, nome e data copiados; nada gerado |
| 26 | Rascunho aberto de recorrência excluída, depois de uma semana | Não expira |
| 27 | Cozinheiro chama a geração | `403 FORBIDDEN_ROLE` |
| 28 | Recorrências vencidas na empresa B; chamada pela empresa A | Nada da B gerado nem expirado |

### `test_expired_purchases.py`

| # | Caso | Esperado |
|---|------|----------|
| 29 | `PATCH` num expirado | `409 PURCHASE_EXPIRED` |
| 30 | `confirm` num expirado (mesmo com token certo) | `409 PURCHASE_EXPIRED` |
| 31 | `DELETE` num expirado | `409 PURCHASE_EXPIRED`; continua lá |
| 32 | `cancel` num expirado | `409 PURCHASE_EXPIRED` |
| 33 | Entrega e Concluir num expirado | `409 PURCHASE_NOT_PLACED` |
| 34 | Detalhe do expirado | `status="expired"`, `expired_at`, `recurrence`; linhas sem `stock`, `category`, `last_purchase`, `packages`; `orders=[]` |
| 35 | Lista sem `status` | Sem expirados nem rascunhos |
| 36 | Lista `status=expired` | Só expirados, por `updated_at` desc, com `recurrence` |
| 37 | Lista `status=draft` | Rascunho gerado com `recurrence`; rascunho comum com `recurrence=null` |
| 38 | Expirado da empresa B no detalhe | `404 PURCHASE_NOT_FOUND` |

### `test_recurrence_generation_concurrency.py` (`committed_company`, provado com as travas desligadas)

| # | Caso | Esperado |
|---|------|----------|
| 39 | Duas gerações ao mesmo tempo | Um rascunho por recorrência; a outra chamada `generated=[]`; nunca `500` |
| 40 | Geração × `confirm` do rascunho anterior | Ou Feito e não expira, ou expira e o `confirm` recebe `409 PURCHASE_EXPIRED` |
| 41 | Geração × `PATCH` da recorrência trocando as linhas | O rascunho tem as linhas de antes ou as de depois, inteiras; o `PATCH` não recebe `RECURRENCE_CHANGED` |
| 42 | Geração × pausar | Ou gera e pausa depois, ou pausa e não gera |
| 43 | Geração × excluir a recorrência | Ou gera (e a exclusão desvincula o rascunho novo), ou exclui e não gera; sem `DeadlockDetected` |
| 44 | Geração × `POST /purchases` | Códigos distintos e seguidos |
