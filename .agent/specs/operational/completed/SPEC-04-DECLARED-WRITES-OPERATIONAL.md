# Operational 04 — Gravações declaradas: abertura, separação, devolução e reimpressão no dispositivo

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-13) |
| Camada       | Backend (FastAPI) |
| Dependências | Operational 03; Inventory 22; Production 17 |
| Bloqueia     | Operational 05, Production 19 |
| Referência   | [acordo](../../../docs/operational/ACORDO.md) decisões 13, 15, 28, 30, 42, 44, 46, 47, 50, 51, 52; F9 |

> **Revisão 1 (2026-11-13):** a antiga spec 04 ("Responsável da OP: campos de autoria e histórico") saiu.
> - **Saiu:** a tabela de histórico, `responsible_user_id` e o backfill. A revisão 1 do acordo trocou esse modelo por um campo "Responsável" derivado de `created_by` e `closed_by` (decisão 48), entregue na spec 05.
> - **O que esta spec faz agora:** as gravações sem PIN do aparelho, que precisam de um cozinheiro declarado (decisão 50), a dependência de ação, o `device_id` vindo da antiga spec 03 e a coluna `opened_device_id`.

> **Revisão 2 (2026-11-13):** as mudanças em outros módulos saíram desta spec para specs dos próprios módulos, na ordem do [roteiro](../ROTEIRO-IMPLEMENTACAO.md) (skill `spec` §2.4). O `device_id` no livro-razão vai para a Transactions 15; os parâmetros e as colunas de dispositivo, para Inventory 22 e Production 17.

> **Revisão 3 (2026-11-13):** implementação, com decisão do usuário.
> - **Rastro do aparelho no evento** (decisão do usuário, 2026-11-13): abertura, separação, devolução e reimpressão não gravam linha no livro-razão nem na auditoria, e as tabelas delas não têm coluna de dispositivo. Cada gravação declarada grava o evento `declared_action` em `operational_device_events` (cozinheiro declarado, aparelho e `details` com a ação e os ids do pedido: fichas, lote, insumo, porções). A abertura também grava `opened_device_id` na OP. Os critérios "`device_id` nas movimentações de reserva" e "nas movimentações e na auditoria" da separação, devolução e reimpressão passam a ser atendidos por esse evento; os casos 2, 3 e 5 conferem o evento.
> - **Contexto da ação em serviço, não em dependência:** o `operator_id` vem no corpo, que só a rota lê. `services/actions.py` tem `declared(...)`, que confere o cozinheiro (`get_valid_operator`), grava a seleção LIFO e o evento e devolve `DeviceActionContext` (`SecurityContext` do cozinheiro + `device_id`).
> - **Mesma transação:** a seleção e o evento são gravados antes da função de negócio, na mesma sessão; a função de negócio faz o commit. Se ela recusa, a requisição termina sem commit e a sessão é desfeita ao fechar. O caso 9 roda com sessões reais para provar isso (com um commit antecipado, o teste falha).
> - **Corpos:** subclasses dos schemas do app com `operator_id` (`DeclaredOrderSelectionRequest`, `DeclaredSeparateRequest`, `DeclaredReturnRequest`, `DeclaredLabelPrintRequest`), que herdam validações e `extra="forbid"`.
> - `verify_origin` vale para o router inteiro das gravações declaradas.
> - Fora da lista: `services/actions.py` (no lugar de `get_declared_action_context` em `dependencies.py`), tipos de evento `declared_action` e `protected_action` em `database/model.py`.

## 1. Objetivo

Permitir que o aparelho abra OPs, separe, devolva e reimprima etiquetas sem PIN. Toda gravação tem como autor um cozinheiro declarado (`created_by`) e guarda o aparelho em `device_id`. As regras de negócio dessas operações não mudam.

## 2. Escopo

**Dentro do escopo**
- Dependência de ação declarada: dispositivo ativo + `operator_id` válido, montando um `SecurityContext` do cozinheiro.
- Repasse do `device_id` às funções de gravação exportadas por Inventory 22 e Production 17 (decisão 30).
- Rotas do aparelho para abertura, separação, devolução e reimpressão.
- Gravação da seleção LIFO (spec 03) na mesma transação.

