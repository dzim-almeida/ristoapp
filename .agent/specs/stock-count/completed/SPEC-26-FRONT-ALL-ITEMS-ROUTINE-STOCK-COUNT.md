# Stock-Count 26 — Rotina com "Todos os insumos" (tela)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-04) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Stock-Count 25 (backend: `all_items`, `too_large`, `COUNT_TOO_MANY_ITEMS`) |
| Bloqueia     | — |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 115 e 136; [Stock-Count 25](./SPEC-25-ALL-ITEMS-ROUTINE-STOCK-COUNT.md) §4 e §5; Figma L01 (`1628:6761`), L02 (`1628:7232`) e L03 (`1629:6860`), em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md) (§3, "L · Rotina de contagem") |

> **Revisão 1 (2026-12-03) — escrita em conjunto:** o usuário pediu para escrever todas as specs pendentes de uma vez. As perguntas abertas ficaram com a recomendação, a confirmar na revisão do conjunto: (1) a rotina nova abre em "Todos os insumos" (D1); (2) trocar de "Grupos" para "Todos" guarda os grupos escolhidos na memória do formulário até salvar (D2); (3) a prévia acima de 1.000 não impede salvar, só avisa (D3).

> **Revisão 2 (2026-12-04) — implementação:** (1) o `BaseAlert` não tem o tom `info`: o total de hoje usa `tone="neutral"` com o ícone `Info`, e a prévia acima de 1.000 usa `tone="warning"` (âmbar, `TriangleAlert`) para se distinguir dele; o aviso "Rotina salva…" também sai em `neutral` com `Info`. (2) O `BaseSegmentedControl` não desenha ícones: "Todos os insumos" e "Grupos" saem só com o texto (mudar o componente do `shared` fica fora do escopo). (3) O `useSaveRoutine` traduz o `VALIDATION_ERROR` com `field: group_ids` (a checagem do escopo no servidor) para a mensagem de "nenhum grupo"; o PATCH que volta de "Todos" para "Grupos" manda sempre `all_items: false` com os grupos, mesmo iguais aos salvos. (4) O vazio da seção de grupos passa a "Nenhum grupo escolhido" com a mensagem nova. (5) O `RoutineDetailView` lê o aviso `{ text, tone }` (um texto puro antigo continua como sucesso) — arquivo de apoio da feature, fora da tabela do §4. (6) O caso 6 e o 7 também são verificados no `useSaveRoutine.test.ts`; o caso 10 no `utils.test.ts` e no `useCreateExecution.test.ts`.

> **Revisão 3 (2026-12-04) — verificação no navegador e no Figma (L01, L03):** substitui o item 1 da Revisão 2. (1) O total de hoje sai na caixa azul de informação do `ScheduleFields` (`border-info-border bg-info-soft text-info`, ícone `Package`), como no L01; com a frequência incompleta ela diz "Preencha a frequência para ver quantos insumos entram hoje." em vez de "Calculando…" sem fim. (2) A prévia acima de 1.000 sai em `BaseAlert` `neutral` com `Info`, não em `warning`: a rotina ainda salva, só o início é recusado. (3) O aviso "Rotina salva. Ela conta todos os insumos a partir da próxima contagem." sai na mesma caixa azul (`tone: 'info'` no `RoutineNotice`); "Rotina criada." e "Rotina atualizada." seguem como sucesso. (4) O controle "Todos os insumos" / "Grupos" usa `tone="brand"` e a largura do conteúdo (`w-fit`), como no L01. Os ícones do controle seguem pendentes (item 2 da Revisão 2).

> **Revisão 4 (2026-12-04) — perguntas do `shared` fechadas pelo usuário:** (1) o `BaseAlert` ganhou o tom `info` (azul, ícone `Info` por padrão): o total de "Todos os insumos" (ícone `Package`) e o aviso "Rotina salva…" do detalhe usam `BaseAlert tone="info"` no lugar das caixas azuis feitas à mão (Revisão 3). O aviso acima de 1.000 insumos segue neutro. (2) "Todos os insumos" e "Grupos" têm os ícones `Package` e `LayoutGrid` do L01 dentro do controle (Revisão 2, item 2).

> **Revisão 5 (2026-12-14) — contagem completa ou parcial ([Stock-Count 37](./SPEC-37-FRONT-COUNT-KIND-STOCK-COUNT.md)):** o controle "Todos os insumos" · "Grupos" do formulário da rotina vira os cartões Completa e Parcial; os rótulos "Todos os insumos" da tabela e do cabeçalho viram "Completa"; sem grupo marcado a prévia mostra o aviso e o início da ocorrência é recusado.

