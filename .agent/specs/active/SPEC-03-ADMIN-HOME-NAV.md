# NAV-03 — Painel só do admin e o início de cada papel

| Campo        | Valor |
|--------------|-------|
| Status       | Em andamento (desde 2026-12-05) |
| Camada       | Frontend (`router`, `features/auth`, `features/dashboard`, `shared/layout`) |
| Dependências | NAV-01, NAV-02, Auth 12 (guarda de rotas); sem dependência de backend |
| Bloqueia     | Dashboard 07 (feature do painel) |
| Referência   | [Acordo do dashboard](../../docs/dashboard/ACORDO.md) decisões 29 e 52; F13 |

> Os arquivos abaixo foram conferidos em `origin/feat/count-and-label` (2026-12-03).

---

## 1. Objetivo

Hoje o Painel é a home de todos os papéis (`HOME_ROUTE_NAME = 'painel'`) e a rota dele não tem `roles` (F13). O painel novo mostra R$ de estoque e CMV, então é **só do admin** (decisão 29): o estoquista começa no Estoque e o cozinheiro em Produções. Como o Painel é também o destino do login, da raiz `/`, do "Início" do breadcrumb e do "Voltar ao início" da tela de acesso negado, tirar o papel dele sem outra regra deixaria o estoquista e o cozinheiro num laço de "Acesso negado". Esta spec dá a cada papel o seu início.

## 2. Escopo

**Dentro do escopo**
- `roles: ['admin']` na rota do Painel.
- Função `homeRouteNameFor(role)` com o início de cada papel.
- A guarda de rotas leva quem não é admin da rota do Painel ao início dele (sem "Acesso negado").
- Testes de rota, de guarda e de menu que mudam.

**Fora do escopo**
- A tela do Painel (Dashboard 07 a 12) e o backend (`403 FORBIDDEN_ROLE`, Dashboard 01).
- Mudar o menu do estoquista ou do cozinheiro além de sumir o item "Painel".
- Início do aparelho compartilhado (`/dispositivo`): não muda.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/dashboard/route.ts` | alterar | `meta.roles: ['admin']` |
| `frontend/src/shared/layout/MainLayout/navigation.ts` | alterar | `STOCK_HOME_ROUTE_NAME`, `PRODUCTION_HOME_ROUTE_NAME` e `homeRouteNameFor` (§6.1) |
| `frontend/src/features/auth/route.ts` | alterar | A guarda manda o não-admin do Painel para o início do papel (§6.2) |
| `frontend/src/features/auth/route.test.ts` | alterar | Casos 4 a 8 (§10) |
| `frontend/src/router.test.ts` | alterar | Casos 1 a 3 e 9 a 11; ajusta dois testes existentes (§10) |
| `frontend/src/shared/layout/MainLayout/navigation.test.ts` | criar | Caso 12 |
| `frontend/src/features/dashboard/README.md` | alterar | A linha de `route.ts` diz "só admin" |

Conferido no código (2026-12-03):
- `features/dashboard/route.ts` declara `/painel` (nome `painel`, `HOME_ROUTE_NAME`) sem `roles`, com `nav: { icon: LayoutGrid, order: 10 }`.
- A guarda de `features/auth/route.ts` (`installAuthGuard`) já lê `meta.roles` de **todos** os registros casados (`hasRequiredRoles`) e leva ao nome `forbidden` quem não tem o papel; o menu (`useNavigation`) esconde os itens com `roles` que o papel não tem.
- Usam o nome `painel` como destino: o `redirect` de `''` em `router.ts`, o login e a troca de senha (`useLogin`, `useChangePassword`, que mandam `{ name: HOME_ROUTE_NAME }` e `parseRedirect` ou o padrão), o `ForbiddenView` ("Voltar ao início") e o "Início" do breadcrumb. **Todos passam pela guarda** (são navegações), então a regra mora nela e nenhum desses arquivos muda.
- O estoque tem a rota `estoque` (redireciona para `estoque-visao-geral`) e `roles: ['admin', 'stockist']`; `producao` (redireciona para `producao-visao-geral`) não tem `roles`.
- `router.test.ts` define `SESSION` como admin e o teste do menu do cozinheiro espera `['Painel', 'Fichas Técnicas', 'Produções', 'Minhas movimentações', 'Compras']`.

## 4. Contrato da API

Nenhum. O `403` do backend (Dashboard 01) é a defesa real; a guarda do frontend é conveniência (como já diz o comentário de `installAuthGuard`).

## 5. Schemas

Nenhum.

## 6. Especificação técnica

### 6.1. `homeRouteNameFor`

```ts
// shared/layout/MainLayout/navigation.ts
export const HOME_ROUTE_NAME = 'painel'            // the admin's home (unchanged)
export const STOCK_HOME_ROUTE_NAME = 'estoque'     // the stockist's home: the parent redirects to the overview
export const PRODUCTION_HOME_ROUTE_NAME = 'producao' // the cook's home

