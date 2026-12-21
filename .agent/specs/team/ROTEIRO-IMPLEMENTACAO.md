# Roteiro de implementação — Gestão de Equipe (`team`)

_Criado em 2026-10-01. Todas as specs abaixo estão aprovadas pelo usuário e em backlog._

> **Revisão 1 (2026-10-01) — decisões do usuário na análise inicial:** (1) **branches:** a série inteira fica na `feat/team`, com um commit por spec e um PR único para a `develop` no fim (substitui o primeiro item da §5); (2) **cadência:** os nove passos seguem direto, parando só em bloqueio ou divergência nova; (3) **Team 03 §6.4:** travar o membro antes do hash, como está na spec; (4) a pasta das ADRs é `docs/team/adr/` (era `adrs/`, que quebrava todos os links); (5) autorizados: `alembic downgrade -1` no banco local e de testes (Auth 13), remoção da `SettingsView.vue` (Team 04), nomes reais `useNavigation.ts`/`useCurrentUser.ts`, `main.ts` passando o cargo para o `accessRole` (Team 04) e `refDebounced` do `@vueuse/core`, já instalado, no lugar de um debounce próprio (Team 04 e 05). O arquivo `docs/team/claude/archive/MEMORY-2026-09-30.md`, citado pelo acordo e pela ADR-001, não existe no repositório.

Este roteiro diz ao agente **em que ordem** implementar as nove specs da gestão de equipe, **qual módulo** cada uma ativa na skill `doc` e **o que conferir** antes de passar para a próxima. Ele não substitui as specs: o que fazer está nelas; aqui está só a ordem, as dependências e os pontos de atenção.

> Caminhos com `@/` são relativos a `.agent/`, como no `AGENT.md`.

---

## 1. Como usar

1. Siga o fluxo normal do `AGENT.md` §3 e da skill `doc` para **cada** spec: ler os docs do módulo, ativar, implementar, revisar, concluir, documentar.
2. A diferença é que a série atravessa **três módulos** (`auth`, `components`, `team`). Este roteiro diz qual é o módulo de cada passo; é ele que a skill `doc` usa no passo 1.
3. **Uma spec ativa por vez** (skill `doc` §3). Não comece o próximo passo antes de concluir o atual.
4. Ao retomar o trabalho numa sessão nova, abra este arquivo, veja a primeira linha da §3 que ainda não está em `completed/` e siga dali.

### 1.1. Leitura obrigatória antes do passo 1

| Arquivo | Por quê |
|---------|---------|
| [`@/docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md`](../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md) | A decisão que molda toda a série: um funcionário pertence a uma só empresa |
| [`@/docs/team/claude/MEMORY.md`](../../docs/team/claude/MEMORY.md) | Acordo do `team`: decisões numeradas (1 a 29) citadas pelas specs |
| [`@/docs/team/PREOCUPACOES-OPERACIONAIS.md`](../../docs/team/PREOCUPACOES-OPERACIONAIS.md) | O que ficou de fora de propósito (PIN na cozinha, funcionário sem e-mail) |

### 1.2. Conflito conhecido com o `AGENT.md`

O `AGENT.md` §1 ainda diz que "um usuário pode pertencer a várias empresas". **A ADR-001 substitui isso**, com aprovação do usuário (2026-10-01): enquanto ela valer, cada funcionário tem um único vínculo (`uq_company_members_user_id`, Auth 13). Não é divergência a perguntar de novo. A tabela de módulos do `AGENT.md` §1 também ainda não lista `team` nem `nav`. Proponha ao usuário a atualização do `AGENT.md` ao concluir o passo 1, como pede o contrato de `@/docs/`.

---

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

A ordem numerada é a do acordo (§5) e respeita todas as setas. A UI-04 não depende do backend e pode subir antes, se o usuário pedir; o resto não muda de lugar.

---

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

- **Migração primeiro** (skill `migration`): colunas de senha provisória, constraints e `uq_company_members_user_id`. O bloco que confere vínculos duplicados (§4.3 da spec) tem de rodar **antes** do `UNIQUE`. Teste a migração com `upgrade` e `downgrade -1` no banco local (o `downgrade` pede confirmação, `AGENT.md` §6.2).
- `members.py` novo, reexportado pelo `public.py`. O `public.py` continua só vitrine.
- A spec também corrige o contrato do `/auth/refresh` no `@/docs/auth/README.md` e o §4 de `@/rules/backend-architecture.md`. A aprovação da spec vale como aprovação dessas mudanças (está escrito nela).
- **Pronto quando:** os 40 casos passam e `uv run alembic check` não acusa diferença.

### 3.2. Auth 14 — troca de senha no login (backend)

- Muda o `200` do `/auth/login` (campo `next_step`). O frontend atual **continua funcionando** porque o zod descarta o campo novo (spec §4.1); não há passo de frontend aqui.
- Aplicar a nota de revisão na Spec 05 e as mudanças em `@/specs/auth/README.md` e `@/docs/auth/README.md` listadas na §8 da spec.
- Os casos existentes de `test_login.py` passam a ler `data.next_step`; nenhum pode ser removido.
- **Pronto quando:** os 41 casos passam, e os da Spec 05 também.

### 3.3. Team 01 — estrutura e lista (backend)

