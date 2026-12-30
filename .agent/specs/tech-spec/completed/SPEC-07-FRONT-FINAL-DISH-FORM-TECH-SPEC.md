# Tech-spec 07 — Cadastro e edição da ficha: estrutura comum e Prato Final

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-23) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Tech-spec 03, Tech-spec 06 |
| Bloqueia     | Tech-spec 08 |
| Referência   | [Acordo](../../../docs/tech-spec/ACORDO.md) decisões 6, 11, 12, 15, 17 a 24, 28, 31, 39, 40 e 41; Tech-spec 03 D1 (prévia); Figma `Cadastro de Ficha Técnica - Com Dados Financeiros (Light)` (`398-493`, frame atual com o tempo de preparo `431:48`) |

> **Revisão 1 (2026-10-23), conferência com o Figma (frame `398-493`, 1280 px):** (1) A linha da composição da API traz `sub_recipe_id`, não o código: o detalhe mostra "Sub-receita" sem o "REC-007" (caso 12). (2) `useCreateRecipe` e `useUpdateRecipe` viraram `useSaveRecipe` (`create`, `update`, `reactivate`); `useRecipeForm` segue o `useItemForm` do estoque. (3) O `BaseCombobox` não tem opção desabilitada: o insumo já na composição aparece com "Já está na composição", e escolhê-lo mostra "Este insumo já está na composição. Ajuste a quantidade da linha existente." sem incluir a linha. (4) Linhas de ficha salva começam com a líquida como "digitada por último" (exata, 3 casas; o FC volta com 4 e a tela mostra 2), para editar outra linha não arredondar as quantidades; o eco do `BaseDecimalInput` ao montar não conta como edição. (5) Quantidades e rendimento com 3 casas fixas ("0,120"), FC com 2 ("1,00"), com vírgula (decisão 28). (6) Seções em cartões separados; "Dados da Ficha" na largura toda (sem foto, decisão 23). (7) Campos dos cartões financeiros na altura padrão do `BaseDecimalInput` (o Figma desenha 28 px); preço com "R$" à direita; dica do preço ao lado do rótulo (`BaseField`). (8) Cartão do custo consolidado no fundo do app com borda mais forte (o cinza `#F1F3F5` do Figma deixa o valor vermelho e a legenda abaixo de AA); lucro positivo e "Ótimo" em `text-success-text`. (9) Aviso de ficha inativa no tom neutro (o `BaseAlert` não tem âmbar). (10) Mensagens acrescentadas: "Escolha a unidade do rendimento.", "Informe a quantidade líquida.", "Informe o fator de correção.", "O nome pode ter no máximo 120 caracteres.", "A descrição pode ter no máximo 1000 caracteres." e "O tipo de embalagem pode ter no máximo 80 caracteres.". (11) Stories `Recipes/RecipeFormView` (inclusão, edição, ficha inativa, cozinheiro) sem violações do axe. Fora da lista: `components/FinancialCard.vue`, `components/RecipeCategoryField.vue` (cópia do `CategoryField` do estoque), `composables/useRecipeForm.ts`, `UNIT_LABELS` em `constants.ts`, testes de rota, composables, componentes e view.

