# Transactions 21 — Movimentações: período pela data do fato e "Período do painel" (movimentações e perdas declaradas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-05) |
| Camada       | Frontend |
| Dependências | Inventory 40 (período da API pela data do fato), Inventory 39 (perdas declaradas com custo) e Transactions 20 (aba "Perdas declaradas") |
| Bloqueia     | Dashboard 08 e 12 (atalhos "Compras recebidas", "Perdas declaradas" e "Maiores compras") |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 11, 30, 32, 36 e 58; F12 e F25; [Inventory 40](../../inventory/completed/SPEC-40-MOVEMENTS-BY-FACT-DATE-INVENTORY.md) |

> **Revisão 1 (2026-12-04) — conferência com a `feat/count-and-label`:** o atalho de compras passa a pedir os estornos, os cards do topo passam a dizer o período e os períodos citados na §3 foram corrigidos (`todos` não existe em Movimentações).

> **Revisão 2 (2026-12-05) — implementação:** (1) A aba de perdas lê `GET /stock-count/declared-losses` (Stock-Count 27), não `/inventory/declared-losses` como a §4 diz; os parâmetros `occurred_from`, `occurred_to` e `cause` são os mesmos, e o caminho não mudou. (2) `lossPeriodRange` passa a receber os filtros (período e instantes), e `LossesFilters` ganha `from` e `to`. (3) Fora da lista, na própria feature: `components/PanelPeriodNotice.vue`, o selo das duas abas (`BaseBadge` tom `info` com "Período do painel: …", "O dia do painel vira às 4 h." e "Limpar"), com quebra de linha liberada porque no celular as datas eram cortadas; `components/DeclaredLossesTab.vue` (liga os instantes); `composables/useMovementsFilters.ts` e `useDeclaredLossesFilters.ts` (escolher "painel" à mão não faz nada e outro período apaga os instantes); `views/MovementsView.stories.ts` (chave do cache com `includeReversals` e a story `PeriodoDoPainel`). (4) A coluna da tabela virou "Código / Data do fato"; ela já mostrava o `effective_at`, e o caso 7 confirma. (5) Testes: os casos 1 e 11 ficaram em `schemas/filters.schema.test.ts` (o `toListParams` é testado lá; não há `service.test.ts` em `movements`), e `components/MovementsFilters.test.ts` foi criado (casos 4 e 9).

---

## 1. Objetivo

Duas coisas, para o clique do Painel bater com o número do card:
1. **A data do fato.** O período da lista e dos cards de Movimentações passa a ser o da **data do fato** (`effective_at`), como a Inventory 40 decide no backend. A tela diz isso e mostra essa data.
2. **Período do painel.** O dia operacional vira às 4 h; os períodos de Movimentações são dias de calendário à meia-noite. Os atalhos do Painel mandam o **intervalo exato** em instantes, e a tela os aceita num novo modo "Período do painel", nas duas abas (movimentações e perdas declaradas).

## 2. Escopo

**Dentro do escopo**
- Modo `painel` do período, por URL, em Movimentações (`?periodo=painel&de=<ISO>&ate=<ISO>`) e em Perdas declaradas (`?perda-periodo=painel&perda-de=<ISO>&perda-ate=<ISO>`).
- Chip "Período do painel" com as datas e o botão "Limpar".
- Coluna e detalhe mostram a data do fato; rótulos do filtro dizem "data do fato".
- O `causa=` da aba de perdas (já existe) combina com o novo período, para o atalho por causa.
- No modo `painel`, a lista pede os estornos junto do tipo (`include_reversals`).
- Os cards do topo de Movimentações dizem o período escolhido, no lugar do "no mês" fixo.

