# Acordo — Feature `team` (Gestão de Equipe)

_Última atualização: 2026-10-01_
_Status: **acordo fechado** (2026-10-01), remodelado pela [ADR-001](../adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md). Specs 13, 14, 15, Team 01 a 05 e UI-04 **implementadas** (2026-10-01, branch `feat/team`); estado em [`SUMMARY.md`](../SUMMARY.md)._

Este documento registra tudo o que foi decidido no planejamento da feature `team`. Serve para retomar o trabalho de onde parou, sem reler a conversa. A versão de 2026-09-30, com o modelo multiempresa, está em `archive/MEMORY-2026-09-30.md` (arquivo nunca versionado, veja a nota abaixo).

> **Nota (2026-10-01):** o arquivo `docs/team/claude/archive/MEMORY-2026-09-30.md` citado aqui nunca foi versionado e não existe no repositório nem nas pastas locais. O modelo multiempresa daquele planejamento continua descrito no plano original do time ([`docs/team/archive/PLANO-ORIGINAL.md`](../archive/PLANO-ORIGINAL.md), §7, §8, §18, §19, §28 e §29); o efeito sobre cada decisão está na §0 abaixo.

---

> **Revisão (2027-01-02) — acesso por link de e-mail ([ADR-001 do auth](../../auth/adr/ADR-001-ACESSO-POR-LINK-DE-EMAIL.md), Auth 33, Team 08 e 09):** as decisões 2, 5, 9, 15, 16, 17, 19, 22, 25 e 26 descrevem a senha provisória, que dá lugar ao link. A 13 passa a valer para quem ainda não confirmou o e-mail. Valem como estão até essas specs serem concluídas, e o login com senha provisória já emitida vale até a Auth 36.

## 0. Mudança de 2026-10-01

**Cada funcionário pertence a uma única empresa** ([ADR-001](../adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md)). O admin cadastra nome, e-mail, telefone e cargo; o sistema sempre cria um usuário novo com senha provisória; o funcionário troca a senha no primeiro acesso e continua gerido pelo admin. E-mail já existente em `users` não pode ser cadastrado. Contas multiempresa ficam para depois.

Efeito nas decisões de 2026-09-30:

| Situação | Decisões |
|----------|----------|
| Mantidas sem mudança | 1, 2, 3, 4, 7, 8, 9, 10, 11, 16, 17, 20, 21, 23 a 28 |
| Alteradas | 19 (fechada: `next_step`), 5 (sem seleção de empresa), 6 (`check-email`), 12 (dados pelo admin), 13 (exclusão), 14 (corrida), 15 (nova senha), 22 (resposta) |
| Removidas | 18 (vínculo de usuário existente) |
| Nova | 29 (`UNIQUE(user_id)` em `company_members`) |

---

## 1. Contexto

### 1.1. Material lido

| Material | Conteúdo |
|----------|----------|
| `auth/README.md`, `SUMMARY.md`, `CHANGELOG.md` | Estado do módulo `auth` até 2026-09-25 |
| `auth/SPEC-01` a `SPEC-12` | Backend (config, models, segurança, cadastro, login, refresh, logout, `SecurityContext`) e frontend (cliente HTTP, login, cadastro, guardas) |
| `components/SUMMARY.md` | UI-01 a UI-03 (tokens, componentes base, `MainLayout`, navegação, rota `/sair`) |
| Plano do usuário (`team/archive/PLANO-ORIGINAL.md`) | Especificação proposta do módulo `team` (34 seções). As seções multiempresa foram substituídas pela ADR-001 |
| Figma | `Gestão de Equipe - RistoApp (Light)`, `Cadastro de Membro da Equipe (Light)`, `Modal de Senha Provisória (Light)` |

### 1.2. Fatos do sistema que moldaram as decisões

- O `SecurityContext` vem **só do JWT**, sem consulta ao banco (Spec 08 §4.1). Mudanças de papel ou de status valem no próximo refresh.
- O refresh **relê o `role`** e **revalida** usuário, vínculo e empresa (Spec 06 §6.5).
- O `public.py` é a única porta de entrada do `auth` para outros módulos, **sem models do ORM e sem `commit`** (decisão de 2026-09-24).
- `users.email` é único e global. `users`, `company_members` e `refresh_tokens` são models do `auth`.
- O login escolhe o **primeiro vínculo ativo** (Spec 05 §6.2). Com um vínculo por pessoa, a escolha é sempre a mesma.
- O `/auth/register` é público e já responde `409 EMAIL_ALREADY_REGISTERED` para e-mail existente (Spec 04).
- Tabelas com `TenantMixin`/`AuditMixin` usam `ON DELETE RESTRICT` (Spec 08 I1).
- O `MainLayout` (UI-03) e as rotas (NAV-01) já existem. Os componentes da UI-01 a UI-03 não incluem diálogo, select, tabela, paginação, cartão de opção nem cartão de indicador.

