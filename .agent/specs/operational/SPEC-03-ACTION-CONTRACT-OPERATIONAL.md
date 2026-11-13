# Operational 03 — Contrato de ação: dispositivo, PIN, leitura mínima e `device_id`

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI) |
| Dependências | Operational 01, 02 |
| Bloqueia     | Operational 04, 05, 08 |
| Referência   | [acordo](../../docs/operational/ACORDO.md) decisões 9, 10, 14, 15, 28 a 30, 44 |

## 1. Objetivo

Criar a dependência que monta o contexto de uma ação do dispositivo, com a validação dupla (dispositivo ativo e PIN de cozinheiro ativo) feita na mesma transação da gravação. Criar o contrato mínimo de leitura para que o dispositivo consulte produção, fichas e estoque sem usuário. Preencher `device_id` no livro-razão e na auditoria. Criar a ordenação LIFO por dispositivo.

## 2. Escopo

**Dentro do escopo**
- Dependência `get_operational_action_context` para as rotas de ação.
- Contrato `ReadContext` com `company_id` e `role`, tipado nos serviços de leitura.
- `device_id` nas gravações de `stock_movements` e `inventory_audit_logs`.
- Tabela `operator_selections` e a ordenação LIFO de `GET /operators`.

**Fora do escopo**
- Regras de autoria da OP: Operational 04.
- Quais rotas exigem PIN: Operational 05.
- Telas: Operational 08.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/operational/dependencies.py` | alterar | `get_operational_action_context` |
| `backend/src/modules/operational/service_selection.py` | criar | Registro de seleção e ordenação LIFO |
| `backend/src/modules/operational/database/model.py` | alterar | `OperatorSelection` |
| `backend/src/modules/operational/public.py` | alterar | `OperationalActionContext`, `ReadContext`, `verify_and_build_action_context` |
| `backend/src/modules/production/dependencies.py` | alterar | Dependências de leitura passam a aceitar `ReadContext` (decisão 29) |
| `backend/src/modules/production/services/reading.py` | alterar | Tipagem de `SecurityContext` trocada por `ReadContext` onde só há leitura |
| `backend/src/modules/inventory/services/ledger.py` | alterar | Recebe `device_id` (decisão 30) |
| `backend/src/modules/inventory/services/*.py` (leituras) | alterar | Tipagem de leitura trocada por `ReadContext` |
| `backend/src/modules/inventory/database/model.py` | alterar | Nenhuma coluna nova: `device_id` já existe em `stock_movements` e `inventory_audit_logs` (VARCHAR 100) |
| `backend/src/modules/recipes/services/*.py` (leituras) | alterar | Tipagem de leitura trocada por `ReadContext` |
| `backend/tests/operational/test_action_context.py` | criar | Testes desta spec |

Nota: as mudanças em `production`, `inventory` e `recipes` são só de tipagem nas leituras e de passagem de `device_id`. Nenhuma lógica muda.

## 4. Contrato da API

Nenhuma rota nova nesta spec. O que muda:

- `GET /api/operational/operators` passa a ordenar por LIFO por dispositivo (decisão 44).
- Rotas de leitura de `production`, `inventory` e `recipes` aceitam o token do dispositivo, além da sessão de usuário. Resposta igual.
- Rotas de gravação de `production` e `inventory` que já existem continuam iguais nesta spec. A spec 05 acrescenta `operator_id` e `pin`.

Erros de dispositivo: `401` token ausente ou inválido; `403 DEVICE_REVOKED` para revogado (decisão 6).

## 5. Schemas

- `OperationalActionContext` (dataclass): `device_id`, `company_id`, `operator_id`, `operator_role`, `operator_name`.
- `ReadContext` (Protocol): `company_id: UUID`, `role: CompanyRole`. `SecurityContext` satisfaz o protocolo sem mudança.

## 6. Especificação técnica

**`verify_and_build_action_context(session, device, operator_id, pin)`** (em `public.py`):
1. Confirma o dispositivo: ativo e da empresa do token.
2. Confirma o cozinheiro: ativo, papel `cook`, mesma empresa (decisão 23, no banco).
3. Confere o PIN com `verify_operator_pin` da spec 02, que contabiliza erro e bloqueio.
4. Devolve `OperationalActionContext`.
Tudo na mesma transação da gravação que a rota faz depois. Se a gravação falhar, o erro de PIN já contado continua contado (a verificação faz `flush`, não rollback).

**`device_id` nas gravações:** o serviço de ledger recebe `device_id: UUID | None` no `ctx` e grava. Leituras não gravam nada.

**Ordenação LIFO (decisão 44):**
- `operator_selections` (`device_id`, `operator_id`, `selected_at`), chave única `(device_id, operator_id)`.
- `POST /api/operational/devices/me/selections` (dispositivo) grava ou atualiza `selected_at` quando o cozinheiro é escolhido como responsável. Chamada feita pela tela na seleção, sem PIN.
- `GET /operators` ordena por `selected_at DESC NULLS LAST, name ASC`.
- Não há reordenação com a tela aberta: a ordem vem da resposta do momento da abertura.

**Isolamento:** `device_id` e `company_id` vêm do token, nunca do corpo.

## 7. Decisões desta spec

1. Protocolo `ReadContext` em vez de `SecurityContext` nas leituras (motivo: decisão 29, dispositivo lê sem usuário; `auth` não muda).
2. Validação do PIN faz `flush` na mesma transação (motivo: decisão 14, a verificação e a gravação são atômicas; erro de PIN é contado mesmo se a gravação falhar).
3. Seleção de responsável grava na LIFO sem PIN (motivo: a seleção não é autenticação, só ordena).
4. `device_id` não é coluna nova (motivo: já existe e está vazia desde a fase 1).

## 8. Ajustes em outras specs

- Revogação da decisão 15 do `transactions` (Lote 2C), pelo acordo (decisão 30).
- Spec 02: `GET /operators` passa a usar a LIFO desta spec.

## 9. Critérios de aceite

- [ ] Ação com token de dispositivo e PIN certo passa; sem PIN, falha.
- [ ] Dispositivo sozinho não executa nenhuma gravação protegida.
- [ ] Leitura de produção, fichas e estoque funciona com token de dispositivo e sem sessão.
- [ ] Gravação de movimentação registra o `device_id` do aparelho.
- [ ] `GET /operators` mostra o último selecionado primeiro, e os nunca selecionados em ordem alfabética depois.
- [ ] Dispositivo revogado recebe `DEVICE_REVOKED` em leituras e ações.
- [ ] Nenhuma lógica de cálculo, estoque ou OP foi alterada, só tipagem e `device_id`.

## 10. Casos de teste

Arquivo `backend/tests/operational/test_action_context.py`:

1. Ação com dispositivo ativo, cozinheiro ativo e PIN certo monta o contexto.
2. Ação com PIN errado conta erro e não monta o contexto.
3. Cozinheiro desativado no meio da sessão é recusado na ação seguinte (efeito imediato).
4. Cozinheiro com papel `stockist` é recusado.
5. Dispositivo revogado é recusado com `DEVICE_REVOKED`.
6. Leitura de OP com token de dispositivo retorna o mesmo corpo que com sessão.
7. Leitura não cria nenhuma linha de auditoria.
8. Gravação de movimentação grava `device_id`.
9. Seleção grava a linha em `operator_selections` e a segunda seleção atualiza `selected_at`.
10. `GET /operators` ordena LIFO e depois por nome.
11. Dispositivo de outra empresa não vê cozinheiros nem gravações da empresa.
12. Falha na gravação após PIN certo não desfaz o acerto (o contador de erro não é afetado por acerto).
