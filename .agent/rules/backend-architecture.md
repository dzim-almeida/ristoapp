# Regra — Arquitetura do Backend (monolito modular)

**Status:** obrigatória · **Escopo:** `backend/` · **Origem:** Specs 01 §3, 02 §5–6, 04 §3 e 08 §4–5; contrato `public.py` por decisão do usuário (2026-09-24).

Se esta regra e uma spec divergirem, a spec ativa vence. Nesse caso, pare e pergunte se a regra deve ser atualizada.

---

## 1. Estrutura

```
backend/
├── src/
│   ├── main.py                  # Composição: cria o app, registra routers, handlers e middlewares
│   ├── core/                    # Infraestrutura transversal (sem regra de negócio)
│   │   ├── config.py            # Settings (pydantic-settings), get_settings()
│   │   ├── logging.py           # Configuração de logs
│   │   ├── errors.py            # AppError, subclasses e handlers globais (Spec CORE-01)
│   │   ├── schemas.py           # Envelopes genéricos: SuccessResponse, PaginatedResponse, ErrorResponse (Spec CORE-01)
│   │   ├── health.py            # GET /health (com banco) e GET /ping (sem banco)
│   │   ├── validators/          # Validadores genéricos (cnpj, phone...)
│   │   └── database/
│   │       ├── base.py          # Base declarativa, NAMING_CONVENTION, mixins
│   │       └── session.py       # Engine async, sessão, dependência get_db
│   └── modules/
│       └── {module}/            # auth, inventory...
│           ├── public.py        # Contrato público: o ÚNICO arquivo que outros módulos importam
│           ├── router.py        # Endpoints HTTP
│           ├── schema.py        # DTOs Pydantic de entrada e saída
│           ├── service.py       # Casos de uso / regra de negócio
│           ├── dependencies.py  # Depends do FastAPI (SecurityContext, require_roles...)
│           ├── errors.py        # Códigos de erro do módulo (fábricas de AppError)
│           ├── constants.py     # Constantes do módulo
│           └── database/
│               ├── model.py     # Models SQLAlchemy do módulo
│               └── repository.py# Consultas e escritas
├── alembic/                     # env.py + versions/ (ver skill migration)
└── tests/
    ├── core/                    # Espelha src/core
    └── modules/{module}/        # Espelha src/modules/{module}
```

Mesma regra do frontend: camada com um arquivo é arquivo; com mais de um, vira pasta (ex.: `schema.py` → `schemas/`).

---

## 2. Responsabilidade estrita de cada camada

| Camada | Faz | **Não faz** |
|--------|-----|-------------|
| `router.py` | Declara a rota, recebe e valida a entrada (via schema), injeta dependências (`get_db`, `SecurityContext`), extrai dados da requisição (headers, cookies, `User-Agent`), chama **um** método do service e devolve o schema de resposta. Grava/apaga cookies. | Regra de negócio, acesso ao banco, `commit`, montar SQL |
| `schema.py` | DTOs Pydantic. Entradas com `extra="forbid"`. Validações de formato. | Acessar banco, conter `company_id` ou `created_by` em entradas de módulos de negócio |
| `service.py` | Regra de negócio, orquestração de repositórios, **controle da transação** (`commit`/`rollback`), lançamento de `AppError`. Recebe o `SecurityContext` quando o caso de uso é de um tenant. | Montar SQL, conhecer `Request`/`Response` do FastAPI, retornar respostas HTTP |
| `database/repository.py` | Consultas e escritas com SQLAlchemy 2.0 (`select`, `insert`, `update`). **Todo filtro de tenant** (`company_id == ctx.company_id`). | `commit`, regra de negócio, lançar erro HTTP |
| `database/model.py` | Models com `Base` + mixins (`UUIDPrimaryKeyMixin`, `TimestampMixin`, `TenantMixin`, `AuditMixin`), constraints, índices e relacionamentos (`lazy="raise"`). | Lógica de negócio, consultas |
| `public.py` | Contrato público do módulo: reexporta tipos e dependências e expõe funções para outros módulos. Devolve DTOs (dataclass/Pydantic). | Expor models do ORM, fazer `commit` (a transação é de quem chama), conter regra de negócio própria |
| `dependencies.py` | Funções `Depends` reutilizáveis do módulo. | Regra de negócio |
| `errors.py` | Códigos de erro do módulo e fábricas de `AppError`. | Tratamento HTTP (feito pelo handler em `core/errors.py`) |
| `core/*` | Configuração, conexão, base de models, erros, logging, validadores genéricos. | Importar qualquer coisa de `modules/` |
| `main.py` | Compor o app: routers, handlers, CORS, middlewares. | Endpoints de negócio |

