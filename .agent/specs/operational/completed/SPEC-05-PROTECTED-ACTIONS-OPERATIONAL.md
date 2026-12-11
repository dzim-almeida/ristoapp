# Operational 05 — Ações protegidas: concluir, cancelar, descartar lote e perda de vencidos

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-13) |
| Camada       | Backend (FastAPI) |
| Dependências | Operational 04 |
| Bloqueia     | Production 19 |
| Referência   | [acordo](../../../docs/operational/ACORDO.md) decisões 10, 14, 15, 23, 31, 32, 40, 43, 47, 48, 52, 53; F10 |

> **Revisão 5 (2026-12-07) — Operational 12:** perda pelo lote com PIN (`POST /inventory/lots/{lot_id}/losses`); toda gravação no livro do aparelho exige PIN (decisão 161 da contagem), fixado por um teste de contrato.

> **Revisão 4 (2026-12-01) — série da contagem e da etiqueta:** a [Production 20](../../production/completed/SPEC-20-ORDERS-WITHOUT-STOCK-PRODUCTION.md) troca as categorias do cancelamento com perda pelas cinco causas da 105, e a perda não grava no livro.

> **Revisão 1 (2026-11-13):** alinhada à revisão 1 do acordo.
> - **Rotas:** as ações ficam em rotas próprias em `/api/v1/operational` (decisão 51). As rotas do app não mudam e continuam aceitando a sessão de usuário (decisão 52). A versão anterior recusava o app com `401`, o que quebraria o app web.
> - **PIN:** é verificado em sessão própria antes da trava (decisão 14).
> - **Perda de vencidos:** é por lote, com `lot_id` (decisão 53).
> - **"Registrar perda":** é o cancelamento com `kind = loss` (F10).
> - **Responsável:** sai o histórico de responsáveis. Entram `closed_device_id` e o campo derivado `responsible_name` (decisão 48).

> **Revisão 2 (2026-11-13):** as mudanças em outros módulos saíram desta spec para specs dos próprios módulos, na ordem do [roteiro](../ROTEIRO-IMPLEMENTACAO.md) (skill `spec` §2.4). `closed_device_id`, o repasse do `device_id` e o `responsible_name` vão para a Production 17 e a Inventory 22.

> **Revisão 3 (2026-11-13):** implementação.
> - **Corpo separado:** as rotas leem o corpo como objeto, tiram `operator_id` e `pin` (validados por `ProtectedOperator`) e validam o resto com o schema do app, que mantém o `extra="forbid"`. Assim o cancelamento usa a mesma união discriminada do app, sem alterar o `production`, e os erros saem pelo nome do campo, sem o rótulo `unused`/`loss` (como a rota do app). O descarte aceita só `operator_id` e `pin`.
> - **Ordem:** cookie do aparelho, PIN na sessão própria (`verify_operator_pin`), cozinheiro conferido de novo na sessão da rota, seleção LIFO e evento `protected_action` (`action` e `order_id`/`lot_id`; no cancelamento também `kind`) e, por fim, a função de negócio com `device_id`, que faz o commit. Se ela recusa, só o contador de PIN fica gravado.
> - O cookie do aparelho é resolvido antes do corpo, para um aparelho não pareado receber `401` e não `422`.
> - O teste do cozinheiro desativado entre o PIN e a gravação foi provado: sem a segunda checagem, a conclusão passa.
> - Fora da lista: `services/actions.py` (`protected`, criado na spec 04), `schemas.py` (`ProtectedOperator`).

## 1. Objetivo

Exigir cozinheiro e PIN nas ações do aparelho que alteram estoque de forma irreversível: concluir OP, cancelar OP (insumos não usados e perda), descartar lote e registrar perda de vencidos. Quem confirma com PIN é o autor, e na OP é o responsável final.

## 2. Escopo

**Dentro do escopo**
- Dependência de ação protegida: dispositivo + `operator_id` + `pin`.
- Rotas do aparelho para as quatro ações.
- Repasse do `device_id` às ações exportadas por Inventory 22 e Production 17, que gravam `closed_device_id` e o `device_id` dos lançamentos.
- Evento `protected_action` em `operational_device_events`.
- Gravação da seleção LIFO.

