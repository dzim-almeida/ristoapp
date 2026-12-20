# Inventory — Resumo da implementação

_Última atualização: 2026-12-20 (Inventory 57 e 58, fornecedores no cadastro do insumo); 2026-12-19 (Inventory 56, fornecedores no detalhe do insumo; Inventory 55, leituras públicas para Compras; Inventory 54, Revisão 3: o preço manual só é desfeito pelo estorno se a Entrada o definiu); 2026-12-18 (Inventory 52 a 54, Onda 1 de Fornecedores, backend); 2026-12-14 (Inventory 51, telas do CMV nos grupos); 2026-12-13 (Inventory 50, opção "conta no CMV" do grupo; backend); 2026-12-12 (Inventory 46 a 49, fim da série dos grupos de insumo, ADR-003); 2026-12-10 (merge da `develop`: Inventory 43, limites pendentes na importação); 2026-12-07 (Inventory 42: leitor só QR; "Digitar código" só para o admin, no app, na contagem, no servidor e no aparelho (Revisões 3 e 4); Inventory 41: Estoque do cozinheiro e leitura no app como baixa total); 2026-12-04 (Stock-Count 22: reserva e separação removidas, com as tabelas); 2026-11-06 (Inventory 16 a 20, série da parte 3 do `production`); 2026-10-26 (Inventory 11 a 13, série `tech-spec`)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Frontend | Fornecedores no cadastro do insumo: seção depois das embalagens, com busca de fornecedor ativo, preço opcional por linha (limpo ao trocar a unidade), até 20, erros por linha | 58 |
| Backend | Fornecedores no cadastro do insumo: `suppliers` no `POST /items`, atômico (insumo, embalagens, saldo e vínculos com preço), com os fornecedores travados e conferidos antes de gravar | 57 |
| Frontend | Fornecedores no detalhe do insumo: cartão depois das embalagens (admin e estoquista), com preço, data e origem da última mudança, vincular, editar preço e desvincular (confirmação), gravando na hora pelas rotas por par | 56 |
| Backend | Leituras públicas para Compras (`get_item_supplier_links`, `get_last_purchases`, `get_supplier_summaries`), sem escrita e sem travar linha | 55 |
| Backend | Fornecedores e vendedores (`suppliers`, `supplier_vendors`): `GET/POST /suppliers`, `GET /suppliers/{id}` e a gravação única `PATCH /suppliers/{id}` (dados, situação, `vendors` como lista completa, bloco `items`; `expected_updated_at` obrigatório, `409 SUPPLIER_CHANGED`); admin e estoquista, nunca excluídos; fachada `services/supplier_bridge.py` com teste de arquitetura | 52 |
| Backend | Vínculo insumo × fornecedor com preço por unidade-base e histórico só de inserção (`supplier_items`, `supplier_price_history`): rotas por par, `GET /items/{id}/suppliers`, `GET /suppliers/{id}/item-options`; troca de unidade base limpa os preços; `uq_inventory_items_company_id` (FKs compostas) | 53 |
| Backend | Fornecedor na Entrada (`stock_movements.supplier_id`): valida vínculo e situação, atualiza o preço na mesma transação e o devolve no estorno; origem `purchasing`; `public.py` com `post_purchase_entry` e `reverse_purchase_entry` para o `purchasing` (Onda 2) | 54 |
| Frontend | Opção "conta no CMV" nas telas de grupos: coluna e filtro na lista (`?cmv=`), selo, ajuda e "Tirar do CMV" / "Incluir no CMV" no detalhe (admin, inclusive no Produção) | 51 |
| Backend | Opção "conta no CMV" do grupo de insumo: `inventory_groups.counts_in_cmv` (padrão marcado), `PATCH /groups/{id}/cmv` (admin, também no grupo Produção, com auditoria), campo no `GroupOut` e filtro na lista; `public.py` com `list_cmv_countable_item_ids` e `has_cmv_group` | 50 |
| Backend | Módulo `src/modules/inventory/` (`routers/`, `schemas/`, `services/`, `database/`, `errors.py`, `constants.py`, `normalization.py`, `units.py`, `valuation.py`, `dependencies.py`), rotas em `/api/v1/inventory` com `Cache-Control: no-store` | 01, 02 |
| Backend | `inventory_categories` e `inventory_audit_logs` (somente-inserção: `inventory_block_mutation()` barra `UPDATE`, `DELETE` e `TRUNCATE`) | 01 |
| Backend | Categorias: lista (busca sem acento, `status`, ativas primeiro), `/options`, cadastro, sugeridas (idempotente), renomear, status, excluir; escrita só admin; `item_count` e `409 CATEGORY_IN_USE` | 01, 02 |
| Backend | `inventory_items` (nome e SKU únicos por empresa, unidade base + exibição, mínimo/máximo na base), `inventory_item_packages` (fator na base) e `stock_movements` (livro-razão: `entry_number` identity, `UPDATE`/`TRUNCATE` barrados, `DELETE` só pelo cascade do insumo) | 02 |
| Backend | `POST /items` (admin e estoquista): insumo, embalagens, saldo inicial e auditoria numa transação; quantidades em kg/g/L/ml/un ou embalagem; custo por valor total ou preço unitário | 02 |
| Backend | `GET /items/{item_id}` (todos): saldo, faixa, custo médio (`average_cost`), última compra (`last_purchase_cost`, só informação) e valor do estoque (saldo × custo médio) na unidade de exibição; `null` em R$ para o cozinheiro; embalagens com `in_use` | 02, 09 |
| Backend | `GET /items/similar`: até 5 nomes parecidos por `pg_trgm` (`similarity ≥ 0,4` ou `word_similarity ≥ 0,8`), idêntico primeiro, inativos incluídos | 02 |
| Backend | `GET /items` (todos): lista paginada com saldo, mínimo, nível, custo e valor; busca por nome (sem acento) e SKU; filtros `category_id`, `status` (`active` padrão, `inactive`, `all`) e `stock_level` (com `below_minimum`); `sort=name` ou `sort=stock_level` (gravidade, depois saldo ÷ mínimo); filtro e ordem de nível no SQL | 03 |
| Backend | `GET /items/summary` (todos): `total_stock_value` (ativos e inativos com saldo; `null` para o cozinheiro), `active_items`, `below_minimum` (ativos), `active_categories` | 03 |
| Backend | Ciclo de vida (admin e estoquista): `PATCH /items/{id}` (dados, mínimo/máximo, unidade de exibição na mesma grandeza), `PATCH .../status`, `POST .../base-unit-change` (só recém-criado e ativo: estorno do saldo inicial vigente + novo saldo; embalagens antigas apagadas ou inativadas), `DELETE /items/{id}` (só recém-criado, snapshot completo na auditoria); a troca de regra de valoração saiu (Inventory 09) | 04, 09 |
| Backend | Embalagens: `POST /items/{id}/packages`, `PATCH`, `PATCH .../status`, `DELETE` (só sem uso; `409 PACKAGE_IN_USE` também pela FK); até 20 por insumo; respostas com o `ItemOut` inteiro | 04 |
| Backend | `GET /items/{id}/history` (todos): auditoria do insumo e das embalagens, inclusive excluídas, mais recentes primeiro; `is_newly_created` no `ItemOut` | 04 |
| Backend | Toda escrita de insumo e embalagem trava o insumo (`FOR UPDATE`) antes de ler livro-razão ou embalagens; teste de concorrência real (exclusão × troca de unidade) | 04 |
| Frontend | Feature `features/inventory/`: schemas zod (decimais como string), `service.ts`, filtros na URL (`busca`, `categoria`, `status`, `nivel`, `pagina`), consultas com `inventoryKeys` | 05 |
| Frontend | Tela **Visão Geral de Estoque** em `/estoque` (rota-mãe `estoque` → filha `estoque-visao-geral`, todos os papéis): cards indicadores (valor escondido do cozinheiro), filtros que começam em "Todos os status" e ficam destacados quando em uso, busca com X, tabela no padrão da Equipe com custo abaixo do valor e inativos sem cor, paginação, inativar (com confirmação) e reativar | 05 |
| Frontend | Tela **Categorias de Insumo** em `/estoque/categorias` (só admin): lista com busca, status, insumos e data; diálogo de nova categoria e renomear; inativar, reativar e excluir (com insumos, explica e oferece inativar); "Usar categorias sugeridas" no estado vazio; botão "Categorias" na Visão Geral para o admin | 06 |
| Frontend | Tela **Criar Novo Insumo** em `/estoque/insumos/novo` (admin e estoquista): dados (nomes parecidos com aviso, idêntico bloqueia), categoria com "+ Nova categoria" e sugeridas, estoque inicial em unidade ou embalagem com prévia na base, custo por valor total ou preço, mínimo e máximo, embalagens (até 20, prévia "= 1.200 g no estoque"); régua dos 5 níveis com as faixas do insumo (`StockLevelScale`); estoque, custo e limites bloqueados até escolher a unidade; erros da API no campo certo; diálogo "Insumo cadastrado" e aviso na Visão Geral; botão "Novo Insumo" | 07 |
| Frontend | Tela **Detalhe do insumo** em `/estoque/insumos/:itemId` (todos; o cozinheiro só lê): nível ao lado do nome, três cards (saldo, custo e valor), edição dos dados com só o que mudou (kg ↔ g converte mínimo e máximo na tela), "Custo médio" e a linha "Última compra" (sem regra de valoração desde a Inventory 10), seção "Limites de estoque", embalagens (diálogo, inativar, reativar, excluir as sem uso), menu "Ações" (inativar, reativar, trocar base e excluir só recém-criado) e histórico paginado e legível | 08 |
| Frontend | Página **Trocar unidade base** em `/estoque/insumos/:itemId/unidade-base` (admin e estoquista); nome na Visão Geral como link, "Ver detalhes" no menu da linha (para todos) e "Ver insumo" nos parecidos do cadastro | 08 |
| Backend | Livro-razão com `reason`, `notes`, `actor_name` e `balance_after`; toda gravação por `services/ledger.py`; saldo pela última linha (`LATERAL`); motor de movimentações e estorno em `routers`/`services`/`schemas` `movements` (ver `docs/transactions/SUMMARY.md`) | Transactions 01–04 |
| Core | `DecimalText` (`core/validators`): decimais como string em ponto fixo, número JSON recusado | 02 |
| Backend | `kind` (`raw` · `semi_prepared`) e FC padrão (`correction_factor`, 1,00 a 99,99) no insumo; filtro `kind` na lista e no resumo | 11 |
| Backend | `public.py` para as fichas técnicas; insumo semi-preparado criado e sincronizado pela sub-receita, com nome, status, unidade e embalagens travados (`SEMI_PREPARED_MANAGED_BY_RECIPE`, `SEMI_PREPARED_PURCHASE_NOT_ALLOWED`); exclusão de insumo usado numa ficha → `ITEM_IN_USE` | 12 |
| Frontend | Seletor de tipo na Visão Geral (parâmetro `tipo`), selo "Semi-preparado", campo FC no cadastro e no detalhe, insumo semi-preparado travado com o custo teórico da ficha e o link "Ver ficha técnica", Entrada indisponível no modal | 13 |
| Backend | Modos de conservação (`conservation_modes`, sugeridos, teto do prazo) | 16 |
| Backend | Lotes, porções e alocações dos semi-preparados (`stock_lots`, `stock_lot_portions`, `stock_lot_allocations`); saldo "Sem lote"; PVPS nas saídas | 17 |
| Backend | Separação e devolução (`stock_separations`), perda do separado vencido, sobra com "Etiqueta pendente"; livre = guardado válido − reserva não coberta. **Removida na Stock-Count 22** (código, rotas, `stock_separations` e o estado `separated` das etiquetas), depois de desativada na Operational 09 | 18 |
| Backend | Etiquetas, impressões (`stock_lot_label_prints`), histórico e origem do lote; concorrência dos lotes travada | 19 |
| Frontend | Bloco "Lotes" no detalhe do semi-preparado (com "Sem lote" e esgotados) e "Ver lotes" na Visão Geral filtrada por semi-preparado | 20 |
| Frontend | Leitor só QR pela câmera; "Digitar código" (aba e campo) só para o admin, no app e na contagem; estoquista vê o aviso "Não conseguiu ler?" (com o aparelho fora da mudança, ver as pendências) | 42 |
| Frontend | Estoque do cozinheiro: lista e detalhe só com nome, unidade, categoria e tipo (sem saldo, nível, histórico nem ações); leitura no app como baixa total, sem quantidade, devolução nem sobra; descarte do vencido com justificativa (10 a 500 caracteres); "Declarar perda" sai do Estoque | 41 |
| Grupos | Todo insumo tem um grupo (até 10 por empresa; "Produção" é do sistema) e uma categoria opcional vinculada ao grupo (até 15 por grupo); telas de grupos substituem a de categorias; filtro de grupos, coluna "Grupo" e cards "Filtrado" na Visão Geral; cadastro, edição, histórico e importação com grupo e categoria (nada cria categoria na importação) | 46 a 49 |
| Importação | CSV/XLSX pode deixar mínimo e/ou máximo pendentes. A prévia avisa e a Visão Geral oferece lista filtrada para editar no detalhe. Pendências ficam fora do indicador abaixo do mínimo. | 43 |

