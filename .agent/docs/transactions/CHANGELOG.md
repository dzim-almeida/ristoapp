# Transactions — Histórico de alterações

## 2026-10-13 — Transactions 07 Diálogo "Estornar lançamento"
**Módulos afetados:** movements (frontend)
### Adicionado
- `ReversalDialog` (`BaseDialog` `md`): resumo do original, efeito no saldo atual ("O saldo de Filé mignon passa de 35,5 kg para 45,5 kg." ou o aviso de saldo insuficiente, que bloqueia o confirmar), justificativa com contador (10 a 500), "Sua senha", aviso de que o original fica no histórico e "Confirmar estorno".
- "Estornar" no menu da linha e no rodapé do painel de detalhes, só para admin e em lançamento estornável; abrir pelo painel fecha o painel antes.
- `useReverseMovement` (sem a senha no cache da mutação) e `toReversalFeedback`: "Senha incorreta." no campo (senha limpa e com foco, justificativa mantida), saldo insuficiente com "Corrija com um ajuste.", insumo inativo, rede; "já estornado" ou "não existe mais" fecham o diálogo e recarregam a lista; avisos na página ("Estorno de MV-… registrado.").
- `schemas/reversal-form.schema.ts`, `service.reverseMovement`, story do diálogo.
### Testes
- Casos 01 a 13 (e o caso 10 também no diálogo). `vue-tsc` e `eslint` sem erros; Vitest com 994 testes verdes.

## 2026-10-13 — Transactions 06 Modal "Nova Movimentação"
**Módulos afetados:** movements (frontend), components (`addDecimal` em `shared/utils/decimal.ts`)
### Adicionado
- Botão "Nova Movimentação" (admin e estoquista) e o painel `MovementDrawer` (`BaseDrawer` `panel`): tipo em quatro cartões, insumo por `BaseCombobox` (só ativos, "Nome · SKU", a partir de 2 letras), quadro com saldo, custo médio e última compra, direção do Ajuste, unidade da grandeza do insumo, quantidade com prévia do novo saldo e "Tudo" nas baixas, custo conforme o tipo (preço ou valor total na Entrada; preço pré-preenchido com o custo médio no Ajuste para acrescentar; valor da baixa só de leitura), aviso de preço acima de 50% da última compra, motivo, observações, responsável e o aviso de imutabilidade.
- Erros da API no lugar certo (quantidade, unidade, custo, motivo; alerta para insumo inativo ou excluído, acesso mudado e rede) e aviso de sucesso na página ("Entrada de 15 kg de Filé mignon registrada."); depois de lançar, invalida `['inventory']`.
- `schemas/movement-form.schema.ts`, composables `useMovementForm`, `useCreateMovement`, `useItemSearch`, `useMovementItem`; service com `searchItems`, `getItem`, `createMovement`; `utils` com `toUnit`, `unitRatio`, `priceDeviation`, `createdNotice`; `shared/utils/decimal.ts` com `addDecimal`.
- Story do painel (Entrada, Saída com saldo insuficiente, Ajuste).
### Testes
- Casos 01 a 20 e dois testes do painel com o fluxo inteiro (envio da Entrada; erro do motivo na Perda). `vue-tsc` e `eslint` sem erros; Vitest com 979 testes verdes.
### Não verificado
- Navegador (os quatro tipos), teclado do painel e axe da story: na verificação final da série.

## 2026-10-13 — Transactions 05 Página de Movimentações (`/movimentacoes`)
**Módulos afetados:** movements (frontend), nav (rota), components (`BaseDateRangePicker` com `label`)
### Adicionado
- Feature `movements`: schemas próprios (`movement.schema.ts`, `filters.schema.ts`), tipos, constantes (`movementsKeys` começando com `'inventory'`), `utils.ts` (`periodRange` no fuso do navegador com fim exclusivo, cópia do `formatDateTime`, formatação de quantidade com sinal e de valores), `service.ts` (lista, cards e opções de categoria) e os composables `useMovementsFilters` (filtros na URL: `busca`, `tipo`, `categoria`, `periodo`, `de`, `ate`, `pagina`), `useMovements`, `useMovementsSummary`, `useCategoryOptions`.
- `MovementsView`: cabeçalho, quatro cards do período, barra de filtros com contagem, "Histórico de movimentações" (`BaseTable` com código/data, insumo/categoria, selo do tipo e "Estornado", quantidade com sinal e cor, valor e custo por unidade, usuário, motivo cortado com `title`, menu "Ver detalhes"), paginação, card "Como realizar um estorno?" e o painel "Detalhes do lançamento" (`BaseDrawer` `panel`).
- Story da view (admin e estoquista) com dados de exemplo.
### Alterado
- Rota `movimentacoes` com `meta.roles` admin e estoquista: o item some do menu do cozinheiro e a URL leva ao acesso negado.
- `router.test.ts`: o caso 17 do NAV-01 abre `/compras`.
### Testes
- Casos 01 a 18 e o painel aberto pelo menu da linha; `vue-tsc` e `eslint` sem erros; Vitest com 954 testes verdes.
### Não verificado
- Navegador (admin, estoquista e cozinheiro) e axe da story: na verificação final da série.

