# Sales 38 — Resultado do lançamento na mesma página

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Sales 37](./completed/SPEC-37-FRONT-ONE-PAGE-POSTING-SALES.md) |
| Bloqueia     | — |
| Referência   | [Acordo](../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) decisão **247**. Sem frame no Figma. Referência: `RecipeImportResult.vue` |

---

## 1. Objetivo

Depois de lançar, a página diz o que entrou, o que ficou para resolver e onde ver o lançamento.

## 2. Escopo

**Dentro do escopo:** a fase de resultado. **Fora do escopo:** guardar o resultado ao recarregar (o lançamento está no histórico); dias faltantes antigos (Sales 41).

## 3. Inventário do Figma

Não há frame. Mesmo desenho do resultado das fichas: cartão com ícone verde e dois botões, e a lista "O que falta completar".

## 4. Estrutura de arquivos

Em `frontend/src/features/sales/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `components/PostingResult.vue` + teste | criar | §6 |
| `composables/useNewPosting.ts`, `useConfirmPosting.ts` | alterar | Fase `result`; guarda a resposta; sem navegar |
| `views/NewPostingView.vue` + teste e stories | alterar | Mostra o resultado no lugar do envio e da conferência |
| `views/PostingDetailView.vue` + teste | alterar | Sai o aviso por `state.confirmed` |

## 5. Contrato consumido

A resposta `201` de `POST /postings` (`PostingOut`) e a última conferência, para o que ficou pendente. Nenhuma chamada nova, menos confirmar (Sales 32 e 29).

## 6. Tela e textos

**Cartão:** "Vendas de 21/12 a 30/12 lançadas" (um dia: "Vendas de 30/12 lançadas") · "Lançamento VD-2026-012: R$ 6.265,09 de faturamento e R$ 2.104,30 de consumo esperado. O estoque não mudou." Sem valor: "Lançamento VD-2026-012, sem faturamento, com R$ 2.104,30 de consumo esperado. O estoque não mudou." Botões: "Lançar outro período" (volta ao envio, com o período sugerido de novo) e **"Ver lançamento"**.

**"Para resolver"**, só se houver algo · "As vendas já estão lançadas. Estes pontos deixam o faturamento e o consumo certos."

| Origem | Título | Texto | Ação |
|--------|--------|-------|------|
| Faturamento a confirmar | "O faturamento está sem {n} produtos" | "Confirme se eles são vendidos sem valor." | "O faturamento está certo" (confirma ali) |
| Período repetido não declarado | "{dias} também estão no lançamento {código}" | "Se for a mesma venda, cancele um dos dois." | "São vendas diferentes" (confirma ali) |
| Insumos sem custo | "{n} insumos estão sem custo" | "{nomes}. O consumo deles entrou como zero." | "Abrir insumo" (um) ou nenhuma |
| Linhas não lidas | "{n} linhas do relatório não foram lidas" | "Corrija o arquivo, cancele este lançamento e envie de novo." | "Ver linhas" |

Mais de 3 pares repetidos: 3 e "e mais {n}. Veja no lançamento." Ponto resolvido some da lista, com o aviso flutuante "Faturamento confirmado." ou "Confirmado: são vendas diferentes."

Singular: "O faturamento está sem 1 produto", "1 insumo está sem custo", "1 linha do relatório não foi lida".

## 7. Ações e erros

Os mesmos códigos e textos da Sales 32 §9 e da Sales 29 §9, no ponto da lista. A falha não tira o ponto.

## 8. Larguras e acessibilidade

1280 e 768 px: texto à esquerda, ação à direita. 390 px: ação embaixo, na largura toda; botões do cartão empilhados, "Ver lançamento" em cima. Foco no título ao abrir; página volta ao topo; a lista é `<ul>`; ao resolver, o foco vai para o próximo ponto ou para o título.

## 9. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Resolver ali mesmo | O detalhe tem os mesmos botões, mas a pessoa acabou de ver os dados |
| D2 | Recarregar volta ao envio vazio | O lançamento está no histórico, com as mesmas pendências |

## 10. Critérios de aceite

- [ ] Faturamento e consumo do resultado são os da resposta gravada, não os da conferência.
- [ ] Sem pendência, a lista não aparece.
- [ ] Voltar do navegador depois do resultado não relança.
- [ ] axe sem violações; `test`, `lint` e `vue-tsc` verdes.

## 11. Casos de teste

| # | Caso |
|---|------|
| 01 | Resultado completo, com e sem valor, de um dia e de vários, por arquivo e manual |
| 02 | Cada origem, no singular e no plural |
| 03 | Confirmar faturamento e par: ponto some, foco, consultas invalidadas |
| 04 | Falha ao confirmar: ponto fica, com a mensagem |
| 05 | "Lançar outro período": envio vazio, período sugerido novo, registro manual do outro modo intacto |
| 06 | Detalhe sem o aviso antigo de confirmação |
