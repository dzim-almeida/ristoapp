# Stock-Count 71 — Reabrir um grupo enviado

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Backend (FastAPI) e Frontend (Vue 3 + TypeScript): pedido fechado, entregue numa só spec |
| Dependências | Stock-Count 50, 56, 57 |
| Bloqueia     | — |
| Referência   | Pedido do usuário de 2026-12-31; revisa as decisões 194 e 197 do [acordo da remodelagem](../../../docs/stock-count/ACORDO-REMODELAGEM-CONTAGEM.md) e a [ADR-004](../../../docs/stock-count/adr/ADR-004-REMODELAGEM-CONTAGEM.md). Sem frame |

## 1. Objetivo

Quem enviou um grupo por engano, ou viu um erro depois, abre o grupo de novo, corrige e envia outra vez, enquanto o administrador não finalizou a contagem.

## 2. Escopo

**Dentro:** rota de reabertura, evento na trilha com migração, botão "Reabrir grupo" nas telas de medição, do cozinheiro e de progresso, textos que diziam que não havia reabertura.

**Fora:** reabrir a contagem finalizada (a correção continua sendo a recontagem), estorno, reabertura de contagem validada.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/services/cards.py` | alterar | `reopen_card`; o `reopen_cards` da recontagem passa a `clear_submission` |
| `backend/src/modules/stock_count/services/recount.py` | alterar | usa o novo nome |
| `backend/src/modules/stock_count/routers/items.py` | alterar | rota |
| `backend/src/modules/stock_count/database/model/enums.py` | alterar | `EventType.CARD_REOPENED` |
| `backend/alembic/versions/<rev>_stock_count_card_reopened_event.py` | criar | CHECK do tipo de evento |
| `frontend/src/features/stock-count/` | alterar e criar | service, composable, `ReopenCardButton`, `MeasureView`, `CookCardView`, `GroupProgressCard`, `ExecutionProgressView`, `SubmitCardDialog`, trilha |

## 4. Contrato da API

`POST /api/v1/stock-count/executions/{execution_id}/cards/{card_id}/reopen`, sem corpo. Resposta `200` com `ExecutionOut`, ou `CookExecutionOut` para o cozinheiro (como o envio).

| Situação | Resposta |
|----------|----------|
| Responsável do grupo ou administrador | 200 |
| Outro usuário | 403 `CARD_NOT_YOURS` |
| Contagem finalizada, validada ou cancelada | 409 `EXECUTION_STATUS_INVALID` (cancelada ou validada, o cozinheiro já não vê a contagem: 404 `EXECUTION_NOT_FOUND`) |
| Grupo de outra contagem ou empresa | 404 `CARD_NOT_FOUND` (contagem de outra empresa: 404 `EXECUTION_NOT_FOUND`) |
| Grupo que já está aberto | 200 sem gravar nada |

## 6. Especificação técnica

- Ordem das travas igual à do envio e à da finalização: contagem, grupo, rodadas (`FOR UPDATE`).
- Limpa `submitted_at`, `submitted_by`, `submitted_by_name` do grupo.
- Volta a `open` só as rodadas com `submitted_at` igual ao do grupo, de itens não excluídos, com `submitted_at`, `ledger_marker_end` e `moved_during_count` no estado de rodada aberta. Medições, etiquetas lidas e `marker_*` ficam.
- Evento `card_reopened` com `details = {"card": <nome do grupo>}`.

## 7. Decisões desta spec

1. **Quem reabre:** o responsável do grupo (qualquer papel) ou o administrador (usuário, 2026-12-31). É a mesma regra do envio.
2. **Até quando:** até a finalização (usuário, 2026-12-31).
3. **Só o último envio:** numa contagem que voltou por recontagem, os itens já conferidos não reabrem.
4. **Item excluído depois do envio** não reabre: o envio e a finalização também o ignoram.
5. **Tela:** "grupo", nunca "cartão".

## 9. Critérios de aceite

- [x] Responsável (cozinheiro, estoquista) e admin reabrem, corrigem e reenviam; outro usuário recebe 403.
- [x] Reabrir e finalizar ao mesmo tempo não deixam estado misto.
- [x] A migração sobe e o `alembic check` não acha diferenças; uma head só.
- [x] O botão some depois da finalização; a tela volta a ser editável sem recarregar.
- [x] Verificação no navegador com os três papéis.

## 10. Casos de teste

**`test_card_reopen_api.py`:** 1 o cozinheiro reabre o próprio grupo (rodadas abertas, medições e marca mantidas, contagem em andamento); 2 o estoquista responsável reabre; 3 o admin reabre o de outro; 4 outro usuário recebe 403; 5 repetir não grava nada; 6 grupo de outra contagem ou empresa: 404; 7 finalizada e cancelada: 409 (cozinheiro, depois de cancelada: 404); 8 depois de recontagem, só os itens do último envio reabrem; 9 item excluído depois do envio não reabre; 10 reabrir e reenviar sem mexer, com o estoque movimentado, marca o item; 11 editar um item movimentado depois de reabrir pede o recomeço; 12 a trilha registra quem reabriu qual grupo.

**`test_card_reopen_concurrency.py`:** 13 finalização primeiro, reabertura recusada; 14 reabertura primeiro, finalização recusada por grupo não enviado.

**`test_card_reopen_migration.py`:** 15 o downgrade recusa enquanto há evento `card_reopened`.

**Frontend:** 16 botão para quem pode nas três telas; 17 confirmação chama a rota e atualiza as consultas (as do admin e a do cozinheiro); 18 contagem finalizada no meio: mensagem e tela atualizada; 19 textos sem "o administrador pede a recontagem" enquanto não finalizada; 20 a trilha mostra "Grupo reaberto".
