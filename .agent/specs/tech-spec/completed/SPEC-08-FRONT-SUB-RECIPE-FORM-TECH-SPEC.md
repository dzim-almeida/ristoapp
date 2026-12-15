# Tech-spec 08 — Cadastro e edição da Sub-receita

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-26) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Tech-spec 07 |
| Bloqueia     | Verificação final da série (roteiro §4) |
| Referência   | [Acordo](../../../docs/tech-spec/ACORDO.md) decisões 7, 8, 10, 13, 16, 20, 21, 39, 40 e 41; Tech-spec 03 D2 (estoque inicial com custo zero); Figma `Cadastro de Sub-produto - Com Dados Financeiros (Light)` (`401-2189`) |

> **Revisão 1 (2026-10-26) — implementação, Figma (MCP, frame `401-2189`, 1280 px) e verificação final:** (1) `SubRecipeDataFields` ficou só com a "Unidade de controle de estoque" (select na inclusão, texto só de leitura na edição); a `RecipeDataSection` troca os rótulos, o subtítulo e o rendimento pelo tipo (sufixo "KG", "L" ou "UN" na sub-receita) e mostra, na edição, "Renomear a sub-receita também renomeia o insumo semi-preparado." abaixo do nome. (2) A edição usa `recipeEditSchema`, que não confere estoque nem unidade (decisão 8); a inclusão usa `recipeFormSchema`. (3) `SemiPreparedLinkNotice` no tom neutro do `BaseAlert` (não há `info`), com o ícone do estoque. (4) O pop-up recebe a frase pronta (`message`), com o trecho do estoque só na sub-receita. (5) Achado na verificação final: depois de escolher o insumo, o foco ia para uma linha que não existia (o índice era lido depois da atualização); `RecipeCompositionSection` guarda o índice antes de emitir, com teste. (6) Verificação final da série (roteiro §4): V1 a V8 conferidos no navegador, com a stack no Docker; os valores do Molho Pomodoro e da Pizza batem com o exemplo da Tech-spec 02 §10. Fora da lista: `CONTROL_UNIT_LABELS`, `CONTROL_UNIT_SUFFIXES` e `INVENTORY_ITEM_ROUTE_NAME` em `constants.ts`, tipos `SubRecipePayload` e `RecipePayload`, testes.

> **Revisão 2 (2026-10-26) — teste manual do usuário:** (1) A medida de cada dose ("Cada porção: 0,25 L", rendimento ÷ doses na unidade de controle) aparece também na sub-receita (ver Tech-spec 07, Revisão 2). (2) O cartão "Custo total por …" perde o selo "Consolidado". (3) "Mão de obra do lote" e "Perdas" com o "R$" à direita (sem "(R$)" no rótulo) e "(opcional)" no rótulo, assim como "Descrição do insumo semi-preparado / observações" e "Estoque inicial".

> **Revisão 3 (2026-12-03) — Tech-spec 19:** "Ver insumo no estoque" do aviso da sub-receita só aparece para quem edita (`showLink` = `canEdit`); o texto e a unidade de controle ficam para todos. Ver [Tech-spec 19](./SPEC-19-FRONT-COOK-NO-STOCK-LEVEL-TECH-SPEC.md).

> **Revisão 4 (2026-12-12) — [Tech-spec 21](./SPEC-21-FRONT-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md):** a categoria da Produção vem do grupo Produção (ver a Revisão 4 da Tech-spec 07: a mesma regra por tipo); `?tipo=sub-receita` abre o formulário nesse tipo desde a aba Produção.

---

## 1. Objetivo

Acrescentar ao formulário da Tech-spec 07 o que é próprio da **Sub-receita**:

1. campos de "Dados da Ficha" do insumo semi-preparado (nome do insumo processado, unidade de controle, rendimento do lote, doses);
2. o card **"Estoque do insumo semi-preparado"** (estoque inicial, mínimo e máximo), só na inclusão (decisão 8);
3. **"Dados Financeiros do Insumo Semi-preparado"** com o custo por kg (L, un) que a sub-receita repassa;
4. na edição, o vínculo com o insumo semi-preparado (link para o estoque e aviso de que renomear renomeia o insumo).

