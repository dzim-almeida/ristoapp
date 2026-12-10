# CHANGELOG — `operational`

## 2026-12-07 — Operational 12 Perda pelo lote no aparelho e "sem PIN não grava no livro" (backend)
**Módulos afetados:** operational
### Adicionado
- `POST /operational/inventory/lots/{lot_id}/losses`: o cozinheiro registra a perda das etiquetas (ou do pote inteiro) com o PIN dele; a linha `waste` leva o `device_id` e a resposta é o `LotCookOut`, sem o saldo do lote inteiro. O evento do aparelho guarda a ação `lot_loss` e o lote, sem a justificativa.
- Teste de contrato nas seis rotas do aparelho que gravam no livro (etiquetas em lote, perda pelo insumo, perda pelo lote, descarte, conclusão e cancelamento da OP): sem PIN, `PIN_NOT_SET` e nenhuma linha nova; com PIN, linhas com o `device_id`. Abrir a OP e confirmar a impressão seguem sem PIN e sem tocar o livro.

## 2026-12-04 — Correções da verificação ponta a ponta (F6, F7)
**Módulos afetados:** operational (aparelho), production e inventory (frontend). Relatório: [`VERIFICACAO-CONTAGEM-E-ETIQUETA.md`](../stock-count/archive/VERIFICACAO-CONTAGEM-E-ETIQUETA.md)
### Alterado
- **F6:** concluir a OP no aparelho explica como devolver uma etiqueta e oferece "Ler etiqueta para devolver" (`OrderLabelCheck` ganha `readToReturn`).
- **F7:** "Ler etiqueta" lembra o modo, marca "lida agora" e tem o vazio próprio do modo código (Operational 10, Revisão 4).

## 2026-12-04 — Stock-Count 22 Fim da reserva e da separação
**Módulos afetados:** operational (testes), inventory
### Removido
- A separação, já fora do aparelho desde a Operational 09, foi apagada do backend: as rotas seguem `404` no aparelho e no app.

## 2026-12-04 — Operational 10 Ler etiqueta, Declarar perda e Movimentações no aparelho (frontend)
**Módulos afetados:** operational (aparelho), inventory, movements e production (frontend), `shared` (`OperatorStep`, `usePinErrors`, `useOperators`, `useDeviceSound`, `useIdleCountdown`, `operators.ts`, `lot-label.ts`), `router.ts`, `App.vue`
### Adicionado
- Menu do aparelho com Ler etiqueta, Produções, Lotes e Validade, Movimentações e Fichas Técnicas. "Ler etiqueta" (`/dispositivo/ler-etiqueta`) abre o diálogo e volta para Produções ao fechar.
- Ler etiqueta no aparelho: a lista (tirar, lote inteiro, devolver, sobra) não grava nada até o PIN; o nome e o PIN vêm no fim e `POST /operational/labels/batch` grava tudo ou nada. A recusa marca a linha e volta à etapa 1. Até 50 etiquetas, um som para leitura e outro para recusa, e 60 s sem uso fecham o diálogo e descartam a lista.
- A sobra sai no mesmo lote (`use_index`) e a etiqueta dela é impressa no resultado, em nome do cozinheiro do PIN. Devolução de OP concluída oferece "Ler a etiqueta certa". O lote vencido é descartado com o próprio PIN, fora da lista.
- Dentro da OP no aparelho: "Ler etiquetas" no detalhe, com quem abriu a OP marcado primeiro.
- Declarar, corrigir e cancelar a perda com PIN; a perda de outro cozinheiro e a já contada são recusadas com o texto do aparelho.
- `/dispositivo/movimentacoes`: o que a cozinha fez nas últimas 12 h, com a coluna "Quem", filtro por cozinheiro na URL (`?quem=`), menu da linha e atualização a cada minuto.
### Alterado
- Visão Geral de Produção no aparelho com "Declarar perda", "Nova Produção" e "Ler etiqueta" no cabeçalho.
- "Lotes e Validade" virou item próprio do menu, em `/dispositivo/lotes`, com os mesmos nomes de rota.
- O passo "Responsável e PIN", o mapa das recusas do PIN, a lista de cozinheiros e a montagem da etiqueta saíram da `production` para `shared/`.

