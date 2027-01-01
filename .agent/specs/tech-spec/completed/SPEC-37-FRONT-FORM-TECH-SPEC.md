# Tech-spec 37 — Formulário da ficha: custos que fecham, composição e saída protegida (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Tech-spec 31](./SPEC-31-INCOMPLETE-COST-LIST-DATA-TECH-SPEC.md), [Tech-spec 35](./SPEC-35-FRONT-NAMING-TECH-SPEC.md); `feat/recipes-import-remodel` e `feat/dashboard` na `develop` |
| Bloqueia     | Tech-spec 38 |
| Referência   | [Acordo da revisão](../../../docs/tech-spec/ACORDO-REVISAO-FICHAS.md) R1, R3, R6, R7, R8, R14 e R18 |

> **Revisão 1 (2026-12-30), implementação:** (1) **Arquivos fora da lista:** `RecipeCompositionRow.vue` virou `RecipeCompositionName.vue`, porque o `BaseTable` desenha a linha e só o nome (link e avisos) ficou à parte; `MissingCostIcon.vue` (o mesmo ícone da lista de fichas), `MissingCostsAlert.vue`, `FinancialCard.vue` (unidade ao lado do título), `SemiPreparedStockSection.vue`, `RecipeListValue.vue`, `types.ts`, `utils.ts` e `useRecipeCategoryOptions.ts` (parâmetro `enabled`). (2) **Preparo com custo incompleto:** o alerta diz só que os valores estão menores que o real, porque preparo não tem CMV, preço nem margem. (3) **"Outros valores":** com sete cartões, a primeira linha tem quatro (as parcelas) a partir de 1024 px. (4) **Unidades:** o sufixo do `BaseDecimalInput` é maiúsculo para todo o app; aqui ele é sobreposto só nos campos da ficha ("kg"), sem mudar o componente compartilhado. (5) **Prato com mais de 1 porção:** o aviso ocupa o lugar do formulário, para ninguém preencher uma cópia que não existe. (6) **Correções achadas no caminho:** o erro de uma linha mudava de insumo depois de remover outra (as linhas tocadas eram guardadas pela posição); abrir uma ficha já lida dava erro no console e não zerava a prévia de custos. (7) **Fora desta entrega:** §6.7 e caso 15, ver o relatório de ajustes da importação. As notas nas Tech-specs 28 e 30 (§8) também: elas estão só na branch da importação.

> **Revisão 3 (2026-12-31), união da `develop` com a `feat/dashboard`:** com a [Sales 24](../../sales/completed/SPEC-24-ONE-SALE-ONE-PORTION-SALES.md) junto, a §6.7 e o caso 15 foram feitos.

> **Revisão 2 (2026-12-30), [integração](../../../docs/tech-spec/RELATORIO-INTEGRACAO.md) com a importação:** a §6.7 e o caso 15 **esperam a `feat/dashboard`**. As frases novas só são verdade com a Sales 24; sem ela, a venda ainda conta a ficha inteira, e o rendimento antigo ainda divide o consumo esperado. Mudou só "a receita inteira" para "a ficha inteira" (ADR-005). A tabela de composição voltou a rolar pelo teclado, que a importação tinha corrigido na versão anterior dela.

---

## 1. Objetivo

No cadastro e na edição: a soma dos custos fechar, a avaliação não enganar, a composição seguir o padrão de tabela e ninguém perder o que digitou.

## 2. Escopo

**Dentro do escopo:** cartões financeiros, barra de margem, composição, saída da tela, cópia de uma ficha e dois textos da Tech-spec 30.

**Fora do escopo:** faixas de CMV e margem; campo novo na API; leitura do cozinheiro (Tech-spec 38).

## 3. Inventário do Figma

Frames `398:493` (prato) e `401:2189` (preparo). O cartão "Outros valores", a linha de total e o texto de avaliações opostas não têm frame: usam os componentes já existentes na mesma tela.

## 4. Estrutura de arquivos

