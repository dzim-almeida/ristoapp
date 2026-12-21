# Inventory 16 — Modos de conservação

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-05) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 14 |
| Bloqueia     | Tech-spec 10, Inventory 17, Tech-spec 11 |
| Referência   | [Acordo da parte 3](../../../docs/production/ACORDO-LOTES.md) decisões 40, 52, 81, 83, 89, 90; [roteiro](../../production/ROTEIRO-IMPLEMENTACAO-PARTE-3.md) passo 1; preview `Modos de Conservação (Light).svg` e `Novo Modo de Conservação (Light).svg` em [`previews/`](../../../docs/production/previews/README.md) |

---

> **Revisão 1 (2026-11-05):** decisão 93 A do acordo — `register_usage_check` aceita vários consumidores (`recipes` e `production`; `recipe_count` soma as contagens, `in_use` vale se algum responder uso) e a exclusão barrada por uma FK `RESTRICT` de outra tabela vira `409 CONSERVATION_MODE_IN_USE`. O `public.py` exporta também `to_hours`, `check_shelf_life_hours` e `describe_shelf_life` (prazo em palavras para as mensagens da ficha). `PATCH` com `name`, `temperature_range` ou `default_shelf_life` em `null` → `422 VALIDATION_ERROR` (só o teto aceita `null`). Fora da lista: fixture `usage_checks` no `conftest.py` (troca os consumidores registrados num teste).

## 1. Objetivo

Dar a cada empresa um cadastro de **modos de conservação** (onde um preparo é guardado), usado pelas fichas técnicas para o prazo de validade (Tech-spec 10) e pelos lotes para a etiqueta (Inventory 17 e 19):

1. o admin cadastra, edita, inativa e exclui modos, com nome, faixa de temperatura impressa na etiqueta, prazo padrão e teto opcional;
2. três modos sugeridos entram num clique, com os tetos da RDC 216 (decisão 52);
3. o `inventory/public.py` entrega os modos para o `recipes` validar a ficha.

## 2. Escopo

**Dentro:** tabela `conservation_modes`, model, migração, repositório, schemas, serviço, rotas e erros; contrato público (`ConservationModeInfo`, `get_conservation_modes`); limite de 10 modos ativos por empresa (decisão 52); recusa de teto abaixo do prazo de fichas que usam o modo (decisão 90), pela contagem que o `recipes` informa ao chamar o contrato (§6.6).

**Fora:** prazos na ficha e o selo "Sem validade" (Tech-spec 10); lotes e etiquetas (Inventory 17 e 19); tela "Modos de conservação" (Tech-spec 11, em Fichas Técnicas, decisão 83).

## 3. Arquivos afetados

Em `backend/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/inventory/database/model.py` | alterar | `ConservationMode` (§6.1) |
| `alembic/versions/<rev>_inventory_create_conservation_modes.py` | criar | Tabela, constraints, índice e o `CHECK entity_type_valid` da auditoria com `conservation_mode` (§6.2) |
| `.../constants.py` | alterar | `CONSERVATION_MODE_NAME_MAX_LENGTH = 40`, `TEMPERATURE_RANGE_MAX_LENGTH = 40`, `CONSERVATION_MODES_ACTIVE_MAX = 10`, `SHELF_LIFE_HOURS_MAX = 8760`, `SUGGESTED_CONSERVATION_MODES` (§6.3) |
| `.../database/repository.py` | alterar | `list_conservation_modes`, `get_conservation_mode`, `count_active_conservation_modes`, `find_conservation_mode_by_normalized_name`, `add_conservation_mode`, `delete_conservation_mode`, `get_conservation_modes_by_ids` (§6.4) |
| `.../schemas/conservation_modes.py` | criar | Schemas da §5 |
| `.../services/conservation_modes.py` | criar | Casos de uso e contrato (§6.5, §6.6) |
| `.../routers/conservation_modes.py` | criar | Rotas da §4 |
| `.../errors.py` | alterar | Fábricas da §4.3 |
| `.../public.py` | alterar | Reexporta `ConservationModeInfo`, `ShelfLife`, `ShelfLifeUnit`, `ShelfLifeOut`, `shelf_life_out`, `get_conservation_modes`, `ConservationModeUsage`, `register_usage_check` (§6.6); a ficha usa os mesmos tipos de prazo (Tech-spec 10) |
| `src/main.py` | alterar | `include_router` (o prefixo `/api/v1/inventory` já está em `NO_STORE_PREFIXES`) |
| `alembic/env.py` | conferir | O model fica no mesmo `model.py` do `inventory`, já importado |
| `tests/test_architecture.py` | alterar | `INVENTORY_PUBLIC_API` com os nomes novos |
| `tests/modules/inventory/conftest.py` | alterar | Fábrica `make_conservation_mode` |
| `tests/modules/inventory/test_conservation_modes.py` | criar | Casos 01 a 22 |
| `.../test_conservation_modes_public.py` | criar | Casos 23 a 26 |
| `.agent/rules/backend-architecture.md` | alterar | §4: o contrato do `inventory` com os modos |

