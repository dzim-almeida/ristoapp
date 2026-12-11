# Sales 14 — Conferência e resultado do lançamento (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-20) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Sales 05, Sales 06, Sales 08, Sales 12, Sales 13 |
| Bloqueia     | Sales 15 |
| Referência   | [Acordo](../../../docs/sales/ACORDO.md) decisões 12, 15, 23, 24, 32 e 34; Figma "Conferência (Light)" (`653:327`) e "Resultado do Lançamento (Light)" (`654:2`), fileKey `uQ1EIUdvEy6pG1Uu570cXb`; [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3.9; skill `design` |

> **Revisão 1 (2026-11-20) — implementação:** (1) **Contrato real:** os schemas seguem `PreviewOut`, `PostingOut` e `PostingDetailOut` do código (decimais em texto; `unit_cost`, `products`, `resolutions` e `reversal` validados). O corpo do arquivo usa o `revenue` da linha lida (o `total_revenue` do §8 não existe na linha); o mapeamento das linhas virou `productRows` em `utils.ts`, usado também pelo pareamento. (2) **"Saída prevista"** é o `requested` (o frame mostra "−8,7 kg" com 6,4 kg de saldo); na linha "só havia lote vencido" o frame mostra "0 L", mas o código mostra o pedido ("−0,8 L"), coerente com as outras linhas. As quantidades saem sem zeros à direita ("3 L", não "3,0 L"). (3) **Propostas usadas como escritas:** (b) a dica da cobertura (o cartão é focável e abre o `BaseTooltip`), (c) "Lançamento VD-2026-007 confirmado.", (d) o aviso do estorno, (e) e (f); mais "Calculando a conferência...", "Voltar para o registro" (manual), "Das unidades vendidas" (cobertura sem receita), "Nenhum insumo baixado." e "resolvida" quando a divergência foi toda resolvida. (4) **Avisos:** os três em `BaseAlert` âmbar, como pede o §9.3 (no frame "Fichas inativas" é neutro); a sobreposição reaproveita o `OverlapNotice` da Sales 11. (5) **Etapas:** o `PostingStepper` ganhou o check verde nas etapas já feitas, como no frame. (6) **Selos:** `ItemSituationBadge` local (fora da lista) para "Divergência", "Abaixo do mínimo" e "Baixado" (neutro na conferência, verde no resultado, como nos frames); os níveis em `LEVEL_LABELS`, escritos em caixa alta pelo selo. (7) **Navegação:** `usePostingDraftGuard('any')` aceita o registro manual; a confirmação passa o código em `history.state.confirmed`, lido uma vez; "Resolver divergências" leva a `SHORTFALLS_ROUTE_NAME` sem filtro (a Sales 15 decide o filtro); "Ver no estoque" tem o nome acessível "Ver no estoque: {insumo}". (8) **Fora da lista:** `fixtures.ts`, `usePairing.ts` (`productRows`), `usePostingDraftGuard.ts`, `PostingStepper.vue`, `ItemSituationBadge.vue`, `salesKeys.posting`. (9) axe sem violações nas stories ComProblemas, SemProblemas, ComAvisos, Confirmado e Estornado; capturas em 1280 e 390 px sem rolagem horizontal da página (as tabelas rolam no cartão, como no pareamento). (10) Revisão `code-review`: aprovado com ressalvas (só sugestões).

> **Revisão 2 (2026-11-20) — verificação final:** (1) o aviso do estorno não repete o ponto final da justificativa ("Justificativa: Arquivo do dia errado." e não "errado.."); teste em `PostingDetailView.test.ts`. (2) Na conferência, o subtítulo do semi-preparado mostra de onde sai o que é baixado (`lots` do backend): com saldo sem lote e um lote vencido, aparece "Semi-preparado · Sem lote" e a falta como "só havia lote vencido", porque o lote vencido nunca é baixado.

> **Revisão 3 (2026-11-20) — sugestões da revisão aplicadas:** (1) a conferência com rascunho e sem período mostra "Informe o período das vendas antes da conferência." com o caminho de volta, em vez de uma tela em branco; (2) o resultado nomeia a seção pelo título só quando ele existe; carregando ou com erro, o nome é "Lançamento".


> **Revisão 4 (2026-11-21) — relatório "Correções para Vendas", item 4:** (1) A conferência abre em "Todos os insumos", agora a primeira aba; os problemas continuam no topo da lista (substitui D2 e o §9.5; casos 10 e 20 ajustados). (2) No resultado, "Resolver divergências (N)" e "Estornar lançamento" ficam num menu "Ações" (`BaseDropdownMenu`), como no detalhe do insumo; o menu some quando não há ação (estornado).

> **Revisão 5 (2026-11-22) — aviso de sobreposição (pedido do usuário):** na conferência, o aviso de período já lançado perde a frase final "Lançar de novo baixaria esses dias duas vezes. O sistema só avisa: você decide." (mesmo `OverlapNotice` da Sales 11).

> **Revisão 6 (2026-11-23) — divergências à vista (pedido do usuário):** "Resolver divergências (N)" sai do menu "Ações" do resultado (revisão 4), que fica só com "Estornar lançamento". No lugar, o aviso `ShortfallsNotice` acima dos cartões ("N insumos com divergência neste lançamento", a consequência e o botão), só num lançamento confirmado com divergência pendente.


> **Revisão 7 (2026-12-04) — Sales 21:** conferência e resultado mostram o consumo esperado pelas fichas, sem saldo, mínimo, situação nem lote: as abas "Todos os insumos"/"Só com problema" dão lugar à busca e ao filtro de tipo, o cartão "Atenção" a "Fichas inativas", e o resultado perde a tabela de abaixo do mínimo. O aviso de sobreposição da conferência volta a dizer o efeito (agora na comparação da contagem). Ver a [Sales 21](./SPEC-21-FRONT-ANALYTIC-SALES-SALES.md).
---

## 1. Objetivo

1. **Conferência** (`/vendas/novo/conferencia`, "Etapa 3 de 4", ou "Etapa 2 de 3" no manual): mostrar, **sem baixar nada**, o efeito no estoque: resumo primeiro (período, sobreposição, cobertura, consumo e custo, divergências e insumos abaixo do mínimo) e, em "Ver tudo", a tabela por insumo, com os problemas primeiro e o lote de cada semi-preparado (decisão 34).
2. **Confirmar** o lançamento (rota única, decisão 10) e levar ao resultado.
3. **Resultado** (`/vendas/:postingId`): o lançamento como foi gravado, com os insumos abaixo do mínimo e atalho para o estoque, o consumo e o custo por insumo, o estado (confirmado ou estornado) e as ações "Resolver divergências" e "Estornar lançamento" (o diálogo é da Sales 15).

## 2. Escopo

**Dentro do escopo**
- `ReviewView` e `PostingDetailView`, o corpo do `preview` e do `confirm` a partir do estado, os tratamentos de erro e o fim do fluxo.

**Fora do escopo**
- O diálogo de estorno e a tela de divergências: Sales 15 (esta spec só navega e abre os pontos de entrada).

## 3. Inventário do Figma

**Conferência** (frame `653:327`, lido em 2026-11-18)

| Elemento | Texto exato |
|----------|-------------|
| Topo | "Voltar para o pareamento"; "Conferência do Lançamento"; "Veja o efeito no estoque antes de confirmar. Nada é baixado até você confirmar."; etapas "Envio · Pareamento · Conferência · Confirmação", "Etapa 3 de 4" |
| Cartões | "PERÍODO" `8 dias` "08/11 a 17/11/2026"; "COBERTURA DA RECEITA" `92%` "88% das unidades"; "CONSUMO E CUSTO" `R$ 18.432,50` "48 insumos serão baixados"; "ATENÇÃO" `8 insumos` "3 divergências · 5 baixos" |
| Avisos | "Já existem vendas lançadas em parte desse período" / "08/11 e 09/11 já estão no lançamento VD-2026-007 (03/11 a 09/11/2026). Lançar de novo baixaria esses dias duas vezes. O sistema só avisa: você decide."; "Fichas inativas" / "2 pratos usam ficha inativa e baixam mesmo assim: Pizza Quatro Queijos G e Executivo de Tilápia. Inativar a ficha não desfaz uma venda que já aconteceu." |
| Abas | "Só com problema (8)" · "Todos os insumos (48)" |
| Tabela | "Insumo · Saldo atual · Saída prevista · Saldo após · Custo · Situação". Exemplos: "Frango (peito)" "Proteínas" `6,4 kg` `−8,7 kg` `0 kg` `R$ 217,50` "DIVERGÊNCIA" "faltam 2,3 kg"; "Molho da casa" "Semi-preparado · lote OP-2026-084 (vence 20/11)" `3,0 L` `−1,2 L` `1,8 L` `R$ 38,40` "ABAIXO DO MÍNIMO" "mínimo 2 L"; "Molho de tomate rústico" "Semi-preparado · lote OP-2026-071 vencido" `2,0 L` `0 L` `2,0 L` `R$ 0,00` "DIVERGÊNCIA" "só havia lote vencido" |
| Rodapé | "Página 1 de 2"; "Voltar"; "3 divergências serão registradas e podem ser resolvidas depois."; primário "Confirmar lançamento" |

**Resultado** (frame `654:2`)

| Elemento | Texto exato |
|----------|-------------|
| Topo | "Voltar para Vendas"; "Lançamento VD-2026-007" com o selo "CONFIRMADO"; "Vendas de 03/11 a 09/11/2026 · enviado em 10/11/2026 às 09:12 por Carlos André"; ações "Resolver divergências (3)" e "Estornar lançamento" |
| Cartões | "CONSUMO E CUSTO" `R$ 18.432,50` "48 insumos baixados"; "COBERTURA DA RECEITA" `92%` "88% das unidades"; "DIVERGÊNCIAS" `3 insumos` "Pendentes de resolver"; "ABAIXO DO MÍNIMO" `5 insumos` "Depois desta baixa" |
| Seção | "Insumos abaixo do mínimo": "Insumo · Saldo · Mínimo · Nível" e o link "Ver no estoque"; níveis "BAIXO", "CRÍTICO", "SEM ESTOQUE" |
| Seção | "Consumo e custo por insumo" `48`: "Insumo · Consumo · Custo · Saldo após · Situação"; "BAIXADO" ou "DIVERGÊNCIA" com "faltaram 2,3 kg"; subtítulos "Secos", "Revenda · Bebidas", "Semi-preparado · lote OP-2026-084"; "Página 1 de 8" |

**Sobra e divergências registradas (a aprovar):** (a) o **lote** do semi-preparado no resultado não existe no dado gravado (Sales 06, revisão 1): o resultado mostra "Semi-preparado" sem o lote; (b) o cartão da cobertura ganha uma dica (tooltip) com texto proposto: "Produtos em Ignorar, como contadores e marcadores, não geram baixa e ficam fora da cobertura." (fluxo V3, o caso "Pizza grande"); (c) a "Confirmação" da etapa 4 é a própria tela de resultado, com o aviso de sucesso proposto "Lançamento VD-2026-007 confirmado." (`BaseAlert` de sucesso); (d) lançamento estornado: aviso proposto "Estornado em 16/11/2026 às 10:02 por Marcos Silva. Justificativa: {texto}."; (e) a coluna "Saldo atual" da conferência é `saldo depois + baixado` (o backend devolve o saldo depois); (f) 6 linhas por página na tabela do resultado ("Página 1 de 8" para 48) e 6 na conferência ("Página 1 de 2" para 8 problemas).

## 4. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/sales/route.ts` | alterar | Rotas `vendas-conferencia` e `vendas-lancamento` (§5) |
| `frontend/src/features/sales/service.ts` | alterar | `previewPosting`, `confirmPosting`, `getPosting` (§8) |
| `frontend/src/features/sales/types.ts` | alterar | Tipos da conferência e do resultado |
| `frontend/src/features/sales/constants.ts` | alterar | Páginas, rótulos de situação e nível, textos |
| `frontend/src/features/sales/utils.ts` | alterar | Corpo do pedido, "saldo atual", quantidades e problemas (§9.1) |
| `frontend/src/features/sales/store.ts` | alterar | Resultado da conferência e `reset` ao confirmar |
| `frontend/src/features/sales/schemas/review.schema.ts` | criar | Zod de `PreviewOut` e `PostingDetailOut` |
| `frontend/src/features/sales/composables/usePostingPreview.ts` | criar | A conferência |
| `frontend/src/features/sales/composables/useConfirmPosting.ts` | criar | A confirmação e o que ela invalida |
| `frontend/src/features/sales/composables/usePosting.ts` | criar | Leitura do lançamento |
| `frontend/src/features/sales/components/ReviewSummaryCards.vue` | criar | Quatro cartões da conferência |
| `frontend/src/features/sales/components/ReviewNotices.vue` | criar | Sobreposição, arquivo estornado e fichas inativas |
| `frontend/src/features/sales/components/ReviewItemsTable.vue` | criar | Tabela por insumo (abas, lote) |
| `frontend/src/features/sales/components/PostingHeader.vue` | criar | Título, selo, subtítulo e ações do resultado |
| `frontend/src/features/sales/components/PostingResultCards.vue` | criar | Quatro cartões do resultado |
| `frontend/src/features/sales/components/BelowMinimumTable.vue` | criar | Insumos abaixo do mínimo |
| `frontend/src/features/sales/components/PostingItemsTable.vue` | criar | Consumo e custo por insumo |
| `frontend/src/features/sales/views/ReviewView.vue` | criar | A conferência |
| `frontend/src/features/sales/views/PostingDetailView.vue` | criar | O resultado |
| `frontend/src/features/sales/views/ReviewView.stories.ts` | criar | Stories (caso 24) |
| `frontend/src/features/sales/views/PostingDetailView.stories.ts` | criar | Stories (caso 25) |
| `frontend/src/features/sales/views/ReviewView.test.ts` | criar | Casos 13 a 20 |
| `frontend/src/features/sales/views/PostingDetailView.test.ts` | criar | Casos 21 a 23 |
| `frontend/src/features/sales/schemas/review.schema.test.ts` | criar | Caso 01 |
| `frontend/src/features/sales/utils.test.ts` | alterar | Casos 02 a 07 |
| `frontend/src/features/sales/service.test.ts` | alterar | Casos 08 e 09 |
| `frontend/src/features/sales/components/ReviewItemsTable.test.ts` | criar | Casos 10 e 11 |
| `frontend/src/features/sales/components/PostingItemsTable.test.ts` | criar | Caso 12 |

Conferido no código (2026-11-18):
- `POST /sales/postings/preview` (Sales 05) devolve `period`, `overlaps`, `reversed_postings`, `coverage`, `summary`, `warnings` e `items` já em ordem de problemas primeiro, com `unit`, `requested`, `posted`, `shortfall`, `reason`, `total_value`, `balance_after`, `level_after`, `below_minimum_after`, `category`, `min_stock` e `lots`; `POST /sales/postings` (Sales 06) devolve `PostingOut` (201); `GET /sales/postings/{id}` (Sales 08) devolve `PostingDetailOut`.
- O corpo é o `PostingRequest` único (arquivo: `rows` + `file`; manual: `lines`; os dois com o período); o estado vem do `store.ts` das Sales 11 a 13.
- O frontend de Movimentações só aceita a origem `sales` depois da Transactions 17: **sem ela, a primeira confirmação em ambiente real quebraria a lista** (acordo F13); o roteiro põe a Transactions 17 antes.
- `BaseStatCard`, `BaseTable`, `BasePagination`, `BaseBadge`, `BaseAlert`, `BaseTooltip`, `BaseSegmentedControl`, `BaseButton` já existem; o nível de estoque tem selo no estoque (`StockLevelBadge` em `features/inventory`), mas **o `sales` não importa de outra feature**: os selos de nível e de situação são locais.
- O link "Ver no estoque" leva à rota do detalhe do insumo do estoque pelo nome escrito como texto, `estoque-insumo` com o parâmetro `itemId` (`ITEM_DETAIL_ROUTE_NAME`, `features/inventory/route.ts:8`; caminho `insumos/:itemId`, linha 41).

## 5. Rota e navegação

`vendas-conferencia`: `{ path: 'novo/conferencia', component: ReviewView, meta: { title: 'Conferência' } }`; `vendas-lancamento`: `{ path: ':postingId', component: PostingDetailView, meta: { title: 'Lançamento' } }` (o segmento estático `divergencias` da Sales 15 tem prioridade sobre `:postingId`). Sem estado de lançamento, `usePostingDraftGuard` (Sales 11) volta ao envio. "Voltar" leva ao pareamento (arquivo) ou a `/vendas/novo?modo=manual` (manual). Depois de confirmar, `router.replace` para `/vendas/:postingId` (o botão voltar do navegador não reabre a conferência).

## 6. Contrato consumido

| Código | Onde | Mensagem na tela |
|--------|------|------------------|
| `FILE_ALREADY_POSTED` (409) | preview e confirmação | A mensagem do servidor e "Abrir lançamento"; o botão "Confirmar lançamento" fica desabilitado |
| `PRODUCT_NOT_LINKED` (409) | preview e confirmação | "Há produtos sem vínculo. Volte ao pareamento." com "Voltar para o pareamento" |
| `NOTHING_TO_POST` (422) | preview e confirmação | A mensagem do servidor e "Voltar" |
| `PERIOD_INVALID` / `PERIOD_TOO_LONG` (422) | preview e confirmação | A mensagem do servidor e "Voltar para o envio" |
| `LINK_TARGET_INVALID`, `DUPLICATED_LINE` (422) | preview e confirmação (manual) | A mensagem do servidor e "Voltar" |
| `POSTING_NOT_FOUND` (404) | resultado | "Lançamento não encontrado." e "Voltar para Vendas" |
| Rede / 5xx | preview, confirmação, resultado | "Não foi possível calcular a conferência." / "Não foi possível confirmar o lançamento. Nada foi baixado." (a confirmação é tudo ou nada) / "Não foi possível carregar o lançamento."; todos com "Tentar novamente" |

## 7. Schemas e tipos

`review.schema.ts` valida `PreviewOut` (Sales 05 §5) e `PostingDetailOut` (Sales 06 e 08 §5): decimais como texto, datas `YYYY-MM-DD`, instantes com `offset`, `reason` `"NO_STOCK" | "ONLY_EXPIRED" | null`, `kind`, `level_after`/`level_now`. Tipos: `PreviewItem`, `PostingItem`, `PostingDetail`, `ReviewSummary`, `ItemSituation = 'posted' | 'shortfall' | 'below_minimum' | 'only_expired'` (calculado, §9.1).

## 8. Dados

`previewPosting(body)`, `confirmPosting(body)` e `getPosting(id)`. O corpo (`buildPostingRequest(state)`, §9.1): arquivo = `{ source: 'file', period_start, period_end, file: { name, size, sha256, uploaded_at }, rows: rows.map(({ code, name, quantity, unit_price, total_revenue→revenue })) }`; manual = `{ source: 'manual', period_start, period_end, lines }`. `usePostingPreview` roda **uma vez** ao entrar (mutação; sem recálculo automático; erro com "Tentar novamente"). `useConfirmPosting` envia o mesmo corpo, **desabilita o botão enquanto envia** (duplo clique, decisão 23 e Sales 06 D3) e, no sucesso, invalida `['sales']`, `['inventory']` (o saldo, a lista e os cartões das Movimentações) e esvazia o estado do lançamento. `usePosting(id)` lê o resultado (`['sales', 'posting', id]`).

## 9. Componentes

1. **`utils.ts`:** `buildPostingRequest(state)`; `balanceBefore(item)` = `balance_after + posted`; `itemSituation(item)` (`shortfall > 0` → `only_expired` se `reason` ONLY_EXPIRED, senão `shortfall`; `below_minimum_after` sem falta → `below_minimum`; senão `posted`); `problemCount(items)` e `lowCount(items)` (problemas e "baixos" = problemas sem divergência); `formatQuantity(value, unit)` com vírgula decimal e sinal ("−8,7 kg", "6,4 kg", "0 L"); `formatMoney`; `shortfallLabel(item)` ("faltam 2,3 kg", "faltaram 2,3 kg" no resultado; "só havia lote vencido" para `ONLY_EXPIRED`); `lotLabel(lots)` ("lote OP-2026-084 (vence 20/11)", "lote OP-2026-071 vencido", "Sem lote").
2. **`ReviewSummaryCards.vue`:** os quatro cartões do §3; "PERÍODO" com a duração e o intervalo; "COBERTURA DA RECEITA" com a dica do §3 (b); "ATENÇÃO" `N insumos` e "{D} divergências · {B} baixos" (sem problemas: "Nenhum insumo com problema"). Sem receita no arquivo, a cobertura mostra só as unidades.
3. **`ReviewNotices.vue`:** (a) sobreposição (`overlaps`; um parágrafo por lançamento, o texto do §3 com `overlapDays` da Sales 11); (b) arquivo estornado (`reversed_postings`: "Este arquivo já foi lançado em 15/11 e estornado em 16/11."); (c) "Fichas inativas" com `warnings` (`RECIPE_INACTIVE` com os nomes; `ITEM_INACTIVE` "Itens de revenda inativos baixam mesmo assim: {nomes}."; `ITEM_NOT_RESALE` "Itens que deixaram de ser de revenda baixam mesmo assim: {nomes}." proposta). Todos `BaseAlert` âmbar, só avisam.
4. **`ReviewItemsTable.vue`:** abas `BaseSegmentedControl` "Só com problema ({N})" (padrão, se houver) e "Todos os insumos ({N})"; colunas do §3; situação como selo (`DIVERGÊNCIA` vermelho com "faltam X"; `ABAIXO DO MÍNIMO` âmbar com "mínimo X"; `BAIXADO` neutro nas abas "Todos"); semi-preparado com o subtítulo `lotLabel`; custo `R$ 0,00` quando nada baixou; paginação de 6 linhas.
5. **`ReviewView.vue`:** monta o topo (`PostingStepper`), os cartões, os avisos e a tabela; rodapé com "Voltar", o texto "{D} divergência(s) serão registradas e podem ser resolvidas depois." (só com `D > 0`) e **"Confirmar lançamento"** (carrega ao enviar). Sem problemas, a aba "Só com problema" mostra "Nenhum insumo com problema." e abre em "Todos os insumos".
6. **`PostingHeader.vue`:** título "Lançamento {código}", selo `CONFIRMADO` (tom `success`) ou `ESTORNADO` (tom `amber`), o subtítulo ("Vendas de 03/11 a 09/11/2026 · enviado em 10/11/2026 às 09:12 por Carlos André"; manual: "Registro manual de 03/11 a 09/11/2026 · lançado em ... por ..."), **"Resolver divergências ({N})"** (só confirmado com `shortfalls_pending > 0`; leva a `SHORTFALLS_ROUTE_NAME` quando existe) e **"Estornar lançamento"** (só confirmado; abre o diálogo da Sales 15; antes dela, o botão não é renderizado).
7. **`PostingResultCards.vue`**, **`BelowMinimumTable.vue`** e **`PostingItemsTable.vue`:** os blocos do §3. Insumos abaixo do mínimo: `Nível` `BAIXO`/`CRÍTICO`/`SEM ESTOQUE` (`level_now`), "Ver no estoque" (link ao detalhe do insumo); consumo e custo: "−11,3 kg", "R$ 113,00", "Saldo após" (`balance_after`), "BAIXADO" ou "DIVERGÊNCIA" ("faltaram 2,3 kg"; o que foi resolvido (`resolved`) reduz o texto: "faltam 0,8 kg ainda"), subtítulos "Secos", "Revenda · Bebidas", "Semi-preparado"; paginação de 6.
8. **`PostingDetailView.vue`:** `PostingHeader`, o aviso de sucesso quando vem da confirmação (`history.state.confirmed`), o aviso do §3 (d) quando estornado, os cartões, "Insumos abaixo do mínimo" (só se houver) e "Consumo e custo por insumo".

## 10. Ações e erros

"Confirmar lançamento" é tudo ou nada: em erro, nada foi baixado e a conferência continua na tela; um `409 FILE_ALREADY_POSTED` na corrida (duplo clique de outra aba) mostra a mensagem e desabilita o botão. Depois do sucesso o estado do lançamento é descartado.

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A conferência calcula uma vez ao entrar | A prévia é previsão (decisão 15); recalcular a cada segundo confundiria e custaria caro |
| D2 | Padrão na aba "Só com problema" | Decisão 34: resumo primeiro e os problemas primeiro |
| D3 | `router.replace` ao resultado | O botão voltar não deve reabrir uma conferência já confirmada |
| D4 | Invalidar `['inventory']` ao confirmar | O saldo, as Movimentações e os cartões do estoque mudam |
| D5 | Selos de nível e situação locais | Uma feature não importa de outra |
| D6 | Resultado sem o lote do semi-preparado | O dado gravado não o guarda (Sales 06, revisão 1); a conferência o mostra |
| D7 | Botão "Estornar" só depois da Sales 15 | Evita um botão sem diálogo |

## 12. Ajustes em outras specs e regras

- **Sales 05, revisão 1; Sales 06, revisão 1; Sales 01, revisão 2** (feitas): `category`, `min_stock`, `kind`, `is_resale` e `balance_after` nos itens.
- **Inventory 24, revisão 3** (feita): `StockItemInfo.min_stock`.
- **Transactions 17:** precisa estar implementada antes de qualquer confirmação em ambiente real.
- **Testes existentes:** nenhum quebra.

## 13. Critérios de aceite

- [x] A conferência mostra o resumo, os avisos e a tabela com os textos do §3, os problemas primeiro e o lote dos semi-preparados; nada é gravado (V5).
- [x] "Confirmar lançamento" baixa o estoque uma única vez (duplo clique seguro), invalida o estoque e as Movimentações e leva ao resultado (V6).
- [x] O resultado mostra consumo, cobertura, divergências, abaixo do mínimo, a tabela por insumo e as ações; estornado mostra o aviso.
- [x] Os erros do §6 aparecem com as mensagens e os caminhos de volta.
- [x] `vue-tsc`, lint, `npm run test` verdes; `axe` sem violações; verificação visual em 1440 e 390 px.

## 14. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `review.schema.test.ts` | `PreviewOut` e `PostingDetailOut` completos; campo faltando | Aceitos; faltando rejeitado |
| 02 | `utils.test.ts` | `buildPostingRequest` de arquivo e de manual | `PostingRequest` com `rows`/`file` e com `lines`; período em `YYYY-MM-DD` |
| 03 | `utils.test.ts` | `balanceBefore` (0 + 6,4 = 6,4 kg) | "6,4 kg" |
| 04 | `utils.test.ts` | `itemSituation` para falta, só vencido, abaixo do mínimo e normal | `shortfall`, `only_expired`, `below_minimum`, `posted` |
| 05 | `utils.test.ts` | `problemCount` e `lowCount` com 3 divergências e 5 abaixo do mínimo sem falta | 8 e 5 |
| 06 | `utils.test.ts` | `formatQuantity("-8.7","kg")`, `("0","L")`, `("6.4","kg")` | "−8,7 kg", "0 L", "6,4 kg" |
| 07 | `utils.test.ts` | `lotLabel` | "lote OP-2026-084 (vence 20/11)", "lote OP-2026-071 vencido", "Sem lote" |
| 08 | `service.test.ts` | `previewPosting` e `confirmPosting` | `POST` nas rotas certas com o corpo; resposta validada |
| 09 | `service.test.ts` | `getPosting(id)` | `GET /sales/postings/{id}` |
| 10 | `components/ReviewItemsTable.test.ts` | Abas e contagens; ordem | "Só com problema (8)" padrão; "Todos os insumos (48)"; divergências antes dos baixos |
| 11 | `components/ReviewItemsTable.test.ts` | Linhas do §3 | Saldo atual, saída "−8,7 kg", saldo após, custo, "faltam 2,3 kg", "mínimo 2 L", "só havia lote vencido", lote do semi-preparado |
| 12 | `components/PostingItemsTable.test.ts` | Linhas do resultado | "BAIXADO"/"DIVERGÊNCIA", "faltaram 2,3 kg", "Revenda · Bebidas", "Semi-preparado", 6 por página |
| 13 | `views/ReviewView.test.ts` | Entrar sem estado | Volta ao envio com o aviso |
| 14 | `views/ReviewView.test.ts` | Montagem (arquivo) | `previewPosting` chamado uma vez; cartões e tabela; "3 divergências serão registradas e podem ser resolvidas depois." |
| 15 | `views/ReviewView.test.ts` | Avisos | Sobreposição, arquivo estornado e fichas inativas com os textos do §3 |
| 16 | `views/ReviewView.test.ts` | Confirmar | `confirmPosting` uma vez mesmo com dois cliques; invalida `['sales']` e `['inventory']`; esvazia o estado; `replace` para `/vendas/:id` |
| 17 | `views/ReviewView.test.ts` | `FILE_ALREADY_POSTED` na confirmação | Mensagem e botão desabilitado |
| 18 | `views/ReviewView.test.ts` | `PRODUCT_NOT_LINKED`; `NOTHING_TO_POST`; período inválido | Mensagens e botões de voltar do §6 |
| 19 | `views/ReviewView.test.ts` | Erro de rede na confirmação | "Nada foi baixado." e "Tentar novamente"; a conferência continua |
| 20 | `views/ReviewView.test.ts` | Sem problemas | Abre em "Todos os insumos"; "Nenhum insumo com problema." |
| 21 | `views/PostingDetailView.test.ts` | Lançamento confirmado | Cabeçalho com selo, subtítulo, ações "Resolver divergências (3)" e (sem a Sales 15) sem "Estornar"; cartões; tabelas |
| 22 | `views/PostingDetailView.test.ts` | Vindo da confirmação; estornado | Aviso de sucesso; aviso do estorno com data, nome e justificativa; sem ações |
| 23 | `views/PostingDetailView.test.ts` | `POSTING_NOT_FOUND`; rede | Mensagens do §6 |
| 24 | `views/ReviewView.stories.ts` | "Com problemas", "Sem problemas", "Com avisos" | `axe` sem violações |
| 25 | `views/PostingDetailView.stories.ts` | "Confirmado", "Estornado" | `axe` sem violações |