---

## 3. Regras de dependência entre camadas

```
router → service → repository → model
   └────────→ schema ←───────┘
```

1. Uma camada nunca importa a camada acima dela (repository não importa service; service não importa router).
2. **`core/` nunca importa de `modules/`.**
3. Imports absolutos a partir de `src` (`from src.core.config import get_settings`). Nunca `from core...` sem o prefixo: gera duas cópias do mesmo módulo (ex.: dois `AppError`) e o handler deixa de capturar o erro. O `src/__init__.py` é o que faz o `fastapi dev` importar `src.main:app`: não o apague. Loggers seguem o `__name__` (`src.core.errors`); logger novo em `core/logging.py` usa o prefixo `src.`.

---

## 4. Fronteiras entre módulos (o "modular" do monolito)

1. **Outro módulo só importa `src.modules.<module>.public`** (ou nomes dele: `from src.modules.auth.public import CurrentContext`). Nada abaixo disso: nem `database/`, nem `service.py`, nem `dependencies.py`, nem `schema.py`. O teste `tests/test_architecture.py` falha se a regra for quebrada.
2. **O `public.py` é a única porta de entrada do módulo.** Ele:
   - expõe **funções e tipos**, nunca models do ORM (devolve DTOs);
   - não faz `commit`: quando outro módulo chama uma função dele, a transação é do caso de uso de quem chamou;
   - cresce sob demanda (YAGNI): só entra o que outro módulo realmente usa. Nova necessidade de comunicação entre módulos → pare e pergunte, e documente em `@/docs/{module}/`.
3. **Direção única entre módulos.** Ex.: `inventory → auth` pode; `auth → inventory` não. Evita import circular entre dois `public.py`.
4. Chave estrangeira para tabela de outro módulo usa **o nome da tabela como string**: `ForeignKey("companies.id")`, sem importar a classe do model.
5. Cada módulo registra seus models no Alembic (skill `migration`). Módulo esquecido ali = autogenerate tentando **apagar** as tabelas dele.
6. Ficam fora da regra, por serem composição: `src/main.py` (registra routers), `alembic/env.py` (registra models), `scripts/` e `tests/`.

Contrato atual do `auth` (`src/modules/auth/public.py`):

- **Segurança (Spec 08):** `SecurityContext`, `CurrentContext`, `AdminContext`, `get_security_context`, `require_roles`, `CompanyRole`.
- **Membros, para o `team` (Spec 13 §6):** DTOs `MemberInfo`, `IssuedTemporaryPassword`, `MemberFilters`; enums `EmailStatus`, `MemberStatusFilter`; exceções `MemberContractError`, `EmailAlreadyInUseError`, `MemberAlreadyVerifiedError`; funções `get_email_status`, `create_member_user`, `get_member`, `list_members`, `count_active_members_by_role`, `lock_active_admins`, `update_member_role`, `set_member_active`, `update_member_profile`, `reset_temporary_password`, `delete_pending_member`, `revoke_member_sessions`. Implementação em `members.py`; o `public.py` só reexporta.
- **Modo Operacional, para o `operational` (Auth 17):** `verify_origin` (checagem de origem das rotas com cookie), `hash_password` e `verify_password` (o PIN usa o mesmo Argon2id da senha, acordo do `operational`, decisão 16) e `get_active_member_by_user` (membro apto: usuário, vínculo e empresa ativos, lido do banco).
- **Fora do contrato de propósito:** `generate_temporary_password`. Senha provisória é só do `auth` (acordo do `team`, decisão 2). O `tests/test_architecture.py` confere a lista.

Contrato atual do `inventory` (`src/modules/inventory/public.py`, Inventory 12 §6.1 e Inventory 14 §6.5), usado pelo `recipes` e pelo `production`:

