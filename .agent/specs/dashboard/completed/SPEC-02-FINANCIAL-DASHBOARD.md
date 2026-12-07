# Dashboard 02 — Visão financeira: `GET /dashboard/financial`

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07) |
| Camada       | Backend (FastAPI) |
| Dependências | Dashboard 01 (`load_cycles`, `pick_cycle`, `CycleRef`); Stock-Count 33 (`CycleSummary`, `get_closings`); Inventory 45 (`get_loss_totals`) |
| Bloqueia     | Dashboard 08, Dashboard 13 (reaproveita `Variation`) |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 4, 81, 84, 85, 87, 88, 94, 95, 97, 98, 102 a 106, 112, 117, 120 e 121; [situação de 07/12](../../../docs/dashboard/SITUACAO-2026-12-07.md); frames D1 (`1913:1251`), S2 (`1927:1264`), S3 (`1927:1453`) e S7 (`1931:1938`) do Figma `uQ1EIUdvEy6pG1Uu570cXb` |

> **Revisão 3 (2026-12-07) — reescrita pelo ciclo fechado (acordo, decisões 79 a 124):** era "Visão financeira" por período de dias, com CMV Real × Teórico, selo, posição do estoque por instante (Inventory 38), perdas declaradas por `occurred_at` (Inventory 39 de 05/12) e compras pelo livro. Nada disso existe mais. Agora: o CMV do ciclo é o `total` do contrato da contagem (decisão 81); o estoque no fim é o `closing_value` (S1); as compras são as do ciclo **sem os saldos iniciais** (decisão 98); as perdas vêm do livro pela Inventory 45; não há Teórico, diferença, `%` do CMV, selo nem `uses_sales` (decisões 82, 93 e 123). O texto anterior está no git: `git show 2f074a4:.agent/specs/dashboard/SPEC-02-FINANCIAL-DASHBOARD.md`. As Revisões 1 e 2 dele (decisões 58 a 61) ficam no histórico.

> **Revisão 4 (2026-12-07) — implementação (B5 do roteiro):** (1) **Ciclo pedido sem ciclo fechado:** `pick_cycle` (Dashboard 01) passou a levantar `404 DASHBOARD_CYCLE_NOT_FOUND` quando recebe um id e a lista está vazia, e `get_financial` valida `cmv_cycle` e `losses_cycle` antes de responder `no_cycle`; só sem id e sem ciclo a resposta é `200` com `state = "no_cycle"`. O `pick_cycle` ganhou o parâmetro `field` (o campo do `404`). (2) **Validador no schema:** `TopCard` e `CmvBlock` recusam por `model_validator` que `variation` e `no_comparison` venham juntos ou ambos nulos. (3) **Casos 29 e 31:** a contagem de consultas é um teto (40) e a conferência é que nenhuma consulta escreve (`INSERT`, `UPDATE`, `DELETE`); os números exatos dependem das consultas por ciclo do `stock_count`. (4) **Caso 21** cobre o `not_adjacent` com cinco fechamentos (um incompleto no meio); o "nono ciclo como anterior do oitavo" é o caso 5 da Dashboard 01 (puro). (5) A perda `Validade vencida` (descarte) não é estornável; os casos de revisão usam perdas digitadas.

> **Frame que vale (decisão 112, regra de divergência da situação):** os frames D1, S2, S3 e S7 aplicam as decisões 102 a 121 e decidem o que a spec antiga deixava em aberto: **o filtro é por card** (o rodapé do S7 diz "Escolher outro ciclo muda só este card; os demais cards financeiros ficam no último ciclo"), os quatro cards do topo ficam sempre no último ciclo, o cinza das variações não depende de tom, e o estoque "Hoje" mora na seção de estoque (Dashboard 03), não aqui.

---

## 1. Objetivo

Entregar numa só rota, que falha sozinha (decisão 37), os números da seção "Visão financeira":

