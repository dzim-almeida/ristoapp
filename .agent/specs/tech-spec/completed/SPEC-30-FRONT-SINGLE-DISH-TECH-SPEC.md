# Tech-spec 30 — Aviso na ficha do prato com mais de 1 porção (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Tech-spec 28](./SPEC-28-SINGLE-DISH-CONVERSION-TECH-SPEC.md) |
| Bloqueia     | — |
| Referência   | [Acordo da importação](../../../docs/tech-spec/ACORDO-IMPORTACAO.md) decisões 7 e 35; [Figma](../../../docs/tech-spec/figma/LINKS.md) Ficha do prato 08 (`2271:6030`) e 09 (`2271:6194`) |

> **Revisão 1 (2026-12-30) — implementação:**
> - **Falha na prévia:** o diálogo mostra a mensagem com "Tentar de novo", porque sem a prévia não há o que confirmar.
> - "Gastos adicionais" também aparece quando só o "Depois" tem valor, que é o caso de "Outros valores" somado.
> - **Defeito antigo corrigido em `RecipeFormView.vue`:** com a ficha já em cache, `startFrom` usava `costing` antes de ele existir e o console mostrava erro. O teste foi acrescentado.
> - O `BaseDialog` traz o "X" de fechar, que o frame 09 não tem. Ficou o padrão do sistema.

> **Revisão 2 (2026-12-30) — [verificação](../../../docs/tech-spec/VERIFICACAO-IMPORTACAO.md), achado 2:** ao terminar a conversão, ou quando a ficha mudou, o foco vai para o título da ficha.

> **Revisão 4 (2026-12-31), [Tech-spec 37](./SPEC-37-FRONT-FORM-TECH-SPEC.md) §6.7:** com a Sales 24, o aviso diz que custo, CMV e consumo esperado dividem a ficha pelas porções.

> **Revisão 3 (2026-12-30), [Tech-spec 38](./SPEC-38-FRONT-DETAIL-TECH-SPEC.md) e [Tech-spec 37](./SPEC-37-FRONT-FORM-TECH-SPEC.md):** o aviso e o diálogo aparecem também no detalhe da ficha, que é o que `ficha-tecnica` abre; o formulário fica em `ficha-tecnica-editar`. O cozinheiro lê o detalhe, sem o aviso. O texto diz "a ficha inteira". As frases da Tech-spec 37 §6.7 entram com a Sales 24, da `feat/dashboard`.

---

## 1. Objetivo

Na ficha de um prato gravado com mais de 1 porção, avisar e deixar a pessoa escolher: dividir por N ou dizer que as quantidades já são de 1 prato.

## 2. Escopo

**Dentro do escopo**
- Aviso no topo da ficha, diálogo com "Hoje" e "Depois" e as duas ações.
- Correção do texto do rendimento antigo, que hoje diz que ele é "só registro".

**Fora do escopo**
- Aviso na lista de fichas e conversão em lote.
- Prato de **1** porção com rendimento antigo diferente de 1 `un`: o aviso não aparece e o rendimento continua como está (§7, D4).

## 3. Inventário do Figma

| Frame | Vale | Ilustrativo |
|-------|------|-------------|
| 08 | O aviso, os textos e os dois botões | A tabela "Insumos da ficha" e o cabeçalho: vale o formulário atual |
| 09 | O diálogo inteiro | O fundo |

Sem frame: a confirmação de "Já são de 1 prato" (§6.2).

## 4. Estrutura de arquivos