## Arquivos principais
- `backend/src/modules/inventory/services/items.py` — `create_item`, `get_item_out`, `build_item_out`, `find_similar`, `list_items`, `get_summary`, `can_view_costs`, helpers de auditoria de insumo e embalagem
- `backend/src/modules/inventory/services/items.py` (ciclo de vida) — `lock_item`, `update_item`, `set_item_status`, `change_base_unit`, `delete_item`, `is_newly_created`
- `backend/src/modules/inventory/services/packages.py` e `services/history.py` — embalagens e histórico
- `backend/src/modules/inventory/services/categories.py` — casos de uso das categorias
- `backend/src/modules/inventory/services/audit.py` — `diff` e `record`
- `backend/src/modules/inventory/units.py` — `base_unit_of`, `is_compatible`, `factor_to_base`, `to_base` (4 casas), `to_display` (3 casas)
- `backend/src/modules/inventory/valuation.py` — `entry_total`, `unit_cost` (8 casas), `moving_average_after`, `replay_average`, `stock_value`, `stock_level`
- `backend/src/modules/inventory/database/repository.py` — consultas por `company_id`; `get_stock_snapshots` em lote, `list_items` (nível em SQL), `list_item_states`, `count_active_categories`, `packages_in_use`, `find_similar_items`, `count_items_by_category`
- `backend/src/modules/inventory/schemas/items.py` — `CreateItemRequest`, `ItemOut`, enums `Unit`, `BaseUnit`, `StockLevel`
- `backend/alembic/versions/1a52fb0fd55f_...` (categorias e auditoria) e `405ad29d39af_...` (`pg_trgm`, insumos, embalagens, livro-razão)
- `backend/tests/modules/inventory/conftest.py` — empresas A e B, papéis, `headers_of`, `make_category`, `make_item`, `make_package`, `add_movement`, `add_balance`, `level_scenario`, `item_payload`, `created_item`, `TO_UNITS`, `audit_rows`, `committed_company` e `purge_company` (testes com `commit` real)