## 2026-10-13 — Transactions 04 Estorno de lançamento
**Módulos afetados:** inventory (backend), auth (consumo de `verify_user_password`)
### Adicionado
- `POST /api/v1/inventory/movements/{movement_id}/reversal` (só admin): senha do próprio admin (conferida antes da trava; errada → `422 INVALID_PASSWORD` no campo `password`, nada gravado, log `inventory_reversal_password_rejected` sem a senha) e justificativa de 10 a 500 caracteres. Grava a linha `reversal` com sinal contrário e o mesmo `unit_cost`, uma vez por lançamento (checagem com o insumo travado e índice único; corrida perdida → `409 MOVEMENT_ALREADY_REVERSED`).
- `valuation.replay_average` e `ReplayLine`: custo médio como se o lançamento estornado nunca tivesse existido, pulando estornos e pares já estornados.
- Erros `MOVEMENT_NOT_FOUND`, `MOVEMENT_NOT_REVERSIBLE` (saldo inicial e estorno), `MOVEMENT_ALREADY_REVERSED`, `INVALID_PASSWORD`; `insufficient_stock` com `field` opcional (sem campo no estorno).
- `repository.get_movement`, `is_reversed`, `ledger_for_replay`; `REVERSAL_REASON_MIN_LENGTH`; fixture `admin_password`.
### Testes
- `test_movements_reversal.py` (casos 01 a 20, inclusive o exemplo do erro de digitação: custo volta a R$ 89,90/kg, Σ do livro R$ 1.185,42 e valor do estoque R$ 3.191,45), `test_valuation.py` (casos 21 a 24) e `test_movements_reversal_concurrency.py` (caso 25). Suíte do backend (`TEST_DB=local`): 857 testes verdes.
### Verificado
- Teste descartável: sem a trava e sem a checagem "já estornado", o índice único parcial sozinho barra o segundo estorno simultâneo (`201` + `409`, uma linha).

## 2026-10-13 — Transactions 03 Histórico de movimentações e cards
**Módulos afetados:** inventory (backend: router, schemas, serviço, repositório)
### Adicionado
- `GET /api/v1/inventory/movements` (admin e estoquista): paginado, mais recente primeiro (`entry_number`), filtros `movement_type` (os seis tipos), `category_id`, `item_id`, `created_from` (inclusive) e `created_to` (exclusivo) com fuso, e `search` por `OR` no nome do insumo (sem acento), SKU, `actor_name` e prefixo do código (4 a 8 hexadecimais, com ou sem `MV-`).
- `GET /api/v1/inventory/movements/summary` (admin e estoquista): `purchases_value`, `production_use_value`, `waste_value` líquidos de estorno (o estorno conta na data dele, no tipo do original) e `reversals_count` sem os estornos da troca de unidade base; ajustes fora.
- `repository.list_ledger`, `repository.summary_totals`, `CODE_TERM`; schemas `MovementPeriod`, `ListMovementsQuery`, `MovementsSummaryQuery`, `MovementsSummaryOut`.
### Testes
- `test_movements_list.py` (casos 01 a 16 e o número fixo de consultas por página) e `test_movements_summary.py` (casos 17 a 23). Suíte do backend (`TEST_DB=local`): 828 testes verdes.
### Limitações registradas
- Busca no `actor_name` sem tirar acento (D6) e sem índice (D7; melhoria futura: `pg_trgm`).

