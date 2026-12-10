# Stock-Count 28 — Potes pesados, faturamento da semana e decisões da validação na trilha

> **Revisão final (2026-12-07):** o faturamento da semana fica desligado (decisão 147; [Stock-Count 30](./SPEC-30-CYCLE-CMV-REPORT-STOCK-COUNT.md) D5).

> **Revisão 3 (2026-12-06) — mudanças planejadas pela ADR-003:** o faturamento da semana fica desligado (decisão 147; [Stock-Count 30](./SPEC-30-CYCLE-CMV-REPORT-STOCK-COUNT.md) §6.7), e o pote pesado acima do saldo em mais de 5% passa a pendência própria, com nova etiqueta sugerida (decisão 153; [Stock-Count 31](./SPEC-31-LABELS-POTS-VALIDATION-STOCK-COUNT.md)). Os eventos da validação na trilha continuam. O status continua "Concluída" porque o código implementado ainda é o desta spec.

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-03) |
| Camada       | Backend (FastAPI) + migração Alembic |
| Dependências | Stock-Count 15 (peso do pote), Stock-Count 16 (validação com `accepted_surpluses` e `found_labels`), Stock-Count 18 (relatório e `WeekCmvOut`), Stock-Count 23 (faturamento por período, `get_sales_period`) |
| Bloqueia     | Stock-Count 19 ("Potes pesados"), Stock-Count 20 (trilha com sobra aceita e etiqueta devolvida), Stock-Count 21 ("% do faturamento" da semana) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 112, 115, 117, 120 e 135; do [acordo da baixa](../../../docs/stock-count/archive/ACORDO-BAIXA.md), 49 e 62; Figma E02b, F07 e G01 em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md) |

> **Revisão 2 (2026-12-03) — implementação:** os casos 07 (parte da etiqueta) e 09 ficaram em `test_write_off_api.py`, onde já está a fixture da etiqueta usada achada (`found`); a parte da sobra do caso 07 e o 08 estão em `test_validation_api.py`. Um caso a mais: as duas contagens no mesmo dia deixam a janela de vendas vazia, e `revenue` volta nulo, sem erro. Migração `b3d81f0c6a27`; `upgrade head` e `alembic check` limpos no banco local. Com a confirmação do usuário, `upgrade` → `downgrade -1` → `upgrade` no banco local, sem erro.

> **Revisão 1 (2026-12-03) — escrita a pedido do usuário:** na revisão do conjunto, o usuário pediu para o Figma sair completo nas telas da contagem. Os três dados que as Stock-Count 19, 20 e 21 deixavam de fora (D1 de cada uma) ficam numa spec de backend só.

---

## 1. Objetivo

Dar à API os três dados que o Figma da contagem mostra e ela ainda não manda:

1. **Potes pesados:** quantos potes de lote inteiro foram lidos e pesados em cada insumo (E02b: o cartão "Potes pesados" e o "· {n} potes" da categoria). A contagem completa exige o peso de todos os potes (115).
2. **% do faturamento da semana:** o CMV da semana do relatório comparado ao faturamento das vendas da mesma janela (G01), com a regra da 135.
3. **Decisões da validação na trilha:** "Sobra aceita sem explicação" (49) e "Etiqueta devolvida pela contagem" (112) viram eventos, para a trilha do resultado (F07) e para o estorno saber o que a contagem devolveu.

## 2. Escopo

**Dentro do escopo**

- `pots_weighed` no item da contagem (ao lado de `labels_read`).
- `revenue` e `cmv_percent` no `WeekCmvOut`.
- Eventos `surplus_accepted` e `label_returned`, gravados na validação; a migração amplia o `CHECK` de `event_type`.

**Fora do escopo**

