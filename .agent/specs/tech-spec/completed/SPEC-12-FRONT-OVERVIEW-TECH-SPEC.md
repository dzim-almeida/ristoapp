# Tech-spec 12 — Visão geral e tip do teto do prazo (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-10) — revisão 1 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Tech-spec 10, Tech-spec 11 (concluídas) |
| Bloqueia     | — |
| Referência   | [acordo da revisão](../../../docs/production/ACORDO-REVISAO.md) decisões R5 e R6 · PDF `ESTOQUE_onlinenotepad.io.pdf` (removido do repositório) seção "Fichas técnicas" |

> **Revisão 1 (2026-11-10), implementação:** os cards são os da Visão Geral de Fichas (`RecipesSummaryCards.vue`), não o `FinalDishFinancials.vue` da §3. O segundo card passou de "CMV médio do cardápio" para **"CMV do cardápio"**; o terceiro, de "Lucro médio operacional" para **"Lucro líquido unitário"** (P2), com o sufixo "/ porção, em média" (o número é a média dos pratos). Nada foi removido: não havia card duplicado. O aviso do teto continua um `BaseAlert` (não há `BaseTip`, UI 10 revisão 1), com o texto "As fichas podem usar um prazo diferente do padrão. O teto é opcional: com ele, o prazo de nenhuma ficha passa desse limite." (o prazo igual ao teto é aceito, por isso não "sempre menor").

> **Revisão 2 (2026-12-30), [Tech-spec 36](./SPEC-36-FRONT-LIST-TECH-SPEC.md):** os cards passam a "CMV médio dos pratos" e "Lucro médio por prato", sem o sufixo "/ porção, em média", com a legenda das fichas de custo incompleto que ficaram fora.

## 1. Objetivo

Corrigir o texto e a composição da visão geral das fichas e o tip dos modos de conservação (R5, R6): o segundo card se chama "CMV do cardápio", o "Lucro médio" deixa de confundir, e o tip do teto do prazo explica a regra.

## 2. Escopo

**Dentro:** nome do segundo card da visão geral ("CMV do cardápio"); "Lucro médio" deixa de ser item separado, substituto "Lucro líquido unitário" (R5, P2); texto do tip do teto do prazo no formulário de modo de conservação (R6); remoção do aviso antigo do teto (`ConservationModeFormDialog.vue`, linha ~259).

**Fora:** cálculo de CMV e de lucro (fórmulas não mudam); card de CMV por período (acordo §7); refatoração da régua de composição (Tech-spec 14 e UI 10).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/recipes/components/FinalDishFinancials.vue` | alterar | Título do segundo card "CMV do cardápio"; "Lucro médio" removido; "Lucro líquido unitário" (linha ~179) é o indicador de lucro |
| `frontend/src/features/recipes/components/ConservationModeFormDialog.vue` | alterar | Tip do "Teto do prazo" (campo na linha ~229) e remoção do `BaseAlert` da linha ~259 |
| `frontend/src/features/recipes/**/*.spec.ts` | alterar | Asserts de títulos e do tip |

A localização exata do "Lucro médio" não foi confirmada (o grep de `Lucro médio` no `frontend/src` não achou ocorrência). Antes de implementar, confirmar o componente da visão geral (grep em `features/recipes` por "Lucro" e "CMV"); se o card estiver em outro arquivo, esta tabela é atualizada na implementação, sem mudar o escopo.

## 4. Contrato consumido

Sem mudança: a visão geral usa os campos do endpoint de finanças da ficha (`cmv_percent`, `profit`, `margin_percent`). Schemas: sem alteração.

## 6. Especificação técnica

- **6.1. Card de CMV (R5):** o segundo card usa o título "CMV do cardápio" e mostra `cmv_percent` como hoje, na caixa dos demais cards (`text-2xs` em caixa-alta, como "Lucro líquido unitário").
- **6.2. Lucro (R5):** o card "Lucro médio" sai; "Lucro líquido unitário" é o único indicador de lucro da visão geral. Se já houver "Lucro líquido unitário" em outro card, o duplicado sai.
- **6.3. Tip do teto do prazo (R6):** abaixo do campo "Teto do prazo": "As fichas aceitam prazos diferentes do padrão, mas com teto a ficha sempre deve ter um prazo menor." O tip usa o componente de UI 10 (`variant="inline"` quando couber em uma linha). Remover o `BaseAlert` com "Com teto, nenhuma ficha aceita prazo maior neste modo." (o PDF pede um tip melhor; o aviso repetia a regra).

## 7. Decisões desta spec

1. Substituto de "Lucro médio" é "Lucro líquido unitário" (R5, P2): já existe na ficha, com o mesmo significado.
2. Texto do tip é o do PDF, sem alteração de sentido (R6).

## 8. Ajustes em outras specs

- UI 10 entrega o componente de tip usado em 6.3.


## 9. Critérios de aceite

- [ ] O segundo card da visão geral se chama "CMV do cardápio".
- [ ] O card "Lucro médio" não aparece; "Lucro líquido unitário" aparece uma vez.
- [ ] O tip do teto do prazo mostra o texto de 6.3.
- [ ] O aviso antigo do teto não aparece mais.
- [ ] Testes de §10 passam; `vue-tsc` e lint limpos ao fim da rodada.
- [ ] Verificação no navegador (skill `verify`) na visão geral e no formulário de modo.

## 10. Casos de teste

`FinalDishFinancials.spec.ts`
1. O título do segundo card é "CMV do cardápio".
2. "Lucro médio" não aparece; "Lucro líquido unitário" aparece uma vez.

`ConservationModeFormDialog.spec.ts`
3. Com o campo "Teto do prazo" visível, o tip de 6.3 aparece.
4. O aviso antigo do teto não aparece.

**Testes existentes a revisar:** asserts de títulos antigos em `recipes` (grep por "Lucro médio" e "Com teto").