## Como usar / integrar
- Frontend: `formatQuantity`, `formatUnitCost` (`features/inventory/utils.ts`) e `formatMoney`/`formatDecimal` (`shared/utils/decimal.ts`) formatam a partir da string da API. Depois de qualquer escrita, invalidar `inventoryKeys.all`.
- `CategoryFormDialog` (autônomo: salva e emite `saved`/`gone`) e `useSuggestedCategories` (devolve o aviso) servem também ao cadastro de insumo.
- Formulário de insumo: `useItemForm` (`composables/useItemForm.ts`) com um schema de `itemSchemaOf(...regras)` (`schemas/item-form.schema.ts`); as seções `ItemDetailsSection`, `ItemStockSection` e `ItemPackagesSection` recebem o `form`, os erros do servidor e `submitted`. Erro da API → campo do formulário: `toFormField`/`toFeedback` (`useCreateItem.ts`).
- Aviso levado para a Visão Geral: `router.push({ ..., state: { inventoryNotice } })`, lido uma vez por `readInventoryNotice`.
- Escritas do detalhe passam pelo `useItemCache` (`composables/useItem.ts`): `apply(item)` quando a API devolve o insumo (cache direto, listas `refetchType: 'none'`, histórico recarregado), `refresh(id)` para `204` ou estado que mudou, `forget(id)` na exclusão.
- Textos do histórico: `describeHistoryEntry` e `historyBaseUnits` (`history.ts`), funções puras; campo novo no `changes` da auditoria aparece como "{campo} alterado" até ganhar texto.
- Página nova do estoque entra como filha da rota `estoque` (`features/inventory/route.ts`), com `meta.title` para o breadcrumb.
- Outros módulos usam o estoque só pelo `inventory/public.py` (Inventory 12; contrato em `rules/backend-architecture.md` §4). Ele usa do `auth` só `CurrentContext`, `AdminContext`, `SecurityContext`, `CompanyRole`, `require_roles` e `verify_user_password`.
- Escrita de insumo e embalagem: `InventoryWriterContext` (`dependencies.py`).
- Saldo e custo vêm de `repository.get_stock_snapshots` (lote, pela última linha do livro); a resposta se monta com `build_item_out(..., show_costs=can_view_costs(ctx))`.
- Linha nova no livro-razão: sempre por `ledger.append`, com o insumo travado; o motor de movimentações está documentado em `docs/transactions/`.
- Toda escrita auditada chama `audit.record` antes do `commit`, com `item_id` e `entity_name`. Valores do `changes` em string (decimais e UUIDs).
- Ordem do livro-razão: `entry_number`, nunca `created_at` (empata na mesma transação).
- O nível tem duas implementações que precisam concordar: `valuation.stock_level` (Python) e a `severity` do `repository.list_items` (SQL). Mudou uma, mude a outra; o caso 22 de `test_items_list.py` acusa a diferença.
- Testes que esperam erro do banco usam `begin_nested()`. Os triggers levantam `ProgrammingError`.
- Teste com `commit` real: use `committed_company`. A limpeza (`purge_company`) desliga os triggers do log só na própria transação de teste; nunca faça isso no código da aplicação.
- Ordem no tempo dentro de um teste com `db_session`: `now()` empata em toda a transação; compare por id ou use `committed_company`.

