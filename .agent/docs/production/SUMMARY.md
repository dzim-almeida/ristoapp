# Production — Resumo da implementação

_Última atualização: 2026-12-27 (Production 27: preparo usado em outro preparo, para o Painel); 2026-12-23 (Production 26: ordens pendentes na troca de unidade do insumo); 2026-12-07 (Production 23: check "etiqueta lida", perda pelo lote, descarte com justificativa e estorno da leitura no frontend); 2026-12-04 (Stock-Count 22: o contrato antigo da OP, a reserva e a separação removidos); 2026-11-10 (revisão de estoque, fichas e produções: Production 11 a 15); 2026-11-06 (parte 3: lotes, validade e etiquetas; verificação final V1 a V12 feita); 2026-10-30 (filtros de período e categoria); 2026-10-29 (série do `production`: Inventory 14–15, Transactions 11–12, Tech-spec 09, Production 01–06)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Backend | Reservas de saldo e saldo livre no estoque (removidas na Production 20 e na Stock-Count 22) | Inventory 14 |
| Backend | Tipo `production_output`, origem e referência da OP no livro-razão, estorno recusado, filtro de origem | Transactions 11 |
| Backend | `recipes/public.py` com a ficha para a OP e o custo teórico dos insumos | Tech-spec 09 |
| Backend | Módulo `production`: prévia e abertura em lote (`OP-AAAA-NNN`), concluir com custo real, cancelar sem uso, registrar perda, lista, cards e detalhe | Production 01–03 |
| Frontend | Menu "Produções", Visão Geral, Nova Produção, detalhe da OP com os diálogos | Production 04–06 |
| Backend + Frontend | Filtros de categoria (atual da ficha) e período da abertura na Visão Geral | Production 03–04, Revisão 2 |
| Frontend | Reservado e livre no detalhe do insumo; movimentações com a produção | Inventory 15, Transactions 12 |
| Backend | OP com validade copiada da ficha, separação dos semi-preparados antes de concluir, lote na conclusão (porcionamento, menor prazo, "Origem sem lote") | Production 07 |
| Frontend | Abas da Produção, "Lotes e Validade", detalhe do lote (etiquetas, impressão, descarte), link do QR `/l/:lotId` e alertas da Visão Geral | Production 08 |
| Frontend | Página "Separação" e modal "Separar insumo" (QR, código, sem lote), devolução e etiqueta da sobra | Production 09 |
| Frontend | Conclusão com modo, porcionamento e separados; prévia das etiquetas; validade e lote no detalhe da OP; "Sem validade" na Nova Produção | Production 10 |
| Frontend | Concluir com o check "etiqueta lida" (semi na ficha), sem leitura dentro da OP; perda pelo lote; "Descartar vencido" com justificativa; "Estornar leitura" do admin; cozinheiro do app só consulta | Production 23 |
| Backend | Troca de unidade do insumo: ordens pendentes pedem o insumo novo, na quantidade convertida | Production 26 |
| Backend | Valor dos preparos usados em outros preparos, por intervalo de datas (`get_nested_semi_use`), para o Painel | Production 27 |

## Arquivos principais
- `backend/src/modules/production/` — `services/opening.py`, `services/closing.py`, `services/reading.py`, `database/`, `routers/orders.py`
- `backend/src/modules/inventory/services/production_output.py` — contrato usado pelo `production` (Entrada do lote, Inventory 31); o contrato antigo (`reservations.py`, `production_ledger.py`) saiu na Stock-Count 22
- `frontend/src/features/production/` — views, componentes, composables (`useOrderSelection`, `useOrderPreview`, `useOpenOrders`, `useOrder`, `useCloseOrder`)

## Como usar / integrar
- O `production` usa o estoque e as fichas só pelos `public.py`; nenhum módulo importa o `production`.
- Depois de abrir, concluir ou cancelar, invalidar `['production']` e `['inventory']`.
- Rotas por nome, escritas como texto nas outras features: `producao-ordem` (`params.orderId`), `producao-nova`.

## Revisão de 2026-11-10 (estoque, fichas e produções)
Dez specs do [roteiro de ajustes](../../specs/production/ROTEIRO-AJUSTES-REVISAO.md), concluídas, com o [acordo da revisão](ACORDO-REVISAO.md). Na produção: seções no visual do Estoque, "Falta separar" na linha do status, Separação em cartões por insumo, modal "Separar insumo" com a busca por código corrigida, lote vencido bloqueado, resumo em linhas e "Sem lote" só com saldo guardado; ações e aviso âmbar em Lotes e Validade; "Foi X% do previsto" no detalhe da OP. Nas fichas: prato final com 1 prato de rendimento e a composição do preço redesenhada. No estoque: custo com 2 casas por kg ou L.

## Pendências conhecidas
- Production 23 não verificada no navegador (`verify` ao fim da série): a tela do check, a perda pelo lote e o estorno foram cobertos só por testes de componente.
- Production 23: frames aprovados de antes da série (C02, C04, C07, C08, C10, D05, D06c-3) divergem da spec em pontos listados em §4 da spec; a validade "limitada pela leitura" e as quatro consequências do estorno não foram feitas.
- Rolagem horizontal a 768 px nas páginas com tabela (também nas fichas técnicas).
- Ponto da OP pendente com o token `amber` em vez do `#F59E0B` do Figma (Production 04, Revisão 1).
- `formatDateTime` em três features (unificar em `shared/`).
- Suíte do backend contra o Neon (sem `TEST_DB`) não rodada antes do PR.
- Câmera (leitura do QR) e impressora de etiquetas: não verificadas no container; conferir no tablet (decisão 87 da parte 3).
- "Registrar Saída" continua visível na página de um lote vencido ou esgotado (o modal recusa o lote com a mensagem); esconder se o time preferir.
