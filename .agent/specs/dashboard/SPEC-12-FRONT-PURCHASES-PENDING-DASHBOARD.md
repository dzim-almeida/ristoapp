# Dashboard 12 — Frontend: compras e pendências

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (escrita em 2026-12-03; vazios e tablet/celular sem frame, ver P9) |
| Camada       | Frontend |
| Dependências | Dashboard 06 (`GET /dashboard/purchases-pending`) e Dashboard 07 (base); Transactions 21, Inventory 41 e Production 23 (destinos) |
| Bloqueia     | — |
| Referência   | [Acordo do dashboard](../../docs/dashboard/ACORDO.md) decisões 26 a 28, 42, 49, 57 e 58; Figma P1 `1677:1513` e P2 `1702:1293` ("Pendências" em grade 2 × 2) |

> **Revisão 1 (2026-12-04) — decisões 57 e 58 do acordo:** entra a célula "Validade a revisar", e a grade deixa de ser fixa em 2 × 2.

> **Revisão 2 (2026-12-05) — decisão 74 do acordo (frame GI3):** as "Pendências" levam o `TimeBasisChip` "Hoje" ao lado do título, também sem pendências; o subtítulo segue o frame. As "Maiores compras" não levam selo.

---

## 1. Objetivo

Montar a seção **"Compras e Pendências"** (decisão 26) com **"Maiores compras do período"** (os 5 insumos de maior valor recebido, mesma base do card "Compras recebidas") e **"Pendências"** (o que pede ação **hoje**: contagens aguardando validação, contagens atrasadas, vendas atrasadas, insumos com saldo sem custo e validade a revisar).

## 2. Escopo

**Dentro do escopo**
- Os dois cards, a grade das pendências, os estados e os atalhos.
- Esconder a pendência zerada e mostrar "Nenhuma pendência" quando não há nenhuma (decisão 28).

