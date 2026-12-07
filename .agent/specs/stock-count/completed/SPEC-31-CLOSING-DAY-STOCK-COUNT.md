# Stock-Count 31 — O período da contagem

> **INVALIDADA (2026-12-07) — não implementar.** Substituída pela ADR-003 (`origin/feat/count-and-label:.agent/docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md`, ainda fora desta branch) do `stock-count` (§2.1.1; decisões 142 e 145 do acordo da contagem) e pela **Stock-Count 29 da `feat/count-and-label`** (`SPEC-29-CLOSING-CYCLES-STOCK-COUNT.md`, fechamento de ciclos), com o CMV por ciclo da **Stock-Count 30 da CAL** (`SPEC-30-CYCLE-CMV-REPORT-STOCK-COUNT.md`). No lado do painel, o contrato que a substitui é a [Stock-Count 33](../SPEC-33-DASHBOARD-CYCLES-CONTRACT-STOCK-COUNT.md). Motivo (decisão 80 do acordo do dashboard): qualquer contagem completa validada fecha o ciclo no instante do corte (`cut_at`); saem o dia declarado no envio, a troca do dia na validação, o "De … até" e o `closing_day`. **Migração em conflito:** `7bc732d4d19a_stock_count_add_execution_closing_day.py` (desta spec) desce de `7ae5f156f43e` (Inventory 45, antiga 39), que desce de `76c98ea50f7d`, o mesmo pai da `92cabb983d32` da CAL: o merge deixaria duas cabeças no Alembic. O destino das duas migrações é pergunta da Inventory 45 (§11). Sem número novo (decisão 91): o 31 é da Stock-Count 31 da CAL (`LABELS-POTS-VALIDATION`). O código de 05/12 (`services/closing_day.py`, `closing_day` no model, no envio e na validação) sai no merge (decisão 100).

> **Revisão 1 (2026-12-07):** substituída. A ADR-003 (§2.1.1, decisão 142) tira o dia declarado da contagem: qualquer contagem completa validada fecha o ciclo, no dia em que foi contada. Não implementar. O número 31 é da Stock-Count 31 da CAL (`LABELS-POTS-VALIDATION`). Ver acordo do dashboard, decisões 80 e 91.

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-05) — invalidada em 2026-12-07 (decisão 80) |
| Camada       | Backend (FastAPI) |
| Dependências | Stock-Count 18 (relatório) e 23 (CMV por período), concluídas na `feat/count-and-label`, que entra na `develop` (acordo do dashboard, decisão 38) |
| Bloqueia     | Stock-Count 29 e 32; Dashboard 01, 02 e 13 |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 63 a 67 e 72; fatos F3, F23 e F28 |

> **Revisão 1 (2026-12-05) — implementação:** (1) decisão 76: código conferido na `feat/dashboard`; as notas da §8 entraram agora nas Stock-Count 16, 18, 19, 23 e 27. (2) A rota do envio está em `routers/items.py` (não em `routers/executions.py`); o corpo é opcional (o reenvio sem corpo mantém o dia). (3) `operational_day` saiu de `services/cmv.py` para `services/closing_day.py` (o `cmv` o importa de lá). (4) O "excede" da aba usa `report.item_windows` para toda contagem que explica uma perda: a mesma função dá a rodada anterior ao relatório e à aba (§6.9). (5) `repository.last_completed_execution` virou `last_complete_execution` (só completas), e `previous_rounds` devolve `PreviousRound` (com o corte e o dia da contagem anterior). (6) Testes antigos ajustados à regra nova: os envios mandam `closing_day` (`submit_body`), os que movem o corte limpam `closing_day`, o caso 08 do relatório (Stock-Count 18) move também o corte da contagem anterior, e os casos 10 e 12 da aba (Stock-Count 27) marcam a contagem como completa. (7) A implementação veio antes de parte dos testes; os casos principais foram provados por mutação (janela desde a completa anterior; dias declarados no CMV). (8) Migração `7bc732d4d19a`: `upgrade head` e `alembic check` limpos no Postgres local; **`downgrade -1` não verificado** (sem autorização). (9) Fora da lista: os testes dos outros arquivos de `tests/modules/stock_count/` citados acima e as notas de revisão das specs concluídas.

