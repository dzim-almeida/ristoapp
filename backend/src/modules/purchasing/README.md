# `backend/src/modules/purchasing/` — Compras

> Compras do restaurante: a compra (`CP-NNNN`), as linhas, as entregas dos fornecedores e os recebimentos que viram Entradas no estoque.

## Propósito

O módulo guarda a compra (rascunho, Feito, Concluído ou Cancelado), as linhas com cópia do insumo, da embalagem, do fornecedor e do preço de referência, as entregas de cada fornecedor e os recebimentos de cada linha. O **Pedido** (as linhas de um fornecedor dentro da compra) não tem tabela: é derivado na leitura. O estoque e os fornecedores são lidos e escritos só pelo `public.py` do `inventory` (Entrada com origem `purchasing`); o consumo por ciclo vem do `stock_count`. Admin e estoquista entram; o cozinheiro fica de fora (decisão 3). Desde a Purchasing 02 há as rotas da compra e do rascunho (criar, editar, confirmar, descartar, cancelar, listar, detalhe com os Pedidos e a busca de insumo); a entrega por Pedido, o estorno, a correção de valor e o Concluir compra vêm da Purchasing 04, que grava as Entradas pelo `public.py` do `inventory`.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `public.py` | Contrato público (vazio: nenhum módulo consome o `purchasing`) |
| `routers/` | Rotas de `/api/v1/purchasing`: `purchases` (estáticas antes de `/{purchase_id}`) e `receipts` (entrega, cancelar recebimento, corrigir, concluir) |
| `schemas/` | Corpos de entrada e saída da compra (`purchases`) |
| `services/` | Casos de uso: `purchases` (criar, editar, confirmar, descartar, cancelar), `purchase_reads` (lista, detalhe, Pedidos derivados, contexto de estoque do rascunho, busca de insumo), `purchase_lines` (validação e cópia das linhas), `receipts` (entrega por Pedido, estorno, correção e Concluir compra, tudo ou nada), `recommendations` ("Insumos importantes": regras puras e a leitura, sem quantidade nem valor sugeridos), `pricing` (fornecedor sugerido e preço de referência) e `stock_projection` (consumo diário, saldo projetado e cobertura, funções puras) |
| `database/` | `model.py` (enums e as cinco tabelas: `purchases`, `purchase_items`, `purchase_deliveries`, `purchase_receipts`, `purchase_counters`) e `repository.py` (contador `next_code_number`), sem `commit` |
| `dependencies.py` | Papéis do módulo (`PurchasingContext`: admin e estoquista) |
| `errors.py` | Fábricas dos erros do módulo |
| `constants.py` | Limites, `format_code` (`CP-NNNN`) |
| `__init__.py` | Marca o pacote |

## Dependências

- Camadas: `router → service → repository → model` ([regras do backend](../../../../.agent/rules/backend-architecture.md)).
- Usa `src/core` (envelopes, erros, sessão do banco, mixins de model).
- Depende de `auth`, `inventory` e `stock_count`, sempre por `public.py`; as chaves estrangeiras para as tabelas do `inventory` vão por nome, sem importar o model.
- Quem usa, por `public.py`: nenhum módulo.

## Testes

`backend/tests/modules/purchasing/`. Rodar: `cd backend && uv run pytest tests/modules/purchasing`.

## Docs e specs

- [`purchasing/ACORDO.md`](../../../../.agent/docs/purchasing/ACORDO.md): decisões do módulo
- [`specs/purchasing/`](../../../../.agent/specs/purchasing/README.md): índice, ordem e roteiros das specs
- [Contrato da API](../../../../.agent/rules/api-contract.md): rotas, status, envelope e erros