## 2. Escopo

**Dentro do escopo:** campos e seções acima, erros próprios (`ITEM_ALREADY_EXISTS`, `THEORETICAL_COST_REQUIRED`), textos do pop-up e do botão "Salvar Sub-receita".

**Fora do escopo:** o que é comum (Tech-spec 07); inativar a sub-receita, que fica no menu do painel (Tech-spec 06 §10).

## 3. Inventário: o que o Figma mostra

| Elemento (`node-id`) | Nesta spec |
|----------------------|------------|
| "Identificação básica, lote padrão de preparo e classificação técnica." | Subtítulo de "Dados da Ficha" na sub-receita |
| "NOME DO SUB-PRODUTO / INSUMO PROCESSADO *" (`401:2304`) | "NOME DO INSUMO SEMI-PREPARADO *" (decisão 41) |
| "TIPO DE RECEITA" com "Sub-receita" marcado (`401:2309`) | Só na inclusão, nos cartões da Tech-spec 07 (D2) |
| "CATEGORIA" | Igual ao prato |
| "UNIDADE DE CONTROLE DE ESTOQUE" com "Quilograma (KG)" (`401:2334`) | `BaseSelect`: "Quilograma (KG)", "Litro (L)", "Unidade (UN)". Só na inclusão; na edição, texto só de leitura (a unidade não muda, decisão 9) |
| "RENDIMENTO TOTAL (LOTE PADRÃO)" com o sufixo da unidade | `BaseDecimalInput` com o sufixo fixo da unidade de controle ("KG", "L", "UN") |
| "Nº ESTIMADO DE PORÇÕES / DOSES" | Mantido |
| "DESCRIÇÃO DO SUB-PRODUTO / OBSERVAÇÕES" com o placeholder "Descrição das características do insumo processado, notas sobre padrão de lote ou orientações de armazenamento..." | "DESCRIÇÃO DO INSUMO SEMI-PREPARADO / OBSERVAÇÕES" (decisão 41), placeholder "Descrição das características do insumo semi-preparado, notas sobre padrão de lote ou orientações de armazenamento..." |
| Seção de estoque inicial, mínimo e máximo | **Não existe no Figma** (acordo P3): card proposto na §9.2 |
| "Dados Financeiros do Sub-produto" / "Controle de custos do lote de produção, custo por unidade/dose e formação de custo base para pratos." | "Dados Financeiros do Insumo Semi-preparado" (decisão 41); subtítulo mantido |
| Seis cartões (`401:2538`, `401:2568`) | §9.3, com o consolidado e a legenda corrigidos (decisão 20) |
| "Salvar Sub-receita" | Mantido |

## 4. Estrutura de arquivos

```
frontend/src/features/recipes/
├── schemas/recipe-form.schema.ts          # ALTERAR — campos da sub-receita (§6)
├── components/
│   ├── SubRecipeDataFields.vue            # CRIAR — campos do tipo no slot da RecipeDataSection
│   ├── SemiPreparedStockSection.vue         # CRIAR — estoque do insumo semi-preparado (inclusão)
│   ├── SemiPreparedLinkNotice.vue           # CRIAR — vínculo com o insumo (edição)
│   └── SubRecipeFinancials.vue            # CRIAR (§9.3)
└── views/RecipeFormView.vue               # ALTERAR — escolhe as peças pelo tipo
```

Testes ao lado; a story `RecipeFormView.stories.ts` ganha inclusão e edição de sub-receita.

## 5. Rota e navegação

As da Tech-spec 07. O link do insumo vai para `{ name: 'estoque-insumo', params: { itemId } }` (Inventory 08), escrito como texto (regra de frontend §3).

## 6. Formulário

