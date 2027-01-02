# Team 07 — Dono na tela de equipe

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Auth 22, Team 06, Team 04, Team 05 |
| Bloqueia     | — |
| Referência   | [ADR-002](../../docs/team/adr/ADR-002-DONO-DO-RESTAURANTE.md); sem frame no Figma: só componentes que a tela já usa |

## 1. Objetivo

Mostrar quem é o dono e não oferecer ações que a API recusa.

## 2. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/auth/schemas/session.schema.ts` | alterar | `authCompanySchema.is_owner` |
| `frontend/src/features/team/schemas/member.schema.ts` | alterar | `teamMemberSchema.is_owner` |
| `frontend/src/features/team/utils.ts` | alterar | `memberLockReason` |
| `frontend/src/features/team/components/TeamMembersTable.vue` | alterar | selo "Dono" e cadeado |
| `frontend/src/features/team/views/TeamView.vue` | alterar | passa `current-user-is-owner` |
| `frontend/src/features/team/composables/useMemberActions.ts` | alterar | recarrega a lista nos dois erros novos |
| `frontend/src/features/team/components/MemberActionsMenu.vue`, `role-presentation.ts` | alterar | cargo "Administrador" só para o dono |
| `frontend/src/features/team/components/AddMemberForm.vue`, `views/AddMemberView.vue`, `composables/useAddMember.ts` | alterar | idem no cadastro; trata `OWNER_ONLY_ACTION` |
| testes e stories dessas pastas, e fixtures de sessão que o `vue-tsc` acusar | alterar | casos da §6 |

## 3. Contrato consumido

`company.is_owner` da sessão e `is_owner` de cada membro. Nos dois schemas: `z.boolean().default(false)`. O padrão existe só para a janela de deploy (frontend novo com backend antigo): sem ele o `refresh` falharia na validação e derrubaria todas as sessões.

## 4. Comportamento

```ts
/** Why the row has no actions menu; null when it has one (Team 06 §5, same order). */
export function memberLockReason(member: TeamMember, currentUser: { id: string | null; isOwner: boolean }): string | null
```

| Linha | Ações | Texto do cadeado |
|-------|-------|------------------|
| A própria | cadeado (como hoje) | "Seu próprio acesso não pode ser alterado aqui" |
| O dono | cadeado | "Só o próprio dono pode alterar a conta dele" |
| Outro admin, e quem vê não é o dono | cadeado | "Só o dono do restaurante pode alterar outro administrador" |
| As demais | menu de hoje | — |

- **Cargo "Administrador":** só o dono o vê, no menu de cargos e no cadastro. `assignableRoles(isOwner)` (em `role-presentation.ts`) devolve a lista; os filtros da tela continuam com os três cargos.
- No cadastro, `OWNER_ONLY_ACTION` (a sessão mudou com a tela aberta) mostra a mensagem da API no alerta do formulário e mantém o preenchido.
- Selo `BaseBadge size="sm"` com o texto "Dono" ao lado do nome, antes do "Você".
- `OWNER_PROTECTED` e `OWNER_ONLY_ACTION` (lista velha na tela): mostra a mensagem da API no diálogo e recarrega a lista.
- A tela só evita o clique inútil; a permissão é da API.

## 5. Critérios de aceite

- [ ] Um admin comum não encontra a opção "Administrador" no cadastro nem no menu de cargos; o dono encontra.
- [ ] O dono vê o menu em outros admins; um admin comum vê o cadeado neles e no dono.
- [ ] Resposta sem `is_owner` é aceita e vale `false`.
- [ ] `npm run lint` e `npx vue-tsc --noEmit -p tsconfig.app.json` sem erros.

## 6. Casos de teste

`session.schema.test.ts`: **01** aceita `is_owner`; **02** ausente vira `false`. `schemas.test.ts`: **03** idem no membro.
`utils.test.ts` (novo, na pasta `team`): **04–08** uma linha da tabela da §4 por caso, e a própria linha do dono com o texto de "próprio acesso".
`components.test.ts`: **09** selo "Dono" só na linha dele; **10** admin comum: cadeado em outro admin e no dono, menu no cozinheiro; **11** dono: menu em outro admin.
`useMemberActions.test.ts`: **12** e **13** cada código novo mostra a mensagem e recarrega a lista.
`TeamView.test.ts`: **14** `is_owner` da sessão chega à tabela.
`components.test.ts`: **15** menu de cargos sem "Administrador" para admin comum e com ele para o dono. `AddMemberView.test.ts`: **16** idem no cadastro. `useAddMember.test.ts`: **17** `OWNER_ONLY_ACTION` mostra a mensagem e mantém o formulário.
