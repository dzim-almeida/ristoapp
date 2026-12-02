# Team 04 — Tela de Gestão de Equipe

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-02) — revisão 4 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Team 01 (lista e resumo), Team 03 (ciclo de vida), UI-04 (componentes), UI-01 a UI-03, NAV-01 (rotas), Spec 12 (guarda) |
| Bloqueia     | Team 05 (cadastro na tela e nova senha provisória) |
| Referência   | [ADR-001](../../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md); [acordo do `team`](../../../docs/team/claude/MEMORY.md) decisões 3, 4, 10 a 13, 20, 21, 24, 27 e §3.2; Figma "Gestão de Equipe - RistoApp (Light)" (`225-2`, [`LINKS.md`](../../../docs/team/figma/LINKS.md)) |

> **Revisão 5 (2026-10-08) — filtros (decisão do usuário, junto da Inventory 05 Revisão 3):** o selo "Filtro ativo" da busca (Revisão 4) sai; os seletores de cargo e de status ficam destacados quando em uso (`BaseSelect` `highlighted`, UI-04 Revisão 6) e a busca tem o X do design (`BaseInput` `clearable`, UI-01 Revisão 8) no lugar do X azul do navegador, limpando e aplicando na hora. O status já começava em "Todos os Status". Caso 31 e caso novo do X em `components.test.ts`.

> **Revisão 4 (2026-10-02) — campo de busca mais largo (pedido do usuário):** a busca passa de cerca de 264 px para 392 px a 1280 px de janela (grupo de filtros com até 800 px, no lugar dos 672 px do Figma), e o campo usa `trailingSpace="wide"` (UI-01, Revisão 7): com o selo "Filtro ativo" visível, o texto termina 27 px antes dele e o placeholder cabe inteiro (219 px de texto em 238 px livres). Axe sem violações.

> **Revisão 3 (2026-10-01) — largura da tabela (decisão do usuário sobre o achado da Revisão 1, item 7):** resolvido pela densidade do `BaseTable` (UI-04, Revisão 2), e o corte do nome e do e-mail passa de `max-w-60` para `max-w-56`, para a tabela caber também no limite de 1024 px com um nome longo. Sem rolagem horizontal a partir de 1280 px de janela com a sidebar aberta.

> **Revisão 2 (2026-10-01) — [Team 05](./SPEC-05-FRONT-ADD-MEMBER-TEAM.md):** `teamRoutes` passa a ter a rota pai `equipe` (sem nome) com as filhas `''` (`name: 'equipe'`) e `novo` (`name: 'equipe-novo'`); o menu ganha "Gerar nova senha provisória" logo depois de "Editar dados"; o cabeçalho ganha "Adicionar Membro"; a `TeamView` lê o `teamNotice` do histórico e abre o diálogo da nova senha; o `useMemberActions` ganha a ação `reset-password`, `issued`, `finishPassword`, `discardPassword` e `announce`, e a mutação passa a ter `gcTime: 0`.

> **Revisão 1 (2026-10-01) — implementação:** (1) **Nomes reais (decisão do usuário):** `useNavigation.ts` e `useCurrentUser.ts` (no lugar de `use-navigation` e `use-current-user`); o `main.ts` passa `auth.role` ao `toCurrentUser`, que preenche o `accessRole`; a espera da busca usa `refDebounced` do `@vueuse/core`. (2) `SettingsView.vue` removida (autorizado pelo usuário; não tinha teste). (3) Os rótulos dos cargos ficam em `constants.ts` (`ROLE_LABELS`): o `useMemberActions` monta os títulos das confirmações e não pode importar de `components/`. (4) A tabela fica dentro do cartão da tela: o `TeamMembersTable` tira a borda e o raio do `BaseTable` com `[&>div]:rounded-none [&>div]:border-0`, sem prop nova no primitivo. (5) Foco depois da exclusão: o `useMemberActions` conta as exclusões (`removals`) e a view move o foco para o título da tabela (`h2` só para leitor de tela, `tabindex="-1"`); o composable não mexe no DOM. (6) Nome e e-mail longos são cortados (`max-w-60`, texto completo no `title`), para não alargar a tabela. (7) **Largura (achado):** com o selo "AGUARDANDO PRIMEIRO ACESSO" (D3), a tabela precisa de cerca de 990 px. Com a sidebar aberta, cabe a partir de ~1330 px de janela (em 1440 px: 1118 px, sem rolagem); entre 1024 e ~1330 px, rola ~30 px na horizontal com a coluna do colaborador fixa (comportamento do `BaseTable`); com a sidebar recolhida, cabe em 1280 px. Proposta ao usuário: densidade no `BaseTable` ou rótulo curto para o pendente. (8) Story `Team/TeamView` com o `QueryClient` já preenchido e a sessão no Pinia, sem chamar a API; axe sem violações na tela, com o menu de uma linha aberto e com a confirmação de exclusão aberta (foco em "Cancelar"). (9) Textos das confirmações exatamente como na §10.1. (10) Testes: casos 01–12 em `schemas/schemas.test.ts`, 13–17 em `route.test.ts`, 18–22 em `composables/useTeamFilters.test.ts`, 36–45 e 47–49 em `composables/useMemberActions.test.ts`, 26–35 e 46 em `components/components.test.ts`, 23–25 e a tela montada em `views/TeamView.test.ts`. (11) Notas da §12 aplicadas em NAV-01 (revisão 4), UI-03 (revisão 7) e Spec 11 (revisão 5).

---

## 1. Objetivo

Criar a tela **Gestão de Equipe** em `/configuracoes/equipe`, só para administradores:

