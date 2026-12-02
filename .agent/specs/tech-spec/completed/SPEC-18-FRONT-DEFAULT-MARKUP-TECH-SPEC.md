# Tech-spec 18 — Markup padrão do restaurante no formulário da ficha

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Tech-spec 17 (`GET /api/v1/recipes/recipes/defaults`), Tech-spec 07 (formulário do Prato Final) |
| Bloqueia     | — |
| Referência   | [acordo do `settings`](../../../docs/settings/ACORDO.md) decisões 26 e 28 |

> **Aprovação (2026-12-01):** escrita e aprovada na série de Configurações com as recomendações do agente (instrução do usuário: parar só em decisão importante).

> **Revisão 1 (2026-12-02, implementação):** contrato conferido no código mergeado da Tech-spec 17.
> - **Validador.** O "texto decimal" é o `decimalTextSchema` do `common.schema.ts`.
> - **Leitura sem nova tentativa** (`retry: false`): o valor é só uma sugestão (D1).
> - **Cadastro.** O `watch` usa `immediate`, para o padrão que já está em cache numa segunda ficha. "Cadastrar outra" também abre com o markup do restaurante.
> - **Placeholder.** O `FinalDishFinancials` ganha a prop `markupPlaceholder`, que mostra o markup do restaurante no campo vazio (§6). O valor padrão continua "2,80".
> - **Fora da lista:** `types.ts` (`RecipeDefaults`), `components/FinalDishFinancials.vue` (placeholder da §6) e o `beforeEach` do teste da view, que responde "2.80" para os casos antigos.

---

## 1. Objetivo

Uma ficha nova passa a abrir com o markup padrão do restaurante (Parâmetros Operacionais), em vez do `'2.80'` fixo do frontend. Fichas existentes não mudam (decisão 28).

## 2. Escopo

**Dentro do escopo**
- Serviço, chave de cache e composable para ler `GET /recipes/recipes/defaults`.
- `recipeFormDefaults` recebe o markup como parâmetro.
- `RecipeFormView` aplica o markup do restaurante numa ficha nova enquanto o formulário não foi alterado.

**Fora do escopo**
- Edição de ficha existente: segue com o markup gravado.
- Telas de Parâmetros (Settings 05).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/recipes/schemas/recipe.schema.ts` | alterar | `recipeDefaultsSchema` (`default_markup`: texto decimal) |
| `frontend/src/features/recipes/constants.ts` | alterar | `recipeKeys.defaults` |
| `frontend/src/features/recipes/service.ts` | alterar | `recipesService.getDefaults()` |
| `frontend/src/features/recipes/composables/useRecipeDefaults.ts` | criar | `useQuery` com a chave `recipeKeys.defaults` |
| `frontend/src/features/recipes/schemas/recipe-form.schema.ts` | alterar | `recipeFormDefaults(recipeType, markup = DEFAULT_MARKUP)`; `DEFAULT_MARKUP` vira o valor de reserva |
| `frontend/src/features/recipes/views/RecipeFormView.vue` | alterar | Aplica o markup do restaurante na criação (§6) |
| `frontend/src/features/recipes/README.md` | alterar | Linha de `useRecipeDefaults.ts` |
| `frontend/src/features/recipes/composables/useRecipeDefaults.test.ts` | criar | Casos 1–2 |
| `frontend/src/features/recipes/views/RecipeFormView.test.ts` (existente ou novo) | alterar | Casos 3–6 |

## 4. Contrato consumido

`GET /api/v1/recipes/recipes/defaults` → `{ "default_markup": "3.10" }` (admin e estoquista). O cozinheiro não cria fichas e não chega à tela de criação (Tech-spec 05).

## 5. Schemas

```ts
export const recipeDefaultsSchema = z.object({ default_markup: decimalText })
```

O validador de texto decimal é o mesmo já usado pelos schemas de resposta do `recipes` (`schemas/common.schema.ts`).

## 6. Especificação técnica

- A criação (sem `recipe_id` na rota) chama `useRecipeDefaults()`.
- Quando a resposta chega e o formulário **ainda está igual ao inicial** (`dirty` falso), o markup recebe o valor do restaurante no formulário (`form.setFieldValue('markup', …)`) e no `baseline`. O formulário continua "não alterado", e o aviso de saída sem salvar não aparece por causa disso.
- Se a pessoa já mexeu no formulário antes da resposta, nada é sobrescrito.
- Com erro na leitura ou enquanto ela carrega, vale o `DEFAULT_MARKUP` (`'2.80'`). A tela não bloqueia nem mostra erro por causa disso: o valor é só uma sugestão.
- O `placeholder` "2,80" do campo em `FinalDishFinancials.vue` passa a mostrar o markup do restaurante formatado.
- `toFinalDishBody` continua usando o `DEFAULT_MARKUP` como reserva para `markup` nulo.

## 7. Decisões desta spec

- **D1. Não bloquear a criação esperando o padrão.** Ele é uma sugestão. A tela abre na hora com o valor de reserva e troca em silêncio se o formulário ainda estiver intacto.
- **D2. Nunca sobrescrever o que foi digitado.**

## 8. Ajustes em outras specs

- **Tech-spec 07 (concluída):** nota de revisão. O markup inicial vem do restaurante.

## 9. Critérios de aceite

- [x] Ficha nova abre com o markup do restaurante quando a leitura responde antes de qualquer digitação.
- [x] Digitação antes da resposta não é sobrescrita.
- [x] Erro na leitura mantém `'2.80'`, sem alerta na tela.
- [x] Edição de ficha existente não chama a rota de padrões.
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passando.

## 10. Casos de teste

**`useRecipeDefaults.test.ts`**
1. Lê e valida `default_markup` da resposta.
2. Resposta fora do formato: erro da query (o zod recusa).

**`RecipeFormView.test.ts`**
3. Criação: com a resposta `"3.10"`, o campo markup mostra 3,10, e o formulário continua sem alteração (salvar não é pedido ao sair).
4. Criação: o usuário digita o nome antes da resposta; a resposta não muda o markup.
5. Criação: a leitura falha; o markup fica 2,80 e nenhum alerta aparece.
6. Edição de ficha existente: não chama `/recipes/recipes/defaults`, e o markup é o da ficha.
