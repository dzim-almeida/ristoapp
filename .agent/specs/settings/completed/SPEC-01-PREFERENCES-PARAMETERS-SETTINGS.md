# Settings 01 — Módulo `settings`: preferência de tema e parâmetros operacionais por empresa

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Backend (FastAPI) |
| Dependências | Auth 08 (`CurrentContext`, `AdminContext`, `TenantMixin`, `AuditMixin`) |
| Bloqueia     | Settings 02, Settings 03, Tech-spec 17, Inventory 27, telas de Aparência e Parâmetros |
| Referência   | [acordo](../../../docs/settings/ACORDO.md) decisões 13, 25 a 29, 35, 37 e 39; Figma "05 · Aparência" (`1433:3203`), "09 · Parâmetros Operacionais" (`1433:4464`) e o diálogo "params-auditoria" (`1292:14720`) |

> **Aprovação (2026-12-01):** escrita e aprovada na série com as recomendações do agente (instrução do usuário: parar só em decisão importante).

> **Revisão 1 (2026-12-02) — implementação:** (1) `OperationalParameters` foi para o `constants.py`, junto do `DEFAULT_PARAMETERS`, e o `public.py` o reexporta: definido no `public.py`, criaria um ciclo `constants → public → service → constants`. (2) `effective_from` e a leitura da versão vigente usam o relógio da aplicação (`datetime.now(UTC)`), não o `now()` do Postgres, que fica fixo dentro da transação (duas versões na mesma transação colidiriam na `UniqueConstraint`). (3) A colisão no mesmo instante (§6.5) não tem handler padrão de `IntegrityError`: o service a converte em `409 CONFLICT` (`ConflictError`), dentro de um `begin_nested`. (4) Fora da lista: `tests/modules/settings/conftest.py` com fixtures de empresa e admin; `__init__.py` do pacote e de `database/`. (5) Os testes foram escritos antes do código, mas o red não foi rodado nesta spec; três mutações conferiram os comportamentos centrais, e o caso 21 ganhou a conferência da última linha da página 1 (versão anterior em outra página). (6) **Não verificado — bloqueado pelo classificador:** o `alembic downgrade -1` da migração `a3bb2e7353d9`; `upgrade head` e `alembic check` conferidos no banco local.

> **Revisão 2 (2026-12-02):** [Tech-spec 17](../../tech-spec/completed/SPEC-17-SETTINGS-PARAMETERS-TECH-SPEC.md) removeu as constantes do `recipes`: o caso 27 passa a comparar o `DEFAULT_PARAMETERS` com os valores fixos (28, 35, 20, 40 e 2,80) e com as constantes que ainda existem no `inventory`.

> **Revisão 3 (2026-12-02):** Sobe-e-desce validado pela coordenadora em 2026-12-02 no banco local (`ristoapp_dev`, Postgres 16 do sistema, nunca o Neon), sobre `origin/feat/settings` em `e3d1eb5`: `upgrade` até o head, `alembic check` limpo, `downgrade -1` passo a passo pelas cinco migrações da série (com a recusa do caso 29 da Auth 18 sem alterar nada) e `upgrade head` de novo. Fecha o "não verificado" do `downgrade` registrado na implementação.

> **Revisão 4 (2026-12-02):** [Inventory 27](../../inventory/completed/SPEC-27-SETTINGS-THRESHOLDS-INVENTORY.md) removeu as constantes do `inventory`: o caso 27 compara o `DEFAULT_PARAMETERS` só com os valores fixos (50% e 24 h).

---

## 1. Objetivo

Criar o módulo `settings` no backend com duas responsabilidades:

1. **Preferência de tema** de cada usuário (light, dark ou system), gravada na conta (decisão 25).
2. **Parâmetros operacionais por empresa**, versionados com data de início (decisão 27):
   - faixas de saúde do CMV e da margem;
   - markup padrão das fichas novas;
   - percentual do estoque crítico;
   - prazo de "vence em breve".

   Enquanto o admin não confirmar os parâmetros pela primeira vez, valem os valores de hoje (decisão 26). As versões formam o histórico de auditoria (decisão 35), e o `public.py` entrega os parâmetros vigentes para o `recipes` e o `inventory`.