1. Indicadores: total de colaboradores e quantos há em cada cargo.
2. Busca por nome ou e-mail, filtros de cargo e status, contador "Exibindo N membros" e paginação.
3. Tabela com colaborador, cargo, status, data de entrada e ações.
4. Ações de cada linha: editar nome e telefone, trocar cargo, desativar ou reativar e excluir um membro que ainda não fez o primeiro acesso.

O botão "Adicionar Membro" e a ação "Gerar nova senha provisória" ficam para a Team 05, que reaproveita o diálogo da senha.

## 2. Escopo

**Dentro do escopo**
- Feature `features/team/`: schemas, service, composables, componentes e a view.
- Rota `/configuracoes/equipe` dentro de Configurações, com `roles: ['admin']`.
- Sidebar: o item "Configurações" aparece só para admin (decisão 24).
- Filtros guardados na URL, para o F5 e o "Voltar" do navegador manterem a busca.
- Diálogo "Editar dados" e as confirmações de cargo, desativação e exclusão.

**Fora do escopo**
- "Adicionar Membro", `check-email`, diálogo da senha e "Gerar nova senha provisória" (Team 05). Esta spec deixa os pontos de encaixe prontos (§9.1 e §10.2).
- Abas "Notificações" e "Sistema & Segurança" (decisão 24).
- Cargo exibido na sidebar, como "Chef Executivo" (decisão 27).
- Ordenação por coluna (a ordem é fixa no backend, decisão 21).
- Lista em cartões no celular: a tabela rola na horizontal (UI-04 R5).

---

## 3. Inventário: o que o Figma mostra

| Elemento | Nesta spec |
|----------|------------|
| Breadcrumb "Início › Configurações › Equipe" | Sai das rotas (UI-03 R1): Configurações é a rota-mãe e Equipe a filha |
| Item "Configurações" na sidebar | Fica ativo dentro de `/configuracoes/equipe` (o Figma marca "Painel", sobra do mockup, como na UI-03 D2) |
| Título "Gestão de Equipe" e subtítulo | `h1` e parágrafo da página |
| Botão "Adicionar Membro" | Team 05 (slot `actions` do cabeçalho, §10.1) |
| Abas Equipe / Notificações / Sistema & Segurança | **Removidas** (decisão 24) |
| Quatro indicadores | `BaseStatCard` (§9.2) |
| Busca com selo "Filtro ativo" | `BaseInput` + `BaseBadge` no slot `trailing` (§9.3) |
| "Todos os Cargos" e "Todos os Status" | `BaseSelect` |
| "Exibindo 6 membros" | `meta.total_items` da lista |
| Tabela | `BaseTable` (§9.4) |
| Selo "Você" e cadeado na própria linha | §9.4 e §9.5 |
| Menu `⋮` | `BaseDropdownMenu` (§9.5) |
| Linha "Gabriel Toledo" atenuada | `rowMuted` para inativos |
| Rodapé "RISTOAPP MANAGEMENT SYSTEM…" e "Servidor Online" | Do `MainLayout` (UI-03 D9), nada a fazer aqui |

**Medidas finas** (espaços, tamanhos de fonte, cores exatas) são lidas pelo Figma MCP na implementação, como nas specs de UI. Os valores desta spec são o ponto de partida.

---

## 4. Estrutura de arquivos

```
frontend/src/
├── router.ts                                  # ALTERAR — Configurações recebe as rotas do team (§5.2)
├── shared/
│   ├── utils/phone.ts                         # ALTERAR — PHONE_MASK e formatPhone (§8.4)
│   └── layout/MainLayout/
│       ├── use-current-user.ts                # ALTERAR — accessRole (§5.3)
│       └── use-navigation.ts                  # ALTERAR — esconde itens pelo meta.roles (§5.3)
└── features/
    ├── auth/constants.ts                      # ALTERAR — PHONE_MASK passa a vir de shared/utils/phone
    ├── settings/
    │   ├── route.ts                           # ALTERAR — rota-mãe com filhas e redirecionamento (§5.1)
    │   └── views/SettingsView.vue             # REMOVER — "em desenvolvimento" deixa de ser usada
    └── team/
        ├── route.ts                           # CRIAR
        ├── service.ts                         # CRIAR
        ├── types.ts                           # CRIAR
        ├── constants.ts                       # CRIAR — chaves de cache, tamanho da página, textos
        ├── utils.ts                           # CRIAR — data de entrada, contador
        ├── schemas/
        │   ├── member.schema.ts               # CRIAR — resposta da API
        │   ├── filters.schema.ts              # CRIAR — filtros vindos da URL
        │   └── profile.schema.ts              # CRIAR — formulário "Editar dados"
        ├── composables/
        │   ├── useTeamFilters.ts              # CRIAR
        │   ├── useTeamMembers.ts              # CRIAR
        │   ├── useTeamSummary.ts              # CRIAR
        │   └── useMemberActions.ts            # CRIAR
        ├── components/
        │   ├── role-presentation.ts           # CRIAR — rótulo, ícone e tom de cada cargo e status
        │   ├── TeamSummaryCards.vue           # CRIAR
        │   ├── TeamFilters.vue                # CRIAR
        │   ├── TeamMembersTable.vue           # CRIAR
        │   ├── MemberRoleBadge.vue            # CRIAR
        │   ├── MemberStatusBadge.vue          # CRIAR
        │   ├── MemberActionsMenu.vue          # CRIAR
        │   └── EditMemberDialog.vue           # CRIAR
        └── views/
            └── TeamView.vue                   # CRIAR
```

- `role-presentation.ts` fica em `components/` porque importa ícones (componentes Vue), o que o `constants.ts` não pode (`rules/frontend-architecture.md` §2).
- O `team` lê a sessão só pela `features/auth/store.ts` e pelo tipo `Role` de `features/auth/types.ts`, a exceção aceita na regra §3.

