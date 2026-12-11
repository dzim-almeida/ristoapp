# Sales 21 — Vendas sem baixa nem divergência (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-04) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Sales 20 (backend: lançamento sem escrita no livro, sem divergência, cancelamento sem senha) |
| Bloqueia     | — (vai no mesmo PR da Sales 20: sem esta spec, Conferência, Resultado e Histórico falham no zod) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisão 118; [acordo da baixa](../../../docs/stock-count/archive/ACORDO-BAIXA.md) decisões 59 a 62; [Sales 20](./SPEC-20-ANALYTIC-SALES-SALES.md) §4 e §5.1; Figma K01 a K05 em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md) (§3, "K · Vendas") |

> **Revisão 1 (2026-12-03) — escrita em conjunto:** o usuário pediu para escrever todas as specs pendentes de uma vez. As perguntas abertas ficaram com a recomendação, a confirmar na revisão do conjunto: (1) "Cancelar lançamento" fica no cabeçalho do resultado e também no menu da linha (D2); (2) a URL antiga `/vendas/divergencias` vira um redirecionamento para Vendas com o aviso do K05 (D3); (3) o filtro de situação passa a `?situacao=cancelado` e aceita `estornado` dos links antigos (D4).

> **Revisão 2 (2026-12-04) — implementação:** feita na branch `feat/count-and-label`, conferida com os frames K01 a K04 do Figma. Ajustes e decisões de código:
> - **Revenda na conferência:** o `PreviewItemOut` não traz `is_resale`. A tela marca como revenda o insumo que o rascunho mandou para um item de revenda (vínculo do pareamento ou linha manual, `resaleItemIds`); o resultado usa o `is_resale` do `PostingItemOut`.
> - **Arquivos de apoio novos:** `composables/useExpectedItems.ts` (busca, tipo e página no cliente, D5) e `components/ExpectedItemsFilters.vue` (a barra "Buscar insumo..." e "Todos os tipos"), usados pela conferência e pelo resultado; testes novos `ReviewSummaryCards.test.ts` e `ReviewNotices.test.ts`.
> - **Diálogo K04:** recebe só `{ id, code, period_start, period_end, items_count }`, para abrir também pela linha do histórico (D2). `POSTING_ALREADY_REVERSED` fica no diálogo e recarrega as vendas; `POSTING_NOT_FOUND` fecha e avisa na página. O cancelamento recarrega `['sales']` e `['stock-count']` (as contagens deixam de comparar com o lançamento) e não mais `['inventory']`.
> - **Selo "Cancelado":** tom neutro com ícone de "x", como o K01; "Confirmado" ganha o ícone de "check". O aviso "Cancelado em ..." do resultado fica neutro, no lugar do âmbar do estorno.
> - **Aviso "info":** o `BaseAlert` não tem `tone="info"`; o "info" do §7 sai como `tone="neutral"` com o ícone `Info`, como nas outras telas da série.
> - **Sobreposição:** o `OverlapNotice` ganha a prop `consequence`, que só a conferência liga (frase do K02); a Nova venda segue só com os dias.
> - **Fixtures:** os nomes de marca dos frames ("Chopp Brahma") viram nomes fictícios nos dados de conferência e resultado.

---

## 1. Objetivo

Vendas deixa de baixar o estoque (59): confirmar grava o consumo esperado pelas fichas, que a contagem compara com o real (60 a 62). As telas trocam saldo, divergência e "baixa" por consumo esperado; "Estornado" vira "Cancelado", e cancelar pede só a justificativa.

## 2. Escopo

**Dentro do escopo**

- Histórico (K01), Conferência (K02), Resultado (K03), diálogo de cancelar (K04) e os estados do K05.
- Saída da tela, da rota, dos schemas e dos componentes de divergência; saída de saldo, "abaixo do mínimo" e senha.
- Textos do Pareamento e da Nova venda que falam em baixa (§3, "Textos a trocar").

**Fora do escopo**

- O aviso de saldo desatualizado no Estoque: Inventory 32 (sai de lá).
- O relatório da contagem que usa as vendas: Stock-Count 21.
- Importação, pareamento (regras), período, ritmo e registro manual: não mudam.

## 3. Inventário do Figma

