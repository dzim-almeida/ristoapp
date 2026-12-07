# Production 20 — OP sem reserva, leitura da etiqueta na OP e estimativas

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 29, Inventory 30, Inventory 31 |
| Bloqueia     | Inventory 33, Stock-Count 16, Stock-Count 18, Operational 09, Production 21 (frontend) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 88 a 93, 106, 116, 119, 122, 125, 133 e 140 |

---

> **Revisão 4 (2026-12-07) — [Production 22](./SPEC-22-LABEL-CHECK-LOSS-PRODUCTION.md):** sem leitura na OP (sai `POST /orders/{id}/label-uses`, `read_label` e o `order_id` do lote do aparelho), com o check "etiqueta lida" na conclusão (`labels_read`, decisão 157), validade do lote pela ficha (156), sem os avisos de validade (`/expiry-alerts`) e com a perda no livro ao cancelar (158). Cancelar sem uso não olha mais as leituras (`ORDER_HAS_LABEL_USES` saiu). No app, só admin e estoquista abrem, concluem e cancelam (159).

> **Revisão 2 (2026-12-03) — migração:** `downgrade -1` da `e7b31c9d4f02` verificado no Postgres local da sessão na nuvem, com autorização do usuário: a série desceu do `37914b890e16` (head) até o `6eefddedecbd`, uma migração por vez, subiu de novo até o head e o `alembic check` ficou limpo. Banco vazio, só para a migração; os `downgrade` que recusam com dados não foram exercitados com linhas.

> **Revisão 1 (2026-12-02) — implementação:** (1) as cinco causas da 105 no cancelamento com perda, pela Revisão 6 do acordo (confirmada pelo usuário em 2026-12-02); as quatro antigas ficam só no histórico. (2) Feita depois da Inventory 29, que traz a perda declarada. (3) `OrderLotCookOut` e `OrderLotOut` ganham `origin_corrected`. (4) Saíram `stock_status`, `StockStatus` e os erros de saldo e de separado da OP. (5) Os testes de separação na OP saíram; os de concorrência passaram a ser leitura contra fechamento. Provas por mutação: 18; as 4 que sobreviveram na primeira rodada (trava da leitura, lote devolvido inteiro, fim da janela e OP cancelada na estimativa) ganharam testes e morreram; a do schema do lote do cozinheiro é redundante, porque o campo tipado já corta o saldo. `downgrade -1` não verificado.

> **Revisão 3 (2026-12-04) — Stock-Count 22:** o contrato antigo da OP (`post_production_completion` e `post_production_loss`, que baixavam pela reserva) foi apagado com a tabela `stock_reservations`; a OP usa só o `post_production_output` da Inventory 31.

> **Nota (2026-12-02) — Operational 09:** `read_label` ganha `commit` (padrão `True`); o lote do aparelho lê na OP sem commit.

## 1. Objetivo

A OP registra, etiqueta e estima: não reserva, não bloqueia, não baixa e não mostra saldo.

## 2. Escopo

**Dentro do escopo**
- Prévia, abertura, conclusão e cancelamentos sem estoque; leitura da etiqueta dentro da OP.
- Detalhe e conclusão com schema próprio do cozinheiro.
- Leituras para a contagem: estimativa, custos das concluídas e OPs abertas no corte. Aviso de validade.

