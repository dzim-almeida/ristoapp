# Relatório: ajustes da importação na integração da revisão das fichas

_Criado em 2026-12-30, ao fim da série da [revisão das fichas](./ACORDO-REVISAO-FICHAS.md)._

A `feat/recipes-review` foi implementada sem a `feat/recipes-import-remodel`, por ordem do usuário ([roteiro](../../specs/tech-spec/ROTEIRO-REVISAO-FICHAS.md) §1, revisão 1). Este relatório diz o que falta quando as duas se encontrarem. **A `feat/recipes-review` não entra na `develop` sem a importação com os nomes novos:** sem isso, a tela de importação falaria "ingredientes" e o resto do app, "insumos".

> **Fechado em 2026-12-30.** As duas branches se juntaram na `feat/recipes-review-and-import`; a situação de cada item está no [relatório da integração](./RELATORIO-INTEGRACAO.md). Aberto: só o item 6, que espera a Sales 24 da `feat/dashboard`. O texto abaixo fica como estava ao ser escrito.

## 1. O que falta

| # | O quê | Onde | Spec |
|---|-------|------|------|
| 1 | Nomes novos na planilha, aceitando a planilha antiga | Backend da importação | [Tech-spec 34](../../specs/tech-spec/completed/SPEC-34-IMPORT-WORKBOOK-NAMING-TECH-SPEC.md), inteira |
| 2 | Nomes novos nas telas de importação. Hoje a `ImportRecipesView.vue` diz "ingredientes" e "Bruto" | `ImportRecipesView.vue` e os componentes que a importação nova trouxer | [Tech-spec 35](../../specs/tech-spec/completed/SPEC-35-FRONT-NAMING-TECH-SPEC.md) §6.3; repetir as buscas da §9 |
| 3 | Levar o registro do histórico do `stage_recipe` para o `write_recipe`, e refazer o caso 9 com a planilha nova | `services/recipes.py` | [Tech-spec 32](../../specs/tech-spec/completed/SPEC-32-RECIPE-HISTORY-TECH-SPEC.md) §6 |
| 4 | Registrar a ação `single_dish` ao dividir um prato (caso 10). A tela já sabe mostrar: "Dividida para 1 prato" | `services/single_dish.py`, `apply_single_dish` | Tech-spec 32 |
| 5 | Medir de novo a importação de 200 fichas (limite de 15 s) | Teste da importação | Tech-spec 32 §9 |
| 6 | Textos do aviso de prato com mais de 1 porção e do rendimento antigo (caso 15) | `SingleDishNotice.vue` e `RecipeDataSection.vue` | [Tech-spec 37](../../specs/tech-spec/completed/SPEC-37-FRONT-FORM-TECH-SPEC.md) §6.7 |
| 7 | Mostrar o `SingleDishNotice` também no detalhe, com o mesmo diálogo (caso 13) | `RecipeDetailView.vue`, junto dos avisos | [Tech-spec 38](../../specs/tech-spec/completed/SPEC-38-FRONT-DETAIL-TECH-SPEC.md) §6.1 |
| 8 | Notas de revisão nas Tech-specs 28 (histórico da divisão) e 30 (textos e aviso no detalhe), que só existem na outra branch | Specs 28 e 30 | Tech-spec 32 §8, 37 §8 e 38 §8 |

## 2. Conflitos esperados

- **Formulário:** o modo `readonly` saiu do `RecipeFormView` e das seções. Quem lê usa o `RecipeDetailView`. Se a importação trouxer algo com `readonly` ou `canEdit` no formulário, o lugar é o detalhe.
- **Rotas:** `ficha-tecnica` abre o detalhe, e a edição é `ficha-tecnica-editar`. Link da importação para corrigir uma ficha deve usar a segunda.
- **Ações da ficha:** `useRecipeStatusActions` virou `useRecipeActions`.
- **Aviso depois de importar:** continua em `history.state.recipeImportNotice`. O `handNotice` (`useRecipeNavigation.ts`) faz o mesmo trabalho e pode substituí-lo.
- **Migrações:** depois do merge, `uv run alembic heads` tem de dar uma head só ([aprendizado](../_shared/learn/2026-12-10-alembic-merge-point-downgrade-ambiguous.md)).

## 3. Conferir depois da integração

V6 (um só nome em cada tela, com a importação) e V7 (planilha antiga e nova entram) do [roteiro](../../specs/tech-spec/ROTEIRO-REVISAO-FICHAS.md) §4.
