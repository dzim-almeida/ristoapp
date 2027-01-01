# Navegação — Histórico de alterações

## 2026-12-31 — NAV-03: página inicial por perfil e Painel só do admin
**Módulos afetados:** nav (`router.ts`, `shared/layout`), auth (guarda de rotas), dashboard (rota).
### Alterado
- Login, "/" e "Início" abrem a tela do trabalho de cada perfil: Painel (admin), Estoque (estoquista) e Produções (cozinheiro).
- "Painel" saiu do menu do estoquista e do cozinheiro; `/painel` aberto por eles leva ao início deles, sem "Acesso negado".
- A trilha do Painel mostra "Início › Painel"; os avisos dizem "Voltar ao início".

## 2026-12-31 — Filtro nas telas de contagem não volta ao topo
**Módulos afetados:** nav (`router.ts`), stock-count (frontend)
### Corrigido
- `scrollBehavior`: com `meta.keepScrollOnFilter`, um filtro na query mantém a posição; trocar só de página continua indo ao topo.

## 2026-12-19 — Purchasing 14: Fornecedores nas rotas de Compras
**Módulos afetados:** nav (rotas), purchasing e inventory (frontend).
### Alterado
- `/compras/fornecedores`, `/novo` e `/:supplierId` são filhas de `compras` (admin e estoquista pelo pai; item "Compras" ativo, sem subitem); `/estoque/fornecedores…` redirecionam mantendo a `query`. `SUPPLIERS_ROUTE_NAME` saiu de `shared/layout/MainLayout/navigation.ts`.

## 2026-11-13 — NAV-02 Área do dispositivo: cliente HTTP e rota-mãe
**Módulos afetados:** nav (`router.ts`), components (`shared/api/device.ts`), production, recipes e operational (listas de rotas)
### Adicionado
- `deviceHttp` e `setDeviceHandlers` em `shared/api/device.ts`; `RouteMeta.device`.
- Rota `/dispositivo` com o `DeviceLayout`, as filhas declaradas pelas features e o curinga do aparelho.
- `productionDeviceRoutes`, `recipesDeviceRoutes` e `operationalDeviceRoutes` (vazias até as specs seguintes).
- Testes em `shared/api/device.test.ts` e `router.test.ts`.

## 2026-10-08 — Stories da AppShell após o Inventory
**Módulos afetados:** nav (stories), inventory (causa)
### Corrigido
- `src/AppShell.stories.ts`: as stories "em desenvolvimento" abriam `/app/estoque`, que desde o Inventory 05 renderiza o `InventoryView` real. Sem Pinia no Storybook, o setup falhava em `useAuthStore()` e o render quebrava com "Cannot read properties of undefined (reading 'notice')". Agora abrem `/app/movimentacoes`, e as stories viraram `ModuleUnderConstruction` e `ModuleUnderConstructionPhone`.
- `src/AppShell.stories.ts`: pelo menu, Estoque (e subpáginas) e Configurações → Equipe quebravam do mesmo jeito. A story agora monta o contexto do `main.ts` sem dados: Pinia com sessão de admin, `CURRENT_USER` lido dessa sessão e um `QueryClient` sem retry. O Storybook não chama `configureSession`, então nenhuma requisição sai do navegador, e essas telas mostram o próprio erro de carga.
### Decisões
- A AppShell mostra o shell e deixa navegar por todo o menu (usuário). Ela não tem dados de exemplo: a tela de um módulo pronto com dados fica nas stories da própria feature. Sem spec (correção pequena, aprovada na conversa).

## 2026-10-01 — NAV-01 Revisões 4 e 5
**Módulos afetados:** nav (rotas e testes), settings, team
### Alterado
- Revisão 4 (Team 04): `settingsRoutes` vira `createSettingsRoutes(pages)`, rota-mãe só para admin que redireciona para `/configuracoes/equipe`; `SettingsView.vue` removida.
- Revisão 5: `src/router.test.ts` compila as páginas preguiçosas num `beforeAll`, sem a falha intermitente por tempo no caso 05.

## 2026-09-29 — NAV-01 Rotas dos módulos e tela "em desenvolvimento"
**Módulos afetados:** nav, components (`BaseEmptyState`, `MainLayout`), auth (destinos, guarda e título)
### Adicionado
- Seis módulos em `features/` (`route.ts` + view), rota-mãe com o `MainLayout` e a rota `nao-encontrada`.
- `BaseEmptyState`, `ModuleUnderConstruction` e `NotFoundView`, com stories e testes.
- `router.ts`: `createAppRouter`, título da aba, rolagem e recarga única em falha de import dinâmico.
- `src/router.test.ts` (casos 01–13, 17, 18) e `src/AppShell.stories.ts`.
### Alterado
- `main.ts` cria o router com `createWebHistory`.
- Destinos `home` → Painel (`HOME_ROUTE_NAME`) na guarda, no login, no cadastro e na tela de acesso negado.
- Título da aba: da guarda para o router, "{Página} · RistoApp".
### Removido
- `SessionPreviewView` (página inicial provisória da Spec 12) e o teste dela.
- Rota curinga pública que levava a `home`.
### Decisões
- Composição das rotas no `router.ts`, e não em `shared/` (usuário): `shared/` não importa de `features/`.
- Arquivos de rota no singular (`route.ts`) e seis pastas de módulo (usuário, Etapa 0).