- **Unidades e nomes:** enums `BaseUnit`, `ItemKind`, `StockLevel`, `Unit`; funções `base_unit_of`, `factor_to_base`, `is_compatible`, `to_base`, `to_display`, `clean_name`, `normalize_name` (a ficha converte e normaliza com as mesmas regras do estoque), `round_to_base` (o esperado das vendas arredonda como o estoque, Sales 20) e `format_quantity` (mensagens de outros módulos falam quantidades como o estoque, Production 01).
- **Leitura:** DTO `StockItemInfo` (saldo e custo médio na unidade base, sem arredondar para exibição); funções `get_stock_items` (lote, ids de outra empresa ficam de fora) e `search_item_ids`.
- **Insumo da sub-receita:** DTO `SemiPreparedRequest`; exceções `InventoryContractError`, `SemiPreparedNameTakenError`; funções `create_semi_prepared` (com `category_name`, a categoria da sub-receita), `rename_semi_prepared`, `set_semi_prepared_status`, `set_semi_prepared_category` (Tech-spec 20: o insumo produzido acompanha a categoria da ficha, no grupo de sistema Preparos) e `delete_semi_prepared`, com a exceção `SemiPreparedInUseError` (Inventory 69: apaga, com o saldo inicial, o insumo de um preparo nunca usado; quem chama pega antes a trava exclusiva `claim_item_references`). Implementação em `services/stock_items.py` e `services/semi_prepared.py`; o `public.py` só reexporta.
- **Reservas, para o `production` (Inventory 14):** enum `StockOrigin`; DTOs `StockReference`, `ReservationLine`, `ReservationRequest`, `FreeStock`, `StockShortage`; exceção `InsufficientFreeStockError`; funções `reserve_stock`, `release_reservations`, `get_free_stock`. Implementação em `services/reservations.py`.
- **Lançamentos da produção (Transactions 11):** DTOs `PostedLine`, `ProductionPosting`; exceção `InsufficientStockError`; funções `post_production_completion`, `post_production_loss`. Implementação em `services/production_ledger.py`.
- **Modos de conservação e prazos (Inventory 16):** enum `ShelfLifeUnit`; DTOs `ConservationModeInfo`, `ShelfLife`, `ConservationModeUsage`, schema `ShelfLifeOut`; funções `get_conservation_modes`, `shelf_life_out`, `to_hours`, `check_shelf_life_hours`, `describe_shelf_life` (a ficha e a OP falam prazos como o estoque) e `register_usage_check`. **Dependência inversa sem import:** quem usa um modo (`recipes`, `production`) registra no `src/main.py` uma função de consulta (`register_usage_check`), que o `inventory` chama para contar fichas, recusar a exclusão e conferir o teto (acordo da produção, decisões 90 e 93 A). Implementação em `services/conservation_modes.py`.
- **Catálogos para a importação de fichas (Inventory 68):** DTO `ItemCatalogEntry`; funções `get_item_catalog` (todos os insumos da empresa, inclusive inativos, sem saldo e sem custo) e `get_conservation_mode_catalog` (todos os modos). Uma consulta cada. `SemiPreparedRequest` aceita `min_stock` e `max_stock` vazios ("limites pendentes"). Implementação em `services/catalog.py`.
- **Lotes (Inventory 17):** enums `LotStatus`, `PortioningKind`; schemas `LotModeOut`, `LotRefOut`; DTOs `LotRequest` (pedido de lote em `post_production_completion`), `CreatedLot`, `LotAllocationInfo` (em `PostedLine.allocations`), `LotInfo`, `LotRef`, `ReferenceAllocation`; funções `get_lots` e `get_reference_allocations`. Implementação em `services/lots.py`.
- **Separação (Inventory 18):** DTOs `SeparationCoverage`, `SeparationSuggestion`; exceção `SeparatedStockInsufficientError`; funções `get_separation_coverage`, `suggest_lots_to_separate`; `use_separated` em `post_production_completion` e `post_production_loss`. Implementação em `services/separations.py` e `services/production_ledger.py`.
- **Modo Operacional, para o `operational` (Inventory 22):** leituras do aparelho por `TenantContext` (`list_lots`, `get_lots_summary`, `get_lot_out`, `get_lot_by_code_out`, `get_lot_labels`, `list_lot_movements`, `list_lot_inputs`, `list_separations`, `get_separations_summary`, `list_items`, `list_category_options`), gravações (`separate`, `return_separated`, `register_label_prints`, `discard_lot` e `register_expired_loss`, as duas últimas com `device_id`) e os schemas de entrada e saída dessas rotas. `post_production_completion` e `post_production_loss` também aceitam `device_id`.
- **Insumo de revenda, para o `sales` (Inventory 24):** DTO `ResaleMark`; função `mark_resale` (marca um insumo bruto ativo, com auditoria, idempotente, sem `commit`). `StockItemInfo` traz `is_resale`, `min_stock` e `category`; `ListItemsQuery` filtra por `is_resale` e `base_unit`. Implementação em `services/resale.py`.
- **Livro-razão da contagem, para o `stock_count` (Inventory 28):** enum `MovementType`; DTOs `CountLine`, `CountLotLine`, `PostedCountLine`, `CountPosting`, `ReversedCountLine`, `CountReversal`, `LedgerLineInfo`; exceções `CountBalanceNegativeError`, `CountSurplusWithoutCostError`, `CountLabelStateError`, `CountReversalConflictError`, `CountSupersededError`, `CountReversalBalanceError`, `CountReversalLabelError`; funções `post_stock_count` e `reverse_stock_count` (a contagem inteira, tudo ou nada: bruto, "Sem lote", pote e etiquetas) e `post_count_discards` com o DTO `CountDiscard` (Stock-Count 16, Revisão 8 D4; decisão 171: a etiqueta não encontrada "Descartada" grava uma linha `waste` com a referência da contagem, sem PIN, causa e justificativa de 10 caracteres ou mais; roda na transação da `post_stock_count`, e o estorno da contagem a desfaz), `lock_stock_items` e `get_lines_since`. Só o `stock_count` grava. Implementação em `services/count_ledger.py` e `services/count_reads.py`.
- **Contagem completa (Stock-Count 25):** `list_countable_item_ids` (ativos, e inativos com saldo).
- **Grupo do insumo (Stock-Count 38 e Inventory 66):** `get_item_groups` devolve `ItemGroupRef` (id, nome e `color_position`, a posição da cor na paleta; nula só no grupo de sistema). Inventory 72: também `counts_in_cmv` (a marca de hoje) e `is_system`.
- **Marco da contagem (Stock-Count 15):** `get_unlotted_balances` ("Sem lote" de cada insumo), lido pelo `stock_count` com o insumo travado por `lock_stock_items`.
- **Movimentações da cozinha (Inventory 33):** `list_kitchen_movements` (leituras, devoluções, sobras, produções, descartes e perdas declaradas, com a quantidade da ação), para o `operational`. Os insumos e lotes respondem ao cozinheiro (e ao aparelho) com schemas sem estoque.
- **Perda declarada (Inventory 29):** `declare_losses` (cancelar OP com perda, para o `production`), `get_declared_losses` (relatório, para o `stock_count`) e `register_declared_loss`, `update_declared_loss` e `cancel_declared_loss` (com `device_id`, para o `operational`). Só explica: nunca escreve no livro.
- **Produção para a contagem (Production 20):** `stock_count` passa a depender de `production`, que expõe `get_item_estimates`, `get_completed_order_costs`, `get_count_orders` e `get_cancelled_loss_orders` (leitura). `production` não importa `stock_count`: sem ciclo.
- **Conclusão da OP (Inventory 31):** `post_production_output` (lote, etiquetas e Entrada pelo custo da ficha, sem saída e sem saldo exigido), para o `production`.
- **Etiquetas (Inventory 30):** para o `production`, `use_label` (leitura dentro da OP, sem `commit`), `get_reference_label_uses`, `list_expiry_alerts` e `acknowledge_expiry_alert`; para o `operational`, `register_label_use`, `return_label`, `label_leftover`, `get_label` e `list_lot_uses` (com `device_id`); para o `stock_count`, `get_count_labels` e `resolve_label`. Implementação em `services/label_uses.py`. Em lote porcionado, `lots.check_portioned_lot` confere que o saldo é a soma das etiquetas em estoque.
- **Leituras para contagens, para o `stock_count` (Inventory 27):** DTOs `StockMarker`, `ItemPackageInfo`; funções `get_stock_markers`, `get_item_packages`, `list_active_item_ids`; `StockItemInfo.sku`. Implementação em `services/count_reads.py`.
- **Compras, para o `purchasing` (Inventory 54):** `PurchaseRequest`, `PostedPurchase`, `ReversedPurchase`, `post_purchase_entry` (a Entrada de um item recebido, origem `purchasing`, preço do fornecedor atualizado na mesma transação) e `reverse_purchase_entry` (estorno por item). Nenhuma das duas faz `commit`, e o `inventory` **não** confere papel nem senha: quem estorna (o `purchasing`) confere o admin e a senha com `auth.public.verify_user_password` antes de chamar. Implementação em `services/purchase_ledger.py`.
- **Leituras para o `purchasing` (Inventory 55):** DTOs `ItemSupplierLink`, `LastPurchase`, `SupplierSummary`; funções `get_item_supplier_links` (vínculos de cada insumo, com situação e preço do fornecedor), `get_last_purchases` (última Entrada não estornada por insumo, pela ordem do livro, e o fornecedor da última que teve um) e `get_supplier_summaries` (nome, situação e vendedor principal); `StockItemInfo.max_stock`. Só leitura, sem trava nem `commit`; as tabelas de fornecedor passam pela fachada `supplier_bridge`. Implementação em `services/purchase_reads.py`.
- **Compras para o Painel (Inventory 67):** DTOs `PurchaseTotal`, `SupplierLastPurchase`; funções `get_purchase_totals` (compras por segmento, insumo e fornecedor, com os segmentos de `get_cycle_ledger_totals`; `received_value` bate com o tipo `purchase` do CMV, e `priced_*` só tem compra nunca estornada) e `get_supplier_last_purchases` (última compra de cada insumo com cada fornecedor até um momento, pela data do fato). Insumo que trocou de unidade vem como o mais novo da família. Inventory 72: `PurchaseTotal.purchases` (quantas entradas deram o preço) e `get_recent_purchases` com o DTO `RecentPurchase` (as duas últimas compras de cada insumo, pela data do fato). Implementação em `services/purchase_reads.py`.
- **Perdas por causa, para o Painel (Inventory 71):** enum `LossReason` (as cinco causas declaradas, `expired` e `unknown`), DTO `LossTotal`; função `get_loss_totals` (perdas por segmento, insumo e causa, com os segmentos e a soma do tipo `waste` de `get_cycle_ledger_totals`; o estorno leva a causa da linha original). Implementação em `services/loss_reads.py`.
- O `inventory` nunca importa outro módulo de negócio (acordo do `tech-spec`, decisão 5). O `tests/test_architecture.py` confere a lista e que nenhum model do ORM é exportado.
- **Fornecedores (Inventory 52 a 54):** fornecedor mora no `inventory`, em arquivos próprios (`database/supplier_model.py`, `database/supplier_repository.py`, `schemas/suppliers.py`, `services/suppliers.py`, `services/supplier_items.py`, `services/supplier_bridge.py`, `routers/suppliers.py`). O resto do `inventory` usa fornecedor **só** por `services/supplier_bridge.py` (o `public.py` pode reexportar dela); o `tests/test_architecture.py` confere. Fornecedor → estoque pode, o contrário não.

