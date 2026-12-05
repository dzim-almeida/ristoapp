# Dashboard 05 — Produção e contagem: `GET /dashboard/production-count`

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (escrita em 2026-12-03) |
| Camada       | Backend (FastAPI) |
| Dependências | Dashboard 01 (período e instantes); Production 22 (`get_yield_summary`); Stock-Count 29 (`get_recent_counts`, `get_count_report`) |
| Bloqueia     | Dashboard 11 |
| Referência   | [Acordo do dashboard](../../docs/dashboard/ACORDO.md) decisões 21 a 25, 42, 46, 47, 49 e 65; mapa dos campos: "Desvio de rendimento" e "Confiabilidade do estoque"; Figma P1 `1677:1513`, P2 `1702:1293`, R3 `1704:1349` |

---

## 1. Objetivo

A seção "Produção e contagem" tem dois cards com tempos diferentes. **"Desvio de rendimento"** segue o seletor: "N de M ordens renderam menos que o planejado", com a barra de três faixas (decisão 46). **"Confiabilidade do estoque"** usa a **última contagem completa validada**, fora do seletor (decisão 22; sem nenhuma completa, a última validada): o "não explicado" em R$, as "sobras encontradas", a cobertura ("N de M insumos com comparação") e os 3 insumos de maior valor (decisões 21 e 47). A rota junta as duas leituras e as regras de soma que o painel define.

## 2. Escopo

**Dentro do escopo**
- `GET /dashboard/production-count` com o período e os schemas da §5.
- A definição de "não explicado" e de "sobras" em R$ (§6.2).

**Fora do escopo**
- A conta do desvio, do rendimento baixo, da banda e do não explicado por insumo (Production 22; Stock-Count 18).
- A tela do relatório e a de Produções (existem; Production 23 acrescenta os filtros).
- "Faltas estimadas" e a acuracidade: saíram do painel (decisão 23); a acuracidade segue na tela de resultado da contagem (F8).
- Variação contra o período anterior (a decisão 41 vale só para os quatro cards do topo).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/dashboard/schemas/production_count.py` | criar | Schemas da §5 |
| `backend/src/modules/dashboard/services/production_count.py` | criar | `get_production_count` (§6) |
| `backend/src/modules/dashboard/routers/production_count.py` | criar | `GET /dashboard/production-count` |
| `backend/src/modules/dashboard/router.py` | alterar | Incluir o roteador |
| `backend/src/modules/dashboard/README.md` | alterar | Linhas dos arquivos novos |
| `backend/tests/modules/dashboard/test_production_count.py` | criar | Casos 1 a 28 (§10) |

Conferido no código (2026-12-03):
- `ReportItemOut` (Stock-Count 18) traz `unexplained_value` (R$, **positivo** quando saiu mais do que o explicado e **negativo** quando saiu menos: `real − (estimado + perdas + vendido)`), `unexplained_percent`, `band`, `judged` (falso: uso direto sem vendas para comparar, decisão 118 da contagem), `use` (`direct`, `sub_recipe_only` ou `None`) e `cost_missing` (custo zero, valor zero). O relatório só traz os insumos contados com janela (`marked_at` e `ledger_marker_end`).
- `CountRef` (Stock-Count 29) traz `execution_id`, `code`, `cut_at`, `completeness` (`complete` ou `partial`) e `missing_items`; `get_recent_counts(limit=1)` dá a última contagem validada não estornada; com `complete_only=True`, a última completa.
- `get_count_report` recusa contagem estornada (`COUNT_REVERSED`) e não concluída; a contagem de `get_recent_counts` não é nenhuma das duas.
- `get_yield_summary(start, end)` (Production 22) conta as ordens **concluídas** com `closed_at` em `[start, end)`.

## 4. Contrato da API

| Rota | Papéis | Resposta |
|------|--------|----------|
| `GET /dashboard/production-count` | `admin` | `200` com `SuccessResponse[ProductionCountOut]` |

Query: a do período (Dashboard 01 §4), que só o rendimento usa. Erros: `403 FORBIDDEN_ROLE`, `422 DASHBOARD_PERIOD_INVALID`.

## 5. Schemas

```python
class YieldBlock(BaseModel):
    state: Literal["ready", "no_orders"]  # no_orders: "Nenhuma ordem concluída" (mapa)
    total: int                            # completed orders in the period (the M)
    below_planned: int                    # the N: variance below zero
    low: int                              # variance below -20.00 ("Rendimento baixo")
    slightly_below: int                   # between -20.00 and zero, zero excluded
    on_target: int                        # zero or more
    closed_from: datetime                 # = period.start_at: the shortcut "Ver na tabela de produções" uses it
    closed_to: datetime                   # = period.end_at, excluded

class CountSummary(BaseModel):
    execution_id: uuid.UUID
    code: str
    cut_at: datetime
    completeness: Literal["complete", "partial"]
    missing_items: int                    # only with "partial": "faltam N insumos"