| Frame | O que entra | Componente |
|-------|-------------|------------|
| K01 | Subtítulo "Lance as vendas do caixa. Elas não baixam o estoque: a contagem compara o consumo real com o esperado por elas."; "Ritmo: Semanal" e "Novo Lançamento"; lembrete âmbar "Última venda lançada há {n} dias" / "As vendas estão lançadas até {data}. Sem elas, a contagem não compara o consumo dos insumos de uso direto." com "Lançar vendas"; três cartões: LANÇAMENTOS NO MÊS ("último: {período}"), CONSUMO ESPERADO ("pelas fichas, no custo da época"), COBERTURA DA RECEITA ("último lançamento"); filtros "Todas as situações", "Todas as origens", "Todo o período"; colunas LANÇAMENTO, PERÍODO, COBERTURA ("{x}% unidades"), INSUMOS, SITUAÇÃO (Confirmado, Cancelado), RESPONSÁVEL; dois cartões de orientação: "Cancelar um lançamento pede só a justificativa: o estoque não muda. O relatório da contagem deixa de comparar com essas vendas." e "As vendas mostram o consumo esperado pelas fichas. Quem baixa o bruto é a contagem; o semi-preparado sai na leitura da etiqueta." | `SalesView`, `PostingsSummaryCards`, `PostingsTable`, `SalesGuidanceCards`, `PostingReminder` |
| K02 | "Conferência do Lançamento" / "Confira o consumo esperado pelas fichas antes de confirmar. Confirmar não muda o estoque."; aviso âmbar de período repetido "Já existem vendas lançadas em parte desse período" / "{dias} já estão no lançamento {código} ({período}). Lançar de novo conta esses dias duas vezes na comparação da contagem. O sistema só avisa: você decide."; aviso neutro "Fichas inativas: {n} pratos usam ficha inativa e contam mesmo assim ({nomes}). Inativar a ficha não desfaz uma venda que aconteceu."; cartões PERÍODO, COBERTURA DA RECEITA, CONSUMO ESPERADO ("{n} insumos"), FICHAS INATIVAS ("contam mesmo assim"); busca e "Todos os tipos"; colunas INSUMO ("{categoria} · bruto/revenda" ou "Semi-preparado"), ESPERADO, CUSTO MÉDIO, VALOR; rodapé "Confirmar grava o consumo esperado. Nada muda no estoque." e "Confirmar lançamento" | `ReviewView`, `ReviewNotices`, `ReviewSummaryCards`, `ReviewItemsTable` |
| K03 | "Lançamento {código}" com selo; "Vendas de {período} · enviado em {data} às {hora} por {nome}"; "Cancelar lançamento"; aviso neutro "Este lançamento não baixou nada do estoque. Ele entra na comparação das contagens que cobrem {período}, como consumo esperado."; cartões CONSUMO ESPERADO, COBERTURA DA RECEITA, PERÍODO, PRODUTOS DO CAIXA ("{n} ignorados"); colunas INSUMO, ESPERADO, VALOR (sem custo unitário) | `PostingDetailView`, `PostingHeader`, `PostingResultCards`, `PostingItemsTable` |
| K04 | "Cancelar o lançamento {código}?" / "Vendas de {período} · {n} insumos"; aviso "O estoque não muda. O lançamento sai da comparação das contagens, inclusive das já validadas, e fica no histórico como "Cancelado"."; Justificativa com "Obrigatória, de 10 a 400 caracteres."; "Voltar" e "Cancelar lançamento" | `ReversePostingDialog` |
| K05 | Selos Confirmado e Cancelado (os antigos `reversed` também); `VALIDATION_ERROR` "Escreva ao menos 10 caracteres."; `POSTING_ALREADY_REVERSED` "Este lançamento já foi cancelado."; link antigo de Divergências "As divergências não existem mais: as vendas só comparam com a contagem."; aviso de cancelado "Lançamento {código} cancelado. O estoque não mudou."; lembrete: em dia, nada; atrasado "Última venda lançada há {n} dias"; nunca lançado "Nenhuma venda lançada: lance o primeiro período"; lista vazia "Nenhum lançamento ainda. Lance as vendas do caixa para a contagem comparar o consumo." | Vários |

### 3.1. Textos a trocar (LINKS §3, "K · Vendas")

