# Dashboard 05 — Produção e contagem: `GET /dashboard/production-count`

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07) |
| Camada       | Backend (FastAPI) |
| Dependências | Dashboard 01 (`load_cycles`, `pick_cycle`, `CycleRef`); Production 24 (`get_yield_summary`); Stock-Count 33 (`get_closings`, `get_count_report`, `CycleOut`) |
| Bloqueia     | Dashboard 11 |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 21 a 25, 46, 49, 86, 88, 89, 108, 110, 111, 112 e 121; frames D1 (`1913:1251`) e S3 (`1927:1453`) do Figma `uQ1EIUdvEy6pG1Uu570cXb` |

> **Revisão 3 (2026-12-07) — ADR-003, decisões 108, 110 e 111 e frame D1:** era "Produção e contagem" por período de dias, com o "não explicado", as "sobras" e os 3 maiores por insumo tirados do relatório da contagem. (1) O **rendimento** segue o **último ciclo fechado** (decisões 86 e 121), com a janela de instantes `[from_at, to_at)` que a Dashboard 01 devolve em `CycleRef` e a Production 24 consome (Revisão 3 dela). (2) A **confiabilidade** passa a ser **o fechamento do ciclo**: a última contagem completa é só o fechamento completo e não estornado (decisão 111), sem a "última validada" parcial. (3) Sai o "não explicado" e o top 3 (decisão 108: a comparação com vendas está desligada, o relatório não os calcula para o uso direto); sai o `uses_sales` e o `direct_without_sales`. (4) **"Sobras encontradas"** é `parts.surpluses` do ciclo que o fechamento termina, e **sobras mantidas na contagem não entram** (decisão 110). (5) O frame D1 mostra "Insumos contados no fechamento" e "Insumos sem custo (valem zero)". O texto anterior está no git: `git show 2f074a4:.agent/specs/dashboard/SPEC-05-PRODUCTION-COUNT-DASHBOARD.md`.

> **Revisão 4 (2026-12-07) — implementação (B9 do roteiro):** (1) `CLOSINGS_LOOKUP` já existia em `constants.py` (criada na Dashboard 03). (2) O campo `yield_` do schema sai como `yield` por `serialization_alias` (as respostas do FastAPI usam o alias). (3) **P1 conferida:** `counted_items` é `len(report.items)`; num fechamento sobre todos os insumos o relatório traz todos (o item que nunca teve custo, como o sal do teste, conta em `cost_missing_items`). (4) **Caso 19** usa um `monkeypatch` do `get_count_report` que levanta `COUNT_REVERSED` (a janela de corrida real não se reproduz em teste). (5) **Caso 21:** teto de 50 consultas (o `stock_count` faz consultas por ciclo no `load_cycles`).

---

## 1. Objetivo

A seção "Produção e contagens" tem dois cards, os dois no **último ciclo fechado** (sem menu, decisão 121):

- **"Desvio de rendimento"**: "N de M ordens renderam menos que o planejado", com a barra e as três faixas da decisão 46, para as ordens concluídas no ciclo.
- **"Confiabilidade do estoque"**: o fechamento completo mais novo (código, dia e "completa"), as **sobras encontradas** em R$, quantos insumos foram contados e quantos estão sem custo.

## 2. Escopo

**Dentro do escopo**
- `GET /dashboard/production-count` e os schemas da §5.
- O recorte do último fechamento completo e a leitura dele pelo relatório (§6.2).