---

## 5. Rota e navegação

### 5.1. Configurações vira rota-mãe — `features/settings/route.ts`

```ts
export function createSettingsRoutes(pages: RouteRecordRaw[]): RouteRecordRaw[] {
  return [
    {
      path: 'configuracoes',
      name: 'configuracoes',
      redirect: { name: 'equipe' },
      meta: { title: 'Configurações', nav: { icon: Settings, order: 60 }, roles: ['admin'] },
      children: pages,
    },
  ]
}
```

```ts
// features/team/route.ts
export const teamRoutes: RouteRecordRaw[] = [
  {
    path: 'equipe',
    name: 'equipe',
    component: () => import('./views/TeamView.vue'),
    meta: { title: 'Equipe' },
  },
]
```

- **`/configuracoes` leva a `/configuracoes/equipe`** enquanto a equipe for a única página. Quando houver outras, o redirecionamento dá lugar a uma página índice.
- **`roles: ['admin']` na rota-mãe** vale para todas as filhas (Spec 12 §4). Estoquista ou cozinheiro que digite o endereço vê "Acesso negado". Quem garante a permissão continua sendo o backend (`AdminContext`).
- **Breadcrumb e item ativo** saem do `meta` (UI-03 §10.8): "Início › Configurações › Equipe", com "Configurações" ativo na sidebar.
- A `SettingsView.vue` ("em desenvolvimento") é removida, com o teste dela.

### 5.2. Composição — `router.ts`

```ts
...createSettingsRoutes(teamRoutes),
```

no lugar de `...settingsRoutes`. O `router.ts` é o ponto de composição (NAV-01 revisão 3): `settings` não importa nada de `team`, e vice-versa.

### 5.3. Sidebar só com o que o usuário pode abrir — `use-navigation.ts`

Hoje a sidebar mostra toda rota com `meta.nav` (UI-03 §10.8). Com esta spec, um item cuja rota declara `meta.roles` **só aparece** se o cargo do usuário estiver na lista.

- O `use-current-user.ts` ganha `accessRole: string | null`: o cargo **técnico** da sessão (`admin`, `stockist`, `cook`), lido pelo mesmo caminho que o adaptador já usa para nome e e-mail. É diferente do `role` exibido, que continua `null` (decisão 27, `TODO(cargos)`).
- O `use-navigation.ts` filtra `items` com `!meta.roles || meta.roles.includes(accessRole)`. Sem sessão (`accessRole = null`), itens com `roles` não aparecem.
- Assim, "Configurações" aparece só para admin (decisão 24), e o próximo módulo restrito só precisa declarar `roles`.
- O cargo muda no próximo refresh (decisão 4); a sidebar acompanha sozinha, porque lê a sessão de forma reativa.

---

## 6. Contrato consumido

| Rota | Uso | Spec |
|------|-----|------|
| `GET /team/members?page&page_size&role&status&search` | Tabela | Team 01 §4.1 |
| `GET /team/members/summary` | Indicadores | Team 01 §4.2 |
| `PATCH /team/members/{id}/role` | Trocar cargo | Team 03 §4.2 |
| `PATCH /team/members/{id}/status` | Desativar e reativar | Team 03 §4.2 |
| `PATCH /team/members/{id}` | Editar nome e telefone | Team 03 §4.2 |
| `DELETE /team/members/{id}` | Excluir pendente | Team 03 §6.5 |

Erros que a tela trata: `404 MEMBER_NOT_FOUND`, `403 CANNOT_MODIFY_SELF`, `409 LAST_ADMIN_CANNOT_BE_REMOVED`, `409 MEMBER_ALREADY_VERIFIED`, `422 VALIDATION_ERROR` e `403 FORBIDDEN_ROLE` (quem abriu a tela deixou de ser admin).

---

## 7. Schemas

### 7.1. Resposta — `schemas/member.schema.ts`

```ts
export const memberRoleSchema = z.enum(['admin', 'stockist', 'cook'])
export const memberStatusSchema = z.enum(['active', 'pending', 'inactive'])

export const teamMemberSchema = z.object({
  id: z.uuid(),
  user_id: z.uuid(),
  name: z.string().min(1),
  email: z.string().min(1),
  phone: z.string().regex(/^\d{10,11}$/).nullable(),
  role: memberRoleSchema,
  status: memberStatusSchema,
  joined_at: z.iso.datetime({ offset: true }),
})

export const teamSummarySchema = z.object({
  total: z.number().int().nonnegative(),
  admin: z.number().int().nonnegative(),
  stockist: z.number().int().nonnegative(),
  cook: z.number().int().nonnegative(),
})
```

```ts
// types.ts
export type MemberRole = z.infer<typeof memberRoleSchema>
export type MemberStatus = z.infer<typeof memberStatusSchema>
export type TeamMember = z.infer<typeof teamMemberSchema>
export type TeamSummary = z.infer<typeof teamSummarySchema>

export interface TeamFilters {
  search: string        // '' = sem busca
  role: MemberRole | null
  status: MemberStatus | null
  page: number
}
```

- `memberRoleSchema` repete os valores do `roleSchema` do `auth`, porque a regra §3 não deixa importar schemas de outra feature. O teste 04 confere que os dois aceitam os mesmos valores (`satisfies` com o tipo `Role`, que pode ser importado).
- `email` com `z.string().min(1)`, pelo mesmo motivo da Spec 09 §4.1: o frontend não é mais restritivo que o backend.

### 7.2. Filtros na URL — `schemas/filters.schema.ts`