Conferido no código: o desenho repete o das categorias do estoque (`services/categories.py`): `_get_locked`, `_flush_name` para o nome único, sugeridas "só as que faltam, tudo ou nada contra o limite" (`create_suggested_categories`), `CATEGORY_LIMIT_REACHED` contado sem trava (a corrida no limite é aceita do mesmo jeito, D3). A escrita das categorias usa `AdminContext` e a leitura `CurrentContext`, ambos do `auth/public.py`; os modos fazem igual. O `CHECK entity_type_valid` de `inventory_audit_logs` lista os valores de `AuditEntityType`: o valor novo `conservation_mode` exige recriá-lo na migração. Nenhum teste existente muda; os nomes dos arquivos de teste não repetem nenhum de `tests/`.

## 4. Contrato da API

Prefixo `/api/v1/inventory`. Leitura para todos os papéis; escrita só admin (`403 FORBIDDEN_ROLE`).

### 4.1. Rotas

| Método e rota | Papéis | Sucesso | Corpo |
|---------------|--------|---------|-------|
| `GET /conservation-modes` | todos | `200` | `PaginatedResponse[ConservationModeOut]`; query `ListConservationModesQuery` |
| `GET /conservation-modes/options` | todos | `200` | `SuccessResponse[list[ConservationModeOptionOut]]`, só ativos, por nome (sem paginação: limite de 10, `api-contract` §4.7) |
| `POST /conservation-modes` | admin | `201` | `SuccessResponse[ConservationModeOut]` |
| `POST /conservation-modes/suggested` | admin | `200` | `SuccessResponse[SuggestedConservationModesOut]` |
| `PATCH /conservation-modes/{mode_id}` | admin | `200` | `SuccessResponse[ConservationModeOut]` |
| `PATCH /conservation-modes/{mode_id}/status` | admin | `200` | `SuccessResponse[ConservationModeOut]` |
| `DELETE /conservation-modes/{mode_id}` | admin | `204` | — |

`/conservation-modes/options` e `/conservation-modes/suggested` são declaradas antes de `/{mode_id}`.

### 4.2. Regras

- Nome único por empresa, comparado sem acento e sem diferença de maiúsculas (`normalize_name`, como as categorias).
- Prazo padrão e teto: inteiro, em horas ou dias, de 1 hora a 365 dias; teto opcional; prazo padrão ≤ teto.
- Ativar o 11º modo ativo (no cadastro, na reativação ou nas sugeridas) → `409 CONSERVATION_MODE_LIMIT_REACHED`.
- **Teto abaixo das fichas** (decisão 90): baixar o teto (ou criá-lo) abaixo do prazo de alguma ficha que usa o modo → `409 SHELF_LIFE_CEILING_BELOW_RECIPES`, com `details` listando as fichas.
- Excluir modo usado por alguma ficha, OP ou lote → `409 CONSERVATION_MODE_IN_USE` (a mensagem sugere inativar). Inativar nunca é barrado: fichas, OPs e lotes que já usam o modo seguem iguais (decisão 52).

### 4.3. Erros

| Código | Status | Campo | Mensagem |
|--------|--------|-------|----------|
| `CONSERVATION_MODE_NOT_FOUND` | 404 | — | "Modo de conservação não encontrado." |
| `CONSERVATION_MODE_ALREADY_EXISTS` | 409 | `name` | "Já existe um modo de conservação com este nome." |
| `CONSERVATION_MODE_LIMIT_REACHED` | 409 | — | "A empresa já tem 10 modos de conservação ativos. Inative um antes de ativar outro." |
| `CONSERVATION_MODE_IN_USE` | 409 | — | "Este modo é usado por fichas, ordens ou lotes. Inative-o em vez de excluir." |
| `DEFAULT_SHELF_LIFE_ABOVE_MAX` | 422 | `default_shelf_life` | "O prazo padrão não pode passar do teto." |
| `SHELF_LIFE_CEILING_BELOW_RECIPES` | 409 | `max_shelf_life` | "3 fichas usam prazo acima deste teto. Ajuste-as antes." (`details`: uma entrada por ficha, com o nome e o prazo atual) |

## 5. Schemas

`ShelfLifeUnit` (`StrEnum`): `hours`, `days`.