- Telas: Stock-Count 19, 20 e 21 (ganham notas de revisão, §8).
- Evento para a etiqueta justificada (`found_justified`): o Figma não a mostra na trilha; a contagem dela continua em `details` do `validated`.
- Eventos retroativos para contagens já validadas: as antigas seguem sem essas linhas (D4).
- Total de potes esperados no marco: o "· {n} potes" do Figma é o lido e pesado (D1).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/database/model.py` | alterar | `EventType.SURPLUS_ACCEPTED = "surplus_accepted"`, `EventType.LABEL_RETURNED = "label_returned"` |
| `backend/alembic/versions/<rev>_stock_count_validation_events.py` | criar | Troca o `CHECK event_type_valid` pela lista nova; `downgrade` volta a lista antiga (apaga antes os eventos novos) |
| `backend/src/modules/stock_count/database/repository.py` | alterar | `pots_weighed_counts(round_ids)`, como `labels_read_counts`, com `weight IS NOT NULL` |
| `backend/src/modules/stock_count/schemas/items.py` | alterar | `pots_weighed: int` no item (§5) |
| `backend/src/modules/stock_count/services/measurements.py` | alterar | Preenche `pots_weighed` junto com `labels_read` |
| `backend/src/modules/stock_count/schemas/report.py` | alterar | `revenue` e `cmv_percent` no `WeekCmvOut` |
| `backend/src/modules/stock_count/services/report.py` | alterar | `_week` lê o faturamento (§6.2) |
| `backend/src/modules/stock_count/services/validation.py` | alterar | Grava os eventos novos antes do `validated` (§6.3) |
| `backend/tests/modules/stock_count/test_count_labels_api.py`, `test_report_api.py`, `test_validation_api.py`, `test_stock_count_models.py` | alterar | Casos do §10 |

## 4. Contrato da API

Nenhuma rota nova. Campos novos nas respostas que já existem:

| Rota | Campo novo |
|------|------------|
| Itens da execução (`GET /stock-count/executions/{id}/items` e o item no detalhe da medição) | `pots_weighed` |
| `GET /stock-count/executions/{id}/report` | `week.revenue`, `week.cmv_percent` |
| `GET /stock-count/executions/{id}/events` | `event_type` `surplus_accepted` e `label_returned` |

## 5. Schemas

```python
class ItemOut(BaseModel):
    ...
    labels_read: int
    pots_weighed: int  # whole-lot labels read with a weight in this round (count decision 120)


class WeekCmvOut(BaseModel):
    ...
    total: Decimal
    revenue: Decimal | None      # sales of the window, only when whole postings cover every day (135)
    cmv_percent: Decimal | None  # total / revenue × 100, 2 places; only with revenue > 0 and a closed week