> **Revisão (2026-12-21):** telas removidas na [Stock-Count 54](./SPEC-54-FRONT-OVERVIEW-NO-ROUTINES-STOCK-COUNT.md) — a rotina "Todos os insumos" e a seção "O que contar" do formulário de rotina.

---

## 1. Objetivo

O formulário da rotina ganha "O que contar": "Todos os insumos" ou "Grupos" (136). A rotina de todos é a contagem completa, o corte exato do CMV (115); a composição é calculada ao iniciar cada contagem.

## 2. Escopo

**Dentro do escopo**

- Seção "O que contar" no formulário (criar e editar) com a escolha e a prévia do total de hoje.
- Visão Geral, detalhe da rotina e textos dos erros novos.

**Fora do escopo**

- A contagem avulsa (`AdHocView`): já tem o escopo "todos"; o backend passou a incluir os inativos com saldo (Stock-Count 25 D1), e só o texto do erro `SELECTION_EMPTY` dela muda (§7).
- Dizer na contagem se ela foi completa: Stock-Count 19 a 21.

## 3. Inventário do Figma

| Frame | O que entra | Componente |
|-------|-------------|------------|
| L01 | Seção "O que contar" / "Todos os insumos, ou só os grupos escolhidos."; `BaseSegmentedControl` "Todos os insumos" (ícone `Package`) e "Grupos" (ícone `LayoutGrid`); com "Todos": aviso informativo "{n} insumos hoje: os ativos e os inativos que ainda têm saldo. Um insumo novo entra sozinho na próxima contagem." e a legenda "É a contagem completa: com ela nas duas pontas da semana, o CMV fecha. A composição é calculada ao iniciar cada contagem."; com "Grupos": a seção de grupos de hoje | `RoutineScopeSection`, `RoutineGroupsSection` |
| L02 | Detalhe: cartão O QUE CONTA "Todos os insumos · {n} hoje" / "ativos e inativos com saldo" | `RoutineHeaderCard` |
| L03 | Visão Geral, coluna "O que conta": selo "Todos os insumos · {n}" (success, ícone `Package`) ou "{g} grupos · {n} insumos" (neutral, ícone `LayoutGrid`); ao editar, trocar para todos mostra "Os {g} grupos saem desta rotina"; "Grupos · nenhum escolhido" com "Escolha ao menos 1 grupo, ou conte todos os insumos."; `COUNT_TOO_MANY_ITEMS` "A empresa tem mais de 1.000 insumos para contar. Use grupos, em mais de uma rotina."; prévia acima de 1.000 "Hoje são {n} insumos. Acima de 1.000 a contagem não inicia: use grupos, em mais de uma rotina."; aviso ao salvar "Rotina salva. Ela conta todos os insumos a partir da próxima contagem."; `SELECTION_EMPTY` "Não há insumos ativos, nem inativos com saldo, para contar." | `RoutinesTable`, `RoutineScopeSection`, `utils.ts` |

Sobra de design (não entra): a legenda da composição do L03 (ativo, inativo com saldo, inativo sem saldo, insumo criado depois) é documentação do frame, não texto de tela.

## 4. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/stock-count/schemas/routine-form.schema.ts` | alterar | §6.1 |
| `frontend/src/features/stock-count/schemas/routine.schema.ts` | alterar | `all_items: z.boolean()` |
| `frontend/src/features/stock-count/schemas/routine-detail.schema.ts` | alterar | Prévia: `too_large: z.boolean()` |
| `frontend/src/features/stock-count/service.ts` | alterar | `RoutinePreviewBody.all_items`; `group_ids` opcional |
| `frontend/src/features/stock-count/composables/useRoutineForm.ts` | alterar | Valores iniciais (`allItems`), e o mapeamento da rotina carregada |
| `frontend/src/features/stock-count/composables/useRoutinePreview.ts` | alterar | Prévia com `all_items`, sem esperar grupos |
| `frontend/src/features/stock-count/composables/useSaveRoutine.ts` | alterar | Aviso de "todos" (§7) |
| `frontend/src/features/stock-count/components/RoutineScopeSection.vue` | criar | §6.2 |
| `frontend/src/features/stock-count/components/RoutineGroupsSection.vue` | alterar | Só o conteúdo de "Grupos"; o título passa à seção nova |
| `frontend/src/features/stock-count/views/RoutineFormView.vue` | alterar | `RoutineScopeSection` no lugar da seção de grupos |
| `frontend/src/features/stock-count/components/RoutinesTable.vue` | alterar | Coluna "O que conta" (§6.3) |
| `frontend/src/features/stock-count/components/RoutineHeaderCard.vue` | alterar | Cartão O QUE CONTA (§6.3) |
| `frontend/src/features/stock-count/utils.ts` | alterar | `occurrenceError`: `COUNT_TOO_MANY_ITEMS` e `SELECTION_EMPTY` |
| `frontend/src/features/stock-count/composables/useCreateExecution.ts` | alterar | Texto de `SELECTION_EMPTY` |
| `frontend/src/features/stock-count/store.ts` | alterar | O rascunho guarda `allItems` |
| `frontend/src/features/stock-count/fixtures.ts` | alterar | Rotina de todos |
| Stories de `RoutineFormView`, `RoutineDetailView` e `StockCountView` | alterar | Rotina de todos |
| Testes do §9 | alterar | — |