> **Revisão 2 (2026-10-26), teste manual:** (1) Cartões de tipo com `tone="brand"` e `emphasis="strong"` (fundo claro da marca, borda `primary`). (2) O nome ocupa a largura toda da seção. (3) O selo do nível de estoque na composição usa os tons do estoque (Esgotado `danger-solid`, Crítico `danger`, Baixo `amber`, Ideal `success`, Alto `info`), em pílula com ponto. (4) A barra de margem mostra a composição do preço no cardápio: CMV, outros custos e lucro, cada um com % e R$, somando 100% (outros custos = 100% − CMV − margem); com custos acima do preço, a barra fica toda em custos e o lucro vazio. A seção se chama "Composição do Preço no Cardápio" (`<section>` com `<h3>`), preço à direita do título; a barra é uma imagem com o rótulo "CMV x%, Outros custos y%, Lucro z%". A margem vira a linha "Margem de lucro real 64,4% (Ótimo)" abaixo da legenda, e as faixas viram texto ("Crítico < 20% · Regular 20% a 40% · Meta > 40%"). Sem preço: "Informe o preço no cardápio para ver a composição do preço e a margem." (5) O rótulo do preço é só "Preço no cardápio" (sem "(salão / delivery)" e sem dica). (6) Abaixo das porções: "Cada porção: 0,25 L" (rendimento ÷ porções, até 3 casas, na unidade do rendimento). (7) Mão de obra, gastos adicionais e outras taxas no padrão de dinheiro (`BaseDecimalInput` com "R$" à direita, 2 casas, "0,00"), sem "(R$)" no rótulo. (8) "(opcional)" nos rótulos que aceitam vazio: "Tipo de embalagem", "Descrição do item", "Modo de Preparo", "Tempo de preparo", "Mão de obra", "Gastos adicionais" e "Outras taxas".

> **Revisão 3 (2026-12-03) — [Tech-spec 19](./SPEC-19-FRONT-COOK-NO-STOCK-LEVEL-TECH-SPEC.md):** o selo de nível de estoque da linha só aparece quando a resposta traz `stock_level`: o cozinheiro e o aparelho não o recebem (decisão 137 da contagem).

> **Revisão 4 (2026-12-12) — [Tech-spec 21](./SPEC-21-FRONT-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md):** o campo "Categoria" lista só as categorias ativas do grupo do tipo (Pratos para o prato). Trocar o tipo limpa a categoria que não pertence ao novo grupo, com aviso; a categoria atual inativa ou fora do grupo continua como opção ("(inativa)" / "(fora do grupo)"). "Nova categoria" cria no grupo do tipo. A rota `nova` aceita `?tipo=`.

> **Revisão 5 (2026-12-30), [Tech-spec 37](../SPEC-37-FRONT-FORM-TECH-SPEC.md):** "Outros valores" de uma ficha antiga volta a aparecer, para a soma fechar; com um insumo sem custo, um alerta diz qual e os resultados mostram "—"; o CMV aparece ao lado da margem, com uma frase quando os dois discordam; sair com alterações pergunta em qualquer caminho; `?copiar={id}` abre a cópia de uma ficha.

> **Revisão 6 (2026-12-30), [Tech-spec 38](../SPEC-38-FRONT-DETAIL-TECH-SPEC.md):** `/fichas-tecnicas/:recipeId` abre a página de detalhe; o formulário de edição fica em `/fichas-tecnicas/:recipeId/editar`, só para admin e estoquista. O modo de leitura do cozinheiro saiu do formulário. Salvar a edição volta à ficha, e o diálogo da ficha nova oferece "Ver ficha".

> **Revisão 7 (2026-12-30) — [verificação da importação](../../../docs/tech-spec/VERIFICACAO-IMPORTACAO.md), achado 5:** a área da tabela de composição recebe o foco e tem nome ("Composição da ficha") quando a tabela é mais larga que ela, para rolar pelo teclado. Desde a integração (Revisão 5), a área é a do `BaseTable`, e o detalhe faz o mesmo (`useScrollFocus`).

---

## 1. Objetivo

Entregar o formulário da ficha técnica nas rotas `/fichas-tecnicas/nova` e `/fichas-tecnicas/:recipeId`: (1) a **estrutura comum** aos dois tipos: cabeçalho, "Dados da Ficha", "Ingredientes & Composição" (bruta, líquida e FC, dois de três) e "Modo de Preparo" (passos, organizar, tempo de preparo); (2) a parte do **Prato Final**: campos próprios, "Dados Financeiros da Ficha" com valores ao vivo pela prévia do backend e barra de margem; (3) salvar, cancelar, pop-up depois da inclusão e leitura pelo cozinheiro. A parte da Sub-receita é da Tech-spec 08, sobre esta estrutura.

## 2. Escopo

