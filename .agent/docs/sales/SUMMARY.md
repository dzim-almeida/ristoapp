# Sales — Resumo da implementação

_Última atualização: 2026-11-22 (Sales 18 e 19, UI 16 e o aviso de período mais curto); 2026-11-21 (Sales 16 e 17 e as correções do relatório "Correções para Vendas", depois da série: Transactions 17, Inventory 25, Sales 10 a 15, UI-14 e Inventory 26; verificação final V1 a V14 feita)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Backend | Estorno do lançamento inteiro e média refeita no livro-razão; `is_resale` no insumo | Transactions 18, Inventory 24 |
| Backend | Fundação (models, contador `VD`, `public.py`), importação de CSV e `.xlsx` com perfil de colunas e hash, pareamento com sugestões e cobertura, registro manual e regras do período | Sales 01–04 |
| Backend | Conferência sem gravar, confirmação tudo ou nada, divergências e resolução do mais antigo para o mais novo, estorno com senha e histórico, estado das vendas e ritmo | Sales 05–09 |
| Frontend | Movimentações com "Consumo por venda", origem "Vendas" e o código do lançamento | Transactions 17 |
| Frontend | "Item de revenda" no cadastro, no detalhe, no selo e no filtro do estoque | Inventory 25 |
| Frontend | Menu "Vendas", histórico com cartões, filtros na URL, lembrete e ritmo | Sales 10 |
| Frontend | Novo lançamento: envio do arquivo (multipart), colunas, período sugerido e sobreposição | Sales 11 |
| Frontend | Pareamento: grupos, sugestões, "Aceitar todas", "Marcar como item de revenda e ligar" e cobertura | Sales 12 |
| Frontend | Registro manual: busca em três grupos, marcação na hora, quantidades | Sales 13 |
| Frontend | Conferência (cartões, avisos, problemas primeiro, lote) e resultado do lançamento | Sales 14 |
| Frontend | Divergências por insumo com o diálogo de resolução; estorno do lançamento com justificativa e senha | Sales 15 |
| Frontend | Aviso de saldo desatualizado (`shared/components`) e o uso na Visão Geral e no detalhe do insumo | UI-14, Inventory 26 |
| Backend | `POST /links/ignore`: ignorar vários produtos, tudo ou nada | Sales 16 |
| Frontend | Pareamento: seleção, "Ignorar selecionados" e "Ignorar restantes", botão "Ignorar" por linha, grupo "Com sugestão" no topo, etiquetas e coluna de ações, sugestão de volta ao desfazer | Sales 17 |
| Backend | `POST /links/undo`: desfazer vários vínculos, tudo ou nada, com as sugestões de volta | Sales 18 |
| Frontend | Pareamento v2: colunas com título (Qtd., Receita, Sugestão do sistema, Ações), sugestão com motivo e ajuda, ações em três posições com "Aceitar" primário, "Escolher" em faixa sob a linha, seleção e "Desfazer selecionados" nas três abas | Sales 19, UI 16 |
| Frontend | Correções do relatório: cores de risco no ritmo, duração como campo, busca do registro manual na barra de filtros, conferência abrindo em "Todos", menu "Ações" no resultado | Revisões das Sales 10, 11, 13 e 14 |

## Arquivos principais
- `backend/src/modules/sales/` — `router.py`, `services/` (importação, pareamento, conferência, confirmação, divergências, estorno, estado), `schemas/`, `database/`
- `backend/src/modules/inventory/services/sales_ledger.py` — baixa por documento de origem (ADR-001)
- `frontend/src/features/sales/` — views `SalesView`, `NewPostingView`, `PairingView`, `ReviewView`, `PostingDetailView`, `ShortfallsView`; `store.ts` com o rascunho do lançamento (só memória, ADR-002)
- `frontend/src/shared/components/StaleBalance/` — marcador, legenda e lembrete

## Como usar / integrar
- Rotas por nome, escritas como texto nas outras features: `vendas-novo`, `vendas-lancamento` (`params.postingId`), `vendas-divergencias`.
- Depois de confirmar, resolver ou estornar, invalidar `['sales']` e `['inventory']` (saldo, cartões e Movimentações).
- O estoque lê `GET /sales/status` pela chave `['sales', 'status']`, com schema próprio; o cozinheiro e o aparelho não chamam.
- O rascunho do lançamento vive só em memória: recarregar volta ao envio com o aviso.

## Verificação final (2026-11-20)
V1 a V14 do [roteiro](../../specs/sales/ROTEIRO-IMPLEMENTACAO.md) §4 no navegador (Playwright e Chromium, backend e Postgres locais) e, para V8 (regras da API) e V14, pela API. Dois defeitos achados e corrigidos com teste: o Enter da busca do registro manual (UI-06 revisão 7) e o ponto duplo no aviso do estorno (Sales 14 revisão 2).

## Pendências conhecidas
- Pareamento v2 visto no app local com o relatório real (Pendentes, "Escolher", aceitar e "Selecionar grupo" em Pareados), sem confirmar o diálogo de "Desfazer selecionados" nem o de "Ignorar restantes" contra o backend: os dois estão cobertos por testes da tela e da API.
- "Aceitar sugestões" na barra de seleção dos pendentes ficou para depois (decisão do usuário, 2026-11-22).
- Suíte do backend com as Sales 16 e 18 rodada só com `TEST_DB=local` (2120 testes); a do Neon fica para antes do PR.
- O aparelho da cozinha não foi aberto na verificação (não há aparelho pareado no ambiente da nuvem); o código não o toca e os testes cobrem a regra sem papel.
- O lembrete de atraso do admin com vendas lançadas e atrasadas (ritmo vencido) foi visto nas stories e nos testes; no navegador, o admin estava em dia e o lembrete apareceu na empresa sem lançamento.
- Frame `654:419` diz "/ 500" no contador da justificativa: a tela segue o backend, "/ 400" (decisão do usuário).
- `ShortfallOut` não traz categoria nem tipo: a tela de divergências mostra só o nome do insumo.
- `formatDateTime` e o rótulo de unidade repetidos entre features (unificar em `shared/`).
- Suíte do backend contra o Neon (sem `TEST_DB`) não rodada nesta série de frontend.
