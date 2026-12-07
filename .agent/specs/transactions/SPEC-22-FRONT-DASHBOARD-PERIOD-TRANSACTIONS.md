# Transactions 22 — Movimentações: período pela data do fato e "Período do painel"

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (ajustada em 2026-12-07; a versão de 05/12, Transactions 21, foi implementada nesta branch) |
| Camada       | Frontend |
| Dependências | Merge da `feat/count-and-label` na `feat/dashboard` (decisões 76 e 101); Inventory 46 (período da API pela data do fato, `include_reversals` e a borda do ciclo); na CAL, Transactions 21 (`FRONT-MANUAL-MOVEMENTS-BACK`: a aba "Perdas declaradas" saiu e a Perda manual voltou) |
| Bloqueia     | Dashboard 08 e 12 (atalhos "Compras recebidas", "Perdas" e "Maiores compras") |
| Referência   | [Acordo do dashboard](../../docs/dashboard/ACORDO.md) decisões 11, 30, 58, 79, 85 e 98, e a decisão 4 de 2026-12-07 (atalho de perdas por `waste`); F12 e F25; [Inventory 46](../inventory/SPEC-46-MOVEMENTS-BY-FACT-DATE-INVENTORY.md); [Inventory 45](../inventory/completed/SPEC-45-LOSSES-BY-CAUSE-INVENTORY.md) |

> **Revisão 3 (2026-12-07) — ajuste pela CAL de 06/12 e pelo período por ciclo (renumeração da decisão 91):** era a Transactions 21; o número 21 é da Transactions 21 da `feat/count-and-label` (`FRONT-MANUAL-MOVEMENTS-BACK`). O que muda: (1) **sai a aba "Perdas declaradas" e o modo `perda-periodo`** (`perda-periodo=painel`, `perda-de`, `perda-ate`, o atalho por `causa=`): a CAL tirou a aba de Movimentações e a perda virou linha `waste` do livro (Inventory 39 da CAL; decisão 2 de 2026-12-07). (2) **O atalho do card de perdas** abre Movimentações filtrada por `waste` (`?tipo=descarte`, a palavra da CAL para `waste`), no modo `painel`, com os estornos (decisão 4). Não há atalho por categoria (D7). (3) **O "Período do painel" é a janela do ciclo** `(corte anterior, corte]` (decisões 11 e 79), mandada como dois instantes com 1 µs a mais (Inventory 46, D6); sai o texto "O dia do painel vira às 4 h.", que falava do dia operacional do período por dias. (4) Referências: Inventory 40 → 46, Inventory 39 → 45. Os casos 3, 6 e 10 saem; entram os casos 14 a 17. As Revisões 1 e 2 abaixo descrevem a versão de 05/12.

> **Revisão 1 (2026-12-04) — conferência com a `feat/count-and-label`:** o atalho de compras passa a pedir os estornos, os cards do topo passam a dizer o período e os períodos citados na §3 foram corrigidos (`todos` não existe em Movimentações).

> **Revisão 2 (2026-12-05) — implementação:** (1) A aba de perdas lê `GET /stock-count/declared-losses` (Stock-Count 27), não `/inventory/declared-losses` como a §4 diz; os parâmetros `occurred_from`, `occurred_to` e `cause` são os mesmos, e o caminho não mudou. (2) `lossPeriodRange` passa a receber os filtros (período e instantes), e `LossesFilters` ganha `from` e `to`. (3) Fora da lista, na própria feature: `components/PanelPeriodNotice.vue`, o selo das duas abas (`BaseBadge` tom `info` com "Período do painel: …", "O dia do painel vira às 4 h." e "Limpar"), com quebra de linha liberada porque no celular as datas eram cortadas; `components/DeclaredLossesTab.vue` (liga os instantes); `composables/useMovementsFilters.ts` e `useDeclaredLossesFilters.ts` (escolher "painel" à mão não faz nada e outro período apaga os instantes); `views/MovementsView.stories.ts` (chave do cache com `includeReversals` e a story `PeriodoDoPainel`). (4) A coluna da tabela virou "Código / Data do fato"; ela já mostrava o `effective_at`, e o caso 7 confirma. (5) Testes: os casos 1 e 11 ficaram em `schemas/filters.schema.test.ts` (o `toListParams` é testado lá; não há `service.test.ts` em `movements`), e `components/MovementsFilters.test.ts` foi criado (casos 4 e 9). _(Revisão 3: o que fala da aba de perdas não vale mais.)_