**Fora do escopo**
- Apagar do `inventory` o contrato antigo da OP e a separação: Operational 09. Tabelas: Stock-Count 22. Telas: Production 21.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/production/services/{opening,closing,reading,lots}.py` | alterar | §6 |
| `backend/src/modules/production/services/{label_reading,estimates,expiry_alerts}.py` | criar | §6.3, §6.5 e §6.6 |
| `backend/src/modules/production/schemas/orders.py`, `quantities.py`, `constants.py`, `errors.py`, `routers/orders.py`, `public.py`, `README.md` | alterar | §4 e §5 |
| `backend/src/modules/production/database/{model,repository}.py` | alterar | `real_missing_cost`; consultas |
| `backend/alembic/versions/<rev>_production_release_reservations.py` | criar | A partir de `d1f90a52c6b8` |
| `backend/src/modules/inventory/services/{lots,label_uses}.py`, `database/repository.py`, `public.py` | alterar | `list_lots_to_use`, `list_reference_uses` |
| `backend/src/modules/operational/routers/{reading,protected}.py` | alterar | Schemas do cozinheiro nas respostas da OP |
| `backend/src/main.py` | alterar | Rotas do aviso |
| `backend/tests/modules/production/`, `backend/tests/modules/operational/` | alterar | §10 |

Conferido no código (2026-12-01): toda recusa por saldo passa pelo `inventory`; `real_cost` é `NOT NULL` em OP concluída; `loss_cost` é `NOT NULL` em cancelada com perda; o aparelho usa os schemas da OP em `reading` e `protected`.

## 4. Contrato da API

| Rota | Mudança |
|------|---------|
| `POST /production/orders/preview` | Saem `free_quantity`, `status`, `separated_quantity` e `can_open`. Cada semi traz `use_first: LotRef[]` (até 3 lotes válidos, o que vence primeiro) |
| `POST /production/orders` | Sem `INSUFFICIENT_FREE_STOCK` |
| `GET /production/orders` | Sai `separation_status` |
| `GET /production/orders/{id}` | `OrderOut` (admin e estoquista) ou `OrderCookOut` (§5). Saem `balance_quantity`, `status`, `separated_quantity`, `missing_quantity`, `suggested_lot` e `planned_lots`; entram `read_quantity`, `use_first`, `label_uses` e `real_missing_cost` |
| `POST /production/orders/{id}/label-uses` (nova, todos os papéis) | Corpo e resposta da leitura (Inventory 30). `201`. `404 ORDER_NOT_FOUND`, `409 ORDER_NOT_PENDING` e os erros da leitura |
| `POST .../completion` | Sem recusa por saldo nem por separado. `ClosedOrderOut` ou `ClosedOrderCookOut` (lote sem saldo) |
| `POST .../cancellation` `unused` | `409 ORDER_HAS_LABEL_USES` "Devolva as etiquetas lidas nesta ordem antes de cancelar.", com uma por linha (código e porção) |
| `POST .../cancellation` `loss` | `category` passa a ser uma das cinco causas da 105. Nada volta nem sai do livro: o bruto da ficha vira perda declarada; `loss_cost` é a estimativa |
| `GET /production/expiry-alerts` (nova, admin) | Avisos não vistos |
| `POST /production/expiry-alerts/{use_id}/seen` (nova, admin) | `204`; `404 EXPIRY_ALERT_NOT_FOUND` |

## 5. Schemas

`PreviewItemOut { item, required_quantity, use_first }`; `OrderItemCookOut { item, required_quantity, read_quantity | null (bruto), use_first, consumed_lots }`; `OrderItemOut` = o do cozinheiro + `posted_total_value`, `posted_unit_cost` (a estimativa gravada na conclusão); `OrderLotCookOut` (sem `balance`); `OrderCookOut` = lista + dados do detalhe, **sem nenhum campo de R$ nem saldo**; `OrderOut` = o mesmo com R$, saldo do lote e `real_missing_cost`; `label_uses: LabelUseOut[]`; `ExpiryAlertOut`.

## 6. Especificação técnica

### 6.1. Abrir
Como hoje, sem reservar. O código continua saindo do contador na mesma transação.

### 6.2. Concluir
`post_production_output` com `required_base` das linhas, **sem ajustar pelo rendimento** (90). `posted_*` guarda a estimativa de cada linha; `real_cost` é a soma; `real_missing_cost` vem do contrato. Marca `origin_unlotted` e validade: Inventory 31.

### 6.3. Ler na OP
Trava a OP (pendente), chama `use_label(reference)` e faz `commit`. Vale etiqueta de qualquer semi (a ficha pode ser trocada na hora).

### 6.4. Cancelar
- **Sem uso:** com leitura que ainda tem o que devolver, recusa. A trava da OP impede leitura no meio.
- **Com perda:** `declare_losses` com as linhas do bruto, data de agora, observação = justificativa. Causa: uma das cinco da 105, escolhida no cancelamento (D1). `loss_cost` = bruto da ficha + o semi ainda lido, pelo custo médio de agora (zero sem custo). As leituras ficam no livro como uso da OP; o relatório as trata como perda.

### 6.5. Contrato para a contagem (`public.py`)

```python
get_item_estimates(session, ctx, windows: Mapping[item_id, EstimateWindow]) -> dict[item_id, Decimal]
    # required_base das concluídas em (start, end], por insumo