| Onde | Antes | Depois |
|------|-------|--------|
| `CoverageCard` | "da receita gera baixa de estoque" / "das unidades geram baixa de estoque" | "da receita entra na comparação" / "das unidades entram na comparação" |
| `CoverageCard` | "Produtos em Ignorar, como contadores e marcadores, não geram baixa e ficam fora da cobertura." | "Produtos em Ignorar, como contadores e marcadores, não entram na comparação e ficam fora da cobertura." |
| `PairingTable` | "Ignorado · não baixa e …" | "Ignorado" |
| `PairingTable` | Dica "A venda ainda baixa o estoque por esta ficha." | Sai |
| `ReviewNotices` | "baixam mesmo assim" | "contam mesmo assim" |
| `PairingView` | "Ele não vai baixar estoque" / "Eles não vão baixar estoque" | "Ele não entra na comparação" / "Eles não entram na comparação" |
| `NewPostingView`, `ReviewNotices` | "… e estornado em …" | "… e cancelado em …" |

## 4. Rotas e navegação

- `vendas-divergencias` (`/vendas/divergencias`) vira `redirect` para `vendas-historico` com `query: { aviso: 'divergencias' }`; o histórico mostra o aviso do K05 e limpa a query (D3).
- Vendas continua só do admin (`roles: ['admin']`).

## 5. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/sales/schemas/review.schema.ts` | alterar | §8 |
| `features/sales/schemas/posting.schema.ts` | alterar | `postingsSummarySchema` sem `open_shortfall_*`; `postingListSchema` sem `items_with_shortfall` |
| `features/sales/schemas/reversal.schema.ts` | alterar | Só `reason` (10 a 400, mensagem "Escreva ao menos 10 caracteres.") |
| `features/sales/schemas/filters.schema.ts` | alterar | D4 |
| `features/sales/schemas/shortfall.schema.ts` (+ teste) | apagar | Divergências |
| `features/sales/service.ts` | alterar | Saem `getShortfalls`, `getShortfallsSummary`, `resolveShortfalls`; `reversePosting(id, { reason })` |
| `features/sales/constants.ts`, `types.ts`, `utils.ts`, `fixtures.ts` | alterar | Sem divergência; `shortfallText` sai |
| `features/sales/route.ts` | alterar | §4 |
| `features/sales/composables/useShortfalls.ts`, `useShortfallsFilters.ts`, `useShortfallsSummary.ts`, `useResolveShortfall.ts` | apagar | — |
| `features/sales/composables/useReversePosting.ts` | alterar | Sem senha; `POSTING_ALREADY_REVERSED` |
| `features/sales/views/ShortfallsView.vue` (+ `.test.ts`, `.stories.ts`) | apagar | — |
| `features/sales/components/ShortfallsFilters.vue`, `ShortfallsNotice.vue` (+ teste), `ShortfallsSummaryCards.vue`, `ShortfallsTable.vue` (+ teste), `ResolveShortfallDialog.vue` (+ teste), `BelowMinimumTable.vue`, `ItemSituationBadge.vue` | apagar | Sem divergência nem mínimo |
| `features/sales/views/SalesView.vue` | alterar | Subtítulo, aviso das divergências, sem `ShortfallsNotice` |
| `features/sales/components/PostingsSummaryCards.vue` | alterar | Três cartões do K01 |
| `features/sales/components/PostingsTable.vue` | alterar | Cobertura com "{x}% unidades"; sem contagem de divergência; menu com "Cancelar lançamento" |
| `features/sales/components/PostingStatusBadge.vue` | alterar | `reversed` → "Cancelado" |
| `features/sales/components/SalesGuidanceCards.vue` | alterar | Os dois textos do K01 |
| `features/sales/components/PostingReminder.vue` | alterar | Textos do K01 e do K05 |
| `features/sales/views/ReviewView.vue`, `components/ReviewNotices.vue`, `ReviewSummaryCards.vue`, `ReviewItemsTable.vue` | alterar | K02 |
| `features/sales/views/PostingDetailView.vue`, `components/PostingHeader.vue`, `PostingResultCards.vue`, `PostingItemsTable.vue` | alterar | K03 |
| `features/sales/components/ReversePostingDialog.vue` | alterar | K04 |
| `features/sales/components/CoverageCard.vue`, `PairingTable.vue`, `views/PairingView.vue`, `views/NewPostingView.vue` | alterar | §3.1 |
| `features/sales/README.md` | alterar | Sem divergência |
| Stories das views alteradas | alterar | Respostas da Sales 20 |
| Testes do §11 | alterar | — |

