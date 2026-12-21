# Equipe (`team`) — Visão geral

O módulo `team` cuida dos funcionários de um restaurante: o admin cadastra, edita, troca o cargo, desativa e gera senha provisória. Credenciais e sessão são do `auth`; o `team` consome só o `public.py` dele (`@/rules/backend-architecture.md`).

> O plano original do time (RFC de 34 seções, com o modelo multiempresa) estava em `archive/PLANO-ORIGINAL.md` (removido na limpeza de docs; ver histórico do git). Abra-o só para o histórico de uma decisão: onde ele diverge do que está implementado, valem a [ADR-001](./adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md) e as specs concluídas (`specs/team/completed/`, `specs/auth/completed/`).

## O que vale hoje

| Assunto (seção do plano original) | Comportamento |
|-----------------------------------|---------------|
| Vínculo (§1, §32, §34) | Cada funcionário pertence a **uma única empresa**: o cadastro sempre cria um usuário novo com senha provisória (`UNIQUE(user_id)` em `company_members`). |
| Senha provisória (§4.1, §4.2) | `must_change_password` e os campos `temporary_password_*` ficam em `users` (Auth 13). |
| Checagem de e-mail (§5.1, §12, §25) | `POST /api/v1/team/members/check-email` com o e-mail no corpo; responde só `status` (`available`, `already_member`, `email_in_use`) (Team 02). |
| Cadastro (§6, §7, §9, §13, §28) | `POST /api/v1/team/members` devolve `member` + `temporary_password` uma única vez; `409 MEMBER_ALREADY_EXISTS` ou `409 EMAIL_ALREADY_REGISTERED` (Team 02). |
| Login (§8, §18, §19, §29) | Sem seleção de empresa: `next_step = session` ou `change_password` (Auth 14). |
| Primeiro acesso (§10, §20, §26) | Token de etapa no login; a sessão começa depois de `POST /api/v1/auth/change-password`, na tela "Crie sua senha" (Auth 14 e 15). |
| Lista (§14) | Filtros `role`, `status` (`active`, `pending`, `inactive`) e `search`; ativos primeiro (Team 01). |
| Ações do admin (§15, §16, §21) | Editar nome e telefone, cargo, status, nova senha provisória e excluir pendente. `403 CANNOT_MODIFY_SELF`; último admin ativo protegido com `SELECT … FOR UPDATE` (Team 03). |
| Sessões (§23) | Desativar e gerar nova senha revogam os refresh tokens; o access token emitido vale até expirar (acordo, decisão 3). |
| Telas | `/configuracoes/equipe` e `/configuracoes/equipe/novo`, só para admin (Team 04 e 05). |

## Onde está cada coisa

| Assunto | Arquivo |
|---------|---------|
| Estado atual e arquivos principais | [`SUMMARY.md`](./SUMMARY.md) |
| Histórico | [`CHANGELOG.md`](./CHANGELOG.md) |
| Decisões do planejamento (acordo) | [`claude/MEMORY.md`](./claude/MEMORY.md) |
| Riscos ainda abertos | [`PREOCUPACOES-OPERACIONAIS.md`](./PREOCUPACOES-OPERACIONAIS.md) |
| Telas no Figma | [`figma/LINKS.md`](./figma/LINKS.md) |
| Aprendizados | [`learn/`](./learn/) |
