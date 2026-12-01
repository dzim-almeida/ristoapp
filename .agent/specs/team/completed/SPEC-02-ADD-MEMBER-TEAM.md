# Team 02 — Cadastro de membro

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-01) — revisão 1 |
| Camada       | Backend (FastAPI) |
| Dependências | Team 01, Auth 13, Auth 14 |
| Bloqueia     | Team 05 |
| Referência   | [ADR-001](../../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md); [acordo do `team`](../../../docs/team/claude/MEMORY.md) decisões 6, 7, 12, 14, 22 e §3.1; Figma "Cadastro de Membro da Equipe (Light)" (`225-458`, [`LINKS.md`](../../../docs/team/figma/LINKS.md)) |

> **Revisão 1 (2026-10-01) — implementação:** (1) o `BRPhone` recusa `""`, então o `CreateMemberRequest` tem um `field_validator(mode="before")` que transforma texto vazio ou só com espaços em `None` (§5); (2) o caso 21 força a sobreposição envolvendo o `auth.create_member_user` do contrato: a primeira criação segura a transação aberta depois do insert, e a segunda passa pela checagem prévia e espera o `uq_users_email`; (3) o caso 27 confere também que o evento `team_member_created` foi logado.

> **Revisão 2 (2026-12-01):** [Auth 18](../../auth/completed/SPEC-18-COMPANY-PROFILE-AUTH.md) D5: o helper `_blank_to_none` do `team/schema.py` foi para o `core` (`blank_to_none` em `core/validators/types.py`), e o `team` passa a importá-lo de lá. Comportamento igual.

---

## 1. Objetivo

Permitir que o admin cadastre um funcionário na própria empresa:

- `POST /api/v1/team/members/check-email`: diz, enquanto o admin digita, se o e-mail pode ser usado;
- `POST /api/v1/team/members`: cria o funcionário com nome, e-mail, telefone e cargo, e devolve a **senha provisória uma única vez**.

O funcionário nasce pendente (`must_change_password = true`) e troca a senha no primeiro acesso (Auth 14).

**Por que depende da Auth 14:** sem a etapa de troca de senha no login, o funcionário recém-criado entraria direto com a senha que o admin conhece.

## 2. Escopo

**Dentro do escopo**
- As duas rotas, os schemas e os erros `MEMBER_ALREADY_EXISTS` e `EMAIL_ALREADY_REGISTERED`.
- Criação do `team/errors.py`.

**Fora do escopo**
- Tela de cadastro, debounce do `check-email` e diálogo da senha (Team 05).
- Nova senha provisória para quem já existe (Team 03).
- Rate limiting do `check-email` e do cadastro (acordo §7).
- Cadastro sem e-mail ou por PIN ([preocupações operacionais](../../../docs/team/PREOCUPACOES-OPERACIONAIS.md) §1 e §2).

---

## 3. Arquivos afetados

```
backend/src/modules/team/
├── errors.py                 # CRIAR — member_already_exists, email_already_registered (§6.3)
├── schema.py                 # ALTERAR — CheckEmailRequest/Out, CreateMemberRequest, CreatedMemberOut (§5)
├── service.py                # ALTERAR — check_email, create_member (§6.1, §6.2)
└── router.py                 # ALTERAR — POST /members/check-email, POST /members (§6.4)
backend/tests/modules/team/
├── test_check_email.py       # CRIAR
└── test_create_member.py     # CRIAR
```

Nenhum arquivo do `auth` muda: tudo vem do contrato da Auth 13 (`get_email_status`, `create_member_user`, `EmailAlreadyInUseError`).

---

## 4. Contrato da API

Mesmas regras da Team 01: admin obrigatório (`401`/`403`), empresa do token, `Cache-Control: no-store`.

### 4.1. `POST /api/v1/team/members/check-email`

**Request**

```json
{ "email": "fernanda.santos@exemplo.com" }
```

O e-mail usa o tipo `NormalizedEmail` (Spec 03 §8.3): espaços removidos, minúsculas, formato validado.

**Response `200`**

```json
{ "success": true, "data": { "status": "available" } }
```

| `status` | Quando | Na tela (Team 05) |
|----------|--------|-------------------|
| `available` | Nenhum usuário tem esse e-mail | Aviso verde do Figma: "Novo usuário elegível…" |
| `already_member` | O e-mail é de alguém desta empresa, ativo, inativo ou pendente | "Este e-mail já faz parte da sua equipe." Envio bloqueado |
| `email_in_use` | O e-mail é de alguém de outro restaurante | "Este e-mail já está em uso no RistoApp." Envio bloqueado |

