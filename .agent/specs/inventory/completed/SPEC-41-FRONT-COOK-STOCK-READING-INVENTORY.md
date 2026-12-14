# Inventory 41 — Estoque do cozinheiro só com nome e unidade, e leitura no app sem quantidade nem devolução (tela)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Inventory 38, Inventory 39 |
| Bloqueia     | Transactions 21 |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 122 (revista), 151, 152, 159 e 160 (Revisão 7); [ADR-003](../../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.4 e §2.6; frames I01, I02, D08 e D09 em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md); Inventory 32 e 34 (concluídas) |


> **Revisão (2026-12-12) — Inventory 49:** a categoria obrigatória do insumo foi substituída por grupo obrigatório e categoria opcional: a lista e o detalhe do cozinheiro mostram Grupo e Categoria (que pode estar vazia). Ver [Inventory 49](./SPEC-49-FRONT-ITEM-GROUP-FIELDS-INVENTORY.md).

> **Revisão 1 (2026-12-07) — implementação:** (1) **Aparelho mantém devolução e sobra até a Operational 13**, por decisão do usuário (2026-12-07, opção B): `DeviceLabelReadingDialog.vue`, os três painéis `LabelReturnPanel`, `LabelLeftoverPanel` e `LabelWholeLotPanel` e o `useDeviceLabelReading` continuam; só foram adaptados para compilar com o contrato novo (`remainingOf`, `canReturnUse` e `canLabelLeftoverUse` em `label-reading.ts`, que são aproximações do cliente, a API decide; e o passo de quantidade do pote do aparelho volta a valer para `portioning === 'whole'`). A remoção fica para a Operational 13. (2) **Autorizado pelo usuário** (2026-12-07): `label.schema.ts`, `device/service.ts`, `schemas/label-batch.schema.ts` e `device/useDeviceLabelReading.ts` mudaram só para parsear o contrato da Inventory 38 (sem os seis campos do §8). (3) **Figma:** I01 e I02 só têm a versão do admin (não existe frame do cozinheiro); D08 e D09 ainda têm "Sobra" e "Desfazer" em cada leitura e "Digitar código" para todos, e a versão do cozinheiro dessas telas segue a spec. Os textos novos da spec (§10.3) estão aplicados no app. (4) **Lista e detalhe do cozinheiro:** o nome continua como link para o detalhe (Inventory 08 §9.8); o aviso da última contagem (`LastCountBanner`) e os cartões não aparecem para ele, e o filtro de nível sai. (5) **Descarte:** a justificativa (10 a 500 caracteres) vale no descarte pelo diálogo de leitura. O "Descartar lote" da tela de Lotes e Validade continua sem justificativa, e isso é de outra sessão (`discardLot` não mudou). (6) **Leitura no app:** sem "Desfazer" (o estorno é do admin, Production 23).

## 1. Objetivo

1. O cozinheiro **volta a ver o Estoque no app**, só com **nome, unidade e categoria** (159, revê a 122): sem saldo, nível, custo nem ações.
2. A **leitura de etiqueta no app** (admin e estoquista) fica **sem quantidade, sem devolução e sem sobra** (151): ler a porção ou o pote é baixa total.
3. Sai do Estoque o "Declarar perda" do app (Inventory 32): a perda do admin e do estoquista é a "Perda" de Movimentações (Transactions 21), e a do cozinheiro é no aparelho (Operational 13).

## 2. Escopo

**Dentro do escopo**
- Rota `estoque` aberta ao cozinheiro, com a lista e o detalhe em modo consulta (§10.1, §10.2).
- `LabelReadingDialog` sem os painéis de quantidade, devolução e sobra; o descarte do vencido pede justificativa (§10.3).
- Saem "Declarar perda" do menu do insumo e do botão do Estoque.

