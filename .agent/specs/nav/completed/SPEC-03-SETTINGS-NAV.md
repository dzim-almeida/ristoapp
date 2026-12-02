# NAV-03 — Navegação de Configurações por grupos, rodapé do menu e menu do usuário

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | UI 17 (`BaseRouteTabs`), NAV-01 (rotas da área logada), Team 04 e Operational 06/07 (páginas atuais de Configurações e Minha conta) |
| Bloqueia     | Settings 04, Auth 23, Settings 05, Settings 06 |
| Referência   | [acordo do `settings`](../../../docs/settings/ACORDO.md) decisões 1 a 4, 8, 21 e 43; Figma "01 · Meu Perfil" (`1433:2257`), "12 · Menu do usuário aberto" (`1434:7324`) e o componente "Aside / Restaurante" (`1408:1425`) |

> **Aprovação (2026-12-01):** escrita e aprovada na série de Configurações com as recomendações do agente (instrução do usuário: parar só em decisão importante).

> **Revisão 1 (2026-12-01, aprovada pela coordenação da série):** o layout não lê a store do `auth` (UI-03 rev. 3). Para o rodapé e o menu:
> - `CurrentUser` ganha `companyName` (o `company.trade_name` da sessão), e `toCurrentUser` recebe esse terceiro argumento;
> - `role` passa a vir de um mapa `admin → Administrador`, `stockist → Estoquista`, `cook → Cozinheiro`, o que resolve o `TODO(cargos)`;
> - o `secondary` sai: o rodapé mostra o restaurante, e o menu mostra o e-mail e o selo do cargo separados.
>
> Arquivos acrescentados: `shared/layout/MainLayout/useCurrentUser.ts`, `main.ts` e `AppShell.stories.ts`.

> **Revisão 2 (2026-12-01, aprovada pela coordenação da série):** título duplicado. O `SettingsLayout` desenha o cabeçalho só na própria página do grupo (o registro com `settingsGroup`). Numa subpágina com cabeçalho próprio (`/configuracoes/equipe/novo`) ele renderiza só o `RouterView`.
> - As ações da página vão ao lado do título por um `Teleport` (`PageActions` e `PAGE_ACTIONS_TARGET` em `shared/layout/MainLayout`). Sem o layout, as ações ficam no lugar.
> - `TeamView`, `DevicesView` e `MyPinView` perdem o `<h1>` e a descrição, que vão para o `meta.description` das rotas. "Cadastrar dispositivo" fica no espaço de ações, como "Adicionar Membro" (divergência intencional do frame 13, que o põe no card).
>
> Arquivos acrescentados: as três views, `TeamView.test.ts`, `MyPinView.test.ts`, `PageActions.vue` e `PageActions.test.ts`.

> **Revisão 3 (2026-12-02, implementação):**
> - **Rota-mãe sem nome.** O nome `configuracoes` fica na rota índice (a página inicial), senão um link pelo nome não renderiza o índice. O `useNavigation` passa a ler o nome do item lateral e do ativo pelo filho vazio (`landingName`, como a Equipe), e o `router.test.ts` caso 01 aceita o nome do índice.
> - **Página inicial provisória.** Até a Settings 04, a rota índice usa o `ModuleUnderConstruction`.
> - **Breadcrumb.** O grupo chega ao `shared` como `meta.breadcrumbGroup` (texto), gravado por `createSettingsRoutes` a partir do `settingsGroup`: o `shared` não conhece os rótulos dos grupos.
> - **Menu do avatar.** "Configurações" é fixo (`SETTINGS_ROUTE_NAME` em `navigation.ts`, como o `LOGOUT_ROUTE_NAME`), na posição 30. Meu PIN usa `accountMenu.order` 40. Meu Perfil (10) e Senha (20) vêm com a Auth 23.
> - **Rodapé.** Nome em `text-sm` (14), não 15 do frame: a escala da UI-01 não tem 15.
> - **Meu PIN.** O card mantém a largura atual (`max-w-xl`), agora alinhado à esquerda. A descrição é o texto atual do `operational`; o frame 14 tem outro texto e o card em largura total (redesenho fora do escopo).
> - **Testes.** No `team/route.test.ts`, o refresh falha por padrão no `beforeEach`: a primeira navegação de um teste sem `push` chamava a API real e derrubava o teste seguinte.
> - **Stories.** `AppShell` ganha `SettingsGroupPage`, `SettingsTeamPage` e `SettingsGroupPagePhone`. Axe sem violações nas stories novas. O `heading-order` no estado de erro da `DeviceTable` (`h3` após o `h1`) já existia antes.
> - **Fora da lista:** `features/settings/route.test.ts`, `features/operational/README.md`, `shared/layout/README.md`, `shared/layout/MainLayout/navigation.ts` (contrato `breadcrumbGroup`, `SETTINGS_ROUTE_NAME` e `PAGE_ACTIONS_TARGET`), `router.test.ts`.

