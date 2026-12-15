# Stock-Count 13 — Responsivo das telas de contagem (tablet e celular)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-26) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Stock-Count 07](./SPEC-07-FRONT-BASE-OVERVIEW-STOCK-COUNT.md) a [Stock-Count 12](./SPEC-12-FRONT-RESULT-HISTORY-STOCK-COUNT.md), [UI-04](../../components/completed/SPEC-04-BASE-DIALOG-DATA-UI.md) (`BaseTable`), [UI-06](../../components/completed/SPEC-06-DATE-RANGE-COMBOBOX-UI.md) (`BaseDrawer` painel), [UI 15](../../components/completed/SPEC-15-FILTER-BAR-UI.md) (`BaseFilterBar`) |
| Bloqueia     | — (fecha a pendência V16 da verificação final) |
| Referência   | [Relatório da verificação](../../../docs/stock-count/archive/VERIFICACAO-V1-V16.md), seção "Responsivo pendente (V16)"; Figma "13 · Anotações — Papéis e adaptação (Rodada 1)" (`1101:2`), "20 · Anotações (Rodada 2)" (`1109:2`) e "26 · Anotações (Rodada 3)" (`1118:654`), em [`figma/LINKS.md`](../../../docs/stock-count/archive/figma/LINKS.md); skills `design` e `verify` |

> **Resultado (2026-11-26):** critérios 1 a 15 atendidos; verificação no navegador no [relatório](../../../docs/stock-count/archive/VERIFICACAO-V1-V16.md), "Responsivo fechado em 2026-11-26". Ficaram como padrão do sistema (⚠️) os diálogos sem tela cheia no celular e os indicadores um por linha (§2).

---

## 1. Objetivo

Fechar o responsivo das telas de Contagens que a verificação final (V16) deixou pendente: aplicar, em **tablet (768 px)** e **celular (390 px)**, as adaptações que as anotações dos frames 13, 20 e 26 descrevem, sem regressão em **1280 px**, e corrigir a coluna de ações da tabela de rotinas cortada em 1280 px com nomes longos (observação 2 do relatório).

## 2. Escopo

**Dentro do escopo** (lista do relatório, item a item, na §6)
- Cartões por item no celular: Visão Geral (rotinas e execuções), Grupos, histórico da rotina, Conferência, Resultado do admin e do estoquista.
- Filtros num painel "Filtros" no celular (Visão Geral, Grupos, Conferência e Resultado); os botões do cabeçalho da Visão Geral viram um "+" com menu.
- Busca fixa no topo da lista de Grupos (celular).
- Alça de arrastar oculta no celular no formulário do grupo (só as setas).
- Rotina (criar e editar), tablet: frequência, horário e fuso em 2 colunas.
- Avulsa: o resumo sobe para o topo no tablet; as abas de escopo sem rolagem escondida no celular.
- Progresso, celular: o total vira uma barra fixa no topo.
- Medição: ficha recolhida (tablet e celular) que abre ao toque; indicador de salvamento fixo no topo (celular); medições numa faixa abaixo do nome, total à direita (tablet).
- Conferência, tablet: o detalhe do item abre numa gaveta.
- Resultado, celular: histórico recolhido (conferir) e a ação como botão no cartão do item.
- Tabela de rotinas em 1280 px: a coluna de ações cabe com nomes longos de responsável.
- Conferir os itens ❔ do relatório (diálogo de insumos, detalhe da rotina no tablet, progresso no tablet, resultado do estoquista no tablet, diálogos) e registrar o resultado.