Conferido no código (2026-12-03): nenhum arquivo fora de `features/sales` importa as divergências nem a rota `vendas-divergencias`; Vendas já é `roles: ['admin']`; `ReviewItemsTable` tem as colunas Saldo atual, Saída prevista, Saldo após, Custo e Situação e as abas "Todos os insumos" e "Só com problema"; `PostingItemsTable` tem Consumo, Custo, Saldo após e Situação.

### 5.1. Testes existentes que quebram

| Arquivo | O que fazer |
|---------|-------------|
| `schemas/review.schema.test.ts`, `posting.schema.test.ts`, `reversal.schema.test.ts`, `filters.schema.test.ts` | Fixtures da Sales 20; casos 1 a 4 |
| `components/PostingsSummaryCards.test.ts`, `PostingsTable.test.ts`, `ReviewItemsTable.test.ts`, `PostingItemsTable.test.ts`, `ReversePostingDialog.test.ts`, `PostingReminder.test.ts`, `PairingTable.test.ts` | Textos e colunas novas; casos 5 a 14 |
| `views/SalesView.test.ts`, `ReviewView.test.ts`, `PostingDetailView.test.ts`, `PairingView.test.ts`, `NewPostingView.test.ts` | Casos 15 a 20 |
| `views/ShortfallsView.test.ts`, `components/Shortfalls*.test.ts`, `ResolveShortfallDialog.test.ts`, `schemas/shortfall.schema.test.ts` | Apagar com os arquivos |

## 6. Contrato consumido

Sales 20 §4 e §5.1: a conferência, o resultado, o histórico e os cartões sem os campos de saldo, mínimo e divergência; `POST /sales/postings/{id}/reversal` com `{ reason }`; as rotas de divergência removidas.

## 7. Ações e erros

| Ação | Sucesso | Erro → texto |
|------|---------|--------------|
| Confirmar lançamento | Como hoje | Como hoje |
| Cancelar lançamento | Fecha; "Lançamento {código} cancelado. O estoque não mudou." (`tone="info"`); o lançamento recarrega | `VALIDATION_ERROR` em `reason` → "Escreva ao menos 10 caracteres." no campo; `POSTING_ALREADY_REVERSED` → "Este lançamento já foi cancelado." no diálogo, e o lançamento recarrega; `POSTING_NOT_FOUND` → "Lançamento não encontrado." |
| Abrir `/vendas/divergencias` | Histórico com "As divergências não existem mais: as vendas só comparam com a contagem." (`tone="info"`) | — |

## 8. Schemas

`review.schema.ts`:

- `previewItemSchema`: `item_id`, `name`, `category`, `unit`, `kind`, `requested`, `total_value`, `unit_cost`. Saem `min_stock`, `posted`, `shortfall`, `reason`, `balance_after`, `level_after`, `below_minimum_after`, `lots` e `previewLotSchema`.
- `previewSchema.summary`: saem `items_with_shortfall` e `items_below_minimum`.
- `postingItemSchema`: `item_id`, `name`, `category`, `kind`, `is_resale`, `unit`, `requested`, `total_value`.
- `postingSchema`: saem `below_minimum`, `shortfalls_pending` e `resolutions`.

`requested` é o consumo esperado na unidade de exibição; `total_value`, o valor dele pelo custo médio da confirmação.

## 9. Componentes e telas

