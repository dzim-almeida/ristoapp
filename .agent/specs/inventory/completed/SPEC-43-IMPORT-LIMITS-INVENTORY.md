# Inventory 43 — Limites pendentes na importação

| Campo | Valor |
|---|---|
| Status | Concluída (2026-12-08) |
| Camada | Backend e frontend |
| Dependências | Importação de insumos, Inventory 03 e 08 |

> **Revisão (2026-12-12) — Inventory 49:** a importação lê a coluna "Grupo" (obrigatória) e "Categoria" (opcional, já vinculada ao grupo); sai o "Criar categoria" e o "Reativar categoria", e o erro de grupo ou de categoria mostra o texto da API com o link "Abrir Grupos" só para o administrador. Ver [Inventory 49](./SPEC-49-FRONT-ITEM-GROUP-FIELDS-INVENTORY.md).

> **Revisão 1 (2026-12-10):** renumerada de Inventory 27 para 43 no merge da `develop` na `feat/count-and-label`: o número 27 já era das leituras para contagens ([`SPEC-27-STOCK-COUNT-READS-INVENTORY.md`](./SPEC-27-STOCK-COUNT-READS-INVENTORY.md)). No mesmo merge, `is_below_minimum` (`valuation.py`) passou a aceitar mínimo pendente: insumo com limites pendentes nunca fica abaixo do mínimo, o que mantém o critério desta spec junto com o F12 da contagem.

> **Revisão 2 (2026-12-12) — Inventory 48:** o link "Reativar categoria" da importação aponta para `/estoque/grupos`; a Inventory 49 reescreve o bloco. Ver [Inventory 48](./SPEC-48-FRONT-ITEM-GROUPS-INVENTORY.md).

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
