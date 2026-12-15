# Inventory 26 — Aviso de saldo desatualizado na Visão Geral e no detalhe do insumo (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-20) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Sales 09, [UI 14](../../components/completed/SPEC-14-STALE-BALANCE-NOTICE-UI.md), [Inventory 08](./SPEC-08-FRONT-ITEM-DETAIL-INVENTORY.md) |
| Bloqueia     | — |
| Referência   | [Acordo do `sales`](../../../docs/sales/ACORDO.md) decisões 30, 31 e 36 (fora do escopo: aparelho da cozinha); Figma "Estoque - Visão Geral com aviso (Light)" (`663:2`) e "UI-14 - Aviso de saldo desatualizado (componente)" (`663:417`), fileKey `uQ1EIUdvEy6pG1Uu570cXb`; [roteiro](../../sales/ROTEIRO-IMPLEMENTACAO.md) §3.9; skill `design` |

> **Revisão (2026-12-12) — Inventory 49:** a categoria obrigatória do insumo foi substituída por grupo obrigatório e categoria opcional; a tabela da Visão Geral ganha a coluna "Grupo". Ver [Inventory 49](./SPEC-49-FRONT-ITEM-GROUP-FIELDS-INVENTORY.md).

> **Revisão 1 (2026-11-20) — implementação:** (1) **Legenda:** dentro da `<li>` do "Saldo atual", abaixo do cartão, como pede o §9.3; a `<li>` empilha cartão e legenda (`flex-col gap-2`) e a grade passou a `items-start`. Sem isso o `h-full` do cartão empurrava a legenda sobre a linha "Última compra" (achado na captura). A folha `663:417` desenha a legenda dentro do cartão; a spec (D3 da UI 14) a mantém fora. (2) **Testes antigos:** sem resposta para `/sales/status`, a consulta falha em silêncio (D3), então os testes existentes não mudaram. (3) `useSalesStatus` ignora o dado quando a consulta está em erro (um 403 depois de um 200 apaga o aviso). (4) **Fora da lista:** `README.md` da feature (linha do `service.ts`). (5) axe sem violações nas stories ComAvisoAtrasado, ComAvisoEmDia, SemVendas e ComLegenda; captura em 390 px sem rolagem horizontal. (6) Revisão `code-review`: sem achados.


> **Revisão 2 (2026-12-03):** o aviso de saldo desatualizado sai do Estoque (Inventory 32 D11): a Visão Geral mostra a faixa da última contagem completa e cada saldo leva "contado há X dias"; `useSalesStatus`, `getSalesStatus` e o schema saíram da feature. Os componentes `StaleBalance*` ficam em `shared/` para Vendas e Contagem.

---

## 1. Objetivo

Avisar quem consulta o saldo que ele pode estar desatualizado porque as vendas ainda não foram lançadas (decisão 31):

1. **Visão Geral do estoque** (`/estoque`): o **marcador** com tooltip no cabeçalho "Saldo" da tabela, para **admin e estoquista**, e o **lembrete de atraso** com o botão "Lançar vendas", **só para o admin**;
2. **Detalhe do insumo** (`/estoque/insumos/:itemId`): a **legenda** sob o cartão "Saldo atual", para admin e estoquista;
3. **cozinheiro** e **aparelho da cozinha**: nada, e nenhuma chamada a `/sales/status` (o cozinheiro receberia `403`).

## 2. Escopo

**Dentro do escopo**
- A leitura do estado das vendas dentro da feature `inventory`, a ligação dos três componentes da UI 14 e as regras de papel.

**Fora do escopo**
- Os componentes (UI 14), a rota `GET /sales/status` (Sales 09) e o lançamento de vendas.
- O aparelho da cozinha: não muda (acordo, `[L1 item 5]`); suas telas não usam o papel do usuário e, sem papel, o aviso nunca aparece.

## 3. Inventário do Figma

Frame `663:2` (Visão Geral, lido em 2026-11-18) e folha `663:417`.