## Pendências conhecidas
- Inventory 58 (2026-12-20): navegador e pilha real não verificados (cadastro com fornecedores contra o backend da Inventory 57).
- Inventory 56 (2026-12-19): a API não tem rota de histórico de preço; o cartão mostra só a data e a origem da **última** mudança. A lista completa fica para a Análise de preços (Onda 3). Navegador e pilha real: não verificados.
- Inventory 42 (2026-12-07; Revisões 3 e 4 aplicaram a decisão 168 no servidor):
  - O código digitado é só do admin: `GET /inventory/labels/by-code` com `code` e `GET /inventory/lots/by-code` respondem 403 ao estoquista e ao cozinheiro. O aparelho não tem mais a aba "Digitar código".
  - A Revisão 4 aplicou a mesma guarda no aparelho: `GET /operational/inventory/lots/by-code` sempre 403 e o `code` em `GET /operational/inventory/labels` 403. Resta no frontend o `readByLabel` do aparelho, sem chamador, que passaria a receber 403: remover numa limpeza futura.
  - O texto de câmera negada ou ausente (§11, teste 04) não entrou: o `BaseQrScanner` escreve o próprio texto ("Use Digitar código"), que o estoquista e o aparelho não têm. Precisa de decisão para mudar o componente compartilhado.
  - Frames A02 e B02 (aparelho) e D08, D09, E07b e E10b (app e contagem) ainda mostram a aba para todos; o E10n não foi conferido.
