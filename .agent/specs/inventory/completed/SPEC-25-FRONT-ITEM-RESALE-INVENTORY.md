# Inventory 25 — Item de revenda no cadastro, no detalhe e na lista (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Inventory 24 |
| Bloqueia     | Sales 12 e Sales 13 em ambiente real (o pareamento e a busca oferecem só o que foi marcado ou marcam na hora) |
| Referência   | [Acordo do `sales`](../../../docs/sales/ACORDO.md) decisão 28; [roteiro](../../sales/ROTEIRO-IMPLEMENTACAO.md) §3.5; Figma "Estoque - Visão Geral com aviso" (`663:2`, só como base visual da lista, sem elemento de revenda) |

> **Revisão (2026-12-12) — Inventory 49:** a categoria obrigatória do insumo foi substituída por grupo obrigatório e categoria opcional; o cadastro e a edição do item de revenda seguem a Inventory 49. Ver [Inventory 49](./SPEC-49-FRONT-ITEM-GROUP-FIELDS-INVENTORY.md).

> **Revisão 1 (2026-11-19) — implementação:** (1) **D4 decidido pelo usuário (2026-11-19):** implementar com os componentes desta spec, sem frame novo, e aprovar pelas capturas da tela pronta no fim da série; o critério "desenho aprovado" fica pendente dessa aprovação. (2) A faixa de filtros da Visão Geral passa a quebrar linha no `xl` (saiu o `xl:flex-nowrap`): com o quinto controle, "Todos os status" ficava cortado e o contador sumia. É o mesmo comportamento de Movimentações e difere do frame `663:2` (uma linha); vai junto na aprovação das capturas. (3) O schema da lista se chama `itemListSchema` (não `itemListEntrySchema`); o mapa `is_resale → isResale` mora em `composables/useCreateItem.ts` (`TOP_LEVEL`), não no `constants.ts`; `isResale` entra em `ITEM_FORM_FIELD_ORDER`. (4) `toListParams` passa a aceitar booleano (`is_resale: true|false`). `hasActiveFilters` conta o filtro de revenda e "Limpar filtros" o zera. (5) `ItemDetailsSection` ganhou a prop `resaleAllowed` (o detalhe passa `!isSemiPrepared`); o cozinheiro vê a caixa desabilitada. (6) `AddItemView.vue` não precisou mudar (padrão e envio vêm de `itemFormDefaults` e `toCreateItemPayload`). (7) Fora da lista: nenhum arquivo de produção; testes que contavam os selects da faixa (`components.test.ts`) e o `InventoryFilters` de `useInventoryFilters.test.ts` ganharam o campo novo; story `InventoryView` com "Água mineral 500 ml" de revenda. (8) axe sem violações em 8 stories do estoque. (9) Revisão `code-review`: aprovado com ressalvas (ajuda sem `aria-describedby` no `BaseCheckbox`; `correction_factor` fora do mapa de erros, pré-existente).

> **Revisão 2 (2026-11-20) — sugestões da revisão aplicadas:** a ajuda do "Item de revenda" usa a prop `hint` do `BaseCheckbox` e passa a ser lida com a caixa pelos leitores de tela.

---

## 1. Objetivo

Deixar o admin e o estoquista marcarem, verem e filtrarem os **itens de revenda** (Inventory 24):

1. campo "Item de revenda" no cadastro (`/estoque/novo`) e na edição do detalhe do insumo, só para insumo bruto;
2. selo "Revenda" na lista e no detalhe;
3. filtro de revenda na Visão Geral;
4. texto do histórico para a mudança do campo (hoje um campo novo aparece como "is_resale alterado", `history.ts:100-102`).

## 2. Escopo

**Dentro do escopo**
- `features/inventory`: schemas, tipos, formulário, lista, filtro, histórico, fixtures e stories.

**Fora do escopo**
- Pareamento e registro manual do `sales` (Sales 12 e 13).
- Aviso de saldo desatualizado: Inventory 26.
- `features/recipes` e `features/operational`: não mudam (o `ItemListOut` novo traz o campo, mas o `recipes` tem o próprio schema não estrito).

## 3. Inventário do Figma