Contrato atual do `recipes` (`src/modules/recipes/public.py`, Tech-spec 09), usado pelo `production`: enum `ProductionRecipeType`; DTOs `ProductionRecipe`, `ProductionRecipeLine`, `TheoreticalCost`; funções `get_production_recipes`, `get_theoretical_costs` e `get_recipe_ids_in_category` (filtro de categoria da lista de OPs). Sales 24: `ProductionRecipe.portions`; o consumo esperado de uma venda é o de uma porção (`gross_base ÷ portions`), e a OP segue dividindo por `yield_base`. Tech-spec 10: DTO `ProductionShelfLife` (`ProductionRecipe.shelf_lives`) e `conservation_mode_usage`, que o `main.py` registra no `inventory` (`register_usage_check`). Implementação em `services/production_recipes.py`. Tech-spec 15, para o `operational`: leituras por `TenantContext` `list_recipes`, `get_recipe_out` e `list_recipe_category_options`, com os schemas `ListRecipesQuery`, `RecipeListOut`, `RecipeOut`, `RecipeCookOut` e `RecipeCategoryOptionOut` (Tech-spec 18: `get_recipe_out` devolve `RecipeCookOut`, sem nível de estoque, ao cozinheiro e ao aparelho). Tech-spec 17, para o `stock_count`: enum `ItemRecipeUse` e função `get_item_recipe_use` (insumo de uso direto em prato final ou só em sub-receita, pelas fichas ativas; `services/item_use.py`). Tech-spec 24, para o `sales` e o Painel: DTO `DishFinancials`, enum `Health` e função `get_dish_financials` (custo de uma porção, preço do cardápio, CMV % e selo, iguais aos da tela da ficha; por ids, em qualquer situação, ou todos os pratos ativos; só leitura; `services/dish_financials.py`). Tech-spec 39, para o Painel: `dish_cmv` e o DTO `DishCmv` (CMV % e selo de qualquer custo e preço, com a régua da ficha; pura, em `costing.py`). O `recipes` nunca importa o `production`; o `tests/test_architecture.py` confere a lista.