**Fora do escopo**
- A conta do desvio, do rendimento baixo e da banda (Production 24) e a do relatório (Stock-Count 30 da CAL).
- O "não explicado", as "faltas estimadas" e o top 3 por insumo: saíram (decisões 23 e 108).
- A tela do relatório e a de Produções: existem; Production 25 acrescenta os filtros.
- Variação contra o ciclo anterior: só os quatro cards do topo (Dashboard 02).
- A pendência "Ciclo sem fechamento completo": é da Dashboard 06 (decisão 88).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/dashboard/schemas/production_count.py` | criar | Schemas da §5 |
| `backend/src/modules/dashboard/services/production_count.py` | criar | `get_production_count` (§6) |
| `backend/src/modules/dashboard/routers/production_count.py` | criar | `GET /dashboard/production-count` |
| `backend/src/modules/dashboard/router.py` | alterar | Incluir o roteador |
| `backend/src/modules/dashboard/constants.py` | alterar | `CLOSINGS_LOOKUP = 50` (a Dashboard 03 também o usa; o primeiro a ser implementado o cria) |
| `backend/src/modules/dashboard/README.md` | alterar | Linhas dos arquivos novos |
| `backend/tests/modules/dashboard/test_dashboard_production_count.py` | criar | Casos 1 a 22 (§10) |

Conferido (2026-12-07):
- Production 24: `get_yield_summary(session, ctx, *, start, end)` conta as ordens **concluídas** com `closed_at` em `[start, end)`; `start` e `end` precisam de fuso. Faixas: `total`, `below_planned`, `low` (estritamente abaixo de −20,00), `slightly_below` e `on_target`.
- `CountReportOut` (CAL) traz `execution`, `cut_at`, `completeness`, `missing_items`, `cycle: CycleOut | None`, `cycle_status` (`closed`, `incomplete`, `first_closing` ou `not_a_closing`) e `items` (`ReportItemOut`, com `cost_missing`). `CycleOut.parts.surpluses` é o R$ de sobras lançadas pelo ciclo, positivo (a conta do CMV subtrai).
- Stock-Count 33: `get_closings(limit)` devolve os fechamentos validados, o mais novo primeiro, com `complete`, `reversed` e `day`; `get_count_report` recusa contagem estornada (`COUNT_REVERSED`).

## 4. Contrato da API

| Rota | Papéis | Resposta |
|------|--------|----------|
| `GET /dashboard/production-count` | `admin` | `200` com `SuccessResponse[ProductionCountOut]` |

Sem parâmetros. Erros: `403 FORBIDDEN_ROLE`. Sem ciclo fechado ou sem fechamento completo não é erro (§5).

## 5. Schemas

```python
class YieldBlock(BaseModel):
    state: Literal["ready", "no_orders", "no_cycle"]  # no_orders: "Nenhuma ordem concluída no ciclo"; no_cycle: no closed cycle yet
    cycle: CycleRef | None                # the last closed cycle: "Ordens concluídas no ciclo · 23/11 a 29/11"
    total: int                            # completed orders in the cycle (the M)
    below_planned: int                    # the N: variance below zero
    low: int                              # variance below -20.00 ("Rendimento baixo")
    slightly_below: int                   # between -20.00 and zero, zero excluded
    on_target: int                        # zero or more
    # the shortcut "Ver na tabela de produções" uses cycle.from_at and cycle.to_at (Dashboard 01)

class ClosingSummary(BaseModel):
    execution_id: uuid.UUID
    code: str                             # "CT-0082"
    cut_at: datetime
    day: date                             # "29/11"

class ReliabilityBlock(BaseModel):
    state: Literal["ready", "no_closing"] # no_closing: no complete closing validated yet
    closing: ClosingSummary | None        # the newest complete, not reversed closing (decision 111)
    surplus_value: Decimal | None         # R$ "Sobras encontradas"; None when the closing ends no closed cycle (first closing or an incomplete one before it)
    counted_items: int                    # "Insumos contados no fechamento"
    cost_missing_items: int               # "Insumos sem custo (valem zero)"

class ProductionCountOut(BaseModel):
    generated_at: datetime
    yield_: YieldBlock                    # serialized as "yield"
    reliability: ReliabilityBlock