**Fora do escopo**
- Calcular compras, pendências ou "atrasada": vem do backend (Dashboard 06).
- As telas de destino (Movimentações no período: Transactions 21; Estoque "sem custo": Inventory 41).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/dashboard/schemas/purchases-pending.schema.ts` | criar | Zod do `PurchasesPendingOut` |
| `features/dashboard/composables/usePurchasesPending.ts` | criar | `useDashboardSection('purchases-pending', …)` |
| `features/dashboard/components/TopPurchasesCard.vue` | criar | §5.1 |
| `features/dashboard/components/PendingsCard.vue` | criar | §5.2 |
| `features/dashboard/components/PurchasesPendingSection.vue` | criar | Junta e os estados |
| `features/dashboard/constants.ts`, `utils.ts` | alterar | `DESTINATIONS.purchasesPending`, `formatPostedUntil` |
| `features/dashboard/views/DashboardView.vue`, `fixtures.ts`, `README.md` | alterar | Usa a seção; fixtures; arquivos novos |
| Testes do §9 | criar | — |

Conferido no código (2026-12-03):
- Destinos: `movimentacoes` (aba padrão e `?aba=perdas`), `contagem-visao-geral`, `vendas`, `estoque`; a Visão Geral da contagem já tem as contagens "aguardando validação" e "atrasadas" como cards; nenhuma tela de destino filtra "saldo sem custo" hoje (Inventory 41).
- A grade 2 × 2 de pendências usa `BaseCard`/`BaseIconTile`; o formato de data "DD/MM" vem de `Intl` com `America/Sao_Paulo`.

## 4. Contrato consumido

`GET /dashboard/purchases-pending` (Dashboard 06 §5): `PurchasesPendingOut`. As maiores compras seguem o período; as pendências não.

## 5. Componentes e textos

### 5.1. Maiores compras do período

- Título "Maiores compras do período" e a referência "Recebidas no período, sem estornos" (proposta de texto; o frame traz o formato).
- Até 5 linhas: posição, nome do insumo, valor (`formatMoney`) e uma barra proporcional ao maior (`share_percent` na dica). Sem fornecedor (F10).
- Atalho "Ver movimentações" → `movimentacoes` com `tipo=entrada&periodo=painel&de={period.start_at}&ate={period.end_at}` (Transactions 21): a lista traz as compras e os estornos delas, e o card "Entradas" de lá é o `total_value` daqui.
- `no_purchases`: padrão A, "Nenhuma compra no período".

### 5.2. Pendências

- Título "Pendências", referência "Hoje" (fora do seletor). **Grade de 2 colunas**, uma célula por pendência **maior que zero**, até 5; a que está zerada **some** e as outras reorganizam. Com número ímpar, a última ocupa meia linha (proposta: o frame mostra 2 × 2, antes da decisão 57). Cada célula: número, rótulo e atalho.

| Pendência | Rótulo | Destino |
|-----------|--------|---------|
| `counts_awaiting_validation` | "Contagens aguardando validação" | `contagem-visao-geral` |
| `counts_overdue` | "Contagens atrasadas" | `contagem-visao-geral` |
| `sales_overdue` | "Vendas atrasadas" com "lançadas até {DD/MM}" (de `posted_until`) | `vendas` |
| `items_without_cost` | "Insumos com saldo sem custo" | `estoque` com `?custo=sem` (Inventory 41) |
| `expiry_reviews` | "Validade a revisar" | `producao-visao-geral` com `?revisar=validade` (Production 23) |

- `total == 0`: "Nenhuma pendência" (padrão A, tom neutro).
- Quem nunca lançou venda não recebe `sales_overdue` do backend; a célula nunca existe para ele (decisão 28).
- Cores: pendências usam âmbar claro de atenção (um âmbar por card, decisão 50); número zero some, então não há vermelho para zero.

### 5.3. `PurchasesPendingSection`

Dois cards lado a lado (P1): compras à esquerda e pendências à direita; em tablet, em coluna. Carregando e erro pelo `DashboardSection` (Dashboard 07).

## 6. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A célula zerada some, em vez de mostrar "0" | Decisão 28: "Pendência zerada some" |
| D2 | O rótulo de vendas mostra a data, não os dias de atraso | A decisão 28 fala "lançadas até DD/MM"; `days_behind` fica para tooltip |
| D3 | Sem fornecedor no ranking | F10: o modelo não tem fornecedor; a decisão 27 trocou "fornecedores" por "maiores compras por insumo" |

## 7. Critérios de aceite

- [ ] "Maiores compras" lista até 5 insumos por valor, e o atalho abre Movimentações com a mesma população (compras e estornos) e o mesmo valor no card "Entradas".
- [ ] "Validade a revisar" aparece com o número da fila e abre a fila em Produções.
- [ ] As pendências mostram só o que é maior que zero; sem nenhuma, "Nenhuma pendência".
- [ ] "Vendas atrasadas" aparece com "lançadas até DD/MM" só para quem usa vendas e está atrasado.
- [ ] As pendências não mudam com o período; as compras mudam.
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes; a tela confere com P1 e P2 (skill `verify`).

## 8. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `purchases-pending.schema.test.ts` | Aceita o corpo completo e com `sales_overdue` nulo |
| 2 | `TopPurchasesCard.test.ts` | Até 5 linhas na ordem, valor e barra proporcional |
| 3 | `TopPurchasesCard.test.ts` | "Ver movimentações" leva `tipo=entrada`, `periodo=painel`, `de` e `ate` do período |
| 4 | `TopPurchasesCard.test.ts` | `no_purchases`: "Nenhuma compra no período" no padrão A |
| 5 | `PendingsCard.test.ts` | Só as células maiores que zero; as zeradas somem e a grade reorganiza |
| 6 | `PendingsCard.test.ts` | "Vendas atrasadas" com "lançadas até DD/MM"; sem `sales_overdue`, a célula não existe |
| 7 | `PendingsCard.test.ts` | Cada célula leva ao destino da §5.2, com `?custo=sem` no Estoque e `?revisar=validade` em Produções |
| 8 | `PendingsCard.test.ts` | `total == 0`: "Nenhuma pendência" |
| 9 | `PurchasesPendingSection.test.ts` | Mudar o período muda as compras e não muda as pendências |
| 10 | `PurchasesPendingSection.test.ts` | Carregando, erro com "Tentar novamente" |
| 11 | `constants.test.ts` | Nomes de rota e query existem nas telas de destino |
| 12 | `PurchasesPendingSection.stories.ts` | P1, sem compras, sem pendências, vendas atrasadas |
| 13 | `PendingsCard.test.ts` | As cinco pendências cabem na grade; com `expiry_reviews == 0`, a célula não existe |
| 14 | `PendingsCard.test.ts` | Selo "Hoje" junto do título |