**Dentro:** rotas, view, formulário (TanStack Form + zod), seções comuns, seção financeira do Prato Final, prévia de custos, mapeamento dos erros da API para os campos, pop-up "Ficha técnica cadastrada", descarte com confirmação, modo leitura do cozinheiro, aviso de ficha inativa.

**Fora:** campos e financeiro da Sub-receita (Tech-spec 08); foto (decisão 23); duplicar e rascunho (decisão 6).

## 3. Inventário do Figma

| Elemento (`node-id`) | Nesta spec |
|----------------------|------------|
| Breadcrumb e botão "Voltar para Gerenciamento de Estoque" | "Voltar para Fichas Técnicas" (decisão 28) |
| Título "Cadastro de Ficha Técnica" e subtítulo | Inclusão: "Cadastro de Ficha Técnica" / "Preencha as informações técnicas da receita." (decisão 28). Edição: o nome da ficha e a linha "REC-004 · Prato Final" |
| "Dados da Ficha" / "Identificação básica e classificação da receita no cardápio." | Mantido |
| "NOME DA RECEITA *" | Mantido |
| "TIPO DE RECEITA" (rádio) | Só na inclusão, em **dois cartões** (`BaseOptionCardGroup` com `BaseOptionCard`, como "Nova Movimentação") na primeira linha de "Dados da Ficha", padrão "Prato Final" (decisão 40, divergência escolhida pelo usuário; o frame do prato tirou o seletor, §1.3 V13 do acordo); na edição só no subtítulo (decisão 6) |
| "CATEGORIA" | `BaseSelect` das categorias ativas; admin tem "+ Nova categoria" (`RecipeCategoryFormDialog`, Tech-spec 05) |
| "TIPO DE EMBALAGEM" | `BaseCombobox` com as sugestões (`/serving-containers`) e o texto digitado como primeira opção "Usar “{texto}”" (decisão 24) |
| "RENDIMENTO TOTAL" com sufixo "KG" | `BaseDecimalInput` (3 casas) + `BaseSelect` compacto da unidade (kg, g, L, ml, un) |
| "Nº DE PORÇÕES" | `BaseInput` numérico inteiro |
| "DESCRIÇÃO DO ITEM" | `BaseTextarea` (placeholder do Figma) |
| "FOTO DO PRATO" | Fora (decisão 23): "Dados da Ficha" na largura toda |
| "Ingredientes & Composição" / "Liste os insumos e sub-receitas que compõem este prato." | Mantido |
| Colunas "INSUMO / SUB-RECEITA", "QTD. BRUTA", "QTD. LÍQUIDA", "FATOR CORR. (FC)", "UNIDADE", "CUSTO EST. (R$)" e remover (`398:702`) | Mantidas (§9.2) |
| Selos "ESTOQUE CRÍTICO" / "ESTOQUE NORMAL" | Mantidos, com os cinco níveis (§9.2) |
| Detalhe "(Shimeji/Paris)" abaixo do nome | Usado para "Sub-receita · REC-007" e avisos da linha (§9.2) |
| Números com ponto | Vírgula decimal (decisão 28) |
| "+ ADICIONAR INSUMO" | Abre a busca de insumo (§9.2) |
| "Modo de Preparo" / "Instruções detalhadas para a execução padronizada da receita." | Mantido |
| "TEMPO DE PREPARO: 00 h : 35 m" (`431:48`) | Mantido (decisão 39; backend nas revisões 1 das Tech-specs 02 e 03) |
| "PASSO 1", texto, X · "+ ADICIONAR PRÓXIMO PASSO" · "ORGANIZAR PASSOS" | Mantidos (§9.3) |
| "Dados Financeiros da Ficha": oito cartões, bloco do preço e barra de margem | §9.4, com as legendas corrigidas (decisão 20) |
| "Cancelar" e "Salvar Prato" | Mantidos |

Medidas finas pelo Figma MCP na implementação (skill `design` §1.2); tokens do cadastro de insumo (Inventory 07).

## 4. Estrutura de arquivos