export function homeRouteNameFor(role: string | null): string {
  if (role === 'stockist') return STOCK_HOME_ROUTE_NAME
  if (role === 'cook') return PRODUCTION_HOME_ROUTE_NAME
  return HOME_ROUTE_NAME
}
```

Os nomes são texto (`shared/` não importa de `features/`, como `HOME_ROUTE_NAME` e `LOGOUT_ROUTE_NAME` já são). `role` desconhecido ou `null` volta ao Painel, que decide por papel (§6.2).

### 6.2. Guarda

Na guarda de `installAuthGuard`, **depois** das checagens de login e **antes** da de papéis:

```ts
if (to.name === HOME_ROUTE_NAME && auth.isAuthenticated && auth.role !== null && auth.role !== 'admin') {
  return { name: homeRouteNameFor(auth.role), replace: true }
}
```

Efeito: o estoquista que abre `/`, `/painel`, o login ou o "Início" cai em Estoque; o cozinheiro, em Produções, sempre sem passar por "Acesso negado". Quem não é admin e abre um endereço **dentro** de outro módulo restrito continua em "Acesso negado" (como hoje). O `redirect=` do login para `/painel` de um estoquista também cai em Estoque (a navegação passa pela guarda).

### 6.3. Rota do Painel

`meta: { title: 'Painel', nav: { icon: LayoutGrid, order: 10 }, roles: ['admin'] }`. O item some do menu do estoquista e do cozinheiro (regra existente do menu); os pontos de entrada do estoquista e do cozinheiro são os itens "Estoque" e "Produções" que eles já têm. O breadcrumb "Início" continua levando a `painel`, que redireciona.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A regra de "início do papel" mora na guarda, não em cada ponto que leva ao `painel` | São cinco pontos (raiz, login, troca de senha, acesso negado, breadcrumb); todos navegam para o nome `painel` e passam pela guarda, então um desvio resolve todos e nenhum arquivo de tela muda |
| D2 | O início do estoquista é `estoque` e o do cozinheiro `producao` | Decisão 29 e 52 do acordo; ambos têm redirect para a visão geral; o cozinheiro não vê quantidade de estoque (decisão 122 das contagens) e tem Produções livre para todos os papéis |
| D3 | `forbidden` fica só para endereços de outros módulos restritos | Mandar o estoquista ao Painel e dizer "Acesso negado" seria um beco; o painel não é uma "área proibida" para ele, é só a home de outro papel |
| D4 | Papel `null` (sem empresa) segue para `painel` | Sem papel conhecido a guarda não decide; o backend recusa (`403`) e a tela de acesso negado cobre |
| D5 | A guarda do frontend continua conveniência | O backend recusa estoquista e cozinheiro no painel (`FORBIDDEN_ROLE`) |

## 8. Ajustes em outras specs

- **NAV-01** (revisão 4 a aplicar): "o Painel passa a ser só do admin; `HOME_ROUTE_NAME` é o início do admin e cada papel tem o seu (NAV-03)".
- **Auth 12 / NAV-01 §10.6** (destino pós-login): "o destino é o início do papel (NAV-03)".

## 9. Critérios de aceite

- [ ] O Painel só aparece no menu do admin.
- [ ] Estoquista abre `/`, `/painel` e o login e cai em Estoque; cozinheiro cai em Produções; nenhum dos dois vê "Acesso negado" nesses caminhos.
- [ ] O admin continua abrindo o Painel como início.
- [ ] Endereços de módulos restritos continuam em "Acesso negado" para quem não tem o papel.
- [ ] "Voltar ao início" na tela de acesso negado leva ao início do papel.
- [ ] Suíte completa do frontend (`npm run test`, `vue-tsc`, lint) e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`router.test.ts`**

1. A rota do Painel declara `roles: ['admin']` e continua com `nav` (ajusta o caso "has the dashboard as HOME_ROUTE_NAME").
2. Menu do admin sem mudança; menu do **estoquista** sem "Painel"; menu do **cozinheiro** vira `['Fichas Técnicas', 'Produções', 'Minhas movimentações', 'Compras']` (ajusta o caso do menu do cozinheiro, que esperava "Painel" primeiro).
3. Os dez módulos continuam com nome, título, ícone e ordem única por papel.
9. Estoquista em `/`: acaba em `estoque-visao-geral`; cozinheiro em `/`: acaba em `producao-visao-geral`; admin em `/`: `painel`.
10. Estoquista e cozinheiro em `/painel` seguem para o início do papel (sem passar por `forbidden`), e a navegação é por `replace` (o botão voltar não os devolve ao Painel).
11. Estoquista em `/login` já autenticado vai para Estoque; admin, para o Painel; cozinheiro, para Produções.

**`features/auth/route.test.ts`** (guarda isolada, com rotas de teste)

4. Com `roles: ['admin']` no Painel, o admin entra nele.
5. Estoquista na rota de nome `painel`: redireciona para a rota `estoque`.
6. Cozinheiro na rota de nome `painel`: redireciona para a rota `producao`.
7. Estoquista numa rota que exige `admin` e não é o Painel (ex.: `/estoque/categorias` para o cozinheiro): continua em `forbidden`.
8. Sem papel (`null`): a guarda não desvia e a rota decide (`forbidden`); sem sessão: vai para o login como hoje, com `redirect` omitido quando o destino é o Painel.

**`shared/layout/MainLayout/navigation.test.ts`**

12. `homeRouteNameFor('admin')` é `painel`; `'stockist'` é `estoque`; `'cook'` é `producao`; `null` e valor desconhecido são `painel`.

**Testes existentes a conferir (não devem quebrar)**

- `ForbiddenView.test.ts` e `useLogin.test.ts`/`useChangePassword.test.ts` usam um router de teste com `painel` e não instalam a guarda: seguem iguais.
- `MainLayout.test.ts` monta `/painel` com um usuário de teste: se o usuário for estoquista ou cozinheiro e a guarda não estiver instalada, nada muda; se instalar a guarda, o teste passa a usar admin.

## Progresso (temporário — remover ao concluir)
- [x] Spec ativada na `feat/dashboard-front` (2026-12-05)
- [x] Testes escritos, ainda não rodados (vermelho não conferido): casos 4 a 8 em `features/auth/route.test.ts`, 1, 2 e 9 a 11 em `router.test.ts`, 12 em `shared/layout/MainLayout/navigation.test.ts` (novo)
- [ ] Rodar os testes e ver falhar por asserção
- [ ] Implementar `homeRouteNameFor` e as constantes em `navigation.ts`, o desvio na guarda (`features/auth/route.ts`) e `roles: ['admin']` em `features/dashboard/route.ts`
- [ ] README da feature `dashboard`, verificação completa, revisão, CHANGELOG do `nav`, notas de revisão na NAV-01
- Bloqueios: o usuário não quer worktree (2026-12-05); o frontend pausa até o backend terminar e retoma no checkout principal
