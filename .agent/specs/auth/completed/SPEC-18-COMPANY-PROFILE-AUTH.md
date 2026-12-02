# Auth 18 — Cadastro da empresa: razão social, nome fantasia, telefone e endereço

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-01) |
| Camada       | Backend (FastAPI) |
| Dependências | Auth 02 (`companies`), Auth 03 (validadores), Auth 04 (cadastro) |
| Bloqueia     | Auth 19 (busca pelo CNPJ), Settings 02 (Dados da Empresa), spec de frontend do cadastro (**mesmo PR**, ver §8) |
| Referência   | [acordo do `settings`](../../../docs/settings/ACORDO.md) decisões 10, 14, 17, 30, 36, 40 e 41; Figma "08 · Dados da Empresa" (`1433:4203`) e "Cadastro de Restaurante (Light) · v2" (`1473:1190`, `1473:1409`) |


> **Revisão 1 (2026-12-01) — implementação:** (1) Fora da lista: `database/repository.py` ganhou também `get_company` (leitura por id, usada pelo `get_company` do contrato), além do `get_company_for_update` previsto; `tests/test_architecture.py` ganhou `AUTH_COMPANY_API` (a lista exata do `public.py`); `rules/backend-architecture.md` §4 descreve o contrato novo. (2) O teste antigo do cadastro que conferia `corporate_name is None` (Spec 04) passou a conferir a razão social enviada. (3) A migração copia a lista de UFs e a expressão de endereço completo como texto (não importa código da aplicação, skill `migration` §2). (4) **Não verificado:** o `alembic downgrade -1` (caso 29 e a parte do downgrade no critério de aceite) foi recusado pelo classificador de permissões da sessão na nuvem, mesmo no banco local; o `upgrade` com o preenchimento (caso 28) e o `alembic check` foram conferidos no banco local. (5) Revisão no formato da skill `code-review` §3: aprovado, sem achados (ver o CHANGELOG do `auth`).

> **Revisão 2 (2026-12-02):** Pedido da [Settings 02](../../settings/completed/SPEC-02-COMPANY-SETTINGS.md) §8: o `public.py` também exporta o `CompanyAddressIn`, para o formulário de Dados da Empresa validar o endereço com as mesmas regras do cadastro.

> **Revisão 3 (2026-12-02):** Sobe-e-desce validado pela coordenadora em 2026-12-02 no banco local (`ristoapp_dev`, Postgres 16 do sistema, nunca o Neon), sobre `origin/feat/settings` em `e3d1eb5`: `upgrade` até o head, `alembic check` limpo, `downgrade -1` passo a passo pelas cinco migrações da série (com a recusa do caso 29 da Auth 18 sem alterar nada) e `upgrade head` de novo. Fecha o "não verificado" do `downgrade` registrado na implementação.

---

## 1. Objetivo

Inverter a obrigatoriedade dos nomes da empresa, com a razão social obrigatória e o nome fantasia opcional, e acrescentar o telefone comercial e o endereço. O cadastro público passa a receber a razão social, o nome fantasia opcional e, quando vier da busca pelo CNPJ, o endereço. O `public.py` do `auth` ganha a leitura e a alteração da empresa, que a tela Dados da Empresa (Settings 02) vai usar.

## 2. Escopo

**Dentro do escopo**
- `companies`: `corporate_name` obrigatório, `trade_name` opcional, `phone` e sete colunas de endereço; migração com preenchimento.
- Tipos de validação novos no `core/validators`: razão social, CEP e UF.
- `POST /api/v1/auth/register`: corpo com `corporate_name`, `trade_name` opcional e `address` opcional.
- Nome exibido da empresa: nome fantasia ou, sem ele, a razão social (decisão 17), no `AuthCompany` e no DTO público.
- `public.py`: `get_company` e `update_company`, sem `commit`, com o "antes" e o "depois" para o histórico.
- `scripts/seed.py` e as fábricas de teste que criam empresas.

