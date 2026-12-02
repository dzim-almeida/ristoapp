# Settings 02 — Dados da Empresa: leitura, edição e histórico (admin)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Backend (FastAPI) |
| Dependências | Auth 18 (`get_company`, `update_company`, tipos `CorporateName`, `ZipCode`, `StateCode`, `blank_to_none`), Settings 01 (módulo `settings`) |
| Bloqueia     | Tela Dados da Empresa (Settings 05) |
| Referência   | [acordo](../../../docs/settings/ACORDO.md) decisões 10, 14, 17, 29, 35, 36, 37 e 40; Figma "08 · Dados da Empresa" (`1433:4203`) |

> **Aprovação (2026-12-01):** escrita e aprovada na série com as recomendações do agente (instrução do usuário: parar só em decisão importante).

> **Revisão 1 (2026-12-02) — implementação:** (1) **Empresa inativa no `GET` (caso 15):** o `auth.get_company` lê empresa inativa de propósito (Auth 18, caso 27), e o `CompanyInfo` não traz `is_active`. Para não mudar o contrato do `auth`, o `get_company_view` confere antes com o `get_active_member_by_user` (já no `auth.public`, Auth 17): sem membro apto, `404 COMPANY_NOT_FOUND`. Um admin desativado com token ainda válido também recebe `404` no `GET`. O `PATCH` já recusa empresa inativa pelo `update_company` (Auth 18). (2) O `auth.public` exporta o `CompanyAddressIn` (§8), e o `tests/test_architecture.py` o inclui no `AUTH_COMPANY_API`. (3) `CompanyChangeOut` é o mesmo schema do item do histórico de parâmetros (`ParameterHistoryItemOut`, com `FieldChangeOut`). (4) `changed_at` vem do relógio da aplicação (mesmo motivo da Settings 01, Revisão 1). (5) **Não verificado — bloqueado pelo classificador:** o `alembic downgrade -1` da migração `85a0a8e2482a`; `upgrade head` e `alembic check` conferidos no banco local.

> **Revisão 2 (2026-12-02):** Sobe-e-desce validado pela coordenadora em 2026-12-02 no banco local (`ristoapp_dev`, Postgres 16 do sistema, nunca o Neon), sobre `origin/feat/settings` em `e3d1eb5`: `upgrade` até o head, `alembic check` limpo, `downgrade -1` passo a passo pelas cinco migrações da série (com a recusa do caso 29 da Auth 18 sem alterar nada) e `upgrade head` de novo. Fecha o "não verificado" do `downgrade` registrado na implementação.

---

## 1. Objetivo

Dar ao admin a leitura e a edição dos dados cadastrais do restaurante pelo formulário da página (decisão 37): razão social, nome fantasia, telefone comercial e endereço. O CNPJ é só leitura (decisão 10). Cada alteração fica num histórico com quem, quando, antes e depois e o motivo opcional (decisões 29 e 35).

## 2. Escopo

**Dentro do escopo**
- `GET` e `PATCH /api/v1/settings/company` e `GET /api/v1/settings/company/history`.
- Tabela `settings_company_changes` (histórico).