**Fora do escopo**
- Estorno da leitura pelo admin: no detalhe do lote (Production 23).
- Código digitado só para o admin: Inventory 42.
- Aparelho: Operational 13.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/inventory/route.ts` | alterar | Papéis de §6 |
| `frontend/src/features/inventory/views/InventoryView.vue` | alterar | Modo consulta para o cozinheiro (§10.1); sai o "Declarar perda" |
| `frontend/src/features/inventory/views/ItemDetailView.vue` | alterar | Modo consulta (§10.2); sai o "Declarar perda" |
| `frontend/src/features/inventory/components/InventoryItemsTable.vue` | alterar | Colunas do cozinheiro: nome, unidade, categoria |
| `frontend/src/features/inventory/components/ItemActionsMenu.vue`, `ItemActionsButton.vue` | alterar | Sai "Declarar perda" |
| `frontend/src/features/inventory/components/LabelReadingDialog.vue`, `LabelReadList.vue` | alterar | Sem quantidade, devolução e sobra (§10.3) |
| `frontend/src/features/inventory/components/LabelReturnPanel.vue`, `LabelLeftoverPanel.vue`, `LabelWholeLotPanel.vue` | remover | Painéis da devolução, da sobra e da quantidade do pote |
| `frontend/src/features/inventory/components/LabelDiscardPanel.vue` | alterar | Justificativa obrigatória (163) |
| `frontend/src/features/inventory/composables/useLabelReading.ts`, `label-reading.ts`, `label-reading.fixtures.ts` | alterar | Sem `quantity`, `return`, `leftover` e `corrects_use_id` |
| `frontend/src/features/inventory/service.ts`, `schemas/`, `types.ts` | alterar | `LabelUseOut` e `LabelInfoOut` da Inventory 38; descarte com `justification` |
| `frontend/src/features/inventory/README.md` | alterar | Tabela de arquivos |
| Testes `*.test.ts` dos arquivos acima | alterar | §16 |

## 4. Inventário do Figma

**Pendente.** A rodada de design deve trazer o I01 e o I02 na versão do cozinheiro (lista com nome, unidade e categoria; detalhe sem saldo) e o D08 e o D09 sem os painéis de quantidade, devolução e sobra. Até lá, a referência são esses frames aprovados, sem os elementos que saem. Textos de tela abaixo são **propostos**.

## 5. Estrutura de arquivos

```
frontend/src/features/inventory/
├── route.ts                               alterar: cozinheiro no Estoque
├── views/InventoryView.vue                alterar: modo consulta
├── views/ItemDetailView.vue               alterar: modo consulta
├── components/InventoryItemsTable.vue     alterar: colunas do cozinheiro
├── components/ItemActionsMenu.vue, ItemActionsButton.vue   alterar: sem "Declarar perda"
├── components/LabelReadingDialog.vue, LabelReadList.vue    alterar
├── components/LabelDiscardPanel.vue       alterar: justificativa
├── components/LabelReturnPanel.vue, LabelLeftoverPanel.vue, LabelWholeLotPanel.vue   remover
└── composables/useLabelReading.ts, label-reading.ts, service.ts, schemas/, types.ts   alterar
```

## 6. Rota e navegação

- `estoque` (pai): `roles: ['admin', 'stockist', 'cook']`. Filhas mantêm os papéis delas (categorias só admin; novo insumo e troca de unidade base, admin e estoquista); o detalhe `insumos/:itemId` fica para os três.
- Menu do cozinheiro ganha "Estoque" (ícone e ordem de hoje).

## 7. Contrato consumido

| Endpoint | Uso |
|----------|-----|
| `GET /inventory/items`, `GET /inventory/items/{id}` | O cozinheiro recebe `ItemCookOut` (nome, unidade, categoria, tipo) |
| `POST /inventory/label-uses` | Admin e estoquista; corpo `lot_id` e `portion_number` |
| `GET /inventory/labels/by-code` | `LabelInfoOut` sem `needs_quantity`; `uses` com `can_reverse` |
| `POST /inventory/lots/{id}/discard` | Corpo com `justification` |

## 8. Schemas

`labelInfoSchema` e `labelUseSchema` (zod) com os campos da Inventory 38: saem `needs_quantity`, `remaining_quantity`, `can_return`, `needs_password`, `return_refusal`, `can_label_leftover`; entram `reversed`, `can_reverse`, `reversal_refusal`. `itemCookSchema` para a lista e o detalhe do cozinheiro.

## 9. Dados

- Lista e detalhe: as consultas de hoje (`GET /inventory/items`, `GET /inventory/items/{id}`), validadas por `itemCookSchema` quando o papel é cozinheiro.
- O cozinheiro **não chama** `GET /inventory/items/summary` nem `GET /inventory/items/{id}/history`: as duas são só de admin e estoquista (`InventoryWriterContext`) e responderiam `403`.
- Leitura: `POST /inventory/label-uses` com `lot_id` e `portion_number`; depois de gravar, invalida as chaves de lotes e de insumos, como hoje.
- Descarte: `POST /inventory/lots/{id}/discard` com `justification`.

## 10. Componentes

### 10.1. Estoque do cozinheiro

Lista com busca e filtro de categoria; colunas Nome, Unidade e Categoria. Sem cartões de resumo, sem nível, sem "contado há X dias", sem ações. Vazio: "Nenhum insumo encontrado." (proposto).

### 10.2. Detalhe do insumo para o cozinheiro

Nome, unidade, categoria e tipo. Sem saldo, lotes, histórico, embalagens nem ações. Para o semi-preparado, o link "Ver lotes" leva à tela de Lotes e Validade (onde estão as porções, 122).

### 10.3. Ler etiqueta no app

Ler a etiqueta mostra o resultado e grava: "Porção baixada." ou "Pote baixado: o lote acabou." (propostos). Sem "Devolver", "Etiquetar sobra" e quantidade. Lote vencido oferece "Descartar lote", com justificativa e confirmação.

## 11. Ações e erros

| Código | Mensagem na tela |
|--------|------------------|
| `FORBIDDEN_ROLE` na leitura | Não acontece: o "Ler etiqueta" do app só aparece para admin e estoquista |
| Recusas da leitura (usada, trocada, sem impressão, vencida) | As de hoje (Inventory 32) |
| `422` da justificativa do descarte | No campo: "Escreva ao menos 10 caracteres." (proposto) |

## 12. Especificação técnica

- **Modo consulta:** decidido pelo papel da sessão (store de `auth`). Para o cozinheiro, a tela não monta os cartões, o nível, o "contado há X dias", os filtros de nível nem os menus de ação.
- **Ler etiqueta no app:** o botão e a ponte `useLabelReading` só existem para admin e estoquista.
- **Resultado da leitura:** porção → "Porção baixada."; pote → "Pote baixado: o lote acabou."; não há passo de quantidade.

## 13. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | "Declarar perda" sai do Estoque do app | Admin e estoquista têm a Perda de Movimentações (164); o cozinheiro lança no aparelho (159) |
| D2 | O detalhe do semi para o cozinheiro leva aos lotes | As porções são o que ele vê (122) |

## 14. Ajustes em outras specs

- **Inventory 32** (concluída): nota de revisão "leitura sem quantidade, devolução e sobra, e sem 'Declarar perda' no Estoque (Inventory 41; decisões 151 e 159)".
- **Inventory 34** (concluída): nota de revisão "o cozinheiro volta a ver o Estoque, só com nome e unidade (159 revê a 122)".

## 15. Critérios de aceite

- [x] O cozinheiro vê o Estoque e o detalhe só com nome, unidade, categoria e tipo; nenhum número de estoque na tela nem na resposta.
- [x] A leitura do app não pede quantidade nem oferece devolução ou sobra.
- [x] O descarte do vencido pede justificativa.
- [x] "Declarar perda" não aparece no app.
- [x] `npm run test`, `npm run lint` e `npx vue-tsc --noEmit -p tsconfig.app.json` verdes; verificação no navegador com a skill `verify` ao fim da série: **não verificado** nesta rodada (fica para a skill `verify`).

## 16. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `route.test.ts` | Cozinheiro em `/estoque` e `/estoque/insumos/:id`; em `/estoque/categorias` | Entra; bloqueado |
| 02 | `InventoryView.test.ts` | Cozinheiro | Só as três colunas; sem cartões e ações |
| 03 | `ItemDetailView.test.ts` | Cozinheiro com semi | Sem saldo; "Ver lotes" |
| 04 | `LabelReadingDialog.test.ts` | Ler porção e pote | Uma chamada por leitura, sem `quantity`; mensagens de §10.3 |
| 05 | `LabelReadingDialog.test.ts` | Etiqueta já usada | Recusa, sem "Devolver" |
| 06 | `LabelReadingDialog.test.ts` | Lote vencido, descartar sem justificativa; com | Botão desabilitado; corpo com `justification` |
| 07 | `components.test.ts` | Menu do insumo (admin) | Sem "Declarar perda" |