## 2026-10-13 — Transactions 02 Lançar movimentação (`POST /movements`)
**Módulos afetados:** inventory (backend: router, schemas, serviço, repositório, erros, unidades), `main.py`
### Adicionado
- `POST /api/v1/inventory/movements` (admin e estoquista): Entrada (`purchase`, custo por valor total ou preço), Saída (`production_use`), Perda (`waste`) e Ajuste (`stock_adjustment`, `increase` com preço ou `decrease`), com o insumo travado até o `commit`. Baixas gravam o custo médio do momento e não mudam a média; Entrada e Ajuste para acrescentar atualizam a média.
- `schemas/movements.py` (requests discriminados por `movement_type`, quantidade inteira em g e ml, `MovementOut`), `services/movements.py` (`create_movement`, `build_movement_outs` em lote, `get_movement_out`, `movement_code`), `routers/movements.py`.
- Erro `409 INSUFFICIENT_STOCK` com `field: "quantity"` e o saldo disponível na mensagem ("Saldo insuficiente. Disponível: 45,5 kg."); `units.format_quantity` e `units.unit_label`.
- Constantes `MOVEMENT_REASON_MIN_LENGTH`, `MOVEMENT_REASON_TYPED_MAX_LENGTH`, `MOVEMENT_CODE_LENGTH`, `REVERSIBLE_TYPES`.
### Decisões
- O corpo é validado numa dependência do router com `TypeAdapter`, que tira a tag do tipo do caminho do erro (`unit_price`, não `stock_adjustment.unit_price`), como pedem os casos e o mapa de campos da tela (revisão 2 da spec).
### Testes
- `test_movements_create.py` (casos 01 a 24) e `test_movements_concurrency.py` (caso 25, sessões reais e pausa de 0,2 s depois da leitura do saldo). Provado uma vez que o caso 25 falha sem a trava (`[201, 201]`). Suíte do backend (`TEST_DB=local`): 797 testes verdes.

## 2026-10-13 — Transactions 01 Livro-razão: colunas novas, saldo corrente e índices
**Módulos afetados:** inventory (backend: model, repositório, serviço de insumos)
### Adicionado
- Migração `04a352bde6ae`: `reason` (500), `notes` (1.000), `actor_name` (150) e `balance_after` em `stock_movements`; preenchimento das linhas existentes com só o gatilho `stock_movements_no_update` desligado na transação, conferência soma = último `balance_after` por insumo (aborta se divergir), `CHECK balance_after >= 0`, índice único parcial `uq_stock_movements_reversal_of_id` e índice `ix_stock_movements_company_created`.
- `services/ledger.py`: `append` é o único ponto de gravação no livro-razão (empresa, autor, nome da época e `balance_after`).
- `repository.latest_line` e `LedgerLine`; constantes `MOVEMENT_REASON_MAX_LENGTH`, `MOVEMENT_NOTES_MAX_LENGTH`, `ACTOR_NAME_MAX_LENGTH`.
### Alterado
- `get_stock_snapshots` e `list_items` leem saldo e custo médio da última linha por `LATERAL` sobre `(item_id, entry_number)`, sem somar o livro da empresa.
- Saldo inicial (cadastro e troca de unidade base) e o estorno da troca gravam por `ledger.append`; o custo médio do saldo inicial usa o saldo anterior real.
- Fixture `add_movement` calcula `balance_after` e preenche `actor_name`.
### Testes
- `test_ledger.py` (casos 01 a 08) e `test_ledger_guards.py` (caso 09: nenhum `DISABLE TRIGGER` em `backend/src/`). Suíte do backend (`TEST_DB=local`): 764 testes verdes, sem mudar resultados esperados do `inventory`.
### Verificado
- Teste descartável antes da spec (§6.1), no banco do compose, numa transação desfeita: com linhas de duas empresas, o `BACKFILL` passa com o gatilho de `UPDATE` desligado, a soma corrida fica certa por insumo e, depois do `ENABLE`, um `UPDATE` falha com "append-only table".
- Migração no banco do compose com três linhas em dois insumos: `upgrade` preencheu `balance_after` (45.500; 10.000 e 12.000) e `actor_name`; `UPDATE` recusado depois; `downgrade -1` e `upgrade` limpos; `alembic check` sem diferença.
