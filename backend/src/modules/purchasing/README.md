# `backend/src/modules/purchasing/` — Compras

> Compras do restaurante: a compra (`CP-NNNN`), as linhas, as entregas dos fornecedores, os recebimentos que viram Entradas no estoque e as listas de compra.

## Propósito

O módulo guarda a compra (rascunho, Feito, Concluído ou Cancelado), as linhas com cópia do insumo, do fardo, do fornecedor e do preço de referência, as entregas de cada fornecedor e os recebimentos de cada linha. O **Pedido** (as linhas de um fornecedor dentro da compra) não tem tabela: é derivado na leitura. O estoque e os fornecedores são lidos e escritos só pelo `public.py` do `inventory` (Entrada com origem `purchasing`); o consumo por ciclo vem do `stock_count`. Admin e estoquista entram; o cozinheiro fica de fora (decisão 3). Desde a Purchasing 02 há as rotas da compra e do rascunho (criar, editar, confirmar, descartar, cancelar, listar, detalhe com os Pedidos e a busca de insumo); a entrega por Pedido, o estorno, a correção de valor e o Concluir compra vêm da Purchasing 04, que grava as Entradas pelo `public.py` do `inventory`. A **lista de compra** (Purchasing 10) guarda só um nome, um calendário indicativo (diária, semanal, quinzenal ou mensal) e os insumos que a equipe compra sempre: não gera rascunho nem expira; a leitura mostra por insumo o fornecedor, a última compra, o preço de referência e o aviso (`problem`), e por lista a última compra feita a partir dela.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `public.py` | Contrato público: só `purchasing_replacement`, registrado pelo `main.py` (nenhum módulo consome o `purchasing`) |
| `routers/` | Rotas de `/api/v1/purchasing`: `purchases` (estáticas antes de `/{purchase_id}`), `receipts` (entrega, cancelar recebimento, corrigir, concluir) e `purchase_lists` (listas de compra: listar, cadastrar, detalhe, editar com situação, excluir); a análise de preços é `GET /purchases/{id}/price-analysis` em `purchases` |
| `schemas/` | Corpos de entrada e saída da compra (`purchases`), da entrega (`receipts`), das recomendações das listas de compra (`purchase_lists`) e da análise de preços (`price_analysis`) |
| `services/` | Casos de uso: `purchases` (criar, editar, confirmar, descartar, cancelar), `purchase_reads` (lista, detalhe, Pedidos derivados, contexto de estoque do rascunho, busca de insumo), `purchase_lines` (validação e cópia das linhas), `receipts` (entrega por Pedido, estorno, correção e Concluir compra, tudo ou nada), `recommendations` ("Insumos importantes": regras puras e a leitura, sem quantidade nem valor sugeridos), `pricing` (fornecedor sugerido e preço de referência) `stock_projection` (consumo diário, saldo projetado e cobertura, funções puras), `line_stock` (esses números lidos para uma lista de insumos: rascunho, busca de insumos e itens da lista de compra), `purchase_lists` (cadastrar, editar e excluir a lista), `purchase_list_reads` (lista e detalhe com fornecedor, última compra, preço de referência e `problem`) e `purchase_list_calendar` (calendário indicativo copiado da Contagem, funções puras) e `periods` (dia e mês locais como instantes UTC, funções puras; filtros e cartões da Visão Geral) e `price_analysis` (referência congelada × valor pago da compra Concluída, só leitura) e `item_replacement` (linhas abertas e listas na troca de unidade do insumo, Purchasing 20) |
| `database/` | `model.py` (enums e as sete tabelas: `purchases`, `purchase_items`, `purchase_deliveries`, `purchase_receipts`, `purchase_counters`, `purchase_lists`, `purchase_list_items`; a compra guarda a origem `source_list_id` e a cópia do nome) e `repository.py` (contador `next_code_number`, leituras e escritas), sem `commit` |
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
