# `backend/src/modules/inventory/` — Estoque, livro-razão, lotes e separação

> Insumos, categorias, movimentações, lotes, separação e etiquetas, com custo médio único.

## Propósito

Também abriga o motor de movimentações (`transactions`): o livro-razão é gravado só por `services/ledger.py`. O `public.py` expõe a leitura de insumos, reservas e lançamentos para `recipes`, `production`, `operational` e `sales`. As regras de unidade e custo são funções puras, sem banco.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `public.py` | Contrato público: unidades, leitura e criação de insumos, reservas e lançamentos de documentos de outros módulos |
| `routers/` | Rotas por assunto: `categories`, `conservation_modes`, `items`, `lots`, `movements`, `packages` e `separations` |
| `schemas/` | Corpos de entrada e saída, um arquivo por assunto (inclui `history` e `labels`) |
| `services/` | Casos de uso. `ledger.py` é o único ponto de gravação do livro-razão; `contract.py`, `stock_items.py`, `reservations.py`, `production_ledger.py`, `sales_ledger.py`, `resale.py` e `semi_prepared.py` sustentam o `public.py` |
| `database/` | Models (categorias, insumos, embalagens, movimentações, reservas, modos de conservação, lotes, porções, alocações, separações e impressões de etiqueta) e o repository |
| `dependencies.py` | `InventoryWriterContext`: quem cadastra e edita (admin e estoquista) |
| `errors.py` | Fábricas dos erros do módulo |
| `constants.py` | Limites e valores fixos |
| `normalization.py` | `clean_name` e `normalize_name`, compartilhados por categorias e insumos |
| `units.py` | Unidades de medida e conversão para a unidade base |
| `valuation.py` | Arredondamento, custo médio e nível de estoque: funções puras, sem banco |
| `thresholds.py` | `InventoryThresholds` e `load_thresholds`: estoque crítico e "vence em breve" da empresa, lidos do `settings` uma vez por caso de uso (`load_thresholds_cached`: uma vez por transação, nas gravações) |
| `notifications.py` | Avisos de estoque (cruzamento do mínimo e do crítico, emitidos pelo `ledger`) e a fonte de varredura dos lotes (`lots_notification_source`), com os textos |

## Dependências

- Camadas: `router → service → repository → model` ([regras do backend](../../../../.agent/rules/backend-architecture.md)).
- Usa `src/core` (envelopes, erros, sessão do banco, mixins de model).
- Depende de `auth` (via `auth.public`) e de `settings` (via `settings.public`: parâmetros operacionais, Inventory 27, e entrega das notificações, Inventory 28).
- Quem usa, por `public.py`: `recipes`, `production`, `operational` e `sales`.
- Outros módulos só entram por `public.py` (verificado por `backend/tests/test_architecture.py`).

## Testes

`backend/tests/modules/inventory/`. Rodar: `cd backend && uv run pytest tests/modules/inventory`.

## Docs e specs

- [`inventory/SUMMARY.md`](../../../../.agent/docs/inventory/SUMMARY.md): estado atual do que está pronto
- [`transactions/SUMMARY.md`](../../../../.agent/docs/transactions/SUMMARY.md): estado atual do que está pronto
- [`specs/inventory/`](../../../../.agent/specs/inventory/README.md): índice e ordem das specs
- [`specs/transactions/`](../../../../.agent/specs/transactions/README.md): índice e ordem das specs
- [Contrato da API](../../../../.agent/rules/api-contract.md): rotas, status, envelope e erros