Em `frontend/src/features/recipes/`: `route.ts` (alterar: filhas `nova` e `:recipeId`, §5); `service.ts` (alterar: `getRecipe`, `createRecipe`, `updateRecipe`, `previewCosting`, `listServingContainers`, `searchItems`, §7); `schemas/recipe.schema.ts` (criar: `RecipeOut`, linhas, financeiro, prévia, §6.1) e `schemas/recipe-form.schema.ts` (criar: formulário e conversão para o corpo da API, §6.2); `composables/` `useRecipe.ts`, `useCreateRecipe.ts`, `useUpdateRecipe.ts`, `useRecipeCosting.ts` (prévia com espera de 300 ms, §8.2), `useItemSearch.ts` (busca de insumo), `useServingContainers.ts`; `composition.ts` (funções puras de bruta/líquida/FC, §8.1); `components/` `RecipeFormHeader.vue` (voltar, título, subtítulo, aviso de inativa), `RecipeDataSection.vue` (campos comuns + slot do tipo), `RecipeCompositionSection.vue`, `RecipeCompositionRow.vue`, `RecipeItemPicker.vue`, `RecipeStepsSection.vue`, `PrepTimeInput.vue`, `FinalDishFinancials.vue`, `MarginBar.vue`, `margin-presentation.ts`, `RecipeFormFooter.vue`, `RecipeSavedDialog.vue`; `views/RecipeFormView.vue` (inclusão e edição). Todos criar, salvo indicação. Testes ao lado; story `RecipeFormView.stories.ts` (inclusão de prato, edição, cozinheiro, ficha inativa, erros da API).

## 5. Rota e navegação

- Nomes `RECIPE_NEW_ROUTE_NAME = 'ficha-tecnica-nova'` e `RECIPE_ROUTE_NAME = 'ficha-tecnica'`, filhas de `'fichas-tecnicas'` (Tech-spec 05), `nova` antes de `:recipeId`: `nova` com `meta: { title: 'Nova Ficha', roles: ['admin', 'stockist'] }`; `:recipeId` com `meta: { title: 'Ficha Técnica' }` (todos os papéis; o cozinheiro só lê, decisão 31). Ambas carregam `views/RecipeFormView.vue` por `import()`.
- `nova?tipo=sub-receita` abre com "Sub-receita" marcado (o botão do painel abre em "Prato Final").
- "Voltar para Fichas Técnicas" e "Voltar ao painel" levam a `fichas-tecnicas` (`router.back()` quando a página anterior é o painel, para manter os filtros da URL; senão, a rota sem filtros).

## 6. Schemas

- **6.1. Resposta:** `recipeSchema` com os campos da Tech-spec 03 §4.5, `financials` discriminado por `recipe_type` (`finalDishFinancialsSchema` · `subRecipeFinancialsSchema`, `null` para o cozinheiro), `prep_time_minutes` (decisão 39) e `recipeCostingSchema` (Tech-spec 03 §4.8).
- **6.2. Formulário (`recipe-form.schema.ts`):** `CompositionLineValues`: `itemId`, `itemName` (só para a linha), `unit`, `gross`, `net`, `factor` (texto decimal como digitado, `''` enquanto vazio), `lastEdited: 'net' | 'factor'` (qual o operador digitou por último, decisão 12). `RecipeFormValues`: `recipeType` (`final_dish` | `sub_recipe`), `name`, `categoryId | null`, `description`, `portions`, `yieldQuantity`, `yieldUnit | null` e `servingContainer` (só prato), `items`, `steps: string[]`, `prepTime {hours, minutes}` (decisão 39), `laborCost`, `additionalCosts`, `otherFees`, `markup`, `menuPrice` (prato; campos da sub-receita na Tech-spec 08).

