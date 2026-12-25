# Roteiro de implementação — Gestão de Equipe (`team`)

_Criado em 2026-10-01. Todas as specs abaixo estão aprovadas pelo usuário e em backlog._

> **Revisão 1 (2026-10-01) — decisões do usuário na análise inicial:** (1) **branches:** a série inteira fica na `feat/team`, com um commit por spec e um PR único para a `develop` no fim (substitui o primeiro item da §5); (2) **cadência:** os nove passos seguem direto, parando só em bloqueio ou divergência nova; (3) **Team 03 §6.4:** travar o membro antes do hash, como está na spec; (4) a pasta das ADRs é `docs/team/adr/` (era `adrs/`, que quebrava todos os links); (5) autorizados: `alembic downgrade -1` no banco local e de testes (Auth 13), remoção da `SettingsView.vue` (Team 04), nomes reais `useNavigation.ts`/`useCurrentUser.ts`, `main.ts` passando o cargo para o `accessRole` (Team 04) e `refDebounced` do `@vueuse/core`, já instalado, no lugar de um debounce próprio (Team 04 e 05). O arquivo `docs/team/claude/archive/MEMORY-2026-09-30.md`, citado pelo acordo e pela ADR-001, não existe no repositório.

Ordem das nove specs da gestão de equipe, **módulo** de cada uma na skill `doc` e **o que conferir** antes da próxima. Não substitui as specs. Caminhos com `@/` são relativos a `.agent/`.

## 1. Como usar

1. Siga o `AGENT.md` §3 e a skill `doc` para **cada** spec. A série atravessa `auth`, `components` e `team`; este roteiro diz o módulo de cada passo (usado no passo 1 da skill `doc`).
2. **Uma spec ativa por vez** (skill `doc` §3). Ao retomar, veja a primeira linha da §3 que ainda não está em `completed/`.

### 1.1. Leitura obrigatória antes do passo 1

[`@/docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md`](../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md) (um funcionário pertence a uma só empresa); [`@/docs/team/claude/MEMORY.md`](../../docs/team/claude/MEMORY.md) (acordo, decisões 1 a 29); [`@/docs/team/PREOCUPACOES-OPERACIONAIS.md`](../../docs/team/PREOCUPACOES-OPERACIONAIS.md) (o que ficou de fora de propósito).

### 1.2. Conflito conhecido com o `AGENT.md`

O `AGENT.md` §1 ainda diz que "um usuário pode pertencer a várias empresas". **A ADR-001 substitui isso** (aprovação do usuário, 2026-10-01): cada funcionário tem um único vínculo (`uq_company_members_user_id`, Auth 13); não é divergência a perguntar de novo. A tabela de módulos do `AGENT.md` §1 também ainda não lista `team` nem `nav`: proponha a atualização do `AGENT.md` ao concluir o passo 1, como pede o contrato de `@/docs/`.

## 2. Visão geral

```mermaid
flowchart LR
  A13["1. Auth 13<br/>contrato de membros"] --> A14["2. Auth 14<br/>troca de senha no login"]
  A13 --> T01["3. Team 01<br/>estrutura e lista"]
  A14 --> T02
  T01 --> T02["4. Team 02<br/>cadastro"]
  T01 --> T03["5. Team 03<br/>ciclo de vida"]
  UI04["6. UI-04<br/>componentes"] --> T04
  A14 --> A15["7. Auth 15<br/>tela de troca de senha"]
  T01 & T03 --> T04["8. Team 04<br/>tela de equipe"]
  T02 & T03 & T04 & A15 --> T05["9. Team 05<br/>cadastro na tela"]
```

A ordem numerada é a do acordo (§5) e respeita todas as setas. A UI-04 não depende do backend e pode subir antes, se o usuário pedir.

## 3. Passos