**Fora do escopo**
- Mudar o backend (Inventory 40) ou o filtro de perdas (já filtra por `occurred_at`, Inventory 35).
- Trocar os períodos fixos ("Hoje", "7 dias", "Este mês", "Personalizado") por dias operacionais.
- Escolher o período do painel na tela: ele só vem por link.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/movements/types.ts` | alterar | `PeriodPreset` e `LossPeriod` ganham `'painel'`; os filtros levam `from`/`to` em ISO |
| `frontend/src/features/movements/schemas/filters.schema.ts` | alterar | Lê e escreve `periodo=painel` com `de` e `ate` em ISO |
| `frontend/src/features/movements/schemas/losses-filters.schema.ts` | alterar | `perda-periodo=painel` com `perda-de` e `perda-ate`; `LOSSES_QUERY_KEYS` ganha as duas chaves |
| `frontend/src/features/movements/utils.ts` | alterar | `periodRange` aceita o modo `painel` e devolve os instantes dados |
| `frontend/src/features/movements/components/MovementsFilters.vue`, `DeclaredLossesFilters.vue` | alterar | Chip "Período do painel" (§5) e rótulo "data do fato" |
| `frontend/src/features/movements/components/MovementsTable.vue`, `MovementDetailsDrawer.vue` | alterar | Coluna "Data do fato" e a data do lançamento (§5) |
| `frontend/src/features/movements/service.ts` | alterar | `toListParams` envia `include_reversals` no modo `painel` com tipo |
| `frontend/src/features/movements/components/MovementsSummaryCards.vue`, `views/MovementsView.vue` | alterar | Os cards recebem o período e montam os rótulos (§5) |
| `frontend/src/features/movements/constants.ts`, `fixtures.ts`, `README.md` | alterar | Rótulos; fixtures; nota |
| Testes do §8 | alterar/criar | — |

Conferido no código (2026-12-03):
- `readMovementsQuery` aceita `periodo` em `hoje|7-dias|mes|personalizado` (padrão `mes`) e `de`/`ate` como `YYYY-MM-DD`; `periodRange` devolve `{ createdFrom, createdTo }` em ISO (meia-noite local, fim exclusivo); `personalizado` sem as duas datas volta para o padrão `mes`.
- A aba de perdas tem chaves próprias (`LOSSES_QUERY_KEYS`: `perda-busca`, `pessoa`, `causa`, `perda-periodo`, `perda-pagina`) e períodos `mes|7-dias|hoje|tudo`; a aba é `?aba=perdas`.
- `MovementOut` traz `effective_at` desde a Inventory 29 (e `created_at`).
- `TYPE_FILTERS.entrada` envia só `movement_type=purchase`.
- `MovementsSummaryCards.vue` tem os rótulos fixos "Entradas no mês", "Saídas no mês", "Descartes no mês" e a legenda "no mês" em "Estornos".

## 4. Contrato consumido

`GET /inventory/movements?created_from&created_to` e `GET /inventory/movements/summary` (período pela data do fato, Inventory 40); `GET /inventory/declared-losses?occurred_from&occurred_to&cause` (`[from, to)`). Parâmetro novo na lista: `include_reversals=true` (Inventory 40).

## 5. Especificação

**Modo `painel`.** `periodo=painel` só vale com `de` e `ate` em ISO 8601 (instantes com fuso) e `de < ate`; senão cai no padrão (`mes`). A lista e os cards usam os dois instantes tal como vêm, sem ajustar para meia-noite. O seletor de período mostra "Período do painel" como opção **somente enquanto a URL está nesse modo**; escolher outro período o tira.

**Chip.** Acima da tabela, `BaseBadge`/chip "Período do painel: 23/11, 04:00 a 30/11, 04:00" (fuso `America/Sao_Paulo`) e o botão "Limpar" (volta ao padrão). O texto de apoio diz "O dia do painel vira às 4 h." (proposta).

**Aba "Perdas declaradas".** Igual, com as chaves `perda-periodo=painel`, `perda-de`, `perda-ate`; combina com `causa=` (atalho por causa do card de perdas). O total da lista é o do card "Perdas declaradas" do Painel.

**Data do fato.** A coluna de data da tabela e do detalhe é a **data do fato** (`effective_at`), e o rótulo do filtro de período fica "Período (data do fato)". Quando `created_at` difere de `effective_at` em mais de 1 minuto (compra com recebimento retroativo, linha de contagem), o detalhe mostra também "Lançada em {data}" (proposta, sem frame). A ordem da lista não muda (Inventory 40 D2).

**Compras recebidas.** `?tipo=entrada&periodo=painel&de=…&ate=…` lista as compras do período **e os estornos delas**: no modo `painel`, com um tipo escolhido, a lista envia `include_reversals=true`. O card "Entradas" é o valor do Painel. Fora do modo `painel`, o filtro por tipo segue como hoje.

**Rótulos dos cards** (propostas, sem frame). "Entradas", "Saídas" e "Descartes" ganham o sufixo do período, e a legenda de "Estornos" é o mesmo sufixo:

| Período | Sufixo |
|---------|--------|
| `mes` | "no mês" |
| `hoje` | "hoje" |
| `7-dias` | "em 7 dias" |
| `personalizado` e `painel` | "no período" |

## 6. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Um modo `painel` por instantes, em vez de converter o dia operacional em dias de calendário | O dia operacional vira às 4 h; arredondar para a meia-noite deixaria o clique do Painel com população diferente do card (decisão 11) |
| D2 | O modo só aparece quando a URL o traz | O painel é a única origem; o usuário não escolhe esse período à mão |
| D3 | Sem mudar os períodos fixos | Fora do escopo; "Hoje" e "Este mês" seguem a meia-noite local |
| D4 | A coluna mostra a data do fato | O período filtra por ela; mostrar a do lançamento faria uma linha aparecer num período que não a contém |
| D5 | Os estornos só são pedidos no modo `painel` | É onde a lista precisa conferir com um número; o filtro "Entrada" usado à mão não muda |
| D6 | O sufixo do rótulo segue o período escolhido | "no mês" com o período do painel diria uma coisa que o número não é |

## 7. Critérios de aceite

- [x] `?periodo=painel&de&ate` lista as movimentações com a data do fato no intervalo exato; um recebimento às 03:59 do dia seguinte entra e às 04:00 não.
- [x] O total das entradas e o das perdas do atalho são os do card do Painel.
- [x] Com uma compra estornada no período, o atalho lista a compra e o estorno.
- [x] Os cards do topo dizem o período escolhido.
- [x] O chip aparece só no modo `painel` e "Limpar" volta ao padrão; `periodo=painel` inválido cai no padrão.
- [x] A tabela mostra a data do fato; o detalhe mostra "Lançada em" quando difere.
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes.

## 8. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `filters.schema.test.ts` | Lê `periodo=painel` com `de` e `ate` em ISO; escreve de volta; `de >= ate` ou sem fuso cai em `mes` |
| 2 | `utils.test.ts` | `periodRange('painel', …)` devolve os dois instantes dados, sem ajuste de meia-noite |
| 3 | `losses-filters.schema.test.ts` | `perda-periodo=painel` com `perda-de` e `perda-ate`; combina com `causa`; inválido cai em `mes` |
| 4 | `MovementsFilters.test.ts` | O chip aparece só no modo `painel`, com as datas em horário local, e "Limpar" volta ao padrão |
| 5 | `MovementsView.test.ts` | Abrir com `?tipo=entrada&periodo=painel&de&ate` pede à API `created_from` e `created_to` iguais aos instantes |
| 6 | `MovementsView.test.ts` | A aba de perdas com `perda-periodo=painel&causa=x` pede `occurred_from`, `occurred_to` e `cause` |
| 7 | `MovementsTable.test.ts` | A coluna de data mostra `effective_at` |
| 8 | `MovementDetailsDrawer.test.ts` | "Lançada em" só quando `created_at` e `effective_at` diferem em mais de 1 minuto |
| 9 | `MovementsFilters.test.ts` | O rótulo do filtro diz "Período (data do fato)" |
| 10 | `MovementsView.test.ts` | Trocar de aba mantém as chaves de cada uma (regressão do caso 07 da Transactions 20) |
| 11 | `service.test.ts` | `include_reversals=true` só no modo `painel` com tipo; fora dele, nada |
| 12 | `MovementsSummaryCards.test.ts` | Cada período gera o sufixo da tabela da §5 |
| 13 | `MovementsView.test.ts` | Abrir o atalho de compras mostra a compra e o estorno dela |