1. Os **quatro cards do topo**, sempre no último ciclo fechado: CMV do período, Estoque no fim, Compras recebidas e Perdas declaradas, cada um com a variação contra o ciclo anterior (decisão 87).
2. O card **"CMV do período"**, que o usuário pode trocar de ciclo (menu de até 8 ciclos): o CMV Real, o ciclo anterior, "como o CMV foi calculado" (saldo inicial + compras − saldo final), o selo "revisado em" e o caminho do relatório do ciclo.
3. O card **"Perdas por causa"**, que tem o próprio menu de ciclos: o total e a divisão pelas seis causas da decisão 106, com as perdas antigas "sem valor" à parte.

## 2. Escopo

**Dentro do escopo**
- A rota, a query e os schemas da §4 e §5.
- A variação de cada card (§6.2).
- Ler o ciclo escolhido e o anterior de `get_recent_cycles` (pela Dashboard 01), as perdas de `get_loss_totals` e o último fechamento de `get_closings`.

**Fora do escopo**
- O Teórico, a diferença, o `CMV %`, o selo Exato, Rateado ou Estimado e o convite "Consultar vendas" (decisões 81, 82 e 93).
- O estoque de hoje, o valor por categoria e o abaixo do mínimo (Dashboard 03).
- As maiores compras, que têm o menu e a rota próprios (Dashboard 06).
- A evolução por ciclo (Dashboard 13).
- O número de contagens parciais do ciclo (`partial_counts`, decisão 89): o frame D1 não o desenha (P1).
- Qualquer mudança na conta do ciclo, nas revisões ou nas perdas: são dos contratos dos outros módulos.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/dashboard/schemas/common.py` | criar | `Direction`, `NoComparison`, `Variation` e `RevisionNote` (§5; a Dashboard 13 reaproveita) |
| `backend/src/modules/dashboard/schemas/financial.py` | criar | `FinancialQuery` e os schemas da §5 |
| `backend/src/modules/dashboard/services/variation.py` | criar | `make_variation` e `revision_note` (§6.2 e §6.4; a Dashboard 13 reaproveita) |
| `backend/src/modules/dashboard/services/financial.py` | criar | `get_financial` (§6) |
| `backend/src/modules/dashboard/routers/financial.py` | criar | `GET /dashboard/financial` |
| `backend/src/modules/dashboard/router.py` | alterar | Incluir o roteador novo |
| `backend/src/modules/dashboard/README.md` | alterar | Linhas dos arquivos novos |
| `backend/tests/modules/dashboard/test_dashboard_variation.py` | criar | Casos 1 a 9 (§10) |
| `backend/tests/modules/dashboard/test_dashboard_financial.py` | criar | Casos 10 a 32 (§10) |

Conferido (2026-12-07): a Stock-Count 33 devolve `CycleSummary(cycle, purchases_value, initial_balances_value)` e `CycleOut` com `total`, `opening_value`, `entries_value`, `closing_value`, `parts.losses`, `revisions` (mais antiga primeiro) e `start` e `end` com `execution`, `cut_at` e `day`. A Inventory 45 devolve `LossTotals(total_value, without_value_count, by_category)` para a janela `(after, until]`, e `total_value` é igual a `CyclePartsOut.losses` da mesma janela. Nenhum arquivo de outro módulo muda nesta spec.

## 4. Contrato da API

| Rota | Papéis | Resposta |
|------|--------|----------|
| `GET /dashboard/financial` | `admin` | `200` com `SuccessResponse[FinancialOut]` |

**Query** (`FinancialQuery`, `extra="forbid"`, os dois opcionais):

| Parâmetro | Tipo | Regra |
|-----------|------|-------|
| `cmv_cycle` | uuid | O `CycleRef.execution_id` do ciclo do card "CMV do período". Sem ele, o último ciclo |
| `losses_cycle` | uuid | O mesmo, para o card "Perdas por causa" |

Os quatro cards do topo **não** têm parâmetro: ficam no último ciclo (decisão 121).

**Erros:** `403 FORBIDDEN_ROLE`; `404 DASHBOARD_CYCLE_NOT_FOUND` com `field` `cmv_cycle` ou `losses_cycle` (decisão 124); `422 VALIDATION_ERROR` para campo desconhecido ou uuid inválido. Sem ciclo fechado **não é erro**: `200` com `state = "no_cycle"` (frame S2).

## 5. Schemas

```python
class Direction(StrEnum): UP = "up"; DOWN = "down"; FLAT = "flat"

