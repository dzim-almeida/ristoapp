# Tech-spec 38 — Página de detalhe da ficha, exclusão, duplicação e histórico (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Tech-spec [31](./SPEC-31-INCOMPLETE-COST-LIST-DATA-TECH-SPEC.md), [32](./SPEC-32-RECIPE-HISTORY-TECH-SPEC.md), [33](./SPEC-33-DELETE-RECIPE-TECH-SPEC.md), [36](./SPEC-36-FRONT-LIST-TECH-SPEC.md) e [37](../SPEC-37-FRONT-FORM-TECH-SPEC.md) |
| Bloqueia     | — |
| Referência   | [Acordo da revisão](../../../docs/tech-spec/ACORDO-REVISAO-FICHAS.md) R9 a R15 |

> **Revisão 1 (2026-12-30), implementação:** (1) **Arquivos fora da lista:** `RecipeDetailCards.vue`, `RecipeDetailSteps.vue` e `RecipeDetailShelfLife.vue`; `composables/useRecipeNavigation.ts` (voltar para a lista ou para a ficha, e o aviso que passa de uma tela para a outra); `utils.ts`; `RecipeCompositionName.vue`, genérico, usado também no detalhe; `RecipeSavedDialog.vue`, `RecipeFormHeader.vue`, `RecipesTable.vue` e `RecipesView.vue`; `useRecipeCosting` e `useServingContainers` sem o parâmetro `enabled`, porque só quem escreve abre o formulário. (2) **"Custo por unidade", com "/ kg" ao lado do valor,** no lugar de "Custo por kg": o rótulo do cartão é maiúsculo, e a unidade tem uma grafia só (Tech-spec 37 §6.4). (3) **Cozinheiro e aparelho** veem o cartão "Rendimento" do preparo, que já viam no formulário; "Sem custo registrado" não aparece para eles. (4) **Voltar da edição** (cabeçalho e Cancelar) leva à ficha; na inclusão, à lista. (5) A recusa de exclusão abre um segundo diálogo, sem cor de perigo. (6) `HISTORY_STARTED_ON` está em 30/12/2026: **ajustar para a data da publicação.** (7) **Fora desta entrega:** `SingleDishNotice` no detalhe (caso 13) e a nota na Tech-spec 30, ver o [relatório de ajustes da importação](../../../docs/tech-spec/RELATORIO-AJUSTES-IMPORTACAO.md).

> **Revisão 2 (2026-12-30), [integração](../../../docs/tech-spec/RELATORIO-INTEGRACAO.md) com a importação:** (1) O aviso de prato com mais de 1 porção está no detalhe, para admin e estoquista, com o mesmo diálogo (caso 13). `SingleDishPortions.vue` junta os dois para o detalhe e o formulário. Depois da resposta, a página mostra a ficha convertida e a entrada nova do histórico, e o foco vai para o título. (2) O diálogo marca o custo de 1 prato com o ícone de "sem custo" quando falta o custo de algum insumo (R1). (3) A composição do detalhe, quando mais larga que a área, rola pelo teclado (`useScrollFocus`). (4) **Decisão do usuário:** no histórico, quem respondeu "Já são de 1 prato" vê "Corrigida para 1 prato"; "Dividida para 1 prato" aparece só quando as quantidades foram divididas.

---

## 1. Objetivo

"Ver detalhes" abrir uma página de leitura, como no Estoque e em Produções, com as ações Editar, Duplicar, Inativar e Excluir, e o histórico.

## 2. Escopo

**Dentro do escopo:** página nova, rota de edição, exclusão e menu da linha; cozinheiro e aparelho passam a ler por ela.

**Fora do escopo:** impressão da ficha, foto e "onde este preparo é usado" como lista na página.

## 3. Inventário do Figma

**Não há frame** (busca por nome em todo o arquivo, 2026-12-30), e o usuário decidiu seguir sem desenho (P3 do acordo). Referências: `ItemDetailView.vue` e `OrderDetailView.vue` para a estrutura, e a tabela "Insumos da ficha" do frame `2271:6030` ("Ficha do prato 08").

## 4. Estrutura de arquivos

