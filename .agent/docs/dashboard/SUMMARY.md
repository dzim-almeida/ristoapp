# Dashboard — Resumo da implementação

_Última atualização: 2026-12-31 (lote 4, revisão de UX e UI)_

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
| Frontend | Base das telas (dados, formatos, cores) e o campo do período, guardado no endereço, com meses, anos e Personalizado | 07 e 08 |
| Frontend | `/painel`: quatro números, avisos do período e das vendas, estados sem dado e "Estoque contado", em lista e em mapa | 09 |
| Frontend | "Onde foi gasto": CMV por caminho e perdas por causa | 10 |
| Frontend | "O que pesou": grupos e insumos com a conta de cada um, e o gráfico de pratos | 11 e 12 |
| Frontend | "Por que encareceu": preço dos insumos, fornecedores e pago acima do menor preço | 13 |
| Frontend | "Como evoluiu": resultado de cada ciclo, em linhas ou barras, e a tabela | 14 |
| Frontend | Páginas `/painel/insumos`, `/painel/pratos`, `/painel/precos` e `/painel/fornecedores` | 15 |
| UX e UI | 21 ajustes do lote 4, da revisão aprovada pelo usuário ([itens](./REVISAO-UX-LOTE-4.md) §6) | 05 e 08 a 15 |
| Navegação | Cada perfil começa na sua tela: admin em Painel, estoquista em Estoque, cozinheiro em Produções | NAV-03 |

## Arquivos principais
- `backend/src/modules/dashboard/`: o [README da pasta](../../../backend/src/modules/dashboard/README.md) diz o que há em cada arquivo.
- `backend/tests/modules/dashboard/november_world.py`: o restaurante do exemplo.
- `frontend/src/features/dashboard/`: o [README da pasta](../../../frontend/src/features/dashboard/README.md). Os stories "Dashboard" mostram cada tela do Figma sem backend.

## Como usar / integrar
- Toda rota recebe os mesmos parâmetros de período (Dashboard 01 §4.2). De onde vem cada dado da tela: [índice das specs](../../specs/dashboard/README.md).
- O módulo não refaz conta de outro: os números vêm do `public.py` de quem é dono deles. Ninguém importa o `dashboard`.
- A tela não soma nem calcula: percentuais, totais e "Outros" vêm da API.
- Link para o Painel: rota `painel`, com o período na query (`periodo=mes&mes=2026-11`).
- A comparação com vendas está ligada desde a Stock-Count 62. Com ela desligada de novo, ou sem nenhum lançamento, a resposta tem o mesmo formato, na forma "Sem vendas".

## Pendências conhecidas
- O que ficou fora do lote 4 (item 22 e §2) e o que foi visto sem corrigir: [`REVISAO-UX-LOTE-4.md`](./REVISAO-UX-LOTE-4.md) §1, §2 e §6.
- Dashboard 15 §9.1: o que o fechamento do lote não verificou no navegador.
- O total de novembro no "gasto acima do previsto" é 9,8%; a tela 3 do Figma mostra 9,7%, montado com valores já arredondados.