- **Conferência (`ReviewItemsTable`):** colunas INSUMO (nome; abaixo "{categoria} · bruto", "{categoria} · revenda" ou "Semi-preparado"), ESPERADO, CUSTO MÉDIO ("R$ {custo}/{unidade}"; "—" sem custo), VALOR. Saem as abas; entram a busca por nome e o filtro "Todos os tipos" (bruto, semi-preparado, revenda), no cliente, com `BaseTableFooter` e 6 por página como hoje.
- **`ReviewSummaryCards`:** PERÍODO, COBERTURA DA RECEITA, CONSUMO ESPERADO ("{n} insumos"), FICHAS INATIVAS (`warnings` de `RECIPE_INACTIVE`, "contam mesmo assim"; o cartão some com zero).
- **`ReviewNotices`:** período repetido com o texto do K02; fichas e itens inativos com "contam mesmo assim".
- **Resultado:** aviso neutro do K03; `PostingResultCards` com CONSUMO ESPERADO, COBERTURA DA RECEITA, PERÍODO e PRODUTOS DO CAIXA (`products.length`, "{n} ignorados" pelos `target_kind === 'ignore'`); `PostingItemsTable` com INSUMO, ESPERADO e VALOR, busca e "Todos os tipos". O texto do cancelado: "Cancelado em {data} por {nome}. Justificativa: {texto}".
- **`ReversePostingDialog`:** título "Cancelar o lançamento {código}?", descrição "Vendas de {período} · {n} insumos", aviso e campo do K04, sem senha; "Voltar" e "Cancelar lançamento".
- **`PostingReminder`:** atrasado com o texto do K01 e "Lançar vendas"; nunca lançado "Nenhuma venda lançada: lance o primeiro período".
- **`PostingsTable`:** estado vazio "Nenhum lançamento ainda. Lance as vendas do caixa para a contagem comparar o consumo."; menu da linha com "Ver lançamento" e "Cancelar lançamento" (no confirmado).

## 10. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A rota e o status continuam `reversal`/`reversed`; só o rótulo vira "Cancelado" | Sales 20 D6 |
| D2 | "Cancelar lançamento" no cabeçalho do resultado (K03) e no menu da linha | O K03 mostra o botão; a LINKS §3 permite o menu |
| D3 | `/vendas/divergencias` redireciona com aviso | Links antigos (notificações, favoritos) não quebram; o K05 traz o texto |
| D4 | O filtro usa `?situacao=cancelado` e aceita `estornado` como sinônimo | URL no vocabulário da tela, sem quebrar link salvo |
| D5 | Busca e tipo da conferência e do resultado no cliente | A resposta já traz todos os insumos; sem rota nova |

## 11. Critérios de aceite

- [x] Conferência, Resultado e Histórico abrem com as respostas da Sales 20, sem saldo, mínimo nem divergência.
- [x] Cancelar pede só a justificativa e mostra "Cancelado".
- [x] Nenhuma tela, rota, schema ou texto de divergência; `/vendas/divergencias` leva a Vendas com o aviso.
- [x] Os textos do §3.1 trocados.
- [x] Os casos da §12 passam; `npm run test`, `vue-tsc` e `lint` limpos.

## 12. Casos de teste

**Schemas**
1. `previewSchema` e `postingSchema` aceitam as respostas da Sales 20.
2. `postingsSummarySchema` sem `open_shortfall_*`.
3. `reversalFormSchema`: justificativa curta → "Escreva ao menos 10 caracteres."; sem campo de senha.
4. Filtro: `cancelado` e `estornado` viram `reversed`; `reversed` vira `cancelado` na URL.

**Componentes**
5. `PostingsSummaryCards`: três cartões do K01.
6. `PostingsTable`: "Cancelado" no `reversed`; menu com "Cancelar lançamento" só no confirmado; estado vazio.
7. `ReviewItemsTable`: colunas do K02; busca e tipo filtram.
8. `ReviewSummaryCards`: FICHAS INATIVAS só com aviso de ficha.
9. `ReviewNotices`: "contam mesmo assim".
10. `PostingItemsTable`: INSUMO, ESPERADO e VALOR.
11. `PostingResultCards`: PRODUTOS DO CAIXA com os ignorados.
12. `ReversePostingDialog`: envia `{ reason }`; `POSTING_ALREADY_REVERSED` mostra o texto.
13. `PostingReminder`: atrasado e nunca lançado.
14. `PairingTable`: "Ignorado" sem "não baixa" e sem a dica.

**Views**
15. `SalesView`: subtítulo do K01; sem aviso de divergências.
16. `/vendas/divergencias` → histórico com o aviso; a query some.
17. `ReviewView`: "Confirmar grava o consumo esperado. Nada muda no estoque."
18. `PostingDetailView`: aviso do K03; cancelar mostra "Lançamento {código} cancelado. O estoque não mudou."
19. `PairingView`: "não entra na comparação".
20. `NewPostingView`: "… e cancelado em …".