| Regra | Mensagem |
|-------|----------|
| Nome vazio ou com 1 caractere | "Informe o nome da receita." |
| Categoria vazia | "Escolha a categoria." |
| Rendimento vazio ou zero | "Informe o rendimento." |
| Porções fora de 1 a 9999 | "Informe um número de porções entre 1 e 9999." |
| Nenhuma linha | "Inclua ao menos um insumo na composição." |
| Bruta vazia ou zero | "Informe a quantidade bruta." |
| Líquida maior que a bruta | "A quantidade líquida não pode ser maior que a bruta." |
| FC menor que 1,00 | "O fator de correção não pode ser menor que 1,00." |
| Markup vazio ou zero | "Informe o markup." |
| Preço vazio ou zero | "Informe o preço no cardápio." |
| Minutos acima de 59 | "Os minutos vão de 0 a 59." |

`toRecipeBody(values)` monta o corpo da Tech-spec 03 §4.1: decimais com ponto; cada linha com `gross_quantity` e **só** o campo digitado por último (`net_quantity` ou `correction_factor`); passos em branco ficam de fora; tempo de preparo em minutos (`null` quando 0 h 0 m). Na edição, `toRecipePatch(initial, values)` envia só o que mudou; `items` e `steps` vão inteiros quando qualquer linha ou passo mudou (Tech-spec 03 D5).

## 7. Contrato consumido

| Rota | Uso |
|------|-----|
| `GET /recipes/recipes/{recipe_id}` | Edição e leitura |
| `POST /recipes/recipes` · `PATCH /recipes/recipes/{recipe_id}` | Salvar |
| `POST /recipes/recipes/costing` | Valores ao vivo (Tech-spec 03 D1) |
| `GET /recipes/recipes/serving-containers` | Sugestões do tipo de embalagem |
| `GET /recipes/categories/options` | Select de categoria |
| `GET /inventory/items?search&status=active&page_size=10` | Busca de insumo da composição (brutos e semi-preparados; nível, unidade e FC padrão vêm no item) |
| `PATCH /recipes/recipes/{recipe_id}/status` | "Reativar" no aviso de ficha inativa |

Erros (código → campo): `RECIPE_ALREADY_EXISTS` e `ITEM_ALREADY_EXISTS` → nome; `CATEGORY_NOT_FOUND`, `CATEGORY_INACTIVE` → categoria; `COMPOSITION_ITEM_NOT_FOUND`, `COMPOSITION_ITEM_INACTIVE`, `DUPLICATE_ITEM`, `CIRCULAR_REFERENCE` → a linha `items.{i}`; `UNIT_NOT_ALLOWED` → unidade da linha; `NET_QUANTITY_ZERO` → FC da linha; `MAX_DEPTH_EXCEEDED` → aviso acima da tabela; `VALIDATION_ERROR` com `field` → o campo; `404 RECIPE_NOT_FOUND` → "Ficha técnica não encontrada." com "Voltar ao painel"; `403` → aviso de perfil. Padrão `toFormField`/`toFeedback` do `inventory` (Inventory 07 §10).

## 8. Dados

- **8.1. Bruta, líquida e FC (`composition.ts`, decisão 12):** funções puras sobre texto decimal (`shared/utils/decimal.ts`, sem `Number`).

| Evento | Efeito |
|--------|--------|
| Escolher o insumo | `unit` = unidade de exibição do insumo; `factor` = FC padrão dele; `lastEdited = 'factor'` |
| Digitar a bruta | `lastEdited = 'factor'`: líquida = bruta ÷ FC (3 casas). `'net'`: FC = bruta ÷ líquida (2 casas na tela) |
| Digitar a líquida | `lastEdited = 'net'`; FC = bruta ÷ líquida |
| Digitar o FC | `lastEdited = 'factor'`; líquida = bruta ÷ FC |
| Unidade da linha | Só as da grandeza do insumo: kg/g, L/ml ou un (decisão 11) |

  O backend recalcula e é a fonte (Tech-spec 03 §4.4); a tela só mostra o terceiro valor enquanto o operador digita.