---

## 1. Objetivo

Trocar a rota-mãe de Configurações, hoje só do admin, com redirecionamento e abas planas (Team 04, Operational 06), pela navegação aprovada:
- `/configuracoes` é a página inicial, aberta a todos os logados;
- cada página pertence a um **grupo** (Minha Conta, Preferências, Estação de Trabalho, Restaurante) e mostra "← Configurações", o nome do grupo e as abas só do seu grupo;
- o breadcrumb ganha o nível do grupo;
- o rodapé do menu lateral mostra o usuário e o restaurante;
- o menu do avatar ganha os atalhos da conta.

## 2. Escopo

**Dentro do escopo**
- `createSettingsRoutes` com grupos (`meta.settingsGroup`) e papéis por página; a rota-mãe sem papel e sem redirecionamento; o componente da rota-mãe (`SettingsLayout`).
- Caminhos: as páginas atuais mantêm os caminhos (`/configuracoes/equipe`, `/configuracoes/equipe/novo`, `/configuracoes/dispositivos`). `/minha-conta/meu-pin` passa a ser `/configuracoes/meu-pin`, e a rota antiga redireciona.
- Breadcrumb com o grupo (`useNavigation`).
- `AppSidebarUserCard`: iniciais e nome do usuário, nome do restaurante abaixo (decisão 8).
- `AppUserMenu`: itens da conta (decisão 43) e saída do seletor de tema desativado.
- Item "Configurações" do menu lateral visível para todos os cargos.

**Fora do escopo**
- A página inicial (Settings 04) e as páginas novas (Auth 23, Settings 05 e 06): cada spec registra a sua rota no grupo certo.
- O sino (Settings 06).

## 3. Rotas e grupos

| Grupo (`settingsGroup`) | Página | Caminho | Papéis | Spec que cria a tela |
|-------------------------|--------|---------|--------|----------------------|
| — | Configurações (início) | `/configuracoes` | todos | Settings 04 |
| `account` "Minha Conta" | Meu Perfil | `/configuracoes/perfil` | todos | Auth 23 |
| | Senha e Segurança | `/configuracoes/senha` | todos | Auth 23 |
| | Sessões Ativas | `/configuracoes/sessoes` | todos | Auth 23 |
| | Termos e Privacidade | `/configuracoes/termos` | todos | Auth 23 |
| | Meu PIN | `/configuracoes/meu-pin` | cozinheiro | existente (Operational 07), movida aqui |
| `preferences` "Preferências" | Aparência | `/configuracoes/aparencia` | todos | Settings 05 |
| | Notificações | `/configuracoes/notificacoes` | admin, estoquista | Settings 06 |
| `station` "Estação de Trabalho" | Impressora e dispositivo | `/configuracoes/estacao` | todos | Settings 05 |
| `restaurant` "Restaurante" | Dados da Empresa | `/configuracoes/empresa` | admin | Settings 05 |
| | Parâmetros Operacionais | `/configuracoes/parametros` | admin | Settings 05 |
| | Equipe | `/configuracoes/equipe` | admin | existente (Team 04/05); **sem abas** (decisão 3) |
| | Dispositivos operacionais | `/configuracoes/dispositivos` | admin | existente (Operational 06) |

- A ordem das abas de cada grupo é a da tabela (`meta.settingsOrder`).
- `RouteMeta` ganha `settingsGroup?: SettingsGroup`, `settingsOrder?: number` e `settingsTabs?: false` (para a Equipe).
- O `settings` continua sem importar as páginas das outras features: o `router.ts` junta as rotas e passa a `createSettingsRoutes`, como hoje.

## 4. `SettingsLayout` (componente da rota-mãe, `features/settings/views/`)

- Na página inicial, só renderiza o `RouterView`.
- Numa página de grupo:
  - link "← Configurações" para a página inicial;
  - nome do grupo em maiúsculas pequenas (11 semibold, `text-muted`) acima do título;
  - título da página (24 bold) e a descrição (`meta.description`);
  - `BaseRouteTabs` com as páginas do grupo visíveis para o papel, exceto quando a página tem `settingsTabs: false`.
- Substitui o `SettingsView.vue` atual (Operational 06), que é removido.

## 5. Breadcrumb

`useNavigation().breadcrumb`: entre "Configurações" e a página, entra o item do grupo (só texto, sem link), vindo de `meta.settingsGroup`. Exemplo: Início › Configurações › Estação de Trabalho › Impressora e dispositivo.

