# Transactions — Resumo da implementação

_Última atualização: 2026-12-23 (tipo "Troca de unidade", da Inventory 62 e 64; Transactions 25 e 26: o estorno compensa o ajuste de custo e avisa antes de confirmar); 2026-12-22 (Transactions 24: tipo "Ajuste de custo" no histórico de movimentações); 2026-12-19 (Transactions 23: fornecedor na Entrada; Transactions 22: origem Compras em Movimentações); 2026-12-18 (Inventory 54: fornecedor na Entrada, origem `purchasing` e estorno de compras); 2026-12-07 (Transactions 21: "Nova movimentação" com os quatro tipos, sem a aba de perdas); 2026-12-03 (Transactions 20, série da contagem e da etiqueta); 2026-11-06 (Transactions 13 e 14, série da parte 3 do `production`); 2026-10-14 (série Auth 16, Inventory 09–10, Transactions 01–10, UI-06 e UI-07)_

O motor vive no módulo `inventory` do backend e na feature `movements` do frontend (acordo, decisão 5).

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Frontend | Origem "Compras" na lista de Movimentações: aceita `origin: "purchasing"`, filtro `?origem=compras`, `CP-NNNN` como link para a compra e o texto de não estornável no detalhe | 22 |
| Backend | Livro-razão com `reason`, `notes`, `actor_name` e `balance_after` (migração `04a352bde6ae`, com preenchimento das linhas antigas e conferência soma = último saldo); `CHECK balance_after >= 0`; índice único parcial em `reversal_of_id`; índice por empresa e data | 01 |
| Backend | `ledger.append` como único ponto de gravação; saldo e custo médio lidos da última linha (`LATERAL`) em lista, detalhe e resumo do estoque | 01 |
| Backend | `POST /api/v1/inventory/movements` (admin e estoquista): Entrada, Saída, Perda e Ajuste, com o insumo travado; baixas pelo custo médio do momento; `409 INSUFFICIENT_STOCK`; quantidade inteira em g e ml | 02 |
| Backend | `GET /movements` (filtros, busca por insumo, SKU, usuário e prefixo do código `MV-`, paginação) e `GET /movements/summary` (cards líquidos de estorno), só admin e estoquista | 03 |
| Backend | `POST /movements/{id}/reversal` (só admin, senha do próprio admin e justificativa); custo médio refeito como se o lançamento estornado não existisse (`replay_average`) | 04 |
| Backend | Conferência de senha do usuário logado no contrato público do `auth` (`verify_user_password`) | Auth 16 |
| Backend | Custo médio móvel como único critério; `average_cost` e `last_purchase_cost` no `ItemOut`; sem `valuation_method` | Inventory 09 |
| Frontend | Página `/movimentacoes` (admin e estoquista): cards do período, filtros na URL (busca, tipo, categoria, período com calendário), histórico paginado, painel de detalhes, card de ajuda do estorno | 05 |
| Frontend | Painel "Nova Movimentação" com busca do insumo, prévia do saldo, "Tudo", custo por tipo, aviso de preço e erros da API nos campos | 06 |
| Frontend | Diálogo "Estornar lançamento" pelo menu da linha e pelo painel de detalhes | 07 |
| Frontend | Telas do estoque sem regra de valoração; "Última compra" como informação no detalhe | Inventory 10 |
| Componentes | `BaseDateRangePicker`, `BaseCombobox`, `BaseDrawer` `variant="panel"`; `addDecimal` | UI-06, 06 |
| Backend | Entrada por fardo (`package_id`, quantidade inteira e exata na base, preço por fardo); `stock_quantity` no `MovementOut` | 08 |
| Frontend | "Fardo / unidade" na Entrada, equivalência, preço por fardo ou total dos fardos; estorno pelo `stock_quantity`; modal com 500 px | 09 |
| Componentes | `BaseStatCard` e cartão de opção `compact` no padrão do Figma, tom `success`, `BaseIconTile` `look`, alternador que corta texto longo, painel sem a dica "Fechar" ao abrir | UI-07 |
| Frontend | Telas no padrão do Figma: cards verdes e numa linha, sem título do histórico e sem card de ajuda; modal com quadros, atalhos, aviso amarelo e "Responsável" antes de "Observações" | 10 |
| Backend | `lot_id` na Saída e no Ajuste positivo de semi-preparado; `MovementOut.lots` por linha; recusas do separado, do vencido e do guardado | 13 |
| Frontend | Campo "Lote" (código ou QR) no modal, "Livre para saída", atalho `?novo=saida&insumo&lote` da página do lote, "Consumo em OP" e os lotes no detalhe; mensagens do separado e do vencido iguais às da API. Lote e atalho saíram na Transactions 20 | 14 |
| Frontend | Só "Nova Entrada", com a data do recebimento. Selos e filtros da contagem e da etiqueta. Abas "Movimentações" e "Perdas declaradas", com cartões, situação na contagem e menu por papel. Diálogos para declarar, corrigir e cancelar, e a ponte `useDeclaredLoss` com o `DeclaredLossHost` | 20 |
| Frontend | "Nova movimentação" com Entrada, Saída, Perda e Ajuste (admin e estoquista); a lista sem abas; "Perdas declaradas" e "Minhas movimentações" saem da web (ficam no aparelho) | 21 |
| Frontend | Fornecedor opcional na Entrada: só fornecedores ativos e vinculados ao insumo, com o preço, e o aviso discreto de que o custo atualiza o preço do fornecedor | 23 |
| Backend | Estorno de um lançamento anterior a um ajuste de custo grava a compensação (`compensates_id`); prévia `GET /movements/{id}/reversal/preview`; relatório `scripts.reversal_compensation` | 25 |
| Frontend | Aviso do custo corrigido no diálogo de estorno; "Compensa o estorno" no detalhe | 26 |
| Backend e frontend | Tipo `unit_change` ("Troca de unidade"): saída do insumo antigo e entrada no novo, com o mesmo valor; sem estorno | Inventory 62 e 64 |