class NoComparison(StrEnum):
    FIRST_CYCLE = "first_cycle"        # no older closed cycle: "Sem comparação · primeiro ciclo" (decision 87)
    NOT_ADJACENT = "not_adjacent"      # an incomplete closing sits between the two (P4 of Stock-Count 33)
    WITHOUT_VALUE = "without_value"    # losses: an old declaration without a cost in either cycle (decision 104)

class Variation(BaseModel):
    previous: Decimal                  # R$ of the previous cycle, 2 places
    change_percent: Decimal | None     # (current - previous) / |previous| x 100, 1 place; None when previous is zero
    difference: Decimal | None         # current - previous, R$; only when previous is zero (decision 4)
    direction: Direction               # of the R$ value

class TopCard(BaseModel):
    value: Decimal                     # R$, 2 places
    variation: Variation | None
    no_comparison: NoComparison | None # set exactly when variation is None

class LossesTopCard(TopCard):
    without_value_count: int           # old declarations without a cost, left out of the value (decision 104)

class TopCards(BaseModel):
    cycle: CycleRef                    # the last closed cycle: every top card is about it
    cmv: TopCard
    stock_end: TopCard                 # closing_value of the cycle
    purchases: TopCard                 # purchases only, not the initial balances (decision 98)
    losses: LossesTopCard

class CmvCalculation(BaseModel):       # "Como o CMV foi calculado": opening + purchases (+ initial balances) - closing = CMV
    opening_value: Decimal
    purchases_value: Decimal
    initial_balances_value: Decimal    # zero in nearly every cycle; the screen draws the term only when above zero (P2)
    closing_value: Decimal

class RevisionNote(BaseModel):         # the newest revision of the cycle (decision 84)
    at: datetime
    reason: str | None
    count: int                         # how many revisions the cycle has

class CmvBlock(BaseModel):
    cycle: CycleRef                    # the cycle shown: the chosen one or the last
    is_last_cycle: bool                # for the "Último ciclo" label
    value: Decimal                     # CycleOut.total, may be negative (a surplus)
    previous_value: Decimal | None     # CMV of the adjacent previous cycle: "ciclo anterior: R$ 12.800,00"
    variation: Variation | None
    no_comparison: NoComparison | None
    calculation: CmvCalculation
    revision: RevisionNote | None

class LossCategoryOut(BaseModel):
    category: str                      # LossCategory value of the inventory (decision 106)
    value: Decimal
    lines: int
    without_value_count: int

class LossesBlock(BaseModel):
    cycle: CycleRef
    is_last_cycle: bool
    total_value: Decimal
    without_value_count: int           # "2 perdas antigas, sem valor, ficam fora do total"
    by_category: list[LossCategoryOut] # the inventory's order: highest value first

class OpenClosing(BaseModel):          # the newest validated closing is incomplete (frame S3)
    execution_id: uuid.UUID
    missing_items: int

class FinancialOut(BaseModel):
    generated_at: datetime
    state: Literal["ready", "no_cycle"]
    top: TopCards | None               # None with no_cycle
    cmv: CmvBlock | None
    losses: LossesBlock | None
    incomplete_closing: OpenClosing | None  # "Faltam 12 insumos no fechamento" under the top CMV (S3)