Em `frontend/src/features/recipes/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `views/RecipeDetailView.vue` (teste e story) | criar | §6.1 |
| `components/RecipeDetailHeader.vue`, `RecipeDetailCosts.vue`, `RecipeDetailComposition.vue`, `RecipeHistoryList.vue` | criar | §6.1 e §6.3 |
| `components/RecipeDeleteDialog.vue` | criar | §6.2 |
| `components/RecipeActionsMenu.vue` | alterar | Ver detalhes, Editar, Duplicar, Inativar ou Reativar, Excluir |
| `composables/useRecipeStatusActions.ts` → `useRecipeActions.ts` | renomear e alterar | Exclusão; usado pela lista e pelo detalhe |
| `composables/useRecipeHistory.ts`, `schemas/recipe-history.schema.ts`, `history.ts` | criar | Leitura e textos do histórico |
| `service.ts`, `types.ts`, `constants.ts` | alterar | `deleteRecipe`, `getHistory`, chave `history` |
| `route.ts` | alterar | §5 |
| `views/RecipeFormView.vue` e as seções do formulário | alterar | Sai o modo `readonly` (§6.4) |
| `views/recipes-device.test.ts`, `route.test.ts`, `RecipeFormView.test.ts`, `components.test.ts` | alterar | §10 |
| `README.md` | alterar | Arquivos novos |

## 5. Rota e navegação

| Rota | Nome | Quem | Tela |
|------|------|------|------|
| `/fichas-tecnicas/:recipeId` | `ficha-tecnica` (igual) | todos | Detalhe |
| `/fichas-tecnicas/:recipeId/editar` | `ficha-tecnica-editar` (nova) | admin e estoquista | Formulário |
| `/dispositivo/fichas/:recipeId` | `dispositivo-ficha` (igual) | aparelho | Detalhe |

O nome `ficha-tecnica` não muda porque Estoque e Produções apontam para ele. Depois de salvar uma edição, a tela volta ao detalhe com "Alterações salvas."; o diálogo de ficha nova ganha "Ver ficha" no lugar de voltar à lista. `ficha-tecnica-editar` é irmã da outra, e o breadcrumb mostra "Fichas Técnicas › Editar ficha".

**Contrato consumido:** `GET /recipes/recipes/{id}`, `/usages`, `/history`; `PATCH /status`; `DELETE`.

## 6. Especificação técnica

### 6.1. Página

Coluna única, `max-w-5xl`, nesta ordem:

1. **Cabeçalho:** "Voltar para Fichas Técnicas"; nome; selos Ativa ou Inativa, tipo e saúde (ou "Custo incompleto"); "REC-018 · Massas". À direita, "Editar" e o menu com Duplicar, Inativar ou Reativar e Excluir (só admin).
2. **Avisos:** ficha inativa, com "Reativar"; prato com mais de 1 porção (`SingleDishNotice`, com o mesmo diálogo); custo incompleto.
3. **Cards** (quem vê valores). Prato: Custo do prato (CMV), Preço de venda, CMV %, Margem de lucro. Preparo: Custo total, Rendimento, Custo por kg, Custo por porção.
4. **Composição:** `BaseTable` só leitura, com insumo (link na mesma aba), bruta, líquida, FC, unidade e custo, e a linha de total. Em celular, cartões.
5. **Modo de preparo:** tempo e passos numerados.
6. **Validade** (preparo): modo, temperatura, prazo; o primeiro marcado "Padrão". Mais "Ver insumo no Estoque".
7. **Custos e preço** (quem vê valores): parcelas e total, preço sugerido e, no prato, a `MarginBar`.
8. **Descrição e recipiente**, se houver.
9. **Histórico** (admin e estoquista).

Seção vazia não aparece, fora "Modo de preparo", que diz "Nenhum passo cadastrado." Carregando, não encontrada e falha: como no `ItemDetailView`. O texto de não encontrada continua "Ela pode ter sido excluída ou não pertencer a este restaurante.", que passa a ser verdade.

**Cozinheiro e aparelho:** sem ações, valores, saúde, histórico nem link para o Estoque; o link de um preparo da composição abre o detalhe dele na própria área.

### 6.2. Excluir

Diálogo "Excluir {nome}?", botão `danger`:

- Prato: "A ficha é apagada e não há como desfazer. O histórico de quem excluiu fica guardado."
- Preparo: o mesmo, mais "O insumo {nome} e o saldo inicial dele saem do Estoque."

| Código | Tela |
|--------|------|
| `204` | Volta à lista: "Ficha excluída." Invalida `['recipes']` e `['inventory']` |
| `RECIPE_USED_IN_COMPOSITION`, `RECIPE_IN_USE`, `RECIPE_ITEM_IN_USE` | O diálogo vira "Não dá para excluir", com a mensagem da API e o botão "Inativar" (abre a confirmação de inativar). Ficha já inativa: só "Fechar" |
| `RECIPE_NOT_FOUND` | Fecha, volta à lista com o aviso de ficha que não existe mais |
| Outros | Mensagem no diálogo; pode tentar de novo |

### 6.3. Histórico

Formato do `ItemHistoryList`, 10 por página: data, pessoa, título e detalhes.

- Títulos: "Ficha cadastrada", "Ficha alterada", "Ficha inativada", "Ficha reativada", "Dividida para 1 prato", "Unidade de um insumo trocada".
- Detalhes: "Preço de venda: R$ 42,00 → R$ 46,00"; "Incluiu Parmesão (25 g)"; "Tirou Salsa (5 g)"; "Mussarela: 100 g → 120 g" (com a líquida, se mudou); "Modo de preparo alterado"; "Validade: Refrigerado 72 h → Refrigerado 48 h".
- Campo desconhecido é ignorado. Vazio: "Nenhuma alteração registrada ainda. O histórico começou em {data da publicação}." A data é uma constante preenchida na entrega.

### 6.4. Formulário só de edição

`readonly` sai de `RecipeFormView`, `RecipeDataSection`, `SubRecipeDataFields`, `RecipeCompositionSection` e `Row`, `RecipeStepsSection`, `PrepTimeInput` e `RecipeShelfLifeSection`. O que ele mostrava passa ao detalhe. A guarda da rota já impede cozinheiro e aparelho.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O detalhe herda o nome de rota; a edição ganha outro | Nenhum link de outro módulo quebra, e quem vem do Estoque quer ler |
| D2 | Excluir oferece Inativar no próprio diálogo | A pessoa resolve sem procurar |
| D3 | Excluir aparece sempre para o admin, sem esconder | A tela não sabe se a ficha foi usada; o motivo explica |
| D4 | Um componente de leitura para todos | Cozinheiro e aparelho hoje veem um formulário travado |

## 8. Ajustes em outras specs

Notas de revisão nas [Tech-spec 07](./SPEC-07-FRONT-FINAL-DISH-FORM-TECH-SPEC.md) (§5 e leitura do cozinheiro), [16](./SPEC-16-FRONT-DEVICE-READ-TECH-SPEC.md) e [19](./SPEC-19-FRONT-COOK-NO-STOCK-LEVEL-TECH-SPEC.md), e na Tech-spec 30 (o aviso também no detalhe).

## 9. Critérios de aceite

- [x] Links do Estoque, de Produções e do aparelho abrem o detalhe sem mudança neles.
- [x] O cozinheiro e o aparelho veem tudo o que viam, sem R$ e sem campo de formulário.
- [x] Estoquista não vê "Excluir".
- [x] Depois de excluir um preparo, ele some também da lista do Estoque sem recarregar a página.
- [x] `/fichas-tecnicas/:id/editar` como cozinheiro mostra "acesso negado".
- [x] Vitest, `vue-tsc` e lint limpos; navegador pela skill `verify` em 390 e 1280 px e no aparelho.

## 10. Casos de teste

1. Prato como admin: cabeçalho, quatro cards, composição com total, margem e histórico.
2. Preparo: cards de rendimento e custo, validade com "Padrão", link do insumo.
3. Custo incompleto: aviso, selo e "—".
4. Cozinheiro: sem ações, valores, saúde, histórico e link do Estoque.
5. Aparelho: leitura pelo serviço do aparelho; o preparo da composição abre na área dele.
6. Editar e salvar: volta ao detalhe com o aviso e os dados novos.
7. Menu: Duplicar leva a `?copiar=`; Inativar preparo usado lista as fichas; Reativar.
8. Excluir com sucesso: volta à lista, aviso, as duas famílias de consultas invalidadas.
9. Cada `409`: mensagem e "Inativar", que abre a confirmação; ficha inativa sem o botão.
10. Excluir ficha que já não existe: volta à lista com o aviso.
11. Estoquista: menu sem Excluir.
12. Histórico: um caso por tipo de detalhe da §6.3, paginação, vazio, erro com nova tentativa e chave desconhecida.
13. (Na integração) Prato de 4 porções: aviso no detalhe; depois de dividir, a página atualiza.
14. Rotas: nome `ficha-tecnica` no detalhe, papéis da edição, `nova` e `importar` antes de `:recipeId`.
15. Não encontrada, carregando e falha com "Tentar novamente".
