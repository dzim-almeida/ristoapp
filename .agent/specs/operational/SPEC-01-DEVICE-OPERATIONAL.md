# Operational 01 — Dispositivo operacional: cadastro, pareamento e revogação

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI) |
| Dependências | — |
| Bloqueia     | Operational 02, 03, 06 |
| Referência   | [acordo](../../docs/operational/ACORDO.md) decisões 1 a 7, 34, 38, 49; [previews](../../docs/operational/previews/README.md) (pareamento, revogado) |

## 1. Objetivo

Criar o módulo `operational` com a entidade `operational_devices`, o pareamento de um aparelho por código de uso único, a emissão e a validação do token do dispositivo e a revogação imediata. Nenhuma ação de produção muda nesta spec.

## 2. Escopo

**Dentro do escopo**
- Módulo `modules/operational/` com `public.py`, models, repository, service, schemas e router.
- Tabelas `operational_devices` e `operational_pairing_codes`.
- Geração de código de pareamento pelo admin.
- Troca do código por token pelo aparelho.
- Listagem, revogação e regeneração de token pelo admin.
- Dependência `get_operational_device` que valida o token do cabeçalho `X-Operational-Device-Token` (nome em inglês, cabeçalho próprio, decisão 38).

**Fora do escopo**
- PIN e bloqueios: Operational 02.
- Ações protegidas e `device_id`: Operational 03.
- Telas de administração: Operational 06.
- Offline e identificação biométrica: fora do escopo do acordo (§7).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/operational/__init__.py`, `public.py` | criar | Contrato público: DTOs, exceções e a dependência do dispositivo |
| `backend/src/modules/operational/database/model.py` | criar | `OperationalDevice`, `OperationalPairingCode` |
| `backend/src/modules/operational/database/repository.py` | criar | Consultas por `company_id` |
| `backend/src/modules/operational/service.py` | criar | Regras de pareamento, revogação e regeneração |
| `backend/src/modules/operational/schemas.py` | criar | Corpos e respostas |
| `backend/src/modules/operational/errors.py` | criar | `INVALID_PAIRING_CODE`, `PAIRING_CODE_EXPIRED`, `DEVICE_REVOKED` |
| `backend/src/modules/operational/dependencies.py` | criar | `get_operational_device` |
| `backend/src/modules/operational/router.py` | criar | Rotas de `/api/operational/devices` |
| `backend/src/main.py` | alterar | Registrar o router |
| `backend/alembic/env.py` | alterar | Importar os models do módulo (ver checklist: um módulo esquecido faz o autogenerate remover tabelas) |
| `backend/alembic/versions/*_operational_devices.py` | criar | Migração das duas tabelas |
| `backend/tests/operational/` | criar | Testes desta spec |

## 4. Contrato da API

Prefixo `/api/operational`. Rotas de admin usam sessão (`AdminContext`). Rotas de dispositivo usam o cabeçalho `X-Operational-Device-Token`.

| Método | Rota | Quem chama | Corpo | Resposta | Erros |
|--------|------|------------|-------|----------|-------|
| POST | `/devices` | admin | `{ "name": str }` | 201 `{ id, name, status }` | `422` nome vazio |
| POST | `/devices/{id}/pairing-codes` | admin | — | 201 `{ code, expires_at }` | `404` dispositivo de outra empresa; `409` dispositivo revogado |
| POST | `/devices/pair` | dispositivo | `{ "code": str }` | 200 `{ device_id, token }` | `400 INVALID_PAIRING_CODE`; `400 PAIRING_CODE_EXPIRED` |
| GET | `/devices` | admin | — | 200 lista `{ id, name, status, paired_at }` | — |
| POST | `/devices/{id}/revoke` | admin | — | 200 `{ id, status: "revoked" }` | `404`; `409` já revogado |
| POST | `/devices/{id}/regenerate` | admin | — | 200 `{ token }` | `409` dispositivo revogado |

- O token aparece **uma única vez**, na resposta de pareamento ou de regeneração. Depois, só o hash existe no banco.
- Código de pareamento: 6 caracteres de `ABCDEFGHJKMNPQRSTUVWXYZ23456789` (sem caracteres ambíguos), gerado com `secrets`.
- Erros seguem `rules/api-contract.md`. Mensagens em PT-BR, códigos em inglês.

## 5. Schemas

- `DeviceCreate { name: str (1–60, sem espaços só) }`
- `PairRequest { code: str (6 caracteres) }`
- `DeviceOut { id, name, status: "active" | "revoked", paired_at | null }`
- `PairingCodeOut { code, expires_at }`

## 6. Especificação técnica

**`OperationalDevice`:** `id`, `company_id`, `name`, `status`, `token_hash`, `paired_by`, `paired_at`, `revoked_by`, `revoked_at`, mais `created_by` e `created_at` pelo `AuditMixin`. Índice único `(company_id, name)` entre ativos.

**`OperationalPairingCode`:** `id`, `company_id`, `device_id`, `code_hash`, `expires_at`, `used_at`, `failed_attempts`. Um código vale por 10 minutos e é de uso único. Após 5 tentativas erradas, `failed_attempts` chega a 5 e o código fica inválido.

**Pareamento:** o serviço procura códigos ativos da empresa pelo hash do código informado. Se não encontra, incrementa `failed_attempts` do código mais recente pendente e devolve `INVALID_PAIRING_CODE`. Se o código existe e passou de `expires_at`, devolve `PAIRING_CODE_EXPIRED`. Se acerta, marca `used_at`, gera o token, grava `token_hash` e `paired_at`. Tudo em uma transação.

**Token:** 32 bytes aleatórios em base64url, prefixo `odt_`. Hash com SHA-256 (token tem alta entropia, não precisa de KDF).

**Revogação:** `status = revoked`, `revoked_by`, `revoked_at`. A dependência `get_operational_device` consulta o banco em cada requisição e rejeita dispositivo revogado com `DEVICE_REVOKED`. Isso garante efeito imediato (decisão 6).

**`public.py`** expõe: `OperationalDeviceContext` (dataclass com `device_id`, `company_id`), `get_operational_device` e as exceções. Não expõe o model.

**Isolamento:** todas as consultas filtram por `company_id` vindo do `SecurityContext` do admin ou do contexto do dispositivo, nunca do corpo da requisição.

## 7. Decisões desta spec

1. Token com hash SHA-256, sem KDF, porque tem 256 bits de entropia (motivo: custo baixo a cada requisição do dispositivo).
2. Revogação checada no banco em cada requisição, sem cache (motivo: decisão 6, efeito imediato).
3. Falha de pareamento incrementa o código, não o dispositivo (motivo: o código é o alvo da tentativa; o limite por dispositivo é da spec 02).

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [ ] Admin cria dispositivo com nome e recebe código válido por 10 minutos.
- [ ] Código usado uma vez não pareia de novo.
- [ ] Sexto erro no mesmo código o invalida mesmo com a senha certa depois.
- [ ] Token emitido aparece só na resposta de pareamento e de regeneração.
- [ ] Revogação faz a próxima requisição do aparelho receber `DEVICE_REVOKED`.
- [ ] Dispositivo de outra empresa responde `404` para todas as rotas de admin.
- [ ] Migração sobe e desce no banco local sem perda, sem `DROP` de outras tabelas.
- [ ] `alembic check` não aponta diferenças.

## 10. Casos de teste

Arquivo `backend/tests/operational/test_devices.py`:

1. Criar dispositivo com nome válido retorna 201.
2. Criar dispositivo com nome só de espaços retorna 422.
3. Gerar código para dispositivo revogado retorna 409.
4. Parear com código correto retorna token e marca `used_at`.
5. Reutilizar código pareado retorna `INVALID_PAIRING_CODE`.
6. Código expirado retorna `PAIRING_CODE_EXPIRED`.
7. Cinco códigos errados invalidam o código; o sexto correto também falha.
8. Token é guardado só como hash (nenhuma coluna contém o texto do token).
9. Revogar dispositivo: a próxima requisição com o token retorna `DEVICE_REVOKED`.
10. Revogar dispositivo já revogado retorna 409.
11. Regenerar token invalida o token anterior.
12. Admin de outra empresa não lista, não revoga e não gera código para o dispositivo.
13. Corrida: dois pareamentos simultâneos com o mesmo código, só um vence.