class UnexplainedItem(BaseModel):
    stock_item_id: uuid.UUID
    name: str
    unit: str
    unexplained_value: Decimal            # R$, above zero
    unexplained_percent: Decimal | None
    band: Literal["green", "amber", "red"] | None

class ReliabilityBlock(BaseModel):
    state: Literal["ready", "no_count"]   # no_count: "Nenhuma contagem validada"
    count: CountSummary | None
    unexplained_value: Decimal            # R$: what left the stock without orders, sales or declared losses explaining it
    surplus_value: Decimal                # R$: "Sobras encontradas"
    compared_items: int                   # items with a comparison (judged)
    total_items: int                      # items of the report
    direct_without_sales: int             # direct-use items with no sales to compare ("sem vendas para comparar")
    cost_missing_items: int               # items with no cost: counted as zero
    top: list[UnexplainedItem]            # the 3 with the highest unexplained value

class ProductionCountOut(BaseModel):
    generated_at: datetime
    period: PeriodOut
    uses_sales: bool
    yield_: YieldBlock                    # serialized as "yield"
    reliability: ReliabilityBlock
```

## 6. Especificação técnica

`get_production_count(session, ctx, query)` usa `load_period` (Dashboard 01) e lê em sequência.

### 6.1. Rendimento

`summary = get_yield_summary(session, ctx, start=period.start_at, end=period.end_at)`. O bloco copia `total`, `below_planned`, `low`, `slightly_below` e `on_target`; `state` é `no_orders` quando `total == 0`. `closed_from` e `closed_to` são `period.start_at` e `period.end_at`: a lista de Produções do atalho recebe `closed_from`, `closed_to`, `status=completed` e, para "N de M", `yield=below_planned`, e devolve **a mesma população** do contador (Production 22 §6.2; decisão 11 do acordo). Só ordens concluídas contam; a perda das canceladas está em "Perdas declaradas" (decisão 25).

### 6.2. Confiabilidade

1. `counts = get_recent_counts(session, ctx, limit=1, complete_only=True)`. Vazio: a mesma leitura com `complete_only=False` (empresa que ainda não fez uma contagem completa). Vazio de novo: `state = no_count`, zeros e `top = []`.
2. Senão, `report = get_count_report(session, ctx, counts[0].execution_id)`.
3. Sobre `report.items`:
   - `compared_items`: itens com `judged` verdadeiro **e** `unexplained_value` não nulo.
   - `total_items`: todos os itens do relatório.
   - **`unexplained_value`**: soma dos `unexplained_value` **positivos** dos itens comparados (saiu mais do que as ordens, as vendas e as perdas explicam). Nunca é negativo.
   - **`surplus_value`**: soma dos valores **absolutos** dos `unexplained_value` **negativos** dos itens comparados (sobrou mais do que o esperado). Os dois números não se compensam: um insumo que sobrou não "paga" outro que faltou.
   - `direct_without_sales`: itens com `use == "direct"` e `judged` falso (decisões 23 e 47).
   - `cost_missing_items`: itens com `cost_missing` (o valor deles vem como zero e não entra em nenhuma soma).
   - `top`: os 3 itens comparados de maior `unexplained_value` **positivo**, por valor decrescente, depois nome sem acento e id; menos de 3 quando não há tantos.
4. `count` traz `execution_id`, `code`, `cut_at`, `completeness` e `missing_items` da `CountRef` (a marca "completa" ou "parcial: faltam N insumos", decisão 22).

O relatório de uma contagem completa compara desde a completa anterior, somando as conferências parciais do meio (Stock-Count 31 §6.6): o card mostra esse trecho inteiro sem conta própria.

Contagem estornada **sai** do cálculo porque `get_recent_counts` já a exclui, e o card volta para a anterior pela mesma regra (decisão 22). Se a contagem for estornada **entre** as duas leituras, `get_count_report` levanta `COUNT_REVERSED` (`409`) e a seção falha sozinha; o frontend refaz a leitura (D4).

Valores em R$ com 2 casas, meio para cima (o relatório já os entrega arredondados; as somas não re-arredondam além disso).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | "Não explicado" soma só os positivos e "Sobras" só os negativos, sem compensar | O relatório dá o `unexplained_value` com sinal; somar tudo esconderia uma falta com uma sobra do mesmo tamanho. A decisão 23 pede o "não explicado" e as "sobras" como números separados. Confirmado pelo usuário em 2026-12-04 (acordo, decisão 54) |
| D2 | A contagem usada é a última **completa**; a parcial só quando não há completa | Decisões 22 e 65: uma conferência de alguns insumos tomaria o card com a cobertura de poucos |
| D3 | `compared_items` conta `judged` com valor | É a cobertura "N de M insumos com comparação" (decisão 21); o uso direto sem vendas fica em `direct_without_sales` |
| D4 | `COUNT_REVERSED` entre as duas leituras falha a seção | A janela de corrida é de milissegundos, estornar é raro e o frontend já refaz a leitura; tratar dentro da rota complicaria sem ganho |
| D5 | O bloco de rendimento devolve `closed_from` e `closed_to` | O atalho precisa dos mesmos instantes do contador; o frontend não deve recalcular o dia operacional (Dashboard 01 D2) |
| D6 | Itens sem custo valem zero e entram só em `cost_missing_items` | O relatório já os valoriza em zero; o card avisa quantos são em vez de esconder |

## 8. Ajustes em outras specs

- Nenhuma nota de revisão em spec concluída.
- Acordo: a decisão 54 diz como "não explicado" e "sobras" são somados (D1).
- O relatório da contagem passa à mesma regra (Stock-Count 30), para o "Ver relatório" abrir o mesmo número.

## 9. Critérios de aceite

- [ ] O contador "N de M" e as três faixas somam `total`, e a lista de Produções dos atalhos abre com a mesma população.
- [ ] "Não explicado" e "sobras" saem do relatório da última contagem completa validada, separados, e a cobertura mostra "N de M".
- [ ] Uma parcial mais nova que a última completa não muda o card; sem completa, a parcial vem com `completeness == "partial"` e `missing_items`; contagem estornada some e a anterior assume.
- [ ] Sem contagem validada, `state == no_count`; sem ordem concluída, `state == no_orders`.
- [ ] O uso direto sem vendas aparece em `direct_without_sales` e fora das somas.
- [ ] Nada de outra empresa entra; estoquista e cozinheiro recebem `403 FORBIDDEN_ROLE`.
- [ ] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/dashboard/test_production_count.py`**

