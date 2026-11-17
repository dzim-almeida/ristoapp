# Operational 01 — Dispositivo operacional: cadastro, pareamento e revogação

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-13) |
| Camada       | Backend (FastAPI) |
| Dependências | CORE-02, Auth 17 |
| Bloqueia     | Operational 02, 03, 06 |
| Referência   | [acordo](../../../docs/operational/ACORDO.md) decisões 1 a 7, 31, 34, 38, 54; [previews](../../../docs/operational/previews/README.md) (`svg/15` a `svg/20`) |

> **Revisão 1 (2026-11-13):** alinhada à revisão 1 do acordo. Prefixo `/api/v1/operational`. O token vai em cookie HttpOnly, e não no corpo nem em cabeçalho (decisão 38). O código de pareamento tem hash HMAC, com limite de erros por IP e global; sai o limite de 5 tentativas por código, que não tinha como ser implementado (decisão 4). Entram o status `pending`, o `last_seen_at` e o "novo código" no lugar de `/regenerate` (decisões 3 e 54). Erros com status do acordo §4.

> **Revisão 2 (2026-11-13):** as mudanças em outros módulos saíram desta spec para specs dos próprios módulos, na ordem do [roteiro](../ROTEIRO-IMPLEMENTACAO.md) (skill `spec` §2.4). O segredo do HMAC, os parâmetros do cookie e os cabeçalhos de proxy vão para a CORE-02. A reexportação de `verify_origin` vai para a Auth 17.

> **Revisão 3 (2026-11-13):** implementação.
> - **Router em pasta:** `routers/devices.py` em vez de `router.py`, porque as specs 03 a 05 acrescentam `routers/reading.py`, `declared.py` e `protected.py` (regra "um arquivo = arquivo; vários = pasta"). Limites em `constants.py`; `OperationalDeviceContext` em `services/devices.py`, reexportado no `public.py`.
> - **`get_counter_session` antecipada da spec 02:** a tentativa errada de pareamento já precisa da sessão própria (§6, passo 4). Fica em `dependencies.py`, como a spec 02 descreve.
> - **Erros:** `DEVICE_NOT_FOUND` (404) para dispositivo inexistente ou de outra empresa. `INVALID_PAIRING_CODE` com `field: "code"`. O `locked_until` vai em `details` no formato do envelope atual (`[{ "field": "locked_until", "message": "<ISO 8601>" }]`), que o `toApiError` do frontend lê como `fields.locked_until`; o envelope do `core` não mudou.
> - **Teto global:** o `locked_until` é o 200º erro mais recente mais 10 minutos, quando a janela baixa do teto. Requisição bloqueada não grava tentativa (senão o bloqueio nunca terminaria).
> - **`GET /devices`** devolve `SuccessResponse[list[DeviceOut]]` sem paginação, como a spec pede, ordenada pelo nome.
> - O pareamento também grava `last_seen_at`. `CHECK`s extras amarram o status ao token (`pending` sem token, `active` com token, `revoked` com data).
> - Um código malformado (tamanho ou letra fora do alfabeto) é tratado como inexistente: grava a tentativa e responde `INVALID_PAIRING_CODE`, sem consultar o banco.
> - Fora da lista: `constants.py`, `tests/modules/operational/conftest.py`.

## 1. Objetivo

Criar o módulo `operational` com a entidade `operational_devices`. O admin cadastra o aparelho com nome e gera um código de uso único. O aparelho troca o código por um cookie de dispositivo, e o admin pode revogar ou gerar novo código. Nenhuma ação de produção muda nesta spec.

## 2. Escopo

**Dentro do escopo**
- Módulo `modules/operational/` com `public.py`, models, repository, service, schemas, errors, dependencies e router.
- Tabelas `operational_devices`, `operational_pairing_codes`, `operational_pairing_attempts` e `operational_device_events` (só os tipos de dispositivo; a spec 02 acrescenta os de PIN).
- Cadastro com nome e primeiro código, novo código, revogação e listagem para o admin.
- Pareamento público com limite por IP e global.
- Dependência `get_operational_device`, que lê o cookie, confere o status no banco e atualiza `last_seen_at`.
- `GET /device` para a guarda de rota do aparelho.