---

## 2. Decisões

A numeração segue a de 2026-09-30. **(corrigido)** marca o que o usuário mudou em relação à recomendação inicial; **(ADR-001)** marca o que mudou em 2026-10-01.

### A. Arquitetura

| # | Decisão |
|---|---------|
| 1 | O `auth` expõe no `public.py` funções que recebem a `AsyncSession`, **não fazem `commit`** e devolvem **dataclasses**, nunca models do ORM. Exemplos: `get_email_status`, `get_member`, `list_members`, `create_member_user`, `update_membership`, `revoke_member_sessions`, `delete_pending_member`, `reset_temporary_password`. O `team` concentra as regras de negócio e controla a transação. O `team/database/repository.py` só nasce quando o `team` tiver tabelas próprias. **(ADR-001)** Sai o `add_membership`, porque não há vínculo de usuário existente. |
| 2 | Geração da senha provisória, hash e `must_change_password` ficam no `auth` (credenciais são do `auth`, plano §33). O `team` nunca manipula hash nem importa `hash_password`. |
| 29 | **(ADR-001)** `company_members` ganha `UNIQUE(user_id)` (`uq_company_members_user_id`), além da constraint composta atual. A regra "uma empresa por funcionário" vale no banco e fecha a corrida entre dois cadastros. Para voltar ao multiempresa, basta remover essa constraint. |

### B. Segurança e sessão

| # | Decisão |
|---|---------|
| 3 | A **desativação** revoga os refresh tokens do `user_id` + `company_id`. Motivo principal: sem isso, uma **reativação** ressuscitaria sessões antigas. O corte efetivo leva até `ACCESS_TOKEN_EXPIRE_MINUTES`, fixado em **15 min em produção** e documentado como limitação conhecida. |
| 4 | A **troca de cargo não revoga** sessões. O novo papel vale no próximo refresh. |
| 5 | **(ADR-001)** **Login com etapa de troca de senha.** Enquanto houver troca de senha pendente, nenhuma sessão normal é emitida. A etapa usa um **token de etapa**: JWT `type: "challenge"`, `purpose = "change_password"`, validade de 5–10 min, `remember_me` embutido e aceito **só** pela rota da etapa. Um F5 no meio da etapa volta ao login. O `SecurityContext` não muda. **Não há seleção de empresa**; o `purpose` deixa espaço para ela no futuro. |
| 6 | **(ADR-001)** O `check-email` devolve um de três status: `available`, `already_member` (já está nesta equipe) ou `email_in_use` (existe em outro restaurante). Não devolve nome nem empresa. Revelar que o e-mail existe não é vazamento novo: o `/auth/register` público já faz isso. Consequências na §3.1. |
| 7 | A verificação é um **`POST`** (`/team/members/check-email`), com o e-mail no corpo, para não ir para a URL nem para os logs de acesso (mesmo motivo da Spec 12 §9.2). |
| 8 | `Cache-Control: no-store` também nas rotas do `team`, que devolvem senha provisória (o middleware atual só cobre `/api/v1/auth/*`). |
| 9 | Senha provisória gerada com `secrets.choice` sobre um alfabeto **sem caracteres ambíguos** (sem `0/O`, `1/l/I`), em grupos. Exemplo: `K7QM-9XRT-4HWZ` (cerca de 59 bits). Precisa passar na política de senha (8–128). |

### C. Regras de negócio