- **8.2. Valores ao vivo (`useRecipeCosting`):** observa linhas completas (insumo, unidade e bruta), porções, rendimento, mão de obra, gastos, taxas, markup e preço; espera 300 ms depois da última mudança e chama `POST /costing` (cancela a chamada anterior). Enquanto carrega, os valores anteriores ficam atenuados; erro de rede mantém os últimos valores e mostra "Não foi possível atualizar os custos." na seção financeira. Na edição, o primeiro valor vem do `GET` (sem prévia até a primeira mudança). Cozinheiro: não chama (Tech-spec 03 D6).
- **8.3. Busca de insumo (`useItemSearch`):** `BaseCombobox` com 300 ms, só ativos, até 10; cada opção: nome e, como descrição, "Sub-receita" para semi-preparado ou a categoria do insumo; insumos já na composição desabilitados ("Já está na composição").

## 9. Componentes

### 9.1. Cabeçalho e dados

- `RecipeFormHeader`: "Voltar para Fichas Técnicas"; título e subtítulo da §3; ficha inativa → `BaseAlert` "Esta ficha está inativa. Ela não entra nos indicadores do painel." com "Reativar" (quem escreve).
- Seletor do tipo (só na inclusão), dois cartões lado a lado (uma coluna no celular), ícones `UtensilsCrossed` e `CookingPot`: **Prato Final** — "Vendido no cardápio: tem preço, lucro e margem."; **Sub-receita** — "Preparo intermediário: vira um insumo semi-preparado no estoque."
- `RecipeDataSection`: campos comuns e slot para os do tipo. Prato Final: "NOME DA RECEITA *", "CATEGORIA", "TIPO DE EMBALAGEM", "RENDIMENTO TOTAL", "Nº DE PORÇÕES", "DESCRIÇÃO DO ITEM". Trocar o tipo na inclusão troca os campos e a seção financeira, mantendo nome, categoria, composição, passos e mão de obra.

### 9.2. Composição

- Linha: nome; selo do nível (`out_of_stock` "SEM ESTOQUE", `critical` "ESTOQUE CRÍTICO", `low` "ESTOQUE BAIXO", `ideal` "ESTOQUE NORMAL", `excess` "ESTOQUE ALTO"); detalhe com "Sub-receita · REC-007" (semi-preparado), "Insumo inativo" (`danger`) ou "Sem custo registrado" (`amber`, `missing_cost`); três `BaseDecimalInput` pequenos e centralizados (bruta 3 casas, líquida 3, FC 2); unidade em `BaseSelect` compacto; custo da prévia em R$ à direita ("—" enquanto incompleta); remover (`BaseIconButton` "Remover {insumo}").
- "+ ADICIONAR INSUMO" abre o `RecipeItemPicker` (combobox) na última linha; escolher fecha o picker e foca a bruta da linha nova. Erro de uma linha aparece abaixo dela.
- Cozinheiro: tabela só de leitura, sem a coluna de custo e sem botões.

### 9.3. Modo de preparo

- Passos em cartões "PASSO {n}" com `BaseTextarea` e X "Remover passo {n}"; ficha nova começa com um passo vazio com o placeholder do Figma ("Ex: Em uma panela de fundo grosso, aqueça o azeite e refogue a cebola até ficar translúcida. Adicione o arroz e sele os grãos..."); os seguintes, "Descreva o passo {n}...". "+ ADICIONAR PRÓXIMO PASSO" acrescenta um cartão e foca o texto.
- "ORGANIZAR PASSOS" liga o modo de organização (`aria-pressed`): textos só de leitura e cada cartão ganha "Mover para cima" e "Mover para baixo"; o botão vira "CONCLUIR". Sem arrastar.
- `PrepTimeInput` no cabeçalho da seção: "TEMPO DE PREPARO:" com horas (0–99) e minutos (0–59), dois dígitos (decisão 39).

### 9.4. Dados Financeiros da Ficha — `FinalDishFinancials`