**Fora do escopo**
- PIN, bloqueios e alertas: Operational 02.
- Leituras e ações do aparelho: Operational 03 a 05.
- Telas: Operational 06 e 08.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/operational/__init__.py`, `public.py` | criar | `OperationalDeviceContext`, `get_operational_device` e erros públicos |
| `backend/src/modules/operational/database/model.py` | criar | `OperationalDevice`, `OperationalPairingCode`, `OperationalPairingAttempt`, `OperationalDeviceEvent` |
| `backend/src/modules/operational/database/repository.py` | criar | Consultas filtradas por `company_id` |
| `backend/src/modules/operational/services/devices.py` | criar | Cadastro, código, pareamento, revogação |
| `backend/src/modules/operational/services/events.py` | criar | Escrita append-only de eventos |
| `backend/src/modules/operational/security.py` | criar | Geração de código e token, HMAC do código, SHA-256 do token, cookie do dispositivo |
| `backend/src/modules/operational/schemas.py` | criar | Corpos e respostas |
| `backend/src/modules/operational/errors.py` | criar | `INVALID_PAIRING_CODE`, `PAIRING_BLOCKED`, `DEVICE_NOT_PAIRED`, `DEVICE_REVOKED` |
| `backend/src/modules/operational/dependencies.py` | criar | `get_operational_device` |
| `backend/src/modules/operational/router.py` | criar | Rotas de `/api/v1/operational` |
| `backend/src/main.py` | alterar | Registrar o router |
| `backend/alembic/env.py` | alterar | Importar os models do módulo (um módulo esquecido faz o autogenerate remover tabelas) |
| `backend/alembic/versions/*_operational_devices.py` | criar | Migração das quatro tabelas |
| `backend/tests/modules/operational/test_operational_devices.py` | criar | Testes desta spec |

## 4. Contrato da API

Prefixo `/api/v1/operational`. Rotas de admin usam `AdminContext`. Rotas do aparelho usam o cookie do dispositivo.

| Método | Rota | Quem chama | Corpo | Resposta | Erros |
|--------|------|------------|-------|----------|-------|
| POST | `/devices` | admin | `{ "name": str }` | 201 `{ device: DeviceOut, pairing_code: PairingCodeOut }` | `422` nome inválido; `409 DEVICE_NAME_TAKEN` nome repetido entre não revogados |
| GET | `/devices` | admin | — | 200 lista de `DeviceOut` | — |
| POST | `/devices/{id}/pairing-code` | admin | — | 201 `PairingCodeOut` | `404` outra empresa ou inexistente |
| POST | `/devices/{id}/revoke` | admin | — | 200 `DeviceOut` | `404`; `409 DEVICE_ALREADY_REVOKED` |
| POST | `/pair` | aparelho, sem sessão | `{ "code": str }` | 200 `{ device: { id, name } }` com `Set-Cookie` | `400 INVALID_PAIRING_CODE`; `423 PAIRING_BLOCKED` com `locked_until` |
| GET | `/device` | aparelho | — | 200 `{ id, name, status }` | `401 DEVICE_NOT_PAIRED`; `401 DEVICE_REVOKED` |

- O token **nunca** aparece no corpo. Vai só no `Set-Cookie` do pareamento.
- `POST /pair` passa por `verify_origin` (decisão 38).
- Código: 6 caracteres de `ABCDEFGHJKMNPQRSTUVWXYZ23456789` (sem caracteres ambíguos), gerado com `secrets`. A entrada é normalizada (maiúsculas, sem espaço nem hífen) antes do HMAC.
- Erros seguem `rules/api-contract.md`: mensagens em PT-BR, códigos em inglês. `INVALID_PAIRING_CODE` usa uma mensagem só ("Código inválido ou expirado") para inexistente, expirado e já usado.

## 5. Schemas

- `DeviceCreate { name: str }`: 1 a 60 caracteres depois do `strip`.
- `PairRequest { code: str }`: até 10 caracteres antes da normalização.
- `DeviceOut { id, name, status: "pending" | "active" | "revoked", paired_at | null, last_seen_at | null, revoked_at | null }`
- `PairingCodeOut { code, expires_at }`

## 6. Especificação técnica

**`OperationalDevice`:** `id`, `company_id`, `name`, `status`, `token_hash` (nulo em `pending`), `paired_by` (nulo: o pareamento é feito pelo aparelho; guarda o admin que gerou o código usado), `paired_at`, `revoked_by`, `revoked_at`, `last_seen_at`, mais `AuditMixin`. Índice único parcial `(company_id, lower(name))` onde `status <> 'revoked'`. Índice único em `token_hash`.

**`OperationalPairingCode`:** `id`, `company_id`, `device_id`, `code_hash` (HMAC-SHA256 com `OPERATIONAL_PAIRING_SECRET`, índice único), `created_by`, `expires_at`, `used_at`, `invalidated_at`.

**Cadastro (`POST /devices`):** cria o dispositivo em `pending`, gera o primeiro código e grava o evento `device_created`.

**Novo código (`POST /devices/{id}/pairing-code`, decisão 54):** vale para qualquer status. Na mesma transação: marca `invalidated_at` nos códigos pendentes do dispositivo, apaga `token_hash`, passa o status para `pending` e limpa `revoked_*` (o aparelho atual perde acesso na hora) e gera o código. Evento `pairing_code_issued`.

**Pareamento (`POST /pair`):**
1. Pega o IP de `request.client.host`. Se o IP tem 10 erros nos últimos 10 minutos em `operational_pairing_attempts`, responde `PAIRING_BLOCKED` com `locked_until` (último erro + 10 minutos). Se a soma global de erros nos últimos 10 minutos chegou a **200**, responde `PAIRING_BLOCKED` para todos até a janela baixar.
2. Busca o código por `code_hash`, com `FOR UPDATE`. Se não existe, expirou, foi usado ou invalidado, grava uma tentativa (`ip`, `failed_at`) e responde `INVALID_PAIRING_CODE`.
3. Se acerta: marca `used_at`, gera o token (32 bytes de `secrets`, base64url, prefixo `odt_`), grava `token_hash` (SHA-256), `status = active`, `paired_at`, e o evento `device_paired`. Devolve o cookie.
4. A tentativa errada é gravada em **sessão própria com commit**, para que o rollback da resposta de erro não a desfaça (mesma regra do contador de PIN, decisão 14).

**Cookie do dispositivo (decisão 38):** chave `ristoapp_device`, `HttpOnly`, `Secure` e `SameSite` iguais aos do refresh, `Path=/api/v1/operational`, `Max-Age` de 400 dias (limite dos navegadores). O token não expira no servidor (decisão 5), então a dependência regrava o cookie quando renova `last_seen_at`, para o navegador não descartá-lo.

**`get_operational_device`:** lê o cookie, busca por `token_hash`. Sem cookie ou sem dispositivo com aquele hash: `DEVICE_NOT_PAIRED`. Revogado: `DEVICE_REVOKED`. Atualiza `last_seen_at` no máximo uma vez a cada 5 minutos, para não gravar em toda leitura. Devolve `OperationalDeviceContext(device_id, company_id, device_name)`. Sem cache: a revogação vale na próxima requisição (decisão 6). As rotas de escrita do aparelho também dependem de `verify_origin`.

**Revogação:** `status = revoked`, `revoked_by`, `revoked_at`, códigos pendentes invalidados, evento `device_revoked`. O `token_hash` fica guardado só para o aparelho revogado receber `DEVICE_REVOKED` (tela "Dispositivo desativado") em vez de `DEVICE_NOT_PAIRED`. O novo código apaga o hash, e o aparelho antigo volta à tela de pareamento.

**Eventos (`operational_device_events`, decisão 31):** `id`, `company_id`, `device_id`, `operator_id` (nulo nesta spec), `actor_user_id` (admin, quando houver), `type`, `details` (JSON, sem segredo), `created_at`. Append-only: o repositório não tem `update` nem `delete`.

**Isolamento:** rotas de admin filtram pelo `company_id` do `SecurityContext`. O aparelho só conhece o `company_id` do próprio registro. O pareamento não recebe empresa: o código já identifica o dispositivo.

## 7. Decisões desta spec

1. Token com SHA-256, sem KDF, porque tem 256 bits de entropia (motivo: custo baixo em cada requisição do aparelho).
2. Código com HMAC-SHA256 e segredo do servidor (motivo: a busca é pelo próprio código, então o hash precisa ser determinístico, e o segredo impede adivinhar códigos a partir de um vazamento do banco).
3. Teto global de 200 erros em 10 minutos (motivo: com 31⁶ códigos possíveis e poucos códigos ativos, o teto torna inviável a varredura por muitos IPs).
4. `last_seen_at` gravado no máximo a cada 5 minutos (motivo: evitar uma escrita por leitura).

## 8. Ajustes em outras specs

- Spec 02 acrescenta os tipos de evento de PIN e os contadores.
- Spec 06 consome as rotas de admin.
- Spec 08 consome `/pair` e `/device`.

## 9. Critérios de aceite

- [x] Admin cadastra o dispositivo com nome e recebe um código válido por 10 minutos.
- [x] Código usado uma vez não pareia de novo.
- [x] O token nunca aparece no corpo de nenhuma resposta, só no `Set-Cookie`, e o banco guarda só o hash.
- [x] Dez códigos errados do mesmo IP em 10 minutos devolvem `PAIRING_BLOCKED` com `locked_until`, mesmo para um código certo.
- [x] A tentativa errada continua gravada depois da resposta de erro.
- [x] Revogação faz a próxima requisição do aparelho receber `DEVICE_REVOKED`.
- [x] Novo código derruba o aparelho atual na hora e permite parear de novo, inclusive um revogado.
- [x] Dispositivo de outra empresa responde `404` em todas as rotas de admin.
- [x] Migração sobe e desce no banco local, e `alembic check` não aponta diferenças.

## 10. Casos de teste

Arquivo `backend/tests/modules/operational/test_operational_devices.py`:

1. Cadastrar com nome válido retorna 201, status `pending` e código.
2. Nome só com espaços retorna 422. Nome repetido entre não revogados retorna 409.
3. Parear com o código certo grava o cookie com os atributos esperados e muda o status para `active`.
4. Reutilizar código usado, código expirado e código invalidado retornam o mesmo `INVALID_PAIRING_CODE`.
5. Dez erros do mesmo IP bloqueiam aquele IP; outro IP continua pareando.
6. Teto global: 200 erros de IPs diferentes bloqueiam o pareamento.
7. Erro de pareamento continua gravado depois do rollback da requisição (teste com sessão real, fora da transação do fixture).
8. Nenhuma coluna nem resposta contém o texto do token ou do código.
9. Revogar: a próxima chamada a `/device` retorna `DEVICE_REVOKED`. Revogar de novo retorna 409.
10. Novo código: o cookie antigo passa a receber `DEVICE_NOT_PAIRED`, o código anterior fica inválido e o novo pareia, inclusive num dispositivo revogado.
11. `/pair` com `Origin` fora da lista é recusado.
12. Admin de outra empresa não lista, não revoga e não gera código.
13. Corrida: dois pareamentos simultâneos com o mesmo código, só um vence.
14. `last_seen_at` não é regravado em duas leituras seguidas dentro de 5 minutos.