- A resposta **não traz** nome, empresa nem nenhum outro dado do dono do e-mail (decisão 6).
- E-mail com formato inválido: `422 VALIDATION_ERROR` com `field = "email"`.
- **Por que `POST`:** o e-mail vai no corpo, e não na URL, para não aparecer em logs de acesso nem no histórico do navegador (decisão 7).
- **Por que o `check-email` não é um vazamento novo:** o `/auth/register`, que é público, já responde `409 EMAIL_ALREADY_REGISTERED` para e-mail existente (ADR-001 §4.2). Aqui a rota ainda exige admin.

### 4.2. `POST /api/v1/team/members`

**Request**

```json
{
  "email": "fernanda.santos@exemplo.com",
  "name": "Fernanda Santos",
  "phone": "(11) 98452-9011",
  "role": "stockist"
}
```

| Campo | Tipo | Obrigatório | Campo no Figma |
|-------|------|-------------|----------------|
| `email` | `NormalizedEmail` | Sim | "E-mail Corporativo ou Pessoal" |
| `name` | `PersonName` | Sim | "Nome Completo" |
| `phone` | `BRPhone` | Não (`null` ou ausente) | "Telefone / WhatsApp (Opcional)". Gravado só com dígitos |
| `role` | `admin` \| `stockist` \| `cook` | Sim | "Cargo / Nível de Permissão" |

**Response `201`**

```json
{
  "success": true,
  "data": {
    "member": {
      "id": "6b1f…",
      "user_id": "3fa8…",
      "name": "Fernanda Santos",
      "email": "fernanda.santos@exemplo.com",
      "phone": "11984529011",
      "role": "stockist",
      "status": "pending",
      "joined_at": "2026-10-01T17:45:00Z"
    },
    "temporary_password": "K7QM-9XRT-4HWZ"
  }
}
```

- `member` tem o mesmo formato de um item da lista (`TeamMemberOut`, Team 01 §4.1). A tela pode inserir a linha sem buscar a lista de novo.
- `status` sempre `pending`: o funcionário ainda não fez o primeiro acesso.
- `temporary_password` só aparece **nesta resposta**. Não é gravada em texto, não vai para log e não há rota para lê-la depois (decisão 22). Perdeu a senha? O admin gera outra (Team 03).
- A validade de 7 dias não vem na resposta: é fixa (`TEMPORARY_PASSWORD_TTL_DAYS`, Auth 13 §5), e a tela pode dizer "válida por 7 dias".

**Erros**

| Status | `code` | `field` | Quando | Mensagem |
|--------|--------|---------|--------|----------|
| `409` | `MEMBER_ALREADY_EXISTS` | `email` | O e-mail já é de alguém desta empresa | "Este e-mail já faz parte da sua equipe." |
| `409` | `EMAIL_ALREADY_REGISTERED` | `email` | O e-mail já é de alguém de outro restaurante, ou outro cadastro com o mesmo e-mail terminou um instante antes | "Este e-mail já está em uso no RistoApp." |
| `422` | `VALIDATION_ERROR` | por campo | Campo faltando, formato inválido, cargo fora da lista, campo extra | CORE-01 §4.4 |

`EMAIL_ALREADY_REGISTERED` reaproveita o código do cadastro de restaurante (Spec 04), porque significa a mesma coisa. A mensagem é a do `team`.

---

## 5. Schemas — `team/schema.py`

```python
class EmailAvailability(StrEnum):
    AVAILABLE = "available"
    ALREADY_MEMBER = "already_member"
    EMAIL_IN_USE = "email_in_use"


class CheckEmailRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: NormalizedEmail


class CheckEmailOut(BaseModel):
    status: EmailAvailability


class CreateMemberRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: NormalizedEmail
    name: PersonName
    phone: BRPhone | None = None
    role: CompanyRole


class CreatedMemberOut(BaseModel):
    member: TeamMemberOut
    temporary_password: str
```

- `extra="forbid"` impede, por exemplo, que alguém envie `company_id`, `is_active` ou `must_change_password` esperando que sejam gravados (regra de backend §2).
- Não existe campo de senha na entrada: quem gera é o `auth` (decisão 2).
- `phone` vazio (`""`) é tratado como ausente, como no cadastro de restaurante (Spec 11). Se o `BRPhone` hoje recusa `""`, o schema converte para `None` antes da validação.

---

## 6. Especificação técnica

### 6.1. `service.check_email()`

```python
_AVAILABILITY = {
    auth.EmailStatus.AVAILABLE: EmailAvailability.AVAILABLE,
    auth.EmailStatus.SAME_COMPANY: EmailAvailability.ALREADY_MEMBER,
    auth.EmailStatus.OTHER_COMPANY: EmailAvailability.EMAIL_IN_USE,
}


async def check_email(session: AsyncSession, ctx: SecurityContext, data: CheckEmailRequest) -> CheckEmailOut:
    status = await auth.get_email_status(session, email=data.email, company_id=ctx.company_id)
    return CheckEmailOut(status=_AVAILABILITY[status])
```