Conferido no código (2026-12-03): o formulário exige um grupo ativo no zod (`NO_GROUP_MESSAGE`); a prévia é `POST /routines/preview` 400 ms depois da última mudança e devolve `group_count` e `unique_item_count`; `RoutinesTable` tem a coluna "Grupos" com os nomes; `RoutineHeaderCard` mostra "{g} grupos · {n} insumos" com a lista expansível; o aviso de salvar vai pelo estado da navegação (`notice`).

### 4.1. Testes existentes que quebram

| Arquivo | O que fazer |
|---------|-------------|
| `schemas/routine-form.schema.test.ts`, `views/RoutineFormView.test.ts` | O grupo só é exigido em "Grupos"; casos 1 a 3 |
| `components/RoutineGroupsSection.test.ts` | Sem o título da seção |
| `components/RoutinesTable.test.ts` | A coluna muda de nome e de conteúdo; caso 8 |
| `components/RoutineHeaderCard.test.ts` | Caso 9 |
| `composables/useRoutinePreview.test.ts` | Caso 4 |
| `composables/useCreateExecution.test.ts` | Texto novo de `SELECTION_EMPTY` |

## 5. Contrato consumido

| Rota | O que muda |
|------|------------|
| `POST /stock-count/routines`, `PATCH .../{id}` | `all_items: true` sem `group_ids`; `all_items: false` com 1 a 20 grupos |
| `POST /stock-count/routines/preview` | `all_items`; resposta com `too_large` |
| `GET /stock-count/routines`, `GET .../{id}` | `all_items`; `unique_item_count` é o total de hoje na rotina de todos |
| `POST .../occurrences` | `422 COUNT_TOO_MANY_ITEMS` |

## 6. Especificação técnica

### 6.1. Formulário

- `routineFormSchema` ganha `allItems: z.boolean()`. A regra dos grupos (`NO_GROUP_MESSAGE`, máximo e repetidos) passa ao `superRefine` e só vale com `allItems` falso; a mensagem de "nenhum grupo" vira "Escolha ao menos 1 grupo, ou conte todos os insumos." (L03).
- `toRoutineBody`: com `allItems`, `{ all_items: true }` sem `group_ids`; sem ele, `{ all_items: false, group_ids }`. No PATCH, o mesmo corpo (a rotina de todos que volta a grupos manda `all_items: false` e os grupos).
- `toPreviewBody`: com `allItems`, `{ ..., all_items: true }` sem grupos; a prévia sai mesmo sem grupo escolhido.
- Valores iniciais: rotina nova com `allItems: true` (D1); rotina carregada com o `all_items` dela.

### 6.2. `RoutineScopeSection.vue`

Cartão "O que contar" no padrão das outras seções do formulário (ícone `Layers`). `BaseSegmentedControl` ligado a `allItems`.

- **Todos:** `BaseAlert tone="info"` com o total da prévia (`unique_item_count`), e a legenda do L01. Com `too_large`, o aviso vira `tone="neutral"` com ícone `Info` e o texto da prévia acima de 1.000 (D3). Sem prévia ainda, o aviso mostra "Calculando…".
- **Grupos:** `RoutineGroupsSection` como hoje.
- Ao editar uma rotina de grupos e escolher "Todos", aparece abaixo o aviso âmbar "Os {g} grupos saem desta rotina" (g = grupos da rotina salva). Os grupos ficam no formulário enquanto não salvar (D2): voltar para "Grupos" os mostra de novo.