| Elemento | Onde | Texto exato |
|----------|------|-------------|
| Lembrete (alerta âmbar) | Logo abaixo do cabeçalho "Visão Geral de Estoque", antes das abas "Todos / Insumo bruto / Insumo semi-preparado" | "Última venda lançada há 9 dias" / "As vendas estão lançadas até 09/11/2026. Até lá, o saldo do estoque pode estar desatualizado." / botão "Lançar vendas" (sem lançamento: "Nenhuma venda lançada ainda" / "O saldo do estoque não considera as vendas. Lance o primeiro período para começar.") |
| Marcador | Cabeçalho da coluna "Saldo" da tabela, ao lado do texto | Tooltip "Vendas lançadas até 09/11 · há 9 dias" (atrasado, ícone âmbar), "Vendas lançadas até 17/11 · ontem" (em dia, cinza) ou "Nenhuma venda lançada ainda" |
| Legenda | Sob o cartão "SALDO ATUAL" do detalhe do insumo | Os mesmos textos curtos, em âmbar (atrasado, sem lançamento) ou cinza (em dia) |

**Sobra e divergências registradas:** (a) o **detalhe do insumo não tem frame próprio** (a tela não existe no Figma); a legenda segue a folha do componente (`663:417`, "Legenda sob o cartão de saldo (detalhe do insumo)"), como já diz `figma/LINKS.md`; (b) o frame mostra, no rodapé da lista, o mesmo texto do marcador ("Vendas lançadas até 09/11 · há 9 dias"): é a demonstração do tooltip, **não** um quarto bloco; esta spec o ignora.

## 4. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/inventory/service.ts` | alterar | `getSalesStatus()` (§8) |
| `frontend/src/features/inventory/schemas/sales-status.schema.ts` | criar | Zod da resposta (§7) |
| `frontend/src/features/inventory/types.ts` | alterar | `SalesStatus` |
| `frontend/src/features/inventory/constants.ts` | alterar | Chave de cache e o nome da rota de novo lançamento (§8) |
| `frontend/src/features/inventory/composables/useSalesStatus.ts` | criar | Leitura, papéis e estado do aviso (§9.1) |
| `frontend/src/features/inventory/components/InventoryItemsTable.vue` | alterar | Marcador no cabeçalho "Saldo" (§9.2) |
| `frontend/src/features/inventory/components/ItemSummaryCards.vue` | alterar | Legenda sob "Saldo atual" (§9.3) |
| `frontend/src/features/inventory/views/InventoryView.vue` | alterar | Lembrete e passagem do estado à tabela (§9.4) |
| `frontend/src/features/inventory/views/ItemDetailView.vue` | alterar | Passagem do estado ao resumo (§9.3) |
| `frontend/src/features/inventory/views/InventoryView.stories.ts` | alterar | Stories com o aviso (caso 17) |
| `frontend/src/features/inventory/views/ItemDetailView.stories.ts` | alterar | Story com a legenda (caso 18) |
| `frontend/src/features/inventory/schemas/sales-status.schema.test.ts` | criar | Caso 01 |
| `frontend/src/features/inventory/service.test.ts` | criar | Caso 02 |
| `frontend/src/features/inventory/composables/useSalesStatus.test.ts` | criar | Casos 03 a 07 |
| `frontend/src/features/inventory/components/components.test.ts` | alterar | Casos 08 a 10 |
| `frontend/src/features/inventory/views/InventoryView.test.ts` | alterar | Casos 11 a 14 |
| `frontend/src/features/inventory/views/ItemDetailView.test.ts` | alterar | Casos 15 e 16 |

Conferido no código (2026-11-18):
- A coluna do saldo é `{ key: 'stock', label: 'Saldo', align: 'end' }` em `InventoryItemsTable.vue:56`; o `BaseTable` só aceita texto no cabeçalho hoje: o espaço `header-stock` vem da UI 14 (revisão 1).
- O cartão "Saldo atual" é `<BaseStatCard label="Saldo atual" ...>` na primeira `<li>` de `ItemSummaryCards.vue:28-30`, dentro de uma lista de três colunas; a legenda entra **dentro dessa `<li>`**, abaixo do cartão.
- `InventoryView.vue` já importa `BaseAlert`, lê o papel (`auth.hasRole`, `isAdmin`, `canEdit`, linhas 20-26) e tem a ordem: aviso da ação (`:119`), cartões (`:124`); o seletor de tipo (`InventoryKindSelector`) vem do cabeçalho para baixo.
- `auth.hasRole(...roles)` é falso sem usuário (`role.value !== null`, `features/auth/store.ts:39`): nas telas do aparelho (sem sessão de usuário) o aviso não aparece, sem lógica extra.
- A feature `inventory` **não importa de `sales`** (regra das features); fala com a API por `shared/api/client` e valida a resposta com schema próprio, como `movements` fez com o estoque. A chave de cache `['sales', 'status']` é uma convenção de texto (como as chaves `['inventory', ...]` de Movimentações): quando o `sales` invalida `['sales']`, esta consulta é atualizada.
- O backend (`GET /sales/status`, Sales 09): admin e estoquista; cozinheiro `403`; devolve `posted_until`, `last_confirmed_at`, `rhythm`, `today`, `days_behind` e `overdue`.
- A rota de novo lançamento (`vendas-novo`) é do `sales` (Sales 11); aqui é só texto, com `router.hasRoute`.