**Fora do escopo**
- Gravações declaradas: Operational 04.
- Telas: Production 19.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/operational/dependencies.py` | alterar | `get_protected_action_context` |
| `backend/src/modules/operational/routers/protected.py` | criar | Rotas das quatro ações |
| `backend/src/modules/operational/schemas.py` | alterar | Corpos com `operator_id` e `pin` |
| `backend/src/main.py` | alterar | Registrar o router |
| `backend/tests/modules/operational/test_operational_protected_actions.py` | criar | Testes desta spec |

`closed_device_id`, o `device_id` dos lançamentos e o `responsible_name` vêm da Production 17 e da Inventory 22. Esta spec não altera arquivo de outro módulo.

## 4. Contrato da API

Todas as rotas usam o cookie do dispositivo e `verify_origin`. O corpo é o mesmo da rota do app, mais `operator_id` e `pin`.

| Método | Rota do aparelho | Corpo | Equivalente no app |
|--------|------------------|-------|--------------------|
| POST | `/api/v1/operational/production/orders/{id}/completion` | `CompletionRequest` + `operator_id` + `pin` | `POST /api/v1/production/orders/{id}/completion` |
| POST | `/api/v1/operational/production/orders/{id}/cancellation` | `CancellationRequest` (`kind = unused` ou `loss`) + `operator_id` + `pin` | `POST /api/v1/production/orders/{id}/cancellation` |
| POST | `/api/v1/operational/inventory/lots/{id}/discard` | `operator_id` + `pin` | `POST /api/v1/inventory/lots/{id}/discard` |
| POST | `/api/v1/operational/inventory/separations/expired-losses` | `ExpiredLossRequest` (`lot_id`) + `operator_id` + `pin` | `POST /api/v1/inventory/separations/expired-losses` |

Resposta: a mesma da rota do app; as de OP ganham `responsible_name`. Erros novos (spec 02): `403 INVALID_PIN` com `remaining_attempts`, `423 OPERATOR_BLOCKED` e `423 DEVICE_BLOCKED` com `locked_until`, `403 OPERATOR_NOT_ALLOWED`, `403 PIN_NOT_SET`. Os erros de estado atuais (OP não pendente, lote sem saldo) continuam iguais.

O "responsável final" é o próprio `operator_id` que confirma com PIN (decisão 47). A tela pré-seleciona quem abriu, e trocar de nome é escolher outro `operator_id`. Não existe campo `responsible_user_id` separado.

## 5. Schemas

- `ProtectedOperator { operator_id: UUID, pin: str (exatamente 4 dígitos) }`, combinado com o corpo de cada rota.
- `responsible_name` em `OrderOut` e `OrderListOut` é definido na Production 17 (decisão 48).

## 6. Especificação técnica

**Fluxo de toda ação protegida:**
1. `get_operational_device` (spec 01).
2. `verify_operator_pin(device, operator_id, pin, counter_session)` (spec 02), **antes** de qualquer trava. Erro de PIN ou bloqueio para aqui, com o contador já gravado.
3. Na sessão da rota: `get_valid_operator` de novo (decisão 14) e montagem do `SecurityContext` do cozinheiro.
4. Chamada da função de negócio existente com `device_id`. Conclusão e cancelamento continuam com `_lock_pending` (decisão 32).
5. Na OP: `closed_by` e `closed_by_name` recebem o cozinheiro (já é assim com o contexto dele) e `closed_device_id` recebe o aparelho. Nos lançamentos e na auditoria: `device_id`.
6. `record_selection` (LIFO) e evento `protected_action` (`operator_id`, `device_id`, `details: { action, order_id | lot_id }`).
7. Commit. Se a ação falha, nada é gravado além do contador de PIN.

**Erro de estado depois do PIN certo:** a OP já encerrada em outro aparelho devolve o erro atual, e o acerto do PIN já zerou o contador. Isso não conta como erro de PIN.

**`responsible_name`:** vem da Production 17 e aparece no app pela Production 18. As OPs do app ficam com `closed_by` = quem encerrou logado, como hoje.

## 7. Decisões desta spec

1. PIN verificado antes da trava da OP ou do lote (motivo: o hash Argon2 é lento e não pode segurar o `FOR UPDATE`).
2. Validade do cozinheiro conferida de novo na transação da gravação (motivo: decisão 14; uma desativação entre a verificação e a escrita não passa).
3. Sem `responsible_user_id`: o responsável final é quem confirma (motivo: decisões 47 e 48; o dado já está em `closed_by`).
4. Rotas do app intactas (motivo: decisão 52).

## 8. Ajustes em outras specs

- Production 19 consome estas rotas. O `responsible_name` vem da Production 17 e aparece no app pela Production 18.

## 9. Critérios de aceite

- [x] Concluir pelo aparelho com PIN certo grava `closed_by`, `closed_device_id`, `device_id` nos lançamentos e o evento `protected_action`.
- [x] PIN errado, cozinheiro bloqueado ou dispositivo bloqueado não gravam nada além do contador.
- [x] Os dois tipos de cancelamento pedem PIN; o de perda lança a perda com `device_id`.
- [x] Descarte de lote e perda de vencidos (um lote) pedem PIN e gravam o autor e o `device_id`.
- [x] Cozinheiro desativado entre a verificação e a gravação é recusado.
- [x] OP encerrada em outro aparelho devolve o erro de estado, sem contar erro de PIN.
- [x] `responsible_name` mostra quem encerrou nas OPs encerradas e quem abriu nas pendentes.
- [x] As rotas do app continuam funcionando com sessão, sem PIN, e a suíte atual passa sem mudança de teste.
- [x] Cálculo de custo, rendimento e saldo não muda.

## 10. Casos de teste

Arquivo `backend/tests/modules/operational/test_operational_protected_actions.py`:

1. Concluir com PIN certo grava `closed_by`, `closed_device_id` e `device_id` nos lançamentos.
2. Concluir com PIN errado não altera a OP e incrementa o contador.
3. Concluir com cozinheiro bloqueado devolve `OPERATOR_BLOCKED` sem gravar.
4. Concluir como outro cozinheiro (não quem abriu) grava esse cozinheiro em `closed_by`; `responsible_name` passa a ser ele.
5. Cancelar por insumos não usados com PIN certo libera as reservas.
6. Cancelar por perda com PIN certo lança a perda com `device_id`.
7. Corpo sem `pin` devolve 422 sem gravar.
8. Descarte com PIN certo grava o autor e o `device_id`.
9. Perda de vencidos com PIN certo grava a perda do lote informado.
10. OP já concluída devolve o erro de estado e não conta erro de PIN.
11. Concluir pela rota do app com sessão continua funcionando sem PIN.
12. Evento `protected_action` gravado com ação e alvo, sem o PIN.
13. Dispositivo de outra empresa não age sobre OP ou lote da empresa (404).