> Os arquivos abaixo foram conferidos em `origin/feat/count-and-label` (`f3d3cdf`, 2026-12-04). Por mudar a contagem, esta spec entra na série do painel, depois da `develop` (decisões 38 e 54).

---

## 1. Objetivo

Quem envia uma contagem declara **que dia ela fecha**: o último dia que ela representa, o do corte ou o anterior, sem nenhum já marcado, vendo o período inteiro ("de … até …"). O admin pode corrigir o dia ao validar. O CMV por período e o relatório da contagem passam a montar os intervalos com esse dia. A contagem completa compara desde a completa anterior, e as conferências parciais do meio entram somadas. Sem o dia declarado, uma contagem de segunda de manhã deixa o lançamento de vendas de segunda a domingo cruzando a borda, e o CMV Teórico nunca aparece.

## 2. Escopo

**Dentro do escopo**
- Coluna `closing_day` e a migração.
- O corpo do envio e a validação do dia.
- A troca do dia pelo admin ao validar (§6.8).
- O dia no CMV por período, no relatório (janela de venda dos itens e da semana) e nas respostas da execução.
- O período mostrado no envio (`period_start`, `covers_all_items`) e no relatório.
- Na contagem completa, o relatório compara desde a completa anterior (§6.6).
- A "semana em aberto" da aba de perdas começa na última contagem completa (§6.9).