| Filtro | Parâmetro na URL | Valor inválido |
|--------|------------------|----------------|
| Busca | `busca` | Cortado em 100 caracteres |
| Cargo | `cargo` (`admin`, `stockist`, `cook`) | Ignorado (todos) |
| Status | `status` (`active`, `pending`, `inactive`) | Ignorado (todos) |
| Página | `pagina` (inteiro ≥ 1) | `1` |

```ts
export const teamQuerySchema = z.object({
  busca: z.string().trim().max(100).catch((ctx) => String(ctx.value ?? '').trim().slice(0, 100)).default(''),
  cargo: memberRoleSchema.nullable().catch(null).default(null),
  status: memberStatusSchema.nullable().catch(null).default(null),
  pagina: z.coerce.number().int().min(1).catch(1).default(1),
})
```

- Cada campo cai no padrão sozinho (`.catch`): um link com `?cargo=chef&busca=ana` ainda busca "ana".
- O `route.query` passa pelo mesmo tratamento de arrays do `parseRedirect` (Spec 10 §4.2): de `?cargo=a&cargo=b`, vale o primeiro.
- Filtros vazios **não** vão para a URL: `/configuracoes/equipe` sem nada é a lista completa.

### 7.3. Formulário "Editar dados" — `schemas/profile.schema.ts`

```ts
export const memberProfileFormSchema = z.object({
  name: z
    .string()
    .trim()
    .min(3, 'Informe o nome completo.')
    .max(150, 'O nome pode ter no máximo 150 caracteres.'),
  phone: z
    .string()
    .refine((v) => v.trim() === '' || isValidPhone(normalizePhone(v)), 'Telefone inválido. Informe DDD e número.'),
})

export type MemberProfileFormValues = z.infer<typeof memberProfileFormSchema>
```

Mesmas regras do cadastro (Spec 11 §5, `PersonName` e `BRPhone`); o telefone é opcional, como no backend (Team 03 §4.2). Vazio vira `phone: null` no envio.

---

## 8. Dados

### 8.1. Serviço — `service.ts`

```ts
export const teamService = {
  async listMembers(filters: TeamFilters): Promise<Paginated<TeamMember>> {
    const { data } = await http.get<unknown>('/team/members', { params: toListParams(filters) })
    return paginatedEnvelope(teamMemberSchema).parse(data)   // { data, meta }
  },
  async getSummary(): Promise<TeamSummary> { /* GET /team/members/summary, successEnvelope */ },
  async changeRole(memberId: string, role: MemberRole): Promise<TeamMember> { /* PATCH …/role */ },
  async changeStatus(memberId: string, isActive: boolean): Promise<TeamMember> { /* PATCH …/status */ },
  async updateProfile(memberId: string, body: { name: string; phone: string | null }): Promise<TeamMember> { /* PATCH … */ },
  async deleteMember(memberId: string): Promise<void> { /* DELETE …, 204 */ },
}
```

- `toListParams` manda `page`, `page_size = TEAM_PAGE_SIZE` (20) e só os filtros preenchidos (`search` com `trim`).
- As rotas do `team` **não** usam `skipAuthRefresh`: um access token vencido é renovado pelo interceptor, como em qualquer rota protegida.
- O `memberId` vai na URL com `encodeURIComponent`, mesmo sendo UUID validado, por hábito.

### 8.2. Consultas — `useTeamMembers` e `useTeamSummary`

```ts
// constants.ts
export const TEAM_PAGE_SIZE = 20
export const teamKeys = {
  all: ['team'] as const,
  members: (f: TeamFilters) => ['team', 'members', f] as const,
  summary: ['team', 'summary'] as const,
}
```

```ts
export function useTeamMembers(filters: Ref<TeamFilters>) {
  return useQuery({
    queryKey: computed(() => teamKeys.members(filters.value)),
    queryFn: () => teamService.listMembers(filters.value),
    placeholderData: keepPreviousData,
  })
}
```

- **`keepPreviousData`:** ao trocar de página ou filtro, a tabela antiga continua visível (com `aria-busy`) até a nova chegar, em vez de piscar o carregamento.
- Os dados ficam no cache do vue-query só em memória, e o `clearSession()` já limpa tudo no logout (Spec 09 §7.4). A lista não tem senha nem token; a senha provisória (Team 05) nunca passa por estas consultas.
- **Página além do fim** (ex.: o último membro da página 3 foi excluído): se `meta.total_pages > 0` e `pagina > total_pages`, a tela troca a URL para a última página, com `replace`.

### 8.3. Filtros — `useTeamFilters`

Lê o `route.query` com o `teamQuerySchema` e devolve `filters` (computado) e funções para mudar cada filtro.

| Mudança | Efeito na URL |
|---------|---------------|
| Digitar na busca | `busca` atualizada **300 ms** depois da última tecla; `pagina` volta para 1 |
| Escolher cargo ou status | Imediato; `pagina` volta para 1 |
| Trocar de página | `pagina` |
| "Limpar filtros" | Remove `busca`, `cargo`, `status` e `pagina` |

- Usa `router.replace`, e não `push`: digitar uma busca não enche o histórico de entradas. O F5 e um link copiado mantêm os filtros.
- O texto do campo de busca é estado local (atualiza a cada tecla); só o valor que vai para a URL espera os 300 ms.
- **Busca no Enter:** aplica na hora, sem esperar.

### 8.4. Telefone — `shared/utils/phone.ts`

O `PHONE_MASK` (hoje em `features/auth/constants.ts`, Spec 11 revisão 2) passa para `shared/utils/phone.ts`, porque o `team` também o usa e não pode importar do `auth`. Entra também:

```ts
/** "11987654321" → "(11) 98765-4321". Valor fora do formato volta como veio. */
export function formatPhone(digits: string): string
```

O `features/auth/constants.ts` passa a reexportar o `PHONE_MASK` de `shared`, sem mudar nada no cadastro.