Só leitura, sem `commit`.

### 6.2. `service.create_member()`

```python
async def create_member(
    session: AsyncSession, ctx: SecurityContext, data: CreateMemberRequest,
) -> CreatedMemberOut:
    # 1. Common case: the right error before spending an Argon2 hash.
    match await auth.get_email_status(session, email=data.email, company_id=ctx.company_id):
        case auth.EmailStatus.SAME_COMPANY:
            raise member_already_exists()
        case auth.EmailStatus.OTHER_COMPANY:
            raise email_already_registered()

    # 2. Create user + membership with a temporary password.
    try:
        issued = await auth.create_member_user(
            session,
            company_id=ctx.company_id,
            name=data.name,
            email=data.email,
            phone=data.phone,
            role=data.role,
            issued_by=ctx.user_id,
        )
    except auth.EmailAlreadyInUseError:
        raise email_already_registered() from None

    await session.commit()
    logger.info(
        "team_member_created",
        extra={"company_id": str(ctx.company_id), "member_id": str(issued.member.member_id),
               "actor_id": str(ctx.user_id), "role": data.role.value},
    )
    return CreatedMemberOut(member=to_member_out(issued.member), temporary_password=issued.temporary_password)
```

| Ponto | Regra |
|-------|-------|
| Checagem prévia + constraint | Mesmo padrão do cadastro de restaurante (Spec 04 §6.4). A checagem dá o erro certo no caso comum; o `uq_users_email` resolve a corrida |
| Corrida | Dois cadastros com o mesmo e-mail ao mesmo tempo: o segundo cai em `EmailAlreadyInUseError` e vira `EMAIL_ALREADY_REGISTERED`, mesmo que os dois sejam da mesma empresa. A mensagem continua correta ("já está em uso"), e a lista mostra o membro criado (decisão 14) |
| `issued_by` | O admin que cadastrou (`ctx.user_id`), gravado pela Auth 13 para responder "quem gerou essa senha" ([preocupações](../../../docs/team/PREOCUPACOES-OPERACIONAIS.md) §4) |
| Commit | Uma transação: usuário e vínculo entram juntos ou nada entra |
| Log | Evento `team_member_created` com ids e cargo. **Nunca** senha, e-mail, nome ou telefone (regra de backend §6) |
| `to_member_out` | A mesma conversão da Team 01 (`MemberInfo` → `TeamMemberOut`, com o status derivado). Fica num lugar só do `service.py` |

Admin pode cadastrar outro admin: o cargo `admin` é uma das opções do Figma, e a regra do último admin (Team 03) só trata de remoção.

### 6.3. Erros — `team/errors.py`

```python
def member_already_exists() -> AppError:
    return ConflictError(
        code="MEMBER_ALREADY_EXISTS",
        message="Este e-mail já faz parte da sua equipe.",
        field="email",
    )


def email_already_registered() -> AppError:
    return ConflictError(
        code="EMAIL_ALREADY_REGISTERED",
        message="Este e-mail já está em uso no RistoApp.",
        field="email",
    )
```

`field = "email"` para a tela mostrar o erro no campo, como o cadastro de restaurante faz (Spec 11 §6).

### 6.4. Router

```python
@router.post("/members/check-email", response_model=SuccessResponse[CheckEmailOut])
async def check_email(data: CheckEmailRequest, ctx: AdminContext, db: AsyncSession = Depends(get_db)):
    return SuccessResponse(data=await service.check_email(db, ctx, data))


@router.post("/members", response_model=SuccessResponse[CreatedMemberOut], status_code=status.HTTP_201_CREATED)
async def create_member(data: CreateMemberRequest, ctx: AdminContext, db: AsyncSession = Depends(get_db)):
    return SuccessResponse(data=await service.create_member(db, ctx, data))
```

`/members/check-email` fica declarada antes das rotas com `{member_id}` da Team 03, pelo mesmo motivo do `/members/summary` (Team 01 §6.3).

---

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Resposta do cadastro com `member` + `temporary_password` | A tela usa o `member` igual a um item da lista e mostra a senha no diálogo |
| D2 | Reaproveitar o código `EMAIL_ALREADY_REGISTERED` | Mesmo significado do cadastro de restaurante; o frontend já trata esse código |
| D3 | Checagem prévia antes do hash | Evita gastar um Argon2 (dezenas de ms) em e-mails que serão recusados |
| D4 | A corrida no mesmo restaurante responde `EMAIL_ALREADY_REGISTERED`, não `MEMBER_ALREADY_EXISTS` | O `auth` não diz em qual empresa o outro cadastro entrou; a mensagem continua verdadeira. Distinguir exigiria uma consulta extra só para um caso raro |
| D5 | Sem campo de validade na resposta | É uma constante; evita alterar o contrato da Auth 13, já aprovado |