### 6.3. Visão Geral e detalhe

- `RoutinesTable`: a coluna "Grupos" vira "O que conta". Rotina de todos: `BaseBadge tone="success"` com `Package`, "Todos os insumos · {n}". Rotina de grupos: `BaseBadge tone="neutral"` com `LayoutGrid`, "{g} grupos · {n} insumos", e os nomes dos grupos no `title`. No celular, a mesma linha no lugar de `data-part="items"`.
- `RoutineHeaderCard`: o cartão O QUE CONTA mostra "Todos os insumos · {n} hoje" e a legenda "ativos e inativos com saldo"; sem a lista de grupos. Rotina de grupos, como hoje.

## 7. Ações e erros

| Ação | Sucesso | Erro → texto |
|------|---------|--------------|
| Salvar rotina de todos | Volta ao detalhe com "Rotina salva. Ela conta todos os insumos a partir da próxima contagem." (`tone="info"`; a de grupos continua "Rotina criada." / "Rotina atualizada.") | `VALIDATION_ERROR` em `group_ids` → "Escolha ao menos 1 grupo, ou conte todos os insumos." na seção |
| Iniciar ocorrência | Como hoje | `COUNT_TOO_MANY_ITEMS` → "A empresa tem mais de 1.000 insumos para contar. Use grupos, em mais de uma rotina."; `SELECTION_EMPTY` → "Não há insumos ativos, nem inativos com saldo, para contar." |
| Criar avulsa "todos" | Como hoje | `SELECTION_EMPTY` → "Não há insumos ativos, nem inativos com saldo, para contar." no escopo "todos"; nos outros escopos o texto de hoje |

O aviso do salvar de todos tem tom próprio: o `notice` do estado da navegação passa a `{ text, tone }`, e o detalhe usa o tom recebido (`success` por padrão).

## 8. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A rotina nova abre em "Todos os insumos" | O L01 mostra esse estado; é o caminho do CMV exato (115) |
| D2 | Trocar de escopo não apaga os grupos do formulário; o PATCH apaga no servidor | Voltar atrás sem perder o que foi escolhido; o aviso diz o que sai ao salvar |
| D3 | A prévia acima de 1.000 avisa e deixa salvar | O backend recusa só ao iniciar (136); a empresa pode tirar insumos antes |
| D4 | A rotina de todos guarda `allItems` no rascunho do `useRoutineDraftStore` | O "Criar novo grupo" volta ao formulário com a escolha |

## 9. Critérios de aceite

- [x] Criar e editar rotina com "Todos os insumos" e com "Grupos"; o corpo segue o §6.1.
- [x] A prévia mostra o total de hoje e o aviso acima de 1.000.
- [x] Visão Geral e detalhe mostram "O que conta" com os textos do L02 e do L03.
- [x] Os erros novos têm os textos do §7.
- [x] Os casos da §10 passam; `npm run test`, `vue-tsc` e `lint` limpos.

## 10. Casos de teste

**Schema do formulário**
1. Com `allItems`, valida sem grupos; sem ele, exige um grupo ativo com a mensagem nova.
2. `toRoutineBody` com todos não manda `group_ids`; com grupos, manda `all_items: false`.
3. `toPreviewBody` com todos sai sem grupos.

**`composables/useRoutinePreview.test.ts`**
4. Com todos, chama a prévia com `all_items: true` e sem `group_ids`.

**`views/RoutineFormView.test.ts`**
5. Rotina nova abre em "Todos os insumos" com "{n} insumos hoje…"; `too_large` mostra o aviso acima de 1.000 e o salvar continua habilitado.
6. Editar rotina de grupos e trocar para todos: aviso "Os {g} grupos saem desta rotina"; voltar mostra os grupos; salvar manda `all_items: true`.
7. Salvar rotina de todos leva ao detalhe com o aviso informativo.

**`components/RoutinesTable.test.ts`**
8. Coluna "O que conta" com os dois selos.

**`components/RoutineHeaderCard.test.ts`**
9. Rotina de todos: "Todos os insumos · 148 hoje" e "ativos e inativos com saldo", sem lista de grupos.

**`utils.test.ts` e `composables/useCreateExecution.test.ts`**
10. `occurrenceError` com `COUNT_TOO_MANY_ITEMS` e `SELECTION_EMPTY`; a avulsa "todos" com `SELECTION_EMPTY`.