---

## 9. Componentes

### 9.1. Página — `views/TeamView.vue`

```
<section aria-labelledby="team-title">
  Cabeçalho
    h1#team-title "Gestão de Equipe"
    p "Gerenciamento de membros, acessos e cargos da unidade atual."
    slot de ações à direita                ← "Adicionar Membro" entra pela Team 05
  BaseAlert tone="success" live            ← resultado da última ação (§10.3)
  TeamSummaryCards
  BaseCard (sem padding interno nas laterais, como no Figma)
    TeamFilters + "Exibindo N membros"
    TeamMembersTable
    BasePagination
  BaseConfirmDialog                        ← uma instância, dirigida pelo useMemberActions (§10)
  EditMemberDialog
</section>
```

A view só monta: lê `useTeamFilters`, `useTeamMembers`, `useTeamSummary` e `useMemberActions`, e repassa por props (`rules/frontend-architecture.md` §2).

### 9.2. Indicadores — `TeamSummaryCards.vue`

`<ul>` com quatro `BaseStatCard` em grade (4 colunas a partir de 1024 px, 2 a partir de 640 px, 1 abaixo).

| Rótulo | Valor | Ícone | Tom |
|--------|-------|-------|-----|
| Total de Colaboradores | `total` | `Users` | `neutral` |
| Administradores | `admin` | `Shield` | `brand` |
| Estoquistas | `stockist` | `Boxes` | `violet` |
| Cozinheiros | `cook` | `ChefHat` | `amber` |

- Contam só membros ativos, pendentes incluídos (decisão 20). Não mudam com os filtros.
- Carregando: `loading` em cada cartão. Com erro: os cartões mostram "—", e o erro aparece uma vez só, no lugar da tabela (§9.4), para não repetir a mesma mensagem.

### 9.3. Filtros — `TeamFilters.vue`

| Controle | Componente | Detalhe |
|----------|------------|---------|
| Busca | `BaseInput type="search"` | Ícone `Search`, placeholder "Buscar por nome ou e-mail...", `maxlength="100"`, rótulo oculto "Buscar colaborador" |
| Selo "Filtro ativo" | `BaseBadge tone="brand" size="sm"` no slot `trailing` da busca | Aparece quando **algum** filtro está ativo (busca, cargo ou status) |
| Cargo | `BaseSelect` | "Todos os Cargos" (`null`), Administrador, Estoquista, Cozinheiro; `label="Filtrar por cargo"` |
| Status | `BaseSelect` | "Todos os Status" (`null`), Ativo, Aguardando primeiro acesso, Inativo; `label="Filtrar por status"` |
| Contador | Texto | "Exibindo **6** membros"; "Exibindo **1** membro"; carregando a primeira vez: nada |

- O contador fica numa região `aria-live="polite"`: quem usa leitor de tela ouve quantos resultados a busca trouxe.
- Abaixo de 768 px, os controles empilham e o contador vai para a linha de baixo.

### 9.4. Tabela — `TeamMembersTable.vue`

`BaseTable` com `caption="Membros da equipe"`, `rowKey = (m) => m.id` e `rowMuted = (m) => m.status === 'inactive'`.

| Coluna | Conteúdo |
|--------|----------|
| Colaborador | `BaseAvatar` (iniciais) + nome em `font-semibold` + selo "Você" (`BaseBadge neutral size="sm"`) na própria linha + e-mail abaixo em `text-muted` |
| Cargo | `MemberRoleBadge` |
| Status | `MemberStatusBadge` |
| Data de entrada | `joined_at` em `dd/mm/aaaa`, no fuso do navegador (`Intl.DateTimeFormat('pt-BR')`), dentro de `<time datetime>` |
| Ações (`hideLabel`) | `MemberActionsMenu`, ou o cadeado na própria linha |

| Estado | O que aparece |
|--------|---------------|
| Primeira carga | 5 linhas de esqueleto (`loading`) |
| Trocando de página ou filtro | Linhas atuais com `aria-busy="true"` e opacidade reduzida |
| Nenhum resultado com filtros | `BaseEmptyState` "Nenhum colaborador encontrado" / "Ajuste a busca ou os filtros." + botão "Limpar filtros" |
| Erro ao carregar | `BaseEmptyState` "Não foi possível carregar a equipe" / mensagem do `ApiError` + botão "Tentar novamente" (`refetch` da lista e do resumo) |

- **"Você"** é a linha em que `user_id` é igual ao `auth.user.id` da sessão.
- **Avatar:** todos em `tone="neutral"`, e a linha "Você" em `brand`. O Figma usa uma cor por pessoa, mas o `BaseAvatar` só tem esses dois tons (UI-03 §10.1); cores por pessoa ficam para uma revisão do primitivo, se o design insistir (D4).
- Sem lista vazia "de verdade": o próprio admin sempre aparece sem filtros.

### 9.5. Selos — `MemberRoleBadge.vue` e `MemberStatusBadge.vue`

`role-presentation.ts` concentra o mapa, usado também pelos filtros, pelo menu e pelos diálogos:

| Cargo | Rótulo | Ícone | Tom do selo |
|-------|--------|-------|-------------|
| `admin` | Administrador | `Shield` | `brand` |
| `stockist` | Estoquista | `Boxes` | `violet` |
| `cook` | Cozinheiro | `ChefHat` | `amber` |

| Status | Texto | Tom | Ponto |
|--------|-------|-----|-------|
| `active` | ATIVO | `success` | sim |
| `pending` | AGUARDANDO PRIMEIRO ACESSO | `info` | sim |
| `inactive` | INATIVO | `neutral` | sim |

