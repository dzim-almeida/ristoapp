# Stock-Count 37 — Contagem completa ou parcial na criação da contagem e da rotina

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-14) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Stock-Count 35](./SPEC-35-CMV-COMPLETE-COUNT-STOCK-COUNT.md), [Stock-Count 36](./SPEC-36-CMV-CLOSING-CYCLES-STOCK-COUNT.md), [Inventory 51](../../inventory/completed/SPEC-51-FRONT-GROUP-CMV-FLAG-INVENTORY.md) (a tela para onde o link leva) |
| Bloqueia     | — |
| Referência   | [Acordo dos grupos CMV](../../../docs/stock-count/ACORDO-GRUPOS-CMV.md) decisões 180 e 181 e leve L3, Revisão 1; [Stock-Count 09](./SPEC-09-FRONT-ROUTINES-AD-HOC-STOCK-COUNT.md) (contagem avulsa), [Stock-Count 26](./SPEC-26-FRONT-ALL-ITEMS-ROUTINE-STOCK-COUNT.md) (rotina "Todos os insumos"). **Sem frame:** o usuário dispensou a fase de design e pediu, em 2026-12-13, os cartões de opção da criação de ficha técnica |

> **Revisão (2026-12-21):** as abas da Parcial passam a ser "Grupos de insumo" e "Insumos" ([Stock-Count 55](./SPEC-55-FRONT-NEW-COUNT-NAME-CARDS-STOCK-COUNT.md)); as de categorias e de grupos de contagem saíram. Completa e parcial seguem como aqui, e `SelectionSummary` ganhou a linha de cartões e o aviso de fechamento do ciclo.

> **Revisão 1 (2026-12-14) — implementação:** (a) `CompleteCountNotice` ganhou duas props além das do §8.2, `tooLargeText` e `waitingText`: o texto do limite de 1.000 é de cada tela (a avulsa e a rotina mantêm os seus) e a rotina ainda mostra "Preencha a frequência..." sem prévia; (b) `SelectionScopeTabs` ganhou as props `previewLoading` e `noCmvGroups` (a `AdHocView` lê o erro da prévia e as repassa); (c) na `AdHocView`, `COUNT_NO_CMV_GROUPS` desliga **os dois** botões, como o §8.3 pede, e a prévia some (o erro vira `noCmvGroups`); (d) a Completa vazia na avulsa mostra o texto novo de `ALL_ITEMS_EMPTY_MESSAGE` também no resumo; (e) o estado "sem grupo marcado" da rotina é inferido de `unique_item_count === 0` (a prévia da rotina não recusa), e não distingue um grupo marcado sem insumos; (f) em telefones as três abas da Parcial dividem uma linha (`grid-cols-3`); (g) o texto de ajuda da aba Grupos passou a "Selecione um ou mais grupos de contagem ativos." (§8.3). Testes de hoje ajustados só nos textos e nos pontos onde o controle "Todos os insumos" virou os cartões. **Numeração:** a série (era 33, 34 e 35) foi renumerada para 35, 36 e 37 em 2026-12-14.

> **Revisão (2026-12-21):** telas removidas na [Stock-Count 54](./SPEC-54-FRONT-OVERVIEW-NO-ROUTINES-STOCK-COUNT.md) — a parte da rotina (o tipo de contagem no formulário de rotina); a avulsa continua até a Stock-Count 55.

---

## 1. Objetivo

Na criação de uma contagem avulsa e no formulário de rotina, o usuário escolhe primeiro **Completa** ou **Parcial** em dois cartões de opção, iguais aos do tipo da ficha técnica (`BaseOptionCardGroup`, `emphasis="strong"`).
- **Completa:** o sistema avisa que só entram os insumos dos grupos com "Conta no CMV" marcado.
- **Parcial:** pede para escolher os insumos (avulsa: por insumos, categorias ou grupos de contagem; rotina: por grupos de contagem, como hoje).

Sem grupo marcado, a completa é recusada com a mensagem da API (`COUNT_NO_CMV_GROUPS`).

## 2. Escopo

**Dentro do escopo**
- Componente `CountKindCards` (Completa · Parcial).
- `SelectionScopeTabs`: os cartões no lugar da aba "Todos os insumos"; abas da Parcial "Insumos", "Categorias" e "Grupos".
- `RoutineScopeSection`: os cartões no lugar do controle "Todos os insumos" · "Grupos".
- Aviso da completa, com total, link para os grupos de insumo e o estado sem grupo marcado.
- Rótulo "Completa" no lugar de "Todos os insumos" na tabela de rotinas, no cabeçalho da rotina e no da execução.
- `COUNT_NO_CMV_GROUPS` na criação avulsa, na prévia e no início da ocorrência.

