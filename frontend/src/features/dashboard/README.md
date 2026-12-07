# `frontend/src/features/dashboard/` — Painel inicial do administrador

> Base da feature do painel (Dashboard 07): cliente do contexto e das seis seções, cabeçalho, invólucro de seção, estados e acesso negado. As seções ganham o conteúdo nas specs 08 a 12 e 14, e a faixa "Pede ação hoje" na 15.

## Propósito

Mostra o painel do administrador, a única página do papel `admin` (NAV-03). O painel não tem filtro de período: cada card tem o seu ciclo (decisões 120 e 121). Cada seção tem a própria consulta e falha sozinha (decisão 37).

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `dashboardRoutes`. Rota filha do `MainLayout` (NAV-01), `roles: ['admin']` (NAV-03) |
| `views/` | Página `DashboardView.vue`: contexto e seis seções em paralelo, acesso negado, esqueleto da primeira carga |
| `schemas/` | `context.schema.ts`: contrato zod do `GET /dashboard/context` (datas e cortes como texto) |
| `composables/` | `useDashboardContext.ts` e `useDashboardSection.ts`: consultas do contexto e de cada seção |
| `components/` | Cabeçalho, invólucro de seção, erro, esqueleto, acesso negado e selo de tempo |
| `service.ts` | `dashboardService.getContext()` e `getSection(name, query, schema)` |
| `constants.ts` | Nomes das seções, `STALE_TIME_MS`, `SELECTOR_CYCLES` e `dashboardKeys` |
| `types.ts` | Tipos do contrato e `SectionState` |
| `utils.ts` | Datas do ciclo sem fuso, "Posição de", rótulo dos ciclos, `cleanQuery` e `retryOnce` |
| `fixtures.ts` | Contextos de teste: 8 ciclos, 3 ciclos e nenhum |

## Dependências

- Usa `shared/api` (cliente, envelope e erros), `shared/components` (`Base*`), `shared/layout/MainLayout/navigation` (`homeRouteNameFor`) e `features/auth/store` (papel da sessão, só na tela de acesso negado).
- Nenhuma outra feature importa esta.

## Testes

Cada arquivo tem o seu `.test.ts` ao lado. `route.test.ts` cobre o `roles: ['admin']`, e `router.test.ts` (fora da pasta) testa o roteador.

## Docs e specs

- [`dashboard/CHANGELOG.md`](../../../../.agent/docs/dashboard/CHANGELOG.md): histórico do módulo
- [`specs/dashboard/`](../../../../.agent/specs/dashboard/README.md): Dashboard 07 (esta base) e as seguintes
