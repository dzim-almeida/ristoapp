# Team 08 — Convite e link de acesso

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI) |
| Dependências | Auth 33 |
| Bloqueia     | Team 09 |
| Referência   | [ADR-001 do auth](../../docs/auth/adr/ADR-001-EMAIL-LINK-ACCESS.md); [roteiro](../auth/ROTEIRO-EMAIL-LINK-ACCESS.md) |

## 1. Objetivo

O admin cadastra o funcionário e o sistema envia o convite. Nenhuma resposta traz senha. "Gerar nova senha provisória" vira "enviar link".

## 2. Escopo

**Dentro:** `POST /team/members` novo; `POST /team/members/{member_id}/access-link`; remoção de `/temporary-password` e das funções antigas do contrato.

**Fora:** tela (Team 09); colunas e login antigo (Auth 36).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/team/{router,service,schema,errors}.py` | alterar | §4 e §5 |
| `backend/src/modules/auth/members.py`, `public.py` | alterar | Saem `create_member_user`, `reset_temporary_password`, `IssuedTemporaryPassword` |
| `.agent/rules/api-contract.md` | alterar | §1.2 (exemplo) e §5.3 (`ACCESS_LINK_RATE_LIMITED` no `423`) |
| `.agent/rules/backend-architecture.md` | alterar | Contrato do `auth` |
| `backend/tests/modules/team/{conftest,test_create_member,test_member_password_delete,test_member_role_status,test_last_admin_concurrency,test_list_members}.py` | alterar | §8 |
| `backend/tests/modules/auth/{test_members_contract,test_temporary_password,test_change_password,test_login}.py`, `backend/tests/modules/operational/test_operational_pin.py`, `backend/tests/test_architecture.py` | alterar | Quem usava as funções antigas monta a senha provisória pendente direto no banco (o fluxo antigo continua testado até a Auth 36) |

## 4. Contrato da API

| Rota | Sucesso | Erros |
|------|---------|-------|
| `POST /team/members` (corpo igual) | `201 { member, expires_at, email_sent }` | `409 MEMBER_ALREADY_EXISTS`, `409 EMAIL_ALREADY_REGISTERED` |
| `POST /team/members/{member_id}/access-link` (sem corpo) | `201 { member, expires_at, email_sent }` | `404 MEMBER_NOT_FOUND`, `403 CANNOT_MODIFY_SELF`, `409 MEMBER_INACTIVE`, `423 ACCESS_LINK_RATE_LIMITED`, e o erro da Team 06 quando o alvo é outro admin |

- `ACCESS_LINK_RATE_LIMITED`: "Você já enviou links há pouco para esta pessoa. Aguarde para enviar outro.", com `details` `locked_until`.
- `MEMBER_INACTIVE`: "Reative o acesso deste colaborador antes de enviar o link."
- `email_sent: false` = membro e link criados, mas o provedor recusou. Nunca vira erro: o cadastro valeu.
- `status` continua `active`, `pending`, `inactive`; `pending` cobre "não confirmou o e-mail" e a senha provisória antiga.

## 5. Especificação técnica

- Ordem das checagens: `404 → 403 → 409 → 423`. `_load_target` com trava, como nas outras ações.
- `commit` **antes** de enviar. O envio é aguardado dentro da requisição (não em segundo plano), porque a resposta diz se ele foi aceito; o tempo máximo é o do cliente do provedor (CORE-03).
- Nenhuma conexão do banco fica presa durante o envio: conferir que o `commit` a devolve ao pool e que nada é lido depois.
- Logs `team_member_created` e `team_member_access_link_sent`, só com ids e `email_sent`.

## 6. Decisões

- **D1.** `423`, não `429`: é o status do projeto para excesso de tentativas (`api-contract.md` §5.3).
- **D2.** Membro inativo não recebe link: ele não funcionaria.
- **D3.** O link nunca é mostrado ao admin, nem quando o envio falha: voltaria o problema da senha provisória.
- **D4.** A senha antiga e as sessões do membro continuam até ele criar a nova. Para cortar o acesso na hora, o admin desativa.
- **D5 (confirmadas pelo dono do produto).** E-mail real obrigatório; 72 h no convite; funcionário não recupera sozinho.

## 7. Ajustes em outras specs

Notas de revisão em Team 02 e 03, ADR-001 do team (§2, §4.1, §4.2) e acordo do team (decisões 2, 5, 9, 13, 15, 16, 17, 19, 22, 25, 26).

## 8. Critérios de aceite e casos de teste

- [ ] Nenhuma resposta nem log do `team` traz senha, token ou link.
- [ ] `/temporary-password` responde `404`.
- [ ] Suíte completa verde.

1. Cadastro → `201`, `expires_at` em 72 h, `email_sent: true`, um e-mail, e o link leva à sessão com o papel certo. 2. Provedor falha → `201`, `email_sent: false`, membro criado. 3. Pendente na lista, no resumo e no filtro; ativo depois de criar a senha. 4. Reenvio revoga o link anterior. 5. Link para membro ativo: senha antiga e sessão valem até a nova; depois caem. 6. Menos de 60 s e quarto na hora → `423` com `locked_until`. 7. Próprio admin → `403`. 8. Membro de outra empresa → `404`, sem e-mail. 9. Estoquista e cozinheiro → `403 FORBIDDEN_ROLE`. 10. Inativo → `409`. 11. Regra da Team 06 com alvo admin. 12. Excluir pendente apaga o link; excluir quem já entrou → `409`. 13. E-mail de cadastro público vencido → `available` e cadastro aceito. 14. Corrida: excluir contra `confirm` → ou excluído, ou ativo, nunca `500`. 15. Pendente antigo (senha provisória) ainda entra pelo fluxo antigo e também pelo link.
