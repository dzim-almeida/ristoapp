# UI 15 — Barra de filtros (`BaseFilterBar`) e rodapé da tabela (`BaseTableFooter`)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-20) |
| Camada       | Frontend (`shared/components` e as telas com busca e filtros) |
| Dependências | UI-04 (`BaseSelect`, `BasePagination`), UI-06 (`BaseDateRangePicker`) |
| Bloqueia     | — |
| Referência   | Pedidos do usuário (2026-11-20): imagens da barra de Movimentações (quebrando a linha) e da de Fichas Técnicas (busca na largura total, filtros embaixo); depois, "o status 'Exibindo X itens' não pode ficar quebrado" e "tire esse status da barra e deixe apenas no footer da tabela, como já está em tabelas paginadas" |

---

## 1. Objetivo

Um comportamento só para toda barra de busca com filtros: **quando busca e filtros não cabem numa linha, a busca ocupa a largura total e todos os filtros descem para a linha de baixo**. Cabendo, tudo fica numa linha. Hoje cada barra quebra de um jeito (filtros soltos na segunda linha, busca limitada, ponto de quebra fixo).

O contador "Exibindo N ..." sai da barra: o intervalo da página ("Exibindo **1** a **10** de **124** insumos") fica só no rodapé da tabela, como já estava em Produção e Lotes.

## 2. Escopo

**Dentro do escopo**
- Os componentes `BaseFilterBar` e `BaseTableFooter` em `shared/components`, com testes e stories.
- As 13 barras passam a usar o `BaseFilterBar`: `CategoryFilters` e `InventoryFilters` (estoque), `MovementsFilters`, `LotsFilters`, `OrdersFilters` e `SeparationFilters` (produção), `ConservationModeFilters`, `RecipeCategoryFilters` e `RecipesFilters` (fichas), `PostingsFilters`, `ShortfallsFilters` e o cabeçalho da `PairingTable` (vendas), `TeamFilters`.
- O contador sai das 11 barras que o tinham (prop `total` removida). O rodapé `BaseTableFooter` entra nas telas sem o intervalo: Insumos, Categorias (estoque e fichas), Movimentações, Modos de conservação, Separação, Histórico de vendas, Divergências e Equipe.