| # | Spec | Módulo (skill `doc`) | Camada | Depende de | Skills |
|---|------|----------------------|--------|------------|--------|
| 1 | [Auth 13](../auth/completed/SPEC-13-MEMBERS-CONTRACT-AUTH.md) — contrato de membros | `auth` | Backend | Specs 01–08 | `tdd`, `migration` |
| 2 | [Auth 14](../auth/completed/SPEC-14-LOGIN-PASSWORD-CHANGE-AUTH.md) — troca de senha no login | `auth` | Backend | Auth 13 | `tdd` |
| 3 | [Team 01](./completed/SPEC-01-STRUCTURE-LIST-TEAM.md) — estrutura e lista | `team` | Backend | Auth 13 | `tdd` |
| 4 | [Team 02](./completed/SPEC-02-ADD-MEMBER-TEAM.md) — cadastro | `team` | Backend | Team 01, Auth 14 | `tdd` |
| 5 | [Team 03](./completed/SPEC-03-MEMBER-LIFECYCLE-TEAM.md) — ciclo de vida | `team` | Backend | Team 01 | `tdd` |
| 6 | [UI-04](../components/completed/SPEC-04-BASE-DIALOG-DATA-UI.md) — diálogo, seleção e dados | `components` | Frontend | UI-01 a UI-03 | `tdd`, `design` |
| 7 | [Auth 15](../auth/completed/SPEC-15-FRONT-PASSWORD-CHANGE-AUTH.md) — tela de troca de senha | `auth` | Frontend | Auth 14, Specs 09–12, NAV-01 | `tdd`, `design` |
| 8 | [Team 04](./completed/SPEC-04-FRONT-LIST-TEAM.md) — tela de equipe | `team` | Frontend | Team 01, Team 03, UI-04, NAV-01 | `tdd`, `design` |
| 9 | [Team 05](./completed/SPEC-05-FRONT-ADD-MEMBER-TEAM.md) — cadastro na tela | `team` | Frontend | Team 02, Team 03, Team 04, Auth 15 | `tdd`, `design` |

Todas terminam com a skill `code-review` e a §6 da skill `doc`.

### 3.1. Auth 13 — contrato de membros (backend)

Migração primeiro (skill `migration`): colunas de senha provisória, constraints e `uq_company_members_user_id`; o bloco que confere vínculos duplicados (§4.3 da spec) roda **antes** do `UNIQUE`. Testar `upgrade` e `downgrade -1` no banco local (o `downgrade` pede confirmação, `AGENT.md` §6.2). `members.py` novo, reexportado pelo `public.py` (só vitrine). A spec corrige o contrato do `/auth/refresh` em `@/docs/auth/README.md` e o §4 de `@/rules/backend-architecture.md`; a aprovação da spec vale como aprovação. **Pronto quando:** os 40 casos passam e `uv run alembic check` não acusa diferença.

### 3.2. Auth 14 — troca de senha no login (backend)

Muda o `200` do `/auth/login` (campo `next_step`); o frontend atual continua funcionando (o zod descarta o campo novo, spec §4.1); sem passo de frontend. Aplicar a nota na Spec 05 e as mudanças em `@/specs/auth/README.md` e `@/docs/auth/README.md` (§8 da spec). Os casos existentes de `test_login.py` passam a ler `data.next_step`; nenhum pode ser removido. **Pronto quando:** os 41 casos passam, e os da Spec 05 também.

### 3.3. Team 01 — estrutura e lista (backend)

Primeiro passo do módulo `team`; criar `@/docs/team/SUMMARY.md`, `CHANGELOG.md` e `learn/` ao concluir (skill `doc` §7). `@/docs/team/archive/PLANO-ORIGINAL.md` é do time: não editar; se contradisser a ADR-001, propor a mudança (acordo §6.4). `NO_STORE_PREFIXES` do `main.py` passa a cobrir `/api/v1/team`. **Pronto quando:** os 26 casos passam.

### 3.4. Team 02 — cadastro (backend)

Cria `team/errors.py`. A senha provisória **nunca** vai para log; o teste confere. **Pronto quando:** os 28 casos passam.

### 3.5. Team 03 — ciclo de vida (backend)

**perguntar antes de implementar** a §6.4 da spec (ordem entre o lock do membro e o hash, "a critério da revisão"): levar as duas opções ao usuário, com a recomendação da spec (travar antes). Locks: admins ativos primeiro, depois o membro. O teste de concorrência do último admin usa conexões reais (como o caso 16 da Spec 06). **Pronto quando:** os 46 casos passam, incluindo a concorrência.

### 3.6. UI-04 — componentes (frontend)

Medidas pelo Figma MCP (skill `design`). Conferir e relatar o visual do `BaseBadge` `brand` com borda (§10.10) e os estados não desenhados (paginação, select aberto, carregamento, vazio, D4), que o usuário valida pelas stories. Só `shared/components/` importa `reka-ui` (lint da UI-02). **Pronto quando:** os 38 casos passam e o axe não acusa violações nas stories.