```

## 6. Especificação técnica

`get_production_count(session, ctx)` usa `load_cycles` (Dashboard 01 §6.1) e lê em sequência. Não commita; tudo isola por `ctx.company_id`.

### 6.1. Rendimento

`last = pick_cycle(loaded.summaries, None)`. Sem ciclo: `state = "no_cycle"`, `cycle` nulo e zeros, sem chamar a produção. Com ciclo: `summary = get_yield_summary(session, ctx, start=ref.from_at, end=ref.to_at)` (Dashboard 01 §5: `from_at = corte inicial + 1 µs`, `to_at = corte final + 1 µs`, que dão `(corte anterior, corte]`). O bloco copia `total`, `below_planned`, `low`, `slightly_below` e `on_target`; `state` é `no_orders` quando `total == 0`. A lista de Produções do atalho recebe `closed_from = cycle.from_at`, `closed_to = cycle.to_at`, `status=completed` e, para "N de M", `yield=below_planned`, e devolve exatamente a população do contador (decisão 11 do acordo).

### 6.2. Confiabilidade

1. `closings = get_closings(session, ctx, limit=CLOSINGS_LOOKUP)`; `closing = ` o primeiro com `complete` verdadeiro e `reversed` falso. Nenhum: `state = "no_closing"`, `closing` nulo, `surplus_value` nulo e zeros.
2. `report = get_count_report(session, ctx, closing.execution_id)`.
3. `counted_items = len(report.items)`; `cost_missing_items = count(item.cost_missing)`.
4. `surplus_value = report.cycle.parts.surpluses` quando `report.cycle` existe (`cycle_status == "closed"`); senão `None`. Sobras que a contagem **manteve** sem lançar não estão em `parts.surpluses` e portanto não entram (decisão 110; o frame diz "Sobras mantidas na contagem não entram neste valor").
5. `closing` traz `execution_id`, `code`, `cut_at` e `day`.

O fechamento usado **não** é o último fechamento, e sim o último **completo**: se o mais novo é incompleto, o card segue no completo anterior e a Dashboard 06 avisa o incompleto (decisão 88). Se o fechamento for estornado entre as duas leituras, `get_count_report` levanta `COUNT_REVERSED` (`409`) e a seção falha sozinha (D3).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | As sobras vêm de `parts.surpluses` do ciclo do fechamento, não do `unexplained_value` dos itens | O relatório só compara itens com vendas, e as vendas estão desligadas (decisão 108); `parts.surpluses` é a mesma sobra que entra na conta do CMV, então o card e o CMV não divergem |
| D2 | A contagem usada é o fechamento completo mais novo e não estornado; sem ele, `no_closing` | Decisões 111 e 22: uma contagem parcial ou um fechamento incompleto tomaria o card com a cobertura de poucos insumos |
| D3 | `COUNT_REVERSED` entre as duas leituras falha a seção | A janela de corrida é de milissegundos e o frontend refaz a leitura; tratar na rota complicaria sem ganho |
| D4 | `counted_items` é o número de itens do relatório | É o que o frame D1 chama "Insumos contados no fechamento" (148 nos dados fictícios) |
| D5 | O rendimento usa os instantes `from_at` e `to_at` da Dashboard 01 | O atalho precisa dos mesmos instantes do contador, e o frontend não recalcula o dia operacional (Dashboard 01 D6) |
| D6 | Itens sem custo valem zero e só entram em `cost_missing_items` | O relatório já os valoriza em zero; o card avisa quantos são |

## 8. Ajustes em outras specs

- **Dashboard 01:** nenhuma; a rota usa `load_cycles` e `pick_cycle` como estão.
- **Dashboard 11:** o card da confiabilidade mostra o fechamento do ciclo, as sobras, os dois contadores e o atalho "Ver relatório da contagem ›" (o relatório do fechamento, `closing.execution_id`).
- **Acordo, decisões 22, 54 e 65:** o "não explicado" e a "última contagem completa ou última validada" não valem mais para o painel (decisões 108 e 111).

## 9. Critérios de aceite

- [x] O contador "N de M" e as três faixas somam `total`, e a lista de Produções dos atalhos abre com a mesma população, na janela do ciclo.
- [x] A confiabilidade mostra o fechamento completo e não estornado mais novo; parcial, incompleto e estornado não a mudam.
- [x] `surplus_value` é igual a `parts.surpluses` do ciclo do fechamento e não conta sobras mantidas.
- [x] Sem ciclo fechado: `yield.state == "no_cycle"`; sem fechamento completo: `reliability.state == "no_closing"`; sem ordem: `no_orders`.
- [x] Nada de outra empresa entra; estoquista e cozinheiro recebem `403 FORBIDDEN_ROLE`.
- [x] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/dashboard/test_dashboard_production_count.py`**

