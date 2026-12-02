# Operational 03 — Leitura no dispositivo: contrato mínimo, rotas de leitura e ordem LIFO

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-13) |
| Camada       | Backend (FastAPI) |
| Dependências | Operational 01, 02; Inventory 22; Tech-spec 15; Production 17 |
| Bloqueia     | Operational 04, 08; Production 19; Tech-spec 16 |
| Referência   | [acordo](../../../docs/operational/ACORDO.md) decisões 8, 9, 22, 29, 44, 51, 52 |

> **Revisão 5 (2026-12-01) — série da contagem e da etiqueta:** a [Inventory 33](../../inventory/completed/SPEC-33-COOK-READS-MOVEMENTS-INVENTORY.md) faz insumos e lotes do aparelho chegarem sem estoque e tira o histórico do lote.

> **Revisão 4 (2026-12-01) — série da contagem e da etiqueta:** a [Production 20](../../production/completed/SPEC-20-ORDERS-WITHOUT-STOCK-PRODUCTION.md) faz o detalhe da OP no aparelho chegar sem R$ nem saldo do lote.

> **Revisão 1 (2026-11-13):** a antiga spec 03 ("Contrato de ação") foi dividida.
> - **Fica nesta spec:** a leitura no dispositivo, com o `TenantContext` no `core` (decisão 29), as rotas próprias de leitura em `/api/v1/operational` (decisão 51), `GET /operators` e a ordem LIFO.
> - **Vai para a spec 04:** a dependência de ação e o `device_id`.
> - **Vai para a spec 05:** a verificação de PIN nas ações.
> - **Muda:** as rotas existentes não aceitam mais o token do dispositivo. A seleção LIFO é gravada pela própria gravação (specs 04 e 05), sem rota avulsa.

> **Revisão 2 (2026-11-13):** as mudanças em outros módulos saíram desta spec para specs dos próprios módulos, na ordem do [roteiro](../ROTEIRO-IMPLEMENTACAO.md) (skill `spec` §2.4). O `TenantContext` vai para a CORE-02; a tipagem e a exportação das leituras vão para Inventory 22, Tech-spec 15 e Production 17.

> **Revisão 3 (2026-11-13):** implementação.
> - `DeviceReadContext` fica em `services/operators.py`, com `company_id`, `device_id` e `role = cook`; `get_device_read_context` (em `dependencies.py`) o monta a partir de `get_operational_device`.
> - **Lista de leituras conferida contra as chamadas das telas:** é a da §4, sem acréscimo. `POST /production/orders/preview` também passa por `verify_origin`, por ser `POST` com cookie, embora não grave nada.
> - **`GET /operators`:** parte de quem tem PIN (`operator_pins`) e confere cada um com `get_active_member_by_user` (Auth 17), que lê usuário, vínculo e empresa ativos. Uma consulta por cozinheiro com PIN: o contrato do `auth` não tem busca em lote, e a lista de uma cozinha é curta. A ordem por nome ignora maiúsculas (`casefold`), com o id como desempate.
> - `record_selection` (upsert em `operator_selections`) entrou nesta spec junto da tabela; as specs 04 e 05 a chamam.
> - Fora da lista: `schemas.py` (`OperatorOut`), `database/repository.py` (consultas de seleção e de quem tem PIN) e `tests/modules/operational/conftest.py` (importa os fixtures da produção).

## 1. Objetivo

Permitir que o aparelho leia produção, lotes, separação, insumos e fichas sem sessão de usuário, com o perfil `cook`. A leitura passa por rotas próprias que chamam os serviços de leitura existentes por meio de um contrato mínimo de tenant. Entrega também a lista de cozinheiros na ordem LIFO do aparelho.

## 2. Escopo

**Dentro do escopo**
- Uso do `TenantContext` (CORE-02) e das leituras exportadas por Inventory 22, Tech-spec 15 e Production 17.
- Contexto de leitura do aparelho (`DeviceReadContext`, `role = cook`).
- Rotas de leitura em `/api/v1/operational`, que delegam aos `public.py` dos módulos.
- Tabela `operator_selections` e `GET /operators` na ordem LIFO.