Campos acrescentados ao `RecipeFormValues`:

```ts
controlUnit: 'kg' | 'l' | 'un'   // sub-recipe, creation only
lossesCost: string
minStock: string                 // creation only, in the control unit
maxStock: string
initialStock: string             // '' = 0
```

| Regra | Mensagem |
|-------|----------|
| Unidade de controle vazia | "Escolha a unidade de controle." |
| Mínimo ou máximo vazios | "Informe o estoque mínimo." · "Informe o estoque máximo." |
| Máximo menor ou igual ao mínimo | "O estoque máximo deve ser maior que o mínimo." |
| Nome (sub-receita) vazio | "Informe o nome do insumo semi-preparado." |

`toRecipeBody` da sub-receita: `control_unit`, `yield_quantity` (na unidade de controle), `losses_cost`, `min_stock`, `max_stock`, `initial_stock`; sem `yield_unit`, `serving_container`, `additional_costs`, `other_fees`, `markup` e `menu_price`. Na edição, `toRecipePatch` nunca envia os campos de estoque nem a unidade (Tech-spec 03 §4.6).

## 7. Contrato consumido

As rotas da Tech-spec 07. Erros próprios:

| Código | Tela |
|--------|------|
| `ITEM_ALREADY_EXISTS` (`name`) | Mensagem da API no nome ("Já existe um insumo com este nome." / "…inativo…") |
| `THEORETICAL_COST_REQUIRED` (`initial_stock`) | Mensagem da API no estoque inicial |

## 8. Dados

- A prévia (`useRecipeCosting`) manda `recipe_type: 'sub_recipe'`, `control_unit`, `yield_quantity`, `portions`, `labor_cost`, `losses_cost` e as linhas.
- Aviso antes de salvar: com estoque inicial maior que zero e o consolidado da prévia em R$ 0,00, o campo do estoque inicial mostra a dica "Os ingredientes ainda não têm custo: o estoque inicial será recusado." (a API decide, Tech-spec 03 D2; a dica evita a ida e volta).

## 9. Componentes

### 9.1. `SubRecipeDataFields`

"NOME DO INSUMO SEMI-PREPARADO *" ocupa o lugar do nome; "UNIDADE DE CONTROLE DE ESTOQUE" ao lado da categoria; rendimento com o sufixo da unidade; "Nº ESTIMADO DE PORÇÕES / DOSES". Na edição, abaixo do nome: "Renomear a sub-receita também renomeia o insumo semi-preparado." (decisão 16).

### 9.2. `SemiPreparedStockSection` (inclusão) — proposta, sem frame

Card no padrão das seções do formulário, logo depois de "Dados da Ficha":

| Elemento | Texto |
|----------|-------|
| Título | "Estoque do insumo semi-preparado" |
| Subtítulo | "O insumo semi-preparado é criado ao salvar. Depois, saldo, mínimo e máximo são geridos no estoque." |
| Campos (na unidade de controle, com o sufixo) | "ESTOQUE INICIAL", "ESTOQUE MÍNIMO *", "ESTOQUE MÁXIMO *" |
| Dica do estoque inicial | "Lançado no estoque pelo custo teórico calculado nesta ficha." |

Três colunas a partir de `md`, uma no celular; mesma régua de campos do cadastro de insumo (Inventory 07, `StockRangeFields`), sem a régua de níveis.

### 9.3. `SubRecipeFinancials`

| Cartão | Conteúdo |
|--------|----------|
| CUSTO DOS INSUMOS · selo "Auto" | `ingredients_cost`; "Soma dos insumos listados" |
| CUSTO PORÇÃO · selo "{n} porções" | `cost_per_portion`; "R$ {insumos por unidade} / {UN} (lote {rendimento} {UN})" — ex.: "R$ 10,36 / KG (lote 2,5 KG)" |
| MÃO DE OBRA DO LOTE (R$) | Campo; "Preparo, cocção e resfriamento" |
| PERDAS (R$) | Campo; "Evaporação já calculada no FC" |
| CUSTO TOTAL CONSOLIDADO | `consolidated_cost` em vermelho; "Insumos + Mão de obra + Perdas" (decisão 20) |
| CUSTO TOTAL POR {UN} · selo "Consolidado" | `cost_per_unit`; "R$ {cost_per_dose} custo por dose final" |