## 5. Rota e navegação

Nenhuma rota nova. "Lançar vendas" leva a `/vendas/novo` pelo nome `vendas-novo` (constante de texto), só se a rota existir e o usuário for admin.

## 6. Contrato consumido

`GET /sales/status` (Sales 09 §5).

| Caso | Efeito na tela |
|------|----------------|
| `200` | Marcador, legenda e (admin) lembrete, conforme `overdue` e `posted_until` |
| `403` (papel sem acesso) ou erro de rede / 5xx | **Nenhum aviso** e nenhum erro na tela (o aviso é um complemento); a consulta não tenta de novo |
| Cozinheiro ou sem usuário | **Nenhuma chamada** |

## 7. Schemas e tipos

```ts
export const salesStatusSchema = z.object({
  posted_until: z.string().regex(/^\d{4}-\d{2}-\d{2}$/).nullable(),
  last_confirmed_at: z.iso.datetime({ offset: true }).nullable(),
  rhythm: z.enum(['daily', 'weekly', 'monthly']),
  today: z.string().regex(/^\d{4}-\d{2}-\d{2}$/),
  days_behind: z.number().int().min(0).nullable(),
  overdue: z.boolean(),
})
```

`SalesStatus` é o tipo inferido. O estado que a UI 14 pede (`StaleBalanceState`) é `{ postedUntil: posted_until, daysBehind: days_behind, overdue }`.

## 8. Dados

`getSalesStatus()` em `service.ts`: `http.get('/sales/status')` e `successEnvelope(salesStatusSchema).parse(data).data`. Chave: `SALES_STATUS_KEY = ['sales', 'status']` em `constants.ts`; `NEW_POSTING_ROUTE_NAME = 'vendas-novo'` escrito como texto.

## 9. Componentes

1. **`useSalesStatus()`:** lê o papel (`auth.hasRole('admin', 'stockist')`); `useQuery` com `enabled` igual a esse resultado, `retry: false`, `staleTime` de 60 s, `refetchOnWindowFocus: true`. Devolve `{ state: StaleBalanceState | null, showMarker, showReminder }`: `state` é `null` enquanto carrega ou em erro; `showMarker = canSee && state !== null`; `showReminder = auth.hasRole('admin') && state !== null` (o próprio `StaleBalanceReminder` decide se renderiza, UI 14 D2).
2. **`InventoryItemsTable.vue`:** nova prop opcional `staleBalance?: StaleBalanceState | null`; com ela, `#header-stock` renderiza o texto "Saldo" e o `StaleBalanceMarker` (UI 14) com `gap-1.5`; sem ela, o cabeçalho é o de hoje. O cozinheiro e o aparelho nunca recebem a prop.
3. **`ItemSummaryCards.vue` e `ItemDetailView.vue`:** nova prop opcional `staleBalance`; a primeira `<li>` passa a conter o `BaseStatCard` e, **abaixo dele**, o `StaleBalanceCaption` (UI 14) com `mt-2`; a `ItemDetailView` chama `useSalesStatus()` e repassa. Sem a prop, nada muda.
4. **`InventoryView.vue`:** chama `useSalesStatus()`; entre o cabeçalho e o seletor de tipo, `<StaleBalanceReminder v-if="showReminder" :state="state">` com o botão "Lançar vendas" no espaço `actions` (`BaseButton` secundário, `RouterLink` a `NEW_POSTING_ROUTE_NAME`, só com `router.hasRoute(NEW_POSTING_ROUTE_NAME)`); repassa `state` à tabela quando `showMarker`.

## 10. Ações e erros

Sem ação nova. Qualquer falha da consulta some em silêncio (§6): o estoque continua usável.

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Schema e serviço próprios dentro de `inventory`, sem importar do `sales` | Uma feature não importa de outra |
| D2 | O cozinheiro e o aparelho não fazem a chamada | Decisão 31; o cozinheiro receberia `403` |
| D3 | Erro da consulta não aparece | O aviso é complemento; um erro de vendas não pode atrapalhar o estoque |
| D4 | `refetchOnWindowFocus` e a chave `['sales', 'status']` | Depois de lançar vendas e voltar ao estoque, o aviso se atualiza (o `sales` invalida `['sales']`) |
| D5 | Botão "Lançar vendas" só com a rota existente | Mesmo cuidado das outras ligações entre features |