**Fora do escopo**
- Rota HTTP de leitura e edição da empresa, histórico e motivo: Settings 02 (decisões 29, 35 e 37).
- Busca pelo CNPJ (BrasilAPI): Auth 19 (decisões 31 e 42).
- Telas: cadastro (spec de frontend do `auth`) e Dados da Empresa (Settings 05).
- Fuso horário (decisão 36). Alteração do CNPJ pela interface (decisão 10).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/core/validators/address.py` | criar | `normalize_zip_code`, `is_valid_zip_code`, `BRAZIL_STATES` |
| `backend/src/core/validators/types.py` | alterar | `CorporateName`, `ZipCode`, `StateCode` |
| `backend/src/core/validators/__init__.py` | alterar | Exportar os tipos novos |
| `backend/src/core/README.md` | alterar | Linha `validators/`: acrescentar CEP e UF |
| `backend/src/modules/auth/database/model.py` | alterar | `Company`: colunas e constraints do §6.2; propriedade `display_name` |
| `backend/alembic/versions/<rev>_auth_add_company_profile.py` | criar | §6.3 |
| `backend/src/modules/auth/schema.py` | alterar | `CompanyAddressIn`; `RegisterRequest` com `corporate_name`, `trade_name` opcional e `address` |
| `backend/src/modules/auth/service.py` | alterar | `register` grava os campos novos; `start_session` monta o `AuthCompany` com o `display_name` |
| `backend/src/modules/auth/company.py` | criar | `CompanyInfo`, `CompanyAddress`, `CompanyChanges`, `CompanyUpdate`, `get_company`, `update_company` |
| `backend/src/modules/auth/database/repository.py` | alterar | `get_company_for_update` |
| `backend/src/modules/auth/public.py` | alterar | Exportar o contrato da empresa |
| `backend/src/modules/auth/README.md` | alterar | Linha de `company.py` |
| `backend/scripts/seed.py` | alterar | `--company` vira a razão social e também o nome fantasia |
| `backend/tests/core/validators/test_address.py` | criar | Casos 1–6 |
| `backend/tests/core/validators/test_types.py` | alterar | Casos 7–9 |
| `backend/tests/modules/auth/test_models.py` | alterar | `make_company` com `corporate_name`; casos 10–14 |
| `backend/tests/modules/auth/test_register.py` | alterar | Corpo com `corporate_name`; casos 15–21 |
| `backend/tests/modules/auth/test_company_contract.py` | criar | Casos 22–27 |
| `backend/src/modules/team/schema.py` | alterar | Importa `blank_to_none` do `core` no lugar do `_blank_to_none` local (D5) |
| `backend/tests/modules/team/conftest.py` | alterar | `create_company` grava `corporate_name` (usado por `inventory`, `recipes`, `production`, `sales` e `operational`) |
| `backend/tests/modules/auth/{test_dependencies,test_auth_operational_contract,test_members_contract,test_login,test_refresh,test_logout,test_change_password}.py` | alterar | `Company(...)` com `corporate_name` |
| `backend/tests/scripts/test_seed.py` | alterar | Confere `corporate_name` e `trade_name` |

## 4. Contrato da API

### 4.1. `POST /api/v1/auth/register` (corpo)

```json
{
  "name": "Carlos André Silveira",
  "email": "carlos@exemplo.com.br",
  "phone": "(11) 98765-4321",
  "password": "********",
  "corporate_name": "La Piazza Restaurante Ltda.",
  "trade_name": "La Piazza",
  "cnpj": "12.345.678/0001-90",
  "address": {
    "zip_code": "63500-000",
    "street": "Rua Floriano Peixoto",
    "number": "120",
    "complement": null,
    "district": "Centro",
    "city": "Iguatu",
    "state": "CE"
  },
  "accept_terms": true
}
```

- `corporate_name`: obrigatório.
- `trade_name`: opcional. `null`, ausente, vazio ou só espaços vira `null`.
- `address`: opcional, enviado quando a busca pelo CNPJ encontrar o endereço (decisão 41). Se vier, segue o §5.
- Resposta, status e erros (`EMAIL_ALREADY_REGISTERED`, `CNPJ_ALREADY_REGISTERED`, `422`) iguais aos atuais.
- **`AuthResponse.company.trade_name` passa a ser o nome exibido:** o nome fantasia ou, sem ele, a razão social (decisão D3). Nunca vem vazio.

### 4.2. Mensagens de validação (texto de tela)

| Campo | Regra | Mensagem |
|-------|-------|----------|
| `corporate_name` | 2 a 200 caracteres, sem espaço nas pontas | Mensagem padrão do Pydantic (o handler não traduz limites de tamanho; o frontend valida antes, como já faz com o `TradeName`) |
| `trade_name` | Vazio vira `null`; se vier, 2 a 150 | Idem: padrão do Pydantic |
| `address.zip_code` | 8 dígitos, com ou sem hífen | "CEP inválido." |
| `address.state` | Uma das 27 UFs | "UF inválida." |
| `address.street`, `district`, `city` | Obrigatórios, até 150, 100 e 100 | Padrão do Pydantic |
| `address.number` | Obrigatório, até 20 (aceita "S/N") | Padrão do Pydantic |
| `address.complement` | Opcional, até 100 | Padrão do Pydantic |

O campo do erro aninhado sai com ponto (`address.zip_code`), pelo `_validation_detail` do `core/errors.py`.

## 5. Schemas

```python
class CompanyAddressIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    zip_code: ZipCode
    street: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
    number: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]
    complement: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = None
    district: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    city: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    state: StateCode

    _blank_complement = field_validator("complement", mode="before")(_blank_to_none)


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PersonName
    email: NormalizedEmail
    phone: BRPhone
    password: Password
    corporate_name: CorporateName
    trade_name: TradeName | None = None
    cnpj: CNPJ
    address: CompanyAddressIn | None = None
    accept_terms: Literal[True]

    _blank_trade_name = field_validator("trade_name", mode="before")(_blank_to_none)