| Cartão | Conteúdo |
|--------|----------|
| CUSTO DOS INSUMOS · selo "Auto" | `ingredients_cost`; "Soma dos insumos listados" |
| CUSTO POR PORÇÃO · selo "{n} porção/porções" | `cost_per_portion`; "Dividido pelas porções" (decisão 20) |
| MÃO DE OBRA (R$) | Campo; "Custo estimado de preparo" |
| GASTOS ADICIONAIS (R$) | Campo; "Embalagem, gás e energia" |
| OUTRAS TAXAS | Campo; "Taxa de maquininha, perdas" |
| CUSTO TOTAL CONSOLIDADO | `consolidated_cost` em vermelho; "Insumos + Mão de obra + Gastos + Taxas" (decisão 20) |
| MARKUP SUGERIDO | Campo com sufixo "x", "2,80" na ficha nova; "Multiplicador sobre custo" |
| PREÇO SUGERIDO · selo "Markup {m}x" | `suggested_price` (sem arredondamento, decisão 19); "Preço ideal sugerido" |

Bloco do preço: "PREÇO NO CARDÁPIO (SALÃO / DELIVERY) *" com prefixo "R$" e "Preço de venda efetivamente praticado ao cliente final" (ver Revisão 2); ao lado, "LUCRO LÍQUIDO UNITÁRIO" com `profit` e "/ porção vendida", selo "{margem}% de Margem Real" e "Custo Total: R$ {consolidado por porção}"; lucro negativo em vermelho.

`MarginBar` ("Margem de Lucro Líquido Real", ver a composição da Revisão 2): percentual e rótulo, barra pela margem (0 a 100%, negativa = vazia), legendas e mensagem por faixa:

| Faixa | Rótulo | Legenda da meta | Mensagem | Tom |
|-------|--------|-----------------|----------|-----|
| `target` | "{m}% (Ótimo)" | "Meta > 40% (Alcançada)" | "**Excelente margem:** O preço no cardápio cobre todos os custos diretos, adicionais e gera retorno operacional saudável para a operação." (Figma) | `success` |
| `regular` | "{m}% (Regular)" | "Meta > 40%" | "**Margem aceitável:** O preço no cardápio cobre os custos, com pouca folga para imprevistos." | `amber` |
| `critical` | "{m}% (Crítico)" | "Meta > 40%" | "**Margem crítica:** O preço no cardápio não cobre os custos com folga. Revise o preço ou os custos." | `danger` |

Legendas fixas: "Crítico (< 20%)" e "Regular (20% - 40%)". Os textos de `regular` e `critical` são propostos por esta spec. Sem preço: lucro, margem e barra mostram "—" e "Informe o preço no cardápio para ver a margem." Cozinheiro: a seção inteira some (decisão 31).

### 9.5. Rodapé e pop-up

- "Cancelar": com mudanças, `BaseConfirmDialog` "Descartar alterações?" / "As informações preenchidas serão perdidas." / "Descartar" e "Continuar editando"; sem mudanças, volta ao painel. "Salvar Prato": `BaseButton` primário com ícone, `loading` durante o envio, sem clique duplo.
- Inclusão salva → `RecipeSavedDialog`: "Ficha técnica cadastrada" / "{nome} foi salva com o código {code}." / "Cadastrar outra" (limpa o formulário, fica na inclusão) e "Voltar ao painel" (decisão 6). Edição salva → fica na página, recarrega a ficha e mostra "Alterações salvas.". Depois de salvar: invalida `['recipes']` e `['inventory']`.

## 10. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Uma view para inclusão e edição, com seções compartilhadas e o tipo escolhendo os campos (a Tech-spec 08 só acrescenta os da sub-receita) |
| D2 | **"Tipo de receita" só na inclusão, em cartões:** o tipo não muda depois de criado (decisão 6) e o frame do prato tirou o seletor; cartões no lugar do rádio por decisão do usuário (decisão 40) |
| D3 | Unidade do rendimento do prato num select ao lado do campo (a API precisa da unidade; o "KG" fixo do Figma não deixa escolher) |
| D4 | Tipo de embalagem num combobox que aceita o texto digitado (decisão 24, sobre o `BaseCombobox`) |
| D5 | Passos reordenados por botões, não por arrastar (teclado e leitor de tela, sem dependência nova) |
| D6 | Passos em branco não vão para a API (a ficha nova abre com um passo vazio) |
| D7 | Linha de detalhe do Figma usada para o tipo e os avisos da linha (não há observação por linha) |

