# Operational 04 — Responsável da OP: campos de autoria e histórico

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI, alteração no módulo `production`) |
| Dependências | Operational 03 |
| Bloqueia     | Operational 05, 08 |
| Referência   | [acordo](../../docs/operational/ACORDO.md) decisões 13, 15, 40, 47, 48, 49; decisão 33 substituída; decisão 5 do acordo de `production` |

## 1. Objetivo

Separar, na OP, quem foi declarado responsável na abertura, quem encerrou com PIN e quem é o responsável atual, e guardar todo o histórico de trocas em tabela própria, sem sobrescrever nada.

## 2. Escopo

**Dentro do escopo**
- Colunas novas em `production_orders`: `responsible_user_id`, `responsible_name`, `opened_device_id`, `closed_device_id`.
- Tabela `production_order_responsible_events` (append-only).
- Abertura passa a gravar o responsável provisório como declarado.
- Encerramento passa a gravar o responsável final autenticado, com troca registrada.
- Backfill das OPs existentes.

**Fora do escopo**
- Rotas que recebem PIN: Operational 05.
- Telas: Operational 08.
- Mudança de cálculo de custo, rendimento ou estoque (não muda).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/production/database/model.py` | alterar | Colunas novas em `ProductionOrder`; nova model `ProductionOrderResponsibleEvent` |
| `backend/src/modules/production/services/opening.py` | alterar | Recebe `responsible_user_id` (declarado), valida cozinheiro ativo, grava `created_by` e `responsible_*` |
| `backend/src/modules/production/services/closing.py` | alterar | `_close` grava `closed_by`, `closed_by_name`, `responsible_*` e evento de troca |
| `backend/src/modules/production/services/reading.py` | alterar | Expõe `responsible_name`, `closed_by_name`, histórico na leitura de detalhe |
| `backend/src/modules/production/schemas/orders.py` | alterar | Campos de resposta novos e `ResponsibleEventOut` |
| `backend/src/modules/production/routers/orders.py` | alterar | Corpo de abertura recebe `responsible_user_id` |
| `backend/src/modules/production/public.py` | alterar | Exporta `ResponsibleEventOut` se outro módulo precisar |
| `backend/alembic/versions/*_production_responsible.py` | criar | Colunas, tabela e backfill |
| `backend/tests/production/test_responsible.py` | criar | Testes desta spec |

## 4. Contrato da API

**Abertura:** `POST /api/production/orders` (contrato atual) passa a aceitar, no corpo, `responsible_user_id: UUID` quando a ação vem de dispositivo. Sessão de admin ou estoquista continua funcionando, e o responsável é o próprio usuário logado por padrão.

- `422` se `responsible_user_id` não é cozinheiro ativo da empresa.
- `404` se o usuário não pertence à empresa.

**Detalhe da OP:** `GET /api/production/orders/{id}` ganha:

```json
{
  "opened_by_name": "Marcos Silva",
  "responsible_name": "Bruno Costa",
  "closed_by_name": "Bruno Costa",
  "responsible_events": [
    { "event": "opened", "to_name": "Marcos Silva", "by_name": null, "at": "..." },
    { "event": "responsible_changed", "from_name": "Marcos Silva", "to_name": "Bruno Costa", "by_name": "Bruno Costa", "at": "..." },
    { "event": "closed", "to_name": "Bruno Costa", "by_name": "Bruno Costa", "at": "..." }
  ]
}
```

- `opened_by_name` é o nome declarado (não autenticado). A UI deve marcá-lo como declarado, conforme o design.

## 5. Schemas

- `ResponsibleEventOut { event: "opened" | "responsible_changed" | "closed", from_name: str | null, to_name: str, by_name: str | null, at: datetime }`
- `OrderOut` ganha `opened_by_name`, `responsible_name`, `closed_by_name` (já existe), `responsible_events`.

## 6. Especificação técnica

**Colunas:**
- `created_by` (existente, FK `users.id`): passa a significar **quem foi declarado responsável na abertura**. Mantém a obrigatoriedade.
- `created_by_name` (existente): snapshot desse nome.
- `responsible_user_id` (nova, FK `users.id`, nullable na migração e obrigatória após o backfill): responsável atual.
- `responsible_name` (nova): snapshot do responsável atual.
- `closed_by` e `closed_by_name` (existentes): quem confirmou o encerramento com PIN (autenticado).
- `opened_device_id` e `closed_device_id` (novas, nullable, FK `operational_devices.id`): decisão P5 do acordo.

**Abertura (`opening.py`):** o serviço valida que `responsible_user_id` é cozinheiro ativo da empresa e grava `created_by = responsible_user_id`, `responsible_user_id = responsible_user_id`, mais os nomes e um evento `opened` com `to_user_id` e `by_user_id = null`. `by_user_id = null` marca o dado como declarado.

**Encerramento (`closing.py` `_close`):** recebe `ctx` (contexto autenticado da spec 03), `responsible_user_id` escolhido na tela (pode ser igual ao atual). Se for diferente do atual, grava evento `responsible_changed` (`from`, `to`, `by = ctx.operator_id`). Em seguida grava `closed_by = ctx.operator_id`, `closed_by_name`, `responsible_user_id = responsible_user_id`, `responsible_name` e evento `closed`. O encerramento sempre cria um evento `closed` com `by` autenticado.

**Histórico (`production_order_responsible_events`):** `id`, `company_id`, `order_id`, `event`, `from_user_id` (nullable), `to_user_id`, `by_user_id` (nullable), `from_name`, `to_name`, `by_name`, `device_id` (nullable), `created_at`. Append-only: sem `UPDATE` nem `DELETE` no código, e os testes verificam.

**Backfill (migração):** para OPs existentes, `responsible_user_id = created_by`, `responsible_name = created_by_name`, e um evento `opened` com `by = null`. OPs concluídas ganham evento `closed` com `by = closed_by`, se existir.

**Isolamento:** todas as consultas filtram por `company_id`.

## 7. Decisões desta spec

1. `created_by` continua sendo a FK do declarado, em vez de criar outra coluna (motivo: preserva a FK obrigatória e os relatórios existentes; o significado muda e está documentado).
2. Histórico em tabela própria, append-only (motivo: decisão 47, nada é sobrescrito; trilha auditável).
3. `closed_by` continua o autenticado (motivo: já é a coluna de encerramento; decisão 48).
4. `device_id` na OP nas duas pontas (motivo: decisão P5 do acordo).

## 8. Ajustes em outras specs

- Decisão 33 do acordo: substituída pela decisão 48 (já registrado no acordo).
- Spec 05 usa `ctx` autenticado e `responsible_user_id` do corpo.

## 9. Critérios de aceite

- [ ] Abertura por dispositivo grava o responsável declarado com evento `opened` sem `by`.
- [ ] Abertura com cozinheiro de outra empresa, inativo ou sem papel `cook` é recusada.
- [ ] Encerramento sem troca grava `closed` com o autenticado e não grava troca.
- [ ] Encerramento com troca grava `responsible_changed` e `closed`, nessa ordem.
- [ ] Histórico não pode ser alterado nem apagado pela aplicação.
- [ ] Backfill preserva as OPs existentes, sem perda de dado.
- [ ] `alembic check` limpo; migração desce e sobe no banco local.
- [ ] Os campos de custo, rendimento e estoque não mudam de valor com a migração.

## 10. Casos de teste

Arquivo `backend/tests/production/test_responsible.py`:

1. Abertura com responsável declarado grava `created_by`, `responsible_user_id` e evento `opened` sem autor.
2. Abertura com cozinheiro inativo retorna 422.
3. Abertura com cozinheiro de outra empresa retorna 404.
4. Encerramento sem troca grava `closed` com o autenticado.
5. Encerramento com troca grava `responsible_changed` antes de `closed`.
6. Eventos não são atualizados nem removidos pelo repositório.
7. Detalhe da OP retorna `opened_by_name`, `responsible_name` e eventos ordenados por data.
8. Migração de backfill preenche `responsible_user_id` a partir de `created_by`.
9. OP encerrada não pode ser encerrada de novo (trava da OP pendente, `_lock_pending`).
10. Isolamento: detalhe de OP de outra empresa retorna 404.