- **Primeiro passo do módulo `team`.** Criar `@/docs/team/SUMMARY.md`, `@/docs/team/CHANGELOG.md` e `@/docs/team/learn/` ao concluir (skill `doc` §7). O `@/docs/team/archive/PLANO-ORIGINAL.md` é do time: não editar; se ele contradizer a ADR-001, propor a mudança (acordo §6.4).
- O `NO_STORE_PREFIXES` do `main.py` passa a cobrir `/api/v1/team`.
- **Pronto quando:** os 26 casos passam.

### 3.4. Team 02 — cadastro (backend)

- Cria o `team/errors.py`.
- A senha provisória **nunca** vai para log; o teste confere.
- **Pronto quando:** os 28 casos passam.

### 3.5. Team 03 — ciclo de vida (backend)

- **Ponto em aberto que exige pergunta antes de implementar:** §6.4 da spec, ordem entre o lock do membro e o hash na nova senha provisória ("fica a critério da revisão"). Leve as duas opções ao usuário, com a recomendação da spec (travar antes, como está escrito).
- Ordem dos locks: admins ativos primeiro, depois o membro. O teste de concorrência do último admin usa conexões reais (como o caso 16 da Spec 06).
- **Pronto quando:** os 46 casos passam, incluindo a concorrência.

### 3.6. UI-04 — componentes (frontend)

- Ler as medidas pelo Figma MCP (skill `design`); a spec lista os frames.
- **Dois pontos a conferir e relatar:** o visual do `BaseBadge` `brand` com borda (§10.10) e os estados não desenhados (paginação, select aberto, carregamento, vazio, D4), que o usuário valida pelas stories.
- Só `shared/components/` importa `reka-ui` (regra de lint da UI-02).
- **Pronto quando:** os 38 casos passam e o axe não acusa violações nas stories.

### 3.7. Auth 15 — tela de troca de senha (frontend)

- **Leia a Revisão 1 da spec**: o destino é o Painel (`HOME_ROUTE_NAME`), o título usa "·" e o aviso usa `tone="neutral"`.
- Altera arquivos de specs já concluídas (09, 10, 11, 12). A §10 da spec lista as notas de revisão a acrescentar em cada uma; os arquivos estão em "Arquivos afetados", então não é divergência.
- Conferir que o token de etapa não chega a nenhum armazenamento (critério de aceite) e que o `401 STEP_TOKEN_INVALID` não dispara refresh.
- **Pronto quando:** os 47 casos passam e os testes das Specs 10, 11 e 12 continuam passando.

### 3.8. Team 04 — tela de equipe (frontend)

- Altera NAV-01 (Configurações vira rota-mãe), UI-03 (sidebar por cargo) e Spec 11 (`PHONE_MASK` em `shared/`). As notas de revisão estão na §12 da spec.
- A rota fica em `/configuracoes/equipe`, com `roles: ['admin']` na rota-mãe. A `SettingsView.vue` é removida (arquivo que o agente não criou: confirme com o usuário antes de apagar, `AGENT.md` §6.2).
- **Pronto quando:** os 49 casos passam e o axe não acusa violações na story `Team/TeamView`.

### 3.9. Team 05 — cadastro na tela (frontend)

- **Ponto a conferir antes de implementar:** se o breadcrumb do `use-navigation.ts` monta links só por `name` (§5 da spec). Se sim, o ajuste da UI-03 da §12 entra; se não, não há o que mudar.
- A senha provisória só pode existir na ref do composable e no diálogo aberto (§9.3). Os testes 05 e 22 conferem isso.
- Aplicar a nota de revisão na Team 04 (§12 da spec).
- **Pronto quando:** os 40 casos passam e o fluxo de ponta a ponta da §4 funciona.

---

## 4. Verificação final da série

Depois do passo 9, com backend e frontend locais (`docker compose up`), percorra o fluxo no navegador e relate o resultado ao usuário:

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

Os passos 5 e 6 dependem do tempo do access token. Em ambiente local, use o valor de desenvolvimento do `ACCESS_TOKEN_EXPIRE_MINUTES` ou confira pelo `/auth/refresh`.

---

## 5. Branches e entrega

- Uma branch e um PR **por spec**, com base `develop` (`AGENT.md` §7). Commit, push e PR só quando o usuário pedir.
- **Não promover `develop` → `main` no meio da série.** O backend da Team 02 já cria funcionários pendentes, que só conseguem entrar depois da Auth 15. A promoção para produção acontece depois da verificação da §4.
- A migração da Auth 13 vai para produção junto com o resto. O bloco de duplicados da migração para tudo se algum usuário de produção tiver dois vínculos; nesse caso, pare e leve os dados ao usuário, sem apagar nada.

## 6. Fora deste roteiro

- Acesso rápido na cozinha (aparelho confiável + PIN) e funcionário sem e-mail: [preocupações operacionais](../../docs/team/PREOCUPACOES-OPERACIONAIS.md) §1 e §2, ainda sem spec.
- Aviso ao funcionário quando o admin gera nova senha: preocupações §4.2, pendente.
- Modelo de contas multiempresa: ADR-001 §5.

Se o usuário pedir algo disso durante a série, é escopo novo: pare e pergunte (`AGENT.md` §7).