Contrato do `production` (`src/modules/production/public.py`, Production 17): só o `operational` o usa (decisão 51 do `operational`, que revê a decisão 1 do `production`). Leituras por `TenantContext` (`list_orders`, `get_orders_summary`, `get_order_out`, `preview_orders`), gravações com `device_id` (`open_orders`, `complete_order`, `cancel_order`) e os schemas dessas rotas. O `tests/test_architecture.py` confere a lista. Production 27, para o Painel: DTO `NestedSemiUse` e função `get_nested_semi_use` (valor dos preparos usados em outros preparos, por segmento de datas e por preparo, só das ordens concluídas com a etiqueta lida; `services/nested_use.py`).

Contrato do `sales` (`src/modules/sales/public.py`, Sales 20 e 28), para o `stock_count`: enum `SalesGap`; DTOs `SalesWindow`, `SalesSummary` (com `incomplete_value`: lançamentos com faturamento de parte dos produtos a confirmar, Sales 31), `PostingRef`, `ItemSales`; função `get_sales_summaries` (para várias janelas de dias de uma vez, em até 4 consultas: se dá para comparar e por que não, o faturamento, a parte com ficha e o esperado por insumo). Implementação em `services/expected.py`. Sales 44, para o Painel: DTOs `DishSales` e `WindowDishSales`; funções `get_dish_sales` (quanto cada prato ou revenda vendeu em cada janela, com o custo e o preço gravados na venda, e os produtos ignorados ou sem custo; o mesmo julgamento de `get_sales_summaries`, por `read_windows`) e `get_posted_days` (do primeiro ao último dia lançado). `services/dish_sales.py`. O `sales` não grava no estoque.

