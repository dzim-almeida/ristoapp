# Tech-spec 14 — Prato final sem rendimento, bidirecionalidade FC ↔ Qtd. líquida e régua de composição (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-10) — revisão 1 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Tech-spec 13 (contrato do rendimento), UI 10 (`BaseCompositionBar`, `BaseTip`) |
| Bloqueia     | — |
| Referência   | [acordo da revisão](../../../docs/production/revisao/ACORDO.md) decisões R7, R8 e R9 · [PDF](../../../docs/production/revisao/ESTOQUE_onlinenotepad.io.pdf) seção "Fichas técnicas · detalhes" |

> **Revisão 1 (2026-11-10) — implementação:** três diferenças da §3 e da §6. (1) **Régua (R9, P4):** o usuário decidiu que a escala de margem segue a imagem 4. O `MarginBar.vue` **não foi removido**: foi redesenhado no estilo da imagem (título e preço à direita, barra com três partes, três células com valor e "% do preço", margem com o selo da faixa e a escala Crítico/Regular/Meta com a marca). A escala vai de 0 a 60%, em três faixas iguais, que é a proporção da imagem (49,7% cai a 83% da largura). Não há `BaseCompositionBar` (UI 10 revisão 1). O "(Alcançada)" saiu: a faixa atingida fica em negrito. (2) **Prato (R7):** no lugar dos campos de rendimento e unidade há o campo só de leitura "Rendimento esperado: 1 prato" com a frase "O rendimento de um prato final é sempre o próprio prato."; a tela não envia mais `yield_quantity` nem `yield_unit` de prato (nem na prévia de custo) e a medida "Cada porção" ficou só na sub-receita. Prato antigo com outro rendimento mostra o aviso da P3b, com o texto corrigido: "…o valor antigo fica só como registro e não entra no custo." As "Nº de porções" do prato não mudaram. (3) **Ícone (R8):** coluna estreita entre "Qtd. líquida" e "Fator corr. (FC)" com o ícone de duas setas e a dica "Quantidade líquida e fator de correção se calculam um pelo outro: preencha um e o outro se ajusta."; não há legenda no cabeçalho. Fora da lista: `margin-presentation.ts`, `types.ts`, `schemas/recipe-form.schema.ts`.

## 1. Objetivo

Adequar a tela de ficha técnica aos três pontos da revisão: o prato final mostra "Rendimento esperado: 1 prato" no lugar do campo de rendimento; a tabela de insumos mostra de forma explícita que FC e quantidade líquida se calculam um pelo outro; e a régua de composição do preço é trocada pelo componente novo (R7, R8, R9).

## 2. Escopo

**Dentro do escopo**
- Ficha de prato final: campo de rendimento some; no lugar, texto fixo "Rendimento esperado: 1 prato (o próprio prato final)".
- Ficha de sub-receita: sem mudança no campo de rendimento.
- Ícone de bidirecionalidade entre FC e Qtd. líquida na tabela de composição, com tooltip.
- `MarginBar.vue` substituído por `BaseCompositionBar` (UI 10); arquivo antigo removido.