**Fora do escopo**
- Mudar o instante do corte, o que a validação grava no livro ou a divisão das movimentações entre intervalos: continuam pelo **instante**.
- Trocar o dia de uma contagem já validada (só estornando).
- Perguntar o horário de abertura do restaurante.
- Um tipo de contagem ("diária", "semanal"): o que separa é a completude, que já existe.
- Escolher o início do período.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/database/model.py` | alterar | `closing_day` em `StockCountExecution` e o check (§6.1) |
| `backend/alembic/versions/…` | criar | A migração (skill `migration`) |
| `backend/src/modules/stock_count/services/closing_day.py` | criar | `closing_day_of`, `closing_day_choices`, `keep_last_cut_per_day` (§6.2) |
| `backend/src/modules/stock_count/services/measurements.py` | alterar | `submit` recebe e grava o dia (§6.3) |
| `backend/src/modules/stock_count/schemas/results.py` | alterar | `ValidateRequest.closing_day` |
| `backend/src/modules/stock_count/services/validation.py` | alterar | A troca do dia (§6.8) |
| `backend/src/modules/stock_count/schemas/executions.py` | alterar | `SubmitRequest`, `ClosingDayChoices` e os campos novos da execução (§5) |
| `backend/src/modules/stock_count/routers/executions.py` | alterar | O envio passa a ter corpo |
| `backend/src/modules/stock_count/errors.py` | alterar | `closing_day_invalid()` |
| `backend/src/modules/stock_count/services/cmv.py` | alterar | Janelas pelo dia declarado (§6.4) |
| `backend/src/modules/stock_count/database/repository.py` | alterar | `complete_cuts` devolve instante e dia; `previous_rounds` devolve o dia da execução anterior e aceita `execution_ids`; `previous_execution` aceita `complete_only`; a última completa e a completude das rodadas para a aba de perdas |
| `backend/src/modules/stock_count/services/executions.py` | alterar | `period_start`, `covers_all_items` e as opções de dia na resposta da execução (§6.7 e §6.8) |
| `backend/src/modules/stock_count/services/report.py` | alterar | `_sales_window` pelos dias declarados (§6.5); a completa compara desde a completa anterior (§6.6) |
| `backend/src/modules/stock_count/schemas/report.py` | alterar | `closing_day`, `period_start` e `previous_closing_day` |
| `backend/src/modules/stock_count/services/declared_losses.py` | alterar | A semana em aberto e o trecho das completas (§6.9) |
| `backend/tests/modules/stock_count/conftest.py` (linha do envio), `test_count_markers_api.py` (`submit`), `test_measurements_api.py`, `test_review_api.py` | alterar | Passam a mandar `closing_day`; sem isso o primeiro envio falha |
| `backend/tests/modules/stock_count/test_closing_day_api.py` | criar | §10 |
| `backend/src/modules/stock_count/README.md` | alterar | Linha de `services/closing_day.py` |

Conferido no código:
- `measurements.submit` grava `cut_at = execution.cut_at or now` (a recontagem não move o corte) e devolve a execução sem mudar nada quando ela já está `awaiting_validation`.
- `POST /executions/{id}/submit` não tem corpo hoje.
- `services/cmv.py` usa `operational_day(cut)` nas janelas e em `_cuts_by_day` (dois cortes no mesmo dia, vale o último).
- `services/report.py` usa a data de calendário (`astimezone(zone).date()`) na janela de venda dos itens (`starts[item_id]` até `round_.marked_at`) e da semana (`previous.cut` até `execution.cut`).

## 4. Contrato da API

| Rota | Mudança |
|------|---------|
| `POST /stock-count/executions/{id}/submit` | Corpo `SubmitRequest` |
| `POST /stock-count/executions/{id}/validate` | `ValidateRequest` ganha `closing_day` opcional |
| Respostas de `ExecutionOut` | `closing_day`, `closing_day_choices`, `period_start` e `covers_all_items` |
| `GET /stock-count/executions/{id}/report` | `closing_day` e `period_start` no relatório, `previous_closing_day` na semana; a completa compara desde a completa anterior |

**Regras do envio**
- Primeiro envio (`cut_at` nulo): `closing_day` é obrigatório e precisa ser o dia operacional de agora ou o anterior.
- Reenvio depois de recontagem: o campo é ignorado; o dia gravado fica.
- Contagem já aguardando validação: devolve a execução, como hoje, sem olhar o corpo.

| Código | Status | Quando | Campo |
|--------|--------|--------|-------|
| `COUNT_CLOSING_DAY_INVALID` | `422` | Primeiro envio sem `closing_day` ou com um dia fora das duas opções (por exemplo, a tela aberta atravessou as 4 h); validação com um dia fora das duas opções do corte | `closing_day` |

Mensagem: "Escolha o dia que esta contagem fecha."

## 5. Schemas

```python
class SubmitRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    closing_day: date | None = None

class ClosingDayChoices(BaseModel):
    previous: date       # counted before opening
    same: date           # counted after closing