**Fora do escopo**
- Tela (Settings 05). Busca pelo CNPJ na edição: só no cadastro (Auth 19).
- Fuso horário (decisão 36). Alteração do CNPJ (decisão 10).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/settings/database/model.py` | alterar | `CompanyChange` |
| `backend/src/modules/settings/database/repository.py` | alterar | `add_company_change`, `list_company_changes` |
| `backend/alembic/versions/<rev>_settings_create_company_changes.py` | criar | Tabela do §6.1 |
| `backend/src/modules/settings/schema.py` | alterar | `CompanyOut`, `CompanyAddressOut`, `UpdateCompanyRequest`, `CompanyChangeOut` |
| `backend/src/modules/settings/company.py` | criar | `get_company_view`, `update_company`, `list_company_history` |
| `backend/src/modules/settings/errors.py` | alterar | `company_not_found` |
| `backend/src/modules/settings/router.py` | alterar | Rotas do §4; `/company/history` declarada antes de qualquer rota com parâmetro |
| `backend/src/modules/settings/README.md` | alterar | Linha de `company.py` |
| `backend/tests/modules/settings/test_company.py` | criar | Casos 1–16 |

## 4. Contrato da API

Todas com `AdminContext`. Estoquista e cozinheiro recebem `403 FORBIDDEN_ROLE` (RN-CFG-29).

### 4.1. `GET /api/v1/settings/company`

```json
{
  "success": true,
  "data": {
    "corporate_name": "La Piazza Restaurante Ltda.",
    "trade_name": "La Piazza",
    "display_name": "La Piazza",
    "cnpj": "12345678000190",
    "phone": "8835812525",
    "address": {
      "zip_code": "63500000",
      "street": "Rua Floriano Peixoto",
      "number": "120",
      "complement": null,
      "district": "Centro",
      "city": "Iguatu",
      "state": "CE"
    }
  }
}
```

`cnpj` e `phone` saem sem máscara; a tela formata com os utilitários de `shared/utils`. `address` é `null` quando não cadastrado.

### 4.2. `PATCH /api/v1/settings/company`

Formulário inteiro, com todas as chaves obrigatórias (decisão 37):

```json
{
  "corporate_name": "La Piazza Restaurante Ltda.",
  "trade_name": "La Piazza",
  "phone": "(88) 3581-2525",
  "address": { "zip_code": "63500-000", "street": "Rua Floriano Peixoto", "number": "120",
               "complement": "", "district": "Centro", "city": "Iguatu", "state": "CE" },
  "reason": "Mudança de endereço"
}
```

- `trade_name`, `phone`, `address.complement` e `reason`: vazio vira `null`.
- `address`: `null` apaga o endereço. Se vier, segue o `CompanyAddressIn` da Auth 18.
- `phone`: `BRPhone | None` (formato atual, decisão 40).
- `reason`: até 300 caracteres.
- `cnpj` no corpo → `422` (`extra="forbid"`, decisão 10).
- Resposta `200`: o corpo do §4.1, já alterado. Sem mudança, nada é gravado (nem histórico).

**Erros:** `422` nos campos (mensagens da Auth 18 §4.2); `404 COMPANY_NOT_FOUND` se a empresa estiver inativa (defesa: o token do admin ainda vale até 15 min).

### 4.3. `GET /api/v1/settings/company/history?page=1&page_size=20`

`PaginatedResponse`, do mais recente para o mais antigo:

```json
{
  "id": "…",
  "changed_at": "2026-12-01T14:12:00Z",
  "changed_by_name": "Carlos André",
  "reason": "Mudança de endereço",
  "changes": [
    { "field": "address.city", "previous": "Iguatu", "new": "Juazeiro do Norte" }
  ]
}
```

`previous` ou `new` é `null` quando o campo estava ou ficou vazio. É o mesmo formato do histórico de parâmetros (Settings 01 §4.3), para a tela reaproveitar o componente.

## 5. Schemas

```python
class CompanyAddressOut(BaseModel):
    zip_code: str
    street: str
    number: str
    complement: str | None
    district: str
    city: str
    state: str


class CompanyOut(BaseModel):
    corporate_name: str
    trade_name: str | None
    display_name: str
    cnpj: str | None
    phone: str | None
    address: CompanyAddressOut | None


class UpdateCompanyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    corporate_name: CorporateName
    trade_name: TradeName | None
    phone: BRPhone | None
    address: CompanyAddressIn | None  # imported from auth.public (Auth 18)
    reason: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] | None = None

    _blank = field_validator("trade_name", "phone", "reason", mode="before")(blank_to_none)


class CompanyChangeOut(BaseModel):  # one row of the history
    id: uuid.UUID
    changed_at: datetime
    changed_by_name: str
    reason: str | None
    changes: list[FieldChangeOut]  # FieldChangeOut: field, previous: str | None, new: str | None