```

`_blank_to_none` é o mesmo helper do `team/schema.py`. Ele vai para o `core/validators/types.py` (função `blank_to_none`), e o `team` passa a importá-lo de lá. Não se duplica.

Tipos novos (`core/validators/types.py`):

```python
CorporateName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=200)]
ZipCode = Annotated[str, AfterValidator(_zip_code)]  # "63500-000" -> "63500000"
StateCode = Annotated[str, AfterValidator(_state)]   # "ce" -> "CE"
```

## 6. Especificação técnica

### 6.1. `core/validators/address.py`

```python
# Brazilian address parts: zip code (CEP) with 8 digits and the 27 state codes (UF).
import re

_DIGITS = re.compile(r"\D")

BRAZIL_STATES = frozenset({
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA",
    "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
})


def normalize_zip_code(value: str) -> str:
    return _DIGITS.sub("", value)


def is_valid_zip_code(value: str) -> bool:
    """Expects normalized digits. Format check only, not the postal service list."""
    return len(value) == 8 and value != "00000000"
```

Em `types.py`: `_zip_code` levanta `ValueError("CEP inválido.")`; `_state` faz `strip().upper()` e levanta `ValueError("UF inválida.")` fora de `BRAZIL_STATES`.

### 6.2. Model `Company`

```python
class Company(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "companies"
    __table_args__ = (
        CheckConstraint("document ~ '^[0-9A-Z]{12}[0-9]{2}$'", name="document_format"),
        # Same format as users.phone: national digits, area code + number (decision 40)
        CheckConstraint("phone ~ '^[0-9]{10,11}$'", name="phone_digits"),
        CheckConstraint("address_zip_code ~ '^[0-9]{8}$'", name="address_zip_code_digits"),
        CheckConstraint(f"address_state IN ({STATE_VALUES})", name="address_state_valid"),
        # The address is all or nothing; only the complement is optional
        CheckConstraint(_ADDRESS_COMPLETE, name="address_complete"),
    )

    corporate_name: Mapped[str] = mapped_column(String(200), nullable=False)
    trade_name: Mapped[str | None] = mapped_column(String(150))
    document: Mapped[str | None] = mapped_column(String(20), unique=True)
    phone: Mapped[str | None] = mapped_column(String(20))
    address_zip_code: Mapped[str | None] = mapped_column(String(8))
    address_street: Mapped[str | None] = mapped_column(String(150))
    address_number: Mapped[str | None] = mapped_column(String(20))
    address_complement: Mapped[str | None] = mapped_column(String(100))
    address_district: Mapped[str | None] = mapped_column(String(100))
    address_city: Mapped[str | None] = mapped_column(String(100))
    address_state: Mapped[str | None] = mapped_column(String(2))
    is_active: ...  # unchanged

    @property
    def display_name(self) -> str:
        """Trade name, or the corporate name when there is none (decision 17)."""
        return self.trade_name or self.corporate_name
```

- `_ADDRESS_COMPLETE`: as seis colunas obrigatórias do endereço são todas nulas ou todas preenchidas. `STATE_VALUES` é montado a partir de `BRAZIL_STATES`, no mesmo estilo do `ROLE_VALUES`.
- O CNPJ (`document`) não muda (decisão 10).

### 6.3. Migração `auth: add company profile`

Gerada com `--autogenerate` e ajustada à mão (skill `migration`). Ordem do `upgrade`:

1. Adicionar `phone` e as sete colunas de endereço, todas anuláveis.
2. Preencher a razão social das empresas sem ela: `UPDATE companies SET corporate_name = trade_name WHERE corporate_name IS NULL` (decisão 30).
3. `corporate_name` → `NOT NULL`; `trade_name` → anulável.
4. Criar as quatro constraints novas, com nome curto (`phone_digits`, `address_zip_code_digits`, `address_state_valid`, `address_complete`). A `NAMING_CONVENTION` acrescenta `ck_companies_`, como na migração `04a352bde6ae`.

`downgrade`:

1. Antes de qualquer mudança, parar com `RAISE EXCEPTION` se houver empresa sem `trade_name`, com a mensagem "companies without trade_name; fill it before downgrading". Não inventa dado nem apaga.
2. Remover as constraints (`op.f("ck_companies_...")`) e as colunas novas.
3. `trade_name` → `NOT NULL`; `corporate_name` → anulável.

O agente roda `upgrade` e `downgrade` só no banco local, e o `downgrade` só com confirmação do usuário (`AGENT.md` §6.2). Em produção, a migração roda no deploy do Render.

### 6.4. Cadastro (`service.register`)

```python
company = await repository.add_company(
    session,
    Company(
        corporate_name=data.corporate_name,
        trade_name=data.trade_name,
        document=data.cnpj,
        **_address_columns(data.address),
    ),
)
```

`_address_columns(None)` devolve `{}`. Com endereço, devolve as sete colunas `address_*`. O `AuthCompany` é montado num lugar só, o `start_session` (usado por cadastro, login, refresh e troca de senha), que passa a receber `trade_name=company.display_name`.

### 6.5. Contrato público (`auth/company.py`)

```python
@dataclass(frozen=True)
class CompanyAddress:
    zip_code: str
    street: str
    number: str
    complement: str | None
    district: str
    city: str
    state: str


@dataclass(frozen=True)
class CompanyInfo:
    id: uuid.UUID
    corporate_name: str
    trade_name: str | None
    display_name: str
    document: str | None
    phone: str | None
    address: CompanyAddress | None


@dataclass(frozen=True)
class CompanyChanges:
    """The whole editable form (decision 37): every field is replaced, None clears it."""
    corporate_name: str
    trade_name: str | None
    phone: str | None
    address: CompanyAddress | None


@dataclass(frozen=True)
class CompanyUpdate:
    before: CompanyInfo
    after: CompanyInfo
    changed_fields: tuple[str, ...]  # e.g. ("trade_name", "address.city"), for the history


async def get_company(session: AsyncSession, company_id: uuid.UUID) -> CompanyInfo | None: ...


async def update_company(
    session: AsyncSession, company_id: uuid.UUID, changes: CompanyChanges
) -> CompanyUpdate | None:
    """Locks the row (SELECT ... FOR UPDATE), applies the changes and flushes. No commit.
    None when the company does not exist or is inactive."""
```

- Os valores chegam já validados pelos tipos do `core` no schema do chamador (Settings 02). A função não valida formato.
- `changed_fields` vazio significa que nada mudou: a função não escreve, e o chamador não grava histórico.
- Sem log com nomes ou endereço; só ids (padrão do `team`).
- O `public.py` exporta `CompanyAddress`, `CompanyChanges`, `CompanyInfo`, `CompanyUpdate`, `get_company` e `update_company`, numa seção "Company profile (Auth 18)".

### 6.6. `scripts/seed.py`

`--company` passa a gravar `corporate_name` e `trade_name` com o mesmo valor. A ajuda do argumento muda para "Company corporate name (also used as trade name)".

## 7. Decisões desta spec

- **D1. Endereço em colunas da `companies`**, não numa tabela própria. Há um endereço por empresa, e a tela edita todos os campos juntos.
- **D2. Endereço tudo ou nada**, por constraint. Meio endereço não serve aos documentos. Só o complemento é opcional.
- **D3. `AuthCompany.trade_name` passa a carregar o nome exibido.** Mantém o contrato do frontend (`session.schema.ts` exige texto não vazio) sem renomear o campo agora. Renomear para `display_name` fica registrado como melhoria futura no `SUMMARY` do `auth`, não nesta série.
- **D4. Edição por substituição completa** (`CompanyChanges`), no mesmo modelo do formulário da página (decisão 37) e do `PATCH` de membro do `team` (os dois campos sempre enviados).
- **D5. `blank_to_none` vai para o `core`**, porque passa a ter dois usuários (`auth` e `team`).
- **D6. Telefone comercial no formato do pessoal**, com dígitos nacionais e o `BRPhone` atual (decisão 40).

## 8. Ajustes em outras specs

- **Spec de frontend do cadastro (nova, mesmo PR):** o corpo de `POST /auth/register` passa a exigir `corporate_name`. O frontend atual envia só `trade_name` e quebraria o cadastro. As duas specs só entram na `develop` juntas.
- **Auth 02 e Auth 04 (concluídas):** nota de revisão. A razão social passa a ser obrigatória e o nome fantasia opcional, e entram o telefone e o endereço.
- **Team 01–03 (concluídas):** nota de revisão. O `blank_to_none` passa a vir do `core`.

## 9. Critérios de aceite

- [ ] `companies` tem `corporate_name NOT NULL`, `trade_name` anulável, `phone` e as sete colunas `address_*`, com as constraints do §6.2.
- [ ] `alembic upgrade head` preenche a razão social das empresas existentes com o nome fantasia (conferido no banco local com uma empresa criada antes), e `alembic check` não acusa diferença.
- [ ] `downgrade -1` volta ao schema anterior quando toda empresa tem nome fantasia, e para com a mensagem do §6.3 quando alguma não tem. Rodado só no banco local, com confirmação do usuário.
- [ ] O cadastro grava a razão social, o nome fantasia opcional e o endereço opcional. A resposta traz `company.trade_name` igual ao nome exibido.
- [ ] `get_company` e `update_company` no `public.py`, sem `commit`, filtrando pela empresa recebida.
- [ ] O seed cria a empresa com razão social e nome fantasia.
- [ ] Suíte completa do backend passando (`TEST_DB=local uv run pytest`).

## 10. Casos de teste

**`tests/core/validators/test_address.py`**
1. `normalize_zip_code("63500-000") == "63500000"`.
2. `is_valid_zip_code("63500000")` é verdadeiro.
3. `is_valid_zip_code("6350000")` (7 dígitos) e `"00000000"` são falsos.
4. `"SP"` e `"CE"` estão em `BRAZIL_STATES`; `"XX"` não.
5. `BRAZIL_STATES` tem 27 itens.
6. `normalize_zip_code("63.500-000") == "63500000"`.

**`tests/core/validators/test_types.py`**
7. `ZipCode` com `"63500-000"` → `"63500000"`; com `"123"` → "CEP inválido.".
8. `StateCode` com `" ce "` → `"CE"`; com `"XX"` → "UF inválida.".
9. `CorporateName` remove espaços nas pontas e recusa 1 caractere e 201 caracteres.

**`tests/modules/auth/test_models.py`**
10. Empresa sem `corporate_name` viola `NOT NULL`.
11. Empresa sem `trade_name` é aceita.
12. `display_name` devolve o nome fantasia quando há e a razão social quando não há.
13. Endereço pela metade (só a cidade) viola `ck_companies_address_complete`; endereço completo sem complemento é aceito.
14. `phone` com 9 dígitos, CEP com 7 dígitos e UF `"XX"` violam as constraints do §6.2.

**`tests/modules/auth/test_register.py`**
15. Cadastro com razão social, nome fantasia e sem endereço: `201`. Grava os dois nomes, e `company.trade_name` da resposta é o nome fantasia.
16. Cadastro sem nome fantasia (ausente, `null`, `""` e `"   "`): grava `trade_name` nulo, e `company.trade_name` da resposta é a razão social.
17. Cadastro sem `corporate_name`: `422` com o campo `corporate_name`.
18. Cadastro com endereço completo: grava as sete colunas, com o CEP só em dígitos e a UF em maiúscula.
19. Endereço com CEP inválido ou UF inválida: `422`, com o campo `address.zip_code` ou `address.state` e a mensagem do §4.2.
20. Endereço sem `city`: `422`, e nada é gravado (nem usuário nem empresa).
21. Campo desconhecido dentro de `address`: `422` (`extra="forbid"`).

**`tests/modules/auth/test_company_contract.py`**
22. `get_company` devolve o `CompanyInfo` com o endereço montado; empresa de outro id devolve `None`.
23. `update_company` troca todos os campos, faz `flush` sem `commit` (o rollback do teste desfaz) e devolve `before` e `after`.
24. `changed_fields` lista só o que mudou (ex.: `("trade_name",)`); sem mudança devolve `()` e não escreve (o `updated_at` não muda).
25. `update_company` com `trade_name=None` limpa o nome fantasia, e o `display_name` passa a ser a razão social.
26. `update_company` com `address=None` limpa as sete colunas.
27. Empresa inativa: `get_company` devolve o `CompanyInfo` (leitura), e `update_company` devolve `None`.

**Migração (manual, banco local)**
28. Empresa com `trade_name="Trattoria"` e `corporate_name` nulo antes do `upgrade` → `corporate_name="Trattoria"` depois.
29. Empresa sem `trade_name` gravada depois do `upgrade` → `downgrade -1` para com a mensagem do §6.3 e não muda nada.