### 3.7. Auth 15 — tela de troca de senha (frontend)

Ler a Revisão 1 da spec (destino é o Painel `HOME_ROUTE_NAME`, título com "·", aviso `tone="neutral"`). Altera arquivos das Specs 09, 10, 11 e 12 (notas de revisão na §10 da spec; estão em "Arquivos afetados", não é divergência). Conferir que o token de etapa não chega a nenhum armazenamento e que o `401 STEP_TOKEN_INVALID` não dispara refresh. **Pronto quando:** os 47 casos passam e os testes das Specs 10, 11 e 12 continuam passando.

### 3.8. Team 04 — tela de equipe (frontend)

Altera NAV-01 (Configurações rota-mãe), UI-03 (sidebar por cargo) e Spec 11 (`PHONE_MASK` em `shared/`); notas na §12 da spec. Rota `/configuracoes/equipe` com `roles: ['admin']` na rota-mãe. `SettingsView.vue` é removida (arquivo que o agente não criou: confirmar com o usuário, `AGENT.md` §6.2). **Pronto quando:** os 49 casos passam e o axe não acusa violações na story `Team/TeamView`.

### 3.9. Team 05 — cadastro na tela (frontend)

Antes de implementar, conferir se o breadcrumb do `use-navigation.ts` monta links só por `name` (§5 da spec); se sim, entra o ajuste da UI-03 (§12). A senha provisória só pode existir na ref do composable e no diálogo aberto (§9.3); testes 05 e 22 conferem. Aplicar a nota na Team 04 (§12). **Pronto quando:** os 40 casos passam e o fluxo de ponta a ponta da §4 funciona.

## 4. Verificação final da série

Depois do passo 9, com backend e frontend locais (`docker compose up`), percorra o fluxo no navegador e relate ao usuário:

| # | Fluxo | Resultado esperado |
|---|-------|--------------------|
| 1 | Admin abre Configurações → Equipe | Lista com o próprio admin, selo "Você" e cadeado |
| 2 | Admin cadastra um estoquista com e-mail novo | Aviso verde no e-mail; diálogo com a senha; lista mostra "Aguardando primeiro acesso" |
| 3 | Estoquista entra com a senha provisória | Tela "Crie sua senha"; depois o Painel; sem "Configurações" na sidebar |
| 4 | Estoquista abre `/configuracoes/equipe` pelo endereço | "Acesso negado" |
| 5 | Admin gera nova senha para o estoquista | A sessão do estoquista cai; o login pede a troca de novo |
| 6 | Admin desativa o estoquista | O estoquista sai do sistema em até 15 min; o login responde conta desativada |
| 7 | Admin tenta tirar o cargo do único admin | Erro "A equipe precisa de pelo menos um administrador ativo." |
| 8 | Admin exclui um membro pendente | O e-mail fica livre para um novo cadastro |

Os passos 5 e 6 dependem do tempo do access token: em ambiente local, use o valor de desenvolvimento do `ACCESS_TOKEN_EXPIRE_MINUTES` ou confira pelo `/auth/refresh`.

## 5. Branches e entrega

- Uma branch e um PR **por spec**, com base `develop` (`AGENT.md` §7). Commit, push e PR só quando o usuário pedir.
- **Não promover `develop` → `main` no meio da série.** O backend da Team 02 já cria funcionários pendentes, que só entram depois da Auth 15. A promoção acontece depois da verificação da §4.
- A migração da Auth 13 vai para produção junto. O bloco de duplicados para tudo se algum usuário de produção tiver dois vínculos; nesse caso, pare e leve os dados ao usuário, sem apagar nada.

## 6. Fora deste roteiro

- Acesso rápido na cozinha (aparelho confiável + PIN) e funcionário sem e-mail: [preocupações operacionais](../../docs/team/PREOCUPACOES-OPERACIONAIS.md) §1 e §2, sem spec.
- Aviso ao funcionário quando o admin gera nova senha: preocupações §4.2, pendente.
- Contas multiempresa: ADR-001 §5.

Se o usuário pedir algo disso durante a série, é escopo novo: pare e pergunte (`AGENT.md` §7).