Em `frontend/src/features/recipes/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `components/FinalDishFinancials.vue` | alterar | §6.1 e §6.2 |
| `components/SubRecipeFinancials.vue` | alterar | §6.3 |
| `components/MarginBar.vue`, `margin-presentation.ts` | alterar | §6.2 |
| `components/RecipeCompositionSection.vue`, `RecipeCompositionRow.vue` | alterar | §6.4 |
| `constants.ts` | alterar | Unidades de uma grafia só (§6.4) |
| `composables/useLeaveGuard.ts` | criar | §6.5 |
| `composables/useRecipeCopy.ts` | criar | §6.6 |
| `schemas/recipe-form.schema.ts` | alterar | `recipeCopyValues` |
| `views/RecipeFormView.vue` | alterar | Usa os dois composables |
| `components/SingleDishNotice.vue`, `RecipeDataSection.vue` | alterar | §6.7 |
| Testes ao lado; `views/RecipeFormView.stories.ts`; `README.md` | alterar | |

## 5. Contrato consumido

Nada novo. `POST /recipes/recipes/costing` e `GET /recipes/recipes/{id}` com os nulos da Tech-spec 31.

## 6. Especificação técnica

### 6.1. Soma que fecha

Prato com "Outros valores" gravado acima de zero: aparece o cartão **"Outros valores"** depois de "Gastos adicionais", editável, com o apoio "De um cadastro antigo. Zere se não usa mais." O apoio do custo total passa a "Insumos + Mão de obra + Gastos + Outros valores". O cartão continua até salvar, mesmo zerado; depois, some. Ficha nova nunca o mostra.

### 6.2. Custo incompleto e avaliação

- Com `missing_cost` na prévia ou na ficha: alerta `warning` no topo dos dados financeiros, "Falta o custo de {insumos}. Os valores abaixo estão menores que o real, e o CMV, o preço sugerido e a margem só aparecem com todos os custos." Até 3 nomes, depois "e mais N". Os nomes vêm das linhas com `missing_cost`.
- Preço sugerido, lucro e margem mostram "—". A barra mostra "Complete os custos para ver a composição do preço e a margem." O preço de venda continua editável, e salvar é permitido.
- **CMV e margem juntos:** ao lado do selo da margem entra o do CMV, "CMV 38,0% · Alerta CMV" (tons da Tech-spec 36). Quando discordam, uma frase no lugar da mensagem da faixa:

| CMV | Margem | Frase |
|-----|--------|-------|
| Alerta | Meta | "Os insumos pesam no preço, mas os outros custos são baixos e a margem fica boa. Confira se falta lançar mão de obra ou gastos." |
| Lucrativo | Crítica | "Os insumos custam pouco, mas mão de obra e gastos consomem o lucro. Reveja esses custos ou o preço." |

Nos outros pares valem as mensagens de hoje. O texto não cita os números das faixas.

### 6.3. Preparo

Seis cartões, em duas linhas:

1. Custo dos insumos · Mão de obra do lote · Perdas
2. **Custo total** · **Custo por {kg, L ou un}** · **Custo por porção**

"Custo por porção" é `cost_per_dose` (custo total ÷ porções), com "Insumos por porção: R$ 1,20" no apoio. "Custo por kg" tem no apoio "Lote de 2,5 kg". Sai "Custo porção" só com insumos.

### 6.4. Composição

- `BaseTable` com as células de edição nos slots; a mensagem da linha usa `rowExpanded` e `expanded`. Chave da linha: `itemId`. O foco na quantidade bruta ao incluir continua.
- **Linha de total** abaixo da tabela, alinhada à coluna de custo: "Custo dos insumos", com o mesmo `ingredients_cost` do cartão. A tela não soma. Com custo incompleto, o ícone de alerta. Só para quem vê valores.
- Sai o selo de nível de estoque, com `LEVEL_LABELS` e `LEVEL_TONES`. O campo da API fica.
- **Unidades com uma grafia só:** kg, g, L, ml, un, vindas de `UNIT_LABELS`, na leitura, na edição e nos sufixos. Sai `CONTROL_UNIT_SUFFIXES`. O seletor da unidade de controle diz "Quilograma (kg)", "Litro (L)" e "Unidade (un)".
- **O nome do insumo é um link**, em nova aba, para não perder o que foi digitado: preparo abre a ficha dele (`sub_recipe_id`); insumo comprado abre `estoque-insumo`. O leitor de tela ouve "abre em nova aba". Linha recém-incluída de preparo não tem o id da ficha até a prévia responder, que já o devolve (`CostingLineOut.sub_recipe_id`).

### 6.5. Saída protegida

`useLeaveGuard(dirty)`: `onBeforeRouteLeave` e `beforeunload`, como em `MeasureView.vue`. Com alterações, qualquer saída (voltar, menu lateral, link, botão do navegador) abre o diálogo "Descartar alterações?" que já existe; confirmar segue para o destino pedido. "Cancelar" e "Voltar para Fichas Técnicas" só navegam: a guarda pergunta. Não perguntam: ficha salva, ficha não encontrada e sessão encerrada (rota de login). Fechar a aba usa o aviso do navegador.

### 6.6. Duplicar

- `/fichas-tecnicas/nova?copiar={id}` lê a ficha e preenche o formulário com `recipeCopyValues`: tipo, "Cópia de {nome}" (cortado em 120), categoria, rendimento, porções, tempo, descrição, recipiente, composição, passos, validade e custos. "Outros valores" soma em gastos adicionais.
- Preparo: estoque inicial, mínimo e máximo vazios. Categoria inativa ou fora do grupo: vazia, para a pessoa escolher. Insumo inativo: a linha entra com "Insumo inativo", e a API recusa se ficar.
- Aviso no topo: "Cópia de {nome}. Nada foi salvo ainda." O foco vai para o nome, com o texto selecionado. O formulário já conta como alterado.
- Prato com mais de 1 porção não é copiado: aviso "Resolva as porções desta ficha antes de duplicar." com o link para ela. Id inválido ou de outra empresa: a tela de ficha não encontrada.

### 6.7. Textos da Tech-spec 30 (com a Sales 24)

| Onde | Passa a |
|------|---------|
| `SingleDishNotice.vue`, nos dois casos | "O custo, o CMV e o consumo esperado das vendas dividem esta ficha por 4. As quantidades abaixo são de 4 pratos ou de 1?" |
| `RecipeDataSection.vue`, rendimento antigo | "Este prato foi cadastrado com rendimento de {x}. O valor fica só como registro." |

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Faixas intactas, com frase quando discordam | CMV e margem medem coisas diferentes; mudar a regra esconderia uma delas |
| D2 | Links em nova aba no formulário | Abrir na mesma aba dispararia a pergunta de descarte |
| D3 | Copiar é só da tela | A gravação é o cadastro comum, com todas as regras |
| D4 | O total vem da API | Regra do projeto: a tela não faz conta com dinheiro |

## 8. Ajustes em outras specs

Notas de revisão nas [Tech-spec 07](./SPEC-07-FRONT-FINAL-DISH-FORM-TECH-SPEC.md), [08](./SPEC-08-FRONT-SUB-RECIPE-FORM-TECH-SPEC.md) e [14](./SPEC-14-FRONT-DISH-COMPOSITION-TECH-SPEC.md), e nas Tech-spec 28 (§7, nota da tela) e 30 (§6.1 e §6.3).

## 9. Critérios de aceite

- [x] Em qualquer ficha, os cartões de parcela somam o custo total mostrado.
- [x] Nenhum caminho de saída perde o que foi digitado sem perguntar.
- [x] A soma da composição é igual ao cartão "Custo dos insumos".
- [x] A mesma unidade nunca aparece com duas grafias na tela.
- [x] A cópia salva sem tocar em nada, fora o que a §6.6 pede para preencher.
- [x] Vitest, `vue-tsc` e lint limpos; navegador pela skill `verify` em 390 e 1280 px.

## 10. Casos de teste

1. Prato com outros valores de R$ 3,00: cartão visível, soma certa; zerar manda `other_fees: "0.00"`. Com zero e em ficha nova: sem cartão.
2. Custo incompleto: alerta com os nomes; "—" nos três valores; a barra pede para completar; salvar funciona.
3. Um insumo sem custo; quatro ("e mais 1").
4. CMV em alerta com margem na meta, e lucrativo com margem crítica: cada frase. Pares concordantes: mensagem de hoje.
5. Preparo de R$ 35,50, 2,5 kg e 10 porções: "R$ 35,50", "R$ 14,20", "R$ 3,55".
6. Linha de total igual ao `ingredients_cost`; ausente para quem não vê valores.
7. Composição sem selo de estoque; "kg" na leitura e na edição.
8. Erro de linha aparece embaixo da linha certa depois de remover outra.
9. Links: preparo salvo, preparo recém-incluído (depois da prévia) e insumo comprado; nova aba.
10. Sair por "Voltar", pelo menu e pelo histórico com alterações: pergunta; "Continuar editando" fica; "Descartar" vai ao destino pedido.
11. Sem alterações, ou logo depois de salvar: sai direto. `beforeunload` só com alterações.
12. Copiar prato: campos preenchidos, nome "Cópia de…", nada enviado até salvar.
13. Copiar preparo: sem estoque, com validade. Categoria inativa: vazia.
14. Copiar prato de 4 porções: aviso com link. Id inválido: não encontrada.
15. Aviso de porções e texto do rendimento antigo com as frases novas.
