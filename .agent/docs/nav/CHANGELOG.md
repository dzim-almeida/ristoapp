# Navegação — Histórico de alterações

## 2026-12-02 — NAV-03 Navegação de Configurações por grupos
**Módulos afetados:** nav (`router.ts`), settings, components (`shared/layout/MainLayout`), team, operational
### Adicionado
- `SettingsLayout`: "← Configurações", o grupo, o título, a descrição, as ações da página (`PageActions`) e as abas do grupo (`BaseRouteTabs`), só na própria página do grupo.
- Grupos (`SETTINGS_GROUPS`) e `meta.settingsGroup`, `settingsOrder`, `settingsTabs` e `description` nas rotas; o breadcrumb ganha o grupo (Início › Configurações › Restaurante › Equipe).
- `/minha-conta/*` redireciona para `/configuracoes/*`.
### Alterado
- `/configuracoes` vira a página inicial (provisória até a Settings 04), aberta a todos e sem redirecionamento; cada página declara os próprios papéis. "Configurações" aparece no menu lateral de todos os cargos.
- Meu PIN em `/configuracoes/meu-pin` (grupo Minha Conta, só cozinheiro).
- Rodapé do menu lateral com as iniciais, o nome do usuário e o restaurante; menu do avatar com nome, e-mail, selo do cargo, as páginas da conta, "Configurações" e "Sair", sem o seletor de tema.
- `TeamView`, `DevicesView` e `MyPinView` sem o `<h1>` próprio: o título vem do layout.
### Removido
- `SettingsView.vue` (abas planas da Operational 06).
### Decisões
- Revisões 1 a 3 na NAV-03 (cargo e restaurante no `CurrentUser`, cabeçalho só na página do grupo com ações por `Teleport`, rota-mãe sem nome).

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