**Fora do escopo**
- Regras de cálculo de FC e quantidade líquida: nada muda; só a apresentação do vínculo.
- Contrato do rendimento: Tech-spec 13.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/recipes/components/RecipeDataSection.vue` | alterar | Campo de rendimento só para sub-receita; texto fixo para prato final |
| `frontend/src/features/recipes/components/RecipeCompositionSection.vue` | alterar | Legenda e tooltip do vínculo FC ↔ Qtd. líquida |
| `frontend/src/features/recipes/components/RecipeCompositionRow.vue` | alterar | Ícone de bidirecionalidade entre os campos FC e Qtd. líquida |
| `frontend/src/features/recipes/components/FinalDishFinancials.vue` | alterar | Troca `MarginBar` por `BaseCompositionBar`; monta os segmentos a partir de `cmv_percent`, `profit` e `margin_percent` |
| `frontend/src/features/recipes/components/MarginBar.vue` | remover | Substituído pelo componente de UI 10 |
| `frontend/src/features/recipes/schemas/*.ts` | alterar | Tipo do rendimento do prato final: `yield_quantity` e `yield_unit` fixos na leitura |
| `frontend/src/features/recipes/**/*.spec.ts` | alterar/criar | Casos de §10 |

## 4. Contrato consumido

Contrato de Tech-spec 13: para `final_dish`, a leitura devolve `yield_quantity = "1"` e `yield_unit = "un"`. A tela não envia esses campos para prato final.

## 5. Schemas

Nenhum schema novo. Os tipos de `recipe.schema.ts` continuam; a tela decide o texto pelo `recipe_type`.

## 6. Especificação técnica

### 6.1. Rendimento do prato final (R7)

`RecipeDataSection.vue`:
- `recipe_type === 'final_dish'`: não renderiza o campo de rendimento; renderiza o texto "Rendimento esperado: 1 prato (o próprio prato final)" com `data-part="final-dish-yield"`.
- `recipe_type === 'sub_recipe'`: comportamento atual.
- O formulário de criação de prato final não envia `yield_quantity` nem `yield_unit`.

### 6.2. Bidirecionalidade FC ↔ Qtd. líquida (R8)

Na linha de insumo de `RecipeCompositionRow.vue` (colunas da img 3: QTD. BRUTA, QTD. LÍQUIDA, FATOR CORR. (FC), UNIDADE), entre **QTD. LÍQUIDA** e **FATOR CORR. (FC)**, um botão-ícone de troca (duas setas opostas, ícone do conjunto de ícones do projeto) com:
- `aria-label`: "FC e quantidade líquida se calculam um pelo outro"
- `BaseTooltip` com o mesmo texto.
- Decorativo para o cálculo: o clique **não** muda valores. O ícone só explica a relação. (Se o usuário quiser um atalho para trocar a direção do cálculo, é outra spec.)

Legenda no cabeçalho da tabela: "FC e quantidade líquida são calculados um pelo outro." Motivo: o PDF pede que a relação fique explícita.

### 6.3. Régua de composição (R9, img 4)

`FinalDishFinancials.vue` (e `MarginBar.vue`, a confirmar no código):
- A barra de cima ("Composição do Preço no Cardápio") vira `BaseCompositionBar`.
- A **escala de margem** de baixo ("Margem de lucro real", faixas Crítico < 20%, Regular 20–40%, Meta > 40%, marcador na margem real, chip da faixa e frase de apoio) **permanece igual à img 4** (decisão P4, 2026-11-10). Se não houver componente, cria-se `MarginScale` em `components` (UI 10, §6.4).
- A faixa vem da mesma regra de `margin-presentation.ts`.
- Monta os segmentos da barra de cima:
  - `cmv` → `label: "CMV"`, `percent: cmv_percent`, `tone: 'accent'`
  - `profit` → `label: "Lucro"`, `percent: margin_percent`, `tone: 'primary'`
  - `others` → `label: "Demais custos"`, `percent: 100 − cmv_percent − margin_percent`, `tone: 'muted'`
- Passa `segments` e o preço formatado a `BaseCompositionBar`.
- Sem preço no cardápio, mostra o `NO_PRICE_MESSAGE` atual, sem o componente.

A conta de "demais custos" usa a aritmética decimal do projeto (`composition.ts`), não `Number`.

## 7. Decisões desta spec

1. Prato final sem campo de rendimento; texto fixo (R7). Motivo: "pratos são únicos".
2. O ícone de bidirecionalidade só explica, não troca valores (R8). Motivo: o pedido é de clareza; trocar o cálculo mudaria a regra.
3. A régua vira `BaseCompositionBar` (R9, provisório até a imagem de referência — acordo §6, P4).

## 8. Ajustes em outras specs

- UI 10: `BaseCompositionBar` precisa existir antes desta spec.
- Tech-spec 13: a tela só funciona depois que a leitura do prato final devolver o rendimento fixo.

## 9. Critérios de aceite

- [ ] Prato final não mostra campo de rendimento; mostra "Rendimento esperado: 1 prato (o próprio prato final)".
- [ ] Sub-receita mantém o campo de rendimento.
- [ ] Ícone de bidirecionalidade aparece entre FC e Qtd. líquida, com tooltip.
- [ ] A legenda do cabeçalho explica o vínculo.
- [ ] `MarginBar.vue` não existe mais; a composição do preço usa `BaseCompositionBar`.
- [ ] Testes de §10 passam; `vue-tsc` e lint limpos ao fim da rodada.
- [ ] Verificação no navegador (skill `verify`): um prato final e uma sub-receita.

## 10. Casos de teste

`RecipeDataSection.spec.ts`
1. Prato final: sem campo de rendimento; texto fixo visível.
2. Sub-receita: campo de rendimento visível.
3. Criação de prato final: payload sem `yield_quantity` e `yield_unit`.

`RecipeCompositionRow.spec.ts`
4. Ícone de bidirecionalidade tem `aria-label` e tooltip com o texto de 6.2.
5. Clicar no ícone não altera FC nem Qtd. líquida.

`FinalDishFinancials.spec.ts`
6. Segmentos: CMV, Lucro e Demais custos somam 100 com `cmv_percent = 35.00` e `margin_percent = 25.00`.
7. Sem preço no cardápio: mensagem `NO_PRICE_MESSAGE` e nenhum `BaseCompositionBar`.

**Testes existentes a revisar:** testes de `MarginBar` (removidos junto com o arquivo) e fixtures de prato final com rendimento ≠ 1.
