# Inventory 64 — "Trocar unidade de medida": campos e conferência das fichas (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-23) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Inventory 63](./SPEC-63-UNIT-CHANGE-ROUTES-INVENTORY.md) |
| Bloqueia     | — |
| Referência   | [Acordo da unidade e do custo](../../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md) decisões 24 a 26, 29, 30, 32 e 42. Sem frame no Figma |

> **Revisão 1 (2026-12-23) — implementação:**
> 1. Arquivos de apoio: `components/UnitChangeQuantityField.vue` (o campo de quantidade, usado nas duas telas) e `components/unit-change.fixtures.ts`.
> 2. **Conferência vencida (§7.5):** com o mesmo saldo, a tela 2 fica e a prévia é refeita. Com saldo diferente, volta à tela 1, porque a pergunta "10 kg equivalem a quantas" já é outra. `UNIT_CHANGE_RECIPE_INVALID` é tratado como conferência vencida.
> 3. Mudar a unidade limpa a quantidade; mudar a conversão limpa as correções das fichas, que eram para outra proporção.
> 4. **Insumo antigo:** os cartões de fardos e de fornecedores somem inteiros. Na rota da troca, ele mostra o aviso e o botão "Abrir insumo novo".
> 5. Histórico do insumo com as linhas "Situação: Ativo → Inativo" e "Substituído por um insumo na unidade nova"; origem do preço de fornecedor "Troca de unidade".
> 6. O botão de estorno some por `is_reversible` da API (Inventory 62, Revisão 1).
> 7. **Achado no navegador:** o link entre o antigo e o novo mantém a página aberta e só muda o id. O aviso da troca e a página do histórico passavam para o outro insumo, e o formulário ficava com o nome de antes. A página agora recomeça quando muda o insumo ou quando ele é trocado.

---

## 1. Objetivo

O admin troca a unidade em duas telas: um aviso curto com os campos, e a conferência das fichas. Ele entende antes de confirmar que nasce um insumo novo, que o antigo fica travado e que não há desfazer.

## 2. Escopo

**Dentro do escopo**
- As duas telas, na mesma rota.
- Página do insumo antigo travada, com o caminho para o novo.
- Pedido para cadastrar os fardos de novo.
- Tipo "Troca de unidade" no histórico.
- Remoção da tela "Trocar unidade base".

**Fora do escopo**
- Frame no Figma: nenhum mostra esta tela. Usa só componentes de `shared/components`, no padrão da tela que sai.

## 3. Inventário do Figma

Nenhum. Referência visual: `BaseUnitChangeView` atual (cabeçalho, `BaseCard`, rodapé) e `BaseActionBar`.

## 4. Arquivos afetados