**Fora do escopo** (registrado no relatório e no SUMMARY)
- A decisão da rotina diária atrasada (`startable_date`), o "Salvar rascunho" acima de 1.000 insumos, os itens fora da recontagem editáveis e a trilha em linha do tempo (frame 23).
- Qualquer mudança de contrato do backend.
- Visão Geral 390 com indicadores 2×2: fica um por linha (decisão da Stock-Count 07, Revisão 1).
- Dark mode e variações sem design.
- **Diálogos em tela cheia no celular** e o diálogo de insumos a 80% no tablet: o `BaseDialog` (UI-04) é do sistema, com `max-w-[calc(100vw-2rem)]` no celular e larguras fixas (`md` 512 px, `lg` 640 px). Mudar isso altera o comportamento de todos os diálogos do app: divergência intencional (padrão do sistema prevalece), registrada no relatório.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/components/BaseTable/BaseTable.vue` | alterar | Prop `stacked` (opt-in, padrão `false`) e slot `card`: com os dois, a lista vira cartões (`<ul>`), com os mesmos estados de carregando e vazio. Sem a prop, nada muda |
| `frontend/src/shared/components/BaseTable/BaseTable.test.ts` | alterar | Casos 1 a 4 |
| `frontend/src/shared/components/BaseTable/BaseTable.stories.ts` | alterar | Story "Cartões" (celular) |
| `frontend/src/features/stock-count/composables/useScreen.ts` | criar | `usePhone()` e `useTablet()` por `matchMedia` |
| `frontend/src/features/stock-count/composables/useScreen.test.ts` | criar | Casos 5 e 6 |
| `frontend/src/features/stock-count/test-utils.ts` | alterar | `mockScreenWidth(width)`: `matchMedia` falso que avalia `min-width`/`max-width` |
| `frontend/src/features/stock-count/components/FiltersPanel.vue` | criar | Barra de filtros que, no celular, vira busca + botão "Filtros" com painel lateral |
| `frontend/src/features/stock-count/components/FiltersPanel.test.ts` | criar | Casos 7 e 8 |
| `components/RoutinesFilters.vue`, `ExecutionsFilters.vue`, `GroupsFilters.vue`, `ResultFilters.vue` | alterar | Usam o `FiltersPanel` com a contagem de filtros ativos |
| `components/RoutinesTable.vue`, `ExecutionsTable.vue`, `GroupsTable.vue`, `RoutineHistoryTable.vue`, `ResultTable.vue` | alterar | Cartão no celular (`stacked`); `ResultTable` também com a gaveta do item no tablet (conferência) |
| `components/ResultItemDrawer.vue` | criar | Gaveta do detalhe do item na conferência (tablet) |
| `components/AdjustStockButton.vue` | alterar | Prop `labeled`: botão com o texto "Ajustar estoque" (cartão do celular) |
| `components/OrderedItemsList.vue` | alterar | No celular, sem alça e sem arrastar |
| `components/ScheduleFields.vue` | alterar | `sm:grid-cols-2 lg:grid-cols-3` |
| `components/SelectionScopeTabs.vue` | alterar | No celular, as quatro abas em 2×2 |
| `components/ProgressSummary.vue` | alterar | Prop `bar`: a barra compacta fixa no topo |
| `components/ExecutionHeaderCard.vue` | alterar | Prop `collapsible`: ficha recolhida com "Mostrar detalhes" |
| `components/MeasureItemCard.vue` | alterar | Tablet: medições abaixo do nome, total à direita |
| `views/StockCountView.vue` | alterar | "+" com menu no celular |
| `views/GroupsView.vue` | alterar | Busca e filtros fixos no topo no celular |
| `views/AdHocView.vue` | alterar | Resumo acima do escopo no tablet |
| `views/ExecutionProgressView.vue` | alterar | Barra do total no topo no celular |
| `views/MeasureView.vue` | alterar | Ficha recolhível; indicador de salvamento fixo no topo no celular |
| `views/ReviewView.vue`, `views/ResultView.vue` | alterar | Repassam o necessário ao `ResultTable` e ao `ResultFilters` |
| Testes ao lado de cada arquivo (`*.test.ts`) e stories das views (`Celular`, `Tablet`) | alterar | Casos da §10 |
| `frontend/src/features/stock-count/README.md` | alterar | `useScreen`, `FiltersPanel` e `ResultItemDrawer` nas tabelas |
| `.agent/docs/stock-count/VERIFICACAO-V1-V16.md` | alterar | Acrescentar "Responsivo fechado em 2026-11-26" (sem reescrever o resto) |
| `.agent/specs/components/completed/SPEC-04-BASE-DIALOG-DATA-UI.md`, `.agent/docs/components/CHANGELOG.md` | alterar | Revisão do `BaseTable` (modo `stacked`) |

## 4. Contrato consumido

Nenhum endpoint novo nem mudado. As telas usam as mesmas consultas; os cartões mostram só os campos que a resposta já traz (o estoquista não recebe campo de valor, então o cartão dele não tem "Valor est." nem R$).

## 5. Breakpoints e detecção

| Faixa | Largura | Como a tela sabe |
|-------|---------|------------------|
| Celular | < 640 px (`sm`) | `usePhone()` → `matchMedia('(max-width: 639.98px)')` |
| Tablet | 640 a 1023 px | `useTablet()` → `matchMedia('(min-width: 640px) and (max-width: 1023.98px)')` |
| Desktop | ≥ 1024 px (`lg`) | nenhum dos dois |

- As faixas são as do Tailwind que a série já usa (colunas escondidas com `hidden lg:table-cell`, ações fixas no rodapé abaixo de `sm`, `EventTimeline` e `SelectionScopeTabs` com `(min-width: 640px)`).
- **Sem `matchMedia`** (jsdom dos testes), os dois são `false`: a tela é a de desktop e os testes existentes não mudam. Os testes do responsivo chamam `mockScreenWidth(390 | 768 | 1280)`.
- O valor é lido na criação (sem piscar o layout de celular no desktop, como faz o `useMediaQuery` da VueUse antes da montagem) e segue o evento `change`.
- Troca de cartão por tabela é por `v-if` (só um no DOM), não por CSS: cada texto aparece uma vez para o leitor de tela e para os testes.

## 6. Comportamento por tela e largura

Os ids (R1…) são as linhas da tabela "Responsivo pendente (V16)" do relatório.

| Id | Tela | Largura | Comportamento |
|----|------|---------|---------------|
| R1 | Visão Geral | 768 | Sem mudança (já ✅) |
| R2 | Visão Geral | 390 | Indicadores um por linha (fora do escopo, §2) |
| R3 | Visão Geral | 390 | Rotinas: cartão com nome (link para o detalhe), "N insumos", selo de situação e o código da contagem aberta, a ocorrência (atrasada em vermelho com "+N não realizadas") e o menu de três pontos (admin). Execuções: cartão com o código (link), a origem com os detalhes, o selo com "N de M insumos" e a data com a etapa |
| R4 | Visão Geral | 390 | Busca na linha de cima com o botão "Filtros" ao lado; os filtros abrem num painel lateral em tela cheia (§7.2). Os três botões do cabeçalho viram um botão "+" (`aria-label` "Ações da contagem") com um menu: "Gerenciar grupos", "Nova contagem" e "Nova rotina" (os mesmos que o papel vê hoje) |
| R5 | Grupos | 768 | Sem mudança (já ✅) |
| R6 | Grupos | 390 | Cartão com nome (link para editar, admin), descrição, "N insumos", selo e o menu (admin; o estoquista não tem). A barra de busca (com o botão "Filtros") fica fixa logo abaixo da barra superior (`sticky top-16`) |
| R7 | Grupo (criar e editar) | 390 | Coluna única e botões fixos (já ✅); **sem a alça de arrastar e sem `draggable`**: a ordem muda só pelas setas |
| R8 | Grupo | 768/390 | Diálogo de insumos: `BaseDialog size="lg"` (640 px no tablet, ≈83 %; quase tela cheia no celular). Divergência do sistema (§2) |
| R9 | Rotina (criar e editar) | 768 | Frequência e horário na primeira linha, fuso na segunda (`sm:grid-cols-2`); três colunas a partir de 1024 px |
| R10 | Rotina | 390 | Sem mudança (já ✅) |
| R11 | Rotina (detalhe) | 768 | Configuração 2×2 (`sm:grid-cols-2`) e a coluna Itens escondida (`hidden lg:table-cell`) já existem. O histórico ainda passava 12 px (730/718) com o nome do responsável numa linha: o nome vai a `max-w-24 line-clamp-2`, como na tabela de rotinas (§7.6) |
| R12 | Rotina (detalhe) | 390 | Histórico em cartões: código, data com a etapa, responsável, selo, itens, acurácia (admin) e o botão de abrir a contagem; os filtros do histórico continuam empilhados acima |
| R13 | Avulsa | 768 | O resumo da contagem vem logo depois dos avisos, antes do cartão "O que contar", em largura total |
| R14 | Avulsa | 768/390 | Barra fixa já ✅. Celular: as quatro abas de escopo em grade 2×2 com o texto quebrando (`wrap`), todas visíveis, sem rolagem. Tablet: as abas na largura natural, numa área que rola se precisar (a largura total cortava "Todos os insumos" em 768 px); desktop: largura total, como antes |
| R15 | Progresso | 768 | Grupos em 2 colunas (`md:grid-cols-2`) e o aviso de outra contagem em largura total já existem: conferir |
| R16 | Progresso | 390 | O total vira uma barra fixa no topo (`sticky top-16`), logo depois do cabeçalho: "N de M insumos contados" e a barra de progresso. O cartão de progresso continua com os contadores, o "Salvo automaticamente às…" e o aviso de itens repetidos |
| R17 | Medição | 768 | Ficha recolhida: só responsável e progresso do grupo, com o botão "Mostrar detalhes" (abre modalidade, contagem e instruções; vira "Ocultar detalhes"). Cada item: nome em cima, medições numa faixa abaixo do nome, o total e o selo à direita, na mesma altura |
| R18 | Medição | 390 | Ficha recolhida como no tablet, aberta ao toque. Indicador de salvamento numa faixa fixa no topo (`sticky top-16`) com "As medições são salvas automaticamente."; no cabeçalho ele sai. O campo de quantidade tem `inputmode="decimal"` (já existe) |
| R19 | Conferência | 768 | 2×2 e colunas escondidas já ✅. O nome do item vira um botão (com uma seta) que abre a gaveta do item (§7.4); as ações do item (recontar, rodadas, excluir) ficam só na gaveta, sem a coluna Ações: com um item movimentado e a causa (`w-44`), a tabela tinha 785 px em 718 px |
| R20 | Conferência | 390 | Cartão por item (§7.3) com a diferença em destaque; "Validar contagem" fixo já ✅; filtros no painel |
| R21 | Resultado (admin) | 768 | Sem mudança (já ✅) |
| R22 | Resultado (admin) | 390 | Cartão por item com o botão "Ajustar estoque" (texto, não três pontos) nos divergentes de contagem concluída; a nota do rodapé diz "\"Ajustar estoque\" leva direto a Movimentações, já preenchido. A contagem nunca altera o saldo sozinha." (no lugar de "Os três pontos levam..."). O histórico já começa recolhido abaixo de 640 px (`EventTimeline`): conferir |
| R23 | Resultado (estoquista) | 768 | A coluna Esperado já sai abaixo de 1024 px: conferir |
| R24 | Resultado (estoquista) | 390 | Cartão por item sem "Valor est." nem causa; nenhuma barra fixa de ações. "Ajustar estoque" no cartão quando a contagem está concluída (decisão 14) |
| R25 | Diálogos | 768/390 | `BaseDialog md` 512 px centralizado no tablet ✅; no celular, largura da tela menos 32 px, sem tela cheia: divergência do sistema (§2) |
| R26 | Visão Geral (rotinas) | 1280 | Com nomes longos de responsável, a coluna de ações não pode ficar cortada (§7.6) |

## 7. Especificação técnica

### 7.1. `BaseTable` — modo `stacked` (shared, opt-in)

```ts
/** Rows as cards (the `card` slot) instead of a table: the screen decides when (a phone). */
stacked?: boolean   // default false
// slot
card?: (props: { row: Row }) => unknown
```

- Só com `stacked` **e** o slot `card`; senão, a tabela de sempre (retrocompatível).
- Mesma caixa (`rounded-2xl border bg-surface`), sem `overflow-x-auto`.
- `loading` sem linhas: três esqueletos de bloco (`BaseSkeleton shape="block"`) com `aria-busy`.
- Sem linhas: o slot `empty`, com `px-4 py-10`.
- Com linhas: `<ul :aria-label="caption">` com `divide-y`; cada `<li data-part="card" :data-key>` com `p-4` e o `rowMuted` em `text-text-muted`; `loading` com linhas: `opacity-60` e `aria-busy`.
- `groupOf` e `rowExpanded` continuam só da tabela (nenhuma tela com cartões usa); o `ResultTable` desenha os lotes dentro do próprio cartão.

### 7.2. `FiltersPanel.vue`

```vue
<FiltersPanel :active-count="n" @clear="...">
  <template #search>...</template>
  <!-- default: the filters -->
