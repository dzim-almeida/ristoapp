# Dashboard 15 — Frontend: faixa de avisos "Pede ação hoje"

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (escrita em 2026-12-05; carregando, erro e celular sem frame, ver P9) |
| Camada       | Frontend |
| Dependências | Dashboard 07 (base), 09 (`useStock` e `DESTINATIONS.stock`) e 12 (`purchasesPendingSchema` e `DESTINATIONS.purchasesPending`) |
| Bloqueia     | — |
| Referência   | [Acordo do dashboard](../../docs/dashboard/ACORDO.md) decisões 2, 28, 42, 73 e 75; Figma GI3 `1802:1761` (`figma/LINKS.md`) |

> **Revisão 1 (2026-12-05) — decisão 77 do acordo do dashboard (F12 da `feat/count-and-label`):** o aviso "Zerados" usa o mesmo número e o mesmo atalho do card "Estoque abaixo do mínimo": só insumos sem estoque com mínimo, e o atalho abre `estoque` com `?nivel=below_minimum_out_of_stock&status=active` (Dashboard 09, Revisão 3).

---

## 1. Objetivo

Mostrar, entre o cabeçalho e os quatro cards do topo, uma faixa de uma linha com o que pede ação **hoje**, com um atalho por aviso. Os cards mais abaixo continuam como estão: a faixa só aponta para o que não pode ficar no fim da página.

## 2. Escopo

**Dentro do escopo**
- A faixa, os cinco avisos, os estados e os atalhos.

**Fora do escopo**
- Rota nova no backend: a faixa usa `GET /dashboard/stock` e `GET /dashboard/purchases-pending`.
- Valores em R$, detalhes ou outros avisos além dos da §5. "Validade a revisar" e lotes que vencem em 24 horas não entram (acordo, decisão 75).
- Dispensar ou silenciar um aviso.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/dashboard/composables/useAlertStrip.ts` (+ `.test.ts`) | criar | Junta as duas consultas e monta a lista de avisos (§5) |
| `features/dashboard/components/AlertStrip.vue` (+ `.test.ts`) | criar | §6 |
| `features/dashboard/views/DashboardView.vue` | alterar | A faixa entre `DashboardHeader` e os cards do topo |
| `features/dashboard/views/DashboardView.stories.ts`, `fixtures.ts`, `README.md` | alterar | Estados da §6; arquivos novos |

## 4. Contrato consumido

- `stock` (Dashboard 03 §5): `below_minimum.out_of_stock` e `expiry.expired`. É a mesma consulta da seção "Estoque" (a chave não leva o período, Dashboard 07).
- `purchases-pending` (Dashboard 06 §5): `pendings.counts_awaiting_validation`, `pendings.counts_overdue` e `pendings.sales_overdue`. A faixa pede **sempre o período padrão** (`mode=last_interval`), para não piscar quando a pessoa troca o período; no modo padrão é a mesma chave da seção, sem requisição a mais.

## 5. Avisos

Nesta ordem; o que está em zero não aparece.

| Aviso | Fonte | Texto (um · vários) | Marca | Destino |
|-------|-------|---------------------|-------|---------|
| Zerados | `out_of_stock` | "{n} insumo zerado" · "{n} insumos zerados" | vermelha | `estoque` com `?nivel=out_of_stock&status=active` |
| Vencidos | `expired` | "{n} lote vencido" · "{n} lotes vencidos" | vermelha | `producao-lotes` com `?situacao=vencido` |
| A validar | `counts_awaiting_validation` | "{n} contagem a validar" · "{n} contagens a validar" | âmbar | `contagem-visao-geral` |
| Atrasadas | `counts_overdue` | "{n} contagem atrasada" · "{n} contagens atrasadas" | âmbar | `contagem-visao-geral` |
| Vendas | `sales_overdue` | "Vendas lançadas até {dd/mm}" (de `posted_until`) | âmbar | `vendas` |

Os destinos são os de `DESTINATIONS` (Dashboard 09 e 12): o número da faixa e o do card abrem a mesma população. Quem nunca lançou venda não recebe `sales_overdue` (decisões 28 e 42).

## 6. Comportamento

- Cartão em uma linha, fundo âmbar claro, com o rótulo **"Pede ação hoje"** à esquerda; cada aviso é um link com ponto colorido, texto e "›". Sem espaço, os avisos quebram para a linha de baixo (proposta para tablet e celular, sem frame).
- **Sem nenhum aviso**, com as duas consultas carregadas: a faixa **não é renderizada**.
- **Carregando** (qualquer das duas sem dado ainda): um `BaseSkeleton` da altura da faixa.
- **Erro** numa das consultas: a faixa mostra os avisos da outra, o texto "Não foi possível ver todos os avisos." e o botão "Tentar novamente" (refaz a que falhou). Erro nunca faz a faixa sumir. Os dois textos são **proposta** (sem frame).
- Trocar o período não muda a faixa.
- Acessível: região com nome "Pede ação hoje", avisos em lista; o sentido está no texto, não só na cor.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Sem rota nova | As duas rotas que a página já pede têm os cinco números |
| D2 | Some quando não há aviso | Acordo, decisão 73: a faixa não ocupa o topo à toa |
| D3 | Erro aparece na própria faixa | Sumir pareceria "nada pendente" |
| D4 | Pendências pedidas no período padrão | Elas ignoram o período; sem isso a faixa recarregaria a cada troca do seletor |

## 8. Ajustes em outras specs

- Dashboard 07: a chave de `stock` não leva o período (revisão 2 de lá).

## 9. Critérios de aceite

- [ ] A faixa fica entre o cabeçalho e os cards do topo e mostra só os avisos maiores que zero, na ordem da §5.
- [ ] Cada aviso abre a tela de destino na mesma população do número (conferido no navegador).
- [ ] Sem aviso, não há faixa; com uma consulta em erro, a faixa avisa e deixa tentar de novo.
- [ ] Trocar o período não muda nem faz piscar a faixa.
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes; a tela confere com o frame GI3 (skill `verify`).

## 10. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `useAlertStrip.test.ts` | Os cinco avisos na ordem, com singular e plural; zerados somem |
| 2 | `useAlertStrip.test.ts` | `sales_overdue` nulo: sem o aviso de vendas |
| 3 | `useAlertStrip.test.ts` | Pede `purchases-pending` no período padrão; trocar o período da URL não refaz as consultas da faixa |
| 4 | `useAlertStrip.test.ts` | Uma consulta em erro: avisos da outra e o sinal de incompleto |
| 5 | `AlertStrip.test.ts` | Cada aviso leva ao destino da §5, com a query certa |
| 6 | `AlertStrip.test.ts` | Sem avisos não renderiza; carregando mostra o esqueleto |
| 7 | `AlertStrip.test.ts` | Erro: texto e "Tentar novamente" chama `refetch` da consulta que falhou |
| 8 | `AlertStrip.test.ts` | Região nomeada e lista |
| 9 | `DashboardView.test.ts` | A faixa vem antes dos cards do topo |
