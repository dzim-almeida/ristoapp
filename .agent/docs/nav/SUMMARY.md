# Navegação — Resumo da implementação

_Última atualização: 2026-10-01 (NAV-01, Revisões 4 e 5)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Rotas | Rota-mãe `/` com o `MainLayout` (carregado sob demanda) e os seis módulos: Painel (`/painel`), Estoque, Movimentações, Contagem, Compras e Configurações, cada um com `meta.title` e `meta.nav` | NAV-01 |
| Módulos | `features/<módulo>/route.ts` + `views/<Módulo>View.vue` (hoje, "em desenvolvimento") | NAV-01 |
| Telas | `ModuleUnderConstruction` (título e ícone do `meta`, "Voltar ao Painel" fora do Painel) e `NotFoundView` ("Página não encontrada" dentro do layout) | NAV-01 |
| Primitivo | `BaseEmptyState` em `@/shared/components` | NAV-01 |
| Router | `/` → Painel; pós-login, pós-cadastro e "Voltar ao início" → Painel; título "{Página} · RistoApp"; rolagem (posição salva, âncora, topo); uma recarga por sessão quando falta o arquivo de uma página | NAV-01 |
| Stories | "Layout/AppShell" com as rotas reais (Estoque e Painel em desenvolvimento, página não encontrada; desktop e celular) | NAV-01 |

## Arquivos principais
- `frontend/src/router.ts`: `routes`, `createAppRouter(history, { reload })`, `scrollBehavior`, `tabTitle`
- `frontend/src/features/{dashboard,inventory,movements,stock-count,purchasing,settings}/`
- `frontend/src/shared/layout/MainLayout/ModuleUnderConstruction.vue`, `NotFoundView.vue`
- `frontend/src/shared/components/BaseEmptyState/`
- `frontend/src/router.test.ts`, `frontend/src/AppShell.stories.ts`

## Como usar / integrar
- **Módulo novo:** criar `features/<módulo>/route.ts` com a rota filha (caminho relativo, `name`, `meta.title`, `meta.nav` com `icon` e `order` de 10 em 10) e espalhá-la na rota-mãe do `router.ts`.
- **Construir um módulo existente:** trocar só a view `features/<módulo>/views/<Módulo>View.vue`. Subrotas (`/estoque/itens/:id`) só com `meta.title`; o item do módulo continua ativo.
- **Router em testes e stories:** `createAppRouter(createMemoryHistory(), { reload: vi.fn() })` + `installAuthGuard(router)`.
- Toda rota da área interna precisa de `meta.title` (breadcrumb e título da aba); cada página tem um único `<h1>`.

## Pendências conhecidas
- Roteiro manual da Etapa 5 com o backend no ar: login → Painel, "Sair" → login, `/compras` sem sessão → login → `/compras`.
- Validação do design da tela "em desenvolvimento" (NAV-01 D1, V3 do plano).
- Permissões por perfil na navegação (depende do módulo de cargos).