## 2026-12-03 — Operational 11 Sobra de uma leitura do mesmo lote (backend)
**Módulos afetados:** operational
### Alterado
- `POST /operational/labels/batch`: a operação `leftover` aceita `use_index` (o índice de uma operação `use` anterior do mesmo lote) no lugar de `use_id`, com exatamente um dos dois. Leitura e sobra são gravadas juntas, tudo ou nada; a recusa da sobra desfaz também a leitura.
- Índice que não aponta para uma leitura anterior, ou duas sobras da mesma leitura, recusam o lote com `422 VALIDATION_ERROR` e `details[].field = "operations.<i>.use_index"`, antes de qualquer gravação.

## 2026-12-02 — Operational 09 Etiquetas, perdas e movimentações no aparelho (backend)
**Módulos afetados:** operational, inventory (`commit` nas gravações de etiqueta, movimentações com o contexto do aparelho, tipos exportados), production (`commit` na leitura da OP)
### Adicionado
- `POST /operational/labels/batch`: leituras (na OP ou fora), devoluções e sobras numa lista, com um nome e um PIN no fim, tudo ou nada; a recusa traz o erro da operação e `details[0].field = "operations.<i>"`. Até 50 operações.
- `GET /operational/inventory/labels` (o que a etiqueta é agora) e `GET /operational/inventory/kitchen-movements` (últimas 12 h, todos os cozinheiros, filtro `actor_name`, sem PIN).
- Perda declarada no aparelho com PIN: `POST /operational/inventory/declared-losses`, `PATCH .../{id}` (só o autor) e `POST .../{id}/cancellation`.
### Removido
- Separação no aparelho (decisão 101 da contagem): `GET /inventory/separations`, `.../summary`, `POST /inventory/separations`, `.../returns` e `.../expired-losses`. O descarte do lote vencido continua, com PIN.

## 2026-11-19 — Inventory 24 `is_resale` na lista de insumos do aparelho
**Módulos afetados:** operational (leitura), inventory
### Alterado
- `GET /operational/inventory/items` reaproveita `ListItemsQuery` e `ItemListOut` do estoque: passa a aceitar o filtro `is_resale` (e `base_unit`) e a trazer o campo `is_resale`. Sem mudança de código nem de tela no aparelho (Inventory 24 D5).

## 2026-11-13 — Operational 08 Pareamento, guarda e dispositivo desativado (frontend)
**Módulos afetados:** operational (frontend), `main.ts`
### Adicionado
- `/dispositivo/parear` (código normalizado, mensagem única, bloqueio com horário) e `/dispositivo/desativado`, em tela cheia.
- `installDeviceGuard`: confere o aparelho antes de `/dispositivo/*` e trata os `401` do cliente do aparelho, sem abrir nem ler sessão de usuário.
- `device/service.ts` (`getDevice`, `pair`), schema do código e testes.

## 2026-11-13 — Operational 07 "Meu PIN" (frontend)
**Módulos afetados:** operational (frontend), layout (menu do usuário)
### Adicionado
- `MyPinView` em `Minha conta › Meu PIN` (só `cook`): senha da conta, novo PIN e confirmação; teclado na tela só em toque; erro de senha no campo; "PIN atualizado" e "o bloqueio foi removido" com `unlocked`.
- `setMyPin` no service, `useMyPin`, `MyPinForm`, schema e testes.
- Item "Meu PIN" no menu do usuário, a partir de `meta.accountMenu`.

## 2026-11-13 — Operational 06 Administração de dispositivos (frontend)
**Módulos afetados:** operational (frontend), settings (abas)
### Adicionado
- `features/operational`: `DevicesView` em `Configurações › Dispositivos operacionais` (admin), com tabela no tablet e desktop e cartões no celular, cadastro com nome, código de pareamento com contagem de 10 minutos, "Gerar novo código" e "Revogar" com confirmação, e alertas de bloqueio dos últimos 7 dias.
- Service, schemas zod, tipos, composables (`useDevices`, `useDeviceActions`) e testes.
### Alterado
- Configurações ganha a barra de abas montada das páginas (decisão do usuário).