Em `frontend/src/features/recipes/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `service.ts` | alterar | `previewSingleDish` e `applySingleDish` |
| `schemas/single-dish.schema.ts` | criar | Resposta da prévia |
| `types.ts` | alterar | `SingleDishMode`, `SingleDishPreview` |
| `composables/useSingleDish.ts` | criar | Diálogo, prévia, aplicação e erros |
| `components/SingleDishNotice.vue` | criar | O aviso |
| `components/SingleDishDialog.vue` | criar | O diálogo dos dois modos |
| `components/RecipeDataSection.vue` | alterar | Texto do rendimento antigo (§6.3) |
| `views/RecipeFormView.vue` | alterar | Monta o aviso e recomeça o formulário |
| `views/RecipeFormView.stories.ts` | alterar | Aviso, dividir e manter |
| `components/SingleDishDialog.test.ts` | criar | Casos 6 a 11 |
| `views/RecipeFormView.test.ts`, `service.test.ts`, `components/components.test.ts` | alterar | Os outros casos; o texto esperado em `components.test.ts:730` muda |
| `README.md` | alterar | Arquivos novos |

## 5. Contrato consumido

`POST /recipes/recipes/{id}/single-dish/preview` e `POST /recipes/recipes/{id}/single-dish` (Tech-spec 28 §4), com `{ mode, portions, merge_other_fees }`. `portions` é o da ficha carregada.

## 6. Especificação técnica

### 6.1. Aviso

Acima do formulário, na edição de um prato com `portions` maior que 1, para quem edita. O cozinheiro e o aparelho não veem.

- Título: "Esta ficha está com 4 porções".
- Rendimento gravado de 1 `un`: "Cada venda conta a receita inteira, e o consumo esperado sai 4 vezes maior. As quantidades abaixo são de 4 pratos ou de 1?"
- Outro rendimento: "Agora toda ficha de prato é de 1 prato. As quantidades abaixo são de 4 pratos ou de 1?" Nesse caso o consumo esperado não sai 4 vezes maior (Tech-spec 28 §7).
- Botões: "São de 4: dividir por 4" (primário) e "Já são de 1 prato".

Com alterações não salvas no formulário, os dois ficam desabilitados, com "Salve ou descarte as alterações antes de responder."

### 6.2. Diálogo

`BaseDialog`. A prévia é pedida ao abrir; enquanto carrega, esqueleto e botão travado.

| | Dividir | Manter |
|---|---|---|
| Título | Dividir a ficha por 4? | As quantidades já são de 1 prato? |
| Texto | A ficha passa a ser de 1 prato. O custo e o preço de cada prato não mudam. | A ficha passa a ser de 1 prato, com as mesmas quantidades. O custo de cada prato deixa de ser dividido por 4. |
| Linhas | Insumos, Mão de obra, Gastos adicionais e Custo de 1 prato | Só "Custo de 1 prato" |
| Botão | Dividir por 4 | Confirmar |

- Colunas "Hoje" e "Depois". Mão de obra e gastos só aparecem com valor.
- No dividir, se o custo mudar por arredondamento, o texto vira "A ficha passa a ser de 1 prato. O preço não muda, e o custo muda só por arredondamento."
- **Outros valores** acima de zero: caixa já marcada, "Somar “Outros valores” (R$ 3,00) aos gastos adicionais. O custo total continua o mesmo." Mudar a caixa pede a prévia de novo.
- Nota: "O consumo esperado das vendas já lançadas não é recalculado."
- "Cancelar" fecha sem gravar.

**Depois de aplicar:** fecha, o formulário recomeça da ficha devolvida (`startFrom`), aviso "Ficha dividida por 4." ou "Ficha corrigida para 1 prato." e `recipeKeys.all` é invalidada.

| Código | Tela |
|--------|------|
| `RECIPE_PORTIONS_CHANGED` | Fecha, recarrega a ficha, recomeça o formulário e mostra a mensagem da API |
| `SINGLE_DISH_QUANTITY_ZERO` | Mensagem no diálogo, botão travado |
| `RECIPE_NOT_FOUND` | A página de ficha não encontrada |
| Outros | Mensagem no diálogo; pode tentar de novo |

### 6.3. Rendimento antigo

Em `RecipeDataSection.vue`, com rendimento gravado diferente de 1 `un`:

"Este prato foi cadastrado com rendimento de {x}. Ele não entra no custo, mas divide o consumo esperado das vendas."

Abaixo de 640 px o diálogo ocupa a largura da tela menos as margens, que é o que o `BaseDialog` já faz; os botões do aviso ficam um embaixo do outro.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | "Já são de 1 prato" também confirma, mostrando o custo antes e depois | O custo por prato sobe N vezes; quem clicou por engano não teria como voltar pela tela |
| D2 | Alterações não salvas travam as ações | A conversão é feita sobre a ficha gravada; o que foi digitado se perderia |
| D3 | A tela não faz conta | A prévia e a gravação usam o mesmo cálculo do servidor (Tech-spec 28 D1) |
| D4 | Só `portions` maior que 1 mostra o aviso | É o que a decisão 7 pede. O caso de 1 porção com rendimento antigo fica registrado no acordo §7 |

## 8. Ajustes em outras specs

[Tech-spec 14](./SPEC-14-FRONT-DISH-COMPOSITION-TECH-SPEC.md): nota de revisão com o texto do §6.3.

## 9. Critérios de aceite

- [x] Aviso e diálogo conferem com os frames em 1280 px.
- [x] Os valores de "Depois" são os que a ficha mostra ao terminar.
- [x] Depois da conversão o aviso some e "Salvar" sem mudança não desfaz nada.
- [x] Em 390 px, aviso e diálogo cabem sem rolar para o lado.
- [x] axe sem violações nas stories novas.
- [x] Skill `verify`: um prato de 4 porções dividido e outro mantido.
- [x] Vitest, lint e `vue-tsc -p tsconfig.app.json` verdes.

## 10. Casos de teste

**`RecipeFormView.test.ts`**

1. Prato de 4 porções: aviso com título, texto e botões; de 1 porção, produção e ficha nova, sem aviso.
2. Rendimento antigo diferente de 1 `un`: o segundo texto.
3. Cozinheiro e aparelho: sem aviso.
4. Formulário alterado: botões travados e o motivo.
5. Depois de aplicar: formulário com a ficha devolvida, aviso de sucesso, sem o aviso de porções.

**`SingleDishDialog.test.ts`**

6. Dividir: linhas, unidades diferentes antes e depois, custo e nota.
7. Manter: só o custo de 1 prato.
8. Outros valores: caixa marcada; desmarcar pede nova prévia com `merge_other_fees` falso; sem outros valores, sem caixa.
9. Custo que muda centavos: o texto de arredondamento.
10. `RECIPE_PORTIONS_CHANGED`, `SINGLE_DISH_QUANTITY_ZERO`, `RECIPE_NOT_FOUND` e falha de rede.
11. Cancelar não chama a aplicação; aplicando, o diálogo não fecha.

**`service.test.ts` e `components.test.ts`**

12. Corpo das duas chamadas e resposta validada.
13. Texto novo do rendimento antigo.
