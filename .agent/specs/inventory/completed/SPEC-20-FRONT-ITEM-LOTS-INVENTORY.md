# Inventory 20 — Lotes no detalhe do insumo e botão "Ver lotes" (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-06) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Inventory 17, Inventory 18, Production 08 |
| Bloqueia     | — |
| Referência   | [Acordo da parte 3](../../../docs/production/ACORDO-LOTES.md) decisões 45, 49, 58, 59, 69, 70, 76, 88, V7; [roteiro](../../production/ROTEIRO-IMPLEMENTACAO-PARTE-3.md) passo 14; previews `Detalhe do Insumo - Lotes (Light).svg` e `Estoque Semi-preparado - Ver Lotes (Light).svg` |

> **Revisão 1 (2026-11-06):** implementação.
> - **Campos novos do insumo** (`unlotted_quantity`, `expired_quantity`, `separated_quantity`) entram como `nullish` no `item.schema.ts`: a API sempre os manda (nulos no bruto), e as fixtures antigas dos testes continuam válidas.
> - **Lotes do insumo:** `GET /inventory/lots?item_id=…&page_size=100` numa página só (D2); o guardado de cada lote é saldo − separado.
> - **Tabela própria** no bloco (linha "Sem lote" sem as colunas de um lote), com as medidas do `BaseTable`; o lote esgotado aparece atenuado e sem ação quando "Mostrar esgotados" está ligado.
> - **Rotas de Produções** como texto em `constants.ts` (`LOTS_ROUTE_NAME`, `LOT_ROUTE_NAME`), como a `ficha-tecnica`.
> - **Arquivos fora da lista:** `types.ts`, `constants.ts` (chave `itemLots` e as rotas), `components/ItemLotsSection.test.ts`, `views/ItemDetailView.stories.ts` (story "com lotes"), e os testes `InventoryView.test.ts` e `ItemDetailView.test.ts` (rotas de lotes no roteador de teste e o mock da lista de lotes).


> **Revisão 2 (2026-12-03):** a Inventory 32 tirou a coluna "Separado" do bloco Lotes ("Guardado" virou "Saldo", o `balance` do lote), o rodapé "Vencido não conta no saldo livre" e trocou a descrição para "Saldo de cada produção. A leitura da etiqueta tira do lote a porção lida." (D9).

> **Revisão 3 (2026-12-07):** o "Descartar lote" do bloco Lotes passa a pedir justificativa, que a API exige desde a decisão 163 (`DiscardRequest.justification`). O diálogo ganha o campo **Justificativa**: texto sem espaços nas pontas, de **10 a 500 caracteres** (os mesmos limites da API). O botão "Descartar lote" só habilita com a justificativa válida, e o envio leva o texto no corpo de `POST /inventory/lots/{id}/discard` (`{ "justification": "…" }`). Um 422 na justificativa mostra a mensagem em português sob o campo, e não a mensagem da API, que vem em inglês. O motivo da perda continua "Validade vencida": a justificativa é o texto de quem descarta. O diálogo usa o `BaseDialog` com o rodapé do estorno (`ReversalDialog`), porque `BaseConfirmDialog` não tem estado desabilitado. **Sem frame no Figma para a tela de Lotes:** o A14 do `LINKS-CONTAGEM-E-ETIQUETA.md` é o descarte pela leitura da etiqueta, não o diálogo deste bloco, e não foi conferido aqui. Pendência: a leitura da etiqueta (`useLabelReading`, A14) ainda chama o descarte sem justificativa e recebe 422 até ganhar o campo. Testes em `ItemLotsSection.test.ts` e `service.test.ts`.

---

## 1. Objetivo

1. Bloco **Lotes** no detalhe do insumo semi-preparado: "Sem lote", cada lote com guardado, separado, validade e situação, e as ações "Imprimir" e "Descartar lote".
2. Botão **"Ver lotes"** na Visão Geral do Estoque com o seletor em "Semi-preparado", com a nota explicativa; a lista não muda (decisão 88, V7).

## 2. Escopo

**Dentro do escopo**
- `ItemLotsSection` no `ItemDetailView`; botão e nota no `InventoryView`.

**Fora do escopo**
- Colunas novas na lista do estoque (V7).
- A página de lotes: Production 08.

## 3. Inventário dos previews