## 11. Ajustes em outras specs

- **Tech-spec 02 e 03** (revisão 1, 2026-10-22): coluna `prep_time_minutes` (inteiro de 0 a 5999, opcional); campo no cadastro, na edição e no `RecipeOut`.
- **Acordo:** decisão 39 e §1.3 V12 a V14 (mudanças do Figma de 2026-10-22).

## 12. Critérios de aceite

- [x] Inclusão e edição de Prato Final conforme a §3, conferidas lado a lado com o frame `398-493` a 1280 px, com as divergências justificadas.
- [x] Dois de três entre bruta, líquida e FC funcionam como a §8.1; o corpo enviado leva só o campo digitado por último.
- [x] Valores financeiros e barra de margem mudam com a prévia; o cozinheiro não vê a seção.
- [x] Erros da API caem nos campos da §7.
- [x] Pop-up depois da inclusão, aviso depois da edição, descarte com confirmação.
- [x] Casos da §13, `vue-tsc`, `lint`, suíte do frontend e stories sem violações do axe.

## 13. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `composition.test.ts` | Bruta 0,080 e líquida 0,070 | FC "1,14" |
| 02 | idem | Bruta 2,000 com FC 1,05 | Líquida "1,905" |
| 03 | idem | Trocar a bruta com `lastEdited = 'net'` | Recalcula o FC, não a líquida |
| 04 | idem | Unidades permitidas de um insumo em ml | L e ml |
| 05 | `recipe-form.schema.test.ts` | Mensagens da §6.2 | Cada regra no campo certo |
| 06 | idem | `toRecipeBody` com uma linha `lastEdited = 'factor'` e outra `'net'` | A primeira com `correction_factor`, a segunda com `net_quantity`; decimais com ponto |
| 07 | idem | Passos "", "Abrir a massa", "  " | Só "Abrir a massa" |
| 08 | idem | Tempo 0 h 35 m; 0 h 0 m | `35`; `null` |
| 09 | idem | `toRecipePatch` mudando só o preço | `{ menu_price }` |
| 10 | `useRecipeCosting.test.ts` | Três mudanças seguidas | Uma chamada, 300 ms depois da última |
| 11 | idem | Cozinheiro | Nenhuma chamada |
| 12 | `components.test.ts` | Linha de insumo semi-preparado inativo | Detalhe "Sub-receita · REC-007" e "Insumo inativo" |
| 13 | idem | Selos dos cinco níveis | Textos da §9.2 |
| 14 | idem | `MarginBar` em 66,1, 30,0 e 10,0 | "(Ótimo)" com "Meta > 40% (Alcançada)"; "(Regular)"; "(Crítico)"; mensagens da §9.4 |
| 15 | idem | `FinalDishFinancials` sem preço | "—" e "Informe o preço no cardápio para ver a margem." |
| 16 | idem | Organizar passos: mover o 2º para cima | Ordem trocada; botão "CONCLUIR" com `aria-pressed` |
| 17 | `RecipeFormView.test.ts` | Inclusão completa | `POST` com o corpo esperado; pop-up com o código |
| 18 | idem | "Cadastrar outra" | Formulário limpo, ainda em `/fichas-tecnicas/nova` |
| 19 | idem | `409 RECIPE_ALREADY_EXISTS` | Erro no nome |
| 20 | idem | `422 CIRCULAR_REFERENCE` em `items.1.inventory_item_id` | Mensagem abaixo da 2ª linha |
| 21 | idem | Edição de ficha inativa | Aviso com "Reativar" |
| 22 | idem | Cozinheiro abre a ficha | Campos desabilitados, sem seção financeira, sem "Salvar" |
| 23 | idem | Cancelar com mudanças | Confirmação "Descartar alterações?" |
| 24 | idem | Ficha de outra empresa (`404`) | "Ficha técnica não encontrada." com "Voltar ao painel" |
