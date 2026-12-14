# Inventory 13 — Telas do estoque: tipo do insumo, FC padrão e insumo semi-preparado

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-23) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Inventory 11, Inventory 12, Tech-spec 04 |
| Bloqueia     | — |
| Referência   | [Acordo do `tech-spec`](../../../docs/tech-spec/ACORDO.md) decisões 5, 9, 10, 35, 37 e 38; Inventory 05, 07 e 08 (telas que mudam); Transactions 06 (modal de movimentação) |

> **Revisão 5 (2026-12-13) — Visão Geral sem o seletor de tipo:** o seletor "Todos / Comprados / Produzidos" (D1, D2, casos 01, 02, 06, 07, 10, 16) sai da Visão Geral. Sem o seletor, `?tipo=` deixa de filtrar (um link antigo lista tudo), cards, lista e resumo não enviam `kind`, e "Ver lotes" com a nota de lotes saem da Visão Geral (os lotes seguem em Produções e no detalhe do insumo). A tabela perde a mensagem "Nenhum insumo produzido", que só aparecia na visão "Produzidos". `InventoryKindSelector.vue` e `ITEM_KIND_OPTIONS` foram removidos, sem uso e sem testes novos.

> **Revisão (2026-12-12) — Inventory 49:** o filtro de grupos não existe na visão "Produzidos" (as categorias dela são as do grupo de sistema Produção) e o insumo produzido mostra grupo e categoria travados. Ver [Inventory 49](./SPEC-49-FRONT-ITEM-GROUP-FIELDS-INVENTORY.md).

> **Revisão 1 (2026-10-23) — implementação:** (1) FC com mais de 2 casas recusado com "Use no máximo 2 casas decimais." e FC vazio com "Informe o fator de correção." (o caso 05 não trazia as mensagens). (2) `useRecipeByItem(itemId, kind)`: o tipo do insumo decide se a consulta roda. (3) O modal lê o `kind` do detalhe do insumo escolhido (`GET /items/{id}`, `movementItemSchema`), que já é carregado ao escolher; a busca não muda. (4) `ITEM_IN_USE`: a mensagem da API vira o corpo do diálogo de exclusão, e o botão passa a "Inativar" (tom neutro); com o insumo já inativo, a mensagem fica no aviso do diálogo. (5) Com "Insumo semi-preparado" escolhido e nenhum insumo, a tabela diz "Nenhum insumo semi-preparado" / "Os insumos semi-preparados são criados pelas sub-receitas das fichas técnicas.", sem o botão "Novo Insumo" (decisão 38). (6) O link "Ver ficha técnica" usa a rota `ficha-tecnica`, que nasce na Tech-spec 07. (7) `SEMI_PREPARED_MANAGED_BY_RECIPE` também recarrega o insumo nas ações de status e de embalagem. Fora da lista: `composables/useUpdateItem.ts`, `useItemLifecycle.ts` e `usePackageActions.ts` (erros novos), `composables/useRecipeByItem.test.ts`, `movements/constants.ts` (dica do cartão), `movements/composables/useCreateMovement.ts` (erro novo), fixtures e stories com `kind` e `correction_factor`.

> **Revisão 2 (2026-10-26) — teste manual do usuário:** (1) O seletor de tipo usa o `BaseSegmentedControl` com `tone="brand"`: a opção escolhida fica no fundo claro da marca com borda `primary`. (2) O selo "Semi-preparado" sai: a coluna da categoria mostra "Semi-preparado" como texto, com o ícone de etiqueta, igual às outras categorias; a coluna do nome fica sem selo. (3) A dica do FC padrão ("Bruto ÷ líquido. Usado ao incluir o insumo numa ficha técnica.") sai do lado do rótulo e vai para baixo do campo, que volta ao alinhamento dos outros campos da linha.

> **Revisão 3 (2026-11-19):** campo `is_resale` (caixa "Item de revenda", oculta para semi-preparado, selo "Revenda" e filtro da lista), na [Inventory 25](./SPEC-25-FRONT-ITEM-RESALE-INVENTORY.md).

> **Revisão 4 (2026-11-20) — Inventory 26:** aviso de saldo desatualizado na Visão Geral e no detalhe (Inventory 26): o marcador e a legenda valem também para o insumo semi-preparado; nada muda na visão por tipo.

---

## 1. Objetivo

Levar para as telas do estoque o que as fichas técnicas mudaram no insumo:

1. **Visão Geral:** seletor **Todos · Insumo bruto · Insumo semi-preparado**; os cards e a tabela seguem a seleção; o insumo semi-preparado tem um selo na linha.
2. **Cadastro e edição do insumo:** campo **Fator de correção padrão** (FC, padrão 1,00).
3. **Detalhe do insumo semi-preparado:** nome travado com o aviso e o link **"Ver ficha técnica"**; sem inativar, reativar, trocar a unidade base, excluir nem embalagens; o card de custo mostra também o **custo teórico da ficha**.
4. **Modal de movimentação:** a Entrada fica indisponível para insumo semi-preparado.
5. **Histórico:** texto da mudança do FC.

Não há frame no Figma para estas mudanças (acordo, P3): o layout reaproveita os componentes que as telas já usam.

## 2. Escopo

**Dentro do escopo:** as cinco mudanças acima e o tratamento dos erros novos do estoque (`SEMI_PREPARED_MANAGED_BY_RECIPE`, `SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, `ITEM_IN_USE`).

**Fora do escopo:** telas das fichas (Tech-specs 05 a 08); criar insumo semi-preparado pelo estoque (só pela ficha, decisão 38).

## 3. Inventário: o que muda em cada tela

| Tela | Elemento | Comportamento |
|------|----------|---------------|
| Visão Geral (`/estoque`) | Seletor de tipo acima dos cards | `BaseSegmentedControl` com "Todos", "Insumo bruto", "Insumo semi-preparado"; padrão "Todos" |
| | Cards | `GET /items/summary?kind=` com o tipo escolhido (decisão 37) |
| | Tabela | `GET /items?kind=`; o insumo semi-preparado ganha o selo `BaseBadge` `neutral` "Semi-preparado" ao lado do nome |
| Novo Insumo (`/estoque/insumos/novo`) | Campo novo na seção de dados | "Fator de correção padrão (FC)", `BaseDecimalInput` com 2 casas, padrão "1,00", dica "Bruto ÷ líquido. Usado ao incluir o insumo numa ficha técnica." |
| Detalhe (`/estoque/insumos/:itemId`) | Edição dos dados | Mesmo campo FC, editável |
| Detalhe de insumo semi-preparado | Nome | Campo desabilitado, com a dica "Nome definido pela ficha técnica." e o link "Ver ficha técnica" |
| | Menu "Ações" | Sem inativar, reativar, trocar unidade base e excluir; se não sobrar ação, o botão some |
| | Embalagens | Seção substituída pelo texto "Insumos semi-preparados não têm embalagens: a quantidade é controlada na unidade da ficha técnica." |
| | Card de custo | Linha "Custo teórico da ficha: R$ 13,64 / kg" abaixo do custo médio (decisão 10); some para o cozinheiro (valor `null`) |
| Modal "Nova Movimentação" | Cartão "Entrada" | Desabilitado com a dica "Insumos semi-preparados não recebem entrada por compra." quando o insumo escolhido é insumo semi-preparado; se a Entrada estava marcada, a seleção volta para "Saída" |
| Histórico do insumo | Mudança do FC | "Fator de correção alterado de 1,00 para 1,15" |

Textos de tela acima são propostos por esta spec (não há frame); aprovados junto com ela.

## 4. Estrutura de arquivos

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/inventory/schemas/common.schema.ts` | alterar | `itemKindSchema = z.enum(['raw', 'semi_prepared'])` |
| `features/inventory/schemas/item.schema.ts` | alterar | `kind` e `correction_factor` no item da lista e no detalhe; `recipeByItemSchema` (§7) |
| `features/inventory/schemas/filters.schema.ts` | alterar | Filtro `tipo` na URL (§6.1) |
| `features/inventory/schemas/item-form.schema.ts`, `item-edit.schema.ts` | alterar | Campo `correctionFactor` (§6.2) |
| `features/inventory/service.ts` | alterar | `kind` na lista e no resumo; `correction_factor` no cadastro e na edição; `getRecipeByItem` (§7) |
| `features/inventory/types.ts`, `constants.ts` | alterar | `ItemKind`, rótulos, chave `inventoryKeys.recipeByItem` |
| `features/inventory/composables/useInventoryFilters.ts`, `useInventorySummary.ts` | alterar | Tipo no filtro e no resumo |
| `features/inventory/composables/useRecipeByItem.ts` | criar | `useQuery` do custo teórico (§7) |
| `features/inventory/components/InventoryKindSelector.vue` | criar | Seletor de tipo |
| `features/inventory/components/InventoryItemsTable.vue` | alterar | Selo "Semi-preparado" |
| `features/inventory/components/ItemDetailsSection.vue` | alterar | Campo FC; nome travado no insumo semi-preparado |
| `features/inventory/components/ItemSummaryCards.vue` | alterar | Linha do custo teórico |
| `features/inventory/components/ItemActionsButton.vue`, `ItemActionsMenu.vue` | alterar | Ações escondidas no insumo semi-preparado |
| `features/inventory/views/InventoryView.vue`, `ItemDetailView.vue`, `AddItemView.vue` | alterar | Ligação das peças acima |
| `features/inventory/history.ts` | alterar | Texto de `correction_factor` |
| `features/movements/schemas/movement.schema.ts` | alterar | `kind` no item buscado pelo modal |
| `features/movements/components/MovementTypeCards.vue`, `MovementDrawer.vue` | alterar | Entrada desabilitada para insumo semi-preparado (§6.5) |
| Testes ao lado de cada arquivo alterado e as stories das views | alterar | §12 |

Testes existentes que mudam: as fixtures de item da lista e do detalhe (`features/inventory/*.test.ts`, `features/movements/fixtures.ts`) ganham `kind: 'raw'` e `correction_factor: '1.00'`, porque o schema passa a exigir os campos.

## 5. Rota e navegação

Sem rota nova. O link "Ver ficha técnica" vai para `{ name: 'ficha-tecnica', params: { recipeId } }` (Tech-spec 07 §5). O nome da rota é escrito como texto: a regra de frontend §3 não deixa o `inventory` importar o `route.ts` do `recipes`.

## 6. Comportamento

### 6.1. Seletor de tipo

- Parâmetro de URL `tipo` (`bruto` · `semi-preparado`; ausente = todos), lido e escrito no `filters.schema.ts` como os outros filtros; trocar volta à página 1.
- `kind` vai para `GET /items` e para `GET /items/summary`. O `useInventorySummary` passa a receber o tipo e entra na chave da consulta.
- `hasActiveFilters` não conta o tipo (ele é uma visão, não um filtro da barra; o botão "Limpar filtros" não o reseta).

### 6.2. FC padrão

- Formulário: `correctionFactor` como texto decimal com até 2 casas, entre "1,00" e "99,99" (mensagens "O fator de correção não pode ser menor que 1,00." e "O fator de correção pode ser no máximo 99,99."). Enviado como `correction_factor`.
- Cadastro: vem "1,00". Edição: só vai no `PATCH` se mudou (padrão da Inventory 08).

### 6.3. Detalhe do insumo semi-preparado

- `isSemiPrepared = item.kind === 'semi_prepared'`.
- Nome desabilitado; o `PATCH` nunca envia `name` para o insumo semi-preparado. Os outros campos seguem editáveis (Inventory 12 §4).
- `useRecipeByItem(itemId)` só roda para insumo semi-preparado. A linha do custo teórico e o link usam a resposta. `404` (ficha apagada não existe: decisão 6) é tratado como "sem ficha" e esconde a linha e o link.
- Ações escondidas: inativar, reativar, trocar unidade base, excluir. Embalagens: o texto da §3 no lugar da seção.

### 6.4. Erros novos

| Código | Onde | Tela |
|--------|------|------|
| `SEMI_PREPARED_MANAGED_BY_RECIPE` | Edição, status, embalagem, troca de base | Mensagem da API no aviso da página (não deveria acontecer: a tela já esconde) e recarrega o insumo |
| `ITEM_IN_USE` | Excluir | Mensagem da API no diálogo de exclusão, com o botão "Inativar" oferecido (como o `CATEGORY_IN_USE`) |
| `SEMI_PREPARED_PURCHASE_NOT_ALLOWED` | Modal, Entrada | Mensagem no topo do modal (não deveria acontecer: o cartão fica desabilitado) |

### 6.5. Modal de movimentação

- O item buscado no modal traz `kind` (o `GET /items` já devolve, Inventory 11).
- `MovementTypeCards` recebe `purchaseDisabled` e chama `setDisabled('purchase', …)` do `BaseOptionCardGroup`, com a dica na descrição do cartão.
- Escolher um insumo semi-preparado com "Entrada" marcada troca para "Saída" e limpa o custo, sem perder a quantidade.

## 7. Contrato consumido

| Rota | Uso | Spec |
|------|-----|------|
| `GET /inventory/items?kind=` · `GET /inventory/items/summary?kind=` | Visão Geral | Inventory 11 |
| `POST /inventory/items`, `PATCH /inventory/items/{item_id}` com `correction_factor` | Cadastro e edição | Inventory 11 |
| `GET /recipes/recipes/by-item/{item_id}` | Custo teórico e link | Tech-spec 04 §4.3 |

```ts
export const recipeByItemSchema = z.object({
  recipe: z.object({ id: z.uuid(), code: z.string(), name: z.string().min(1), is_active: z.boolean() }),
  unit: unitSchema,
  cost_per_unit: decimalTextSchema.nullable(),
})
```

`inventoryKeys.recipeByItem(itemId)` começa com `'inventory'`: invalidar `['inventory']` depois de uma movimentação também recarrega o custo teórico.

## 8. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Seletor de tipo como `BaseSegmentedControl` acima dos cards, não como mais um select da barra | O PDF diz que os **cards** respeitam a seleção; um select na barra de filtros sugere que só a tabela muda |
| D2 | Tipo fora do "Limpar filtros" | É a visão escolhida, como uma aba |
| D3 | O `inventory` chama a rota do `recipes` pelo `service.ts` próprio | A feature não pode importar o `service` de outra (regra de frontend §3); a chamada HTTP é o contrato |
| D4 | Ações do insumo semi-preparado escondidas, não desabilitadas | Nenhuma delas vale para insumo semi-preparado; botões mortos só confundem. O motivo aparece no aviso do nome |

## 9. Ajustes em outras specs

Notas de revisão ao concluir: **Inventory 05** (seletor de tipo e selo), **Inventory 07** (campo FC), **Inventory 08** (FC, insumo semi-preparado travado, custo teórico), **Transactions 06** (Entrada desabilitada para insumo semi-preparado).

## 10. Critérios de aceite

- [x] Visão Geral: o seletor muda cards e tabela, fica na URL e volta à página 1.
- [x] Cadastro e edição gravam o FC; o histórico mostra a mudança.
- [x] Detalhe de insumo semi-preparado: nome travado com o link, ações e embalagens fora, custo teórico no card (não para o cozinheiro).
- [x] Modal: Entrada indisponível para insumo semi-preparado.
- [x] Casos da §12, `vue-tsc`, `lint` e a suíte do frontend verdes.
- [ ] Verificação no navegador (skill `verify`) fica para a verificação final da série (roteiro §4, V2 e V4).

## 11. Ações e erros

Cobertos na §6.4.

## 12. Casos de teste

**Schemas e serviço (`schemas/schemas.test.ts`, `service` nos testes de composables)**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `readInventoryQuery({ tipo: 'semi-preparado' })`; `tipo=x` | `kind: 'semi_prepared'`; `kind: null` |
| 02 | `toListParams` com `kind` | Envia `kind=semi_prepared`; sem tipo, nada |
| 03 | Schema do item sem `kind` | Recusado |
| 04 | `recipeByItemSchema` com `cost_per_unit` `null` | Aceito |
| 05 | Formulário com FC "0,99", "100,00", "1,155" | Mensagens da §6.2 |

**Composables**

| # | Caso | Esperado |
|---|------|----------|
| 06 | `useInventoryFilters().setKind('semi_prepared')` | URL com `tipo=semi-preparado`, `pagina` removida |
| 07 | `useInventorySummary` com tipo | Chave e chamada com `kind` |
| 08 | `useRecipeByItem` de insumo bruto | Não chama a API |
| 09 | `useRecipeByItem` com `404` | `data` `null`, sem erro exibido |

**Componentes**

| # | Caso | Esperado |
|---|------|----------|
| 10 | `InventoryKindSelector` | Três opções, "Todos" marcado sem tipo |
| 11 | Tabela com um insumo semi-preparado | Selo "Semi-preparado" só nele |
| 12 | `ItemDetailsSection` de insumo semi-preparado | Nome desabilitado, dica e link "Ver ficha técnica" |
| 13 | `ItemSummaryCards` com custo teórico; para o cozinheiro | Linha "Custo teórico da ficha: R$ 13,64 / kg"; sem a linha |
| 14 | `ItemActionsMenu` de insumo semi-preparado | Sem inativar, reativar, trocar base e excluir |
| 15 | `MovementTypeCards` com `purchaseDisabled` | Cartão "Entrada" desabilitado com a dica |

**Telas**

| # | Caso | Esperado |
|---|------|----------|
| 16 | `InventoryView` com "Insumo semi-preparado" | Lista e cards pedidos com `kind=semi_prepared` |
| 17 | `AddItemView` envia o FC digitado | Corpo com `correction_factor: "1.15"` |
| 18 | `ItemDetailView` de insumo semi-preparado | Sem a seção de embalagens; texto da §3 |
| 19 | Exclusão com `ITEM_IN_USE` | Mensagem no diálogo e o botão "Inativar" |
| 20 | `MovementDrawer`: Entrada marcada e escolha de um insumo semi-preparado | Seleção vai para "Saída" |
| 21 | `describeHistoryEntry` com `correction_factor` 1.00 → 1.15 | "Fator de correção alterado de 1,00 para 1,15" |
