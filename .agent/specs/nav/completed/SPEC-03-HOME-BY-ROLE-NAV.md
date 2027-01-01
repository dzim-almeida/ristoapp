# NAV 03 — Página inicial por perfil e Painel só do admin

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (rotas) |
| Dependências | [NAV-01](./SPEC-01-MODULES-NAV.md) |
| Bloqueia     | [Dashboard 09](../../dashboard/completed/SPEC-09-FRONT-PAGE-NUMBERS-STOCK-DASHBOARD.md) |
| Referência   | [Especificação do Painel](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §7: só o admin vê o Painel; o estoquista abre em Estoque e o cozinheiro em Produções |

> **Revisão 1 (2026-12-31, implementação):** o caso 03 da NAV-01 ("toda página é carregada sob demanda") passa a pular a rota do início, que tem um componente vazio e não uma tela. Sair ou perder a sessão no Painel guarda o endereço (`?redirect=/painel`), como em qualquer módulo: antes o Painel era o início e não guardava. `operational/device/guard.test.ts` não mudou: ali `/painel` é só uma rota comum do app, não o início. O roteador do Storybook (`.storybook/preview.ts`) e a story do `MainLayout` acompanham o nome novo.

---

## 1. Objetivo

Hoje todos entram pelo Painel. A API do Painel só responde ao admin, então os outros dois perfis cairiam num erro. Cada um passa a entrar na tela do seu trabalho.

## 2. Escopo

**Dentro do escopo:** destino do login, de "/", de "Início" e dos botões de voltar; papel exigido em `/painel`; texto dos botões.
**Fora do escopo:** a tela do Painel; o aparelho da cozinha (`/dispositivo`), que tem início próprio; permissões da API, que já existem.

## 3. Regra

| Perfil | Entra em | Rota |
|--------|----------|------|
| Admin | Painel | `painel` |
| Estoquista | Estoque | `estoque` |
| Cozinheiro | Produções | `producao` |

- Um endereço guardado no login (`?redirect=`) continua valendo antes da regra.
- `/painel` aberto por quem não é admin leva ao início dele, e não a "Acesso negado". Até hoje era a primeira tela de todos, e muita gente a tem aberta ou nos favoritos. As páginas abaixo de `/painel` (Dashboard 15) seguem a regra comum: "Acesso negado".
- O item "Painel" some do menu do estoquista e do cozinheiro. O menu já faz isso com `meta.roles`.

## 4. Arquivos afetados

| Arquivo (`frontend/src/`) | Ação | O quê |
|---------|------|-------|
| `shared/layout/MainLayout/navigation.ts` | alterar | `HOME_ROUTE_NAME = 'inicio'`: o endereço "/", que nunca aparece na tela |
| `router.ts` | alterar | A rota `''` passa a ter `name: HOME_ROUTE_NAME` e componente vazio, no lugar do `redirect` |
| `features/auth/constants.ts` | alterar | `HOME_BY_ROLE: Record<Role, string>` e `DASHBOARD_ROUTE_NAME = 'painel'` |
| `features/auth/route.ts` | alterar | §5 |
| `features/dashboard/route.ts` | alterar | Nome `'painel'` próprio e `meta.roles: ['admin']` |
| `shared/layout/MainLayout/NotFoundView.vue`, `ModuleUnderConstruction.vue` | alterar | "Voltar ao Painel" → "Voltar ao início" |
| `AppShell.stories.ts`, `shared/layout/MainLayout/MainLayout.stories.ts` | conferir | As duas usam a constante ou o caminho; o caminho `/app/painel` continua |

`useLogin.ts`, `useRegister.ts`, `useChangePassword.ts` e `ForbiddenView.vue` já usam `HOME_ROUTE_NAME` e não mudam.

**Testes que mudam:** os roteadores de teste que declaram `name: 'painel'` como início passam a `'inicio'`: `useLogin`, `useRegister`, `useChangePassword`, `usePasswordReset`, `ForbiddenView`, `LoginForm`, `RegisterForm`, `auth/route`, `App` e `operational/device/guard`. Em `router.test.ts`, os casos 04, 05 e 07 da NAV-01 passam a esperar o destino por perfil, e o caso 01 dos menus perde "Painel" para o cozinheiro. `MainLayout.test.ts` troca só o texto do botão.

## 5. Guarda de rotas (`auth/route.ts`)

Depois de confirmar a sessão, na ordem:

```ts
// The home has no screen of its own: each role opens where it works (NAV-03)
const home = () => ({ name: HOME_BY_ROLE[auth.role ?? 'admin'], replace: true })

if (to.name === HOME_ROUTE_NAME) return home()
if (!hasRequiredRoles(to, (roles) => auth.hasRole(...roles))) {
  // It was everyone's first screen: an old tab or bookmark goes to the user's home
  return to.name === DASHBOARD_ROUTE_NAME ? home() : { name: 'forbidden', replace: true }
}
```

Fica na guarda, e não num `beforeEnter` da rota: ao voltar de "sem conexão", o `App.vue` repete a navegação para o mesmo endereço, e o `beforeEnter` não roda de novo nesse caso.

## 6. Trilha do topo

Sem mudança de código. Como a rota "Início" nunca é a tela aberta, o Painel passa a mostrar **"Início › Painel"**, como no Figma, e os demais módulos continuam iguais.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | "Início" vira um endereço próprio que decide pelo perfil, e quem usa a constante não muda |
| D2 | `/painel` sem permissão leva ao início da pessoa, para não receber quem trabalha todo dia com "Acesso negado" |
| D3 | "Voltar ao início" nos avisos: serve aos três perfis |

## 8. Critérios de aceite

- [x] Login, "/" e "Início" levam cada perfil à tela da §3.
- [x] Estoquista e cozinheiro não veem "Painel" no menu, e `/painel` os leva ao início deles.
- [x] Um link com destino guardado continua levando ao destino.
- [x] Voltar de "sem conexão" em "/" abre a tela certa.
- [x] O aparelho da cozinha não muda.

## 9. Casos de teste

**`auth/route.test.ts`**
1. "/" com sessão de admin, estoquista e cozinheiro: `painel`, `estoque` e `producao`.
2. "/login" com sessão: o início do perfil; com `?redirect=/estoque`, o destino guardado.
3. "/" sem sessão: login, sem `redirect`.
4. Cozinheiro em `/painel`: o início dele. Cozinheiro em outra rota só do admin: "Acesso negado".
5. "/" sem conexão e depois com conexão, com `force: true`: abre o início do perfil.

**`router.test.ts`**
6. Cada rota de `HOME_BY_ROLE` existe e aceita o perfil dela (protege contra renomear uma rota).
7. O menu do admin tem "Painel"; o do estoquista e o do cozinheiro, não.
8. A trilha do Painel: "Início" com link e "Painel" sem link.

**`MainLayout.test.ts`**
9. "Página não encontrada" e "em desenvolvimento" mostram "Voltar ao início".
