# Operational — Resumo da implementação

_Última atualização: 2026-12-07 (Operational 12: perda pelo lote com PIN e teste de contrato "sem PIN não grava no livro"); 2026-12-04 (Stock-Count 22: a separação apagada do backend; Operational 10: telas do aparelho); 2026-12-02 (Operational 09: etiquetas em lote com PIN no fim, perdas e movimentações; a separação saiu do aparelho)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Backend | Cadastro, listagem, novo código e revogação de dispositivos (admin) | 01 |
| Backend | `POST /pair` (código HMAC de uso único, 10 min, limite por IP e global) e cookie `ristoapp_device` | 01 |
| Backend | `GET /device` e `get_operational_device` (token conferido no banco a cada requisição) | 01 |
| Backend | `PUT /me/pin`, `verify_operator_pin` com contador em sessão própria, bloqueio progressivo e do aparelho | 02 |
| Backend | `GET /devices/alerts` (bloqueios dos últimos 7 dias) | 02 |
| Backend | Leituras do aparelho (produção, lotes, insumos, fichas; a separação saiu na 09 e foi apagada na Stock-Count 22) e `GET /operators` em ordem LIFO | 03 |
| Backend | Gravações declaradas: abertura e reimpressão (separação e devolução saíram na 09) | 04 |
| Backend | Ações com PIN: concluir, cancelar (sem uso e perda), descartar lote | 05 |
| Backend | Perda pelo lote com PIN (`POST /inventory/lots/{lot_id}/losses`, resposta `LotCookOut`) e teste de contrato: toda gravação do aparelho no livro exige PIN | 12 |
| Backend | Etiquetas em lote com PIN no fim (leitura, devolução e sobra, tudo ou nada), leitura da etiqueta, perda declarada com PIN e movimentações das últimas 12 h; a separação saiu do aparelho | 09 |
| Frontend | Componentes do aparelho: `PinInput`, `PinPad`, `OperatorStrip`, `OperatorGrid`, `useTouchInput` e `DeviceLayout` | UI 11–13 |
| Frontend | Área `/dispositivo` (cliente `deviceHttp`, `meta.device`, menu próprio); a home abre Produções | NAV-02, Production 19 |
| Frontend | `Configurações › Dispositivos operacionais` (admin) e `Minha conta › Meu PIN` (cook) | 06, 07 |
| Frontend | Pareamento, guarda do aparelho e "Dispositivo desativado" | 08 |
| Frontend | Produção no aparelho: leituras e gravações por `/api/v1/operational`, nome declarado e diálogos de duas etapas com PIN, cadeado nos menus | Production 18–19 |
| Frontend | Fichas técnicas em leitura no aparelho | Tech-spec 16 |
| Frontend | Ler etiqueta (lista com PIN no fim, sobra e lote vencido), declarar perda com PIN e Movimentações das últimas 12 h no aparelho; "Ler etiquetas" dentro da OP | 10 |
| Outros módulos | `TenantContext` (CORE-02); contrato no `auth.public` (Auth 17); `device_id` no livro-razão (Transactions 15); leituras e gravações do aparelho no `public.py` do `inventory`, `recipes` e `production` (Inventory 22, Tech-spec 15, Production 17) | — |

## Arquivos principais
- `backend/src/modules/operational/routers/{devices,reading,declared,protected}.py` — rotas em `/api/v1/operational`
- `backend/src/modules/operational/services/devices.py` — cadastro, código, pareamento, autenticação do aparelho
- `backend/src/modules/operational/services/pins.py` — PIN, contadores, bloqueios e alertas
- `backend/src/modules/operational/services/operators.py` — cozinheiros do aparelho e ordem LIFO
- `backend/src/modules/operational/services/actions.py` — autor das gravações do aparelho (declarado ou com PIN), seleção e eventos
- `backend/src/modules/operational/database/model.py` — `operational_devices`, `operational_pairing_codes`, `operational_pairing_attempts`, `operational_device_events`, `operator_pins`, `operator_lockouts`, `device_pin_failures`, `operator_selections`

- `frontend/src/shared/api/device.ts` — cliente e estado do aparelho
- `frontend/src/features/operational/` — dispositivos (admin), Meu PIN, pareamento e guarda
- `frontend/src/features/production/{device/service.ts,composables/useProductionApi.ts,components/OperatorStep.vue,components/DeviceActionDialog.vue}` — produção no aparelho
- `frontend/src/features/recipes/{device/service.ts,composables/useRecipesApi.ts}` — fichas no aparelho

## Como usar / integrar
- O aparelho fala só com `/api/v1/operational/...`, com o cookie `ristoapp_device` (HttpOnly, `Path=/api/v1/operational`). As rotas do app não aceitam o cookie, e um `401` do aparelho (`DEVICE_NOT_PAIRED`, `DEVICE_REVOKED`) nunca é renovação de sessão.
- Gravação declarada: corpo do app + `operator_id`. Ação protegida: corpo do app + `operator_id` + `pin`. Erros de PIN: `INVALID_PIN` (403, `details.remaining_attempts`), `OPERATOR_BLOCKED` e `DEVICE_BLOCKED` (423, `details.locked_until`), `OPERATOR_NOT_ALLOWED`, `PIN_NOT_SET` (403).
- `details` segue o envelope atual: `[{ "field": "locked_until", "message": "<ISO 8601>" }]`.
- Frontend: uma view serve o app e o aparelho. `useProductionApi()` e `useRecipesApi()` escolhem o serviço, as chaves de cache (prefixo `device`) e as rotas (`dispositivo-…`) pelo `meta.device` da rota. No aparelho nada lê a sessão de usuário.
- O rastro do aparelho: `device_id` nas linhas do livro-razão (descarte, perda de vencidos, conclusão, perda da OP), `opened_device_id`/`closed_device_id` na OP e os eventos `declared_action`/`protected_action`.

## Pendências conhecidas
- **Separação:** saiu do aparelho na Operational 09 e foi apagada na Stock-Count 22 (código, rotas e tabela); as rotas respondem `404` no app e no aparelho.
- **"Último uso" do aparelho:** é regravado no máximo a cada 5 minutos (decisão 4 da Operational 01), então uso logo após o pareamento não muda o horário. Comportamento esperado.
- **"Sem lote" no aparelho:** a aba não aparece, porque a Operational 03 não expõe o detalhe do item (`GET /inventory/items/{id}`), de onde vem o saldo sem lote.
- **Etiquetas do aparelho sem o nome da empresa:** `GET /device` não traz o nome fantasia.
- **Marcação de quem abriu a OP:** casa pelo `responsible_name` (a OP não traz o `id`), só quando o nome é único.
- **Verificação final ponta a ponta:** feita em parte no navegador (pareamento, lista LIFO, abertura e conclusão com PIN, PIN errado, separação e reimpressão com nome, telas sem rolagem horizontal). Não feitos no navegador: bloqueio do cozinheiro após 5 PINs errados, bloqueio do aparelho após 20 erros e os alertas do admin, "Gerar novo código" derrubando o aparelho atual. Esses casos estão cobertos pelos testes do backend e do frontend.
- Suíte do backend no Neon antes do PR (combinado rodar só local nesta sessão).
- Configurar `OPERATIONAL_PAIRING_SECRET` no Render antes do deploy.
- Logs do módulo não têm arquivo próprio em `core/logging.py` (como `production` e `recipes`).
- `GET /operators` faz uma consulta por cozinheiro com PIN (o `auth.public` não tem busca em lote).
