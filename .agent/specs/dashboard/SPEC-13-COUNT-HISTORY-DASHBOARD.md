# Dashboard 13 — Evolução por contagem: `GET /dashboard/count-history`

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (escrita em 2026-12-04) |
| Camada       | Backend (FastAPI) |
| Dependências | Dashboard 01 (módulo, papel admin, `COUNT_CUTS_LOOKUP`) e 02 (`ReportRef` em `schemas/common.py`); Stock-Count 29 (`get_recent_counts`, `get_period_cmv`, `operational_day`, `keep_last_cut_per_day`) e 31 (dia que a contagem fecha); Sales 22 (`get_sales_status`, `get_sales_totals`) |
| Bloqueia     | Dashboard 14 |
| Referência   | [Acordo do dashboard](../../docs/dashboard/ACORDO.md) decisões 35, 37, 42, 55, 60, 61 e 63; fatos F3, F17 e F27; Figma GH1 `1764:1521`, GH2 `1764:2137`, estados G3 `1758:1720` e G4 `1758:1884` (`figma/LINKS.md`) |

> Os contratos de outros módulos citados vêm das specs de dependência (ainda não implementadas) e do código de `origin/feat/count-and-label` (2026-12-03).

---

## 1. Objetivo

Entregar a seção "Evolução por contagem": o CMV Real e o Teórico dos **últimos 8 intervalos entre contagens completas**, com o trecho depois do último corte como Real estimado. A seção **não segue o seletor de período** (decisão 61), por isso tem rota própria e falha sozinha (decisão 37).

## 2. Escopo

**Dentro do escopo**
- A rota, os schemas e o cálculo da §6.

**Fora do escopo**
- Mudar qualquer conta do CMV, do rateio ou da estimativa (Stock-Count 23) ou da janela de venda (F3).
- Escolher quantos intervalos mostrar, ou navegar para intervalos mais antigos.
- Declarar o dia que a contagem fecha (Stock-Count 31).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/dashboard/constants.py` | alterar | `HISTORY_INTERVALS = 8` |
| `backend/src/modules/dashboard/schemas/history.py` | criar | Os schemas da §5 |
| `backend/src/modules/dashboard/services/history.py` | criar | `get_count_history` (§6) |
| `backend/src/modules/dashboard/routers/history.py` | criar | `GET /dashboard/count-history` |
| `backend/src/modules/dashboard/router.py` | alterar | Incluir o roteador novo |
| `backend/src/modules/dashboard/README.md` | alterar | Linhas dos arquivos novos |
| `backend/tests/modules/dashboard/test_history.py` | criar | §10 |

Conferido no código (2026-12-03):
- `get_period_cmv` devolve em `windows[]` cada intervalo fechado que toca o período, com `end` (o instante do corte), `first_day`, `last_day` e o `total` **inteiro** do intervalo, mesmo quando ele começa antes do período (F27). Em `days[]`, os dias depois do último corte vêm `estimated` quando há ao menos um intervalo fechado. Recusa período de mais de 366 dias ou que termine depois de hoje.
- Dois cortes que fecham o mesmo dia valem um, o mais tarde (`keep_last_cut_per_day`, Stock-Count 31 D5).
- `get_recent_counts(complete_only=True)` (Stock-Count 29) traz `execution_id`, `code` e `cut_at` das contagens completas não estornadas, com a mesma expressão de corte do CMV.

## 4. Contrato da API

| Rota | Papéis | Resposta |
|------|--------|----------|
| `GET /dashboard/count-history` | `admin` | `200` com `SuccessResponse[CountHistoryOut]` |

Sem parâmetro de consulta. Erro: `403 FORBIDDEN_ROLE`. Sem intervalo fechado responde `200` com `intervals` vazio (decisão 49). `Cache-Control: no-store`.

## 5. Schemas

```python
class IntervalKind(StrEnum):
    CLOSED = "closed"   # between two complete count cuts
    OPEN = "open"       # after the last cut, up to yesterday: Real is estimated

class HistoryInterval(BaseModel):
    kind: IntervalKind
    first_day: date
    last_day: date
    days: int
    real: Decimal                    # R$, 2 places; closed: the CMV of the window; open: the sum of its estimated days
    theoretical: Decimal | None      # None with a sales gap and for who never posted
    difference: Decimal | None       # real - theoretical; only closed with a theoretical
    report: ReportRef | None         # closed only: the count that closes the interval (decision 35)

class CountHistoryOut(BaseModel):
    generated_at: datetime
    uses_sales: bool
    intervals: list[HistoryInterval]  # oldest first, at most HISTORY_INTERVALS