Contrato do `purchasing` (`src/modules/purchasing/public.py`, Purchasing 01): vazio, ninguém consome o módulo (decisão 7); `tests/test_architecture.py` confere (`PURCHASING_PUBLIC_API`). O módulo depende de `auth`, `inventory` e `stock_count`, só por `public.py`.

O `dashboard` (`src/modules/dashboard/`, Dashboard 01) só lê: não tem `public.py`, `database/`, SQL nem `commit`, e nenhum módulo o importa; `tests/test_architecture.py` confere. Os números vêm do `public.py` do módulo dono da conta.

Contrato do `stock_count` (`src/modules/stock_count/public.py`, Stock-Count 39), para o `purchasing`: DTO `ItemConsumption` e função `get_item_consumption` (consumo por insumo, em unidade base, nos últimos ciclos validados que somam o mínimo de dias; leitura, sem trava nem `commit`). Implementação em `services/consumption.py`; `tests/test_architecture.py` confere a lista (`STOCK_COUNT_PUBLIC_API`). Stock-Count 70, para o Painel: DTOs `ClosingRef` e `RecordedGroup`; funções `get_closings` (contagens completas concluídas, também as estornadas, com quantos insumos faltam), `get_closing_items` (insumos que cada uma exigiu e o grupo gravado; nulo antes dos grupos de insumo), `sales_window` e `open_sales_window` (dias de vendas do ciclo), `sales_comparison_on` (único jeito de outro módulo saber se a leitura das vendas está ligada) e `operational_day`. Sem livro-razão, sem trava; `services/cycle_reads.py`. Stock-Count 71, para o Painel: `get_cmv_reading` com os DTOs `CmvReading`, `CycleReading`, `ItemFigures`, `CmvPath` e `CycleSalesReading` (cada ciclo completo por insumo e por caminho, já sem o preparo usado em outro preparo, `production.get_nested_semi_use`; faturamento, vendas esperadas e previsto pelas fichas; estoque em cada contagem completa), e os schemas `CycleSalesOut`, `CodeRefOut`, `DayRangeOut`, `SalesPostingOut`, `SalesOverlapOut` e `SalesReason`, que o Painel responde iguais; `services/cmv_reading.py`, com o cálculo de `services/cmv.py`.

