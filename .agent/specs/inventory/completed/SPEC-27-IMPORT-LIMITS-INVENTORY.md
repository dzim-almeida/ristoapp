# Inventory 27 — Limites pendentes na importação

| Campo | Valor |
|---|---|
| Status | Concluída (2026-12-08) |
| Camada | Backend e frontend |
| Dependências | Importação de insumos, Inventory 03 e 08 |

## Objetivo e escopo

Importar linhas com mínimo e/ou máximo ausente. Preservar o valor fornecido. Mostrar aviso na prévia e oferecer revisão no Estoque após a confirmação. O cadastro manual segue exigindo os dois limites.

## Arquivos afetados

- Backend: migration Alembic, Inventory (schemas, model, repository, valuation, importação, itens e contrato de consulta a itens). Consumo do contrato em Vendas (prévia, confirmação e schemas).
- Frontend: Estoque (importação, resumo, filtro, tabela e detalhe), e consumidores do nível de estoque em Vendas e Receitas.

## Contrato e aceite

- Prévia e confirmação validam colunas ausentes e células vazias como limites pendentes, mantendo erros de valores inválidos e do par invertido.
- A prévia identifica pendências. A confirmação grava apenas linhas válidas selecionadas.
- A lista aceita `stock_level=pending_limits` e o resumo informa `pending_limits`. As pendências ficam fora das faixas de estoque e do total abaixo do mínimo.
- A visão geral mostra aviso com acesso à lista filtrada. A seção existente no detalhe permite completar os dois limites.
- Vendas e Receitas aceitam o novo estado das faixas de estoque.