1. Admin: `200`; estoquista e cozinheiro `403 FORBIDDEN_ROLE`; sem token `401`; `Cache-Control: no-store`.
2. Rendimento: ordens com −30, −10 e +5 no período: `total == 3`, `low == 1`, `slightly_below == 1`, `on_target == 1`, `below_planned == 2`.
3. Desvio −20,00 cai em `slightly_below`; −20,01 em `low`; 0,00 em `on_target`.
4. Ordem cancelada, pendente e concluída fora do período não contam.
5. `state == no_orders` sem ordem concluída; `closed_from` e `closed_to` são os instantes do período.
6. Abrir a lista de Produções com `closed_from`, `closed_to`, `status=completed`, `yield=below_planned`: o total é igual a `below_planned` do bloco; com `yield=low`, igual a `low`.
7. Ordem fechada às 03:59 locais do dia seguinte ao fim do período conta no período; às 04:00, não (virada do dia operacional).
8. Sem contagem validada: `reliability.state == no_count`, zeros, `top == []`, `count` nulo.
9. Última contagem completa: `count.completeness == "complete"`, `missing_items == 0`.
10. Completa seguida de uma parcial mais nova: o card segue na completa. Só parciais: a mais nova, com `completeness == "partial"` e `missing_items` do relatório.
11. Contagem completa estornada some e o card passa à completa anterior (sem outra completa, à última validada); estornar a única leva a `no_count`.
12. Contagem em andamento ou só enviada (não validada) não é usada.
13. `unexplained_value` soma só os positivos dos itens comparados; `surplus_value` soma o absoluto dos negativos; um item que sobrou não reduz o não explicado.
14. Item de uso direto sem vendas (`judged` falso): conta em `direct_without_sales`, fora de `compared_items` e das somas.
15. `compared_items` e `total_items` batem com o relatório (`judged` com valor / todos os itens).
16. `top` traz os 3 maiores positivos, em ordem, desempatando por nome e id; com menos de 3, traz os que há; com todos zero ou negativos, `top == []`.
17. Item sem custo vale zero, conta em `cost_missing_items` e não entra em `top`.
18. Item sem janela (contagem antiga sem marcador) fica fora do relatório e, portanto, fora de `total_items`.
19. O card da confiabilidade não muda quando o período muda; o do rendimento muda.
20. `uses_sales` falso: o card segue com o uso direto em `direct_without_sales`; nenhum insumo vira "não explicado" por falta de venda.
21. Os números de `reliability` são iguais aos do corpo de `GET /stock-count/executions/{id}/report` somados à mão sobre a mesma contagem.
22. Período `custom` inválido: `422 DASHBOARD_PERIOD_INVALID` (a rota inteira, porque o período é resolvido antes das duas leituras).
23. Período parcial: o rendimento conta até agora.
24. Empresa B com ordens e contagens não aparece em nenhum bloco.
25. `COUNT_REVERSED` levantado pelo relatório entre as leituras propaga `409` (D4).
26. Número de consultas limitado (rendimento, contagem recente, relatório), sem laço por ordem ou por insumo além do que o relatório já faz.
27. Nenhuma escrita acontece na rota.
28. A resposta serializa o bloco de rendimento sob a chave `yield`.
