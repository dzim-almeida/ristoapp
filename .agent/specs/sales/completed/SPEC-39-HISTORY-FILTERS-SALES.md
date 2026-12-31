# Sales 39 — Histórico pela data das vendas, cartões num recorte só e busca (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Sales 31](./SPEC-31-INCOMPLETE-REVENUE-SALES.md), [Sales 33](./SPEC-33-OPERATIONAL-DAY-SALES.md) |
| Bloqueia     | [Sales 41](./SPEC-41-FRONT-HISTORY-SALES.md) |
| Referência   | [Acordo](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) decisões **258, 261 a 263**, 269 |

> **Revisão 1 (2026-12-31), implementação.** (1) `month_postings`, o último período e a cobertura do último seguem como antes; os cartões novos saem de uma consulta só (`postings_figures`), e `consumption_value` usa a mesma consulta, menos quando só os parâmetros antigos (`confirmed_from`/`confirmed_to`) vêm. (2) Intervalo invertido usa a mensagem do período ("O fim do período deve ser depois do início."), em `sales_to`, na lista e no resumo. (3) Medido no banco local, 400 lançamentos × 170 produtos: busca em 220 a 240 ms. (4) A suíte completa fica para o fim do grupo C ([roteiro](../ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md) §4).

---

## 1. Objetivo

Filtrar por "este mês" passa a trazer as vendas deste mês, os cartões falam do mesmo período da lista, e a busca acha um produto vendido.

## 2. Escopo

**Dentro do escopo:** filtro por data das vendas, resumo, busca, textos "cancelado" do módulo. **Fora do escopo:** dias faltantes (Sales 40); ordenação escolhida; telas.

## 3. Arquivos afetados

| Arquivo (em `backend/`) | Ação | O quê |
|---------|------|-------|
| `src/modules/sales/schemas/history.py` | alterar | §5 |
| `src/modules/sales/services/history.py` | alterar | Repassa filtros; resumo |
| `src/modules/sales/database/repository.py` | alterar | `_postings_filter`, `postings_figures` |
| `src/modules/sales/errors.py` | alterar | §4.3 |
| `tests/modules/sales/test_sales_history_api.py` | alterar | §10 |

`_postings_filter` é usado por `list_postings` e `consumption_of_confirmed`, só neste arquivo.

## 4. Contrato da API

### 4.1. `GET /postings`

Parâmetros novos: `sales_from` e `sales_to` (`date`, inclusivos, opcionais). Entra o lançamento com **algum dia** no intervalo: `period_end >= sales_from` e `period_start <= sales_to`. `sales_from` depois de `sales_to`: `422 PERIOD_INVALID` em `sales_to`.

`confirmed_from` e `confirmed_to` continuam aceitos (frontend no ar). Ordem: do período mais novo para o mais velho (`period_end`, `period_start`, `confirmed_at`, `id`, todos decrescentes). Hoje é pela data do lançamento.

`search` acha também, sem acento e sem caixa: nome e código de produto do lançamento e nome de quem lançou.

### 4.2. `GET /postings/summary`

Aceita `sales_from` e `sales_to`. Campos novos, todos sobre os lançamentos **confirmados** do intervalo (sem ele, todos). Situação, origem e busca não mudam os cartões.

```python
postings: int
total_revenue: Decimal | None  # None when no posting has revenue
covered_percent: Decimal | None  # covered / total, over the ones with revenue; 1 place
postings_without_value: int
postings_value_pending: int
```

`consumption_value` passa a seguir o intervalo novo quando ele vem. Os campos antigos (`month_postings`, `last_*`) ficam até a tela nova estar no ar, e saem numa limpeza futura.

Um lançamento que começa antes e termina dentro do intervalo entra **inteiro**: o arquivo não diz quanto foi de cada dia. A tela avisa (Sales 41).

### 4.3. Textos

| Código | Hoje | Passa a ser |
|--------|------|-------------|
| `POSTING_ALREADY_REVERSED` | "Este lançamento já foi estornado." | "Este lançamento já foi cancelado." |
| `PRODUCT_NOT_LINKED` | "Há produtos sem vínculo. Volte ao pareamento." | "Há produtos a ligar." |
| `LINK_NOT_FOUND` | "Vínculo não encontrado." | "Ligação não encontrada." |

Os códigos e o status `reversed` não mudam.

## 5. Schemas

`PostingsQuery` e `PostingsSummaryQuery` ganham `sales_from: date | None` e `sales_to: date | None`. A regra entre os dois é do service, como em `PostingPeriodIn`.

## 6. Especificação técnica

- **Busca por produto:** `EXISTS` em `sale_posting_products` com `company_id` e `posting_id` do lançamento, e o mesmo `translate(lower(...))` do nome do arquivo. O índice de `posting_id` atende; a consulta externa já está limitada à empresa. `%` e `_` continuam literais (`escape_like`).
- **Resumo:** uma consulta com `count`, `sum` e `count(*) FILTER`, no lugar de uma por cartão.
- `total_revenue` soma também o faturamento a confirmar: `postings_value_pending` diz quantos são.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | "Algum dia no período", e não "inteiro no período" | Uma semana que vira o mês não pode sumir dos dois filtros |
| D2 | Parâmetros novos em vez de mudar os antigos | Frontend e backend não são publicados juntos |
| D3 | Ordem pelo período | Quem lança uma semana atrasada procura por ela no lugar dela |
| D4 | Cartões só seguem o período | Seguir a busca faria o faturamento mudar enquanto se digita |

## 8. Ajustes em outras specs e testes

Nota já aplicada na [Sales 08](./SPEC-08-REVERSAL-HISTORY-SALES.md). `test_sales_history_api.py`: a ordem dos casos com `confirmed_at` diferente e período igual não muda; os outros são revistos.

## 9. Critérios de aceite

- [x] Sem os parâmetros novos, lista e resumo respondem os mesmos itens e valores de hoje (só a ordem muda).
- [x] Buscar produto em 400 lançamentos de 170 produtos responde em até 300 ms no banco local.
- [x] Suíte inteira verde com `TEST_DB=local`. Suíte completa verde em 2026-12-31, no fim do grupo C: backend 4588, frontend 4167, `vue-tsc`, lint, build e `alembic check`.

## 10. Casos de teste

| # | Caso | Esperado |
|---|------|----------|
| 01 | Lançado hoje, vendas do mês passado; filtro deste mês | Não aparece |
| 02 | 28/11 a 04/12 com filtro de novembro e de dezembro | Nos dois |
| 03 | Só `sales_from`; só `sales_to`; um dia; invertidos | Certo; certo; certo; `422 PERIOD_INVALID` |
| 04 | `confirmed_from` antigo | Como hoje |
| 05 | Busca por produto, sem acento; por código do produto; por quem lançou; `50%` | Acha; acha; acha; literal |
| 06 | Produto em dois lançamentos, com paginação | Cada um uma vez; `total_items` certo |
| 07 | Ordem com lançamento atrasado | Pelo período |
| 08 | Resumo com um cancelado, um sem valor e um a confirmar | Cancelado fora; contagens certas |
| 09 | Resumo sem nenhum valor | `total_revenue` e `covered_percent` nulos |
| 10 | Produto de mesmo nome na empresa B | Busca da A não o acha; resumo sem os valores da B |
| 11 | Estoquista e cozinheiro | `403` |
| 12 | Mensagens da §4.3 | Texto novo, código igual |