## 12. Ajustes em outras specs e regras

- **UI 14:** `BaseTable` ganha `header-{key}` (revisão 1 dela) e `BaseAlert` ganha `actions`; esta spec as usa.
- **Inventory 05, 08 e 13:** notas de revisão: "Aviso de saldo desatualizado na Visão Geral e no detalhe (Inventory 26)".
- `figma/LINKS.md`: sem mudança (o detalhe do insumo segue sem frame).
- **Testes existentes:** `InventoryView.test.ts`, `ItemDetailView.test.ts` e `components.test.ts` montam as telas sem o papel de vendas: as consultas novas ficam desabilitadas para o papel de teste que não é admin/estoquista, e para os que são, os testes passam a responder `/sales/status` (um `mock` do serviço em cada arquivo); nenhum caso antigo muda de expectativa.

## 13. Critérios de aceite

- [x] Admin e estoquista veem o marcador "Saldo" com o tooltip e a legenda no detalhe; só o admin vê o lembrete com "Lançar vendas".
- [x] Atrasado: âmbar; em dia: cinza e sem lembrete; sem lançamento: âmbar com "Nenhuma venda lançada ainda" (fluxo V12).
- [x] Cozinheiro e aparelho da cozinha não veem nada e `/sales/status` não é chamado.
- [x] Erro da consulta não mostra nada; a tela de estoque funciona como antes.
- [x] `vue-tsc`, lint, `npm run test` verdes; `axe` sem violações; verificação visual em 1440 e 390 px.

## 14. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `schemas/sales-status.schema.test.ts` | Resposta de `GET /sales/status` completa; sem lançamento (`null`s); `days_behind` negativo | Aceitas as duas primeiras; a terceira rejeitada |
| 02 | `service.test.ts` | `getSalesStatus` | `GET /sales/status`; resposta validada |
| 03 | `composables/useSalesStatus.test.ts` | Admin | Consulta feita; `showMarker` e `showReminder` verdadeiros com `state` |
| 04 | `composables/useSalesStatus.test.ts` | Estoquista | Consulta feita; `showMarker` verdadeiro, `showReminder` falso |
| 05 | `composables/useSalesStatus.test.ts` | Cozinheiro; sem usuário | **Nenhuma** chamada; tudo falso |
| 06 | `composables/useSalesStatus.test.ts` | `403` e erro de rede | `state` nulo; nada verdadeiro; sem nova tentativa |
| 07 | `composables/useSalesStatus.test.ts` | Invalidar `['sales']` | A consulta é refeita |
| 08 | `components/components.test.ts` | `InventoryItemsTable` com e sem `staleBalance` | Com: marcador no cabeçalho "Saldo" com `aria-label` do texto; sem: cabeçalho de hoje |
| 09 | `components/components.test.ts` | `ItemSummaryCards` com `staleBalance` atrasado, em dia e sem lançamento | Legenda abaixo do cartão com os três textos e tons |
| 10 | `components/components.test.ts` | `ItemSummaryCards` sem `staleBalance` | Nenhuma legenda |
| 11 | `views/InventoryView.test.ts` | Admin, atrasado | Lembrete "Última venda lançada há 9 dias" com o texto do §3 e "Lançar vendas"; marcador no cabeçalho |
| 12 | `views/InventoryView.test.ts` | Estoquista, atrasado | Marcador sim; lembrete **não** |
| 13 | `views/InventoryView.test.ts` | Admin em dia; admin sem lançamento | Sem lembrete e marcador cinza; lembrete "Nenhuma venda lançada ainda" |
| 14 | `views/InventoryView.test.ts` | Cozinheiro | Nada do aviso e `/sales/status` não chamado; rota `vendas-novo` ausente: o botão não aparece |
| 15 | `views/ItemDetailView.test.ts` | Admin e estoquista | Legenda sob "Saldo atual" |
| 16 | `views/ItemDetailView.test.ts` | Cozinheiro | Sem legenda e sem chamada |
| 17 | `views/InventoryView.stories.ts` | Stories "ComAvisoAtrasado", "ComAvisoEmDia", "SemVendas" | `axe` sem violações |
| 18 | `views/ItemDetailView.stories.ts` | Story "ComLegenda" | `axe` sem violações |