## 6. Menu lateral e menu do avatar

- **Rodapé (`AppSidebarUserCard`):** avatar com as iniciais do nome; nome do usuário (15 semibold); abaixo, o nome do restaurante, que é o `company.trade_name` da sessão e já é o nome exibido (Auth 18 D3). Continua informativo, sem clique (UI-03 D7).
- **Menu do avatar (`AppUserMenu`):**
  - cabeçalho com nome, e-mail e selo do cargo;
  - itens "Meu Perfil", "Senha e Segurança", "Configurações" e, só para o cozinheiro, "Meu PIN";
  - "Sair".

  O seletor de tema desativado sai (o tema fica em Aparência, Settings 05). Os itens vêm de `meta.accountMenu`, como hoje, e as páginas da Auth 23 declaram o seu.
- **Item "Configurações" do menu lateral:** sem `roles` na rota-mãe, aparece para todos.

## 7. Arquivos afetados

| Arquivo | Ação |
|---------|------|
| `frontend/src/features/settings/route.ts` | alterar (§3) |
| `frontend/src/features/settings/views/SettingsLayout.vue` | criar (§4) |
| `frontend/src/features/settings/views/SettingsView.vue` | remover |
| `frontend/src/features/settings/constants.ts` | criar (`SETTINGS_GROUPS`: rótulos e ordem) |
| `frontend/src/features/settings/README.md` | alterar |
| `frontend/src/router.ts` | alterar (meta das rotas existentes de `team` e `operational`; redirecionamento de `/minha-conta/*`) |
| `frontend/src/features/team/route.ts` | alterar (`settingsGroup: 'restaurant'`, `settingsOrder`, `settingsTabs: false`, `description`) |
| `frontend/src/features/operational/route.ts` | alterar (Dispositivos operacionais no grupo `restaurant`; Meu PIN em `/configuracoes/meu-pin`, grupo `account`) |
| `frontend/src/shared/layout/MainLayout/useNavigation.ts` | alterar (§5) |
| `frontend/src/shared/layout/MainLayout/AppSidebarUserCard.vue` | alterar (§6) |
| `frontend/src/shared/layout/MainLayout/AppUserMenu.vue` | alterar (§6) |
| Testes: `router.test.ts`, teste de rotas do `operational`, `MainLayout.test.ts`, testes do `team` com caminho, `SettingsLayout.test.ts` (novo) | alterar/criar |
| Stories: `MainLayout.stories.ts`, `AppShell.stories.ts` | alterar |

## 8. Decisões desta spec

- **D1. Caminhos planos em `/configuracoes/*`**, com o grupo só na `meta`. Os links e testes atuais de Equipe e Dispositivos continuam valendo, e só o Meu PIN muda de caminho (com redirecionamento).
- **D2. O grupo é metadado, não rota aninhada.** Evita um nível de URL que não é página.
- **D3. O papel de cada página fica na própria rota.** A guarda de papéis (Auth 12) já aplica, e a página inicial esconde os cards pelo mesmo `meta.roles`.

## 9. Ajustes em outras specs

- **Team 04 e Operational 06/07 (concluídas):** nota de revisão (rota-mãe, abas e caminho do Meu PIN).

## 10. Critérios de aceite

- [x] `/configuracoes` abre para os três cargos; páginas do grupo Restaurante dão "Acesso negado" para estoquista e cozinheiro.
- [x] `/minha-conta/meu-pin` redireciona para `/configuracoes/meu-pin`.
- [x] Equipe sem abas; Dados da Empresa, Parâmetros e Dispositivos com as abas do grupo Restaurante (verificado quando as páginas existirem).
- [x] Breadcrumb com o grupo; rodapé com usuário e restaurante; menu do avatar com os itens da §6.
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passando.

## 11. Casos de teste

1. `createSettingsRoutes`: rota-mãe sem `roles` e sem `redirect`; as filhas mantêm o próprio `roles`.
2. Abas do grupo: em Dispositivos operacionais, o admin vê Dados da Empresa, Parâmetros, Equipe e Dispositivos; na Equipe, nenhuma aba.
3. Cozinheiro em Minha Conta vê a aba Meu PIN; admin e estoquista não.
4. Breadcrumb de `/configuracoes/dispositivos`: Início › Configurações › Restaurante › Dispositivos operacionais.
5. `/minha-conta/meu-pin` redireciona para `/configuracoes/meu-pin`.
6. Item "Configurações" do menu lateral visível para o cozinheiro.
7. Rodapé: iniciais, nome do usuário e nome do restaurante da sessão.
8. Menu do avatar: os itens da §6 por cargo; sem o seletor de tema.
9. "← Configurações" leva à página inicial.