**Não há frame do cadastro nem do detalhe com o campo de revenda**: os frames aprovados do `sales` não o desenham (o `663:2`, lido em 2026-11-18, mostra a lista sem selo nem filtro de revenda; seus textos: "Visão Geral de Estoque", "Novo Insumo", "Todos / Insumo bruto / Insumo semi-preparado", "Buscar por nome ou SKU...", "Todas as categorias", "Todos os níveis", "Todos os status"). **Divergência registrada:** esta spec define o campo e o filtro reaproveitando os componentes existentes (`BaseCheckbox`, `BaseSelect`, `BaseBadge`); o desenho dos três elementos deve ser **validado pelo usuário no Figma antes da implementação** (skill `design`, §1).

| Elemento | Onde | Texto exato |
|----------|------|-------------|
| Campo (caixa de seleção) | Seção de dados do insumo, depois do Fator de correção; **oculto** para semi-preparado | Rótulo "Item de revenda"; ajuda "Vendido como vem (bebida, sobremesa pronta), sem ficha técnica. Aparece no pareamento e no registro manual de vendas." |
| Selo | Linha da lista, ao lado do nome, e título do detalhe | "Revenda" (`BaseBadge` tom `info`, tamanho `sm`) |
| Filtro | Faixa de filtros, depois de "Todos os níveis"; oculto na visão "Insumo semi-preparado" | `BaseSelect` com `label="Filtrar por revenda"`; opções "Revenda e demais" (padrão), "Só revenda", "Sem revenda" |
| Histórico | Detalhe do insumo | "Item de revenda: Não → Sim" e "Item de revenda: Sim → Não" |

## 4. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/inventory/schemas/item.schema.ts` | alterar | `is_resale` em `itemSchema` e `itemListEntrySchema` (§7) |
| `frontend/src/features/inventory/schemas/item-form.schema.ts` | alterar | `isResale` nos valores, no padrão e no payload de criação |
| `frontend/src/features/inventory/schemas/item-edit.schema.ts` | alterar | `isResale` nos valores e no payload de edição |
| `frontend/src/features/inventory/schemas/filters.schema.ts` | alterar | `revenda` na URL |
| `frontend/src/features/inventory/types.ts` | alterar | `is_resale`, `isResale`, `ResaleFilter`, filtro e payloads |
| `frontend/src/features/inventory/service.ts` | alterar | `is_resale` nos parâmetros da lista |
| `frontend/src/features/inventory/constants.ts` | alterar | `RESALE_OPTIONS` e o texto da ajuda |
| `frontend/src/features/inventory/history.ts` | alterar | Texto do campo (§9.4) |
| `frontend/src/features/inventory/composables/useInventoryFilters.ts` | alterar | `setResale`; `setKind` limpa o filtro |
| `frontend/src/features/inventory/components/ItemDetailsSection.vue` | alterar | Caixa "Item de revenda" |
| `frontend/src/features/inventory/components/InventoryFilters.vue` | alterar | Filtro de revenda |
| `frontend/src/features/inventory/components/InventoryItemsTable.vue` | alterar | Selo "Revenda" |
| `frontend/src/features/inventory/views/InventoryView.vue` | alterar | Liga o filtro |
| `frontend/src/features/inventory/views/ItemDetailView.vue` | alterar | Selo no título |
| `frontend/src/features/inventory/views/AddItemView.vue` | alterar | Valor padrão e envio |
| `frontend/src/features/inventory/views/InventoryView.stories.ts` | alterar | Item de revenda na lista |
| `frontend/src/features/inventory/components/ItemLotsSection.test.ts` | alterar | Fixture do item ganha `is_resale: false` (§12) |
| `frontend/src/features/inventory/components/ItemReservations.test.ts` | alterar | Idem |
| `frontend/src/features/inventory/components/components.test.ts` | alterar | Idem; casos 07 e 08 |
| `frontend/src/features/inventory/composables/useItemStatusActions.test.ts` | alterar | Idem |
| `frontend/src/features/inventory/schemas/item.schema.test.ts` | alterar | Idem; caso 01 |
| `frontend/src/features/inventory/schemas/item-form.schema.test.ts` | alterar | Idem; caso 02 |
| `frontend/src/features/inventory/schemas/item-edit.schema.test.ts` | alterar | Idem; caso 03 |
| `frontend/src/features/inventory/schemas/schemas.test.ts` | alterar | Idem; caso 04 (filtros) |
| `frontend/src/features/inventory/history.test.ts` | alterar | Caso 05 |
| `frontend/src/features/inventory/composables/useInventoryFilters.test.ts` | alterar | Caso 06 |
| `frontend/src/features/inventory/views/AddItemView.test.ts` | alterar | Fixture e caso 09 |
| `frontend/src/features/inventory/views/InventoryView.test.ts` | alterar | Fixture e caso 10 |
| `frontend/src/features/inventory/views/ItemDetailView.test.ts` | alterar | Fixture e casos 11 e 12 |
| `frontend/src/features/inventory/views/BaseUnitChangeView.test.ts` | alterar | Fixture do item |
| `frontend/src/features/inventory/views/BaseUnitChangeView.stories.ts` | alterar | Fixture do item |
| `frontend/src/features/inventory/views/ItemDetailView.stories.ts` | alterar | Fixture do item |

