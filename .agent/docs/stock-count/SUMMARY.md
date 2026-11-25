# Stock-Count — Resumo da implementação

_Última atualização: 2026-11-25 (Stock-Count 01 a 06 e Inventory 27: backend da série)_

**Backend implementado; frontend pendente** (UI 17, Transactions 19 e Stock-Count 07 a 12, na branch `feat/stock-count-front`). A Contagem observa e informa: nenhuma rota escreve no livro-razão (decisão 1, caso 34 da Stock-Count 06).

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Backend | Módulo `backend/src/modules/stock_count/` (`routers/`, `schemas/`, `services/`, `database/`, `errors.py`, `constants.py`, `dependencies.py`, `public.py` vazio); doze tabelas `stock_count_*` com `CHECK`s e índices únicos parciais (migração `5a09cf00f85f`); contador `CT-NNNN` por empresa; `/api/v1/stock-count` sem cache | 01 |
| Backend | Leituras no contrato do `inventory`: `get_stock_markers` (marcador do livro-razão com saldo e custo da mesma linha), `get_item_packages`, `list_active_item_ids`, `StockItemInfo.sku` | Inventory 27 |
| Backend | Grupos: lista (busca por nome, descrição ou insumo; categoria; rotinas ligadas), opções, detalhe, criar, editar (ordem recebida) e situação; insumo inativo bloqueia salvar | 02 |
| Backend | Rotinas (quatro frequências, fuso `America/Sao_Paulo`, modalidade trava depois da primeira contagem iniciada), agenda virtual calculada na leitura (`GET /schedule`: prevista, hoje, atrasada; "não realizadas" derivadas), Visão Geral (`GET /overview`), prévia do formulário e lista de responsáveis | 03 |
| Backend | Execuções: avulsa por todos, categorias, grupos ou itens (prévia deduplicada, rascunho ou já iniciada), ocorrência de rotina (iniciar hoje ou a atrasada, cancelar o dia), composição congelada, rodada 1 com referência e marcador, atribuir e cancelar, lista e detalhe com progresso, sobreposições e origem | 04 |
| Backend | Medição por parcelas (unidade ou embalagem, zero válido) com versão do item, exclusão excepcional e envio que marca o movimento sem bloquear; contagem cega sem `expected` | 05 |
| Backend | Resultado e resumo (valores só para o admin), recontagem com nova referência, rodadas e lotes (leitura), validação com aceite dos movidos e causas em lista fechada, contagem corretiva e trilha de eventos | 06 |

## Arquivos principais
- `backend/src/modules/stock_count/database/model.py` — tabelas, enums e constraints
- `backend/src/modules/stock_count/services/recurrence.py` e `schedule.py` — datas previstas (função pura) e agenda virtual
- `backend/src/modules/stock_count/services/composition.py` e `executions.py` — composição congelada e ciclo de vida
- `backend/src/modules/stock_count/services/measurements.py` e `movement_check.py` — medição, envio e marcador
- `backend/src/modules/stock_count/services/review.py`, `divergence.py`, `recount.py` e `validation.py` — conferência e validação
- `backend/src/modules/inventory/services/count_reads.py` — leituras públicas usadas pela contagem

## Como usar / integrar
- API em `/api/v1/stock-count`: `groups`, `routines` (`/preview`, `/{id}/status`, `/{id}/occurrences`, `/{id}/occurrences/cancel`), `schedule`, `overview`, `responsibles`, `executions` (`/preview`, `/{id}/start`, `/assign`, `/cancel`, `/submit`, `/validate`, `/corrections`, `/events`, `/result`, `/result/summary`, `/items`, `/items/{item_id}` com `/exclude`, `/recount`, `/rounds` e `/lots`). Contratos e códigos de erro nas specs concluídas em `.agent/specs/stock-count/completed/`.
- Papéis: admin e estoquista entram (`member_dependency`); cozinheiro recebe `403 FORBIDDEN_ROLE` em tudo. Escrita de grupos e rotinas, atribuir, excluir item, recontar, validar e corrigir: só o admin.
- O servidor escolhe o schema: `ItemOpenOut` só em contagem aberta em andamento; o estoquista recebe `ResultItemReadOut` e `ResultSummaryReadOut`, sem nenhum campo de valor.
- O módulo não exporta nada (`public.py` vazio) e lê `auth` e `inventory` só pelos `public.py` deles.

## Pendências conhecidas
- **Frontend inteiro** (UI 17, Transactions 19, Stock-Count 07 a 12) e a verificação final ponta a ponta do roteiro (V1 a V16).
- **Não verificado:** o `downgrade -1` da migração `5a09cf00f85f` no banco local (recusado pela permissão da sessão; `upgrade head` e `alembic check` passaram) e a suíte contra o Neon (sem `TEST_DB`), prevista para antes do PR.
- Divergências internas das specs resolvidas na Revisão 2 de cada uma (ex.: recontar contagem concluída responde `EXECUTION_STATUS_INVALID`; o resultado lista só os contados): confirmar com o time.
- Fuso por empresa e título dinâmico no breadcrumb seguem fora da V1 (roteiro §6).