- Selo de status em pílula maiúscula com ponto (`shape="pill" uppercase dot`), como no Figma; o pendente usa o tom `info` da UI-04, que o Figma não mostra (D3).
- Na linha inativa, o selo de cargo fica `neutral` (o Figma o mostra cinza), mantendo o ícone.

### 9.6. Menu da linha — `MemberActionsMenu.vue`

Gatilho: `BaseIconButton` com `EllipsisVertical` e `label="Ações para {nome}"` (nome acessível único por linha).

| Item | Quando aparece | Efeito |
|------|----------------|--------|
| Editar dados (`Pencil`) | Sempre | Abre "Editar dados" (§10.2) |
| Seção "Cargo": rádio Administrador / Estoquista / Cozinheiro | Membro não inativo | Escolher outro cargo pede confirmação (§10.1) |
| Desativar acesso (`UserX`) | `active` ou `pending` | Confirmação `danger` |
| Reativar acesso (`UserCheck`) | `inactive` | Executa direto, sem confirmação |
| Excluir (`Trash2`) | Só `pending` (decisão 13) | Confirmação `danger` |

- O menu emite `request(action, member)`; ele mesmo não chama nada (regra §2: componente não chama service).
- **Inativo não troca de cargo:** primeiro reativa. Evita mexer em quem não pode entrar e mantém o menu curto.
- **A própria linha não tem menu** (decisão 11 e acordo §3.2): no lugar dele, um `BaseIconButton` com `Lock`, `aria-disabled` e a dica "Seu próprio acesso não pode ser alterado aqui". A edição do próprio nome fica para a tela "Meu perfil", fora do escopo.
- A Team 05 acrescenta "Gerar nova senha provisória" entre "Editar dados" e a seção de cargo, pelo mesmo `request`.

---

## 10. Ações — `composables/useMemberActions.ts`

Um composable concentra as ações da tabela, para a view ter **um** diálogo de confirmação e **um** lugar que traduz erros.

```ts
type MemberAction =
  | { kind: 'change-role'; role: MemberRole }
  | { kind: 'deactivate' }
  | { kind: 'reactivate' }
  | { kind: 'delete' }
  | { kind: 'edit' }

export function useMemberActions() {
  // pending: ação aguardando confirmação (alimenta o BaseConfirmDialog)
  // editing: membro no diálogo "Editar dados"
  // dialogError: erro exibido dentro do diálogo aberto
  // notice: mensagem de sucesso acima dos indicadores
  // request(action, member), confirm(), cancel(), saveProfile(values)
}
```

- Todas as mutações usam `useMutation` e, no sucesso, `queryClient.invalidateQueries({ queryKey: teamKeys.all })`: a lista e os indicadores voltam do servidor. Não há atualização otimista: a ordem da lista e os contadores dependem de regras do backend (ativos primeiro, último admin).
- Uma ação por vez: enquanto uma roda, o confirmar fica em `loading` e os menus das linhas ficam bloqueados.

### 10.1. Confirmações

| Ação | Título | Texto | Botão | Tom |
|------|--------|-------|-------|-----|
| Trocar cargo | "Alterar o cargo de {nome} para {cargo}?" | "As permissões mudam no próximo acesso dele, em até 15 minutos." | "Alterar cargo" | `neutral` |
| Desativar | "Desativar o acesso de {nome}?" | "Ele não consegue mais entrar e sai do sistema em até 15 minutos. Você pode reativar depois." | "Desativar" | `danger` |
| Excluir pendente | "Excluir {nome} da equipe?" | "O cadastro e a senha provisória são apagados, e o e-mail fica livre para um novo cadastro." | "Excluir" | `danger` |

- Os "15 minutos" vêm do `ACCESS_TOKEN_EXPIRE_MINUTES` de produção (decisões 3 e 4), escritos no `constants.ts` como `SESSION_CUTOFF_TEXT`. Se o valor mudar no backend, muda o texto.
- **Reativar não pede confirmação:** é desfazível com um clique e não tira acesso de ninguém. O resultado aparece no aviso de sucesso (§10.3).
- O `BaseConfirmDialog` não fecha sozinho (UI-04 §10.2): fecha no sucesso; no erro, continua aberto com o erro dentro (§10.4).

### 10.2. "Editar dados" — `EditMemberDialog.vue`

`BaseDialog` `size="md"`, título "Editar dados", ícone `Pencil`.

| Campo | Componente | Detalhe |
|-------|------------|---------|
| Nome completo | `BaseInput` | `autocomplete="off"`, `autocapitalize="words"`; inicia com o nome atual |
| Telefone | `BaseInput` | `type="tel"`, `mask` com `PHONE_MASK`, opcional; inicia com `formatPhone(phone)` |
| E-mail | Texto, não editável | "{email}" e, abaixo, "O e-mail não pode ser alterado." (decisão 12) |

- Rodapé: "Cancelar" e "Salvar" (`loading` durante o envio). O formulário segue o padrão TanStack Form das Specs 10 e 11 (Revisão 3).
- Envio: `{ name: trim, phone: normalizePhone || null }`, sempre os dois campos (Team 03 §4.2).
- Sem mudança nenhuma, "Salvar" fecha sem chamar a API.
- `autocomplete="off"`: o navegador não deve sugerir o nome **do admin** ao editar o nome de outra pessoa.

### 10.3. Aviso de sucesso

`BaseAlert tone="success" live` acima dos indicadores, com uma frase por ação:

| Ação | Mensagem |
|------|----------|
| Cargo | "{nome} agora é {cargo}." |
| Desativar | "O acesso de {nome} foi desativado." |
| Reativar | "O acesso de {nome} foi reativado." |
| Excluir | "{nome} foi excluído da equipe." |
| Editar | "Os dados de {nome} foram atualizados." |