## 2. Escopo

**Dentro do escopo**
- Pasta `backend/src/modules/settings/` com `public.py`, `router.py`, `schema.py`, `service.py`, `errors.py`, `constants.py`, `database/{model,repository}.py` e `README.md`.
- Tabelas `settings_user_preferences` e `settings_parameter_versions`; migração.
- Rotas de preferências (todos) e de parâmetros e histórico (admin).
- `get_parameters` e `get_parameters_at` no `public.py`.
- Registro no `main.py` (router e `NO_STORE_PREFIXES`), no `alembic/env.py` e no `core/logging.py` (`logs/settings.log`).

**Fora do escopo**
- Uso dos parâmetros pelo `recipes` e pelo `inventory`: Tech-spec 17 e Inventory 27. Até lá, eles seguem com as constantes, e os valores padrão desta spec são **iguais** a elas.
- Dados da Empresa: Settings 02. Notificações: Settings 03.
- Aplicar o tema escuro nas telas (decisão 25).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/settings/README.md` | criar | Contrato da pasta (`tools/README.md`) |
| `backend/src/modules/settings/constants.py` | criar | `DEFAULT_PARAMETERS`, limites e enum `Theme` |
| `backend/src/modules/settings/database/model.py` | criar | `UserPreference`, `ParameterVersion` |
| `backend/src/modules/settings/database/repository.py` | criar | Leituras e inserções do §6 |
| `backend/src/modules/settings/schema.py` | criar | §5 |
| `backend/src/modules/settings/service.py` | criar | Casos de uso do §6 |
| `backend/src/modules/settings/errors.py` | criar | `invalid_parameter_ranges` |
| `backend/src/modules/settings/router.py` | criar | Rotas do §4 (`/api/v1/settings`) |
| `backend/src/modules/settings/public.py` | criar | `OperationalParameters`, `get_parameters`, `get_parameters_at` |
| `backend/src/main.py` | alterar | `include_router(settings_router)`; `"/api/v1/settings"` em `NO_STORE_PREFIXES` |
| `backend/alembic/env.py` | alterar | `import src.modules.settings.database.model` |
| `backend/alembic/versions/<rev>_settings_create_preferences_and_parameters.py` | criar | Tabelas do §6.1 |
| `backend/src/core/logging.py` | alterar | Handler `settings_file` e logger `src.modules.settings` |
| `backend/tests/test_architecture.py` | sem mudança | Já cobre o módulo novo: `settings` só importa `auth.public` e `core` |
| `backend/tests/modules/settings/conftest.py` | criar | Reutiliza `create_company`, `create_member` e `bearer` do `team` |
| `backend/tests/modules/settings/test_preferences.py` | criar | Casos 1–6 |
| `backend/tests/modules/settings/test_parameters.py` | criar | Casos 7–22 |
| `backend/tests/modules/settings/test_parameters_public.py` | criar | Casos 23–27 |
| `.agent/CODEMAP.md` | alterar | Backend e specs do `settings`; dependência `settings → auth` |

## 4. Contrato da API

Prefixo `/api/v1/settings`. Decimais como texto em ponto fixo (`api-contract` §3).

### 4.1. Preferências (qualquer cargo)

- `GET /settings/preferences` → `200` `{ "theme": "light" }`. Sem registro gravado, devolve o padrão (`light`).
- `PATCH /settings/preferences` com `{ "theme": "dark" }` → `200` com o corpo alterado. Valores aceitos: `light`, `dark` e `system`. Grava mesmo que a tela mostre Dark e System como "em breve" (decisão 25): a escolha fica salva para quando o tema existir.

### 4.2. Parâmetros (admin: `AdminContext`)

`GET /settings/parameters` → `200`:

```json
{
  "success": true,
  "data": {
    "confirmed": false,
    "effective_from": null,
    "cmv_profitable_below": "28.00",
    "cmv_alert_above": "35.00",
    "margin_critical_below": "20.00",
    "margin_target_above": "40.00",
    "default_markup": "2.80",
    "critical_stock_percent": 50,
    "expiring_soon_hours": 24
  }
}
```

- `confirmed: false` e `effective_from: null` enquanto não houver versão gravada. A tela mostra "Confirme os parâmetros do restaurante" (decisão 26).

`PATCH /settings/parameters`, com o formulário inteiro (decisão 37):

```json
{
  "cmv_profitable_below": "28.00",
  "cmv_alert_above": "35.00",
  "margin_critical_below": "20.00",
  "margin_target_above": "40.00",
  "default_markup": "2.80",
  "critical_stock_percent": 50,
  "expiring_soon_hours": 24,
  "reason": "Revisão de dezembro"
}
```

- Cria uma versão nova com `effective_from = now()` e devolve `200` com o corpo do `GET`, já com `confirmed: true`.
- **Sem mudança e já confirmado:** não cria versão e devolve o atual.
- **Ainda não confirmado:** grava a primeira versão mesmo com os valores padrão (é a confirmação).
- `reason`: opcional, até 300 caracteres, e vazio vira `null` (decisão 29).

**Regras** (`422` com o campo; o texto do erro é exibido na tela):

| Campo | Regra | Mensagem |
|-------|-------|----------|
| `cmv_profitable_below`, `cmv_alert_above` | 0,01 a 99,99, duas casas | "Informe um percentual entre 0,01 e 99,99." |
| `margin_critical_below`, `margin_target_above` | 0,01 a 99,99, duas casas | idem |
| `default_markup` | 1,00 a 20,00, duas casas | "Informe um markup entre 1,00 e 20,00." |
| `critical_stock_percent` | Inteiro de 1 a 99 | "Informe um percentual inteiro entre 1 e 99." |
| `expiring_soon_hours` | Inteiro de 1 a 720 | "Informe entre 1 e 720 horas." |
| Faixa de CMV | `cmv_profitable_below` < `cmv_alert_above` | `422 INVALID_PARAMETER_RANGES`, campo `cmv_alert_above`: "O alerta de CMV precisa ser maior que o limite rentável." |
| Faixa de margem | `margin_critical_below` < `margin_target_above` | `422 INVALID_PARAMETER_RANGES`, campo `margin_target_above`: "A meta de margem precisa ser maior que o limite crítico." |

### 4.3. Histórico (admin)

`GET /settings/parameters/history?page=1&page_size=20` → `PaginatedResponse`, da versão mais recente para a mais antiga:

```json
{
  "id": "…",
  "changed_at": "2026-11-26T17:12:00Z",
  "changed_by_name": "Carlos André",
  "reason": null,
  "changes": [
    { "field": "default_markup", "previous": "2.80", "new": "3.00" }
  ]
}
```

- `changes` compara cada versão com a anterior. A primeira versão é comparada com os valores padrão e lista só o que mudou; sem mudança, `changes` vem vazio, o que significa "confirmação".
- `changed_by_name` é o nome de quem salvou **no momento** (D3).

### 4.4. Erros comuns

`401 ACCESS_TOKEN_INVALID` sem login; `403 FORBIDDEN_ROLE` para estoquista e cozinheiro nas rotas de parâmetros e histórico (Auth 08).

## 5. Schemas

```python
class Theme(StrEnum):
    LIGHT = "light"
    DARK = "dark"
    SYSTEM = "system"


