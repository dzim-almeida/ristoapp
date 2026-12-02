# Inventory 28 — Notificações de estoque e de validade

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Backend (FastAPI) |
| Dependências | Settings 03 (`settings.public.notify`, `core/notifications.py`), Inventory 27 (`InventoryThresholds`) |
| Bloqueia     | Settings 06 (telas de notificação com dados reais) |
| Referência   | [acordo do `settings`](../../../docs/settings/ACORDO.md) decisões 23, 38 e 39; Transactions 01 (`ledger.append`, único ponto de escrita do livro-razão) |

> **Aprovação (2026-12-01):** escrita e aprovada na série de Configurações com as recomendações do agente (instrução do usuário: parar só em decisão importante).

> **Revisão 1 (2026-12-02) — implementação:** (1) **Cache dos limites (§6.3):** fica em `load_thresholds_cached`, amarrado à transação atual da sessão, e só o caminho de gravação o usa (`ledger.append` e o lançamento da venda, `_plan` com `lock=True`); o `load_thresholds` das leituras continua sem cache. Em `session.info` puro, nos testes (uma transação para todas as requisições), as leituras do Inventory 27 veriam limites velhos e a contagem de consultas do `sales` (caso 36 da Sales) mudava; aprendizado em `_shared`. (2) O arquivo de teste é `test_stock_notifications.py`: `test_notifications.py` já existe em `tests/modules/settings/` (nome único na pasta `tests/`). (3) O caso 8 grava pela `ledger.append` com `device_id` (o caminho das gravações do aparelho), sem montar o pareamento e o PIN. (4) O rótulo do litro nos textos é "L", o do `unit_label` das telas. (5) Fora da lista: `tests/test_architecture.py` com `lots_notification_source` no `INVENTORY_PUBLIC_API`; `services/sales_ledger.py` usa o cache no lançamento. (6) Sem migração nesta spec.

---

## 1. Objetivo

Gerar os eventos de notificação que dependem do estoque:
- **na gravação:** quando uma movimentação faz o saldo de um insumo **cruzar para baixo** o mínimo ou o nível crítico, emite `stock_low` ou `stock_critical`;
- **com o passar do tempo:** registra no `core` uma fonte de varredura que, quando o `settings` pede, lista os lotes com saldo que estão em "vence em breve" (`lot_expiring`) ou vencidos (`lot_expired`).

## 2. Escopo

**Dentro do escopo**
- `ledger.append` detecta o cruzamento e chama `settings.public.notify` na mesma transação.
- `InventoryLotsNotificationSource` (implementa o `NotificationSource`) e o registro dela no `main.py`.
- Textos das notificações (PT-BR, sem valores em R$).
- Cache dos limites por sessão (`load_thresholds`), para várias linhas de uma mesma gravação.

**Fora do escopo**
- Alerta de reposição (saldo voltando ao normal) e de excesso: não estão no MVP (RN-CFG-21–28).
- Agendador externo (decisão 23).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/services/ledger.py` | alterar | §6.1 |
| `backend/src/modules/inventory/thresholds.py` | alterar | Cache em `session.info` (§6.3) |
| `backend/src/modules/inventory/notifications.py` | criar | `stock_events`, `InventoryLotsNotificationSource`, textos |
| `backend/src/modules/inventory/database/repository.py` | alterar | `get_item_for_notice(session, company_id, item_id)` (nome, unidade, mínimo, máximo); `lots_to_notify(session, company_id, now, expiring_soon, limit)` |
| `backend/src/modules/inventory/public.py` | alterar | Exporta `lots_notification_source` |
| `backend/src/main.py` | alterar | `register_notification_source(inventory_public.lots_notification_source)` |
| `backend/src/modules/inventory/README.md` | alterar | Linha de `notifications.py` |
| `backend/tests/modules/inventory/test_notifications.py` | criar | Casos 1–14 |

## 4. Contrato da API

Sem rota nova. As notificações aparecem pelas rotas da Settings 03.

### 4.1. Textos

| Tipo | `title` | `detail` | `entity` | `due_at` |
|------|---------|----------|----------|----------|
| `stock_low` | "Estoque abaixo do mínimo: {insumo}" | "Saldo de {saldo} · Mínimo de {mínimo}" | item | `null` |
| `stock_critical` (crítico) | "Estoque crítico: {insumo}" | "Saldo de {saldo} · Mínimo de {mínimo}" | item | `null` |
| `stock_critical` (zerado) | "Sem estoque: {insumo}" | "Mínimo de {mínimo}" | item | `null` |
| `lot_expiring` | "Lote de {insumo} vence em breve" | "Lote {código} · {saldo do lote}" | lot | `expires_at` |
| `lot_expired` | "Lote de {insumo} vencido" | "Lote {código} · {saldo do lote}" | lot | `expires_at` |

- Quantidades na unidade de exibição do insumo, com vírgula decimal (ex.: "0,8 kg"), pelo mesmo conversor das telas do estoque (`to_display`), sem zeros sobrando.
- Nunca custo, valor ou preço (RN-CFG-21–28).
- `title` com até 200 caracteres: nome de insumo muito longo é cortado com "…".

## 5. Schemas

Usa `NotificationEvent` e `NotificationKind` do `core/notifications.py` (Settings 03). Sem schema novo.

## 6. Especificação técnica

### 6.1. Cruzamento na gravação (`ledger.append`)

Depois de calcular o `balance_after`:
1. Só para saída (`movement.quantity < 0`).
2. Carrega o insumo (`get_item_for_notice`) e os limites (`load_thresholds`, com cache por sessão).
3. `before = stock_level(balance, ...)` e `after = stock_level(balance_after, ...)`.
4. Eventos:
   - `after` em `{CRITICAL, OUT_OF_STOCK}` e `before` fora desse grupo → `stock_critical`;
   - senão, `after == LOW` e `before` em `{IDEAL, EXCESS}` → `stock_low`.
5. Com evento, `await settings_public.notify(session, ctx.company_id, [event])`, sem `commit`. A transação da movimentação decide: se ela falhar, a notificação também não existe.

A detecção depende só do saldo antes e depois desta linha, então vale para entrada manual, saída, perda, ajuste, venda, produção e as gravações do aparelho, todas passando pelo `append` (Transactions 01). Estorno que aumenta o saldo não gera aviso.

### 6.2. Varredura de lotes

```python
class InventoryLotsNotificationSource:
    async def sweep(self, session, company_id, now) -> list[NotificationEvent]:
        thresholds = await load_thresholds(session, company_id)
        rows = await repository.lots_to_notify(
            session, company_id=company_id, now=now, expiring_soon=thresholds.expiring_soon, limit=500
        )
        return [lot_event(row, now) for row in rows]