| # | Decisão |
|---|---------|
| 10 | A regra do último admin trava as linhas de admins ativos da empresa com `SELECT ... FOR UPDATE` antes da checagem, e tem **teste de concorrência real** (como o caso 16 da Spec 06). |
| 11 | O admin **não altera o próprio cargo nem o próprio status, nem exclui a si mesmo**: `403 CANNOT_MODIFY_SELF`. No Figma, é o cadeado na linha "Você". |
| 12 | **(ADR-001)** O cadastro sempre cria um **usuário novo** com nome, e-mail, telefone e cargo informados pelo admin. **(fechado 2026-10-01)** Depois, o admin pode editar **nome e telefone** (`PATCH /team/members/{member_id}`); o e-mail fica fixo. A autoedição (11) não se aplica aqui, porque não há risco de o admin se trancar para fora. |
| 13 | **(corrigido; ADR-001)** Um membro com **`must_change_password = true`** (nunca fez o primeiro acesso) pode ser **excluído do banco**. Como ele só tem esse vínculo, a exclusão apaga o registro em `users`, e o cascade apaga o vínculo e os refresh tokens. Regras na §3.2. |
| 14 | **(ADR-001)** Cadastros simultâneos do mesmo e-mail caem em `uq_users_email`, mapeado para `409 EMAIL_ALREADY_REGISTERED`, como na Spec 04. Um vínculo duplicado (`uq_company_members_user_id`, `uq_company_members_user_company`) não acontece no fluxo normal, porque o usuário é sempre novo; se acontecer, é `500`. |
| 15 | **(ADR-001; fechado 2026-10-01)** O admin pode **gerar uma nova senha provisória para qualquer membro da equipe, menos ele mesmo** (`403 CANNOT_MODIFY_SELF`). O usuário volta para `must_change_password = true`, ganha novo `temporary_password_expires_at` e **todas as sessões dele são revogadas**. Serve também como recuperação de senha pelo admin. |
| 16 | A senha provisória **vale 7 dias** (`temporary_password_expires_at`). Vencida, o login responde `TEMPORARY_PASSWORD_EXPIRED` só depois de a senha conferir. O admin gera outra (15) ou exclui o membro (13). |
| 17 | A tela de troca obrigatória de senha inclui o **aceite dos termos**, que grava `terms_accepted_at`/`terms_version` para funcionários criados pelo `team`. |
| ~~18~~ | **Removida (ADR-001).** Não existe mais vínculo de usuário existente. O convite com aceite está no modelo de contas adiado (ADR-001 §5). |

### D. Contrato da API

| # | Decisão |
|---|---------|
| 19 | **(fechado 2026-10-01)** Envelope de sucesso: o login responde `200` com `{ success: true, data }`, e o `data` traz `next_step` (`session` ou `change_password`). O `AuthResponse` só vem com `next_step = "session"`; com `change_password`, vem o token de etapa. |
| 20 | `GET /team/members/summary` conta **só vínculos ativos**, por cargo. Membros pendentes (`must_change_password = true`) têm vínculo ativo e entram na contagem. |
| 21 | Ordenação da lista confirmada: **ativos primeiro**, depois `joined_at` crescente. A busca por nome ou e-mail escapa `%` e `_`. Paginação com o `PaginatedResponse` e o `PaginationParams` da CORE-01. |
| 22 | **(ADR-001)** Corpo do `POST /team/members`: `name`, `email`, `phone` opcional (`BRPhone`) e `role`. Resposta `201` com o membro criado e a `temporary_password`, sempre presente. Saem `is_new_user` e o `temporary_password: null`. |

### E. Frontend e Figma

| # | Decisão |
|---|---------|
| 23 | **Spec UI-04 separada** com os componentes novos. Só `shared/components/` importa `reka-ui`. |
| 24 | **Sem abas** ("Notificações" e "Sistema & Segurança" não existem). Rota `/configuracoes/equipe` com `roles: ['admin']`. O item "Configurações" da sidebar aparece só para admin enquanto tiver só essa página. |
| 25 | **(ADR-001)** A tela de troca de senha usa o `AuthSplitLayout` e os **componentes existentes**, sem Figma por enquanto. Não há tela de seleção de empresa. |
| 26 | A senha provisória segue a proteção da Spec 10: `gcTime: 0` + `reset()`, nada na URL nem no estado do histórico, descartada ao fechar o diálogo, cópia pela Clipboard API com confirmação visível. |
| 27 | "Chef Executivo" no Figma é só um exemplo. A sidebar **continua como está** (`TODO(cargos)` fora deste escopo). |
| 28 | Do Figma do modal, vale **só o diálogo**. A busca "Buscar itens ou lotes", a impressora na barra e a legenda "Badge Verde" são sobras do design. |

---

## 3. Consequências

### 3.1. `check-email` e formulário de cadastro (decisões 6 e 22)

- O formulário volta a seguir o Figma: o aviso verde **"Novo usuário elegível: será gerada credencial provisória"**, o quadro "Geração de senha provisória" e o botão **"Criar e Gerar Senha Provisória"** valem como estão.
- `already_member`: o campo mostra **"Este e-mail já faz parte da sua equipe."** e o envio fica bloqueado. O backend responde `409 MEMBER_ALREADY_EXISTS`.
- `email_in_use`: o campo mostra **"Este e-mail já está em uso no RistoApp."** e o envio fica bloqueado. O backend responde `409 EMAIL_ALREADY_REGISTERED`.
- O backend continua sendo a autoridade: o `POST` confere de novo antes de gravar.
- Depois do envio, o diálogo tem **uma só versão**: "Senha Provisória Gerada", como no Figma.

