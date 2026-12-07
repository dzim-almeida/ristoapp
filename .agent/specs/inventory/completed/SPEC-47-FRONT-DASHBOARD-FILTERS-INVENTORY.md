# Inventory 47 — Estoque: filtros "Com saldo, abaixo do mínimo" e "Saldo sem custo" na URL

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-05) |
| Camada       | Frontend |
| Dependências | Inventory 43 (`stock_level=below_minimum_with_balance` e `without_cost` na API), Inventory 05 (filtros do Estoque na URL) |
| Bloqueia     | Dashboard 09 e 12 (os atalhos "Com saldo, abaixo do mínimo" e "Insumos com saldo sem custo") |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 11, 34 e 45; F14 |

> **Revisão 3 (2026-12-07) — renumeração (acordo do dashboard, decisões 91 e 101):** era a Inventory 41; o número 41 é da Inventory 41 da `feat/count-and-label` (`FRONT-COOK-STOCK-READING`). O conteúdo não muda. Referências atualizadas: Inventory 37 → 43, Production 23 → 25.
>
> **Pergunta aberta para o merge com a CAL (não decidida aqui):** o "Fora do escopo" diz que o cozinheiro "nem abre o Estoque". Na CAL, a Inventory 41 (`FRONT-COOK-STOCK-READING`, concluída em 2026-12-07) abre o Estoque ao cozinheiro em modo consulta, sem saldo, nível nem custo, e tira dele o filtro de nível (Revisão 1, item 4 dela). A caixa "Saldo sem custo" desta spec ficaria visível para ele, e `without_cost=true` responde `403 COST_FILTER_NOT_ALLOWED`; `?nivel=below_minimum_with_balance` e `below_minimum_out_of_stock` pela URL também filtrariam por nível, que ele não vê. **Recomendação:** esconder a caixa e ignorar `nivel` e `custo` da URL para o cozinheiro, como o filtro de nível da CAL. Precisa da resposta do usuário antes do merge.

> **Revisão 1 (2026-12-05) — decisão 77 do acordo do dashboard (F12 da `feat/count-and-label`):** o `nivel` da URL aceita também `below_minimum_out_of_stock` (zerados com mínimo, Inventory 43, Revisão 2), com o rótulo "Zerados, abaixo do mínimo" no filtro de nível; `out_of_stock` continua "Sem estoque". Critério novo: `?nivel=below_minimum_out_of_stock` lista só zerados com mínimo, e o total é o do contador "Zerados" do Painel.

> **Ajuste de escopo do acordo:** o mapa da §5 do acordo punha aqui também o filtro "2 a 3 dias" de **Lotes**. A tela de Lotes é da feature `production` (`features/production`, rota `producao-lotes`), então esse filtro foi para a **Production 25** (era a Production 23).

> **Revisão 2 (2026-12-05) — implementação:** (1) Os casos da §8 entraram nos arquivos de teste que já existiam: os casos 1 e 2 em `schemas/schemas.test.ts`, o 3 no bloco do service de `composables/useInventoryFilters.test.ts`, o 5 em `components/components.test.ts`; `filters.schema.test.ts` e `InventoryFilters.test.ts` não existem. (2) Os rótulos dos níveis ficam em `components/stock-level-presentation.ts` (onde está `LEVEL_OPTIONS`), não em `constants.ts`, nesta ordem: "Abaixo do mínimo", "Zerados, abaixo do mínimo", "Com saldo, abaixo do mínimo". (3) Fora da lista, na própria feature: `components/InventoryItemsTable.vue` (prop `withoutCost`, para o vazio da §5), `views/InventoryView.vue` (liga o filtro) e `views/InventoryView.stories.ts` (chave do cache com `withoutCost`). `fixtures.ts` e o `README.md` da feature não precisaram mudar. (4) O controle é uma `BaseCheckbox` "Saldo sem custo" no fim da barra; em 1280 px ela quebra para uma segunda linha (sem frame, decisão 78). (5) O teste antigo das opções de nível passou a listar as duas novas.

---

## 1. Objetivo

O Painel abre o Estoque já filtrado para mostrar a mesma população do número clicado (decisão 11 do acordo). Hoje o Estoque filtra `nivel=below_minimum` (inclui os zerados, F14) e não filtra saldo sem custo. Esta spec acrescenta os dois filtros na lista e na URL.

## 2. Escopo

**Dentro do escopo**
- Novo valor `below_minimum_with_balance` em `?nivel=`, com a opção na lista de nível: "Com saldo, abaixo do mínimo".
- Novo parâmetro `?custo=sem`: lista só insumos com saldo e sem custo médio, com um interruptor no filtro: "Saldo sem custo".
- Envio à API: `stock_level=below_minimum_with_balance` e `without_cost=true`.

