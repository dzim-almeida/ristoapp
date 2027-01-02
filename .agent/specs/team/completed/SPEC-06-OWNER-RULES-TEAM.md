# Team 06 — Proteção do dono e do admin

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2027-01-02) — revisão 1 |
| Camada       | Backend (FastAPI) |
| Dependências | Auth 22, Team 03 |
| Bloqueia     | Team 07 |
| Referência   | [ADR-002](../../../docs/team/adr/ADR-002-DONO-DO-RESTAURANTE.md); [roteiro](../../auth/ROTEIRO-SEGURANCA-LOGIN-DONO.md) |

> **Revisão 1 (2027-01-02) — implementação:** (1) **Própria linha:** as regras 5 e 6 da §5 não valem quando o alvo é quem chama (só o `PATCH /{member_id}` chega até ali); aplicadas ao pé da letra, o dono e o admin comum não editariam o próprio nome (casos 17 e 18). (2) `get_active_member_by_user` ganhou `populate_existing`, o "se" da §5: o caso 28 carrega os membros na sessão antes da trava e, sem ele, as cinco escritas passam. Os casos 22 e 25 também falham sem ele. O caso 28 falha ainda com quem chama lido antes da trava e sem o `FOR UPDATE` dos admins. (3) O caso 28 roda nas cinco rotas. (4) Testes da Team 03 ajustados: os casos 11 e 18 deram lugar ao 29, e o "admin não se exclui" não põe mais o admin como pendente (um admin pendente agora recebe `403 FORBIDDEN_ROLE`). O caso 13 da Team 02 passou a esperar `is_owner`.

## 1. Objetivo

Impedir que um admin altere o dono, ou que cadastre, promova ou altere outro admin, e que um admin já removido continue escrevendo na equipe com um token velho.

## 2. Escopo

**Dentro:** regras no `team/service.py`, dois erros novos, conferência de quem chama no banco, admin pendente fora da conta do último admin, `is_owner` em `TeamMemberOut`.
**Fora:** leituras (`GET`, `check-email`) seguem com o papel do token; tela (Team 07).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/team/service.py` | alterar | guardas da §5 |
| `backend/src/modules/team/errors.py` | alterar | `owner_protected`, `owner_only_action`, `forbidden_role` |
| `backend/src/modules/team/schema.py` | alterar | `TeamMemberOut.is_owner: bool` |
| `backend/src/modules/auth/database/repository.py` | alterar | `lock_active_admins` devolve só quem já fez o primeiro acesso |
| `backend/src/modules/auth/members.py` | alterar | docstring de `lock_active_admins` |
| `backend/tests/modules/team/`, `tests/modules/auth/test_members_contract.py` | alterar | casos da §8; `admin_a` passa a ser o dono nas fixtures |

## 4. Contrato da API

| Rota | Erros novos |
|------|-------------|
| `POST /members` | `403 FORBIDDEN_ROLE` quando quem chama não é mais admin ativo no banco; `403 OWNER_ONLY_ACTION` com `role = admin` quando quem chama não é o dono |
| `PATCH …/role`, `PATCH …/status`, `PATCH …/{member_id}`, `POST …/temporary-password`, `DELETE …/{member_id}` | `403 FORBIDDEN_ROLE`, `403 OWNER_PROTECTED`, `403 OWNER_ONLY_ACTION` |

| Código | Mensagem |
|--------|----------|
| `OWNER_PROTECTED` | "Só o próprio dono do restaurante pode alterar a conta dele." |
| `OWNER_ONLY_ACTION` | "Só o dono do restaurante pode cadastrar, promover ou alterar administradores." |
| `FORBIDDEN_ROLE` | "Operação não autorizada para o seu perfil de acesso." (mesmo código e texto do `auth`) |

`TeamMemberOut` ganha `is_owner` (acréscimo).

## 5. Especificação técnica

Ordem em toda escrita com `{member_id}`:

1. trava os admins ativos da empresa e depois o membro (ordem de hoje, agora em **todas** as rotas: o parâmetro `lock_admins` sai);
2. quem chama é admin ativo com o primeiro acesso feito → senão `403 FORBIDDEN_ROLE`;
3. membro existe na empresa → senão `404`;
4. não é a própria conta → `403 CANNOT_MODIFY_SELF` (menos em `update_profile`, que segue permitido na própria linha);
5. alvo é o dono → `403 OWNER_PROTECTED`;
6. quem chama não é o dono, e o alvo é admin (em qualquer situação) **ou** o cargo pedido no `PATCH …/role` é `admin` → `403 OWNER_ONLY_ACTION`;
7. regras de `409` de hoje.

```python
async def _require_acting_admin(session, ctx) -> auth.MemberInfo:
    """The token keeps the role for up to 15 minutes after a demotion: the database decides."""
    actor = await auth.get_active_member_by_user(session, company_id=ctx.company_id, user_id=ctx.user_id)
    if actor is None or actor.role != auth.CompanyRole.ADMIN or actor.must_change_password:
        raise forbidden_role()
    return actor