**Fora do escopo**
- Gravações (declaradas e protegidas): Operational 04 e 05.
- Telas: Operational 08.
- Qualquer mudança nas rotas atuais do app (decisão 52).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/operational/dependencies.py` | alterar | `get_device_read_context` |
| `backend/src/modules/operational/routers/reading.py` | criar | Rotas de leitura do aparelho |
| `backend/src/modules/operational/services/operators.py` | criar | Lista de cozinheiros e ordem LIFO |
| `backend/src/modules/operational/database/model.py` | alterar | `OperatorSelection` |
| `backend/src/main.py` | alterar | Registrar o router de leitura |
| `backend/alembic/versions/*_operational_selections.py` | criar | Migração |
| `backend/tests/modules/operational/test_operational_device_read.py` | criar | Testes desta spec |

O `TenantContext` vem da CORE-02. As leituras de `inventory`, `recipes` e `production` são tipadas e exportadas nas specs Inventory 22, Tech-spec 15 e Production 17. Esta spec não altera arquivo de outro módulo.

## 4. Contrato da API

Todas as rotas usam o cookie do dispositivo (`get_operational_device`, spec 01) e respondem com o mesmo corpo da rota equivalente do app, com o filtro de papel de `cook`.

| Método | Rota do aparelho | Equivalente no app |
|--------|------------------|--------------------|
| GET | `/api/v1/operational/operators` | — (nova) |
| GET | `/api/v1/operational/production/orders` | `GET /api/v1/production/orders` |
| GET | `/api/v1/operational/production/orders/summary` | `GET /api/v1/production/orders/summary` |
| GET | `/api/v1/operational/production/orders/{id}` | `GET /api/v1/production/orders/{id}` |
| POST | `/api/v1/operational/production/orders/preview` | `POST /api/v1/production/orders/preview` (só leitura) |
| GET | `/api/v1/operational/inventory/lots`, `/lots/summary`, `/lots/by-code`, `/lots/{id}`, `/lots/{id}/labels`, `/lots/{id}/movements`, `/lots/{id}/inputs` | mesmas rotas em `/api/v1/inventory` |
| GET | `/api/v1/operational/inventory/separations`, `/separations/summary` | mesmas rotas em `/api/v1/inventory` |
| GET | `/api/v1/operational/inventory/items`, `/categories/options` | mesmas rotas em `/api/v1/inventory` (as que a separação sem lote usa) |
| GET | `/api/v1/operational/recipes/recipes`, `/recipes/{id}`, `/categories/options` | mesmas rotas em `/api/v1/recipes` |

A lista final de leituras é conferida contra as chamadas das telas de produção no início da spec. Leitura que o aparelho não usa não entra (decisão 51).

`GET /operators` → 200 `[{ id, name }]`: cozinheiros ativos da empresa com PIN cadastrado (decisão 22), na ordem LIFO do aparelho.

Erros: `401 DEVICE_NOT_PAIRED`, `401 DEVICE_REVOKED` (spec 01).

## 5. Schemas

- `TenantContext` (`Protocol`): `company_id: UUID`, `role: CompanyRole`. `SecurityContext` o satisfaz sem mudança.
- `DeviceReadContext` (dataclass congelada): `company_id`, `role = CompanyRole.COOK`, `device_id`.
- `OperatorOut { id, name }`.

## 6. Especificação técnica

**Rotas de leitura:** cada rota do aparelho valida a query com o mesmo schema da rota do app, chama a função do `public.py` do módulo com o `DeviceReadContext` e devolve a mesma resposta. Leituras não gravam nada, nem auditoria, nem `last_seen_at` além da regra de 5 minutos da spec 01.

**Ordem LIFO (decisão 44):**
- `operator_selections`: `device_id`, `operator_id`, `company_id`, `selected_at`, chave única `(device_id, operator_id)`.
- `GET /operators` ordena por `selected_at DESC NULLS LAST`, depois `name ASC`.
- A gravação da seleção é feita pelas specs 04 e 05, na mesma transação da ação, com upsert em `selected_at`. Não há rota de seleção avulsa: escolher um nome sem gravar não muda a ordem.
- A tela não reordena com o diálogo aberto (Production 19).

**Isolamento:** `company_id` vem do registro do dispositivo. Nenhuma rota aceita empresa, `device_id` ou papel no corpo ou na query.

## 7. Decisões desta spec

1. Rotas próprias de leitura, que espelham as do app (motivo: decisão 51; as rotas do app não mudam de autenticação).
2. `TenantContext` como `Protocol` no `core` (motivo: decisão 29; o `auth` não muda, e o aparelho lê sem usuário).
3. A seleção LIFO é gravada pela ação, não por rota avulsa (motivo: a ordem reflete quem de fato gravou, e uma rota avulsa seria escrita sem autor).

## 8. Ajustes em outras specs

- Spec 04 grava a seleção LIFO nas gravações declaradas, e a spec 05 nas ações protegidas.
- Spec 08 consome estas leituras.

## 9. Critérios de aceite

- [x] Leitura de OPs, lotes, separação, insumos e fichas funciona com o cookie do dispositivo e sem sessão.
- [x] A resposta de cada rota do aparelho é igual à da rota do app para um `cook` da mesma empresa.
- [x] As rotas do app continuam recusando o cookie do dispositivo e funcionando com o JWT.
- [x] `GET /operators` lista só cozinheiros ativos com PIN, o último selecionado primeiro e os nunca selecionados em ordem alfabética.
- [x] Dispositivo revogado recebe `DEVICE_REVOKED` em todas as leituras.
- [x] Nenhuma regra de leitura de `production`, `inventory` ou `recipes` mudou: a suíte atual desses módulos passa sem alteração de teste.

## 10. Casos de teste

Arquivo `backend/tests/modules/operational/test_operational_device_read.py`:

1. Lista e detalhe de OP com cookie do dispositivo devolvem o mesmo corpo que com o JWT de um `cook`.
2. Lotes, separação e fichas respondem pelo aparelho.
3. Prévia de abertura responde e não grava nada.
4. Rota do app (`/api/v1/production/orders`) só com o cookie do dispositivo retorna 401.
5. Valores que o `cook` não vê também não aparecem pelo aparelho.
6. `GET /operators` exclui admin, estoquista, cozinheiro inativo e cozinheiro sem PIN.
7. `GET /operators` ordena por `selected_at` decrescente e depois por nome.
8. A ordem é por dispositivo: a seleção em um aparelho não muda a ordem do outro.
9. Dispositivo revogado recebe `DEVICE_REVOKED` nas leituras.
10. Dispositivo de outra empresa não vê OPs, lotes nem cozinheiros da empresa.