### 3.2. Exclusão de membro pendente (decisão 13)

1. **Alcance.** Exclui o registro em `users`; o cascade apaga o vínculo e os refresh tokens. Sem caso de "outra empresa".
2. **Concorrência.** A exclusão trava a linha do usuário (`FOR UPDATE`) e confere de novo o `must_change_password` dentro da transação, para cobrir o caso de o usuário trocar a senha no mesmo instante. Com usuário já verificado: `409 MEMBER_ALREADY_VERIFIED`. As regras do último admin (10) e de autoedição (11) também valem.
3. **`RESTRICT` não atrapalha.** Um pendente nunca recebe sessão normal (decisão 5), então não tem como ter criado registros de negócio.

Efeitos na interface: terceiro selo **"Aguardando primeiro acesso"**, opção correspondente no filtro de status, e a ação "Excluir" no menu `⋮` só para pendentes. "Gerar nova senha provisória" e "Editar dados" aparecem para todos, menos na linha "Você" (decisões 12 e 15).

### 3.3. Limitações aceitas (ADR-001 §4.2)

- Quem trabalha em dois restaurantes precisa de dois e-mails.
- Ex-funcionário desativado mantém o e-mail ocupado. Liberar o e-mail fica com o suporte.

---

## 4. Endpoints e códigos de erro

Nomes marcados com _(provisório)_ são fechados na spec correspondente.

### 4.1. Módulo `team` — prefixo `/api/v1/team`, todas com `AdminContext`

| Método | Rota | Resumo | Spec |
|--------|------|--------|------|
| `GET` | `/members` | Lista paginada (`page`, `page_size`, `role`, `status`, `search`) | Team 01 |
| `GET` | `/members/summary` | Contagem de ativos por cargo | Team 01 |
| `POST` | `/members/check-email` | `available` / `already_member` / `email_in_use` | Team 02 |
| `POST` | `/members` | Cadastra o funcionário com senha provisória | Team 02 |
| `PATCH` | `/members/{member_id}/role` | Troca de cargo | Team 03 |
| `PATCH` | `/members/{member_id}/status` | Ativa ou desativa (revoga sessões ao desativar) | Team 03 |
| `DELETE` | `/members/{member_id}` | Exclui membro pendente | Team 03 |
| `POST` | `/members/{member_id}/temporary-password` _(provisório)_ | Gera nova senha provisória | Team 03 |
| `PATCH` | `/members/{member_id}` | Admin edita nome e telefone | Team 03 |

### 4.2. Módulo `auth` — alterações

| Método | Rota | Resumo | Spec |
|--------|------|--------|------|
| `POST` | `/auth/login` | Passa a ter a etapa de troca de senha (`next_step`, decisão 19) | Auth 14 |
| `POST` | `/auth/change-password` | Troca obrigatória com o token de etapa, com aceite dos termos; emite a sessão | Auth 14 |

O `/auth/select-company` saiu (ADR-001).

### 4.3. Códigos de erro

| Código | Status | Onde |
|--------|--------|------|
| `MEMBER_ALREADY_EXISTS` | `409` | Team 02 (e-mail já nesta equipe) |
| `EMAIL_ALREADY_REGISTERED` | `409` | Team 02 (e-mail em outro restaurante, ou corrida em `uq_users_email`) |
| `MEMBER_NOT_FOUND` | `404` | Team 03 (inclui membro de outra empresa) |
| `LAST_ADMIN_CANNOT_BE_REMOVED` | `409` | Team 03 |
| `CANNOT_MODIFY_SELF` | `403` | Team 03 |
| `MEMBER_ALREADY_VERIFIED` | `409` | Team 03 (exclusão de usuário já verificado) |
| `TEMPORARY_PASSWORD_EXPIRED` | `403` | Auth 14 |
| Token de etapa inválido ou expirado _(nome provisório)_ | `401` | Auth 14 |
| Troca de senha pendente no login | — | Não é erro: `next_step = "change_password"` (decisão 19) |

Saíram: o erro de nova senha bloqueada por vínculo em outra empresa e o de empresa indisponível na seleção.

---

## 5. Mapeamento das specs

Ordem de execução. Cada spec é entregue **uma por vez**, no mesmo padrão das specs de `auth`: tabela de cabeçalho, revisões, objetivo, escopo, arquivos afetados, contrato, especificação técnica com decisões numeradas, critérios de aceite e casos de teste numerados. Valem as regras transversais: envelope da CORE-01, service sem `Request`/`Response`, repository sem `commit`, zod só em fronteiras de I/O, mensagens internas em inglês e textos de tela em PT-BR. Toda spec do `team` e do `auth` que tocar vínculos cita a ADR-001 no campo `Referência`.