```

`get_active_member_by_user` já confere usuário, vínculo e empresa ativos. Ele é chamado **depois** da trava, para ler a linha já confirmada por uma transação concorrente; se a leitura vier do identity map, acrescente `populate_existing` no repository. `create_member` chama `_require_acting_admin` e, com `role = admin`, exige `actor.is_owner`, os dois antes do `get_email_status` e do Argon2; sem trava (criar antes ou depois de um rebaixamento concorrente são duas ordens válidas).

`repository.lock_active_admins`: trava todos os vínculos de admin ativos (`with_for_update(of=CompanyMember)`, `ORDER BY id`) e devolve só os ids de quem tem `users.is_active` e `NOT must_change_password`.

Log: cada recusa por `OWNER_PROTECTED` ou `OWNER_ONLY_ACTION` registra `team_member_change_refused` em `warning`, com `company_id`, `member_id` (ausente no cadastro), `actor_id` e `error` (o código; `code` seria mascarado pela Auth 23). Só ids.

## 6. Decisões desta spec

1. `_guard_last_admin` continua como segunda barreira. Com as regras novas ela não é alcançável pela API (o dono é sempre admin ativo, e empresa sem dono não altera admins); o teste dela passa a ser direto na função.
2. Empresa sem dono: a regra 6 vale para todos os admins dela (ADR-002 §4).
3. Só o dono cria admin, por cadastro ou por promoção. **Assumida, pendente de confirmação do dono do produto** (ADR-002 §5, item 1): hoje qualquer admin pode.
4. A promoção de quem já é admin inativo (reativar) é ação sobre admin: só o dono.

## 7. Critérios de aceite

- [x] Nenhuma das cinco rotas altera o dono quando quem chama é outro admin, e nenhuma senha provisória do dono é emitida.
- [x] Um admin que não é o dono não consegue criar outro admin por nenhuma rota.
- [x] Admin rebaixado, desativado ou com senha provisória pendente não escreve, mesmo com token válido.
- [x] Toda recusa deixa o banco igual (papel, status, hash da senha e sessões do alvo).
- [x] Membro de outra empresa continua `404`, inclusive se for dono lá.

## 8. Casos de teste

`test_owner_rules.py`: **01–05** admin comum sobre o dono, uma por rota → `403 OWNER_PROTECTED`, banco igual; **06–10** admin comum sobre outro admin, uma por rota → `403 OWNER_ONLY_ACTION`; **11** admin inativo: reativar por admin comum → `OWNER_ONLY_ACTION`; **12–16** o dono faz as cinco ações sobre outro admin (o `DELETE` num admin pendente) → sucesso; **17** o dono edita o próprio nome → `200`; **18** admin comum edita o próprio nome → `200`; **19** admin comum cuida de cozinheiro e estoquista → sucesso; **20** admin comum promove um estoquista a admin → `OWNER_ONLY_ACTION`, cargo igual; **21** empresa sem dono: admin sobre admin, promoção e cadastro de admin → `OWNER_ONLY_ACTION`; **33** admin comum cadastra com `role = admin` → `OWNER_ONLY_ACTION`, nenhum usuário criado, a mesma resposta com e-mail livre ou já em uso e sem gastar Argon2; **34** o dono cadastra e promove a admin → sucesso, e o novo admin nasce com `is_owner = false`; **35** admin comum cadastra cozinheiro e estoquista → `201`; **36** rebaixar (`cook` e `stockist`) e desativar o dono, por um admin comum (`403 OWNER_PROTECTED`) e pelo próprio dono (`403 CANNOT_MODIFY_SELF`): nunca `500`, a API não alcança o `CHECK` do banco.
`test_acting_admin.py`: **22** token de admin com vínculo rebaixado, **23** desativado, **24** conta desativada, **25** senha provisória pendente, **26** empresa desativada → `403 FORBIDDEN_ROLE` nas seis escritas, banco igual; **27** dono de outra empresa como alvo → `404`.
`test_last_admin_concurrency.py` (sessões reais): **28** o dono rebaixa B enquanto B altera um cozinheiro: a escrita de B, que espera a trava, recebe `FORBIDDEN_ROLE`. Substitui os casos 43 a 45 da Team 03, que passam a ser impossíveis; o caso 46 fica.
`test_member_role_status.py`: **29** `_guard_last_admin` recusa com um só admin e libera quando o alvo é pendente. `test_members_contract.py`: **30** `lock_active_admins` não devolve admin pendente nem conta desativada.
`test_list_members.py`: **31** `is_owner` na lista. Log: **32** a recusa registra só ids.