> Os arquivos abaixo foram conferidos em `origin/feat/count-and-label` (`f1a1ef9`, 2026-12-07). Esta spec só se implementa **depois** do merge da CAL na `feat/dashboard`.

---

## 1. Objetivo

Duas coisas, para o clique do Painel bater com o número do card:
1. **A data do fato.** O período da lista e dos cards de Movimentações é o da **data do fato** (`effective_at`), como a Inventory 46 decide no backend. A tela diz isso e mostra essa data.
2. **Período do painel.** O painel conta compras e perdas pela janela do ciclo, entre dois instantes de corte de contagem (decisões 11 e 79); os períodos de Movimentações são dias de calendário à meia-noite. Os atalhos do Painel mandam o **intervalo exato** em instantes, e a lista os aceita num modo "Período do painel".

## 2. Escopo

**Dentro do escopo**
- Modo `painel` do período, por URL, em Movimentações (`?periodo=painel&de=<ISO>&ate=<ISO>`).
- Chip "Período do painel" com as datas e o botão "Limpar".
- Coluna e detalhe mostram a data do fato; rótulos do filtro dizem "data do fato".
- No modo `painel`, a lista pede os estornos junto do tipo (`include_reversals`): compras (`tipo=entrada`) e perdas (`tipo=descarte`).
- Os cards do topo de Movimentações dizem o período escolhido, no lugar do "no mês" fixo.