- Inventory 41 (2026-12-07): o aparelho mantém devolução e sobra até a Operational 13, por decisão do usuário (opção B). O "Descartar lote" da tela de Lotes e Validade ainda não manda a justificativa, que o backend exige desde a Inventory 39 (outra sessão). Os frames I01 e I02 só têm a versão do admin: não existe frame do cozinheiro.
- `CreateItemRequest.valuation_method` aceito e ignorado (Inventory 09 D3): remover quando a Inventory 10 estiver em produção.
- Histórico: a unidade base "da época" só considera a página na tela (Inventory 08, Revisão 1). Mesmo `created_at` numa transação desempata por `id` (aleatório) no backend.
- Duplicações pequenas a unificar quando aparecer a terceira: `lostTheRole` (`useCreateItem` e `useItemCache`), as conversões fixas (`ItemPackagesSection` e `ItemPackagesList`) e o watcher de unidade (`AddItemView` e `BaseUnitChangeView`).
- Sem índice GIN para a similaridade (volume por empresa pequeno, Inventory 02 §6.7.4) ; o saldo saiu do `SUM` para o `balance_after` da última linha (Transactions 01).
- A lista `GET /items` não traz os números dos lotes (`unlotted_quantity`, `expired_quantity`): só o detalhe. Se uma tela da lista precisar deles, levar `unlotted_quantity` para a lista.
