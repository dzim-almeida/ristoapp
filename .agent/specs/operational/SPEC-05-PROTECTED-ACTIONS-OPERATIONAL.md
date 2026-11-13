# Operational 05 — Ações protegidas: concluir, cancelar, perda, descarte e perda de vencidos

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI, alterações em `production` e `inventory`) |
| Dependências | Operational 04 |
| Bloqueia     | Operational 08 |
| Referência   | [acordo](../../docs/operational/ACORDO.md) decisões 10, 11, 14, 15, 31, 32, 43, 47, 49 |

## 1. Objetivo

Exigir cozinheiro e PIN nas ações que alteram estoque de forma irreversível ou definem responsabilidade: concluir OP, todo tipo de cancelamento (insumos não usados e perda), perda, descarte de lote e perda de vencidos. Separação, devolução e abertura continuam sem PIN.

## 2. Escopo

**Dentro do escopo**
- Corpo das rotas protegidas passa a receber `operator_id` e `pin`.
- Uso de `verify_and_build_action_context` (spec 03) em cada rota protegida, na mesma transação.
- Registro de `closed_by`, responsável final e eventos (spec 04).
- Evento `protected_action` em `operational_device_events` (decisão 31).
- `device_id` nos lançamentos das ações.

**Fora do escopo**
- Separação e devolução: sem alteração (decisão 42).
- Abertura: sem PIN (decisão 13).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/production/routers/orders.py` | alterar | Rotas de concluir e cancelar recebem `operator_id`, `pin` e o contexto de dispositivo |
| `backend/src/modules/production/schemas/orders.py` | alterar | `CompletionRequest` e `CancellationRequest` ganham `operator_id`, `pin`, `responsible_user_id` |
| `backend/src/modules/production/services/closing.py` | alterar | `complete`, `cancel` e `loss` usam o contexto autenticado |
| `backend/src/modules/inventory/routers/lots.py` | alterar | Rota de descarte recebe `operator_id` e `pin` |
| `backend/src/modules/inventory/services/lots.py` | alterar | `discard_lot` usa o contexto autenticado |
| `backend/src/modules/inventory/routers/separations.py` | alterar | Rota de perda de vencidos (`expired-losses`) recebe `operator_id` e `pin` |
| `backend/src/modules/inventory/services/separations.py` | alterar | `expired_losses` usa o contexto autenticado |
| `backend/src/modules/operational/service_events.py` | usar | Escrita do evento `protected_action` |
| `backend/tests/production/test_protected_actions.py` | criar | Testes desta spec |
| `backend/tests/inventory/test_protected_actions.py` | criar | Testes desta spec |

Nota: esta spec altera `production` e `inventory`. Ver a observação de módulo na README da série.

## 4. Contrato da API

Todas as rotas abaixo exigem o token de dispositivo e o corpo com `operator_id` e `pin`. Sessão de usuário nessas rotas retorna `401` (a ação só existe pelo dispositivo, decisão 34).

| Rota | Corpo novo | Erros novos |
|------|------------|-------------|
| `POST /api/production/orders/{id}/complete` | `operator_id`, `pin`, `responsible_user_id` | `401 INVALID_PIN`; `423 OPERATOR_BLOCKED`; `423 DEVICE_BLOCKED`; `403 OPERATOR_NOT_ALLOWED` |
| `POST /api/production/orders/{id}/cancel` | `operator_id`, `pin`, `responsible_user_id`, `kind` (`unused` ou `loss`) | os mesmos |
| `POST /api/inventory/lots/{id}/discard` | `operator_id`, `pin` | os mesmos |
| `POST /api/inventory/separations/expired-losses` | `operator_id`, `pin`, `lot_ids` | os mesmos |

- A rota de perda usa `kind = loss` no cancelamento (os tipos de cancelamento são "insumos não usados" e "houve perda", como no design).
- A resposta de sucesso não muda na forma. Ela ganha `closed_by_name` e `responsible_name` quando aplicável.

## 5. Schemas

- `ProtectedActionAuth { operator_id: UUID, pin: str (4 dígitos), responsible_user_id: UUID | None }`, reutilizado pelos corpos acima.
- `responsible_user_id` vazio assume o próprio `operator_id`.

## 6. Especificação técnica

**Fluxo de qualquer ação protegida:**
1. A dependência de dispositivo confere o token.
2. O serviço chama `verify_and_build_action_context(session, device, operator_id, pin)` (spec 03). Erro de PIN ou bloqueio para aqui, com o contador já atualizado.
3. O serviço faz a ação de negócio existente, sem mudança de regra.
4. Grava o responsável final e o histórico (spec 04), com `closed_by = operator_id`, `closed_device_id` ou `opened_device_id` conforme a ação.
5. Grava `device_id` nos lançamentos de `stock_movements` e na auditoria.
6. Grava `protected_action` em `operational_device_events`.
7. Commit. Se qualquer passo falhar, nada é gravado, exceto o contador de erro de PIN.

**Trava:** a conclusão e os cancelamentos continuam usando `_lock_pending` (decisão 32). Ação em OP que já não está pendente retorna o erro existente, sem contar PIN como erro.

**Cancelamento de qualquer tipo** exige PIN (decisão 43). A reserva é liberada e o lançamento segue as regras atuais de cada tipo.

**Descarte e perda de vencidos:** a rota de descarte de lote usa o mesmo fluxo, com o lote como alvo. A perda de vencidos recebe a lista de lotes e aplica o fluxo para cada um dentro da mesma transação.

## 7. Decisões desta spec

1. PIN verificado na mesma transação da gravação (motivo: decisão 14, sem token intermediário).
2. Sessão de usuário não executa ação protegida (motivo: decisão 34, a ação é do dispositivo com cozinheiro identificado).
3. Perda de vencidos em uma transação para a lista (motivo: ou todos os lotes são registrados, ou nenhum).
4. Ação em OP fora de Pendente não conta erro de PIN (motivo: erro de estado, não de identidade).

## 8. Ajustes em outras specs

- Nenhum ajuste de contrato: `production` e `inventory` mantêm as regras de cálculo e de estoque.

## 9. Critérios de aceite

- [ ] Concluir sem PIN, com PIN errado ou com cozinheiro bloqueado não grava nada.
- [ ] Concluir com PIN certo grava `closed_by`, responsável final, histórico e `device_id`.
- [ ] Cancelamento de qualquer tipo pede PIN.
- [ ] Perda registrada pede cozinheiro e PIN.
- [ ] Descarte de lote e perda de vencidos pedem PIN.
- [ ] Separação, devolução e abertura continuam sem PIN.
- [ ] Sessão de usuário nas rotas protegidas retorna `401`.
- [ ] Cálculo de custo, rendimento e saldo não muda para nenhuma ação.

## 10. Casos de teste

Arquivos `backend/tests/production/test_protected_actions.py` e `backend/tests/inventory/test_protected_actions.py`:

1. Concluir com PIN certo grava `closed_by` e o histórico.
2. Concluir com PIN errado não altera a OP.
3. Concluir com cozinheiro bloqueado retorna `OPERATOR_BLOCKED` sem gravar.
4. Concluir com troca de responsável grava `responsible_changed` antes de `closed`.
5. Cancelar por insumos não usados com PIN certo libera reservas e não lança saída física.
6. Cancelar por perda com PIN certo lança perda com `device_id`.
7. Cancelar sem PIN retorna erro de validação do PIN, sem gravar.
8. Descarte de lote com PIN certo grava o autor e o `device_id`.
9. Perda de vencidos com um lote inválido na lista não grava nenhum lote.
10. Ação em OP já concluída retorna o erro de estado, sem contar erro de PIN.
11. Sessão de usuário nas rotas protegidas retorna 401.
12. Separação e devolução continuam funcionando sem corpo de PIN.
