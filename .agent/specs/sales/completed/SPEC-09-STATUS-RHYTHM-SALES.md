# Sales 09 — Estado das vendas e ritmo de lançamento

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-19) |
| Camada       | Backend (FastAPI) |
| Dependências | Sales 06 |
| Bloqueia     | Sales 10, Inventory 26 |
| Referência   | [Acordo](../../../docs/sales/ACORDO.md) decisões 22, 30 e 31 e itens fora do escopo (§7: aparelho da cozinha); Figma "Ritmo de Lançamento - Diálogo" (`663:558`); [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3.8 |

> **Revisão (2026-12-31) — planejada, ainda não implementada ([acordo da remodelagem](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md)):** o atraso usa o dia operacional ([Sales 33](../SPEC-33-OPERATIONAL-DAY-SALES.md)) e desconta os dias marcados sem vendas; os dias faltantes ganham rota própria ([Sales 40](../SPEC-40-MISSING-DAYS-SALES.md), 264 e 265).

> **Revisão 1 (2026-11-19) — implementação:** (1) Migração `6eefddedecbd`, validada com `upgrade`, `downgrade -1`, `upgrade` e `alembic check`. (2) Os casos 16/17 pegaram um defeito: o upsert por SQL não atualiza a linha já carregada na sessão; `repository.get_settings` passou a usar `populate_existing`, e a mesma proteção entrou em `get_column_profile` (Sales 02). (3) "Hoje" sai de `status.today_utc()`, trocada nos testes. (4) O caso 21 confere também que nenhum arquivo de `src/modules/operational` cita `src.modules.sales` e que o aparelho não tem rota de vendas (`404`). (5) Fora da lista: `sales/database/repository.py` (`get_column_profile`).

## 1. Objetivo

Dizer quando as vendas foram lançadas pela última vez, para o aviso de saldo desatualizado (Inventory 26) e para a sugestão de período (Sales 11): **`GET /sales/status`** (`posted_until` = fim do último período confirmado e não estornado, `last_confirmed_at`, ritmo, dias de atraso e se está atrasado; **admin e estoquista**, o cozinheiro recebe `403`, decisão 31) e **`GET`/`PATCH /sales/settings`** (ritmo da empresa `daily`·`weekly`·`monthly`, padrão `weekly`, só admin, decisão 30).

## 2. Escopo

**Dentro:** tabela `sales_settings` e migração; as três rotas; o cálculo de atraso; router próprio para o estado (dois papéis).

**Fora:** o aviso na tela (Inventory 26 e UI-14) e o diálogo do ritmo (Sales 10); aviso no aparelho da cozinha (não existe; o `operational` não consulta o `sales`, decisão 31, `[L1 item 5]`).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/sales/database/model.py` | alterar | `SaleSettings`, `Rhythm` (§6.1) |
| `backend/alembic/versions/<rev>_sales_create_settings.py` | criar | Tabela `sales_settings` (§6.1) |
| `backend/src/modules/sales/constants.py` | alterar | Dias e tolerâncias do ritmo (§6.2) |
| `backend/src/modules/sales/schemas/status.py` | criar | `SalesStatusOut`, `SettingsOut`, `SettingsIn` (§5) |
| `backend/src/modules/sales/services/status.py` | criar | `get_status`, `get_settings`, `update_settings` (§6.3) |
| `backend/src/modules/sales/database/repository.py` | alterar | Leitura do estado e upsert das configurações (§6.4) |
| `backend/src/modules/sales/router.py` | alterar | Rotas de ajuste no router do admin e o `status_router` (§6.5) |
| `backend/src/main.py` | alterar | `include_router(status_router)` (§6.5) |
| `backend/tests/modules/sales/conftest.py` | alterar | `purge_sales` apaga `SaleSettings` (§8) |
| `backend/tests/modules/sales/test_sales_status_api.py` | criar | Casos 01 a 22 |

Fatos conferidos: o `APIRouter` do `sales` tem `require_roles(CompanyRole.ADMIN)` (Sales 01 §6.6); o estado precisa de admin **e** estoquista, então vai num segundo router (`status_router`) com `require_roles(CompanyRole.ADMIN, CompanyRole.STOCKIST)`. O aparelho da cozinha usa credencial própria no `operational` (`DeviceReadCtx`), que não importa o `sales` (`CODEMAP`). O estado é um `MAX` sobre os `confirmed` (`ix_sale_postings_company_confirmed`). Sem fuso por empresa (F10): "hoje" é a data UTC; o navegador calcula o "ontem" da sugestão do período (decisão 22).

## 4. Contrato da API

Prefixo `/api/v1/sales`, `no-store`.

| Rota | Papéis | O que faz |
|------|--------|-----------|
| `GET /status` | admin, estoquista | `SuccessResponse[SalesStatusOut]` |
| `GET /settings` | admin | `SuccessResponse[SettingsOut]` |
| `PATCH /settings` | admin | Corpo `SettingsIn`; `200` `SuccessResponse[SettingsOut]` |

Cozinheiro: `403 FORBIDDEN_ROLE` nas três. Ritmo fora de `daily|weekly|monthly`: `422 VALIDATION_ERROR` (`field` `rhythm`).

## 5. Schemas

| Schema | Campos |
|--------|--------|
| `Rhythm` (`StrEnum`) | `daily`, `weekly`, `monthly` |
| `SalesStatusOut` | `posted_until` (`period_end` do último confirmado e não estornado; `None` sem nenhum), `last_confirmed_at`, `rhythm`, `today` (data UTC do servidor, referência de `days_behind`), `days_behind` (`today − posted_until`, nunca negativo; `None` sem lançamento), `overdue` (`days_behind` > dias do ritmo + tolerância, decisão 30; falso sem lançamento) |
| `SettingsOut` | `rhythm` |
| `SettingsIn` | `extra="forbid"`; `rhythm` |

## 6. Especificação técnica

### 6.1. Tabela

`SaleSettings` (`sales_settings`; `UUIDPrimaryKeyMixin`, `TimestampMixin`, `TenantMixin`): `UniqueConstraint("company_id", name="uq_sales_settings_company")`; `CheckConstraint(rhythm IN (...), name="rhythm_valid")`; `rhythm String(10)` (`server_default 'weekly'`); `updated_by` `FK users.id RESTRICT`. A linha nasce no primeiro `PATCH`; sem linha vale `weekly`. Migração com `down_revision` = a da Sales 06; `upgrade` cria, `downgrade` apaga (configuração, sem histórico). Validar `upgrade` → `downgrade -1` → `upgrade` e `alembic check`.

### 6.2. `constants.py`

`RHYTHM_DAYS = {daily: 1, weekly: 7, monthly: 30}` (decisão 30); `RHYTHM_TOLERANCE_DAYS = {daily: 1, weekly: 2, monthly: 5}` (constantes do código); `DEFAULT_RHYTHM = "weekly"`.

### 6.3. `services/status.py`

- **`get_status(session, ctx)`:** `posted_until` = `MAX(period_end)` e `last_confirmed_at` = `MAX(confirmed_at)` dos `confirmed` da empresa (estornados fora; **um** estorno do último faz o `posted_until` voltar ao anterior); ritmo das configurações (ou padrão); `today = datetime.now(UTC).date()`; `days_behind = max((today − posted_until).days, 0)` ou `None`; `overdue = days_behind > RHYTHM_DAYS[r] + RHYTHM_TOLERANCE_DAYS[r]` (estrito: `weekly` com 9 dias **não** é atraso, com 10 é).
- **`get_settings`** e **`update_settings(session, ctx, payload)`:** upsert (`INSERT ... ON CONFLICT (company_id) DO UPDATE`, `updated_by = ctx.user_id`) e `commit`; log `sales_settings_updated` (`company_id`, `actor_id`, `rhythm`).

### 6.4. `database/repository.py`

`posting_status_figures(session, *, company_id) -> (date | None, datetime | None)`, `get_settings(...)`, `upsert_settings(session, *, company_id, actor_id, rhythm)`.

### 6.5. Routers e `main.py`

`status_router = APIRouter(prefix="/api/v1/sales", tags=["sales"], dependencies=[Depends(require_roles(CompanyRole.ADMIN, CompanyRole.STOCKIST))])` com `GET /status`; `GET`/`PATCH /settings` ficam no `router` do admin. Em `main.py`: `app.include_router(status_router)` ao lado do `sales_router` (prefixo já em `NO_STORE_PREFIXES`).

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | `GET /status` num router próprio com admin e estoquista (decisão 31; o router do `sales` é só do admin, Sales 01 D6) |
| D2 | Atraso estrito ("mais que", decisão 30); o "há 9 dias" do Figma é exemplo de texto (acordo §6.2) |
| D3 | O backend devolve `today` e `days_behind`: aviso e lembrete usam a mesma conta; o navegador só calcula o "ontem" da sugestão |
| D4 | Sem lançamento nenhum, `overdue` é falso (a tela vazia já convida a lançar) |
| D5 | Estornar o último lançamento recua o `posted_until` (o estoque voltou ao estado anterior) |
| D6 | Tolerâncias são constantes do código (decisão 30) |
| D7 | A linha de configuração nasce no primeiro `PATCH` (evita preencher todas as empresas na migração) |

## 8. Ajustes em outras specs e regras

**Sales 01:** `tests/modules/sales/conftest.py` (§6.9 de lá): `purge_sales` passa a apagar também `SaleSettings`. `.agent/docs/operational/`: nenhuma mudança (o teste 21 garante). Nenhum teste existente quebra.

## 9. Critérios de aceite

- [x] `GET /status` devolve `posted_until`, `last_confirmed_at`, ritmo, `today`, `days_behind` e `overdue`; admin e estoquista leem, o cozinheiro recebe `403`.
- [x] O ritmo se lê e muda só pelo admin; padrão `weekly`.
- [x] O atraso segue a conta estrita do §6.3; estornar o último lançamento recua o estado.
- [x] O aparelho da cozinha não alcança as rotas.
- [x] Casos da §10 e a suíte completa do backend verdes; `alembic check` limpo.

## 10. Casos de teste

`today` fixado em 2026-11-18 (`monkeypatch` da data UTC do serviço).

**`test_sales_status_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Sem nenhum lançamento | `posted_until` `null`, `days_behind` `null`, `overdue` false, `rhythm` "weekly" |
| 02 | Um lançamento confirmado com período até 2026-11-09 | `posted_until` 2026-11-09; `days_behind` 9; `weekly`: `overdue` **false** |
| 03 | O mesmo com `posted_until` 2026-11-08 (10 dias) | `overdue` true |
| 04 | `daily` com 2 dias e com 3 dias | `overdue` false e true |
| 05 | `monthly` com 35 e com 36 dias | false e true |
| 06 | Vários lançamentos | `posted_until` é o maior `period_end`; `last_confirmed_at` o maior `confirmed_at` (não o último inserido) |
| 07 | O último é estornado | O estado volta ao lançamento anterior |
| 08 | Todos estornados | Como sem nenhum |
| 09 | Período terminando amanhã (`posted_until` > hoje) | `days_behind` 0; `overdue` false |
| 10 | Lançamentos de outra empresa | Não contam |
| 11 | Estoquista lê `GET /status` | `200` |
| 12 | Cozinheiro em `GET /status`, `GET /settings` e `PATCH /settings` | `403 FORBIDDEN_ROLE` nos três |
| 13 | Estoquista em `GET /settings` e `PATCH /settings` | `403` |
| 14 | Sem token | `401` nas três |
| 15 | `GET /settings` sem linha | `rhythm` "weekly" |
| 16 | `PATCH /settings` `{"rhythm": "monthly"}` e depois `GET` | `200`; `monthly`; uma só linha na tabela, com `updated_by` |
| 17 | `PATCH` duas vezes | Uma linha só; `updated_at` avança |
| 18 | `PATCH` com `"yearly"`, vazio, campo extra | `422 VALIDATION_ERROR` |
| 19 | O ritmo da empresa A não muda o da B | Sim |
| 20 | `Cache-Control: no-store` nas três | Sim |
| 21 | Token do aparelho da cozinha (`operational`) nas três rotas | Recusado (`401` ou `403`); e `src.modules.operational` não importa `src.modules.sales` (`test_architecture`) |
| 22 | `alembic check` e `CHECK rhythm_valid` | Inserir `rhythm = 'yearly'` direto: `IntegrityError` |