Conferido no código (2026-11-18): o texto de campo desconhecido do histórico é `${field} alterado` (`history.ts:100-102`) e a ordem das linhas está em `FIELD_ORDER` (`history.ts:34-47`); `itemEditValues`/`toUpdateItemPayload` só mandam o que mudou (`item-edit.schema.ts:28-52`); o fator de correção é o último campo da seção de dados (`ItemDetailsSection.vue:222-248`); `setKind` zera `categoryId` e a página (`useInventoryFilters.ts:61`); a lista aceita o parâmetro `kind` (`service.ts:58`). Os arquivos de teste da lista são os que contêm `correction_factor` (os itens montados à mão). `features/recipes` tem schema próprio e não é afetado.

## 5. Rota e navegação

Nenhuma rota nova. A URL da Visão Geral ganha `?revenda=sim|nao` (ausente = "Revenda e demais").

## 6. Contrato consumido

`GET /inventory/items` (filtro `is_resale`), `GET/POST/PATCH /inventory/items` (campo `is_resale`), `GET /inventory/items/{id}/history`.

| Código | Mensagem na tela |
|--------|------------------|
| `RESALE_NOT_ALLOWED` (422, campo `is_resale`) | "Só insumos brutos podem ser itens de revenda." (embaixo da caixa) |

## 7. Schemas e tipos

```ts
// item.schema.ts: itemSchema and itemListEntrySchema
is_resale: z.boolean(),
```

`ItemFormValues.isResale: boolean` (padrão `false` em `itemFormDefaults`); `CreateItemPayload.is_resale: boolean` (sempre enviado); `UpdateItemPayload.is_resale?: boolean` (só se mudou, e nunca para `semi_prepared`); `ResaleFilter = 'sim' | 'nao'`; `InventoryFilters.resale: ResaleFilter | null`.

## 8. Dados

`toListParams`: `if (filters.resale) params.is_resale = filters.resale === 'sim'`. `itemEditValues`: `isResale: item.is_resale`. `toUpdateItemPayload`: `if (values.isResale !== item.is_resale && item.kind !== 'semi_prepared') payload.is_resale = values.isResale`. `readInventoryQuery`/`toInventoryQuery`: `revenda` aceita `sim` e `nao`; qualquer outro valor cai em `null`. Chave de cache da lista inclui o filtro (já inclui `filters` inteiro).

## 9. Componentes

1. **`ItemDetailsSection.vue`:** `<form.Field name="isResale">` com a `BaseCheckbox`, `v-if` o insumo não for semi-preparado (no cadastro, sempre mostrado: todo item criado é bruto). `data-field="isResale"`, a ajuda em `data-part="resale-hint"`. O erro `RESALE_NOT_ALLOWED` vai para o campo.
2. **`InventoryItemsTable.vue`:** `<BaseBadge v-if="row.is_resale" tone="info" size="sm">Revenda</BaseBadge>` ao lado do nome.
3. **`InventoryFilters.vue`:** props `resale: ResaleFilter | null` e emite `update:resale`; `v-if="kind !== 'semi_prepared'"`.
4. **`history.ts`:** `case 'is_resale': return \`Item de revenda: ${yesNo(change.from)} → ${yesNo(change.to)}\``, com `yesNo = (v) => (v === true ? 'Sim' : v === false ? 'Não' : '—')`; `'is_resale'` entra no `FIELD_ORDER` depois de `'correction_factor'`.
5. **`ItemDetailView.vue`:** o mesmo selo ao lado do nome do insumo.

## 10. Ações e erros

