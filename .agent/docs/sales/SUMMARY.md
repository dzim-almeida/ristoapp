# Sales — Resumo da implementação

_Última atualização: 2026-12-31 (develop junta na `feat/dashboard`); 2026-12-31 (remodelagem completa: Sales 30 a 43, Stock-Count 68 e 69 e UI 21); 2026-12-30 (série das vendas e do CMV, Sales 25 a 29); 2026-12-27 (Sales 23 e 24: custo do prato na venda e uma porção por venda); 2026-12-23 (Sales 22: insumo ligado ao caixa não troca de unidade); 2026-12-04 (Sales 21: telas sem baixa nem divergência); 2026-11-23 (aviso de divergências; desempenho e crescimento medidos); 2026-11-22 (Sales 18 e 19, UI 16 e o aviso de período mais curto); 2026-11-21 (Sales 16 e 17 e as correções do relatório "Correções para Vendas", depois da série: Transactions 17, Inventory 25, Sales 10 a 15, UI-14 e Inventory 26; verificação final V1 a V14 feita)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Backend | Estorno do lançamento inteiro e média refeita no livro-razão; `is_resale` no insumo | Transactions 18, Inventory 24 |
| Backend | Fundação (models, contador `VD`, `public.py`), importação de CSV e `.xlsx` com perfil de colunas e hash, pareamento com sugestões e cobertura, registro manual e regras do período | Sales 01–04 |
| Backend | Conferência sem gravar, confirmação tudo ou nada, divergências e resolução do mais antigo para o mais novo, estorno com senha e histórico, estado das vendas e ritmo | Sales 05–09 |
| Frontend | Movimentações com "Consumo por venda", origem "Vendas (antigas)" e o código do lançamento | Transactions 17 |
| Frontend | "Item de revenda" no cadastro, no detalhe, no selo e no filtro do estoque | Inventory 25 |
| Frontend | Menu "Vendas", histórico com cartões, filtros na URL, lembrete e ritmo | Sales 10 |
| Frontend | Novo lançamento: envio do arquivo (multipart), colunas, período sugerido e sobreposição | Sales 11 |
| Frontend | Pareamento: grupos, sugestões, "Aceitar todas", "Marcar como item de revenda e ligar" e cobertura | Sales 12 |
| Frontend | Registro manual: busca em três grupos, marcação na hora, quantidades | Sales 13 |
| Frontend | Conferência (cartões, avisos, problemas primeiro, lote) e resultado do lançamento | Sales 14 |
| Frontend | Divergências por insumo com o diálogo de resolução; estorno do lançamento com justificativa e senha | Sales 15 |
| Backend | `POST /links/ignore`: ignorar vários produtos, tudo ou nada | Sales 16 |
| Frontend | Pareamento: seleção, "Ignorar selecionados" e "Ignorar restantes", botão "Ignorar" por linha, grupo "Com sugestão" no topo, etiquetas e coluna de ações, sugestão de volta ao desfazer | Sales 17 |
| Backend | `POST /links/undo`: desfazer vários vínculos, tudo ou nada, com as sugestões de volta | Sales 18 |
| Frontend | Pareamento v2: colunas com título (Qtd., Receita, Sugestão do sistema, Ações), sugestão com motivo e ajuda, ações em três posições com "Aceitar" primário, "Escolher" em faixa sob a linha, seleção e "Desfazer selecionados" nas três abas | Sales 19, UI 16 |
| Backend | Vendas só para análise: confirmar grava o consumo esperado, sem escrita no livro-razão nem divergência; cancelar só com justificativa | Sales 20 |
| Frontend | Telas sem baixa nem divergência: consumo esperado na conferência e no resultado, "Cancelado" e cancelamento só com justificativa, `/vendas/divergencias` redireciona | Sales 21 |
| Frontend | Correções do relatório: cores de risco no ritmo, duração como campo, busca do registro manual na barra de filtros, conferência abrindo em "Todos", menu "Ações" no resultado | Revisões das Sales 10, 11, 13 e 14 |
| Backend | Insumo ligado a um produto do caixa não troca de unidade até a ligação ser desfeita | Sales 22 |
| Backend | Cada produto vendido guarda, na confirmação, o custo de uma unidade, o preço do cardápio (só pratos) e se faltava custo; lançamentos antigos ficam sem custo | Sales 23 |
| Backend | Uma venda é uma porção: o consumo esperado divide a ficha por `portions`, como o custo dela; o rendimento antigo do prato não entra na conta | Sales 24 |
| Backend | Números do relatório no padrão brasileiro, número ambíguo pela pista do arquivo e a pergunta "por unidade ou total?" (salva no perfil); faturamento de parte dos produtos a confirmar, ao lançar ou depois, com o produto "vendido sem valor" lembrado na ligação | Sales 30, 31 |
| Frontend | Faturamento lido no envio, na conferência, no detalhe e no histórico; pergunta do "Valor", valores e linhas não lidos, produtos sem valor com confirmação; sugestão de item de revenda pronta para a Sales 34 | Sales 32 |
| Backend | Datas pelo dia operacional (4 h, São Paulo); sugestões de item de revenda e de ficha inativa; conferência parcial (`?partial=true`) com os produtos que faltam ligar; colunas não encontradas nomeadas no erro | Sales 33 a 35 |
| Frontend | "Lançar vendas" em uma página só: envio, produtos, consumo esperado, avisos, barra ao pé e o resultado com o que resolver | UI 21, Sales 36 a 38 |
| Backend | Histórico pela data das vendas, cartões num recorte só, busca por produto e por quem lançou; `GET /missing-days` e atraso que desconta os dias sem vendas | Sales 39, 40 |
| Frontend | Histórico pelo faturamento do período, com os dias que faltam e cartões no celular; detalhe com os produtos vendidos (preço médio, % do total e a que foram ligados); cancelamento em campo de texto; "Vendas (antigas)" em Movimentações e fim do aviso de saldo desatualizado | Sales 41 a 43 |
| Backend + frontend | Total vendido opcional no registro manual; dias sem vendas (marcar, desmarcar e desfazer ao lançar); "São vendas diferentes" para períodos repetidos; leitura única das vendas para a contagem (`public.get_sales_summaries`) | Sales 25 a 29 |