**Fora do escopo**
- Telas dos grupos de insumo: [Inventory 51](../../inventory/completed/SPEC-51-FRONT-GROUP-CMV-FLAG-INVENTORY.md).
- Rotina parcial por insumos ou categorias (a API da rotina só aceita grupos de contagem): fica para a série que remove os grupos de contagem.
- Relatório, avisos de contagem parcial e de ciclo incompleto: os textos de hoje continuam certos (Stock-Count 36 §4).
- Medição por grupo do inventory: série seguinte.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/stock-count/components/CountKindCards.vue` | criar | Os dois cartões (§8.1) |
| `frontend/src/features/stock-count/components/CompleteCountNotice.vue` | criar | Aviso da completa (§8.2) |
| `frontend/src/features/stock-count/components/SelectionScopeTabs.vue` | alterar | Cartões, abas da Parcial, textos (§8.3) |
| `frontend/src/features/stock-count/components/SelectionSummary.vue` | alterar | Texto do total da completa |
| `frontend/src/features/stock-count/components/RoutineScopeSection.vue` | alterar | Cartões e aviso (§8.4) |
| `frontend/src/features/stock-count/components/RoutinesTable.vue`, `RoutineHeaderCard.vue`, `ExecutionHeaderCard.vue` | alterar | Rótulo "Completa" (§8.5) |
| `frontend/src/features/stock-count/views/AdHocView.vue` | alterar | Erro da prévia e bloqueio (§8.3) |
| `frontend/src/features/stock-count/composables/useCreateExecution.ts` | alterar | `COUNT_NO_CMV_GROUPS` |
| `frontend/src/features/stock-count/utils/routines.ts` | alterar | `occurrenceError` com `COUNT_NO_CMV_GROUPS`; texto de `ALL_ITEMS_EMPTY_MESSAGE` |
| `frontend/src/features/stock-count/constants.ts` | alterar | `NO_CMV_GROUPS_MESSAGE`, `ITEM_GROUPS_PATH = '/estoque/grupos'` |
| `frontend/src/features/stock-count/README.md` | alterar | Os dois componentes novos |
| Testes e stories de `SelectionScopeTabs`, `SelectionSummary`, `AdHocView`, `RoutineFormView`, `RoutinesTable`, `RoutineHeaderCard`, `ExecutionHeaderCard`, `useCreateExecution` e `routines` | alterar | Textos e casos novos (§11) |

Conferido no código (2026-12-13):
- `SelectionScopeTabs` tem um `BaseSegmentedControl` com `all`, `categories`, `groups` e `items` ("Todos os insumos", "Categorias", "Grupos", "Itens") e o texto de ajuda por escopo; `AdHocView` guarda o `scope` no formulário (`ad-hoc-form.schema.ts`), sem mudança de schema.
- `RoutineScopeSection` liga o controle a `allItems` (`true` = "Todos os insumos"); o formulário e a API da rotina não mudam.
- `ModalityCards.vue` já usa `BaseOptionCardGroup` com `tone="brand"` e `emphasis="strong"`, como `RecipeDataSection.vue`. Tons de `BaseOptionCard`: `brand`, `neutral`, `violet`, `amber`, `success`.
- A prévia de `scope="all"` passa a responder `422 COUNT_NO_CMV_GROUPS` sem grupo marcado (Stock-Count 35): hoje `AdHocView` só lê `preview.data`; o erro precisa ser lido.
- Nenhuma feature importa outra: o link para os grupos de insumo usa o caminho `/estoque/grupos` (rota `estoque-grupos` do inventory), sem importar `features/inventory`.

## 4. Inventário (sem Figma)

Sem frame (D1). Cartões iguais aos da ficha técnica e da modalidade; textos desta spec.

## 5. Contrato consumido

| Rota | Uso |
|------|-----|
| `POST /stock-count/executions/preview` | `scope="all"`: total da completa ou `422 COUNT_NO_CMV_GROUPS` |
| `POST /stock-count/executions` | `COUNT_NO_CMV_GROUPS` na criação |
| `POST /stock-count/routines/preview` | `all_items=true`: `unique_item_count` (0 sem grupo marcado) |
| Início da ocorrência | `COUNT_NO_CMV_GROUPS` |

| Código | Mensagem na tela |
|--------|------------------|
| `COUNT_NO_CMV_GROUPS` | "Nenhum grupo de insumos conta no CMV. Marque \"Conta no CMV\" em ao menos um grupo para fazer a contagem completa." |
| `SELECTION_EMPTY` na completa | "Os grupos que contam no CMV não têm insumos ativos, nem inativos com saldo." |

## 6. Schemas

Sem mudança: `scope` continua `all | categories | groups | items`; `allItems` continua no formulário da rotina. `kind` é derivado: `scope === 'all'` (avulsa) ou `allItems` (rotina) = Completa.

## 7. Dados

Sem chamada nova. A prévia de hoje (`useSelectionPreview`) passa a expor o erro para a tela.

## 8. Componentes e telas

### 8.1. `CountKindCards`

```vue
<BaseOptionCardGroup :model-value="kind" :columns="2" legend="Tipo de contagem" @update:model-value="...">
  <BaseOptionCard value="complete" tone="success" emphasis="strong" :icon="ListChecks"
    title="Completa" description="Todos os insumos dos grupos que contam no CMV. Fecha o ciclo do CMV." />
  <BaseOptionCard value="partial" tone="brand" emphasis="strong" :icon="ListFilter"
    title="Parcial" description="Você escolhe os insumos. Atualiza o estoque, mas não fecha o ciclo." />