```

## 6. Especificação técnica

`get_financial(session, ctx, query)` roda as leituras **em sequência na mesma sessão** (`AsyncSession` não é concorrente) e não commita. Nada recebe empresa do cliente; tudo isola por `ctx.company_id`.

### 6.1. Passos

1. `loaded = await load_cycles(session, ctx)` (Dashboard 01 §6.1). Sem `summaries`: `state = "no_cycle"`, `top`, `cmv` e `losses` nulos, e o `incomplete_closing` do §6.5 se houver. Nenhuma leitura de perdas.
2. `last = pick_cycle(loaded.summaries, None)`, `cmv_pick = pick_cycle(..., query.cmv_cycle)` e `losses_pick = pick_cycle(..., query.losses_cycle)`. Cada um levanta `DASHBOARD_CYCLE_NOT_FOUND` com o próprio campo (D1).
3. Perdas: `get_loss_totals(after=cycle.start.cut_at, until=cycle.end.cut_at)` para cada ciclo **distinto** de que se precisa: o último e o anterior a ele (variação do topo) e o do card de perdas. Quando dois são o mesmo ciclo, lê uma vez (D5).
4. Monta `top`, `cmv`, `losses` e `incomplete_closing`.

### 6.2. Variação (`make_variation`)

```python
def make_variation(current: Decimal, previous: Decimal) -> Variation: ...
```

- `direction`: `up`, `down` ou `flat` pelo sinal de `current − previous`.
- `change_percent = round_half_up((current − previous) / abs(previous) × 100, 1)`; com `previous == 0`, `None`, e `difference = current − previous` com 2 casas (decisão 4). O módulo `abs` cobre o CMV anterior negativo (sobra, T8 da contagem).
- Sem tom: o CMV não tem `%` para julgar (decisão 82) e o frame mostra todas as variações em cinza (D2).
- `no_comparison` nunca vem junto de `variation`. Sem ciclo anterior: `variation = None` e `FIRST_CYCLE` (nenhum ciclo mais antigo na lista lida) ou `NOT_ADJACENT` (a Dashboard 01 devolveu `previous = None` com um mais antigo na lista). Perdas: `WITHOUT_VALUE` quando o ciclo **ou** o anterior tem `without_value_count > 0` (a soma está incompleta; frame D1: "Sem comparação · 2 sem valor"); vale antes dos outros dois.

### 6.3. Os quatro cards do topo

`cycle` é o último ciclo; `previous` é o dele (`pick_cycle`).

| Card | Valor | Anterior |
|------|-------|----------|
| `cmv` | `cycle.total` | `previous.cycle.total` |
| `stock_end` | `cycle.closing_value` (S1) | `previous.cycle.closing_value` |
| `purchases` | `purchases_value` do `CycleSummary` | `previous.purchases_value` |
| `losses` | `LossTotals.total_value` | o do ciclo anterior |

O estoque no fim do ciclo é sempre o S1 do ciclo, sem leitura de posição (decisão 81). O valor de hoje não está aqui (Dashboard 03).

### 6.4. O card "CMV do período" e o de perdas

- `cmv.cycle` é o ciclo de `cmv_pick`; `is_last_cycle` é `cmv_pick.summary is last.summary`. `value = cycle.total`; `previous_value = previous.cycle.total` (nulo sem vizinho); `variation` como o §6.2.
- `calculation`: `opening_value`, `purchases_value`, `initial_balances_value`, `closing_value` do `CycleSummary`. A soma `opening + purchases + initial_balances − closing` é exatamente `value` (D3).
- `revision`: a última de `cycle.revisions` (a lista vem da mais antiga para a mais nova): `at`, `reason` e `count`. Sem revisão, nulo. O selo some quando o ciclo sai dos últimos 8, porque a rota só devolve esses (decisão 94).
- `losses`: `LossTotals` do ciclo de `losses_pick`, com `by_category` na ordem do contrato.

### 6.5. Fechamento incompleto (frame S3)

`closings = get_closings(limit=1)`. Se o mais novo é `complete` falso e `reversed` falso, `incomplete_closing = OpenClosing(execution_id, missing_items)`. Vale também no estado `no_cycle`. Não muda nenhum número: o topo continua no último ciclo fechado e a tela só acrescenta "Faltam N insumos no fechamento" no lugar da variação do CMV.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Dois parâmetros, `cmv_cycle` e `losses_cycle`, em vez de um `cycle` | O frame S7 diz que escolher outro ciclo muda só um card, e o card de perdas tem o próprio menu. A Dashboard 01 `CycleQuery` fica para a rota das maiores compras (Dashboard 06) |
| D2 | A variação não tem tom (cor) | A decisão 41 colocava a cor no CMV %, que a decisão 82 suspendeu; sem faturamento o aumento do CMV não é bom nem ruim por si. O frame D1 mostra todas em cinza |
| D3 | O cálculo traz os saldos iniciais num campo à parte | `entries_value` da contagem soma compras e saldos (decisão 98); sem o termo a conta do frame não fecharia no ciclo que tem saldo inicial. Quase sempre é zero |
| D4 | O estoque no fim do topo é o S1 do último ciclo e o "Hoje" não está aqui | Frame D1: o estoque de hoje é o card "Valor em estoque · Hoje" da seção de estoque; a decisão 95 se cumpre com os dois cards em seções diferentes |
| D5 | Perdas lidas uma vez por ciclo distinto | No caso comum os três usos caem no último ciclo e no anterior: duas leituras, não cinco |
| D6 | `previous_value` e `variation` do card do CMV usam o vizinho do ciclo **escolhido**, não o do último | "ciclo anterior: R$ 12.800,00" é o do ciclo mostrado |
| D7 | Perdas do topo e da divisão por causa vêm da mesma função do inventário | O total é igual a `parts.losses` do ciclo (Inventory 45) e à soma das linhas `waste` que o atalho abre (decisão 105) |

## 8. Ajustes em outras specs

- **Dashboard 01:** o `SelectedCycle` ganha o motivo da falta de ciclo anterior (`no_previous`: `first_cycle` ou `not_adjacent`) e o `CycleRef` ganha `revised_at`, para o menu (S7) mostrar o selo "revisado em" sem ler a Dashboard 02. Notas na Dashboard 01.
- **Dashboard 06:** reaproveita `pick_cycle` e o `CycleQuery` da 01 para o menu das maiores compras; não reaproveita nada de compras desta spec (as compras do ciclo já vêm no `CycleSummary`).
- **Dashboard 13:** reaproveita `Variation` e `make_variation`.
- **Acordo, §4:** a rota deixa de devolver `report`, `uses_sales`, `coverage`, `theoretical` e `difference`; ganha `top`, `cmv`, `losses` e `incomplete_closing`.

## 9. Critérios de aceite

- [x] Os quatro cards do topo, o card do CMV e o de perdas vêm numa só resposta, e cada card de menu muda só com o próprio parâmetro.
- [x] `cmv.value` é igual ao `total` do mesmo ciclo em `GET /stock-count/cmv/cycles/{id}`.
- [x] `opening + purchases + initial_balances − closing` é igual a `cmv.value`.
- [x] `top.purchases.value` não inclui saldos iniciais e não conta a compra estornada.
- [x] `losses.total_value` é igual a `parts.losses` do ciclo e à soma de `−total_value` das linhas `waste` com estorno na mesma janela.
- [x] Perdas antigas sem valor não entram no total, são contadas, e tiram a variação das perdas.
- [x] A variação segue a base zero (diferença em R$) e traz o motivo quando falta (primeiro ciclo, ciclo anterior incompleto, perdas sem valor).
- [x] Ciclo com revisão traz `revision` com a data e o motivo da última.
- [x] Sem ciclo fechado: `state = "no_cycle"` e `200`.
- [x] Nada de outra empresa entra; estoquista e cozinheiro recebem `403 FORBIDDEN_ROLE`; ciclo fora dos últimos 8 dá `404`.
- [x] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/dashboard/test_dashboard_variation.py`**