| Ordem | Arquivo | Camada | Conteúdo | Depende de |
|-------|---------|--------|----------|------------|
| 1 | `auth/SPEC-13-MEMBERS-CONTRACT-AUTH.md` | Backend | Colunas `must_change_password` e `temporary_password_expires_at`, `uq_company_members_user_id` (29), migração, geração da senha provisória (9), funções do `public.py` para o `team` (1, 2), revogação por `user_id` + `company_id` (3). Corrige o README do auth (contrato do `/auth/refresh`). | Specs 01–08 |
| 2 | `auth/SPEC-14-LOGIN-PASSWORD-CHANGE-AUTH.md` | Backend | Etapa de troca de senha no login, token de etapa (5), `/auth/change-password` com termos (17), senha provisória vencida (16) | Auth 13 |
| 3 | `team/SPEC-01-STRUCTURE-LIST-TEAM.md` | Backend | Estrutura do módulo, router `/api/v1/team`, `errors.py`, `no-store` (8), listagem paginada (21), resumo (20), selo de pendente | Auth 13 |
| 4 | `team/SPEC-02-ADD-MEMBER-TEAM.md` | Backend | `check-email` (6, 7), cadastro (12, 14, 22) | Team 01 |
| 5 | `team/SPEC-03-MEMBER-LIFECYCLE-TEAM.md` | Backend | Cargo (4), status (3), autoedição (11), último admin com lock (10), exclusão de pendente (13), nova senha provisória (15), edição de nome e telefone (12) | Team 01 |
| 6 | `components/UI-04-*.md` | Frontend | Diálogo, select, tabela, paginação, grupo de cartões de opção, cartão de indicador (23) | UI-01 a UI-03 |
| 7 | `auth/SPEC-15-FRONT-PASSWORD-CHANGE-AUTH.md` | Frontend | Schema e store da etapa, tela de troca de senha com termos (25) | Auth 14 |
| 8 | `team/SPEC-04-FRONT-LIST-TEAM.md` | Frontend | Rota e navegação (24), contadores, filtros, lista, selos, ações de cargo, status e exclusão | Team 01, Team 03, UI-04 |
| 9 | `team/SPEC-05-FRONT-ADD-MEMBER-TEAM.md` | Frontend | Cadastro, `check-email` com debounce, diálogo da senha (3.1, 26) e ação "Gerar nova senha provisória" (reaproveita o diálogo) | Team 02, Team 03, UI-04, Team 04 |

A UI-04 não depende das specs de backend e pode ser feita em paralelo. As Specs 14 e 15 mudaram de nome porque perderam a seleção de empresa.

---

## 6. Pontos pendentes

Fechados em 2026-10-01 (o usuário aceitou as três recomendações):

- **6.1** Formato do login: envelope de sucesso com `next_step` (decisão 19).
- **6.2** Admin edita nome e telefone (decisão 12).
- **6.3** Nova senha provisória para qualquer membro, menos o próprio admin (decisão 15).

### 6.4. Confirmações menores

Podem ser fechadas na própria spec, se não houver objeção:

- **Nomes dos arquivos e numeração** da §5.
- **Nomes provisórios** dos códigos de erro e da rota de nova senha (§4).
- **Figma** da tela de troca de senha: se surgir, entra como revisão da Spec 15.
- **Revisão do `docs/team/archive/PLANO-ORIGINAL.md`** (escrito pelo time) para apontar a ADR-001 nas seções multiempresa. O agente só propõe.

---

## 7. Fora do escopo (registrado)

- Modelo de contas multiempresa: conta global, convite com aceite, seleção e troca de empresa (ADR-001 §5).
- Edição dos próprios dados pessoais pelo usuário, a tela "Meu perfil".
- Liberação do e-mail de ex-funcionário (fica com o suporte).
- Rate limiting de `check-email`, login e cadastro (Spec 03 §9).
- Corte imediato do access token por consulta ao banco em rotas sensíveis (decisão 3).
- Recuperação de senha por e-mail (o funcionário pede ao admin, decisão 15; o admin pede ao suporte).
- Abas "Notificações" e "Sistema & Segurança" (decisão 24).
- Cargo livre na sidebar, como "Chef Executivo" (decisão 27).

---

## 8. Próximo passo

1. ~~Escrever as specs da §5, uma por vez.~~ Feito em 2026-10-01: as nove estão aprovadas.
2. Implementar seguindo o [roteiro de implementação](../../../specs/team/ROTEIRO-IMPLEMENTACAO.md).