## 2026-11-13 — Operational 05 Ações protegidas com PIN
**Módulos afetados:** operational, production e inventory (encerramento, descarte e perda pelo `public.py`)
### Adicionado
- `routers/protected.py`: `POST /api/v1/operational/production/orders/{id}/completion`, `/production/orders/{id}/cancellation` (insumos não usados e perda), `/inventory/lots/{id}/discard` e `/inventory/separations/expired-losses`, com o corpo do app mais `operator_id` e `pin` e `verify_origin`.
- PIN conferido antes de qualquer trava, cozinheiro conferido de novo na transação da gravação; quem confirma é o autor e, na OP, o responsável final (`closed_by`, `closed_device_id`).
- Evento `protected_action` e seleção LIFO na transação da ação.
- `tests/modules/operational/test_operational_protected_actions.py`.
### Alterado
- `rules/api-contract.md`: exceção do `PUT /me/pin` e o status `423` dos bloqueios.

## 2026-11-13 — Operational 04 Gravações declaradas no dispositivo
**Módulos afetados:** operational, production e inventory (gravações pelo `public.py`)
### Adicionado
- `routers/declared.py`: `POST /api/v1/operational/production/orders`, `/inventory/separations`, `/inventory/separations/returns` e `/inventory/lots/{id}/label-prints`, com o corpo do app mais `operator_id` e `verify_origin`.
- `services/actions.py`: cozinheiro declarado conferido no banco (ativo, `cook`, com PIN; bloqueio de PIN não impede), `SecurityContext` montado com ele, seleção LIFO e evento `declared_action` na transação da gravação.
- `tests/modules/operational/test_operational_declared_writes.py`.
### Decisões
- O rastro do aparelho nessas gravações é o evento `declared_action` (e `opened_device_id` na abertura), por decisão do usuário.

## 2026-11-13 — Operational 03 Leitura no dispositivo e ordem LIFO
**Módulos afetados:** operational, production, inventory e recipes (leituras pelo `public.py`)
### Adicionado
- `routers/reading.py`: leituras do aparelho em `/api/v1/operational` (OPs, resumo, detalhe e prévia; lotes, etiquetas, histórico e insumos do lote; separação; insumos e categorias; fichas e categorias de ficha), com a mesma query e a mesma resposta das rotas do app e o perfil `cook`.
- `GET /api/v1/operational/operators`: cozinheiros ativos com PIN, o último selecionado no aparelho primeiro e os outros por nome.
- Tabela `operator_selections` (migração `20954fe6c0e1`), `DeviceReadContext`, `get_device_read_context` e `record_selection`.
- `tests/modules/operational/test_operational_device_read.py`.

## 2026-11-13 — Operational 02 PIN do cozinheiro, verificação e bloqueios
**Módulos afetados:** operational
### Adicionado
- Tabelas `operator_pins`, `operator_lockouts` e `device_pin_failures`; coluna `operational_devices.actions_locked_until`; `operational_device_events.device_id` aceita nulo (migração `4a3b278fd19d`).
- `services/pins.py`: `get_valid_operator` (membro ativo, `cook`, empresa ativa e PIN cadastrado, lido do banco) e `verify_operator_pin` (sessão própria com commit antes do erro; bloqueio progressivo de 5, 15 e 60 minutos; 20 erros em 10 minutos bloqueiam as ações do aparelho por 10 minutos).
- `PUT /api/v1/operational/me/pin` (cozinheiro, com a senha da conta; tira o bloqueio) e `GET /api/v1/operational/devices/alerts` (bloqueios dos últimos 7 dias).
- Eventos `pin_invalid`, `operator_blocked`, `device_blocked` e `pin_changed`.
- `public.py` exporta `ValidatedOperator`, `get_valid_operator` e `verify_operator_pin`.
- `tests/modules/operational/test_operational_pin.py`.
### Decisões
- `INVALID_PASSWORD` reaproveitado no "Meu PIN"; evento sem aparelho para a troca de PIN (revisão 3 da spec).

