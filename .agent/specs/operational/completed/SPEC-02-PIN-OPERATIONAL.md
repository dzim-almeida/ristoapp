# Operational 02 — PIN do cozinheiro: cadastro, troca, verificação e bloqueios

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-13) |
| Camada       | Backend (FastAPI) |
| Dependências | Operational 01, Auth 17 |
| Bloqueia     | Operational 03, 06, 07 |
| Referência   | [acordo](../../../docs/operational/ACORDO.md) decisões 14, 16 a 27, 31; [previews](../../../docs/operational/previews/README.md) (`svg/12` a `svg/14`, `svg/19`, `svg/21` a `svg/23`) |

> **Revisão 1 (2026-11-13):** alinhada à revisão 1 do acordo:
> - Sai a rota `verify-pin`, que conferia o PIN sem contar no bloqueio.
> - A verificação usa sessão própria com commit, para o erro não ser desfeito pelo rollback da ação (decisão 14).
> - O bloqueio do cozinheiro passa a ser progressivo, de 5, 15 e 60 minutos (decisão 24).
> - Os alertas trazem os dois tipos de bloqueio dos últimos 7 dias (decisão 26).
> - Status de erro conforme o acordo §4, com `locked_until` e `remaining_attempts`.
> - `GET /operators` passa para a spec 03, junto com a ordem LIFO.

> **Revisão 2 (2026-11-13):** as mudanças em outros módulos saíram desta spec para specs dos próprios módulos, na ordem do [roteiro](../ROTEIRO-IMPLEMENTACAO.md) (skill `spec` §2.4). `hash_password`, `verify_password` e a consulta do membro apto (`get_active_member_by_user`) vêm da Auth 17.

> **Revisão 3 (2026-11-13):** implementação.
> - **Evento sem aparelho:** `pin_changed` acontece na conta pessoal, fora de um dispositivo. `operational_device_events.device_id` passou a aceitar nulo nesta migração (o downgrade apaga esses eventos antes de voltar ao `NOT NULL`).
> - **Senha errada no "Meu PIN":** `422 INVALID_PASSWORD` no campo `password`, o mesmo código da reautenticação do inventário (Auth 16), pela regra "mesmo significado, mesmo código".
> - **`details`:** `remaining_attempts` e `locked_until` vão no formato do envelope atual (`[{ "field": ..., "message": ... }]`), como na spec 01.
> - **Concorrência:** o `UPDATE ... RETURNING` só conta enquanto o cozinheiro não está bloqueado. A tentativa que chega depois do bloqueio recebe `OPERATOR_BLOCKED` sem contar acima de 5. O bloqueio do aparelho usa a mesma guarda (um evento `device_blocked` por bloqueio).
> - **Resposta do erro que bloqueia:** o 5º erro devolve `OPERATOR_BLOCKED`; o 20º erro do aparelho devolve `DEVICE_BLOCKED`, mesmo que também bloqueie o cozinheiro.
> - **Alertas:** o nome do cozinheiro vai em `details.operator_name` no momento do bloqueio, porque o `operational` não lê `users`; o nome do aparelho é o atual.
> - **Senha provisória:** `get_valid_operator` aceita cozinheiro com senha provisória (o PIN sobrevive a ela, decisão 21). Só o "Meu PIN" recusa, pelo `verify_user_password`.
> - `verify_operator_pin` faz commit da `counter_session` que recebe (decisão 14); o docstring do `public.py` registra a exceção.
> - Fora da lista: `constants.py` (limites do PIN), `services/devices.py` (relógio `now_utc` reaproveitado), `tests/modules/operational/conftest.py`.

## 1. Objetivo

Guardar o PIN de 4 dígitos de cada cozinheiro, permitir o cadastro e a troca na conta pessoal e oferecer às specs seguintes uma função de verificação com bloqueio progressivo por cozinheiro, bloqueio por dispositivo, eventos e alertas ao admin.

## 2. Escopo

**Dentro do escopo**
- Hash do PIN com o hash de senha do `auth` (Argon2id).
- `PUT /me/pin`, que exige a senha da conta.
- Função `verify_operator_pin` em `public.py`, usada pelas specs 04 e 05.
- Contadores persistidos por cozinheiro e por dispositivo, gravados em sessão própria.
- Eventos de PIN e `GET /devices/alerts`.

