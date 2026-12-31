# Navegação — Resumo da implementação

_Última atualização: 2026-12-31 (NAV-03: página inicial por perfil)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Rotas | `/compras/fornecedores`, `/compras/fornecedores/novo` e `/compras/fornecedores/:supplierId` (filhas de `compras`, só admin e estoquista pelo pai, item "Compras" ativo; os endereços antigos `/estoque/fornecedores…` redirecionam e mantêm a `query`, Purchasing 14); `/compras` é a lista de Compras (rota-mãe `compras` com `redirect` para `compras-lista`, só admin e estoquista; o cozinheiro não vê o item nem entra pela URL, Purchasing 05) | Purchasing 01, 05 e 14 |
| Rotas | Rota-mãe `/` com o `MainLayout` (carregado sob demanda) e os seis módulos: Painel (`/painel`), Estoque, Movimentações, Contagem, Compras e Configurações, cada um com `meta.title` e `meta.nav` | NAV-01 |
| Módulos | `features/<módulo>/route.ts` + `views/<Módulo>View.vue` (hoje, "em desenvolvimento") | NAV-01 |
| Telas | `ModuleUnderConstruction` (título e ícone do `meta`, "Voltar ao início") e `NotFoundView` ("Página não encontrada" dentro do layout) | NAV-01 |
| Primitivo | `BaseEmptyState` em `@/shared/components` | NAV-01 |
| Router | `/` (rota `inicio`, sem tela própria), pós-login, pós-cadastro e "Voltar ao início" → início do perfil: admin em Painel, estoquista em Estoque, cozinheiro em Produções (`HOME_BY_ROLE`, NAV-03); `/painel` é só do admin e leva os outros perfis ao início deles; título "{Página} · RistoApp"; rolagem (posição salva, âncora, topo); uma recarga por sessão quando falta o arquivo de uma página | NAV-01 e NAV-03 |
| Stories | "Layout/AppShell" com as rotas reais (Movimentações e Painel em desenvolvimento, página não encontrada; desktop e celular), navegável pelo menu: sessão de admin e QueryClient sem dados | NAV-01 |

## Arquivos principais
- `frontend/src/router.ts`: `routes`, `createAppRouter(history, { reload })`, `scrollBehavior`, `tabTitle`
- `frontend/src/features/{dashboard,inventory,movements,stock-count,purchasing,settings}/`
- `frontend/src/shared/layout/MainLayout/ModuleUnderConstruction.vue`, `NotFoundView.vue`
- `frontend/src/shared/components/BaseEmptyState/`
- `frontend/src/router.test.ts`, `frontend/src/AppShell.stories.ts`

## Como usar / integrar
- **Módulo novo:** criar `features/<módulo>/route.ts` com a rota filha (caminho relativo, `name`, `meta.title`, `meta.nav` com `icon` e `order` de 10 em 10) e espalhá-la na rota-mãe do `router.ts`.
- **Construir um módulo existente:** trocar só a view `features/<módulo>/views/<Módulo>View.vue`. Subrotas (`/estoque/itens/:id`) só com `meta.title`; o item do módulo continua ativo. A story "Layout/AppShell" tem a sessão e um QueryClient vazio, sem API: a view real abre pelo menu e mostra o erro de carga. Se a story abre a rota desse módulo, aponte-a para outro ainda em desenvolvimento; a tela com dados fica nas stories da feature.
- **Router em testes e stories:** `createAppRouter(createMemoryHistory(), { reload: vi.fn() })` + `installAuthGuard(router)`.
- Toda rota da área interna precisa de `meta.title` (breadcrumb e título da aba); cada página tem um único `<h1>`.

## Pendências conhecidas
- Roteiro manual da Etapa 5 com o backend no ar: login → Painel, "Sair" → login, `/compras` sem sessão → login → `/compras`.
- Validação do design da tela "em desenvolvimento" (NAV-01 D1, V3 do plano).
- Permissões por perfil na navegação (depende do módulo de cargos).