1. Admin: `200`; estoquista e cozinheiro `403 FORBIDDEN_ROLE`; sem token `401`; `Cache-Control: no-store`.
2. Rendimento: ordens com −30, −10 e +5 concluídas no ciclo: `total == 3`, `low == 1`, `slightly_below == 1`, `on_target == 1`, `below_planned == 2`.
3. Desvio −20,00 cai em `slightly_below`; −20,01 em `low`; 0,00 em `on_target`.
4. Ordem cancelada, pendente e concluída fora do ciclo não contam.
5. `state == no_orders` sem ordem concluída; `yield.cycle` é o último ciclo com `from_at` e `to_at`.
6. Abrir a lista de Produções com `closed_from = cycle.from_at`, `closed_to = cycle.to_at`, `status=completed` e `yield=below_planned`: o total é igual a `below_planned`; com `yield=low`, a `low`.
7. Ordem concluída exatamente no corte final entra no ciclo; no corte inicial, não (borda `(corte anterior, corte]`).
8. Sem ciclo fechado: `yield.state == "no_cycle"` e a produção não é consultada.
9. Sem nenhum fechamento: `reliability.state == "no_closing"`, `closing` nulo, `surplus_value` nulo e zeros.
10. Fechamento completo: `closing` traz código, dia e corte; `counted_items` é o número de itens do relatório.
11. Fechamento completo seguido de um incompleto mais novo: o card segue no completo.
12. Fechamento completo seguido de uma contagem parcial: o card não muda.
13. Fechamento completo estornado some e o card passa ao completo anterior; estornar o único leva a `no_closing`.
14. `surplus_value` é igual a `parts.surpluses` do ciclo; uma sobra mantida na contagem sem lançamento não entra.
15. Primeiro fechamento (`cycle_status == "first_closing"`) ou fechamento depois de um incompleto: `state == ready`, `surplus_value` nulo.
16. `cost_missing_items` conta os itens com custo ausente; o valor deles é zero e não soma em `surplus_value`.
17. Contagem em andamento ou só enviada (não validada) não é usada.
18. A resposta serializa o bloco de rendimento sob a chave `yield`.
19. `COUNT_REVERSED` levantado pelo relatório entre as leituras propaga `409` (D3).
20. Empresa B com ordens e contagens não aparece em nenhum bloco.
21. Número de consultas limitado (ciclos, fechamentos, rendimento, relatório), sem laço por ordem ou por insumo além do que o relatório já faz.
22. Nenhuma escrita acontece na rota.

## 11. Perguntas

| # | Pergunta | Recomendação |
|---|----------|--------------|
| P1 | O número "Insumos contados no fechamento" é o total de itens do relatório (D4)? Se o relatório trouxer só os itens com linha no ciclo, o número pode ser menor que os itens da contagem | **Sim, é o que o relatório devolve.** Conferir contra uma contagem real na implementação; se divergir, o número sai de `missing_items` e da lista da contagem |
| P2 | Quando o fechamento completo não termina um ciclo (`surplus_value` nulo), o card mostra "—" em "Sobras encontradas" | **Sim**: o frame não mostra o caso; um traço com o rótulo "Sem ciclo para comparar" evita um zero que enganaria |

> **Perguntas decididas em 2026-12-07:** o usuário aceitou as recomendações da tabela acima; elas valem como decisões 125 a 136 do acordo (§O).