| Schema | Campos |
|--------|--------|
| `ShelfLifeRequest` | `extra="forbid"`; período digitado em horas ou dias, guardado em horas (D1): `value` (inteiro ≥ 1), `unit`; validador `within_limit`: de 1 hora a 365 dias |
| `ShelfLifeOut` | `value`, `unit` (`days` quando as horas dividem por 24, senão `hours`, D1), `hours` |
| `CreateConservationModeRequest` | `extra="forbid"`; `name` (`clean_name`, 1 a 40), `temperature_range` (aparada, 1 a 40; impressa na etiqueta, "até 4 °C"), `default_shelf_life`, `max_shelf_life` (opcional) |
| `UpdateConservationModeRequest` | Parcial; `name`, `temperature_range`, `default_shelf_life`, `max_shelf_life`; `max_shelf_life: null` remove o teto |
| `UpdateConservationModeStatusRequest` | `is_active: bool` |
| `ListConservationModesQuery(PaginationParams)` | `search` (nome, sem acento), `status` (`CategoryStatus`: active · inactive; nenhum = os dois, como `ListCategoriesQuery`) |
| `ConservationModeOut` | `id`, `name`, `temperature_range`, `default_shelf_life`, `max_shelf_life` (opcional), `is_active`, `recipe_count` (fichas que o usam agora, coluna "Fichas"), `created_at`, `updated_at` |
| `ConservationModeOptionOut` | `id`, `name`, `temperature_range`, `default_shelf_life`, `max_shelf_life` |
| `SuggestedConservationModesOut` | `created: list[ConservationModeOut]`, `skipped: list[str]` (nomes que já existiam) |

## 6. Especificação técnica

### 6.1. Model

**`ConservationMode`** (`conservation_modes`; UUID, timestamp, tenant, audit): onde um preparo é guardado (decisão 52 da produção); a etiqueta imprime nome e faixa. `UniqueConstraint(company_id, normalized_name)` (`uq_conservation_modes_company_name`); `CHECK`s `texts_not_blank` (`name <> '' AND temperature_range <> ''`), `default_valid` (`default_shelf_life_hours BETWEEN 1 AND SHELF_LIFE_HOURS_MAX`) e `max_valid` (`max_shelf_life_hours IS NULL OR BETWEEN default_shelf_life_hours AND SHELF_LIFE_HOURS_MAX`); índice `ix_conservation_modes_company_active (company_id, is_active)`. Colunas: `name` e `normalized_name` (`CONSERVATION_MODE_NAME_MAX_LENGTH`), `temperature_range` (`TEMPERATURE_RANGE_MAX_LENGTH`), `default_shelf_life_hours` (`Integer`), `max_shelf_life_hours` (`Integer`, nulo), `is_active` (`server_default true`).

### 6.2. Migração

`upgrade` cria a tabela com as constraints e o índice e recria o `CHECK entity_type_valid` de `inventory_audit_logs` com `conservation_mode`; `downgrade` faz o inverso (recusa se já houver auditoria de modo, como a Transactions 11 D7 recusou apagar histórico). Validar com `upgrade` → `downgrade -1` (pede confirmação, `AGENT.md` §6.2) → `upgrade` no banco local, e `alembic check` limpo (skill `migration`).

### 6.3. Sugeridos

`SUGGESTED_CONSERVATION_MODES` (nome, faixa, horas padrão, horas teto; RDC 216 itens 4.8.17 e 4.8.15, decisão 52): "Refrigerado", "até 4 °C", 72, 120; "Congelado", "−18 °C ou menos", 720, sem teto; "Quente", "acima de 60 °C", 4, 6. A citação da norma fica só no código; a tela não mostra (V8).

### 6.4. Repositório

Consultas sempre por `company_id`. `recipe_count` vem do contrato da §6.6 (o `inventory` não lê as tabelas do `recipes`).

### 6.5. Serviço

`create_conservation_mode`, `create_suggested_conservation_modes` (só os que faltam, tudo ou nada contra o limite), `update_conservation_mode`, `set_conservation_mode_status`, `delete_conservation_mode`, `list_conservation_modes`, `list_conservation_mode_options`. Escrita com o modo travado (`for_update`), auditoria em `inventory_audit_logs` com `AuditEntityType` novo `conservation_mode` (como categorias), log `inventory_conservation_mode_*` sem textos digitados. `delete`: recusado se algum consumidor registrado (§6.6) responder uso, ou se algum lote usar o modo (a Inventory 17 acrescenta essa conferência).

### 6.6. Contrato público e uso pelas fichas

O `inventory` não importa o `recipes` (decisão 81; `rules/backend-architecture.md` §4). Para contar fichas e conferir o teto, o contrato recebe uma função de consulta registrada pelo `recipes` na inicialização. DTOs (`dataclass(frozen=True, slots=True)`):

