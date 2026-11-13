# Operational 02 — PIN do cozinheiro: cadastro, troca, verificação e bloqueios

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI) |
| Dependências | Operational 01 |
| Bloqueia     | Operational 03, 06, 07 |
| Referência   | [acordo](../../docs/operational/ACORDO.md) decisões 16 a 27, 31, 36; [previews](../../docs/operational/previews/README.md) (PIN, Meu PIN) |

## 1. Objetivo

Guardar o PIN de 4 dígitos de cada cozinheiro, permitir o cadastro e a troca na conta pessoal, verificar o PIN com limites por cozinheiro e por dispositivo, e registrar os bloqueios e os avisos ao admin.

## 2. Escopo

**Dentro do escopo**
- Hash do PIN, com o mesmo algoritmo do hash de senha do `auth`.
- `PUT /api/operational/me/pin`, que exige a senha da conta.
- Verificação de PIN para a tela e função de verificação que a spec 03 usa nas ações.
- Contadores persistidos por cozinheiro e por dispositivo.
- Registro de eventos e aviso ao admin.

**Fora do escopo**
- Ações protegidas: Operational 03 e 05.
- Telas de "Meu PIN": Operational 07.
- Telas de bloqueio no dispositivo: Operational 08.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/operational/database/model.py` | alterar | `OperatorPin`, `OperatorLockout`, `DeviceFailureWindow`, `OperationalDeviceEvent` |
| `backend/src/modules/operational/service_pin.py` | criar | Cadastro, troca, verificação, contadores e bloqueios |
| `backend/src/modules/operational/service_events.py` | criar | Escrita append-only em `operational_device_events` e aviso ao admin |
| `backend/src/modules/operational/router.py` | alterar | `PUT /me/pin`, `POST /operators/{id}/verify-pin` |
| `backend/src/modules/operational/schemas.py` | alterar | Corpos de PIN |
| `backend/src/modules/operational/errors.py` | alterar | `INVALID_PIN`, `OPERATOR_BLOCKED`, `DEVICE_BLOCKED`, `PIN_NOT_SET`, `OPERATOR_NOT_ALLOWED` |
| `backend/src/modules/operational/public.py` | alterar | Função `verify_operator_pin` para a spec 03 |
| `backend/src/modules/auth/public.py` | usar | `verify_user_password` e `get_member` (sem alteração no `auth`) |
| `backend/alembic/versions/*_operational_pin.py` | criar | Migração das tabelas novas |
| `backend/tests/operational/test_pin.py` | criar | Testes desta spec |

## 4. Contrato da API

| Método | Rota | Quem chama | Corpo | Resposta | Erros |
|--------|------|------------|-------|----------|-------|
| PUT | `/api/operational/me/pin` | cozinheiro logado | `{ "password": str, "pin": "dddd" }` | 200 `{ pin_set_at }` | `401` senha errada; `403 OPERATOR_NOT_ALLOWED` papel diferente de `cook`; `422` PIN fora do formato |
| GET | `/api/operational/operators` | dispositivo | — | 200 lista `{ id, name }` ordenada por LIFO | `401` token do dispositivo inválido ou revogado |
| POST | `/api/operational/operators/{id}/verify-pin` | dispositivo | `{ "pin": "dddd" }` | 200 `{ valid: true }` | `401 INVALID_PIN`; `423 OPERATOR_BLOCKED` com `retry_after`; `423 DEVICE_BLOCKED` com `retry_after`; `409 PIN_NOT_SET` |
| GET | `/api/operational/security-alerts` | admin | — | 200 lista `{ type, device_name, operator_name, until, created_at }` dos últimos 7 dias | — |

- Em `verify-pin`, acerto **não** conta como ação, só retorna `valid: true`. A ação protegida (spec 03) refaz a verificação na própria transação.
- `retry_after` em segundos, no corpo do erro.
- `GET /operators` ordena pela LIFO da decisão 44, com a tabela `operator_selections` criada na spec 03. Nesta spec a ordenação é alfabética, e a spec 03 troca a ordem.

## 5. Schemas

- `PinSet { password: str (1–128), pin: str (exatamente 4 dígitos) }`
- `PinVerify { pin: str (exatamente 4 dígitos) }`
- `OperatorOut { id, name }` (sem nenhum dado de PIN)

## 6. Especificação técnica

**Hash:** `hash_pin` usa o mesmo módulo de hash de senha de `auth/credentials.py`. O PIN nunca é logado, nunca é devolvido e nunca entra em exceção.

**Contadores e janelas:**
- `OperatorLockout` por cozinheiro: `failed_count`, `locked_until`. Cinco erros seguidos (`failed_count` chega a 5) definem `locked_until = now + 5 min`. Acerto zera `failed_count`.
- `DeviceFailureWindow` por dispositivo: contagem de erros dos últimos 10 minutos. Vinte erros definem `locked_until = now + 10 min` no dispositivo. A janela é deslizante, por registros com timestamp.
- Um erro de um cozinheiro conta nas duas contagens.
- A verificação consulta o banco a cada tentativa e usa `SELECT ... FOR UPDATE` no contador, para que duas tentativas simultâneas não passem do limite.

**Validade na hora da ação (decisão 23):** antes de comparar o PIN, a verificação confere, no banco: membro ativo, papel `cook` e empresa ativa. Se falhar, responde `OPERATOR_NOT_ALLOWED`, sem contar erro.

**Troca de PIN (decisão 20):** exige a senha da conta (`verify_user_password` do `auth`). Troca com sucesso zera `OperatorLockout`. O PIN atual não é pedido.

**Aviso ao admin (decisão 26):** o bloqueio do dispositivo grava `OperationalDeviceEvent` do tipo `device_blocked` e uma notificação lida pelo painel do admin. A entrega é só painel no MVP (acordo, P7).

**Eventos (decisão 31):** `operational_device_events` é append-only, com tipos `paired`, `revoked`, `pin_invalid`, `operator_blocked`, `device_blocked`, `pin_changed`, `protected_action`. Cada evento guarda `company_id`, `device_id` (quando houver), `operator_id` (quando houver), `created_at` e um campo `details` em JSON sem PIN.

**Números (decisões 24 e 25, confirmadas):** 5 erros e 5 minutos por cozinheiro; 20 erros em 10 minutos e 10 minutos por dispositivo.

## 7. Decisões desta spec

1. Contadores no banco, com `FOR UPDATE` (motivo: decisão 27, valer entre instâncias e reinícios; evita passar do limite em paralelo).
2. Erro de um cozinheiro conta também no dispositivo (motivo: é o caminho do atacante que testa vários nomes, decisão 25).
3. `verify-pin` não grava ação (motivo: a tela testa o PIN sem efeito colateral).

## 8. Ajustes em outras specs

- Spec 06: consome `GET /security-alerts`, rota desta spec.
- Spec 03: a `operator_selections` (LIFO) é criada lá, e `GET /operators` passa a usá-la.

## 9. Critérios de aceite

- [ ] PIN é guardado só como hash, e nenhuma resposta, log ou exceção contém o PIN.
- [ ] Cinco erros seguidos bloqueiam o cozinheiro por 5 minutos, com `retry_after`.
- [ ] Acerto zera a contagem do cozinheiro.
- [ ] Vinte erros em 10 minutos, somando cozinheiros diferentes, bloqueiam o dispositivo por 10 minutos.
- [ ] Troca de PIN com senha errada não altera o PIN e não zera o bloqueio.
- [ ] Troca de PIN com senha certa zera o bloqueio do cozinheiro.
- [ ] Cozinheiro desativado ou com papel diferente de `cook` recebe `OPERATOR_NOT_ALLOWED` e não conta erro.
- [ ] Verificação de PIN não grava nada que conte como ação.
- [ ] Tentativas simultâneas não passam do limite.

## 10. Casos de teste

Arquivo `backend/tests/operational/test_pin.py`:

1. Cadastrar PIN com senha certa retorna 200 e grava só o hash.
2. Cadastrar PIN com senha errada retorna 401 e não altera o PIN.
3. PIN com 3 ou 5 dígitos, ou com letras, retorna 422.
4. Admin tentando cadastrar PIN retorna 403.
5. Verificação com PIN certo retorna `valid: true`.
6. Cinco erros seguidos do mesmo cozinheiro retornam `OPERATOR_BLOCKED` no quinto.
7. Tentativa do cozinheiro bloqueado, mesmo com o PIN certo, retorna `OPERATOR_BLOCKED`.
8. Após 5 minutos, a contagem volta a valer e o acerto zera.
9. Vinte erros de cozinheiros diferentes em 10 minutos bloqueiam o dispositivo.
10. Erro de um cozinheiro conta no dispositivo.
11. Cozinheiro sem PIN recebe `PIN_NOT_SET`.
12. Cozinheiro desativado recebe `OPERATOR_NOT_ALLOWED` sem contar erro.
13. Dispositivo revogado não consegue verificar PIN (`DEVICE_REVOKED` da spec 01).
14. Cozinheiro de outra empresa não aparece em `GET /operators` nem é verificado.
15. Corrida: dez tentativas simultâneas erradas não passam de cinco no mesmo cozinheiro.
16. Bloqueio do dispositivo gera evento `device_blocked` e aviso no painel.