**Fora do escopo**
- Mudar o backend (Inventory 46).
- A aba "Perdas declaradas" e o filtro por causa: saíram na CAL (Transactions 21 de lá).
- Trocar os períodos fixos ("Hoje", "7 dias", "Este mês", "Personalizado") por dias operacionais ou por ciclo.
- Escolher o período do painel na tela: ele só vem por link.
- Filtrar a lista por categoria de perda (D7).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/movements/types.ts` | alterar | `PeriodPreset` ganha `'painel'`; os filtros levam `from`/`to` em ISO |
| `frontend/src/features/movements/schemas/filters.schema.ts` | alterar | Lê e escreve `periodo=painel` com `de` e `ate` em ISO |
| `frontend/src/features/movements/utils.ts` | alterar | `periodRange` aceita o modo `painel` e devolve os instantes dados |
| `frontend/src/features/movements/components/MovementsFilters.vue` | alterar | Chip "Período do painel" (§5) e rótulo "data do fato" |
| `frontend/src/features/movements/components/PanelPeriodNotice.vue` | alterar (existe desta branch, de 05/12) | Só a aba de movimentações; sai a linha "O dia do painel vira às 4 h." |
| `frontend/src/features/movements/components/MovementsTable.vue`, `MovementDetailsDrawer.vue` | alterar | Coluna "Data do fato" e a data do lançamento (§5) |
| `frontend/src/features/movements/service.ts` | alterar | `toListParams` envia `include_reversals` no modo `painel` com tipo |
| `frontend/src/features/movements/components/MovementsSummaryCards.vue`, `views/MovementsView.vue` | alterar | Os cards recebem o período e montam os rótulos (§5) |
| `frontend/src/features/movements/composables/useMovementsFilters.ts` | alterar | Escolher "painel" à mão não faz nada e outro período apaga os instantes; sai o que tratava as chaves da aba de perdas |
| `frontend/src/features/movements/constants.ts`, `fixtures.ts`, `README.md` | alterar | Rótulos; fixtures; nota |
| `frontend/src/features/movements/schemas/losses-filters.schema.ts`, `components/DeclaredLossesTab.vue`, `DeclaredLossesFilters.vue`, `composables/useDeclaredLossesFilters.ts` | remover (merge) | O que a versão de 05/12 pôs na aba de perdas. A CAL apagou esses arquivos e esta branch os alterou: no merge, o conflito "alterado e apagado" se resolve apagando |
| Testes do §8 | alterar/criar | — |

Conferido em `origin/feat/count-and-label` (`f1a1ef9`):
- `readMovementsQuery` aceita `periodo` em `hoje|7-dias|mes|personalizado` (padrão `mes`) e `de`/`ate` como `YYYY-MM-DD`; `PeriodPreset = 'hoje' | '7-dias' | 'mes' | 'personalizado'`; `MOVEMENTS_QUERY_KEYS` = `busca`, `tipo`, `origem`, `categoria`, `periodo`, `de`, `ate`, `pagina`.
- `TYPE_FILTERS` (em `constants.ts`): `entrada` → `purchase`; `descarte` → `waste` (com o comentário "the old manual Perda has the same type: the filter brings both"); as palavras antigas (`saida`, `perda`, `ajuste`) caem em todos os tipos.
- `service.toListParams` não envia `include_reversals` (a CAL não tem o parâmetro; ele é da Inventory 46).
- O `README.md` da feature diz: "A aba de perdas e 'Minhas movimentações' saíram da tela da web (Transactions 21)". Os componentes `DeclaredLoss*` não existem na CAL.
- `MovementsSummaryCards.vue` tem os rótulos fixos "no mês".

## 4. Contrato consumido

`GET /inventory/movements?created_from&created_to` e `GET /inventory/movements/summary` (período pela data do fato, Inventory 46). Parâmetro novo na lista: `include_reversals=true` (Inventory 46).

## 5. Especificação

**Modo `painel`.** `periodo=painel` só vale com `de` e `ate` em ISO 8601 (instantes com fuso, aceitando microssegundos) e `de < ate`; senão cai no padrão (`mes`). A lista e os cards usam os dois instantes tal como vêm, sem ajustar para meia-noite. Os atalhos do painel mandam `de = corte anterior + 1 µs` e `ate = corte + 1 µs` (Inventory 46, D6); a tela não soma nem tira nada. O seletor de período mostra "Período do painel" como opção **somente enquanto a URL está nesse modo**; escolher outro período o tira.

**Chip.** Acima da tabela, `BaseBadge`/chip "Período do painel: 23/11, 15:42 a 30/11, 16:05" (fuso `America/Sao_Paulo`, até o minuto) e o botão "Limpar" (volta ao padrão). Sem texto de apoio (P1).

**Data do fato.** A coluna de data da tabela e do detalhe é a **data do fato** (`effective_at`), e o rótulo do filtro de período fica "Período (data do fato)". Quando `created_at` difere de `effective_at` em mais de 1 minuto (compra com recebimento retroativo, linha de contagem), o detalhe mostra também "Lançada em {data}" (proposta, sem frame). A ordem da lista não muda (Inventory 46 D2).

**Compras recebidas.** `?tipo=entrada&periodo=painel&de=…&ate=…` lista as compras do ciclo **e os estornos delas**: no modo `painel`, com um tipo escolhido, a lista envia `include_reversals=true`. O card "Entradas" é o valor do card do Painel.

**Perdas.** `?tipo=descarte&periodo=painel&de=…&ate=…` lista as linhas `waste` do ciclo e os estornos delas (decisão 4). A soma é o card "Perdas" do Painel (Inventory 45; Inventory 46, caso 21). O card "Descartes" do topo é o mesmo valor.

Fora do modo `painel`, o filtro por tipo segue como hoje.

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
| D1 | Um modo `painel` por instantes, em vez de converter o ciclo em dias de calendário | O ciclo vai de um corte de contagem a outro, a qualquer hora; arredondar para a meia-noite deixaria o clique do Painel com população diferente do card (decisão 11) |
| D2 | O modo só aparece quando a URL o traz | O painel é a única origem; o usuário não escolhe esse período à mão |
| D3 | Sem mudar os períodos fixos | Fora do escopo; "Hoje" e "Este mês" seguem a meia-noite local |
| D4 | A coluna mostra a data do fato | O período filtra por ela; mostrar a do lançamento faria uma linha aparecer num período que não a contém |
| D5 | Os estornos só são pedidos no modo `painel` | É onde a lista precisa conferir com um número; o filtro "Entrada" ou "Descarte" usado à mão não muda |
| D6 | O sufixo do rótulo segue o período escolhido | "no mês" com o período do painel diria uma coisa que o número não é |
| D7 | Sem atalho por categoria de perda | A decisão 4 leva o card a Movimentações por `waste`; a lista não tem filtro de categoria, e criar um pede backend (as categorias saem da Inventory 45). A divisão por causa fica no card do Painel |
| D8 | A borda do ciclo vem pronta no link (+1 µs) | Uma regra só, a da Inventory 46 D6; a tela não sabe o que é ciclo |

## 7. Critérios de aceite

- [ ] `?periodo=painel&de&ate` lista as movimentações com a data do fato no intervalo exato; uma linha datada no instante do corte final entra, e uma no corte inicial, não (com os instantes +1 µs).
- [ ] O total das entradas e o das perdas do atalho são os dos cards do Painel.
- [ ] Com uma compra estornada no ciclo, o atalho lista a compra e o estorno; o mesmo para uma perda estornada.
- [ ] Os cards do topo dizem o período escolhido.
- [ ] O chip aparece só no modo `painel` e "Limpar" volta ao padrão; `periodo=painel` inválido cai no padrão.
- [ ] A tabela mostra a data do fato; o detalhe mostra "Lançada em" quando difere.
- [ ] Nenhuma chave `perda-*` nem `aba=perdas` é lida ou escrita.
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes.

## 8. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `filters.schema.test.ts` | Lê `periodo=painel` com `de` e `ate` em ISO (com microssegundos); escreve de volta igual; `de >= ate` ou sem fuso cai em `mes` |
| 2 | `utils.test.ts` | `periodRange('painel', …)` devolve os dois instantes dados, sem ajuste de meia-noite nem de microssegundos |
| ~~3~~ | — | Saiu (aba de perdas) |
| 4 | `MovementsFilters.test.ts` | O chip aparece só no modo `painel`, com as datas em horário local até o minuto, e "Limpar" volta ao padrão |
| 5 | `MovementsView.test.ts` | Abrir com `?tipo=entrada&periodo=painel&de&ate` pede à API `created_from` e `created_to` iguais aos instantes |
| ~~6~~ | — | Saiu (aba de perdas) |
| 7 | `MovementsTable.test.ts` | A coluna de data mostra `effective_at` |
| 8 | `MovementDetailsDrawer.test.ts` | "Lançada em" só quando `created_at` e `effective_at` diferem em mais de 1 minuto |
| 9 | `MovementsFilters.test.ts` | O rótulo do filtro diz "Período (data do fato)" |
| ~~10~~ | — | Saiu (troca de aba) |
| 11 | `filters.schema.test.ts` | `include_reversals=true` só no modo `painel` com tipo; fora dele, nada |
| 12 | `MovementsSummaryCards.test.ts` | Cada período gera o sufixo da tabela da §5 |
| 13 | `MovementsView.test.ts` | Abrir o atalho de compras mostra a compra e o estorno dela |
| 14 | `filters.schema.test.ts` | `?tipo=descarte&periodo=painel&de&ate` vira `movement_type=waste`, `include_reversals=true` e os dois instantes |
| 15 | `MovementsView.test.ts` | Abrir o atalho de perdas mostra a perda e o estorno dela |
| 16 | `filters.schema.test.ts` | `aba=perdas`, `perda-periodo`, `perda-de`, `perda-ate` e `causa` na URL são ignorados e não voltam na escrita |
| 17 | `PanelPeriodNotice.test.ts` | O chip não tem a linha "O dia do painel vira às 4 h." |

## 9. Perguntas em aberto

| # | Pergunta | Opções | Recomendação |
|---|----------|--------|--------------|
| P1 | Texto de apoio do chip, que antes dizia "O dia do painel vira às 4 h." (não há frame do período por ciclo, decisão 90) | (a) sem texto de apoio; (b) "Entre duas contagens de fechamento."; (c) esperar o frame | **(a)**: as duas datas com hora já dizem o intervalo; um texto novo de tela precisa de aprovação |