---

## 8. Critérios de aceite

- [x] As duas rotas exigem admin (`401` sem token, `403` para estoquista e cozinheiro).
- [x] `check-email` devolve `available`, `already_member` (ativo, inativo ou pendente desta empresa) ou `email_in_use` (outra empresa), sem nenhum dado do dono do e-mail.
- [x] `check-email` normaliza o e-mail (maiúsculas e espaços) e responde `422` para formato inválido.
- [x] O cadastro cria usuário pendente e vínculo ativo na empresa do token, com o cargo pedido, e responde `201` com o membro (`status = pending`) e a senha provisória.
- [x] A senha devolvida entra no login e cai na etapa de troca de senha (Auth 14).
- [x] E-mail desta empresa → `409 MEMBER_ALREADY_EXISTS`; de outra empresa → `409 EMAIL_ALREADY_REGISTERED`; nada é gravado.
- [x] Dois cadastros simultâneos com o mesmo e-mail: um `201` e um `409 EMAIL_ALREADY_REGISTERED`, e um único usuário no banco.
- [x] Campos extras, cargo inválido, nome ou telefone inválidos geram `422` com o campo certo.
- [x] A senha provisória não aparece em nenhum log.
- [x] As respostas têm `Cache-Control: no-store`.

## 9. Casos de teste

Mesmo setup da Team 01. Duas empresas em todos os casos de isolamento.

### `tests/modules/team/test_check_email.py`

| # | Cenário | Resultado esperado |
|---|---------|--------------------|
| 01 | Sem token | `401 ACCESS_TOKEN_INVALID` |
| 02 | Estoquista | `403 FORBIDDEN_ROLE` |
| 03 | E-mail inexistente | `200`, `status = available` |
| 04 | E-mail de membro ativo desta empresa | `already_member` |
| 05 | E-mail de membro inativo e de membro pendente desta empresa | `already_member` nos dois |
| 06 | E-mail do próprio admin | `already_member` |
| 07 | E-mail de membro de outra empresa | `email_in_use` |
| 08 | `"  Fernanda@Exemplo.COM "` para um e-mail existente | Encontra o usuário |
| 09 | Conferir o corpo de 07 | Só `status`; nenhum nome, id ou empresa |
| 10 | `email = "sem-arroba"` | `422`, `field = "email"` |
| 11 | Campo extra no corpo | `422` |

### `tests/modules/team/test_create_member.py`

| # | Cenário | Resultado esperado |
|---|---------|--------------------|
| 12 | Sem token / estoquista | `401` / `403` |
| 13 | Cadastro válido | `201`; `member` com os dados enviados, `status = pending`; `temporary_password` no formato `XXXX-XXXX-XXXX` |
| 14 | Conferir banco depois de 13 | Usuário com `must_change_password = true`, `issued_by` = admin; vínculo ativo na empresa do token com o cargo pedido |
| 15 | Telefone com máscara | Gravado e devolvido só com dígitos |
| 16 | Sem `phone`, com `phone = null` e com `phone = ""` | `201`, `phone = null` |
| 17 | Login com a senha devolvida em 13 | `200`, `next_step = "change_password"` (Auth 14) |
| 18 | Membro aparece em `GET /members` com `status = pending` e conta no resumo | — |
| 19 | E-mail de membro desta empresa | `409 MEMBER_ALREADY_EXISTS`, `field = "email"`, nada gravado |
| 20 | E-mail de membro de outra empresa | `409 EMAIL_ALREADY_REGISTERED`, `field = "email"`, nada gravado |
| 21 | Dois cadastros simultâneos com o mesmo e-mail (interleaving forçado) | Um `201`, um `409 EMAIL_ALREADY_REGISTERED`, um usuário |
| 22 | `role = "manager"` | `422`, `field = "role"` |
| 23 | Sem `name` / nome só com espaços | `422`, `field = "name"` |
| 24 | Telefone inválido (`"123"`) | `422`, `field = "phone"` |
| 25 | Campo extra (`company_id`, `password`, `is_active`) | `422`, nada gravado |
| 26 | Cadastrar outro admin | `201`, `role = admin` |
| 27 | Logs capturados durante 13 | Sem a senha, sem e-mail, sem nome |
| 28 | Headers de 13 e de 19 | `Cache-Control: no-store` |