# ExecutionOut gains:
closing_day: date | None                          # effective day once submitted; None before the first submission
closing_day_choices: ClosingDayChoices | None     # in progress before the first submission (from now), or awaiting validation (from the cut)
covers_all_items: bool                            # the execution has every countable item
period_start: date | None                         # §6.7; None for part of the items or without a previous complete count
```

`ValidateRequest` ganha `closing_day: date | None = None`.

O `CountReportOut` ganha `closing_day: date` e `period_start: date | None`; o `WeekCmvOut` ganha `previous_closing_day: date`.

## 6. Especificação técnica

### 6.1. Banco

`closing_day DATE NULL` em `stock_count_executions`, com `CheckConstraint("closing_day IS NULL OR cut_at IS NOT NULL", name="closing_day_after_cut")`. Sem preenchimento retroativo.

### 6.2. `services/closing_day.py` (puro)

- `closing_day_of(execution)`: `execution.closing_day or operational_day(execution.cut)`. Toda leitura do dia passa por aqui.
- `closing_day_choices(moment)`: `same = operational_day(moment)`, `previous = same − 1`. Não há sugestão (acordo, decisão 67).
- `keep_last_cut_per_day(cuts)`: recebe qualquer sequência de cortes com `cut_at` e `closing_day` efetivo (serve também ao `CountRef` do contrato) e devolve a lista em ordem de instante com os dias **estritamente crescentes**: um corte mais tarde derruba os anteriores que fecham o mesmo dia ou um dia posterior. Substitui `_cuts_by_day`.

### 6.3. Envio

No primeiro envio, `submit` valida o dia contra `closing_day_choices(now)` antes de fechar as rodadas e grava `closing_day` junto de `cut_at`. O evento `SUBMITTED` leva o dia em `details`.

### 6.4. CMV por período

`complete_cuts` devolve `(cut_at, closing_day)`; o dia efetivo segue `closing_day_of`. Nas janelas, `first_day = dia(corte anterior) + 1` e `last_day = dia(corte que fecha)`; o trecho depois do último corte começa em `dia(último) + 1`. As linhas e as ordens continuam divididas pelos **instantes**; a linha com data fora dos dias da janela é encaixada neles, como hoje (Stock-Count 23 D1).

### 6.5. Relatório

- Janela de venda de cada item: do dia seguinte ao fechado pela contagem anterior daquele item até o fechado por esta (`previous_rounds` passa a trazer a execução anterior).
- Janela da semana (`_week_revenue`): do dia seguinte ao da contagem anterior até o desta.
- Janela fora de ordem (as duas no mesmo dia): sem comparação de vendas, como hoje.
- `window_start`, `window_end` e as janelas de perdas e de produção continuam sendo instantes.

### 6.6. A completa compara desde a completa anterior

Vale para o relatório de uma contagem com `completeness == "complete"` (decisão 65 do acordo). "Completa anterior" é a última contagem completa, concluída e não estornada, com corte antes do desta (`previous_execution(complete_only=True)`).

- **Semana** (`_week`): começa na completa anterior. As linhas das parciais do meio caem no intervalo e entram nas somas. Sem completa anterior, fica como hoje (a anterior de qualquer completude, `closed` falso).
- **Itens** (`_items`): a rodada anterior de cada insumo é a da completa anterior (`previous_rounds(execution_ids=[...])`). Insumo sem rodada nela (cadastrado depois) usa a última rodada de qualquer contagem, como hoje. Consumo real, produções, perdas, vendas e a abertura dos semi-preparados usam a mesma janela; as baixas e sobras das parciais do meio já são linhas do livro dentro dela.
- `period_start = previous_closing_day + 1` quando há completa anterior e a janela não está invertida; senão `None`.

A contagem parcial não muda: cada insumo desde a última contagem dele, a semana como hoje, `period_start` nulo. Nada do que a validação grava no livro muda.

### 6.7. Período no envio

- `covers_all_items`: a execução inclui todos os insumos contáveis (`list_countable_item_ids`, a mesma lista de `write_off._completeness`). É o provisório do envio: se o admin excluir um insumo na validação, a contagem vira parcial e o relatório segue a completude final.
- `period_start`: com `covers_all_items`, o dia seguinte ao fechado pela completa anterior (antes do corte desta; antes de agora, se ainda não enviada). Sem ela, ou sem `covers_all_items`, `None`.

### 6.8. Troca na validação

- Contagem aguardando validação: `closing_day_choices` sai do **corte**: `same = operational_day(cut)`, `previous = same − 1` (`closing_day_choices(cut)`); o dia declarado vem em `closing_day`. A recontagem não conflita: ela devolve a contagem a em andamento, com `cut_at` preenchido e sem opções.
- `validate` com `closing_day` ausente mantém o dia. Presente e fora de `previous` e `same`: `422 COUNT_CLOSING_DAY_INVALID`, antes de qualquer gravação, depois das conferências que já existem (status e compras atestadas).
- Dia diferente do efetivo: grava `closing_day` na mesma transação da baixa (se `cut_at` for nulo, grava também `cut_at = execution.cut`, que é o mesmo instante) e o evento `VALIDATED` leva `closing_day` e `previous_closing_day` em `details`. Dia igual: nada a mais.
- Contagem já concluída: a resposta perdida devolve a execução, como hoje, sem olhar o corpo.
- O dia não muda a baixa nem a divisão das linhas, que são pelo instante.

### 6.9. Aba de perdas (Stock-Count 27)

- **Semana em aberto** (`get_summary`): começa no corte da última contagem **completa**, concluída e não estornada (acordo, decisão 72). `since`, `last_count`, `open_count`, `open_items` e `open_value` saem dela. Sem nenhuma completa, `since` e `last_count` nulos, como hoje sem contagem.
- **"Maiores que a saída"** (`exceeding_count`): os insumos da última completa, no mesmo trecho do relatório (§6.6).
- **Situação de cada perda** (`list_losses`): continua explicada pela primeira contagem do insumo marcada depois dela, parcial ou completa. Quando essa contagem é completa, o trecho do "excede" é o do §6.6; uma função só dá a rodada anterior ao relatório e à aba.
- Nenhum campo ou rota muda de forma.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O corpo leva a data, não "antes" ou "depois" | A data é o que a pessoa viu na tela; se o dia virar no meio, o servidor recusa em vez de gravar outro dia |
| D2 | Obrigatório no primeiro envio | O usuário quer a declaração; um padrão silencioso voltaria ao problema. Frontend antigo em cache recebe `422` até recarregar |
| D3 | Nenhum dia vem sugerido; o backend só diz quais são os dois | Decisão 67: o usuário não quer inferências sobre quando a contagem foi feita |
| D4 | O admin pode trocar o dia ao validar, entre os dois dias do corte; depois, não | Decisão 66: um dia errado desalinha as vendas de dois intervalos, e sem isso o conserto seria estornar a contagem |
| D5 | Dois cortes que fecham o mesmo dia valem um, o mais tarde; e um corte mais tarde que fecha um dia anterior derruba os de antes | Os intervalos precisam ter dias crescentes; o envio mais recente é a informação mais nova |
| D6 | A janela de venda do relatório passa a usar o dia da contagem, não a data de calendário | Uma regra só nos três lugares; hoje uma contagem à 1 h cai no dia seguinte no relatório e no anterior no CMV |
| D7 | A completa compara desde a completa anterior | Uma conferência de alguns insumos no meio da semana encurtaria a semana e deixaria o "CMV da semana" sem fechar |
| D8 | O início do período não se edita | Ele é consequência da contagem anterior; um início escolhido abriria buraco ou sobreposição entre intervalos. Confirmado pelo usuário em 2026-12-05 |
| D9 | `period_start` e `covers_all_items` vêm do backend | A tela não calcula datas nem repete a regra de completude |
| D10 | A semana em aberto da aba de perdas começa na última completa | Decisão 72: uma conferência de alguns insumos tirava dos cards as perdas dos outros, que a lista seguia mostrando em aberto |

## 8. Ajustes em outras specs

- Nota de revisão na Stock-Count 18 (janela de venda; na completa, a contagem anterior é a completa anterior), na 23 (dias das janelas) e na 16/19 (corpos do envio e da validação), aplicada na implementação, quando essas specs estiverem na `develop`. O mesmo na Stock-Count 27 (aba de perdas, §6.9).

## 9. Critérios de aceite

- [x] O primeiro envio exige o dia e grava; a recontagem não o muda.
- [x] O admin troca o dia ao validar, dentro dos dois dias do corte, e a trilha guarda o antigo e o novo.
- [x] Com contagens em duas segundas de manhã declaradas como domingo, o intervalo é de segunda a domingo e o lançamento semanal de vendas entra inteiro no CMV por período e no relatório.
- [x] Contagens antigas, sem dia, dão os mesmos números de antes no CMV por período.
- [x] Com uma parcial entre duas completas, o relatório da segunda compara desde a primeira, com a semana fechada e o consumo dos dois trechos somado.
- [x] O envio devolve o início do período só para a contagem de todos os insumos com uma completa anterior.
- [x] A migração sobe no banco de testes e o `alembic check` não acusa diferença.
- [x] Uma contagem parcial não reinicia a semana em aberto da aba de perdas.
- [x] Nada de outra empresa entra; suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/stock_count/test_closing_day_api.py`**