Sem preço, markup, lucro, margem nem barra (decisão 22). Cozinheiro: seção escondida (decisão 31).

### 9.4. `SemiPreparedLinkNotice` (edição)

`BaseAlert` `info` no lugar do card de estoque: "Esta sub-receita é o insumo **{nome}** do estoque. Saldo, mínimo e máximo são geridos lá." com o link "Ver insumo no estoque". A unidade de controle aparece como texto: "Unidade de controle: Quilograma (KG)".

### 9.5. Rodapé e pop-up

Botão "Salvar Sub-receita". Pop-up da inclusão: "Ficha técnica cadastrada" / "{nome} foi salva com o código {code}, e o insumo semi-preparado já está no estoque." / "Cadastrar outra" e "Voltar ao painel".

## 10. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Card de estoque só na inclusão; na edição, um aviso com o link | Decisão 8: depois de criado, o estoque é gerido na tela de estoque |
| D2 | Dica de custo zero antes de enviar | Evita uma ida e volta que a API recusaria (Tech-spec 03 D2) |
| D3 | Unidade de controle só de leitura na edição | A API não aceita a troca (Tech-spec 03 §4.6; decisão 9) |

## 11. Ajustes em outras specs

Nenhum além dos da Tech-spec 07 §11.

## 12. Critérios de aceite

- [x] Inclusão de Sub-receita cria a ficha e o insumo; o pop-up avisa que o insumo semi-preparado já está no estoque.
- [x] Edição mostra o aviso com o link para o insumo e não envia campos de estoque.
- [x] Financeiro do insumo semi-preparado conforme a §9.3, com a prévia ao vivo.
- [x] Conferência lado a lado com o frame `401-2189` a 1280 px, com as divergências justificadas.
- [x] Casos da §13, `vue-tsc`, `lint`, suíte do frontend e stories sem violações do axe.
- [x] Verificação final da série (roteiro §4, V1 a V8) com a skill `verify`.

## 13. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `recipe-form.schema.test.ts` | Sub-receita com máximo igual ao mínimo | "O estoque máximo deve ser maior que o mínimo." |
| 02 | idem | `toRecipeBody` da sub-receita | Corpo com `control_unit`, `losses_cost`, estoque; sem campos do prato |
| 03 | idem | `toRecipePatch` da sub-receita mudando o nome | `{ name }`, sem estoque nem unidade |
| 04 | `components.test.ts` | `SubRecipeFinancials` do Molho Pomodoro (exemplo da Tech-spec 02) | "R$ 25,90", "R$ 2,59", "R$ 10,36 / KG (lote 2,5 KG)", "R$ 30,90", "R$ 12,36", "R$ 3,09 custo por dose final" |
| 05 | idem | Troca da unidade de controle para L | Sufixos "L" no rendimento e no estoque; cartão "CUSTO TOTAL POR L" |
| 06 | idem | Estoque inicial 5 com consolidado R$ 0,00 na prévia | Dica de custo zero no campo |
| 07 | `RecipeFormView.test.ts` | Inclusão de sub-receita | `POST` com o corpo esperado; pop-up com a frase do estoque |
| 08 | idem | `409 ITEM_ALREADY_EXISTS` | Erro no nome |
| 09 | idem | `422 THEORETICAL_COST_REQUIRED` | Erro no estoque inicial |
| 10 | idem | Edição de sub-receita | Aviso com "Ver insumo no estoque"; sem o card de estoque; unidade como texto |
| 11 | idem | Trocar o tipo para "Sub-receita" na inclusão | Campos e financeiro trocados; nome, composição e passos mantidos |

