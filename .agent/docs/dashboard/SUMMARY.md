# Dashboard — Resumo da implementação

_Última atualização: 2026-12-31 (Stock-Count 62, fim do lote 2)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Backend | Módulo só de leitura, do Admin. `GET /dashboard/periods`: as opções do campo de período, o período escolhido e os ciclos que ficaram fora | 01 |
| Backend | `GET /dashboard/cmv`: números do topo, estoque contado, caminho do CMV, perdas por causa, grupos, vendas do período e resultado por ciclo | 02 |
| Backend | `GET /dashboard/items`: insumos do período ou de um grupo, paginados | 03 |
| Backend | `GET /dashboard/dishes/chart` e `GET /dashboard/dishes`: custo, CMV % e quantidade vendida dos pratos | 04 |
| Backend | `GET /dashboard/purchases`, `/prices` e `/suppliers`: preço dos insumos, fornecedores e pago acima do menor preço | 05 |
| Testes | O novembro do exemplo aprovado, número a número, com e sem vendas (`test_dashboard_november.py`) | 06 |
| Dados | Leituras novas nos outros módulos: Stock-Count 70 a 72, Inventory 71 e 72, Sales 44 e Tech-spec 39 (lote 2); Tech-spec 24, Sales 23 e 24, Inventory 66 e 67 e Production 27 (lote 1) | — |

## Arquivos principais
- `backend/src/modules/dashboard/`: o [README da pasta](../../../backend/src/modules/dashboard/README.md) diz o que há em cada arquivo.
- `backend/tests/modules/dashboard/november_world.py`: o restaurante do exemplo.

## Como usar / integrar
- Toda rota recebe os mesmos parâmetros de período (Dashboard 01 §4.2). De onde vem cada dado da tela: [índice das specs](../../specs/dashboard/README.md).
- O módulo não refaz conta de outro: os números vêm do `public.py` de quem é dono deles. Ninguém importa o `dashboard`.
- A comparação com vendas está ligada desde a Stock-Count 62. Com ela desligada de novo, ou sem nenhum lançamento, a resposta tem o mesmo formato, na forma "Sem vendas".

## Pendências conhecidas
- **Lote 3:** as telas. `/painel` ainda mostra a tela provisória (NAV-01).
- **Decisão D:** o que o admin faz com as vendas lançadas pela conta antiga ([Stock-Count 62](../../specs/stock-count/completed/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md) §6.4).
- O total de novembro no "gasto acima do previsto" é 9,8%; a tela 3 do Figma mostra 9,7%, montado com valores já arredondados.