</FiltersPanel>
```

- Desktop e tablet: `BaseFilterBar` com os mesmos slots (nada muda).
- Celular: uma linha com a busca (`flex-1`) e o botão secundário "Filtros" (`SlidersHorizontal`), com a contagem de ativos num selo quando passa de zero e `aria-label` "Filtros, N ativos"; o painel é um `BaseDrawer variant="panel" side="right" width="md" title="Filtros"` (tela cheia abaixo de 640 px, pelo próprio drawer), com os filtros empilhados em largura total e o rodapé "Limpar filtros" (só com algum ativo; emite `clear`) e "Ver resultados" (fecha). Os filtros aplicam na hora, como na barra.

### 7.3. Cartões

| Tela | Conteúdo do cartão (ordem) |
|------|----------------------------|
| Rotinas | nome (link) e "N insumos" · menu (admin) à direita · selo + código aberto · ocorrência (+ atraso) |
| Execuções | código (link) · origem e detalhes · selo + "N de M insumos" · data e etapa |
| Grupos | nome (link, admin) · menu (admin) · descrição · "N insumos" + selo |
| Histórico da rotina | código e data com a etapa · botão de abrir à direita · selo · responsável · itens · acurácia (admin) |
| Conferência e resultado | nome e grupo · menu (conferência) · diferença em destaque (`text-lg`) com o percentual · `dl` com Esperado, Físico e, quando a resposta traz, Valor est. · causa (seleção na conferência; texto no resultado do admin) · alertas · "Ver lotes" e os lotes (semi-preparado) · "Ajustar estoque" (resultado concluído) |

Rótulos do `dl`: "Esperado", "Físico", "Diferença", "Valor est.", "Causa" (os cabeçalhos da tabela).

### 7.4. `ResultItemDrawer.vue` (conferência, tablet)

- `BaseDrawer variant="panel" side="right" width="lg"`, `title` = nome do insumo, `description` = grupos (ou categoria).
- Corpo: `dl` com Esperado, Físico, Diferença (com o percentual) e Valor est.; a causa (`CauseSelect`, só divergente); os alertas; os lotes (`ItemLotsRow`, semi-preparado).
- Rodapé: "Pedir recontagem", "Ver rodadas anteriores" (só com `recount_count > 0`) e "Excluir item" (`variant="secondary"`). Cada um fecha a gaveta e emite o mesmo evento do menu da linha.
- Só na conferência (`review`) e só no tablet; o nome do item vira `<button aria-haspopup="dialog">` com o nome como texto e um `ChevronRight`, e a coluna Ações sai (as ações estão no rodapé da gaveta).
- Em 1280 px, com um item movimentado, a conferência também cortava a coluna Ações (984 px em 958 px): a coluna do nome passa de `min-w-36` para `min-w-28` (o nome quebra em mais linhas quando falta espaço). Depois: 958/958 em 1280 e 718/718 em 768.

### 7.5. Ficha recolhível, barra do total e indicador fixo

- `ExecutionHeaderCard collapsible`: recolhida mostra "Responsável" e o slot `progress` (ou "Iniciada" sem o slot) e o botão ghost "Mostrar detalhes" / "Ocultar detalhes" (`aria-expanded`, `aria-controls`); aberta, todas as células e as instruções. Só a Medição passa `collapsible` (tablet e celular).
- `ProgressSummary bar`: `<div data-part="total-bar" class="sticky top-16 z-10 -mx-4 ...">` com "N de M insumos contados" e `BaseProgress size="sm"`; a view a põe logo depois do cabeçalho no celular, além do cartão (o cartão, nesse caso, sem o número grande nem a barra, para não repetir o `progressbar`).
- Medição, celular: `<div data-part="save-bar" class="sticky top-16 z-10 ...">` com o `SaveIndicator` e o texto de apoio, logo depois do cabeçalho.

### 7.6. Tabela de rotinas em 1280 px

Medido no navegador com a rotina "Estoque Semanal Geral da Cozinha Principal" e a responsável "Maria Aparecida Fernandes de Oliveira Teste": a tabela tinha 1043 px numa área de 958 px (Responsável 200 px, Frequência 155 px sem quebra, Grupos 144 px). Três ajustes, mantendo o avatar (Stock-Count 07 §9.5):

- nome do responsável de `max-w-32 truncate` para `max-w-24 line-clamp-2 break-words` (até duas linhas);
- o horário da frequência pode quebrar (`whitespace-nowrap` só no rótulo da frequência, `min-w-24` no bloco);
- Grupos com `min-w-24` em vez de `min-w-28`;
- o nome da rotina com `min-w-40` em vez de `min-w-44` (com uma contagem aberta, o selo "Em andamento" e o código deixam a Situação com 160 px e a tabela passava 1 px).

Depois: 958/958 px (critério 13).

## 8. Decisões desta spec

1. **Celular < 640, tablet 640–1023** (as faixas que a série já usa), por `matchMedia` lido na criação, com desktop quando não há `matchMedia`: os testes existentes continuam válidos e nenhuma tela pisca o layout de celular no desktop.
2. **Cartão por `v-if`, não por CSS:** com CSS os dois ficam no DOM (o padrão do `DeviceTable`) e cada texto aparece duas vezes para o leitor de tela e para os testes.
3. **`BaseTable stacked` em vez de uma lista por tela:** as cinco tabelas reaproveitam os estados de carregando e vazio que já têm; a mudança é opt-in e não altera nenhuma tela que não passe a prop.
4. **Painel "Filtros" também em Grupos e no Resultado:** a anotação de Grupos pede a busca fixa no topo; com os dois filtros empilhados a faixa fixa passaria de 170 px. A busca com o botão "Filtros" cabe numa linha. O Resultado usa o mesmo `ResultFilters` da conferência.
5. **Gaveta do item só na conferência:** é o que o frame 26 pede; no resultado o tablet esconde as mesmas colunas e o detalhe não tem ação.
6. **Ficha recolhível no tablet e no celular, com o mesmo botão:** o tablet pede "recolhida", o celular "abre ao toque"; o botão no tablet não tira nada e evita perder a modalidade e as instruções.
7. **Diálogos sem tela cheia:** comportamento do `BaseDialog` em todo o app; mudar seria alterar um `shared/` fora do opt-in (§2).
8. **Indicadores 2×2 no celular:** fora do escopo, decisão da Stock-Count 07 mantida.
9. **Ações do item só na gaveta no tablet (conferência):** a causa continua na linha (é escolhida item a item, várias vezes por conferência); o menu, de uso raro, vai para a gaveta. Assim a tabela cabe em 768 px sem rolar.
10. **Nota do resultado no celular:** o rodapé falava dos "três pontos", que no celular viram o botão "Ajustar estoque"; o texto acompanha o que a tela mostra.

## 9. Critérios de aceite

- [x] 1. Em 390 px, Visão Geral (rotinas e execuções), Grupos, histórico da rotina, Conferência e Resultado (admin e estoquista) mostram cartões, sem `<table>` e sem rolagem lateral da lista.
- [x] 2. Os cartões não têm menos informação que a linha da tabela no mesmo tamanho; o cartão do estoquista não tem "Valor est." nem "R$".
- [x] 3. Em 390 px, Visão Geral, Grupos, Conferência e Resultado têm a busca e o botão "Filtros"; o painel abre em tela cheia com os filtros e "Ver resultados".
- [x] 4. Em 390 px, a Visão Geral tem o "+" com o menu dos botões do papel.
- [x] 5. Em 390 px, a busca de Grupos fica visível ao rolar a lista.
- [x] 6. Em 390 px, o formulário do grupo não tem alça nem `draggable`.
- [x] 7. Em 768 px, frequência e horário ficam lado a lado e o fuso na linha de baixo.
- [x] 8. Em 768 px, o resumo da avulsa fica acima de "O que contar"; em 390 px, as quatro abas de escopo aparecem sem rolar.
- [x] 9. Em 390 px, o progresso tem a barra do total fixa no topo.
- [x] 10. Em 768 e 390 px, a ficha da medição está recolhida e abre com "Mostrar detalhes"; em 390 px, o indicador de salvamento fica visível ao rolar; em 768 px, as medições ficam abaixo do nome e o total à direita.
- [x] 11. Em 768 px, o nome do item na conferência abre a gaveta com os números, a causa e as ações.
- [x] 12. Em 390 px, o cartão do resultado concluído tem o botão "Ajustar estoque" e o histórico começa recolhido.
- [x] 13. Em 1280 px, a tabela de rotinas com nomes longos de responsável não corta a coluna de ações (`scrollWidth` da área da tabela = `clientWidth`).
- [x] 14. Nenhuma das telas rola a página na horizontal em 1280, 768 e 390 px; foco visível; `axe` sem violações nas telas em 390 e 768 px.
- [x] 15. Testes da §10 passando; suíte inteira, `vue-tsc` e lint sem erros.

## 10. Casos de teste

**`shared/components/BaseTable/BaseTable.test.ts`**
1. `stacked` com o slot `card`: uma `list` com o nome do `caption`, um item por linha, sem `table`.
2. `stacked` carregando sem linhas: esqueletos com `aria-busy`, sem lista.
3. `stacked` sem linhas: o slot `empty`.
4. `stacked` sem o slot `card`: a tabela de sempre.

**`composables/useScreen.test.ts`**
5. Sem `matchMedia`: `usePhone` e `useTablet` são `false`.
6. Com `matchMedia`: lê o valor na criação e segue o evento `change`.

**`components/FiltersPanel.test.ts`**
7. Desktop: os filtros na barra, sem o botão "Filtros".
8. Celular: busca e "Filtros, 2 ativos"; os filtros só aparecem com o painel aberto; "Limpar filtros" emite `clear`; "Ver resultados" fecha.

**`components/RoutinesTable.test.ts`, `ExecutionsTable.test.ts`, `GroupsTable.test.ts`, `RoutineHistoryTable.test.ts`**
9. Celular, rotinas (admin): cartão com o link do nome, "N insumos", selo, ocorrência atrasada com "+N não realizadas" e o menu; estoquista sem menu.
10. Celular, execuções: cartão com o link do código, a origem, o selo com "N de M insumos" e a data.
11. Celular, grupos: cartão com descrição, "N insumos" e selo; admin com menu, estoquista sem menu nem link.
12. Celular, histórico: cartão com código, responsável, itens, acurácia (admin) e o botão de abrir; estoquista sem acurácia.

**`views/StockCountView.test.ts`**
13. Celular, admin: o "+" "Ações da contagem" abre o menu com os três itens; estoquista só com "Nova contagem"; os botões do cabeçalho não aparecem.
14. Celular: os filtros só no painel "Filtros".

**`views/GroupsView.test.ts`** e **`components/OrderedItemsList.test.ts`**
15. Celular: a barra de busca é `sticky`.
16. Celular: as linhas não são `draggable`; desktop: são.

**`views/AdHocView.test.ts`** e **`components/SelectionScopeTabs.test.ts`**
17. Tablet: o resumo vem antes de "O que contar" na ordem do documento; desktop: depois.
18. Celular: as quatro abas visíveis em grade (`grid-cols-2`), sem área de rolagem; tablet: largura natural (`w-max`) numa área que rola.

**`views/ExecutionProgressView.test.ts`**
19. Celular: a barra do total com "N de M insumos contados" antes da ficha, um só `progressbar` da contagem; desktop: sem a barra.

**`components/ExecutionHeaderCard` (em `views/MeasureView.test.ts`)**
20. Tablet: a ficha mostra só responsável e progresso; "Mostrar detalhes" (`aria-expanded=false`) abre modalidade e contagem; o texto vira "Ocultar detalhes".
21. Celular: o indicador de salvamento fica na faixa `save-bar` e não no cabeçalho; desktop: no cabeçalho.

**`components/ResultTable.test.ts`**
22. Celular, conferência: cartão com nome, diferença com sinal, esperado, físico, valor est., seleção da causa, alerta e o menu.
23. Celular, estoquista (sem campos de valor): o cartão não tem "Valor est." nem "R$" nem causa.
24. Celular, resultado concluído: o botão "Ajustar estoque" com texto no cartão do divergente.
25. Tablet, conferência: o nome abre a gaveta com os números e a causa; "Pedir recontagem" fecha a gaveta e emite `recount`.

**Navegador (skill `verify`), critérios 1 a 14:** a tabela da §6 refeita em 1280, 768 e 390 px, com `scrollWidth`, foco, `axe` e screenshots; resultado no relatório da verificação.

> **Revisão 2 (2026-11-26), correções do usuário ([Stock-Count 14](./SPEC-14-FRONT-CORRECTIONS-STOCK-COUNT.md), item 8):** a barra de abas e busca da Medição passou para o topo do cartão dos itens; no celular ela empilha (abas que rolam de lado em cima, busca na largura toda embaixo). A ficha recolhível e o indicador de salvamento fixo do celular continuam como nesta spec (teste em `views/MeasureView.test.ts`).

> **Revisão 3 (2026-12-07), rótulo "Estoque atual" (confirmação do usuário de 2026-12-07; [PROGRESSO §8.5](../../../docs/stock-count/archive/PROGRESSO-CONTAGEM-E-ETIQUETA.md), item 5):** onde o corpo diz "Esperado" para o saldo esperado da contagem na tela, o rótulo é **"Estoque atual"**: a coluna citada no R23 da §6, os rótulos do `dl` da §7.3 (Cartões) e da §7.4 (`ResultItemDrawer`), e o item 22 da §10 (cartão do celular, "esperado"). O corpo não foi reescrito. Efeito a conferir: "Estoque atual" é mais longo que "Esperado", e o critério do R23 ("a coluna Esperado já sai abaixo de 1024 px") não foi reconferido com o rótulo novo. Os frames citados na Referência (13, 20 e 26) não mudam de texto pelas decisões 168 a 178; se trazem "Esperado", a troca no Figma não foi conferida nesta revisão. As decisões 168 a 178 não tocam esta spec. "Físico", "Diferença", "Valor est." e "Causa" não mudam. Pendências: nenhuma frase "o saldo esperado…" nesta spec; "ESPERADO VENDAS" e "CONSUMO ESPERADO" não aparecem aqui.

> **Revisão 4 (2026-12-14), varredura do responsivo no celular:** (a) `CycleItemsTable`, `ReportConsumptionTable` e `CyclesTable` (CMV e relatório, de depois desta spec) viram cartões abaixo de 640 px, como as demais tabelas; (b) a Medição não rola mais as abas de lado no celular (`block` e `wrap`) e a linha de medição quebra em duas onde não cabe em uma, o que substitui as "abas que rolam de lado" da Revisão 2; (c) o painel "Filtros" do celular vale abaixo de **768 px** (`useCompact`), não de 640, porque entre 640 e 767 px a barra do `BaseFilterBar` empilha os filtros; (d) de 640 a 767 px a Visão Geral e a tabela do resultado usam recuo de 8 px nas células e a "Composição" da Visão Geral desce para baixo da origem abaixo de 1024 px; (e) o botão "Mostrar histórico" fica sob o cabeçalho do cartão. Detalhes e pendências no [CHANGELOG de 2026-12-14](../../../docs/stock-count/CHANGELOG.md).