| Preview | Vira | Observação |
|---------|------|------------|
| Bloco "Lotes": "Ver em Lotes e Validade ↗"; tabela Lote/Fabricação · Validade/Conservação · Guardado · Separado · Situação · Ações; linha "Sem lote · saldo sem etiqueta do sistema · Regularizar"; rodapé "Saldo do insumo 17 L = 2 L sem lote + 15 L em lotes · Vencido não conta no saldo livre" | `ItemLotsSection` | Só no semi-preparado |
| Botão "Ver lotes" + nota "Semi-preparados têm lote e validade…" | `InventoryView` | Lista sem as colunas "Separado" e "Lotes" (V7) |

## 4. Estrutura de arquivos

```
features/inventory/components/ItemLotsSection.vue
features/inventory/components/LotSituationBadge.vue
features/inventory/composables/useItemLots.ts       # GET /lots?item_id, discard
features/inventory/schemas/lot.schema.ts            # list item and summary of a lot (only what the block uses)
features/inventory/schemas/item.schema.ts           # alterar: unlotted, expired, separated
features/inventory/service.ts                       # alterar: listItemLots, discardLot
features/inventory/views/ItemDetailView.vue         # alterar: section for semi-prepared items
features/inventory/views/InventoryView.vue          # alterar: "Ver lotes" and the note when kind = semi_prepared
```

A feature `inventory` declara o próprio schema do lote (regra `frontend-architecture` §3: não importa da `production`).

## 5. Rota e navegação

- "Ver lotes" e "Ver em Lotes e Validade" levam à rota `producao-lotes` (nome escrito como texto, como `ficha-tecnica` na Inventory 13); a do bloco leva `?busca={nome do insumo}`.
- "Imprimir" leva a `producao-lote` com `?imprimir=todas` (Production 08 §5): a impressão mora num lugar só (D1).
- O código do lote abre `producao-lote`.

## 6. Contrato consumido

`GET /inventory/items/{item_id}` (`unlotted_quantity`, `expired_quantity`, `separated_quantity`); `GET /inventory/lots?item_id=…` (sem filtro de situação, ordem por validade); `POST /inventory/lots/{lot_id}/discard`.

## 7. Dados

Chave `['inventory', 'items', itemId, 'lots']`. Depois do descarte, invalidar `['inventory']`.

## 8. Componentes

### 8.1. `ItemLotsSection`

- Linha "Sem lote" primeiro, com o selo neutro "Regularizar" quando > 0 (decisão 49); some quando zero.
- Lotes por validade; situação com `LotSituationBadge` (Válido, Vence em breve, Vencido, Esgotado); vencido com fundo de perigo.
- Ações: lote com saldo e não vencido → "Imprimir"; vencido com saldo → "Descartar lote" (diálogo de confirmação com a quantidade e o motivo "Validade vencida"); esgotado → nenhuma.
- Rodapé com a conta do saldo e "Vencido não conta no saldo livre".
- Lotes esgotados ficam ocultos atrás de "Mostrar esgotados" (o histórico completo está na página de lotes).

### 8.2. `InventoryView`

Com `filters.kind === 'semi_prepared'`: botão secundário "Ver lotes" antes de "Categorias" e a nota informativa acima da tabela.

## 9. Ações e erros

| Código | Tela |
|--------|------|
| `LOT_NOT_EXPIRED`, `LOT_DEPLETED` | Alerta no diálogo (corrida: o lote mudou) |

## 10. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | "Imprimir" leva à página do lote em vez de imprimir aqui: a montagem da etiqueta fica só na feature `production` (regra `frontend-architecture` §3). |
| D2 | Esgotados escondidos por padrão no bloco, para o detalhe do insumo não crescer com o histórico. |

## 11. Critérios de aceite

- [x] Bloco só no semi-preparado, com o "Sem lote", as situações, as ações e o rodapé.
- [x] Descartar lote vencido pelo bloco.
- [x] "Ver lotes" e a nota só com o seletor em "Semi-preparado"; a lista não muda.
- [x] `vue-tsc` e `lint` limpos; story "com lotes" sem violações do axe.

## 12. Casos de teste

1. Insumo bruto não mostra o bloco.
2. Semi-preparado: "Sem lote" primeiro com "Regularizar"; some quando zero.
3. Lotes por validade com guardado, separado e situação.
4. Vencido com "Descartar lote"; confirmar lança e recarrega.
5. Lote válido com "Imprimir" leva à página do lote com `?imprimir=todas`.
6. "Mostrar esgotados" revela os esgotados.
7. Rodapé com a conta do saldo.
8. "Ver em Lotes e Validade" com a busca do insumo.
9. Visão Geral em "Semi-preparado": botão "Ver lotes" e a nota; em "Todos" e "Insumo bruto", nada.
10. A lista do estoque continua com as mesmas colunas.
11. Erro de corrida no descarte mostra o alerta.