class PreferencesOut(BaseModel):
    theme: Theme


class UpdatePreferencesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    theme: Theme


Percent = Annotated[DecimalText, ...]  # 0.01..99.99, 2 places (core DecimalText + bounds)


class ParametersOut(BaseModel):
    confirmed: bool
    effective_from: datetime | None
    cmv_profitable_below: Decimal
    cmv_alert_above: Decimal
    margin_critical_below: Decimal
    margin_target_above: Decimal
    default_markup: Decimal
    critical_stock_percent: int
    expiring_soon_hours: int


class UpdateParametersRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cmv_profitable_below: Percent
    cmv_alert_above: Percent
    margin_critical_below: Percent
    margin_target_above: Percent
    default_markup: Markup  # 1.00..20.00
    critical_stock_percent: Annotated[int, Field(ge=1, le=99)]
    expiring_soon_hours: Annotated[int, Field(ge=1, le=720)]
    reason: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] | None = None

    _blank_reason = field_validator("reason", mode="before")(blank_to_none)


class ParameterChangeOut(BaseModel):
    field: str
    previous: str
    new: str


class ParameterHistoryItemOut(BaseModel):
    id: uuid.UUID
    changed_at: datetime
    changed_by_name: str
    reason: str | None
    changes: list[ParameterChangeOut]