## Arquivos principais
- `backend/src/modules/sales/` — `router.py`, `services/` (importação, pareamento, conferência, confirmação, cancelamento, estado), `schemas/`, `database/`
- `frontend/src/features/sales/` — views `SalesView`, `NewPostingView` (lançar em uma página) e `PostingDetailView`; `store.ts` com o rascunho do lançamento (só memória, ADR-002)

## Como usar / integrar
- Rotas por nome, escritas como texto nas outras features: `vendas-novo`, `vendas-lancamento` (`params.postingId`), `vendas-divergencias`.
- Depois de confirmar, resolver ou estornar, invalidar `['sales']` e `['inventory']` (saldo, cartões e Movimentações).
- Só as telas de Vendas leem `GET /sales/status`. A rota continua aberta ao estoquista, sem quem a use.
- O rascunho do lançamento e o resultado vivem só em memória: recarregar volta ao envio vazio, e o navegador pergunta antes se há rascunho.
- `/vendas/novo/pareamento` e `/vendas/novo/conferencia` levam à página única.
- `/vendas/novo?de=&ate=` preenche o período; `/vendas?abrir=dias-sem-vendas&de=&ate=` abre o diálogo dos dias sem vendas com o intervalo. No detalhe, `?aba=consumo`.
- A lista e o resumo filtram por `sales_from`/`sales_to`. `confirmed_from`/`confirmed_to` e os campos antigos do resumo (`month_postings`, `last_*`) seguem na API só para o frontend anterior, até uma limpeza.

## Verificação final (2026-11-20)
V1 a V14 do [roteiro](../../specs/sales/ROTEIRO-IMPLEMENTACAO.md) §4 no navegador (Playwright e Chromium, backend e Postgres locais) e, para V8 (regras da API) e V14, pela API. Dois defeitos achados e corrigidos com teste: o Enter da busca do registro manual (UI-06 revisão 7) e o ponto duplo no aviso do estorno (Sales 14 revisão 2).

## Desempenho e crescimento (medido em 2026-11-23)

Recomendação (2026-11-23), com o registro pedido pelo usuário: manter a infraestrutura atual e fazer as melhorias abaixo quando um dos sinais aparecer.

### Pareamento (Postgres local, mesmo container)

| Ação | 169 produtos | 1.000 produtos |
|------|--------------|----------------|
| Abrir o pareamento (`/links/resolve`) | 0,4 s · 7 SQL | 0,1 s · 7 SQL |
| Ignorar todos (`/links/ignore`) | 0,6 s · 350 SQL | 3,5 s · 2.012 SQL |
| Desfazer todos (`/links/undo`) | 0,2 s · 182 SQL | 1,1 s · 1.013 SQL |

Sugestões (só CPU, produtos × fichas ativas): 169 × 200 fichas = 0,5 s; 169 × 2.000 = 4,8 s; 1.000 × 200 = 3,0 s; 5.000 × 2.000 ≈ 150 s. As ações em lote recalculam o pareamento antes e depois de gravar, então pagam as sugestões duas vezes. No Neon cada comando é uma ida e volta pela rede (estimativa de 5 a 30 ms, não medida): ignorar 169 produtos pode levar de 2 a 10 s.

### Crescimento do banco (estimativa por restaurante)

| Tabela | Cresce com | Ritmo diário (~170 produtos, ~60 insumos por lançamento) |
|--------|------------|------------------------------------------------------------|
| `sale_product_links` | O cardápio do caixa, não o tempo | Algumas centenas de linhas no total |
| `sale_postings` | Cada lançamento | 365 linhas/ano |
| `sale_posting_products` | Produtos de cada relatório | ~62 mil linhas/ano |
| `sale_posting_lines` | Insumos baixados por lançamento | ~22 mil linhas/ano |
| `stock_movements` (inventory) | Uma saída por insumo por lançamento | ~22 mil linhas/ano |

