# Navegação — Histórico de alterações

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