**Fora do escopo**
- O backend dos filtros (Inventory 43).
- Mudar `below_minimum` (continua incluindo zerados) ou o padrão de `status`.
- Esconder o interruptor do cozinheiro: ele nem abre o Estoque (decisão 122 das contagens).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/inventory/schemas/common.schema.ts` | alterar | `stockLevelFilterSchema` ganha `below_minimum_with_balance` |
| `frontend/src/features/inventory/schemas/filters.schema.ts` | alterar | `custo` (`sem` ou ausente) lido e escrito (§5) |
| `frontend/src/features/inventory/types.ts` | alterar | `InventoryFilters.withoutCost: boolean`; o tipo do nível |
| `frontend/src/features/inventory/constants.ts` | alterar | Rótulo do nível novo e do interruptor |
| `frontend/src/features/inventory/service.ts` | alterar | `toListParams` envia `without_cost` e o nível novo |
| `frontend/src/features/inventory/composables/useInventoryFilters.ts` | alterar | `withoutCost` em `setFilter`, `hasActiveFilters` e "limpar filtros" |
| `frontend/src/features/inventory/components/InventoryFilters.vue` | alterar | Opção do nível novo e interruptor "Saldo sem custo" |
| `frontend/src/features/inventory/fixtures.ts`, `README.md` | alterar | Fixtures; nota |
| Testes do §8 | alterar/criar | — |

Conferido no código (2026-12-03):
- `readInventoryQuery` e `toInventoryQuery` leem e escrevem `busca`, `categoria`, `status` (padrão `all` na URL), `nivel`, `tipo`, `revenda` e `pagina`; `nivel` aceita os valores brutos da API (`below_minimum`, `out_of_stock`, `critical`, `low`, `ideal`, `excess`); um valor desconhecido cai em `null`.
- `toListParams` (service) envia só os filtros preenchidos; com um nível, ordena por criticidade (`sort=stock_level`, D1 do Inventory 05).
- `hasActiveFilters` do composable decide o botão "Limpar filtros".

## 4. Contrato consumido

`GET /inventory/items?stock_level=below_minimum_with_balance` e `?without_cost=true` (Inventory 43 §5). `without_cost=true` pelo cozinheiro devolve `403 COST_FILTER_NOT_ALLOWED`, mas ele não abre a tela.

## 5. Especificação

**URL.** `?nivel=below_minimum_with_balance` e `?custo=sem`. Qualquer outro valor de `custo` é ignorado (`false`). Os dois filtros se combinam com os outros, e mudar qualquer um volta para a página 1 (regra existente). `status` continua independente: o Painel manda `status=active` nos níveis e nenhum `status` em "sem custo" (decisão D1 da Dashboard 09).

**Nível.** A lista de nível ganha "Com saldo, abaixo do mínimo" logo depois de "Abaixo do mínimo". O selo da lista e a ordenação por criticidade valem como nos outros níveis.

**Interruptor.** Em `InventoryFilters`, um `BaseCheckbox` ou chip "Saldo sem custo" (proposta de controle; não há frame, ver P9 do acordo). Ligado, envia `without_cost=true`, escreve `custo=sem` e conta como filtro ativo.

**Lista vazia.** Com o filtro "Saldo sem custo" e nenhum insumo: `BaseEmptyState` "Nenhum insumo com saldo sem custo" (proposta).

## 6. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Valor de `nivel` com o nome bruto da API | Os valores de `nivel` já são os da API (Inventory 05); inventar um alias em português quebraria o padrão |
| D2 | `custo=sem` é parâmetro próprio, não um valor de `nivel` | Saldo sem custo é independente do nível de estoque e se combina com ele |
| D3 | Controle do tipo interruptor | Um booleano; um select de duas opções seria mais pesado (proposta) |

## 7. Critérios de aceite

- [x] `?nivel=below_minimum_with_balance` lista só insumos críticos ou baixos, sem os zerados, e o total é o do contador do Painel.
- [x] `?custo=sem` lista os insumos com saldo e sem custo, e o total é o do contador do Painel.
- [x] Os filtros novos persistem na URL, entram em "Limpar filtros" e voltam para a página 1.
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes.

## 8. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `filters.schema.test.ts` | Lê `nivel=below_minimum_with_balance` e `custo=sem`; `custo=x` vira `false`; o nível desconhecido cai em `null` |
| 2 | `filters.schema.test.ts` | `toInventoryQuery` escreve `custo=sem` só quando ligado e o nível novo; nada quando é o padrão |
| 3 | `service.test.ts` | `toListParams` envia `stock_level=below_minimum_with_balance` e `without_cost=true`; sem eles, nada |
| 4 | `useInventoryFilters.test.ts` | Ligar "Saldo sem custo" volta para a página 1 e conta em `hasActiveFilters`; "Limpar" desliga |
| 5 | `InventoryFilters.test.ts` | A opção "Com saldo, abaixo do mínimo" e o interruptor existem e emitem as mudanças |
| 6 | `InventoryView.test.ts` | Abrir `/estoque?nivel=below_minimum_with_balance&status=active` pede à API os filtros e mostra a lista |
| 7 | `InventoryView.test.ts` | Lista vazia com "Saldo sem custo": o texto da §5 |