Salvar o cadastro e a edição seguem os fluxos de hoje (`useCreateItem`, `useUpdateItem`). `RESALE_NOT_ALLOWED` mapeia para o campo `isResale` (o mapa de campos do formulário ganha `is_resale → isResale`, `constants.ts`). Estoquista edita; cozinheiro não abre o formulário (já é assim).

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Caixa oculta para semi-preparado | O backend recusa (`CHECK`); esconder evita o erro |
| D2 | Filtro de três opções (`null`, `sim`, `nao`) | O `sales` precisa achar só as de revenda; "sem revenda" fecha o par sem custo |
| D3 | Selo "Revenda" com o tom `info` | É o tom livre que não colide com os níveis de estoque (verde/amarelo/vermelho) |
| D4 | Desenho a validar no Figma antes de implementar | Os frames aprovados não mostram o campo (§3) |

## 12. Ajustes em outras specs e regras

- **Testes existentes que quebram** (o schema passa a exigir `is_resale`): os itens montados à mão nos arquivos `components.test.ts`, `ItemLotsSection.test.ts`, `ItemReservations.test.ts`, `useItemStatusActions.test.ts`, `item.schema.test.ts`, `item-form.schema.test.ts`, `item-edit.schema.test.ts`, `schemas.test.ts`, `AddItemView.test.ts`, `InventoryView.test.ts`, `ItemDetailView.test.ts`, `BaseUnitChangeView.test.ts` e as três stories ganham `is_resale: false` (e `isResale: false` nos valores de formulário). `history.test.ts` não quebra.
- **Inventory 08 e 13:** "Revisão N — campo `is_resale` (Inventory 25)."
- `frontend/src/features/inventory/README.md`: sem linha nova (nenhum arquivo de primeiro nível).

## 13. Critérios de aceite

- [ ] O admin e o estoquista marcam e desmarcam o item de revenda no cadastro e no detalhe; o campo some para semi-preparado.
- [ ] A lista mostra o selo "Revenda" e filtra por revenda; a URL guarda `?revenda=`.
- [ ] O histórico mostra "Item de revenda: Não → Sim".
- [ ] `vue-tsc`, lint e `npm run test` inteiros verdes; `axe` sem violações nas stories.
- [ ] Desenho dos três elementos aprovado pelo usuário (D4), registrado em `docs/sales/figma/LINKS.md`.

## 14. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `item.schema.test.ts` | Resposta sem `is_resale` | Rejeitada; com `true` ou `false`, aceita |
| 02 | `item-form.schema.test.ts` | `toCreateItemPayload` com `isResale` true | `is_resale: true` no corpo; padrão `false` |
| 03 | `item-edit.schema.test.ts` | Mudar a caixa; item semi-preparado | `{ is_resale: true }`; nunca enviado para semi-preparado; sem mudança → `{}` |
| 04 | `schemas.test.ts` | `readInventoryQuery({ revenda: 'sim' })`, `'nao'`, `'x'` | `'sim'`, `'nao'`, `null`; ida e volta da URL |
| 05 | `history.test.ts` | `changes: { is_resale: { from: false, to: true } }` e o inverso | "Item de revenda: Não → Sim" e "Sim → Não" |
| 06 | `useInventoryFilters.test.ts` | `setResale('sim')`; depois `setKind('semi_prepared')` | Filtro e página 1; o filtro é limpo ao trocar para semi-preparado |
| 07 | `components.test.ts` | `InventoryItemsTable` com um item de revenda | Selo "Revenda" só nele |
| 08 | `components.test.ts` | `ItemDetailsSection` de insumo bruto e de semi-preparado | Caixa com a ajuda no bruto; ausente no semi-preparado; o erro `RESALE_NOT_ALLOWED` aparece no campo |
| 09 | `AddItemView.test.ts` | Cadastrar marcando a caixa | `POST` com `is_resale: true` |
| 10 | `InventoryView.test.ts` | Escolher "Só revenda" | Chamada com `is_resale=true`; URL com `revenda=sim`; filtro oculto na visão semi-preparado |
| 11 | `ItemDetailView.test.ts` | Detalhe de item de revenda | Selo "Revenda" no título |
| 12 | `ItemDetailView.test.ts` | Salvar a edição marcando a caixa | `PATCH` só com `is_resale: true`; erro `RESALE_NOT_ALLOWED` mostrado no campo |