</BaseOptionCardGroup>
```

`v-model` `'complete' | 'partial'`; `disabled` como o `ModalityCards`. No celular, uma coluna.

### 8.2. `CompleteCountNotice`

Props: `count: number | null`, `tooLarge: boolean`, `noCmvGroups: boolean`, `loading: boolean`.

- Normal: `BaseAlert tone="info"`, ícone `Calculator`, título **"Entram só os grupos que contam no CMV"**, texto "A contagem traz os insumos dos grupos de insumo com \"Conta no CMV\" marcado: os ativos e os inativos que ainda têm saldo. {N} insumos hoje." e link **"Ver grupos de insumo"** (`RouterLink to="/estoque/grupos"`).
- `loading`: "Calculando…" no lugar do total.
- `tooLarge`: o texto de hoje do limite de 1.000 (avulsa e rotina mantêm os seus).
- `noCmvGroups`: `BaseAlert tone="warning"`, título **"Nenhum grupo conta no CMV"**, texto da §5 e o mesmo link.

### 8.3. Avulsa (`SelectionScopeTabs`, `AdHocView`, `SelectionSummary`)

- Topo de "O que contar": `CountKindCards`. Subtítulo da seção: "Escolha a contagem completa ou os insumos de uma contagem parcial."
- Completa (`scope="all"`): `CompleteCountNotice` com o total da prévia. Sem abas.
- Parcial: `BaseSegmentedControl` com **"Insumos"** (`items`), **"Categorias"** (`categories`) e **"Grupos"** (`groups`), nessa ordem, e o conteúdo de hoje de cada aba. Ao trocar Completa → Parcial, o escopo vai para `items`; ao voltar para Parcial, mantém a última aba escolhida nesta tela.
- Ajudas da Parcial (como hoje, `HELP`): "Busque e escolha os insumos ativos que entram na contagem." · "Selecione uma ou mais categorias. Entram os insumos ativos de cada uma." · "Selecione um ou mais grupos de contagem ativos."
- `AdHocView`: erro da prévia com código `COUNT_NO_CMV_GROUPS` → `noCmvGroups` e `blocked = true` ("Iniciar contagem" e "Salvar rascunho" desligados, como no limite). O erro da criação com o mesmo código mostra a mensagem da §5 como erro da seleção.
- `SelectionSummary` da completa: "{N} insumos do CMV".

### 8.4. Rotina (`RoutineScopeSection`)

- `CountKindCards` no lugar do `BaseSegmentedControl`; `complete` = `allItems`. Subtítulo: "A contagem completa, ou só os grupos de contagem escolhidos."
- Completa: `CompleteCountNotice` com `unique_item_count`; `noCmvGroups` quando a prévia chega com 0 (a prévia da rotina não recusa, Stock-Count 35 D4). O aviso de hoje "É a contagem completa..." vira a frase "A composição é calculada ao iniciar cada contagem: um insumo novo de grupo do CMV entra sozinho." O aviso "Os grupos saem desta rotina" continua.
- Parcial: `RoutineGroupsSection` como hoje.
- A rotina completa salva mesmo sem grupo marcado; o início é recusado (L3).

### 8.5. Rótulos

| Onde | Hoje | Agora |
|------|------|-------|
| `RoutinesTable` | "Todos os insumos · N" | "Completa · N" |
| `RoutineHeaderCard` | "Todos os insumos · N hoje" | "Completa · N hoje" |
| `ExecutionHeaderCard` (`all`) | "Todos os insumos" | "Completa" |

### 8.6. Ações e erros

| Código | Onde | Tela |
|--------|------|------|
| `COUNT_NO_CMV_GROUPS` | prévia avulsa | Aviso de warning do §8.2; botões desligados |
| `COUNT_NO_CMV_GROUPS` | criação avulsa | Erro da seleção com o texto da §5 |
| `COUNT_NO_CMV_GROUPS` | iniciar ocorrência | Alerta do topo (`occurrenceError`) com o texto da §5 |
| `SELECTION_EMPTY` na completa | criação e início | Texto da §5 (`ALL_ITEMS_EMPTY_MESSAGE`) |

## 9. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Sem frame: cartões da ficha técnica e textos desta spec | O usuário dispensou o design e pediu os cartões (2026-12-13) |
| D2 | Completa em `success` (verde) e Parcial em `brand` | "Cor bonitinha" pedida; o verde marca a que fecha o ciclo. Os dois em `emphasis="strong"`, como a ficha |
| D3 | A Parcial da avulsa mantém Insumos, Categorias e Grupos, com Insumos primeiro | Recomendação aceita pelo usuário ("pode fazer as duas specs"): não perde formas de hoje; "Insumos" é o que ele pediu |
| D4 | A rotina usa os mesmos cartões; a Parcial da rotina continua por grupos de contagem | Recomendação aceita; a API da rotina só aceita grupos até a série seguinte |
| D5 | "Itens" passa a "Insumos" na aba | O vocabulário das outras telas |
| D6 | Link para os grupos de insumo pelo caminho, sem importar a feature `inventory` | Regra de dependência entre features |

## 10. Critérios de aceite

- [ ] Avulsa: cartões, aviso da completa com total e link, abas da Parcial, bloqueio sem grupo marcado (casos 01 a 09).
- [ ] Rotina: cartões, aviso e estado sem grupo marcado (casos 10 a 13).
- [ ] Rótulos "Completa" e o erro de início da ocorrência (casos 14 a 17).
- [ ] `npm run test`, `npm run lint` e `npx vue-tsc --noEmit -p tsconfig.app.json` sem erro.
- [ ] Verificação no navegador (skill `verify`) ao fim da série: criar completa e parcial, desmarcar todos os grupos e ver a recusa.

## 11. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `CountKindCards.test.ts` (novo) | Clicar em Parcial e em Completa | `update:modelValue` `partial` e `complete`; `disabled` não escolhe |
| 02 | `SelectionScopeTabs.test.ts` | Escopo `all` | Cartão Completa marcado; aviso "Entram só os grupos que contam no CMV" com o total; sem abas |
| 03 | `SelectionScopeTabs.test.ts` | Clicar em Parcial | `update:scope` `items`; abas Insumos, Categorias e Grupos, nessa ordem |
| 04 | `SelectionScopeTabs.test.ts` | Parcial em Categorias, ir para Completa e voltar | Volta em Categorias |
| 05 | `SelectionScopeTabs.test.ts` | Link "Ver grupos de insumo" | `href` `/estoque/grupos` |
| 06 | `AdHocView.test.ts` | Prévia `422 COUNT_NO_CMV_GROUPS` | Aviso "Nenhum grupo conta no CMV"; "Iniciar contagem" e "Salvar rascunho" desligados |
| 07 | `useCreateExecution.test.ts` | Criação com `COUNT_NO_CMV_GROUPS` | `selectionError` com o texto da §5 |
| 08 | `useCreateExecution.test.ts` | `SELECTION_EMPTY` com `scope="all"` | Texto novo de `ALL_ITEMS_EMPTY_MESSAGE` |
| 09 | `SelectionSummary.test.ts` | Completa com 42 | "42 insumos do CMV" |
| 10 | `RoutineFormView.test.ts` | Abrir rotina nova | Cartões com Completa ou Parcial conforme `allItems` |
| 11 | `RoutineFormView.test.ts` | Completa com prévia 120 | Aviso com "120 insumos hoje" e link |
| 12 | `RoutineFormView.test.ts` | Completa com prévia 0 | Aviso de warning "Nenhum grupo conta no CMV"; salvar continua possível |
| 13 | `RoutineFormView.test.ts` | Parcial | `RoutineGroupsSection` como hoje |
| 14 | `RoutinesTable.test.ts` | Rotina `all_items` | "Completa · N" |
| 15 | `RoutineHeaderCard.test.ts` | Rotina `all_items` | "Completa · N hoje" |
| 16 | `ExecutionHeaderCard.test.ts` (novo) | Execução `scope="all"` | "Completa" |
| 17 | `routines.test.ts` | `occurrenceError` com `COUNT_NO_CMV_GROUPS` | Texto da §5 |
