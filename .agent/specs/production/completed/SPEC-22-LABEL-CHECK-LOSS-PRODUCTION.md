# Production 22 — OP com check "etiqueta lida", sem leitura dentro dela, e cancelamento com perda no livro

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07) |
| Camada       | Backend (FastAPI) + migração |
| Dependências | Inventory 38 (leitura total), Inventory 39 (`post_order_loss`) |
| Bloqueia     | Operational 12, Production 23 |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 88, 90 a 92, 125, 127, 140, 156 a 159 (Revisão 7); [ADR-003](../../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.5, §2.6 (24) e §5.3; [planejamento do CMV](../../../docs/stock-count/archive/PLANEJAMENTO-CMV.md) §15.1 e §15.3; respostas do usuário de 2026-12-06: Q6A e Q10A (aplicadas), Q9A (aplicada) |

> **Revisão 1 (2026-12-07) — implementação:** (1) `read_quantity` do item da OP fica no contrato, sempre `null` (nada é lido dentro da OP), e `consumed_lots` vem das Saídas gravadas no livro (OP concluída antes da Production 20): a §4 só tira `label_uses` do detalhe, e o frontend ainda consome os dois campos até a Production 23. (2) `RefOut` do §5 é `{id, name}`, definido em `production/schemas/orders.py` (o do `stock_count` não pode ser importado). `labels_read_confirmed` e `loss_short` vão também na resposta da conclusão e do cancelamento. (3) `CreatedLot` perde `limited_by` e `origin_unlotted` (sempre vazios num lote novo); as colunas de `stock_lots` ficam para os lotes antigos. (4) Fora da lista do §3, só apoio: `tests/modules/inventory/test_label_lookup_api.py` e `test_label_use_reversal.py` (leitura antiga com referência pelo helper `read_in_order`, em `label_helpers.py`), `tests/modules/production/test_orders_create.py` (perfil estoquista no lugar do cozinheiro) e `test_orders_lot_concurrency.py` removido por inteiro (só provava a leitura na OP contra o fechamento; a corrida de duas conclusões é o caso 21). (5) Funções de `inventory/database/repository.py` ficaram sem chamador (`uses_of_references`, `lot_of_reference`, `unseen_expiry_alerts`) e as colunas `expiry_alert`, `corrects_use_id` e `alert_seen_*` de `stock_label_uses` seguem na tabela: limpeza para outra spec (fora do §3). (6) Migração `c8c1681ad041` (duas colunas nulas); `downgrade -1` verificado em 2026-12-07 no `ristoapp_dev` local (Postgres 16 da sessão na nuvem), com a autorização do usuário: `c8c1681ad041` → `c7e41a9b5d08`, as duas colunas saíram, `upgrade head` as devolveu e o `alembic check` ficou limpo. Banco sem linhas de OP; só a estrutura foi exercitada. (7) O arquivo dos casos 18 a 21 chama-se `test_production_cook_app_read_only.py`, porque `tests/modules/inventory/test_cook_app_read_only.py` já existe (basenames únicos na suíte). (8) Prova por mutação do caso 21: sem a trava da OP (`for_update=False`) ele falha com violação de unicidade do código do lote.

## 1. Objetivo

1. **Concluir a OP exige o check "etiqueta lida"** quando a ficha tem semi-preparado (157). É uma declaração: a conclusão não confere leitura nenhuma.
2. **A leitura sai de dentro da OP** (planejamento §15.3: "baixa do semi pela leitura do QR, feita em separado, fora da OP"). O semi usado é lido na leitura comum (Inventory 38).
3. **Validade do lote novo = a da ficha** (modo de conservação). A validade herdada das leituras é ignorada (156); o risco foi aceito.
4. **Cancelar com perda grava o bruto da ficha no livro até o saldo que existe** e avisa o que faltou (158).
5. **No app, o cozinheiro só consulta** (159): abrir, concluir e cancelar ficam com admin e estoquista; o cozinheiro faz isso no aparelho, com PIN (abrir com cozinheiro declarado, como hoje).

## 2. Escopo

**Dentro do escopo**
- `CompletionRequest.labels_read` e a coluna `labels_read_confirmed` na OP.
- Saem: `POST /production/orders/{id}/label-uses`, `read_label`, a leitura com `order_id` no lote do aparelho, o parâmetro `reference` de `use_label`, os alertas de validade (125, 140) e a lista de leituras no detalhe da OP.
- `post_production_output` sem lotes lidos: validade só do modo; sem "origem não informada".
- Cancelamento com perda por `post_order_loss`; cancelamento sem uso sem a checagem de leituras.
- `ProductionWriterContext` (admin e estoquista) nas escritas do app.

**Fora do escopo**
- Telas: Production 23 (app e aparelho).
- Rotas do aparelho: continuam as mesmas (concluir e cancelar com PIN); o corpo novo da conclusão passa sozinho.
- Rendimento, porcionamento e estimativa: não mudam (93).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/production/schemas/orders.py` | alterar | `CompletionRequest.labels_read`; saída da OP com `labels_read_confirmed` e `loss_short`; sai `label_uses` do detalhe |
| `backend/src/modules/production/database/model.py` | alterar | `ProductionOrder.labels_read_confirmed` (booleano, nulo) e `loss_short_item_ids` (JSONB, nulo) |
| `backend/alembic/versions/<rev>_production_labels_read_check.py` | criar | Colunas novas; `downgrade` as tira |
| `backend/src/modules/production/services/closing.py` | alterar | §6.1, §6.4, §6.5 |
| `backend/src/modules/production/services/reading.py` | alterar | Detalhe sem as leituras da OP (linhas 177 a 228 hoje) |
| `backend/src/modules/production/services/label_reading.py`, `services/expiry_alerts.py` | remover | §6.2, §6.3 |
| `backend/src/modules/production/routers/orders.py` | alterar | Saem a leitura na OP e os alertas; `ProductionWriterContext` em `POST /orders`, `/completion` e `/cancellation` |
| `backend/src/modules/production/dependencies.py` | criar | `ProductionWriterContext` (admin e estoquista), como `InventoryWriterContext` |
| `backend/src/modules/production/errors.py` | alterar | `LABELS_READ_REQUIRED`; saem `ORDER_HAS_LABEL_USES` e `EXPIRY_ALERT_NOT_FOUND` |
| `backend/src/modules/production/public.py`, `README.md` | alterar | Sai `read_label`; `dependencies.py` no README |
| `backend/src/modules/inventory/services/label_uses.py`, `public.py` | alterar (limpeza) | Saem o parâmetro `reference` de `use_label`, `get_reference_label_uses`, `list_reference_uses`, `list_expiry_alerts` e `acknowledge_expiry_alert`, sem uso depois desta spec |
| `backend/src/modules/inventory/services/production_output.py`, `services/lots.py` | alterar (limpeza) | Sai `_read_lots`; `create_lot` sem `consumed` (validade só do modo) |
| `backend/src/modules/operational/schemas.py`, `services/labels.py`, `routers/protected.py` | alterar (chamador) | Sai `order_id` do lote de etiquetas |
| `backend/tests/modules/production/test_completion_label_check.py` | criar | §10, casos 01 a 06 |
| `backend/tests/modules/production/test_cancel_loss_ledger.py` | criar | §10, casos 07 a 12 |
| `backend/tests/modules/production/test_no_reading_in_order.py` | criar | §10, casos 13 a 17 |
| `backend/tests/modules/production/test_cook_app_read_only.py` | criar | §10, casos 18 a 21 |
| `backend/tests/modules/production/test_orders_lot_reading.py` | remover | Leitura na OP, correção e alertas |
| `backend/tests/modules/production/test_orders_lot_completion.py`, `test_orders_cancellation.py`, `test_orders_completion.py`, `test_orders_lot_concurrency.py`, `test_orders_detail.py`, `test_production_count_reads.py`, `conftest.py` | alterar | Validade herdada, cancelamento com leituras, `label_uses` no detalhe e o fixture que lia etiqueta na OP |
| `backend/tests/modules/inventory/test_production_output_public.py`, `test_lots_api.py` | alterar | Validade sem os lotes lidos |
| `backend/tests/modules/operational/test_operational_labels.py`, `test_operational_protected_actions.py` | alterar | Sem `order_id` no lote; conclusão com `labels_read` |
| `backend/tests/test_architecture.py` | alterar | Contratos de `production` e `inventory` |

**Testes que quebram:** leitura na OP (Production 20, 125), alerta de validade (140), "Confira as etiquetas lidas" (127), cancelamento sem uso recusado por leituras (`ORDER_HAS_LABEL_USES`), perda com as leituras da OP no custo, validade herdada dos lotes lidos (F28, Inventory 17), e o cozinheiro concluindo ou cancelando pelo app. Conferir com `grep -rn "label-uses\|expiry-alerts\|ORDER_HAS_LABEL_USES\|corrects_use_id\|origin_unknown" backend/tests`.

## 4. Contrato da API

Prefixo `/api/v1/production`, sem cache.

> **Contrato aprovado (Q9A, 2026-12-06):** as mudanças de contrato desta seção estão aprovadas pelo usuário, como listadas na tabela "Endpoints da série" do índice do `stock-count`.

| Rota | Papéis | O que muda | Erros novos |
|------|--------|------------|-------------|
| `POST /orders` | admin, estoquista | Cozinheiro no app: `403 FORBIDDEN_ROLE` | — |
| `POST /orders/{id}/completion` | admin, estoquista | `labels_read` (§5) | `422 LABELS_READ_REQUIRED` ("Confirme que as etiquetas dos semi-preparados usados foram lidas.") |
| `POST /orders/{id}/cancellation` | admin, estoquista | Com perda: grava no livro (§6.4); sem uso: sem checar leituras | — |
| `POST /orders/{id}/label-uses` | — | **Removida** | — |
| `GET /expiry-alerts`, `POST /expiry-alerts/{use_id}/seen` | — | **Removidas** | — |
| `GET /orders/{id}` | todos | Sem `label_uses`; com `labels_read_confirmed` e, se cancelada com perda, `loss_short` | — |

No aparelho (`/api/v1/operational/production/orders/{id}/completion` e `/cancellation`, com PIN) valem o corpo e os erros acima.

## 5. Schemas

```python
class CompletionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    actual_quantity: OrderQuantity
    conservation_mode_id: uuid.UUID | None = None
    portioning: PortioningRequest | None = None
    # Count decision 157: a statement, required when the recipe has a semi-prepared item
    labels_read: bool = False
```

Saídas da OP ganham:

```python
    labels_read_confirmed: bool | None  # None: the recipe has no semi-prepared item, or not completed
    loss_short: list[RefOut]  # cancelled with loss: raw items the ledger did not have (names only, 122)
```

## 6. Especificação técnica

### 6.1. Conclusão com check (157)

Em `complete_order`, depois de travar a OP: a ficha copiada tem item semi-preparado e `labels_read` é falso → `LABELS_READ_REQUIRED`, nada gravado. Grava `labels_read_confirmed = payload.labels_read` quando há semi; `None` quando não há.

### 6.2. Sem leitura dentro da OP

Saem a rota, `label_reading.read_label` e o ramo `order_id` do lote do aparelho. `use_label` perde `reference` e sempre grava `label_use`. As linhas antigas `production_use` com referência continuam no livro e são estornáveis pela rota da Inventory 38.

### 6.3. Validade da ficha (156)

`post_production_output` deixa de ler as leituras da OP; `create_lot` calcula a validade só pelo modo (`produced_at + shelf_life_hours`). Sem a marca "origem não informada" em lote novo. Os alertas de validade da leitura corrigida (125, 140) saem com as rotas e as leituras do `inventory` listadas em §3.

### 6.4. Cancelar com perda (158)

```python
    loss = await inventory_public.post_order_loss(
        session, ctx, reference_of(order), raw_lines,
        cause=payload.category, justification=payload.justification, device_id=device_id,
    )
    order.loss_cost = loss.value  # R$ written (count decision 158)
    order.loss_short_item_ids = [str(line.item_id) for line in loss.short]  # shown by name
```

`raw_lines`: os itens brutos da ficha com `required_base` (como hoje). Semi-preparado da ficha não entra: ele sai pela leitura comum, feita fora da OP. `OrderLoss.value` (Inventory 39 §6.6) é a soma das linhas gravadas.

### 6.5. Cancelar sem uso

Sem a checagem de leituras (`ORDER_HAS_LABEL_USES` sai): nenhuma leitura nova fica ligada à OP.

### 6.6. Cozinheiro no app (159)

`ProductionWriterContext` em abrir, concluir e cancelar. Leituras (`GET`) e a prévia (`POST /orders/preview`, que não grava) continuam para todos os papéis.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A leitura dentro da OP sai | Resposta Q6A do usuário (2026-12-06), registrada na 157: a leitura de etiqueta acontece só fora da OP, e a OP só tem o check. As alterações no `inventory` e no `operational` (§3) foram aprovadas na Q10A |
| D2 | O check só é exigido quando a ficha tem semi-preparado | Sem semi não há etiqueta a ler; exigir o check seria um clique sem sentido |
| D3 | O aviso do que faltou mostra só os nomes | O cozinheiro não vê quantidade em estoque (122, 159); a diferença aparece na contagem |
| D4 | `loss_cost` passa a ser o valor gravado | Antes era estimativa (nada saía do livro); agora há linhas |
| D5 | Abrir OP no app também fica com admin e estoquista | "O app só consulta" (ADR-003 §2.6, 24); abrir no aparelho continua com cozinheiro declarado |

## 8. Ajustes em outras specs

- **Production 20** (concluída): nota de revisão "sem leitura na OP, check 'etiqueta lida', validade da ficha e perda no livro (Production 22; decisões 156 a 158)".
- **Inventory 31** e **Inventory 17** (concluídas): nota de revisão "validade do lote só pelo modo (156)".
- **Operational 09** (concluída): nota de revisão "o lote do aparelho perde `order_id`".

## 9. Critérios de aceite

- [ ] Concluir OP com semi na ficha sem `labels_read` é recusado; com o check, grava e mostra `labels_read_confirmed`.
- [ ] Não existe mais leitura dentro da OP, nem no app nem no aparelho.
- [ ] O lote novo tem a validade do modo, mesmo com leituras de lotes que vencem antes.
- [ ] Cancelar com perda grava `waste` até o saldo e devolve os nomes do que faltou.
- [ ] Cancelar sem uso não olha leituras.
- [ ] Cozinheiro recebe `403` ao abrir, concluir ou cancelar pelo app; no aparelho, continua com PIN.
- [ ] Migração sobe e desce (`downgrade -1` com confirmação do usuário); suíte completa e `check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/production/test_completion_label_check.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Ficha com semi; concluir sem `labels_read` | `422 LABELS_READ_REQUIRED`; nada gravado |
| 02 | O mesmo com `labels_read=true` | `200`; `labels_read_confirmed=true`; lote e Entrada como hoje |
| 03 | Ficha só com bruto, sem o campo | `200`; `labels_read_confirmed=null` |
| 04 | Pelo aparelho, com PIN e `labels_read=true` | `200` |
| 05 | Leitura de um lote que vence antes da validade do modo, feita antes de concluir | Lote novo com a validade do modo (156) |
| 06 | Lote novo | Sem "origem não informada"; entradas do lote vazias |

**`tests/modules/production/test_cancel_loss_ledger.py`**

| # | Caso | Esperado |
|---|------|----------|
| 07 | Ficha com 5 kg de tomate, saldo 8 kg; cancelar com perda | `waste` −5 kg com a referência da OP; `loss_short` vazio; `loss_cost` = valor gravado |
| 08 | Saldo de 2 kg | `waste` −2 kg; `loss_short` = [tomate] |
| 09 | Saldo zero | Nenhuma linha; `loss_short` = [tomate] |
| 10 | Ficha com semi | O semi não sai pelo cancelamento |
| 11 | Pelo aparelho, com PIN | Igual, com `device_id` |
| 12 | Admin tenta estornar a linha da perda da OP | `409 PRODUCTION_MOVEMENT_NOT_REVERSIBLE` |

**`tests/modules/production/test_no_reading_in_order.py`**

| # | Caso | Esperado |
|---|------|----------|
| 13 | `POST /orders/{id}/label-uses` | `404` (rota removida) |
| 14 | Lote do aparelho com `order_id` | `422` |
| 15 | `GET /expiry-alerts` e `POST .../seen` | `404` |
| 16 | Cancelar sem uso OP antiga que tinha leituras | `200` |
| 17 | Detalhe da OP | Sem `label_uses` |

**`tests/modules/production/test_cook_app_read_only.py`**

| # | Caso | Esperado |
|---|------|----------|
| 18 | Cozinheiro no app: abrir, concluir, cancelar | `403 FORBIDDEN_ROLE` |
| 19 | Cozinheiro no app: listar, detalhar, prévia | `200` |
| 20 | Concluir ou cancelar OP de outra empresa | `404 ORDER_NOT_FOUND`; nada gravado |
| 21 | Duas conclusões da mesma OP em paralelo, com o check | Uma conclui; a outra recebe `409 ORDER_NOT_PENDING`; um lote só |