## 2026-11-13 — Operational 01 Dispositivo: cadastro, pareamento e revogação
**Módulos afetados:** operational (novo), main (`main.py`, `alembic/env.py`)
### Adicionado
- Módulo `backend/src/modules/operational/` com `public.py`, `constants.py`, `security.py`, `errors.py`, `schemas.py`, `dependencies.py`, `database/{model,repository}.py`, `services/{devices,events}.py` e `routers/devices.py`.
- Tabelas `operational_devices`, `operational_pairing_codes`, `operational_pairing_attempts` e `operational_device_events` (migração `e71faa1b9ae8`).
- Rotas `POST/GET /api/v1/operational/devices`, `POST /devices/{id}/pairing-code`, `POST /devices/{id}/revoke` (admin), `POST /pair` (pública, com `verify_origin`) e `GET /device` (cookie do aparelho).
- Código de 6 caracteres com HMAC-SHA256, uso único e 10 minutos; token de 256 bits só no cookie `ristoapp_device`, guardado como SHA-256; limite de 10 erros por IP e teto global de 200 em 10 minutos, com a tentativa gravada em sessão própria.
- `get_operational_device`: confere o token no banco a cada requisição e renova `last_seen_at` e o cookie no máximo a cada 5 minutos.
- `/api/v1/operational` no `NO_STORE_PREFIXES`.
- `tests/modules/operational/{conftest,test_operational_devices}.py`.
### Decisões
- Router em `routers/`, `get_counter_session` antecipada da spec 02 e `locked_until` no `details` do envelope atual (revisão 3 da spec).

## 2026-11-13 — Série reorganizada por módulo e telas que faltavam

- **Specs por módulo:** as mudanças em outros módulos saíram das specs do `operational` para specs dos próprios módulos (skill `spec` §2.4):
  - CORE-02 e Auth 17;
  - Transactions 15, Inventory 22, Tech-spec 15 e 16;
  - Production 17, 18 e 19;
  - UI 11 a 13 e NAV-02.
- **Roteiro:** um único roteiro ordena as 21 specs. O `operational` fica com as specs 01 a 08. As antigas 09 e 10 viraram UI 12 e Production 19.
- **Frontend:** as telas de produção e de fichas do aparelho ficam em `features/production` e `features/recipes`, porque uma feature não importa componentes de outra. Decidido com o usuário.
- **Previews:** telas 26 (lotes no aparelho), 27 (lista de cozinheiros vazia) e 28 (cadastro do dispositivo).

## 2026-11-13 — Revisão 1 do acordo, specs reorganizadas e previews corrigidos

- **Acordo:** revisão 1, a partir da verificação em lote com o usuário. Mudanças principais:
  - Cozinheiro declarado nas gravações sem PIN (decisão 50).
  - Contador de PIN em sessão própria e bloqueio progressivo.
  - Pareamento com limite por IP e token em cookie HttpOnly.
  - Rotas próprias em `/api/v1/operational`, com o app web intacto.
  - `TenantContext` no `core`.
  - "Responsável" da OP derivado de `created_by` e `closed_by`, sem tabela de histórico.
  - Perda de vencidos por lote.
  - Cadastro com nome e "novo código" no admin.
  - Alertas dos últimos 7 dias.
- **Specs:** de 8 para 10.
  - A antiga 03 virou a 03 (leitura) e a 04 (gravações declaradas). A antiga 04 (histórico de responsáveis) saiu.
  - A antiga 08 virou a 08 (casca), a 09 (identificação) e a 10 (ações).
  - Todas trazem nota de revisão.
- **Previews:**
  - Casca do dispositivo nas telas do aparelho, e Meu PIN de cozinheiro.
  - Indicador de etapas em barras.
  - Modo de conservação na conclusão.
  - Pré-seleção de quem abriu, e mocks coerentes.
  - Perda de vencidos por lote.
  - Pareamento sem contador de tentativas.
  - Admin com último uso.
  - Coluna "Responsável".
  - Nova tela de separação com declarado. A tela de histórico de responsáveis saiu.

## 2026-11-12 — Acordo consolidado e previews

- Acordo fechado (versão consolidada), previews em HTML e telas SVG em tamanho de tablet.