Em `frontend/src/features/inventory/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `views/UnitChangeView.vue` (com `.test.ts` e `.stories.ts`) | criar | A página; guarda em qual das duas telas está |
| `components/UnitChangeForm.vue`, `UnitChangeReview.vue`, `UnitChangeRecipesTable.vue` (com testes e stories) | criar | Tela 1, tela 2 e a tabela |
| `composables/useUnitChange.ts` (com teste) | criar | Prévia com espera de digitação e confirmação |
| `schemas/unit-change.schema.ts` (com teste) | criar | Formulário e respostas |
| `views/BaseUnitChangeView.*`, `composables/useBaseUnitChange.ts`, `schemas/base-unit-change.schema.ts` | remover | Substituídos (decisão 41) |
| `route.ts`, `constants.ts`, `service.ts`, `types.ts` e testes | alterar | Rota, textos e chamadas |
| `components/ItemActionsButton.vue`, `views/ItemDetailView.vue` | alterar | §7.3 e 7.4 |
| `schemas/item-edit.schema.test.ts`, fixtures, `README.md` | alterar | Referências ao que saiu |

Em `frontend/src/features/movements/`: `schemas/movement.schema.ts`, `types.ts`, `constants.ts`, `utils.ts`, `components/MovementDetailsDrawer.vue` e testes: tipo `unit_change`.

## 5. Rota e navegação

| Antes | Depois |
|-------|--------|
| `insumos/:itemId/unidade-base`, `estoque-insumo-unidade-base`, admin e estoquista | `insumos/:itemId/trocar-unidade`, `estoque-insumo-trocar-unidade`, `UNIT_CHANGE_ROUTE_NAME`, `roles: ['admin']`, título "Trocar unidade de medida" |

A segunda tela não tem rota própria: recarregar a página volta à primeira. "Voltar" na conferência mantém o que foi digitado.

## 6. Dados

- **Prévia:** `POST .../unit-change/preview` por `useMutation`, 400 ms depois da última tecla válida. Resposta de um pedido antigo é descartada.
- **Confirmação:** `POST .../unit-change` com o `review_token` da prévia mostrada e só as quantidades mudadas.
- **Depois do sucesso:** invalida `inventory`, `recipes`, `purchasing`, `production` e `stock-count`.
- Todo valor vem da API. A tela não converte nem calcula custo.

## 7. Componentes, ações e textos

### 7.1. Tela 1 — campos

Título "Trocar unidade de medida"; abaixo, "{nome} · hoje em {unidade}".

`BaseAlert` neutro:

> **A troca cria um insumo novo e trava o atual.** O estoque, as fichas e as compras em aberto passam para o novo. O atual fica só para consulta, e **não dá para desfazer**. Lançamentos e contagens feitos antes não poderão mais ser estornados.

| Campo | Texto |
|-------|-------|
| Unidade nova | "Nova unidade de medida". Só unidades de outra grandeza. Ajuda: "Só compra por caixa ou pacote? Não troque a unidade: cadastre um fardo." |
| Com saldo | "{10 kg} de {Queijo} equivalem a quantas/quantos {unidades}?" |
| Sem saldo | "1 {unidade nova} de {Queijo} equivale a quanto?" (quantidade e unidade da grandeza atual) |

Com a prévia, abaixo do campo:

> 1 un = 200 g · R$ 10,00 por un · Valor do estoque: R$ 500,00 (não muda)

E, com saldo:

> **Confira: 1 un tem mesmo 200 g?** Se não, corrija a quantidade acima. Diferença entre o sistema e a prateleira se acerta na contagem.

Com `is_exact` falso, "cerca de 333 g" no lugar de "333 g".

Bloqueios: um `BaseAlert` de perigo com as mensagens da API, uma por linha. O botão "Conferir fichas" (`BaseActionBar`) fica desligado sem prévia válida. Sem ficha, o botão é "Conferir troca".

### 7.2. Tela 2 — conferência

Título "Confira antes de trocar". Resumo em uma linha: "10 kg → 50 un · R$ 50,00/kg → R$ 10,00/un · R$ 500,00".

**Fichas** (`UnitChangeRecipesTable`, sobre `BaseTable`):

| Coluna | Conteúdo |
|--------|----------|
| Ficha | Nome e código; "Inativa" quando for |
| Hoje | "0,200 kg" · custo |
| Nova quantidade | `BaseDecimalInput` com a unidade nova; rótulo acessível "Nova quantidade em {ficha}" |
| Custo novo | Custo e, com desvio de 5% ou mais, `BaseBadge` "+66,7%" |

- `is_zero`: campo vazio, com o erro "A quantidade ficou zerada. Informe a nova." Bloqueia a confirmação e recebe o foco.
- Quantidade mudada pela pessoa: o custo novo some e entra "Calculado ao trocar". A tela não faz a conta.
- Com desvio em alguma ficha, acima da tabela: "N fichas mudaram de custo por causa do arredondamento. Confira se a quantidade faz sentido."
- Sem ficha: "Nenhuma ficha usa este insumo."

**O que mais acontece** (lista; só as linhas que se aplicam):
- "O insumo atual vira {nome antigo}, sem SKU."
- "2 compras em aberto, 1 lista de compra, 1 grupo de contagem, 1 contagem aberta e 3 ordens de produção passam para o novo."
- "Preços: {fornecedor}, de R$ 50,00/kg para R$ 10,00/un."
- "Os fardos não passam: {nomes}. Cadastre de novo no insumo novo."

`BasePasswordInput` "Sua senha" e os botões "Voltar" e "Trocar unidade".

### 7.3. Depois da troca e página do insumo novo

- Vai para o detalhe do insumo **novo** com o aviso "Unidade de {nome} trocada para {unidade}."
- Com `previous_packages`: `BaseAlert` "Os fardos não passaram para a unidade nova: {nomes}. Cadastre os que ainda usa." e o botão "Cadastrar fardo", que abre o cadastro de fardo que a página já tem. O aviso some quando houver um fardo ativo.
- Com `replaces`: linha "Substituiu {nome antigo}", com link.

### 7.4. Insumo antigo

Com `replaced_by`: `BaseAlert` no topo, "Este insumo foi substituído por {nome} ({unidade}) e fica só para consulta.", com o link "Abrir {nome}". Somem o menu "Ações", a edição, os fardos, os fornecedores editáveis e o botão de estorno. O histórico continua.

O menu "Ações" dos outros insumos ganha "Trocar unidade de medida" para o admin, em insumo comprado e ativo, com ou sem movimentação. `MOVEMENTS_ONLY_DEACTIVATE` passa a "Insumos com movimentações não podem ser excluídos." e `UNIT_CHANGE_HINT`, a "Para mudar de grandeza (por exemplo, de kg para unidades), use Ações › Trocar unidade de medida.", só para o admin.

### 7.5. Erros da confirmação

| Código | Comportamento |
|--------|---------------|
| `INVALID_PASSWORD` | Erro no campo da senha; o resto fica |
| `UNIT_CHANGE_REVIEW_STALE`, `UNIT_CHANGE_QUANTITY_MISMATCH` | Aviso com a mensagem e prévia nova. As quantidades que a pessoa digitou ficam, se a ficha ainda existe |
| `UNIT_CHANGE_BLOCKED` | Volta à tela 1 com os bloqueios |
| `UNIT_CHANGE_ZERO_QUANTITY` | Aviso e foco na ficha |
| `ITEM_REPLACED` | Aviso com link para o insumo novo |
| `UNIT_CHANGE_BUSY`, rede | Aviso; "Trocar unidade" tenta de novo com o mesmo token |

### 7.6. Histórico

`unit_change`: rótulo "Troca de unidade", com quantidade e valor com sinal, opção no filtro de tipo e sem botão de estorno.

## 8. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Duas telas, sem diálogo de confirmação por cima | Pedido do usuário; a senha na segunda tela já é a confirmação |
| D2 | Destaque a partir de 5% | Abaixo disso é arredondamento sem efeito prático no preço da ficha |
| D3 | A tela não recalcula o custo da quantidade corrigida | Duas contas do mesmo valor podem divergir; a API é a única |
| D4 | O aviso de fardos fica na página do insumo, não numa terceira etapa | Continua lá se a pessoa sair e voltar depois |

## 9. Ajustes em outras specs

Notas de revisão na [Inventory 08](./SPEC-08-FRONT-ITEM-DETAIL-INVENTORY.md) (rota e textos) e na [Transactions 24](../../transactions/completed/SPEC-24-FRONT-COST-ADJUSTMENT-TRANSACTIONS.md) (tipo novo).

## 10. Critérios de aceite

- [x] O fluxo inteiro cabe em duas telas, também em 390 px de largura.
- [x] Nenhuma conta de conversão ou custo no frontend.
- [x] Insumo antigo sem nenhuma ação de escrita à vista.
- [x] Nenhuma referência a `unidade-base` em `src/`.
- [x] `npm run test`, lint e `npx vue-tsc --noEmit -p tsconfig.app.json` verdes.
- [x] Conferido no navegador (skill `verify`): trocar um insumo com ficha, compra e grupo; abrir o antigo; cadastrar o fardo; ver o CMV.

## 11. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 1 | `unit-change.schema.test.ts` | Vírgula, zero, negativo, casas demais, un com 3 casas | Lê ou recusa como nos outros campos |
| 2 | `UnitChangeForm.test.ts` | Com e sem saldo | Pergunta certa da §7.1 |
| 3 | idem | Unidades oferecidas | Só de outra grandeza |
| 4 | idem | Prévia com exata e com arredondada | "1 un = 200 g"; "cerca de 333 g" |
| 5 | idem | Bloqueio | Mensagens da API; botão desligado |
| 6 | `useUnitChange.test.ts` | Duas digitações rápidas; resposta fora de ordem | Um pedido; vale a última |
| 7 | `UnitChangeRecipesTable.test.ts` | Desvio de 4,9% e de 5% | Sem e com destaque |
| 8 | idem | `is_zero` | Campo vazio com erro; confirmação bloqueada com foco |
| 9 | idem | Quantidade corrigida | "Calculado ao trocar"; só ela no corpo |
| 10 | `UnitChangeReview.test.ts` | Contagens zero e plural | Só as linhas que se aplicam; singular e plural certos |
| 11 | `UnitChangeView.test.ts` | Voltar e avançar | Valores digitados mantidos |
| 12 | idem | Cada erro da §7.5 | Comportamento da tabela |
| 13 | idem | Duplo clique em "Trocar unidade" | Um pedido |
| 14 | idem | Sucesso | Vai para o novo, com o aviso |
| 15 | `ItemDetailView.test.ts` | Antigo; novo com e sem `previous_packages` | §7.3 e §7.4 |
| 16 | `ItemActionsButton` (no `ItemDetailView.test.ts`) | Admin, estoquista, insumo produzido, inativo | Ação só para o admin em comprado e ativo |
| 17 | `route.test.ts` | Estoquista e cozinheiro na rota | Barrados |
| 18 | movimentações: schema, filtro e painel | `unit_change` | Rótulo, sinal, sem estorno |
