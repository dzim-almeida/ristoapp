# Operational — Resumo da implementação

_Última atualização: 2026-11-13 (Operational 05; backend da série concluído, frontend pendente)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Backend | Cadastro, listagem, novo código e revogação de dispositivos (admin) | 01 |
| Backend | `POST /pair` (código HMAC de uso único, 10 min, limite por IP e global) e cookie `ristoapp_device` | 01 |
| Backend | `GET /device` e `get_operational_device` (token conferido no banco a cada requisição) | 01 |
| Backend | `PUT /me/pin`, `verify_operator_pin` com contador em sessão própria, bloqueio progressivo e do aparelho | 02 |
| Backend | `GET /devices/alerts` (bloqueios dos últimos 7 dias) | 02 |
| Backend | Leituras do aparelho (produção, lotes, separação, insumos, fichas) e `GET /operators` em ordem LIFO | 03 |
| Backend | Gravações declaradas: abertura, separação, devolução, reimpressão | 04 |
| Backend | Ações com PIN: concluir, cancelar (sem uso e perda), descartar lote, perda de vencidos | 05 |
| Outros módulos | `TenantContext` (CORE-02); contrato no `auth.public` (Auth 17); `device_id` no livro-razão (Transactions 15); leituras e gravações do aparelho no `public.py` do `inventory`, `recipes` e `production` (Inventory 22, Tech-spec 15, Production 17) | — |

## Arquivos principais
- `backend/src/modules/operational/routers/{devices,reading,declared,protected}.py` — rotas em `/api/v1/operational`
- `backend/src/modules/operational/services/devices.py` — cadastro, código, pareamento, autenticação do aparelho
- `backend/src/modules/operational/services/pins.py` — PIN, contadores, bloqueios e alertas
- `backend/src/modules/operational/services/operators.py` — cozinheiros do aparelho e ordem LIFO
- `backend/src/modules/operational/services/actions.py` — autor das gravações do aparelho (declarado ou com PIN), seleção e eventos
- `backend/src/modules/operational/database/model.py` — `operational_devices`, `operational_pairing_codes`, `operational_pairing_attempts`, `operational_device_events`, `operator_pins`, `operator_lockouts`, `device_pin_failures`, `operator_selections`

## Como usar / integrar
- O aparelho fala só com `/api/v1/operational/...`, com o cookie `ristoapp_device` (HttpOnly, `Path=/api/v1/operational`). As rotas do app não aceitam o cookie, e um `401` do aparelho (`DEVICE_NOT_PAIRED`, `DEVICE_REVOKED`) nunca é renovação de sessão.
- Gravação declarada: corpo do app + `operator_id`. Ação protegida: corpo do app + `operator_id` + `pin`. Erros de PIN: `INVALID_PIN` (403, `details.remaining_attempts`), `OPERATOR_BLOCKED` e `DEVICE_BLOCKED` (423, `details.locked_until`), `OPERATOR_NOT_ALLOWED`, `PIN_NOT_SET` (403).
- `details` segue o envelope atual: `[{ "field": "locked_until", "message": "<ISO 8601>" }]`.
- O rastro do aparelho: `device_id` nas linhas do livro-razão (descarte, perda de vencidos, conclusão, perda da OP), `opened_device_id`/`closed_device_id` na OP e os eventos `declared_action`/`protected_action`.

## Pendências conhecidas
- Frontend da série (passos 12 a 21 do roteiro): UI 11 a 13, NAV-02, Operational 06 a 08, Production 18 e 19, Tech-spec 16, com a verificação final ponta a ponta.
- Suíte do backend no Neon antes do PR (combinado rodar só local nesta sessão).
- Configurar `OPERATIONAL_PAIRING_SECRET` no Render antes do deploy.
- Logs do módulo não têm arquivo próprio em `core/logging.py` (como `production` e `recipes`).
- `GET /operators` faz uma consulta por cozinheiro com PIN (o `auth.public` não tem busca em lote).