**Fora do escopo**
- Ações com PIN: Operational 05.
- Telas: Production 19.
- Rotas do app: continuam iguais, com `device_id` vazio (decisão 52).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/operational/dependencies.py` | alterar | `get_declared_action_context` |
| `backend/src/modules/operational/routers/declared.py` | criar | Rotas de gravação declarada |
| `backend/src/modules/operational/schemas.py` | alterar | Corpos com `operator_id` |
| `backend/src/modules/operational/services/operators.py` | alterar | `record_selection` (upsert em `operator_selections`) |
| `backend/src/main.py` | alterar | Registrar o router |
| `backend/tests/modules/operational/test_operational_declared_writes.py` | criar | Testes desta spec |

O `device_id` no livro-razão e na auditoria vem da Transactions 15. Os parâmetros `device_id` e a coluna `opened_device_id` vêm de Inventory 22 e Production 17. Esta spec não altera arquivo de outro módulo.

## 4. Contrato da API

Todas as rotas usam o cookie do dispositivo e `verify_origin`. O corpo é o mesmo da rota do app, mais `operator_id`.

| Método | Rota do aparelho | Corpo | Equivalente no app |
|--------|------------------|-------|--------------------|
| POST | `/api/v1/operational/production/orders` | `OrderSelectionRequest` + `operator_id` | `POST /api/v1/production/orders` |
| POST | `/api/v1/operational/inventory/separations` | `SeparateRequest` + `operator_id` | `POST /api/v1/inventory/separations` |
| POST | `/api/v1/operational/inventory/separations/returns` | `ReturnRequest` + `operator_id` | `POST /api/v1/inventory/separations/returns` |
| POST | `/api/v1/operational/inventory/lots/{id}/label-prints` | `LabelPrintRequest` + `operator_id` | `POST /api/v1/inventory/lots/{id}/label-prints` |

Resposta: a mesma da rota do app. Erros novos: `403 OPERATOR_NOT_ALLOWED`, `403 PIN_NOT_SET` (spec 02), `401 DEVICE_NOT_PAIRED` e `401 DEVICE_REVOKED` (spec 01). O bloqueio de PIN do cozinheiro ou do dispositivo **não** impede gravação declarada (decisão 25).

## 5. Schemas

- `DeclaredOperator { operator_id: UUID }`, combinado com o corpo de cada rota (`extra="forbid"` continua valendo).
- `DeclaredActionContext` (interno): `security: SecurityContext` do cozinheiro, `device_id`.

## 6. Especificação técnica

**`get_declared_action_context`:**
1. `get_operational_device` (spec 01).
2. `get_valid_operator(session, device.company_id, operator_id)` (spec 02) na sessão da rota, na mesma transação da gravação: cozinheiro ativo, papel `cook`, empresa ativa, PIN cadastrado.
3. Monta `SecurityContext(user_id=operator.user_id, company_id, role=cook, name=operator.name)`. O `SecurityContext` do `auth` não muda: só é instanciado com dados do banco em vez do JWT.

**Gravação:** a rota chama a função do `public.py` com o `SecurityContext` do declarado e `device_id=device.device_id`. `created_by`, `created_by_name`, `actor_name` e `printed_by_name` recebem o declarado. `stock_movements.device_id` e `inventory_audit_logs.device_id` recebem o id do aparelho como texto. Na abertura, `production_orders.opened_device_id` recebe o aparelho.

**Separação (decisões 42 e 46):** o método atual não muda. Cada leitura de QR é uma chamada que grava na hora, e o desfazer é a devolução. O `operator_id` vem do declarado escolhido no diálogo e se repete em todas as leituras do mesmo diálogo (decisão 50).

**LIFO:** `record_selection(device_id, operator_id)` faz upsert em `operator_selections.selected_at` na mesma transação. Se a gravação falha, a ordem não muda.

**Rotas do app:** chamam as mesmas funções sem `device_id`. O comportamento e os testes atuais não mudam.

## 7. Decisões desta spec

1. Parâmetro `device_id` explícito, opcional e com padrão `None` (motivo: o app não muda, e o caminho do valor fica visível no código e nos testes; uma `ContextVar` esconderia a origem).
2. Bloqueio de PIN não impede gravação declarada (motivo: decisão 25; o bloqueio protege as ações com PIN, e a cozinha continua separando).
3. Declarado precisa ter PIN cadastrado (motivo: decisão 22; quem não tem PIN não aparece na seleção, e a API não aceita o que a tela não oferece).

## 8. Ajustes em outras specs

- Revoga a decisão 15 do `transactions` (Lote 2C), pelo acordo (decisão 30).
- Spec 05 reaproveita a dependência e o `device_id` nas ações com PIN.

## 9. Critérios de aceite

- [x] Abertura pelo aparelho grava `created_by` com o declarado, `opened_device_id` e `device_id` nas movimentações de reserva.
- [x] Separação, devolução e reimpressão pelo aparelho gravam o declarado como autor e o `device_id` nas movimentações e na auditoria.
- [x] Declarado inativo, sem papel `cook`, de outra empresa ou sem PIN é recusado sem gravar.
- [x] Cozinheiro ou aparelho bloqueado por PIN continua conseguindo gravar sem PIN.
- [x] A seleção LIFO é atualizada pela gravação com sucesso e não muda quando a gravação falha.
- [x] As rotas do app gravam como antes, com `device_id` vazio, e a suíte atual de `production` e `inventory` passa sem mudança de teste.

## 10. Casos de teste

Arquivo `backend/tests/modules/operational/test_operational_declared_writes.py`:

1. Abrir OP pelo aparelho grava `created_by` = declarado, `created_by_name` e `opened_device_id`.
2. Reservas da abertura têm `device_id` do aparelho.
3. Separar por QR pelo aparelho grava a movimentação com o declarado e o `device_id`.
4. Duas leituras seguidas com o mesmo `operator_id` gravam o mesmo autor.
5. Devolver pelo aparelho grava o declarado e o `device_id`.
6. Reimprimir etiqueta pelo aparelho grava `printed_by_name` do declarado.
7. Declarado estoquista, inativo, sem PIN ou de outra empresa é recusado e nada é gravado.
8. Cozinheiro bloqueado por PIN consegue separar.
9. Seleção LIFO atualizada só quando a gravação tem sucesso.
10. A mesma gravação pela rota do app deixa `device_id` vazio.
11. Corpo com `company_id` ou `device_id` é recusado (`extra="forbid"`).
12. Dispositivo revogado recebe `DEVICE_REVOKED` e nada é gravado.
