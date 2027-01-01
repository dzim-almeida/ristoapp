# `backend/src/modules/inventory/` — Estoque, livro-razão, lotes e separação

> Insumos, categorias, movimentações, lotes, separação e etiquetas, com custo médio único.

## Propósito

Também abriga o motor de movimentações (`transactions`): o livro-razão é gravado só por `services/ledger.py`. O `public.py` expõe a leitura de insumos e lançamentos para `recipes`, `production`, `operational` e `sales`. As regras de unidade e custo são funções puras, sem banco.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `public.py` | Contrato público: unidades, leitura e criação de insumos e lançamentos de documentos de outros módulos |
| `routers/` | Rotas por assunto: `categories`, `groups` (grupos de insumo e vínculos de categoria, Inventory 46), `conservation_modes`, `items`, `label_uses`, `lots` (inclui a perda do lote), `movements` e `packages` (a separação saiu na Stock-Count 22; a perda declarada e "Minhas movimentações" saíram na Inventory 39) `suppliers` (fornecedores e a gravação única do Editar, Inventory 52). |
| `schemas/` | Corpos de entrada e saída, um arquivo por assunto (inclui `history`, `labels` e `unit_change`) `suppliers` (fornecedor e vendedor). |
| `services/` | Casos de uso (`loss_reads.py`: perdas por causa e intervalo de datas, para o Painel, Inventory 71; `catalog.py`: todos os insumos e todos os modos de conservação da empresa numa consulta cada, para a importação de fichas, Inventory 68; `cost_adjustment.py`: ajuste manual do custo médio, Inventory 60; `compensation.py`: linha que fecha o valor de um estorno feito depois de um ajuste de custo, Transactions 25; `replacement.py`: insumo novo no lugar do que trocou de unidade, e o contrato dos outros módulos; `references.py`: trava de quem grava algo que aponta para um insumo, Inventory 62; `unit_change.py`: prévia e confirmação da troca de unidade, Inventory 63; `groups.py`: grupos de insumo, limites e grupo de sistema Preparos; `items.py`: cadastro com grupo obrigatório e categoria do grupo). `ledger.py` é o único ponto de gravação do livro-razão; `contract.py`, `stock_items.py`, `count_ledger.py` e `count_reads.py` (contagens; insumos e grupos que contam no CMV, grupo de cada insumo, insumos contáveis e referências por grupo de insumo), `declared_losses.py` (perda declarada do insumo, que grava `waste` no livro, perda de uma OP e perdas de um documento cancelado), `label_uses.py` (leitura, devolução e sobra), `production_output.py` (conclusão da OP), `resale.py` e `semi_prepared.py` sustentam o `public.py` `suppliers.py`: fornecedores e vendedores; `purchase_ledger.py`: Entrada e estorno de compras do contrato (Inventory 54); `purchase_reads.py`: leituras para o `purchasing` (vínculos de fornecedor, última compra e resumo do fornecedor, Inventory 55) e para o Painel (compras por insumo e fornecedor e última compra de cada fornecedor, Inventory 67); `supplier_bridge.py`: única porta do resto do `inventory` para fornecedor (teste de arquitetura, Inventory 52). |
| `database/` | Models (categorias, grupos de insumo e vínculos grupo ↔ categoria, insumos, fardos, movimentações, modos de conservação, lotes, porções, alocações, impressões e leituras de etiqueta e perdas declaradas) e o repository `supplier_model.py` e `supplier_repository.py`: fornecedores, vendedores, vínculos e histórico de preço (tabelas `suppliers`, `supplier_vendors`, `supplier_items` e `supplier_price_history`). |
| `dependencies.py` | `InventoryWriterContext`: quem cadastra e edita (admin e estoquista) |
| `errors.py` | Fábricas dos erros do módulo |
| `constants.py` | Limites e valores fixos |
| `conversion.py` | Proporção exata entre duas unidades-base (`UnitConversion`) e a cadeia de insumos trocados (`ItemLineage`), puras (Inventory 62) |
| `normalization.py` | `clean_name` e `normalize_name`, compartilhados por categorias e insumos |
| `units.py` | Unidades de medida e conversão para a unidade base |
| `valuation.py` | Arredondamento, custo médio e nível de estoque: funções puras, sem banco |

## Dependências

- Camadas: `router → service → repository → model` ([regras do backend](../../../../.agent/rules/backend-architecture.md)).
- Usa `src/core` (envelopes, erros, sessão do banco, mixins de model).
- Depende só de `auth` (via `auth.public`).
- Quem usa, por `public.py`: `recipes`, `production`, `operational`, `sales`, `stock_count`, `purchasing` e `dashboard`.
- Outros módulos só entram por `public.py` (verificado por `backend/tests/test_architecture.py`).

## Testes

`backend/tests/modules/inventory/`. Rodar: `cd backend && uv run pytest tests/modules/inventory`.

## Docs e specs

- [`inventory/SUMMARY.md`](../../../../.agent/docs/inventory/SUMMARY.md): estado atual do que está pronto
- [`transactions/SUMMARY.md`](../../../../.agent/docs/transactions/SUMMARY.md): estado atual do que está pronto
- [`specs/inventory/`](../../../../.agent/specs/inventory/README.md): índice e ordem das specs
- [`specs/transactions/`](../../../../.agent/specs/transactions/README.md): índice e ordem das specs
- [Contrato da API](../../../../.agent/rules/api-contract.md): rotas, status, envelope e erros