```

Eventos (`EventOut` não muda):

| `event_type` | `item` | `reason` | `details` |
|--------------|--------|----------|-----------|
| `surplus_accepted` | o insumo | a justificativa da aceitação | `{"difference": "<q>", "tolerance": "<q>", "unit": "<u>"}` (unidade de exibição) |
| `label_returned` | o insumo da etiqueta | — | `{"lot_code": "...", "label": "Porção 3 de 10", "quantity": "<q>", "unit": "<u>"}` |

## 6. Especificação técnica

### 6.1. Potes pesados

`pots_weighed_counts` conta `StockCountLabel` da rodada com `read_at` e `weight` não nulos, por `round_id`, filtrado por `company_id`. Item sem rodada: `0`. Desfazer a leitura (`undo_label`) zera o peso, e o pote sai da conta.

### 6.2. Faturamento da semana

- Janela de vendas: a mesma dos itens do relatório, `_sales_window(previous.cut, execution.cut, execution.timezone)`: do dia seguinte ao corte anterior até o dia do corte (decisão 62 da baixa).
- `revenue = (await get_sales_period(session, ctx, window)).revenue`: já vem `None` quando os lançamentos não cobrem todos os dias (135). Janela maior que o limite de dias das vendas: `None`, sem erro.
- `cmv_percent = (total / revenue × 100)` arredondado a 2 casas (`ROUND_HALF_UP`), só com `revenue > 0` e `closed` (as duas pontas completas). Semana aberta mostra o faturamento, sem o percentual (D2).

### 6.3. Eventos da validação

Na transação da validação, depois de aplicar as resoluções e **antes** do evento `validated`:

- um `surplus_accepted` por insumo com `surplus_status = accepted`, com `reason` = a justificativa;
- um `label_returned` por etiqueta com `outcome = found_returned`.

Autor e data são os da validação (o admin que validou, `created_at` pelo relógio, como os outros eventos). A trilha, do mais novo para o mais antigo, mostra "Validada" e logo abaixo as decisões. O estorno não grava eventos novos por etiqueta: a recusa da 129 continua pela lista que já existe.

### 6.4. Migração

Só o `CHECK` muda (`event_type` já é `String(20)`; os nomes novos cabem). `upgrade` troca a restrição; `downgrade` apaga os eventos dos dois tipos novos e volta a restrição antiga. Rodar o `downgrade` local pede a confirmação do usuário (AGENT.md §6.2).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `pots_weighed` por item, somado pela tela, como `labels_read` | É o mesmo padrão que a Stock-Count 19 já usa para "Etiquetas lidas"; não cria um resumo novo na execução |
| D2 | `cmv_percent` só na semana fechada | O total da semana parcial não é corte exato (117); o percentual dele enganaria. O faturamento sozinho continua útil |
| D3 | Janela de vendas igual à dos itens do relatório, não o dia operacional das 4 h do CMV por período | O relatório já compara consumo e vendas nessa janela; dois recortes na mesma tela confundiriam |
| D4 | Sem eventos retroativos | Contagens antigas não têm a resolução gravada por etiqueta na forma nova; a trilha delas fica como está |
| D5 | Só dois eventos novos | São os que o Figma mostra; a etiqueta justificada segue contada no `details` do `validated` |

## 8. Ajustes em outras specs

- Stock-Count 19: "Potes pesados" e "· {n} potes" entram (a D1 dela deixa de valer).
- Stock-Count 20: a trilha mostra "Sobra aceita sem explicação" e "Etiqueta devolvida pela contagem" (a D2 dela deixa de valer).
- Stock-Count 21: "{%} do faturamento" do CMV da semana entra, com "sem faturamento para comparar" quando `revenue` é nulo (parte da D1 dela deixa de valer; o R$ sem leitura e a OP de custo incompleto continuam fora).
- Stock-Count 18 (concluída): nota de revisão sobre `revenue` e `cmv_percent`.

## 9. Critérios de aceite

- [x] Item com potes lidos e pesados traz `pots_weighed`; desfazer a leitura tira o pote da conta.
- [x] Relatório com vendas cobrindo a janela traz `revenue` e, na semana fechada, `cmv_percent`; sem cobertura, os dois nulos.
- [x] Validar com sobra aceita e etiqueta devolvida grava os eventos, que aparecem na trilha logo abaixo de "Validada".
- [x] Migração sobe, desce (com confirmação do usuário) e `alembic check` sem diferenças.
- [x] Nenhum dado de outra empresa entra nas contas (filtro por `company_id`).
- [x] Suíte completa do backend e `check_harness.py` verdes.

## 10. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `test_count_labels_api.py` | Dois potes de lote inteiro lidos com peso e uma porção lida | `pots_weighed = 2`, `labels_read = 3` |
| 02 | `test_count_labels_api.py` | Desfazer a leitura de um pote | `pots_weighed = 1` |
| 03 | `test_report_api.py` | Semana fechada com vendas em todos os dias da janela | `revenue` = soma das vendas; `cmv_percent` = total / revenue × 100, 2 casas |
| 04 | `test_report_api.py` | Um dia da janela sem lançamento | `revenue` e `cmv_percent` nulos |
| 05 | `test_report_api.py` | Semana aberta (uma ponta parcial) com vendas | `revenue` preenchido, `cmv_percent` nulo |
| 06 | `test_report_api.py` | Vendas de outra empresa na mesma janela | Não entram em `revenue` |
| 07 | `test_validation_api.py` | Validar com uma sobra aceita e uma etiqueta devolvida | Eventos `surplus_accepted` (com `reason`) e `label_returned` (com lote e porção), autor = admin; antes do `validated` na ordem de gravação |
| 08 | `test_validation_api.py` | Validar sem sobra aceita nem etiqueta achada | Só o `validated` |
| 09 | `test_validation_api.py` | Etiqueta achada justificada | Sem `label_returned`; `found_justified` no `details` do `validated` |
| 10 | `test_stock_count_models.py` | `event_type` fora da lista | Recusado pelo `CHECK` |