```

- O `CompanyAddressIn` é exportado pelo `auth.public` (acréscimo na lista do `public.py` da Auth 18, como arquivo de apoio). O `settings` não redefine as regras do endereço.
- `FieldChangeOut` substitui o `ParameterChangeOut` da Settings 01, com `previous` e `new` anuláveis, e passa a ser usado pelos dois históricos (arquivo de apoio do próprio módulo).

## 6. Especificação técnica

### 6.1. Tabela `settings_company_changes`

```python
class CompanyChange(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """One saved edit of the company data (decision 35). Never updated."""

    __tablename__ = "settings_company_changes"
    __table_args__ = (Index("ix_settings_company_changes_company_changed", "company_id", "changed_at"),)

    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    changed_by_name: Mapped[str] = mapped_column(String(150), nullable=False)  # Settings 01 D3
    reason: Mapped[str | None] = mapped_column(String(300))
    changes: Mapped[list[dict[str, str | None]]] = mapped_column(JSONB, nullable=False)
```

`changes` guarda a lista `[{field, previous, new}]` já pronta para a tela.

### 6.2. `company.py`

- `get_company_view(session, ctx)`: `auth.get_company(session, ctx.company_id)`. `None` → `company_not_found()`.
- `update_company(session, ctx, data)`:
  1. Monta o `CompanyChanges` (Auth 18) a partir do pedido.
  2. `result = await auth.update_company(session, ctx.company_id, changes)`. `None` → `company_not_found()`.
  3. Se `result.changed_fields` estiver vazio, devolve o atual sem histórico.
  4. Senão, grava o `CompanyChange` com os pares antes e depois de cada campo alterado (lidos de `result.before` e `result.after`), `created_by = ctx.user_id`, `changed_by_name = ctx.name` e `reason`.
  5. Um único `commit` (o `auth.update_company` não faz `commit`). Log `company_updated` com `company_id`, `user_id` e os nomes dos campos, sem os valores.
- `list_company_history(session, ctx, query)`: pagina por `changed_at` decrescente, filtrando pela empresa do contexto.

Valores do histórico: os textos como gravados (CEP e telefone em dígitos). A tela formata.

## 7. Decisões desta spec

- **D1. Histórico com os pares já calculados (JSONB)**, e não versões completas como nos parâmetros. Só os parâmetros precisam de "vigente em uma data" (decisão 27); da empresa basta o registro do que mudou.
- **D2. Uma transação para os dados e o histórico.** Nunca existe alteração sem registro, nem registro sem alteração.
- **D3. CNPJ fora do corpo.** O tipo do pedido não tem o campo, e o `extra="forbid"` recusa a tentativa (decisão 10).

## 8. Ajustes em outras specs

- **Auth 18:** o `public.py` também exporta o `CompanyAddressIn` (nota de revisão ao implementar).
- **Settings 01:** o histórico de parâmetros usa o `FieldChangeOut` com valores anuláveis. Nos parâmetros eles nunca são nulos, então o contrato não muda.

## 9. Critérios de aceite

- [ ] As três rotas conforme o §4, só para o admin.
- [ ] A edição e o histórico são gravados na mesma transação. Sem mudança, nada é gravado.
- [ ] Nada de outra empresa é lido ou alterado.
- [ ] `alembic upgrade head`, `downgrade -1` (com confirmação do usuário) e `alembic check` no banco local.
- [ ] Suíte completa do backend passando (`TEST_DB=local uv run pytest`).

## 10. Casos de teste

**`tests/modules/settings/test_company.py`**
1. `GET` como admin: `200` com todos os campos e o `display_name`.
2. `GET` de empresa sem endereço: `address` `null`.
3. Estoquista e cozinheiro: `403 FORBIDDEN_ROLE` nas três rotas.
4. `PATCH` muda a cidade: `200` com o valor novo; o histórico ganha uma linha com `address.city` (antes e depois), o nome de quem salvou e o motivo.
5. `PATCH` sem mudança: `200`, sem linha no histórico.
6. `PATCH` com `trade_name` vazio: grava `null`, e o `display_name` passa a ser a razão social; o histórico registra o nome fantasia saindo (`new: null`).
7. `PATCH` com `address: null`: apaga o endereço e registra cada campo removido.
8. `PATCH` com endereço pela metade (sem `city`): `422` no campo `address.city`, sem gravar nada.
9. `PATCH` com CEP ou UF inválidos: `422` com "CEP inválido." ou "UF inválida.".
10. `PATCH` com `cnpj` no corpo: `422`, sem alterar nada.
11. `PATCH` sem a chave `phone` ou sem `address`: `422` (formulário inteiro).
12. `reason` vazio vira `null`; com 301 caracteres dá `422`.
13. Isolamento: o admin da empresa A altera só a A; o histórico da B continua vazio.
14. Histórico paginado e ordenado do mais recente para o mais antigo.
15. Empresa inativa com token ainda válido: `404 COMPANY_NOT_FOUND` no `GET` e no `PATCH`.
16. O log `company_updated` traz ids e nomes de campos, sem valores.