**Dependências aprovadas** ([ADR-002 da Contagem](../docs/stock-count/adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md), 2026-11-30): `stock_count → production` (estimativa das OPs; em uso desde a Stock-Count 16, que lê `get_count_orders` e `get_item_estimates` e grava pela `post_stock_count` do `inventory`; a Stock-Count 17 estorna pela `reverse_stock_count`; a Stock-Count 18 lê `get_item_ledger_totals`, `get_period_ledger_totals`, `get_declared_losses` e `get_stock_items`; a Stock-Count 23 lê `get_daily_ledger_totals` do `inventory` e `get_completed_order_costs` da `production`), `stock_count → sales` (consumo esperado desde a Stock-Count 18 e faturamento desde a Stock-Count 23, hoje os dois por `get_sales_summaries`, Sales 28) e `stock_count → recipes` (uso direto ou só em sub-receita, `get_item_recipe_use`, desde a Stock-Count 18), só por `public.py`. No `inventory`, o contrato da OP perde a reserva e a baixa (Inventory 31). Cada spec atualiza o contrato acima ao ser concluída.

---

## 5. Isolamento multi-tenant (inegociável)

Resumo da Spec 08 §5.2. A spec é a referência completa.

1. `company_id` vem **sempre** do `SecurityContext`. Nunca de query string, path ou corpo.
2. Toda leitura por id filtra também por `company_id`. `session.get(Model, id)` é **proibido** em tabelas de negócio.
3. Registro de outra empresa responde **404**, nunca 403.
4. Toda escrita grava `company_id` e `created_by` a partir do contexto.
5. `UPDATE`/`DELETE` em massa também filtram por `company_id`.
6. IDs de outras tabelas recebidos no corpo são conferidos contra a empresa do contexto antes de gravar.

### 5.1. Livro-razão

Toda linha de `stock_movements` entra por `inventory/services/ledger.py` e tem a **data do fato** (`effective_at`, Inventory 28): nunca no futuro, sem efeito na ordem do livro, no saldo ou no custo médio. O estorno leva a data da linha estornada; a contagem, a do corte.

---

## 6. Convenções

| Item | Padrão |
|------|--------|
| Tipagem | Estilo Python 3.14: `X \| None`, `list[str]`, `Mapped[...]`. Toda função pública tipada |
| Async | Rotas, services e repositories `async`. Sessão `AsyncSession` injetada |
| Erros | Sempre `AppError` (ou subclasses de `core/errors.py`) com código do `errors.py` do módulo. Nunca `HTTPException` solta no service. Status e códigos: `api-contract.md` §5 |
| Respostas | Router devolve `SuccessResponse[T]` ou `PaginatedResponse[T]` (`core/schemas.py`); service devolve DTO e não conhece o envelope. `204` sem corpo. Rotas, métodos e paginação: `api-contract.md` |
| Nomes | `snake_case` para funções, variáveis e módulos. `PascalCase` para classes. Tabelas no plural (`users`) |
| Constraints | Seguem `NAMING_CONVENTION` da `Base` (`uq_`, `ck_`, `fk_`, `ix_`, `pk_`) |
| Config | Nunca ler `os.environ` direto; usar `get_settings()` |
| Testes | `tests/` espelha `src/`. PostgreSQL real (nunca SQLite). `httpx.AsyncClient` + `ASGITransport` + `@pytest.mark.anyio` |
| Logs | Nunca logar senha, token, hash ou dados pessoais completos |

---

## 7. Checklist rápido antes de criar um arquivo

- [ ] Isso é infraestrutura (`core/`) ou domínio (`modules/{module}/`)?
- [ ] Qual camada da tabela da seção 2 faz exatamente isso?
- [ ] Estou importando algo de outro módulo que não seja o `public.py` dele? (proibido, ver seção 4)
- [ ] Se toca uma tabela de negócio, o filtro por `company_id` está no repository?