| Tipo | Campos |
|------|--------|
| `ShelfLife` | `hours` |
| `ConservationModeInfo` | `id`, `name`, `temperature_range`, `default_shelf_life` (`ShelfLife`), `max_shelf_life` (`ShelfLife \| None`), `is_active` |
| `ConservationModeUsage` | O que um consumidor informa de um modo: `in_use`, `count` (fichas que o usam), `above` (`list[(nome da ficha, horas)]` com prazo acima de um teto proposto) |

`UsageCheck = Callable[[AsyncSession, SecurityContext, UUID, int | None], Awaitable[ConservationModeUsage]]`; `register_usage_check(check)`; `get_conservation_modes(session, ctx, mode_ids) -> dict[UUID, ConservationModeInfo]`. Até a Tech-spec 10 registrar a consulta, não há consumidor: `recipe_count = 0` e nenhuma recusa por ficha.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Prazo guardado em **horas**; a saída mostra dias quando as horas dividem por 24. "36 horas" continua 36 horas. |
| D2 | Escrita só do admin (decisão 52), leitura para todos (o diálogo de conclusão e a ficha leem os modos). |
| D3 | O limite de 10 ativos é contado sem trava, como o `CATEGORY_LIMIT_REACHED`; numa corrida rara, a empresa pode ficar com 11 até inativar um. |
| D4 | A dependência inversa (o `recipes` informa o uso) é feita por registro de função, não por import: preserva o sentido único entre módulos. |

## 8. Ajustes em outras specs

Nenhum. A regra `backend-architecture` §4 ganha o contrato dos modos.

## 9. Critérios de aceite

- [x] Migração aplica e reverte no banco local; `alembic check` limpo.
- [x] As sete rotas seguem a §4, com os papéis e os erros da §4.3.
- [x] Sugeridos inserem os três modos com os tetos da §6.3 e são idempotentes.
- [x] Limite de 10 ativos aplicado no cadastro, na reativação e nas sugeridas.
- [x] Teto abaixo de ficha recusado quando há consumidor registrado (teste com consulta falsa).
- [x] Isolamento por empresa em todas as rotas e no contrato.
- [x] `INVENTORY_PUBLIC_API` atualizado; suíte completa do backend verde.

## 10. Casos de teste

**`test_conservation_modes.py`**
1. Admin cadastra um modo com prazo em dias e teto: `201`, saída em dias e em horas.
2. Prazo "36 horas" volta como 36 horas (D1).
3. Estoquista e cozinheiro recebem `403 FORBIDDEN_ROLE` em toda escrita.
4. Os três papéis leem a lista e as opções.
5. Nome repetido, com acento e maiúscula diferentes → `409 CONSERVATION_MODE_ALREADY_EXISTS`.
6. Prazo padrão acima do teto → `422 DEFAULT_SHELF_LIFE_ABOVE_MAX`.
7. Prazo de 0 hora e de 366 dias → `422 VALIDATION_ERROR`.
8. Sugeridos: três modos com os tetos da §6.3.
9. Sugeridos de novo: nada criado, três em `skipped`.
10. Sugeridos com 9 ativos → `409 CONSERVATION_MODE_LIMIT_REACHED`, nada criado.
11. 11º ativo no cadastro → `409 CONSERVATION_MODE_LIMIT_REACHED`.
12. Reativar com 10 ativos → `409 CONSERVATION_MODE_LIMIT_REACHED`; inativos não contam.
13. Editar nome, faixa e prazo; `max_shelf_life: null` tira o teto.
14. Inativar sempre funciona; o modo some de `/options` e continua na lista sem filtro de status.
15. Lista: busca sem acento, filtros de status, paginação.
16. `/options` em ordem de nome, só ativos.
17. Excluir modo sem uso: `204`.
18. Excluir modo com uso informado pelo consumidor → `409 CONSERVATION_MODE_IN_USE`.
19. Baixar o teto abaixo de fichas (consulta falsa) → `409 SHELF_LIFE_CEILING_BELOW_RECIPES` com `details`.
20. Modo de outra empresa → `404 CONSERVATION_MODE_NOT_FOUND` em leitura e escrita.
21. `recipe_count` vem do consumidor registrado.
22. Toda escrita grava auditoria.

**`test_conservation_modes_public.py`**
23. `get_conservation_modes` devolve só os da empresa do contexto.
24. Ids desconhecidos ficam fora do resultado.
25. `ShelfLife` em horas; teto `None` quando não há.
26. Sem consumidor registrado, `recipe_count = 0` e nenhuma recusa por ficha.