```

- Os decimais usam o `DecimalText` do `core` (entrada como texto, recusa número JSON), como nos módulos de estoque. A serialização sai em ponto fixo com duas casas.
- As mensagens dos limites (§4.2) ficam nos validadores do schema, em PT-BR, porque são texto de tela.

## 6. Especificação técnica

### 6.1. Tabelas

```python
class UserPreference(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Personal preferences. One row per user, created on the first change."""

    __tablename__ = "settings_user_preferences"
    __table_args__ = (CheckConstraint(f"theme IN ({THEME_VALUES})", name="theme_valid"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    theme: Mapped[str] = mapped_column(String(10), nullable=False, server_default="light")


class ParameterVersion(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """A saved set of operational parameters, valid from effective_from (decision 27). Never updated."""

    __tablename__ = "settings_parameter_versions"
    __table_args__ = (
        UniqueConstraint("company_id", "effective_from", name="uq_settings_parameter_versions_company_effective"),
        CheckConstraint("cmv_profitable_below < cmv_alert_above", name="cmv_range"),
        CheckConstraint("margin_critical_below < margin_target_above", name="margin_range"),
        CheckConstraint("cmv_profitable_below > 0 AND cmv_alert_above < 100", name="cmv_bounds"),
        CheckConstraint("margin_critical_below > 0 AND margin_target_above < 100", name="margin_bounds"),
        CheckConstraint("default_markup BETWEEN 1 AND 20", name="markup_bounds"),
        CheckConstraint("critical_stock_percent BETWEEN 1 AND 99", name="critical_bounds"),
        CheckConstraint("expiring_soon_hours BETWEEN 1 AND 720", name="expiring_bounds"),
    )

    effective_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    cmv_profitable_below: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    cmv_alert_above: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    margin_critical_below: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    margin_target_above: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    default_markup: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    critical_stock_percent: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    expiring_soon_hours: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    reason: Mapped[str | None] = mapped_column(String(300))
    created_by_name: Mapped[str] = mapped_column(String(150), nullable=False)  # D3
```

Índice: `(company_id, effective_from DESC)` para "a versão vigente".

### 6.2. Valores padrão (`constants.py`)

```python
# Same values as the constants used today (recipes/constants.py lines 36-40,
# inventory/constants.py CRITICAL_RATIO and EXPIRING_SOON_HOURS): nothing changes on delivery.
DEFAULT_PARAMETERS = OperationalParameters(
    cmv_profitable_below=Decimal("28.00"),
    cmv_alert_above=Decimal("35.00"),
    margin_critical_below=Decimal("20.00"),
    margin_target_above=Decimal("40.00"),
    default_markup=Decimal("2.80"),
    critical_stock_percent=50,
    expiring_soon_hours=24,
    effective_from=None,
)
```

Um teste confere que esses valores são iguais às constantes atuais do `recipes` e do `inventory` (caso 27). Quando a Tech-spec 17 e a Inventory 27 removerem as constantes, o teste passa a conferir só o `DEFAULT_PARAMETERS`.

### 6.3. Casos de uso (`service.py`)

- `get_preferences` e `update_preferences`: leem e gravam pelo `ctx.user_id`. O `update` faz *upsert* (`INSERT ... ON CONFLICT (user_id) DO UPDATE`).
- `get_parameters_view(session, ctx)`: versão vigente da empresa (`effective_from <= now()`, a mais recente) ou os padrões, com `confirmed`.
- `update_parameters(session, ctx, data)`:
  1. Confere as faixas (§4.2) e levanta `invalid_parameter_ranges(field)`.
  2. Lê a versão vigente.
  3. Se já confirmado e nada mudou, devolve o atual sem gravar.
  4. Senão, insere a versão (`effective_from = now()`, `created_by = ctx.user_id`, `created_by_name = ctx.name`, `reason`), faz `commit` e registra o log `parameters_updated` com `company_id`, `user_id` e os nomes dos campos alterados, sem os valores.
- `list_history(session, ctx, query)`: pagina as versões (mais recentes primeiro) e calcula `changes` comparando cada uma com a anterior. Para a primeira da página, busca a versão imediatamente anterior, se existir.

### 6.4. Contrato público (`public.py`)

```python
@dataclass(frozen=True)
class OperationalParameters:
    cmv_profitable_below: Decimal
    cmv_alert_above: Decimal
    margin_critical_below: Decimal
    margin_target_above: Decimal
    default_markup: Decimal
    critical_stock_percent: int
    expiring_soon_hours: int
    effective_from: datetime | None  # None: defaults, not confirmed yet


async def get_parameters(session: AsyncSession, company_id: uuid.UUID) -> OperationalParameters:
    """Parameters in force now (or the defaults). No commit, one query."""


async def get_parameters_at(session: AsyncSession, company_id: uuid.UUID, at: datetime) -> OperationalParameters:
    """Parameters in force at a past moment (decision 27). Before the first version: the defaults."""
```

As duas funções recebem o `company_id` do chamador, que deve vir do `SecurityContext` ou do `TenantContext` (CORE-02). Nunca recebem o valor do cliente.

### 6.5. Concorrência

Dois admins salvando no mesmo instante geram duas versões com `effective_from` diferentes (microssegundos). A vigente é a última, e o histórico mostra as duas. A `UniqueConstraint` só barra o mesmo instante exato, que responde `409 CONFLICT` pelo handler padrão. Sem lock (D4).

## 7. Decisões desta spec

- **D1. Versão imutável** (`INSERT` a cada salvamento, nunca `UPDATE`). É o que permite "parâmetros vigentes em uma data" (decisão 27) e o histórico (decisão 35) sem tabela extra.
- **D2. Sem linha = padrões e "não confirmado".** Nenhuma empresa precisa de migração de dados, e a confirmação é a primeira versão (decisão 26).
- **D3. Nome de quem salvou gravado na versão** (`created_by_name`). O histórico mostra o nome da época e não depende do `auth` para cada linha. O `created_by` continua com o id, para auditoria.
- **D4. Sem lock entre admins.** Salvamentos simultâneos viram versões em sequência, o que é aceitável para uma tela de baixo uso.
- **D5. Markup entre 1,00 e 20,00.** Abaixo de 1, o preço sugerido fica menor que o custo. O teto evita erro de digitação. A ficha técnica continua aceitando o próprio markup (`markup > 0`, Tech-spec 01): o limite vale só para o padrão.
- **D6. Preferência por usuário, não por empresa.** Cada pessoa tem a sua (decisão 25). Sem `company_id`, porque o usuário pertence a uma empresa só (ADR-001).

## 8. Ajustes em outras specs

- **Tech-spec 17 e Inventory 27 (novas, desta série):** passam a ler `get_parameters` no lugar das constantes.
- **`CODEMAP.md`:** linha do `settings` com o backend e as specs, e `settings → auth` na tabela de dependências.

## 9. Critérios de aceite

- [ ] Módulo `settings` criado, com `README.md` e registrado no `main.py`, no `alembic/env.py` e no `core/logging.py`.
- [ ] O teste de arquitetura passa: `settings` importa só o `core` e o `auth.public`.
- [ ] As rotas do §4 respondem conforme o contrato, com `403` para não admin nos parâmetros.
- [ ] O primeiro `PATCH` sem mudança grava a versão de confirmação; os seguintes sem mudança não gravam.
- [ ] `get_parameters_at` devolve a versão vigente na data pedida e os padrões antes da primeira versão.
- [ ] Os padrões são iguais às constantes atuais (caso 27).
- [ ] `alembic upgrade head`, `downgrade -1` (com confirmação do usuário) e `alembic check` no banco local.
- [ ] Suíte completa do backend passando (`TEST_DB=local uv run pytest`).

## 10. Casos de teste

**`test_preferences.py`**
1. `GET` sem registro: `light`.
2. `PATCH` com `dark`: `200`; o `GET` seguinte devolve `dark`.
3. `PATCH` duas vezes: uma linha só por usuário (*upsert*).
4. `PATCH` com `"blue"`: `422` no campo `theme`.
5. A preferência de um usuário não afeta a de outro, nem de outra empresa.
6. Cozinheiro e estoquista também leem e gravam: `200`.

**`test_parameters.py`**
7. `GET` sem versão: valores padrão, `confirmed: false`, `effective_from: null`.
8. `PATCH` sem mudança e não confirmado: cria a primeira versão, e `confirmed` passa a `true`.
9. `PATCH` sem mudança e já confirmado: não cria versão.
10. `PATCH` com o markup mudado: cria versão, e o `GET` devolve o valor novo.
11. Decimais saem como texto com duas casas (`"2.80"`), e entrada como número JSON dá `422`.
12. `cmv_alert_above` menor ou igual a `cmv_profitable_below`: `422 INVALID_PARAMETER_RANGES` no campo `cmv_alert_above`.
13. `margin_target_above` menor ou igual a `margin_critical_below`: `422 INVALID_PARAMETER_RANGES` no campo `margin_target_above`.
14. Limites: percentual `0` e `100`, markup `0.99` e `20.01`, `critical_stock_percent` `0` e `100`, `expiring_soon_hours` `0` e `721` dão `422` com a mensagem do §4.2.
15. `reason` vazio vira `null`; com 301 caracteres dá `422`.
16. Campo desconhecido: `422`.
17. Estoquista e cozinheiro: `403 FORBIDDEN_ROLE` em `GET` e `PATCH` dos parâmetros e no histórico.
18. Isolamento: a versão da empresa A não aparece para a empresa B.
19. Histórico: duas versões; a mais recente vem primeiro, com `changes` só dos campos alterados e o `changed_by_name`.
20. Histórico da primeira versão sem mudança: `changes` vazio (confirmação).
21. Histórico paginado: com 25 versões e `page_size=20`, a segunda página traz 5, e o `changes` da primeira linha da segunda página compara com a versão anterior correta.
22. O log `parameters_updated` traz ids e nomes de campos, sem valores.

**`test_parameters_public.py`**
23. `get_parameters` sem versão: padrões com `effective_from` `None`.
24. `get_parameters` com versões: a mais recente com `effective_from <= now()`.
25. `get_parameters_at`: com versões em 01/11 e 01/12, a data 15/11 devolve a de 01/11, e uma data antes de 01/11 devolve os padrões.
26. `get_parameters` de outra empresa não vê as versões da primeira.
27. `DEFAULT_PARAMETERS` é igual às constantes atuais (`DEFAULT_MARKUP`, `HEALTH_PROFITABLE_BELOW`, `HEALTH_ALERT_ABOVE`, `MARGIN_CRITICAL_BELOW`, `MARGIN_TARGET_ABOVE`, `CRITICAL_RATIO × 100`, `EXPIRING_SOON_HOURS`).