## Arquivos principais
- `backend/src/modules/inventory/services/movements.py` — `create_movement`, `build_movement_outs`, `list_movements`, `get_summary`, `reverse_movement`
- `backend/src/modules/inventory/services/ledger.py` — `append`
- `backend/src/modules/inventory/routers/movements.py` — rotas e a validação do corpo discriminado (sem a tag no caminho do erro)
- `backend/src/modules/inventory/schemas/movements.py` — requests, `MovementOut`, filtros e cards
- `backend/src/modules/inventory/valuation.py` — `replay_average`; `database/repository.py` — `latest_line`, `list_ledger`, `summary_totals`, `ledger_for_replay`
- `frontend/src/features/movements/` — `views/MovementsView.vue`, `components/` (tabela, filtros, cards, painéis, diálogo), `composables/`, `schemas/`, `service.ts`, `utils.ts`, `fixtures.ts` (testes e stories)

## Como usar / integrar
- Toda linha nova do livro-razão passa por `ledger.append`, com o insumo travado (`lock_item`) antes de ler saldo e custo.
- Lançamento: `MovementOut` traz código `MV-` (8 hex do id, depende de `uuid4`), quantidade e custo por unidade digitada, saldo depois na unidade de exibição (nulo nas linhas da troca de unidade base) e os vínculos `reversal_of`/`reversed_by`.
- Frontend: chaves de consulta começam com `'inventory'`; depois de lançar ou estornar, invalidar `['inventory']` recarrega também as telas do estoque.
- A feature `movements` não importa de `features/inventory`; lê da sessão só nome e papel.

## Pendências conhecidas
- Transactions 25 (2026-12-23): rodar `python -m scripts.reversal_compensation` em produção (só leitura) para saber se há estorno antigo sem compensação. Quem roda é o usuário; `--apply` só depois de ler o relatório.
- Transactions 23 (2026-12-19): o fornecedor da Entrada ainda não aparece na lista nem no detalhe de Movimentações (`MovementOut.supplier` já vem do backend). Navegador e pilha real: não verificados. Risco: a `purchasing` guarda os fornecedores de um insumo por 30 s, e uma Entrada com fornecedor muda o preço de referência.
- Transactions 21: Figma conferido em 2026-12-07 (J01 a J03 e `317-2`; divergências na spec, §17). Verificação no navegador não feita.
- Transactions 20: arquivos sem uso a apagar quando o usuário confirmar (`MovementTypeCards`, `MovementLotField`, `QrScanDialog`, `useItemLots`, e o `earlierExpiring` de `utils.ts`); verificação no navegador não feita.
- Verificação final do roteiro §4 feita em 2026-10-13 (V1 a V11 ✅; resultado no `CHANGELOG.md`). Falta só conferir o teclado nas stories da UI-06.
- Fardo e remodelação (Transactions 08 a 10, UI-07): conferidas no Storybook contra o Figma e no navegador com a API em 2026-10-14 (5 fluxos ✅; `CHANGELOG.md`).
- `BaseCombobox`: `aria-activedescendant` fica apontando para uma sugestão que saiu da tela depois de escolher o insumo (axe `aria-valid-attr-value`, achado na Transactions 10).
- Nome de fardo muito longo: o alternador de preço corta com reticências (UI-07); o selo "Unidade selecionada" corta em 128 px.
- Suíte do backend contra o Neon (sem `TEST_DB`) antes do PR: não rodada (sem PR nesta série, decisão do usuário).
- Diferença aceita entre a soma do livro e o valor do estoque depois de estornar uma entrada com baixas no meio (decisão 13): fica para o relatório de CMV.
- Busca do histórico sem índice e sem tirar acento do nome do usuário (Transactions 03 D6 e D7); melhoria futura: `pg_trgm`.
- `CreateItemRequest.valuation_method` aceito e ignorado até a Inventory 10 estar em produção (Inventory 09 D3).
- `formatDateTime` duplicado em `inventory` e `movements` (unificar na terceira cópia).
- Custo unitário exibido sai do valor total arredondado ("R$ 92,4067 / kg" numa Perda de 1,5 kg a R$ 92,4042): comportamento da Transactions 02 §6.3, a revisar com o time.
- O OpenAPI mostra o corpo do `POST /movements` como objeto genérico (validação manual do corpo discriminado).
- Mensagem do vencido no modal só quando não há reserva: o `expired_quantity` do insumo inclui o vencido separado, então com reserva a tela mostra a mensagem da reserva e a API decide (Transactions 14, revisão 2).