Some depois de 6 segundos ou na próxima ação. O foco volta ao gatilho do menu da linha (a Reka já faz isso); se a linha sumiu (exclusão, ou a lista mudou de ordem), o foco vai para o título da tabela, para não se perder no `body`.

### 10.4. Erros

| Erro | Onde aparece | Depois |
|------|--------------|--------|
| `409 LAST_ADMIN_CANNOT_BE_REMOVED` | Dentro do diálogo, `BaseAlert danger` com a mensagem da API | O diálogo continua aberto; "Cancelar" fecha |
| `409 MEMBER_ALREADY_VERIFIED` | Dentro do diálogo | A lista é recarregada: o membro já aparece "Ativo" e o "Excluir" some |
| `404 MEMBER_NOT_FOUND` | Fecha o diálogo; aviso "Este colaborador não está mais na equipe. A lista foi atualizada." | Lista recarregada |
| `403 CANNOT_MODIFY_SELF` | Dentro do diálogo | Não deveria acontecer (a tela esconde a ação); a mensagem da API é exibida mesmo assim |
| `403 FORBIDDEN_ROLE` | — | A sessão é renovada (`auth.refresh()`); se o usuário deixou de ser admin, vai para "Acesso negado" |
| `422 VALIDATION_ERROR` (editar) | Abaixo de cada campo (`name`, `phone`) | Diálogo aberto |
| Rede, `5xx` | Dentro do diálogo, mensagem do `ApiError` | Diálogo aberto; o usuário tenta de novo |

---

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Configurações vira rota-mãe que redireciona para Equipe | Breadcrumb e item ativo do Figma saem das rotas, sem lista própria (UI-03 R1) |
| D2 | Sidebar esconde itens pelo `meta.roles` | Decisão 24, sem regra especial para Configurações; serve aos próximos módulos |
| D3 | Pendente com selo `info` "AGUARDANDO PRIMEIRO ACESSO" | O Figma não tem o terceiro estado (acordo §3.2) |
| D4 | Avatares em dois tons, não um por pessoa | O primitivo só tem dois tons; mudar isso é decisão de design |
| D5 | Filtros na URL, com `replace` e espera de 300 ms na busca | F5 e link mantêm a busca, sem encher o histórico |
| D6 | Confirmação para cargo, desativação e exclusão; reativação direta | Confirma o que tira acesso ou muda permissão |
| D7 | Inativo não troca de cargo pelo menu | Menu mais curto e sem mexer em quem não entra |
| D8 | Sem atualização otimista; invalida `['team']` | Ordem e contadores dependem do backend |
| D9 | Própria linha só com o cadeado | Decisão 11 e acordo §3.2 |

---

## 12. Ajustes em outras specs

Notas de revisão a acrescentar na implementação:

- **NAV-01** — "> **Revisão (data) — Configurações (Team 04):** `settingsRoutes` vira `createSettingsRoutes(pages)`, rota-mãe com `roles: ['admin']` que redireciona para `/configuracoes/equipe`; `SettingsView.vue` removida."
- **UI-03** — "> **Revisão (data) — itens por cargo (Team 04):** `use-current-user` ganha `accessRole`; `use-navigation` esconde itens cuja rota declara `meta.roles` sem o cargo do usuário."
- **Spec 11** — "> **Revisão (data) — Team 04:** `PHONE_MASK` passa para `shared/utils/phone.ts` (com `formatPhone`); o `constants.ts` do `auth` reexporta."

---

## 13. Critérios de aceite

- [x] Admin abre "Configurações" na sidebar e cai em `/configuracoes/equipe`, com o breadcrumb "Início › Configurações › Equipe".
- [x] Estoquista e cozinheiro não veem "Configurações" na sidebar; pelo endereço, veem "Acesso negado".
- [x] Os indicadores mostram total e cargos só de membros ativos (pendentes incluídos) e não mudam com os filtros.
- [x] Busca, cargo, status e página ficam na URL; F5 e "Voltar" mantêm a lista que estava na tela.
- [x] Digitar na busca faz uma requisição só depois de 300 ms parado.
- [x] Qualquer filtro ativo mostra o selo "Filtro ativo"; "Limpar filtros" volta à lista completa.
- [x] Inativos aparecem atenuados, pendentes com o selo "Aguardando primeiro acesso".
- [x] A própria linha tem o selo "Você" e o cadeado, sem menu.
- [x] "Excluir" só aparece para pendentes; "Reativar" só para inativos.
- [x] Trocar cargo, desativar e excluir pedem confirmação, com foco inicial em "Cancelar".
- [x] Tentar tirar o último admin mostra o erro dentro do diálogo e nada muda.
- [x] Depois de cada ação, a lista e os indicadores refletem o servidor e o aviso de sucesso aparece.
- [x] Editar dados mostra o e-mail sem permitir alterá-lo e salva nome e telefone (telefone vazio apaga).
- [x] Abaixo de 768 px, a tabela rola na horizontal com a coluna do colaborador fixa.
- [x] Axe sem violações na tela montada (story `Team/TeamView`).

## 14. Casos de teste

Com `vitest` e `@vue/test-utils`, `teamService` e `authService` substituídos por mock, router de teste com `createMemoryHistory` e `vi.useFakeTimers()` na busca.