1. `closing_day_choices`: o dia operacional do momento e o anterior, sem sugestão, em qualquer hora; às 03:59 e às 04:00 as opções mudam de dia.
2. Primeiro envio com o dia anterior e com o próprio dia: grava e devolve `closing_day`; o evento leva o dia.
3. Primeiro envio sem o dia, com dois dias atrás ou amanhã: `422 COUNT_CLOSING_DAY_INVALID`, e a contagem segue em andamento com as rodadas abertas.
4. Reenvio depois de recontagem, com outro dia ou sem corpo: mantém o dia original.
5. Envio de uma contagem já aguardando validação: `200`, sem mudar o dia.
6. `closing_day_choices`: vem antes do primeiro envio (a partir de agora) e aguardando validação (a partir do corte, com o declarado em `closing_day`); não vem depois de recontagem em andamento nem na concluída.
7. Campo desconhecido no corpo: `422 VALIDATION_ERROR`.
8. `keep_last_cut_per_day`: mesmo dia, vale o mais tarde; corte mais tarde com dia anterior derruba o de antes; ordem preservada.
9. CMV por período com dias declarados: `first_day` e `last_day` certos e o total do intervalo igual ao de antes (a divisão é pelo instante).
10. Linha lançada entre a virada e o corte (compra de segunda 6 h numa contagem que fecha domingo) fica no intervalo, no último dia dele.
11. Contagem sem `closing_day`: os dias são os do dia operacional do corte.
12. Relatório: a janela de venda dos itens e da semana segue os dias declarados; lançamento de segunda a domingo é comparado.
13. Relatório com as duas contagens fechando o mesmo dia: sem comparação de vendas.
14. Outra empresa não envia nem lê (`404`).
15. Completa, parcial de um insumo e completa: na última, `week.previous` é a primeira, `closed` verdadeiro; o insumo conferido tem `window_start` na primeira e o consumo real é a soma das duas baixas.
16. A mesma sequência: produções, perdas declaradas e vendas dos dois trechos entram no insumo, e uma sobra lançada na parcial abate o consumo.
17. Insumo cadastrado depois da completa anterior e contado numa parcial: na completa seguinte, a janela dele começa na parcial.
18. Parcial depois de uma completa e de outra parcial: janelas e semana como antes desta spec.
19. Primeira completa depois de parciais: semana como hoje, `closed` falso, `period_start` nulo.
20. Completa anterior estornada: a comparação volta para a completa antes dela.
21. `covers_all_items` e `period_start`: todos os insumos com completa anterior (dia seguinte ao fechado por ela); parte dos insumos e primeira completa (`period_start` nulo); parcial no meio não muda o `period_start`.
22. Validação sem `closing_day` e com o mesmo dia: o dia fica, e o evento não leva troca.
23. Validação trocando para o outro dia do corte, também dias depois do corte: grava, o evento leva `closing_day` e `previous_closing_day`, e o CMV por período e o relatório usam o novo; as linhas da baixa são as mesmas.
24. Validação com um dia fora das duas opções do corte (inclusive o dia de hoje, depois): `422 COUNT_CLOSING_DAY_INVALID`, nada gravado e a contagem segue aguardando.
25. Contagem aguardando validação sem `closing_day` e sem `cut_at` (anterior à série): trocar o dia grava os dois, e o corte efetivo não muda.
26. Aba de perdas: completa, perdas declaradas e uma parcial depois: `since` e `last_count` continuam na completa, e as perdas seguem nos cards.
27. `exceeding_count` e a situação "excede" de uma perda explicada por uma completa usam o trecho desde a completa anterior; a explicada por uma parcial, o trecho de hoje.
28. Só contagens parciais: `since` e `last_count` nulos e `exceeding_count` zero.