get_completed_order_costs(session, ctx, *, start, end) -> list[CompletedOrderCosts]
    # closed_at, raw_value, semi_value, output_value (133)
get_count_orders(session, ctx, *, measuring_from, cut_at) -> CountOrders
    # abertas no corte; concluídas durante a medição (113, 119)
get_cancelled_loss_orders(session, ctx, *, start, end) -> list[OrderRef]   # leituras delas são perda (92)
```

### 6.6. Aviso de validade
`list_expiry_alerts` e `acknowledge_expiry_alert` (Inventory 30), só admin.

### 6.7. Migração
`real_missing_cost` (nulo), as cinco causas no `CHECK` de `loss_category` e toda reserva ativa passa a `released`: uma OP aberta antes da série conclui sem ela.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O cancelamento com perda pede uma das **cinco causas da 105** (`spoiled`, `dropped`, `contamination`, `prep_error`, `other`); as quatro antigas ficam só no histórico | Revisão 6 do acordo, confirmada pelo usuário em 2026-12-02 (R6 do design) |
| D2 | Uma sobra já etiquetada conta como devolvida na OP | O que sobrou voltou; só o usado impede o cancelamento sem uso |
| D3 | O bruto não aparece em "origem" do lote | Não sai mais nenhuma linha dele; está no detalhe da OP |

## 8. Ajustes em outras specs

- Production 01, 02, 03, 07, 17 e Operational 03 e 05 (concluídas): notas.

## 9. Critérios de aceite

- [x] Nenhuma ação da OP recusa por saldo; nenhuma resposta da OP traz saldo de insumo.
- [x] O cozinheiro e o aparelho não recebem R$ nem o saldo do lote.
- [x] Migração, suíte completa e `check_harness.py` verdes.

## 10. Casos de teste

| # | Caso | Esperado |
|---|------|----------|
| 01 | Prévia: lotes a usar primeiro, sem vencido nem esgotado, até 3; sem campos de saldo | Como §4 |
| 02 | Abrir sem saldo nenhum | 201, sem reserva |
| 03 | Concluir: Entrada pela ficha, nenhuma linha de saída, `posted_*`, `real_cost`; sem saldo; custo incompleto | Como §6.2 |
| 04 | C18: lê a porção errada, devolve, lê a certa e conclui | Custo e validade da certa; saldo = etiquetas |
| 05 | C19: devolve depois de concluída e lê a certa ligada | Custo do lote igual; origem corrigida |
| 06 | Ler na OP: por papel, OP fechada, de outra empresa, etiqueta usada | 201; `ORDER_NOT_PENDING`; `404`; `LABEL_ALREADY_USED` |
| 07 | Detalhe pendente: `read_quantity`, `label_uses`, `use_first`; concluído: `consumed_lots` líquido; OP antiga | Como §5 |
| 08 | Cozinheiro: detalhe e conclusão sem R$ nem saldo, no app e no aparelho | Sem os campos |
| 09 | Cancelar sem uso com leitura; depois de devolver; com sobra etiquetada | `409`; 200; `409` enquanto houver uso |
| 10 | C12: cancelar com perda | Nada no livro; perdas declaradas do bruto; `loss_cost`; leituras ficam |
| 11 | As cinco causas; uma antiga (`burn`) no corpo; OP antiga com `burn` no detalhe | Gravadas na OP e na perda; `422`; lida |
| 12 | Ler e cancelar, ler e concluir ao mesmo tempo (concorrência) | Um espera o outro; nunca leitura em OP fechada |
| 13 | Avisos: lista, visto, outra empresa, papéis | Como §4 |
| 14 | Estimativas, custos, OPs do corte e canceladas com perda: janelas e outra empresa | Como §6.5 |
| 15 | Dispositivo: leitura na OP com `device_id` (contrato) | Gravado |
