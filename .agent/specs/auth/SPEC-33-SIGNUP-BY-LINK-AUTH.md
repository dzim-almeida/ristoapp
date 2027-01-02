# Auth 33 — Cadastro sem senha, contrato de membros e M2

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI) |
| Dependências | Auth 32 |
| Bloqueia     | Auth 35, Team 08 |
| Referência   | [ADR-001](../../docs/auth/adr/ADR-001-EMAIL-LINK-ACCESS.md); [roteiro](./ROTEIRO-EMAIL-LINK-ACCESS.md) |

## 1. Objetivo

O cadastro de empresa deixa de pedir senha e de abrir sessão; o `public.py` ganha o convite e o link de acesso para o `team`; e usuário novo passa a nascer não confirmado (M2).

## 2. Escopo

**Dentro:** `POST /auth/register` novo; substituição de cadastro vencido; limite por IP; funções novas do contrato de membros; M2; scripts de seed.

**Fora:** rotas do `team` (Team 08), que até lá segue com a senha provisória; remoção das funções antigas (Team 08) e das colunas (Auth 36).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/auth/signup.py` | criar | Caso de uso do cadastro (sai do `service.py`) |
| `backend/src/modules/auth/{service,router,schema,errors,emails,constants}.py` | alterar | §4 e §5 |
| `backend/src/modules/auth/members.py`, `public.py` | alterar | §6 |
| `backend/src/modules/auth/database/{model,repository}.py` | alterar | Sem `server_default`; consultas |
| `backend/alembic/versions/<rev>_auth_require_email_verification.py` | criar | M2 |
| `backend/scripts/seed_count_and_label.py` | alterar | Cria as três contas direto no banco (§7) |
| `.agent/rules/api-contract.md` | alterar | §2: `202` |
| `.agent/rules/backend-architecture.md` | alterar | §4: contrato do `auth` |
| `backend/tests/modules/auth/test_register.py` | reescrever | §10 |
| `backend/tests/modules/auth/test_members_contract.py`, `test_models.py`, `backend/tests/test_architecture.py` | alterar | §10 |
| Testes que criam `User(...)` direto e depois abrem sessão | alterar | Passam `email_verified_at`; achar com `grep -rn "User(" backend/tests` |
| Testes que entram por `/auth/register` | alterar | Usam um auxiliar único que cadastra, lê o link da caixa `memory` e confirma |

## 4. Contrato da API

`POST /api/v1/auth/register`, corpo atual **sem `password`** → `202 { expires_in: 86400 }`, sem cookie.

| Código | Status | Quando |
|--------|--------|--------|
| `CNPJ_ALREADY_REGISTERED` | 409 | CNPJ de outra empresa confirmada ou com cadastro ainda dentro do prazo |
| `REGISTRATION_BLOCKED` | 423 | Mais de 10 cadastros por hora do mesmo IP; `details` com `locked_until` |
| `VALIDATION_ERROR` | 422 | Corpo inválido, inclusive `password` enviado |

`EMAIL_ALREADY_REGISTERED` deixa de sair desta rota.

## 5. Cadastro

Situação da conta do e-mail (`E`) e da empresa do CNPJ (`C`). "Cadastro pendente" = usuário não confirmado cujo link mais recente é `signup`. "Vencido" = pendente sem link válido.

1. Limite por IP (antes de tudo). Usa o IP de `request.client.host` (o proxy confiável já está configurado, CORE-02) e o contador do Lote 1 (Auth 25).
2. Argon2 de um segredo aleatório, **em todos os caminhos**, antes de abrir transação: iguala o tempo entre e-mail novo e existente.
3. Cadastros **vencidos** donos de `E` ou `C` são apagados (§5.1).
4. `C` pertence a outra conta, ou a uma conta já confirmada → `409`. Esta checagem vem antes da do e-mail.
5. `E` é cadastro pendente e válido → emite link novo para ele, sem trocar os dados gravados; limite excedido → nada. `202`.
6. `E` é qualquer outra conta → aviso "você já tem conta", no máximo 3 por hora por conta. `202`, nada gravado.
7. Senão cria usuário (hash inutilizável, `email_verified_at` nulo, termos aceitos), empresa e vínculo `admin` (com o dono, conforme a Auth 22), emite link `signup` de 24 h, `commit`, e-mail em segundo plano. `202`.

Corrida: `uq_users_email` → `202` sem e-mail novo; `uq_companies_document` → `409`.

E-mail do passo 6: assunto "Você já tem conta no RistoApp"; "Olá." · "Alguém tentou cadastrar um restaurante com este e-mail, mas ele já tem uma conta no RistoApp." · botão **Entrar** (`/login`) · "Esqueceu a senha? Administradores usam "Esqueci minha senha" na tela de entrada. Funcionários pedem um novo link ao administrador do restaurante." · "Se não foi você, ignore este e-mail."

O limite do passo 6 usa o mesmo contador do passo 1, com o `user_id` como chave.

### 5.1. Apagar cadastro vencido

`discard_expired_signup(session, *, email=None, document=None) -> None`: acha os candidatos, trava o usuário, **confere de novo sob a trava** (não confirmado, último link `signup`, nenhum link válido, empresa com um único membro), apaga usuário e empresa. As FKs `RESTRICT` das tabelas de negócio seguem como proteção: se algo referenciar a empresa, a operação falha em vez de apagar. Log `expired_signup_discarded` só com ids.

## 6. Contrato de membros (`public.py`)

```python
async def invite_member(session, *, company_id, name, email, phone, role, issued_by) -> MemberInvite
async def issue_member_access_link(session, *, company_id, member_id, issued_by) -> MemberInvite | None
async def send_access_link(sender, invite: MemberInvite) -> bool
```

- `MemberInvite(member: MemberInfo, expires_at: datetime, link: IssuedAccessLink = field(repr=False), company_name: str)`. O `team` nunca lê `link`: só passa o objeto de volta a `send_access_link`, depois do `commit`.
- `invite_member`: descarta cadastro público vencido com o mesmo e-mail (ADR-001 §5), cria o usuário não confirmado e emite `invite` de 72 h. E-mail ocupado → `EmailAlreadyInUseError`.
- `issue_member_access_link`: não confirmado → `invite` de 72 h; confirmado → `reset` de 24 h. A senha atual e as sessões não mudam aqui. Limite → `AccessLinkRateLimitedError` (exportada).
- `send_access_link`: envia e devolve se o provedor aceitou. Falha vai ao log (`access_link_email_failed`, com `user_id`), sem exceção.
- `MemberInfo` ganha `email_verified: bool`. Pendente passa a ser `must_change_password or not email_verified`, na lista, no filtro e em `delete_pending_member` (que continua exigindo `terms_accepted_at` nulo).
- `get_email_status`: cadastro público vencido conta como `AVAILABLE`.
- `set_member_active(False)` também revoga os links abertos.
- `create_member_user` (antiga, até a Team 08) passa a gravar `email_verified_at=now`, senão a senha provisória não entraria depois da M2.

## 7. M2 e scripts

- M2: `ALTER COLUMN email_verified_at DROP DEFAULT`; o model perde o `server_default`. Sem isso, o SQLAlchemy omite o `None` e o usuário novo nasce confirmado.
- Durante o deploy, o código antigo ainda no ar pode criar usuário sem a coluna: ele fica não confirmado e entra pedindo um link (Auth 32 §6.1).
- `seed_count_and_label.py`: as três contas são criadas direto no banco, já confirmadas, com a guarda de produção do `seed.py`; o resto continua pela API. `seed_cmv_cycles.py` só faz login e não muda.

## 8. Decisões

- **D1.** O cadastro vencido só sai quando alguém precisa do e-mail ou do CNPJ. Sem tarefa agendada.
- **D2.** Cadastro pendente e válido não é sobrescrito: outra pessoa trocaria os dados de quem ainda vai clicar.
- **D3.** Risco residual do `409` de CNPJ: ADR-001 §3.
- **D4.** Limite de 10 por hora por IP: cadastro é raro, e um restaurante tem um IP só.
- **D5 (confirmadas pelo dono do produto).** Sem senha no cadastro; resposta igual para e-mail existente; 24 h.

## 9. Ajustes em outras specs

Notas de revisão em Spec 04 e 11 (cadastro), SPEC-08 §5.1 (exceção do cadastro nunca confirmado), Auth 13 (contrato). `api-contract.md` §2: linha `202` para trabalho que termina por e-mail.

## 10. Critérios de aceite e casos de teste

- [ ] Respostas de e-mail novo, existente e pendente são idênticas (status, corpo, cabeçalhos).
- [ ] Depois da M2, `INSERT` sem a coluna deixa o usuário não confirmado.
- [ ] Nenhum cadastro confirmado, convite de funcionário ou cadastro dentro do prazo é apagado.
- [ ] Suíte completa verde; `alembic check` sem diferenças.

`test_register.py`: 1. Cadastro → `202`, sem cookie, usuário não confirmado, e-mail. 2. Fluxo inteiro até a sessão de admin. 3. Login antes de confirmar → `INVALID_CREDENTIALS`. 4. `password` no corpo → `422`. 5. E-mail confirmado → `202` idêntico, nada gravado, aviso enviado, limite de 3 por hora. 6. E-mail de funcionário convidado → igual ao 5, e o convite continua valendo. 7. Pendente válido → link novo, dados antigos mantidos. 8. Vencido com o mesmo e-mail → substituído. 9. Vencido com o mesmo CNPJ e outro e-mail → substituído; o link antigo não vale. 10. CNPJ confirmado ou pendente válido de outro → `409`, também quando o e-mail já existe. 11. Link vencido, mas reenviado e válido → não é substituído. 12. IP: 11º → `423` com `locked_until`; outro IP passa. 13. **Concorrência**: dois cadastros iguais → uma conta; cadastro substituindo contra `confirm` do vencido reenviado → um só vence, sem `500`. 14. Empresa com registro de negócio nunca é apagada.

`test_members_contract.py`: 15. Convite cria não confirmado com 72 h. 16. Convite sobre cadastro público vencido. 17. Link para pendente e para confirmado (sessões e senha intactas). 18. Membro de outra empresa → `None`. 19. Falha do provedor → `False` e log sem token. 20. Desativar revoga links. 21. Pendente na lista, no filtro e na exclusão, pelos dois critérios. 22. `repr(MemberInvite)` sem token.

`test_models.py`: 23. Usuário novo nasce não confirmado (inverte o 14 da Auth 31). `test_architecture.py`: 24. Lista do `public.py` atualizada.