Ordem de grandeza: ~35 MB/ano por restaurante no ritmo diário (linhas e índices, estimativa); ~5 MB/ano no semanal. As consultas do histórico e do detalhe usam índices que começam pela empresa ou pelo lançamento. Os relatórios não são guardados (ADR-002).

### Melhorias registradas (sem spec escrita)

1. **Gravar o lote num comando:** `INSERT ... ON CONFLICT` com todas as linhas em `ignore_products` e `accept_suggestions`, e `DELETE ... WHERE id IN (...)` em `undo_links` (hoje um ou dois comandos por produto). Maior ganho no Neon.
2. **"Aceitar todas" com as fichas conferidas numa leitura** (`get_production_recipes` com todos os ids), em vez de uma por produto.
3. **Sugestões mais baratas:** trigramas de cada ficha e de cada produto calculados uma vez por consulta (hoje recalculados a cada comparação); as rotas em lote reaproveitam as sugestões da primeira leitura.
4. **`check_keys` com contagem** (`Counter`), sem comparar cada código com todos (0,2 s com 5.000 linhas).
5. **Índice parcial das divergências abertas** em `sale_posting_lines` (`company_id`, com `shortfall > resolved_quantity` e `cancelled_at` nulo), a conferir com `EXPLAIN` quando a tabela passar de algumas centenas de milhares de linhas.

**Sinais para fazer:** uma ação em lote passando de 5 s no Neon; um restaurante com mais de 500 pratos ativos ou relatórios acima de 1.000 produtos; o banco passando de 70% do limite do plano do Neon. As melhorias 1 a 4 não mudam a API nem a tela: uma spec só de backend (Sales 20).

## Pendências conhecidas
- **Remodelagem das telas** ([acordo](./ACORDO-REMODELAGEM-VENDAS.md), [roteiro](../../specs/sales/ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md)): implementada. Suíte completa em 2026-12-31: backend 4588 e frontend 4167 testes, sem falha nem teste pulado; `vue-tsc`, lint, build e `alembic check` limpos. V1 a V13 conferidos no navegador com o backend em 2026-12-31, em 1280 e 390 px (768 px onde há tabela), com as correções da Revisão 2 das Sales 32, 36, 37, 38, 41 e 42. **Não verificado:** o CMV % na Contagem (desligado).
- Ordem de publicação do grupo C: API (Sales 39 e 40) antes do frontend, porque a lista antiga recusa `sales_from`.
- **Antes de religar o CMV %** (Stock-Count 62): o admin confere no histórico o faturamento dos lançamentos já gravados e cancela o que estiver multiplicado (roteiro §7).
- Migrações do grupo A: `142cf00e0f31` e `a77b57b483d2`, antes da API no ar. Ordem de publicação: migração, API, frontend.
- **Vendas ainda não alimentam o CMV nem o relatório da contagem** (`SALES_COMPARISON_ENABLED = False`). Tudo o que a série pede está pronto (Sales 25 a 29, Stock-Count 59 a 61 e o grupo A da remodelagem). Falta religar ([Stock-Count 62](../../specs/stock-count/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md)). A Sales 24 ("uma venda é uma porção") já está na `feat/dashboard`, com a develop junta.
- As migrações das Sales 26 e 27 foram validadas com `upgrade` e `check`; o `downgrade` delas não foi rodado.
- **Sales 24 (2026-12-27):** lançamentos confirmados antes não foram recalculados. Os de pratos com porções ou rendimento diferentes de 1 seguem com a conta antiga, e uma janela da Contagem que misture os dois soma contas diferentes.
- **Sales 23 (2026-12-27):** ninguém lê ainda o custo gravado (entra com a comparação com vendas). `alembic downgrade -1` da `5d2b8e60f1a4` não verificado pela linha de comando; o teste automático cobre a descida.
- Pareamento v2 visto no app local com o relatório real (Pendentes, "Escolher", aceitar e "Selecionar grupo" em Pareados), sem confirmar o diálogo de "Desfazer selecionados" nem o de "Ignorar restantes" contra o backend: os dois estão cobertos por testes da tela e da API.
- "Aceitar sugestões" na barra de seleção dos pendentes ficou para depois (decisão do usuário, 2026-11-22).
- Suíte do backend com as Sales 16 e 18 rodada só com `TEST_DB=local` (2120 testes); a do Neon fica para antes do PR.
- O aparelho da cozinha não foi aberto na verificação (não há aparelho pareado no ambiente da nuvem); o código não o toca e os testes cobrem a regra sem papel.
- O lembrete de atraso do admin com vendas lançadas e atrasadas (ritmo vencido) foi visto nas stories e nos testes; no navegador, o admin estava em dia e o lembrete apareceu na empresa sem lançamento.
- `formatDateTime` e o rótulo de unidade repetidos entre features (unificar em `shared/`).
- Suíte do backend contra o Neon (sem `TEST_DB`) não rodada nesta série de frontend.
- Sales 21 verificada por testes e conferida com os frames K01 a K04; a passada no navegador fica para a verificação do fim da série da contagem e da etiqueta.
- O `PreviewItemOut` não traz `is_resale`: a conferência deduz a revenda pelo rascunho (pareamento e registro manual).