lots_notification_source = InventoryLotsNotificationSource()
```

- `lots_to_notify`: lotes da empresa com saldo maior que zero e `expires_at < now + expiring_soon`, com o insumo, ordenados por `expires_at`, limitados a 500 por varredura. A entrega ignora os já avisados (índice único da Settings 03).
- `lot_event`: `lot_expired` se `expires_at <= now`, senão `lot_expiring`.
- Um lote que já recebeu `lot_expiring` recebe também `lot_expired` quando vencer: são tipos diferentes.

### 6.3. Cache dos limites

`load_thresholds` guarda o resultado em `session.info["inventory_thresholds"][company_id]`. Uma venda com 30 linhas lê os parâmetros uma vez. A sessão vive só durante a requisição (`get_db`), então não há valor velho entre requisições.

## 7. Decisões desta spec

- **D1. Alerta só no cruzamento para baixo.** Avisa quando a situação piora, e não a cada movimentação abaixo do mínimo.
- **D2. Zerado conta como crítico** (`stock_critical`), com o texto "Sem estoque".
- **D3. Notificação na mesma transação da movimentação.** Nunca existe aviso de algo que não aconteceu.
- **D4. Até 500 lotes por varredura.** Protege a requisição da Central; o restante entra nas próximas varreduras.

## 8. Ajustes em outras specs

- **Transactions 01 (concluída):** nota de revisão. O `append` também emite as notificações de estoque.

## 9. Critérios de aceite

- [ ] Saídas que cruzam o mínimo e o crítico geram uma notificação para cada admin e estoquista; o cozinheiro não recebe.
- [ ] Movimentação que não cruza (já estava abaixo, ou entrada) não gera notificação.
- [ ] A varredura gera `lot_expiring` e `lot_expired` uma vez por lote e por usuário.
- [ ] Nenhum texto traz valor em R$.
- [ ] Falha na movimentação desfaz a notificação.
- [ ] Suíte completa do backend passando (`TEST_DB=local uv run pytest`).

## 10. Casos de teste

**`tests/modules/inventory/test_notifications.py`**
1. Saída leva o saldo de 12 para 8 (mínimo 10, crítico 50%): uma `stock_low` por admin e estoquista, com o texto do §4.1.
2. Saída de 8 para 4: `stock_critical` ("Estoque crítico").
3. Saída de 12 direto para 3: só `stock_critical`, sem `stock_low`.
4. Saída que zera: `stock_critical` com "Sem estoque".
5. Saída de 8 para 7 (já abaixo do mínimo): nada.
6. Entrada e estorno que aumentam o saldo: nada.
7. Venda com várias linhas: notifica só os insumos que cruzaram e lê os parâmetros uma vez.
8. Movimentação do aparelho operacional que cruza o mínimo: notifica igual.
9. Movimentação que falha depois do `append` (rollback): nenhuma notificação fica gravada.
10. Empresa com crítico em 30%: o cruzamento usa 30%.
11. Varredura: lote com validade em 10 h (prazo de 24 h) → `lot_expiring` com `due_at`; lote vencido com saldo → `lot_expired`; lote zerado ou com validade em 3 dias → nada.
12. Duas varreduras seguidas (com o controle de 15 min forçado): sem duplicar.
13. Texto do lote com o código e o saldo na unidade de exibição, sem valores em R$.
14. A fonte está registrada pelo `main.py` (`notification_sources()` contém `lots_notification_source` no app de teste).
