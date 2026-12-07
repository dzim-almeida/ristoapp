# `frontend/src/features/dashboard/` — Painel inicial do administrador

> Base da feature do painel (Dashboard 07): cliente do contexto e das seis seções, cabeçalho, invólucro de seção, estados e acesso negado. As seções ganham o conteúdo nas specs 08 a 12 e 14, e a faixa "Pede ação hoje" na 15.

## Propósito

Mostra o painel do administrador, a única página do papel `admin` (NAV-03). O painel não tem filtro de período: cada card tem o seu ciclo (decisões 120 e 121). Cada seção tem a própria consulta e falha sozinha (decisão 37).

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `dashboardRoutes`. Rota filha do `MainLayout` (NAV-01), `roles: ['admin']` (NAV-03) |
| `views/` | Página `DashboardView.vue`: contexto e seis seções em paralelo, acesso negado, esqueleto da primeira carga |
| `schemas/` | `context.schema.ts` (contrato do `GET /dashboard/context`) e `financial.schema.ts` (contrato do `GET /dashboard/financial`); datas, cortes e valores em R$ ficam como texto |
| `composables/` | `useDashboardContext.ts`, `useDashboardSection.ts` (consulta de cada seção) `useFinancial.ts` (a seção financeira, com os filtros de ciclo de cada card), `useCountHistory.ts` (evolução por contagem) e `useStock.ts` (valor e saúde do estoque, sem filtro) `useSalesMenu.ts` (vendas e cardápio, com a categoria da seção) `useProductionCount.ts` (produção e contagens, sem filtro) `usePurchasesPending.ts` (compras e pendências, com o ciclo do card de compras) e `useAlertStrip.ts` (a faixa "Pede ação hoje", com `buildAlerts`) |
| `components/` | Cabeçalho, invólucro de seção, erro, esqueleto, acesso negado e selo de tempo; da visão financeira (Dashboard 08): `FinancialSection` (junta tudo), `FinancialCards` (os quatro cards do topo), `CmvCycleCard` (CMV do ciclo e a conta), `LossesByCause` (perdas por causa), `CycleSelect` (filtro de ciclo por card), `VariationLine`, `MetricCard` e `NoCycleCard`; do estoque (Dashboard 09): `StockSection`, `StockValueCard`, `DonutChart`, `BelowMinimumCard` e `ExpiryRisksCard`; de vendas e cardápio (Dashboard 10): `SalesMenuSection`, `SalesPerformanceCard`, `RankingList` e `MenuCostsCard`; de produção e contagens (Dashboard 11): `ProductionCountSection`, `YieldCard`, `YieldBar` e `ReliabilityCard`; de compras e pendências (Dashboard 12): `PurchasesPendingSection`, `TopPurchasesCard` e `PendingsCard`; a faixa "Pede ação hoje" (Dashboard 15): `AlertStrip` |
| `service.ts` | `dashboardService.getContext()` e `getSection(name, query, schema)` |
| `constants.ts` | Nomes das seções, `STALE_TIME_MS`, `SELECTOR_CYCLES`, `dashboardKeys` e as causas de perda (rótulos e cores) |
| `types.ts` | Tipos do contrato e `SectionState` |
| `utils.ts` | Datas do ciclo sem fuso, "Posição de", rótulo dos ciclos, variação e motivo sem comparação, sinal do R$, `cleanQuery` e `retryOnce` |
| `fixtures.ts` | Contextos de teste: 8 ciclos, 3 ciclos e nenhum |

## Dependências

- Usa `shared/api` (cliente, envelope e erros), `shared/components` (`Base*`), `shared/utils/decimal` (R$), `shared/layout/MainLayout/navigation` (`homeRouteNameFor`) e `features/auth/store` (papel da sessão, só na tela de acesso negado).
- Os atalhos das telas ("Ver … ›") não existem ainda: estão adiados (Dashboard 08, "Atalhos adiados").
- Nenhuma outra feature importa esta.

## Testes

Cada arquivo tem o seu `.test.ts` ao lado. `route.test.ts` cobre o `roles: ['admin']`, e `router.test.ts` (fora da pasta) testa o roteador.

## Docs e specs

- [`dashboard/CHANGELOG.md`](../../../../.agent/docs/dashboard/CHANGELOG.md): histórico do módulo
- [`specs/dashboard/`](../../../../.agent/specs/dashboard/README.md): Dashboard 07 (esta base) e as seguintes