```

## 6. Especificação técnica

`get_count_history(session, ctx)`; leituras em sequência na mesma sessão, isoladas por `ctx.company_id`, sem commit.

1. `today = operational_day(now)`. `counts = get_recent_counts(session, ctx, limit=COUNT_CUTS_LOOKUP, complete_only=True)`.
2. **Cortes:** `keep_last_cut_per_day(counts)`; o dia de cada um é o `closing_day`, em ordem crescente. Com menos de dois, `intervals = []`.
3. **Trecho em aberto:** existe quando o dia que o último corte fecha é anterior a ontem (há ao menos um dia depois dele, sem contar hoje).
4. **Intervalos fechados:** pares de cortes seguidos, `first_day = dia(corte anterior) + 1` e `last_day = dia(corte que fecha)`. Ficam os `HISTORY_INTERVALS` últimos, ou um a menos quando há trecho em aberto. Intervalo com `last_day < today − 365` sai (limite do CMV); sem nenhum fechado dentro do limite, `intervals = []`.
5. `cmv = get_period_cmv(session, ctx, CmvQuery(start=max(first_day do mais antigo, today − 365), end=today))`.
6. **Real** do fechado: o `total` da janela de `cmv.windows` cujo `end` é o `cut_at` do corte que o fecha. Do aberto: a soma de `value` dos `cmv.days` com `status == estimated` e `day < today`; o dia de hoje não entra, porque está em andamento.
7. **Teórico:** só com `uses_sales` (`get_sales_status(...).posted_until is not None`). Uma chamada `get_sales_totals` com a janela de cada intervalo (fechados e o aberto) de até 366 dias; `theoretical = expected_value` quando `gaps` está vazio, senão `None` (o histórico não mostra Teórico parcial, decisão 61). Intervalo de mais de 366 dias fica sem Teórico.
8. `difference = real − theoretical` nos fechados com Teórico. `report = ReportRef` da contagem que fecha o intervalo.

Um intervalo sem janela correspondente em `cmv.windows` não acontece (as duas leituras usam os mesmos cortes); se acontecer, ele fica fora da lista.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O CMV vem de uma só chamada de `get_period_cmv` | `windows[]` já traz o total de cada intervalo; não se cria leitura nova no `stock_count` |
| D2 | A contagem de cada intervalo é casada pelo instante do corte | `complete_cuts` só devolve instantes; `get_recent_counts` usa a mesma expressão de corte |
| D3 | O trecho em aberto vai até ontem | O dia de hoje está em andamento; incluir mudaria a barra ao longo do dia. É o desenho aprovado (30/11 a 02/12 com hoje 03/12) |
| D4 | O trecho em aberto conta como um dos 8 | O frame mostra 7 fechados e o aberto, sob "Últimos 8 intervalos" |
| D5 | O Real pode ser negativo e vai como está | Sobra maior que o consumo no intervalo; a tela trata o desenho, a rota não esconde o número |

## 8. Ajustes em outras specs

- Dashboard 07: a seção nova entra na grade, com consulta própria, sem o período (nota de revisão lá).

## 9. Critérios de aceite

- [ ] O Real de cada intervalo fechado é igual a `GET /stock-count/cmv` pedido com `start` e `end` iguais aos dias do intervalo.
- [ ] O trecho em aberto aparece só quando há dia depois do último corte antes de hoje, e soma os dias estimados.
- [ ] Intervalo com vendas incompletas vem sem Teórico e sem diferença.
- [ ] A resposta não muda com nenhum parâmetro de período.
- [ ] Nada de outra empresa entra; estoquista e cozinheiro recebem `403 FORBIDDEN_ROLE`.
- [ ] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/dashboard/test_history.py`**

1. Admin: `200` com `Cache-Control: no-store`; estoquista e cozinheiro `403 FORBIDDEN_ROLE`; sem token `401`.
2. Sem contagem e com uma só contagem completa: `intervals == []`.
3. Três cortes, o último hoje: dois intervalos fechados, na ordem, com `first_day`, `last_day`, `days` e `real` iguais aos do CMV de cada um.
4. Dez cortes com trecho em aberto: 7 fechados mais o aberto, os mais antigos ficam de fora; sem trecho em aberto, 8 fechados.
5. Último corte ontem: sem trecho em aberto; último corte anteontem: trecho de um dia.
6. Trecho em aberto: `real` é a soma dos dias estimados até ontem, `report` e `difference` nulos.
7. Dois cortes que fecham o mesmo dia (03/11 às 22 h e 04/11 às 7 h declarada como 03/11): um corte só, e `report` é a contagem mais tarde; os dias dos intervalos seguem o dia declarado.
8. Contagem parcial e contagem estornada não fecham intervalo.
9. Vendas completas no intervalo (diárias e semanal): `theoretical` e `difference == real − theoretical`.
10. Intervalo com um dia sem venda ou com lançamento cruzando a borda: `theoretical` e `difference` nulos; os outros intervalos seguem com valor.
11. Quem nunca lançou venda: `uses_sales == false`, todos os `theoretical` e `difference` nulos e nenhuma leitura de totais.
12. Intervalo que começa mais de 365 dias atrás e termina dentro: o `real` é o total inteiro; intervalo que termina antes disso fica fora.
13. Empresa B com contagens e vendas não aparece.
14. O número de consultas não cresce com o número de intervalos, e a rota não escreve.