### Schemas e utilitários

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 01 | `teamMemberSchema` com o exemplo da Team 01 §4.1 | Aceito |
| 02 | `phone: null` / `phone: '119876'` | Aceito / recusado |
| 03 | `status: 'deleted'` | Recusado |
| 04 | `memberRoleSchema` contra o tipo `Role` do `auth` | Mesmos valores (checagem de tipo) |
| 05 | `teamQuerySchema` com `?cargo=chef&busca=ana` | `{ busca: 'ana', cargo: null, status: null, pagina: 1 }` |
| 06 | `?pagina=-3` e `?pagina=abc` | `pagina: 1` |
| 07 | `?busca=` com 150 caracteres | Cortada em 100 |
| 08 | `?cargo=admin&cargo=cook` | `cargo: 'admin'` |
| 09 | `memberProfileFormSchema` com telefone vazio | Aceito |
| 10 | Nome com 2 caracteres | "Informe o nome completo." |
| 11 | `formatPhone('11987654321')` / `formatPhone('1134125678')` | `(11) 98765-4321` / `(11) 3412-5678` |
| 12 | Data de entrada `2024-06-15T12:00:00Z` | `15/06/2024` |

### Rota e navegação

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 13 | Admin em `/configuracoes` | Vai para `/configuracoes/equipe` |
| 14 | `cook` em `/configuracoes/equipe` | `forbidden` |
| 15 | `use-navigation` com `accessRole = 'stockist'` | Sem "Configurações" |
| 16 | `use-navigation` com `accessRole = 'admin'` | Com "Configurações", na posição 60 |
| 17 | Breadcrumb em `/configuracoes/equipe` | "Início › Configurações › Equipe"; item ativo "Configurações" |

### Filtros e consultas

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 18 | Digitar "ana" e esperar 299 ms | Nenhuma mudança na URL |
| 19 | Esperar 300 ms | `?busca=ana`, sem `pagina`, com `replace` |
| 20 | Enter na busca | URL atualizada na hora |
| 21 | Escolher "Estoquista" estando na página 3 | `?cargo=stockist`, página 1 |
| 22 | "Limpar filtros" | URL sem query |
| 23 | `listMembers` com filtros vazios | Só `page` e `page_size` nos parâmetros |
| 24 | Resposta com `pagina = 4` e `total_pages = 3` | URL trocada para `pagina=3` |
| 25 | Troca de página | Linhas antigas visíveis com `aria-busy` até a nova resposta |

### Tabela e componentes

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 26 | Linha com `user_id` da sessão | Selo "Você", cadeado com a dica, sem menu |
| 27 | Linha `inactive` | `rowMuted`, selo de cargo `neutral`, menu com "Reativar" e sem seção de cargo |
| 28 | Linha `pending` | Selo "AGUARDANDO PRIMEIRO ACESSO", menu com "Excluir" |
| 29 | Linha `active` | Menu sem "Excluir" e sem "Reativar" |
| 30 | Gatilho do menu | `aria-label` "Ações para {nome}" |
| 31 | Filtros ativos | Selo "Filtro ativo" visível; sem filtros, oculto |
| 32 | Contador com `total_items = 1` | "Exibindo 1 membro" |
| 33 | Lista vazia com filtro | Estado vazio com "Limpar filtros" |
| 34 | Erro ao carregar | Estado de erro; "Tentar novamente" chama `refetch` da lista e do resumo |
| 35 | Resumo carregando | Quatro cartões com esqueleto |

### Ações

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 36 | Escolher "Cozinheiro" no menu de um estoquista | Confirmação "Alterar o cargo de … para Cozinheiro?"; nada enviado antes de confirmar |
| 37 | Confirmar a troca | `changeRole(id, 'cook')`; diálogo fecha; `invalidateQueries(['team'])`; aviso de sucesso |
| 38 | Desativar → `409 LAST_ADMIN_CANNOT_BE_REMOVED` | Diálogo aberto com a mensagem; nada invalidado |
| 39 | Reativar | `changeStatus(id, true)` sem confirmação; aviso de sucesso |
| 40 | Excluir pendente → `204` | `deleteMember`; foco no título da tabela |
| 41 | Excluir → `409 MEMBER_ALREADY_VERIFIED` | Mensagem no diálogo; lista recarregada |
| 42 | Qualquer ação → `404 MEMBER_NOT_FOUND` | Diálogo fecha; aviso de lista atualizada; lista recarregada |
| 43 | Qualquer ação → `403 FORBIDDEN_ROLE`, refresh devolve `cook` | Navega para `forbidden` |
| 44 | Ação em andamento | Confirmar em `loading`, menus das linhas bloqueados |
| 45 | Aviso de sucesso após 6 s | Some |

### "Editar dados"

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 46 | Abrir para um membro com telefone | Campos com nome e `(11) 98765-4321`; e-mail como texto |
| 47 | Apagar o telefone e salvar | `updateProfile(id, { name, phone: null })` |
| 48 | Salvar sem mudanças | Fecha sem chamar a API |
| 49 | `422` com `phone` | Erro abaixo do telefone, diálogo aberto |

> **Revisão (2026-11-20) — UI 15:** a barra de busca e filtros passa a ser o `BaseFilterBar` (uma linha quando cabe; senão a busca na largura total e os filtros embaixo) e o contador "Exibindo N ..." sai da barra, a pedido do usuário: o intervalo "Exibindo X a Y de N ..." fica só no rodapé da tabela (`BaseTableFooter`). Ver [UI 15](../../components/completed/SPEC-15-FILTER-BAR-UI.md).

> **Revisão (2026-12-02) — NAV-03:** `/configuracoes` deixa de ser só do admin e de redirecionar para a Equipe: vira a página inicial de Configurações, aberta a todos. A Equipe fica no grupo Restaurante, com `roles: ['admin']` na própria rota, sem abas, e o `<h1>` e a descrição saem da `TeamView`: o `SettingsLayout` desenha "← Configurações", o grupo, o título "Equipe" e a descrição (`meta.description`), e "Adicionar Membro" vai ao lado do título pelo `PageActions`. Os casos 13 e 15 mudaram com isso. Ver [NAV-03](../../nav/completed/SPEC-03-SETTINGS-NAV.md).