**Fora do escopo**
- Filtros, textos dos filtros, URLs e larguras dos campos: não mudam.
- Os rodapés que já tinham o intervalo (Produção, Lotes, Fichas) ficam como estão; as Fichas mantêm o formato da decisão 26 ("Exibindo 1–5 de 38 receitas").
- "X de N modos ativos" dos modos de conservação não é contagem de linhas (é o limite da decisão 52): fica na barra, no espaço do fim.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/components/BaseFilterBar/BaseFilterBar.vue`, `.test.ts`, `.stories.ts` | criar | A barra (§6.1 e §6.2); casos 01 a 09 |
| `frontend/src/shared/components/BaseTableFooter/BaseTableFooter.vue`, `.test.ts`, `.stories.ts` | criar | O rodapé (§6.3); casos 10 a 13 |
| `frontend/src/shared/components/index.ts`, `index.test.ts`, `README.md` | alterar | Exportações, contagem (55) e linhas da pasta |
| As 13 barras do §2 | alterar | Passam a usar o `BaseFilterBar`; sem o contador |
| As telas do §2 | alterar | Sem `total` para a barra; `BaseTableFooter` no lugar do `BasePagination` |
| `features/recipes/utils.ts` | alterar | `recipesNoun` removido (só a barra o usava) |
| Testes das barras e das telas | alterar | O contador passa a ser lido no rodapé (`data-part="range"`) |

## 6. Especificação técnica

### 6.1. Partes do `BaseFilterBar`

| Espaço | Conteúdo |
|--------|----------|
| `search` | O campo de busca (ocupa o espaço livre na linha; na largura total quando empilha) |
| padrão | Os filtros, cada um com a largura fixa de hoje (`md:w-44`...) |
| `end` | Uma ação ("Aceitar todas as sugestões") ou um estado curto ("3 de 10 modos ativos"); fica à direita |

### 6.2. Modo

- `inline` quando `256 px (busca mínima) + soma das larguras dos filtros + largura do fim + espaços ≤ largura útil da barra` (sem o padding).
- Senão `stacked`: busca na largura total, filtros embaixo e o fim ao lado deles.
- Se o fim não cabe ao lado dos filtros, `split`: o fim sobe para a linha da busca, à direita (D4).
- A conta usa larguras que não dependem do modo (largura fixa de cada filtro e do fim), então a barra não oscila.
- Recalcula com `ResizeObserver` na barra, nos filtros e no fim, inclusive quando os filtros ou o fim aparecem depois da montagem.
- Abaixo de 768 px tudo empilha, como antes. O modo fica em `data-layout`.

### 6.3. `BaseTableFooter`

- Props: `page` (`v-model`), `pageSize`, `count` (linhas da página), `total`, `noun(total)` e `label` da paginação.
- "Exibindo **from** a **to** de **total** {noun}" (`aria-live="polite"`) à esquerda e o `BasePagination` à direita; com o espaço `note`, a nota fica à esquerda e o intervalo ao lado da paginação (Lotes e Separação).
- Sem linhas, não desenha nada. Com uma página só, o intervalo aparece e a paginação não.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Medir em vez de um ponto de quebra fixo | A largura real muda com a barra lateral e com quantos filtros a tela mostra; o CSS não sabe se uma linha quebrou |
| D2 | Busca sem limite de largura na linha única | Uma regra só para todas as barras (algumas limitavam a busca a 640–900 px) |
| D3 | No pareamento, as abas entram como filtro e "Aceitar todas" no fim | Mesma regra no cabeçalho da tabela |
| D4 | O fim nunca fica sozinho numa terceira linha (modo `split`) | Pedido do usuário ("não fique quebrado") |
| D5 | O contador sai da barra e fica só no rodapé da tabela | Pedido do usuário ("deixe apenas no footer da tabela, como já está em tabelas paginadas") |

## 9. Critérios de aceite

- [x] Com espaço, busca e filtros numa linha; sem espaço, a busca na largura total e os filtros (todos) na linha de baixo.
- [x] As 13 barras usam o `BaseFilterBar`; filtros, textos e URLs iguais; nenhuma mostra "Exibindo N ...".
- [x] As tabelas mostram "Exibindo X a Y de N ..." no rodapé.
- [x] Abaixo de 768 px, tudo empilhado.
- [x] `vue-tsc`, lint e `npm run test` verdes; axe sem violações nas stories; conferência visual em 1440, 1024 e 390 px.

## 10. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `BaseFilterBar.test.ts` | Largura que cabe tudo | `data-layout="inline"` |
| 02 | `BaseFilterBar.test.ts` | Largura menor que a soma | `stacked`; a busca com `md:basis-full` |
| 03 | `BaseFilterBar.test.ts` | A barra muda de largura | O modo acompanha (`ResizeObserver`) |
| 04 | `BaseFilterBar.test.ts` | Sem o espaço `end` | Sem o bloco do fim; a conta ignora a largura dele |
| 05 | `BaseFilterBar.test.ts` | Os três espaços | Busca, filtros e fim nas partes certas |
| 06 | `BaseFilterBar.stories.ts` | Larga, estreita e celular | axe sem violações |
| 07 | `BaseFilterBar.test.ts` | O fim aparece depois da montagem | Passa a ser observado e entra na conta |
| 08 | `BaseFilterBar.test.ts` | Barra com padding | A conta usa a largura sem o padding |
| 09 | `BaseFilterBar.test.ts` | O fim não cabe ao lado dos filtros | `split`: fim na linha da busca |
| 10 | `BaseTableFooter.test.ts` | Página 2 de 17 linhas | "Exibindo 11 a 17 de 17 insumos", `aria-live`, paginação, raiz única |
| 11 | `BaseTableFooter.test.ts` | Uma linha | Singular; sem paginação |
| 12 | `BaseTableFooter.test.ts` | Sem linhas | Nada desenhado |
| 13 | `BaseTableFooter.test.ts` | Com nota | Nota à esquerda; a seta emite a página |

## 11. Registro da execução

- **TDD:** o vermelho foi observado nos casos 07 (sem o `watch` das partes) e 09 (sem o modo `split`), e o 10 a 13 falharam antes do componente existir. Nos casos 01 a 05 e 08 o vermelho não foi observado (teste escrito junto com o código).
- **Verificação no navegador** (Storybook, 1440, 1024 e 390 px, com axe): as 12 telas com barra e as stories novas. Achados: o "Aceitar todas" aparecia depois da montagem e não era medido (caso 07); o padding da barra entrava na conta (caso 08).
- **Não verificado no navegador:** a barra de Categorias do estoque — a story `inventory-categoriesview--full` já não renderizava antes desta spec (o roteador da story não tem a rota `estoque-visao-geral`). Coberta pelos testes de unidade.
- **Fora do escopo, anotado:** o axe acusa `scrollable-region-focusable` no contêiner de rolagem da `BaseTable` no Histórico de vendas a 390 px (não é da barra nem do rodapé).