**Fora do escopo**
- Rotas de ação: Operational 04 e 05.
- `GET /operators` e ordem LIFO: Operational 03.
- Telas: Operational 06 e 07, e Production 19 (identificação no aparelho).
- Recusar PIN trivial, pepper e admin apagar PIN: fora do MVP (acordo, P11 e P12).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/operational/database/model.py` | alterar | `OperatorPin`, `OperatorLockout`, `DevicePinFailure`; coluna `actions_locked_until` em `OperationalDevice` |
| `backend/src/modules/operational/services/pins.py` | criar | Cadastro, troca, verificação, contadores e bloqueios |
| `backend/src/modules/operational/services/events.py` | alterar | Tipos de evento de PIN; consulta de alertas |
| `backend/src/modules/operational/dependencies.py` | alterar | `get_counter_session` (sessão própria, sobrescrevível nos testes) |
| `backend/src/modules/operational/router.py` | alterar | `PUT /me/pin`, `GET /devices/alerts` |
| `backend/src/modules/operational/schemas.py` | alterar | Corpos de PIN e de alerta |
| `backend/src/modules/operational/errors.py` | alterar | `INVALID_PIN`, `OPERATOR_BLOCKED`, `DEVICE_BLOCKED`, `PIN_NOT_SET`, `OPERATOR_NOT_ALLOWED` |
| `backend/src/modules/operational/public.py` | alterar | `verify_operator_pin`, `get_valid_operator`, `ValidatedOperator` |
| `backend/alembic/versions/*_operational_pin.py` | criar | Migração |
| `backend/tests/modules/operational/test_operational_pin.py` | criar | Testes desta spec |

## 4. Contrato da API

| Método | Rota | Quem chama | Corpo | Resposta | Erros |
|--------|------|------------|-------|----------|-------|
| PUT | `/api/v1/operational/me/pin` | cozinheiro logado | `{ "password": str, "pin": "dddd" }` | 200 `{ pin_set_at, unlocked: bool }` | erro de senha do Auth 16 (campo senha); `403 OPERATOR_NOT_ALLOWED` papel diferente de `cook`; `422` formato |
| GET | `/api/v1/operational/devices/alerts` | admin | — | 200 lista de `SecurityAlertOut` dos últimos 7 dias, mais recentes primeiro | — |

`unlocked` é `true` quando a troca removeu um bloqueio ativo (mensagem da tela 23).

Erros devolvidos por `verify_operator_pin` às rotas das specs 04 e 05 (acordo §4):

| Código | Status | `details` |
|--------|--------|-----------|
| `INVALID_PIN` | 403 | `remaining_attempts` (até o bloqueio do cozinheiro) |
| `OPERATOR_BLOCKED` | 423 | `locked_until` |
| `DEVICE_BLOCKED` | 423 | `locked_until` |
| `PIN_NOT_SET` | 403 | — |
| `OPERATOR_NOT_ALLOWED` | 403 | — |

## 5. Schemas

- `PinSet { password: str (1–128), pin: str (exatamente 4 dígitos) }`
- `SecurityAlertOut { type: "device_blocked" | "operator_blocked", device_name, operator_name | null, locked_until, created_at }`
- `ValidatedOperator` (dataclass em `public.py`): `user_id`, `company_id`, `name`, `role`.

## 6. Especificação técnica

**Hash:** `hash_password` e `verify_password` do `auth.public`, que já rodam fora do loop de eventos. O PIN nunca é logado, devolvido nem incluído em exceção ou evento.

**Tabelas:**
- `operator_pins`: `user_id` (PK, FK `users.id`), `company_id`, `pin_hash`, `pin_set_at`.
- `operator_lockouts`: `user_id` (PK), `company_id`, `failed_count`, `lock_level` (0 a 3), `locked_until`.
- `device_pin_failures`: `id`, `device_id`, `failed_at`, com índice `(device_id, failed_at)` para a janela de 10 minutos.
- `operational_devices.actions_locked_until`.

**`get_valid_operator(session, company_id, operator_id)`** (decisão 23): consulta o banco com `get_active_member_by_user` (Auth 17) e confere membro, usuário e empresa ativos, papel `cook` e PIN cadastrado. Falha com `OPERATOR_NOT_ALLOWED` ou `PIN_NOT_SET`, sem contar erro. Usada também pela spec 04 para o cozinheiro declarado.

**`verify_operator_pin(device, operator_id, pin, counter_session)`**, chamada pelas rotas protegidas antes de qualquer trava de OP ou lote:
1. Se `device.actions_locked_until` está no futuro: `DEVICE_BLOCKED`.
2. `get_valid_operator`.
3. Se o cozinheiro está bloqueado: `OPERATOR_BLOCKED`, sem comparar o PIN.
4. Compara o hash.
5. **Erro:** na `counter_session`, incrementa `failed_count` com `UPDATE ... RETURNING` atômico e grava uma linha em `device_pin_failures`. Ao chegar a 5, aplica o bloqueio do nível seguinte (5, 15 ou 60 minutos), zera `failed_count` e grava o evento `operator_blocked`. Se o dispositivo somar 20 erros em 10 minutos, grava `actions_locked_until = now + 10 min` e o evento `device_blocked`. Grava o evento `pin_invalid`. **Commit da `counter_session`**, depois a exceção.
6. **Acerto:** zera `failed_count` e `lock_level` na `counter_session`, com commit, e devolve `ValidatedOperator`.

A rota de ação confere de novo a validade do cozinheiro (`get_valid_operator`) na transação da gravação, para pegar uma desativação que aconteça entre a verificação e a escrita (decisão 14).

**Sessão própria (`get_counter_session`):** dependência que abre uma sessão do `AsyncSessionLocal`, separada da sessão da rota. Atenção nos testes: o fixture `db_session` roda dentro de uma transação desfeita no fim, e uma sessão própria não enxerga os dados dela. Os testes de unidade sobrescrevem `get_counter_session`. O teste que prova que o contador sobrevive ao rollback roda com dados gravados de verdade e limpa o que criou (aprendizado `2026-10-29-session-rollback-in-service-wipes-test-data`).

**Troca de PIN (decisões 19 a 21):** só papel `cook` (`OPERATOR_NOT_ALLOWED` nos outros). Exige a senha com `verify_user_password`, que recusa conta com senha provisória. Ao gravar, zera `operator_lockouts` (bloqueio, contagem e nível) e grava o evento `pin_changed`.

**Alertas (decisão 26):** `GET /devices/alerts` lê `operational_device_events` dos tipos `device_blocked` e `operator_blocked` dos últimos 7 dias, da empresa do admin. Os eventos não são apagados.

## 7. Decisões desta spec

1. Contador em sessão própria com commit antes do erro (motivo: decisão 14; na mesma transação, o rollback apagaria o incremento e o bloqueio nunca dispararia).
2. Incremento com `UPDATE ... RETURNING` (motivo: duas tentativas simultâneas não podem passar do limite).
3. Erro de qualquer cozinheiro conta também no dispositivo (motivo: o ataque testa vários nomes, decisão 25).
4. O cozinheiro bloqueado não tem o PIN comparado (motivo: o bloqueio não pode virar oráculo).
5. `remaining_attempts` na resposta (motivo: a tela 12 mostra quantas restam; o número só revela o próprio contador).

## 8. Ajustes em outras specs

- Spec 03 cria `GET /operators`, filtrando cozinheiros sem PIN com `operator_pins`.
- Specs 04 e 05 chamam `get_valid_operator` e `verify_operator_pin`.
- Spec 06 consome `GET /devices/alerts`.

## 9. Critérios de aceite

- [x] PIN guardado só como hash; nenhuma resposta, log, evento ou exceção contém o PIN.
- [x] Cinco erros seguidos bloqueiam o cozinheiro por 5 minutos; o bloqueio seguinte dura 15 e os demais 60, com `locked_until`.
- [x] O acerto zera a contagem e o nível.
- [x] Vinte erros em 10 minutos, somando cozinheiros, bloqueiam as ações do dispositivo por 10 minutos.
- [x] O contador continua gravado depois que a requisição de ação falha e faz rollback.
- [x] Troca de PIN com senha certa remove o bloqueio e devolve `unlocked: true`; com senha errada não muda nada.
- [x] Cozinheiro inativo, sem papel `cook` ou sem PIN é recusado sem contar erro.
- [x] Tentativas simultâneas não passam do limite.
- [x] Alertas listam os dois tipos de bloqueio dos últimos 7 dias, só da empresa do admin.

## 10. Casos de teste

Arquivo `backend/tests/modules/operational/test_operational_pin.py`:

1. Cadastrar PIN com senha certa retorna 200 e grava só o hash.
2. Senha errada não altera o PIN.
3. PIN com 3 ou 5 dígitos, ou com letras, retorna 422.
4. Admin e estoquista tentando cadastrar PIN recebem `OPERATOR_NOT_ALLOWED`.
5. Conta com senha provisória não cadastra PIN.
6. PIN certo devolve `ValidatedOperator` e zera a contagem.
7. Quatro erros devolvem `INVALID_PIN` com `remaining_attempts` decrescente; o quinto devolve `OPERATOR_BLOCKED`.
8. Cozinheiro bloqueado, mesmo com PIN certo, recebe `OPERATOR_BLOCKED`.
9. Escala: segundo bloqueio de 15 minutos, terceiro de 60; acerto depois do bloqueio volta ao nível 0.
10. Vinte erros de cozinheiros diferentes em 10 minutos bloqueiam o dispositivo; erro antigo, fora da janela, não conta.
11. Cozinheiro sem PIN recebe `PIN_NOT_SET`; desativado recebe `OPERATOR_NOT_ALLOWED`; nenhum dos dois conta erro.
12. Cozinheiro de outra empresa recebe `OPERATOR_NOT_ALLOWED`.
13. Contador sobrevive ao rollback da sessão da rota (dados gravados de verdade).
14. Corrida: dez tentativas simultâneas erradas geram um bloqueio só, sem contagem acima de 5.
15. Troca de PIN zera o bloqueio e grava `pin_changed`.
16. Bloqueios geram `operator_blocked` e `device_blocked`, que aparecem em `GET /devices/alerts`; evento com mais de 7 dias não aparece.
