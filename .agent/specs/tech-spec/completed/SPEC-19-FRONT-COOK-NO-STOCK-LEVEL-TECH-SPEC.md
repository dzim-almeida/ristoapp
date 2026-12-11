# Tech-spec 19 — Ficha técnica sem nível de estoque para o cozinheiro (tela)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-03) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Tech-spec 18 (backend: o campo some da resposta do cozinheiro e do aparelho) |
| Bloqueia     | — (vai no mesmo PR da Tech-spec 18: sem esta spec, a ficha aberta pelo cozinheiro falha no zod) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 122 e 137; [Tech-spec 18](./SPEC-18-COOK-NO-STOCK-LEVEL-TECH-SPEC.md) §4; Figma N02 (`1650:7429`, matriz do que cada papel vê), em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md) |

> **Revisão 1 (2026-12-03) — escrita em conjunto:** o usuário pediu para escrever todas as specs pendentes de uma vez. Sem perguntas abertas: as escolhas estão em §7.

> **Revisão 2 (2026-12-03) — implementação:** sem desvios. (1) O caso 3 confere o texto "Estoque baixo" (o selo põe em maiúsculas pelo CSS, por isso a spec dizia "BAIXO"); (2) arquivos de apoio: `recipe-form.schema.test.ts` (casos 1 e 2, com o `recipeLineSchema`), `components.test.ts`, `RecipeFormView.test.ts`, `recipes-device.test.ts` e as stories `Cook` e `SubRecipeCook` sem `stock_level`.

> **Revisão 3 (2026-12-04) — verificação ponta a ponta, F15:** quem não vê custos (o cozinheiro e o aparelho) lê o subtítulo "Padronização de receitas e rendimento da cozinha.", sem falar de custo.

---

## 1. Objetivo

A ficha técnica aberta pelo cozinheiro, no app e no aparelho, deixa de mostrar o nível de estoque de cada ingrediente e o link "Ver insumo no estoque" (137). A Tech-spec 18 já tirou o campo da resposta; esta spec faz a tela aceitar a resposta sem ele.

## 2. Escopo

**Dentro do escopo**

- `stock_level` opcional na linha da ficha; o selo de nível só quando o campo vier.
- O link "Ver insumo no estoque" só para quem edita (admin e estoquista).

**Fora do escopo**

- A lista de insumos do formulário de quem edita (`itemOptionSchema`) continua com o nível: é de admin e estoquista (Tech-spec 18 §4).
- Custo e R$ da ficha: já escondidos do cozinheiro (decisão 31 do `tech-spec`).

## 3. Inventário do Figma

Não há frame de tela própria: a ficha do cozinheiro é a de hoje sem o selo de nível na composição e sem o link. A N02 registra "Fichas: sem nível de estoque (137)" para cozinheiro e aparelho.

## 4. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/recipes/schemas/recipe.schema.ts` | alterar | `recipeLineSchema.inventory_item.stock_level` passa a `stockLevelSchema.optional()` |
| `frontend/src/features/recipes/types.ts` | alterar | `CompositionLineValues.stockLevel: StockLevel \| null` |
| `frontend/src/features/recipes/schemas/recipe-form.schema.ts` | alterar | `stockLevel: line.inventory_item.stock_level ?? null` (linha 312); a linha nova pelo `itemOption` continua com o nível |
| `frontend/src/features/recipes/components/RecipeCompositionRow.vue` | alterar | Selo `data-part="stock-level"` só com `line.stockLevel` |
| `frontend/src/features/recipes/components/SemiPreparedLinkNotice.vue` | alterar | Prop `showLink: boolean`; o `RouterLink` só com ela |
| `frontend/src/features/recipes/views/RecipeFormView.vue` | alterar | `:show-link="canEdit"` |
| `frontend/src/features/recipes/views/RecipeFormView.stories.ts` | alterar | A story do cozinheiro sem `stock_level` |
| Testes do §9 | alterar | — |

Conferido no código (2026-12-03): o aparelho usa a mesma `RecipeFormView` pelo `useRecipesApi` (`device/service.ts`), com `canEdit` falso; uma mudança cobre os dois. `stockLevel` só é lido no `RecipeCompositionRow` (linhas 90 e 91).

### 4.1. Testes existentes que quebram

| Arquivo | O que fazer |
|---------|-------------|
| `features/recipes/components/components.test.ts` | Fixtures de `CompositionLineValues` continuam com o nível; caso novo sem ele (caso 3) |
| `features/recipes/schemas/recipe-form.schema.test.ts` | Caso novo do mapeamento sem o campo (caso 2) |
| `features/recipes/views/RecipeFormView.test.ts`, `recipes-device.test.ts` | As respostas do cozinheiro e do aparelho perdem `stock_level`; casos 4 a 6 |
| `features/recipes/composition.test.ts` | Nada: não lê o nível |

## 5. Contrato consumido

| Rota | Papel | O que muda |
|------|-------|------------|
| `GET /api/v1/recipes/recipes/{id}` | `cook` | `items[].inventory_item` sem `stock_level` |
| `GET /api/v1/operational/recipes/recipes/{id}` | aparelho | Igual |
| As mesmas | `admin`, `stockist` | Sem mudança |

## 6. Especificação técnica

```ts
// recipe.schema.ts: absent for cooks and the device (count decision 137, Tech-spec 18)
stock_level: stockLevelSchema.optional(),
```

```vue
<!-- RecipeCompositionRow.vue: cooks get no stock level (count decision 137) -->
<BaseBadge v-if="line.stockLevel" data-part="stock-level" :tone="LEVEL_TONES[line.stockLevel]" ...>
```

O `SemiPreparedLinkNotice` mantém o texto ("Esta sub-receita é o insumo {nome} do estoque. Saldo, mínimo e máximo são geridos lá.") e a unidade de controle para todos; só o link depende de `showLink`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `optional()`, não `nullable()` | A Tech-spec 18 tira o campo, não manda `null` |
| D2 | O link sai pelo `canEdit`, não pelo papel | É o mesmo critério da tela inteira (admin e estoquista editam); o cozinheiro não abre o Estoque depois da Inventory 34 |
| D3 | O aviso do semi-preparado fica para o cozinheiro, sem o link | Diz de onde vem a sub-receita sem mostrar quantidade |

## 8. Critérios de aceite

- [ ] A ficha abre para o cozinheiro e no aparelho com a resposta sem `stock_level`, sem erro do zod.
- [ ] A composição não mostra o selo de nível para eles; admin e estoquista continuam vendo.
- [ ] "Ver insumo no estoque" só aparece para admin e estoquista.
- [ ] Os casos da §9 passam; `npm run test`, `vue-tsc`, `lint` limpos.

## 9. Casos de teste

**`schemas/recipe-form.schema.test.ts`**
1. `recipeLineSchema` aceita a linha sem `stock_level` e com ele.
2. `toFormValues` (ou o mapeamento da linha 312) põe `stockLevel: null` sem o campo.

**`components/components.test.ts`**
3. `RecipeCompositionRow` com `stockLevel: null` não renderiza `[data-part="stock-level"]`; com `'low'`, renderiza "BAIXO".

**`views/RecipeFormView.test.ts`**
4. Cozinheiro: resposta sem `stock_level` abre a ficha, sem selo de nível e sem "Ver insumo no estoque" na sub-receita.
5. Admin: selo e link presentes.

**`views/recipes-device.test.ts`**
6. Aparelho: a ficha abre sem `stock_level` e sem o selo.