1. `current=120`, `previous=100`: `change_percent == 20.0`, `up`.
2. `current=80`, `previous=100`: `-20.0`, `down`.
3. `previous=0`, `current=50`: `change_percent` nulo, `difference == 50.00`, `up`.
4. `current == previous`: `flat` e `0.0`; `current == previous == 0`: `flat`, `change_percent` nulo e `difference == 0.00`.
5. Arredondamento a uma casa (`33.33` vira `33.3`; `0.05` meio para cima).
6. `previous` negativo (`-100`) e `current = -50`: `change_percent == 50.0`, `up`.
7. `Variation` e `no_comparison` nunca saem juntos nos quatro cards (propriedade do montador).
8. `no_comparison`: sem nada mais antigo na lista é `first_cycle`; com um mais antigo que não encosta, `not_adjacent`.
9. Perdas: `without_value` vale quando só o ciclo atual, só o anterior ou os dois têm `without_value_count > 0`, e vale antes dos outros dois motivos.

**`tests/modules/dashboard/test_dashboard_financial.py`**

10. Admin: `200` com todos os blocos; estoquista e cozinheiro `403 FORBIDDEN_ROLE`; sem token `401`; `Cache-Control: no-store`.
11. Sem nenhum fechamento: `state == no_cycle`, `top`, `cmv` e `losses` nulos.
12. Um só fechamento completo: `no_cycle` também (não há ciclo).
13. Dois fechamentos: `top.cycle` é o ciclo, `variation` nula com `first_cycle`.
14. Três fechamentos: as quatro variações do topo existem e batem com `make_variation` sobre os dois ciclos.
15. `cmv.value` é igual ao `total` de `GET /stock-count/cmv/cycles/{id}` do mesmo ciclo.
16. `calculation` soma exatamente `cmv.value`, com e sem saldo inicial no ciclo; `top.stock_end.value` é o `closing_value`.
17. `top.purchases.value` é a compra do ciclo sem o saldo inicial; compra estornada no ciclo não conta.
18. `cmv_cycle` de um ciclo mais antigo: o card do CMV muda (valor, `is_last_cycle == false`, `previous_value` do vizinho dele) e o `top` não muda.
19. `losses_cycle` de outro ciclo: só o card de perdas muda.
20. `cmv_cycle` e `losses_cycle` fora dos últimos 8, de outra empresa ou inexistentes: `404 DASHBOARD_CYCLE_NOT_FOUND` com o `field` certo.
21. Ciclo oitavo do menu: `previous_value` vem do nono; sem vizinho (fechamento incompleto no meio), `variation` nula com `not_adjacent`.
22. Ciclo com uma revisão: `revision.at`, `reason` e `count == 1`; com duas, `count == 2` e a data é a da mais nova; sem revisão, `revision` nulo.
23. Perdas: `total_value` igual a `parts.losses` do ciclo e `by_category` na ordem do inventário; categoria sem linha não aparece.
24. Perda antiga sem valor no ciclo: fora do total, `without_value_count == 1`, e `top.losses.variation` nula com `without_value`.
25. Estorno de perda datado depois do fechamento cai no ciclo seguinte e diminui a categoria lá; o ciclo original não muda.
26. Último fechamento incompleto e não estornado: `incomplete_closing.missing_items == N`, e os números do topo seguem no último ciclo fechado; completo ou estornado: nulo.
27. `incomplete_closing` também sai no estado `no_cycle` quando há um fechamento incompleto.
28. Empresa B com dados não aparece em nenhum card.
29. A rota faz um número limitado de consultas (sem laço por ciclo ou por categoria): ciclos, último fechamento e até três leituras de perdas.
30. Os dois menus no mesmo ciclo do topo: as perdas são lidas uma vez por ciclo distinto.
31. A rota não commita nem escreve.
32. Campo desconhecido na query: `422 VALIDATION_ERROR`.

## 11. Perguntas

| # | Pergunta | Recomendação |
|---|----------|--------------|
| P1 | O ciclo com contagens parciais (decisão 89, `partial_counts`) mostra quantas teve? O frame D1 não desenha | **Fora por ora**: o campo fica fora do contrato. Entra quando houver frame; custa uma linha no `CmvBlock` |
| P2 | O termo "Saldos iniciais" na conta do CMV, só quando for maior que zero, não está no frame | **Desenhar só quando houver**, como `+ Saldos iniciais R$ X`, entre as compras e o saldo final. Pede um frame curto de confirmação |
| P3 | O texto de "Sem comparação" quando o ciclo anterior não encosta (`not_adjacent`), que o frame não mostra | "Sem comparação · ciclo anterior incompleto" |

> **Perguntas decididas em 2026-12-07:** o usuário aceitou as recomendações da tabela acima; elas valem como decisões 125 a 136 do acordo (§O).
