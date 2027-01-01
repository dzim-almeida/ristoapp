# Stock-Count — Resumo da implementação

_Última atualização: 2026-12-31 (Stock-Count 62 e 72 a 74: vendas religadas e leituras para o Painel); 2026-12-31 (Stock-Count 71: reabrir um grupo enviado); 2026-12-31 (modo medição no celular, Stock-Count 70); 2026-12-31 (Stock-Count 68 e 69, faturamento a confirmar); 2026-12-31 (relatório da contagem com gráficos, Stock-Count 67; melhorias de uso, Stock-Count 63 a 66, e "cartão" passa a "grupo" na tela); 2026-12-30 (Stock-Count 59 a 61, dia de vendas e CMV %, com a leitura ainda desligada); 2026-12-23 (Stock-Count 44: contagem, CMV e consumo na troca de unidade do insumo); 2026-12-22 (Stock-Count 42 e 43, ajuste de custo fora do CMV do ciclo: parcela própria na conta, no anel e na tabela); 2026-12-21 (remodelagem da contagem, Stock-Count 49 a 58 e Inventory 65); 2026-12-19 (Stock-Count 39, leitura pública do consumo por ciclo validado); 2026-12-14 (Stock-Count 37, cartões Completa e Parcial); 2026-12-13 (Stock-Count 35 e 36 dos grupos CMV, backend; Stock-Count 33 e 34: cartão "CMV do ciclo" com os anéis). Estado do código conferido com as specs concluídas e com o [CHANGELOG](./CHANGELOG.md) até 2026-12-07; o cartão, em 2026-12-13._

**Implementado: backend e frontend**, incluindo a baixa pela contagem e pela etiqueta e o CMV por ciclo de fechamento ([ADR-003](./adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md)). Specs 01 a 44, 49 a 61 e 62 a 74 do módulo concluídas, em `specs/stock-count/completed/` (a remodelagem é a 49 a 58).

## O que está pronto

| Área | Entrega | Specs |
|------|---------|-------|
| Remodelagem (backend) | Nome da contagem, cartão por grupo de insumo com responsável e envio próprios, acesso do cozinheiro por cartão, finalização pelo admin com o corte gravado nela, recontagem e reatribuição por cartão, rotinas arquivadas e rotas de grupos de contagem removidas ([ADR-004](./adr/ADR-004-REMODELAGEM-CONTAGEM.md)) | 49 a 53 e Inventory 65 |
| Remodelagem (frontend) | Visão Geral sem rotinas, "Nova Contagem" com nome e responsável por cartão, progresso e envio por cartão, "Finalizar contagem" do admin, "Minhas contagens" do cozinheiro (sem valores), conferência e resultado com o bloco "Cartões" e a recontagem por cartão | 54 a 58 |
| Leitura pública | `get_item_consumption` e `ItemConsumption` (consumo por ciclo validado, com e sem perdas) em `public.py`; o relatório passou a usar os mesmos auxiliares | 39 |
| Reabrir grupo | O responsável ou o admin reabre um grupo enviado enquanto a contagem não foi finalizada, com evento na trilha (migração `a7d2c9f4b1e3`) | 71 |
| Melhorias de uso | Recontagem pedida pela gaveta, um motivo para várias sobras, descarte de pote não encontrado, decisões da conferência salvas no servidor (`stock_count_review_drafts`, migração `95598b92b5a7`) e aviso ao sair sem salvar | 63 a 66 |
| Modo medição | Só no celular: um insumo por vez, teclado próprio, pular, somar, etiquetas, enviar e próximo grupo, em `?modo=medicao` | 70 |
| Relatório da contagem | Abas "Contagem" (diferenças, grupos e categorias, consumo e perdas, evolução da acuracidade) e "Ciclo" (o CMV, só quando a contagem fecha ciclo) | 67 |
| Textos | Na tela, "grupo" é a parte da contagem que alguém mede e envia (antes "cartão"); "grupo de insumo" segue sendo o cadastro. Identificadores, códigos `CARD_*` e rotas não mudaram | notas nas 50, 51 e 55 a 58 |
| Base | Módulo no backend, tabelas `stock_count_*`, contador `CT-NNNN` por empresa | 01 |
| Vendas no CMV | Último dia de vendas confirmado no fechamento, faturamento, CMV % ou o motivo de não haver (também "faturamento a confirmar", com o lançamento), "vendas" na composição e esperado por insumo. Ligado desde 2026-12-31; `SALES_COMPARISON_ENABLED = False` é o caminho de volta | 59 a 62, 68, 69 |
| Leituras para o Painel | `get_closings`, `get_closing_items`, janelas de vendas e `get_cmv_reading` (ciclos, caminho do CMV e estoque contado) em `public.py`. "Produção" não conta mais o preparo usado em outro preparo | 72 a 74 |
| CMV por grupo (divisão) | A contagem completa é dividida em um cartão por grupo de insumo que conta no CMV (`inventory_group_id` no grupo congelado, migração `da9b1aaa41cd`) | 38 |
| CMV por grupo (frontend) | Cartões Completa · Parcial na contagem avulsa e na rotina, aviso dos grupos que contam no CMV (com link para os grupos de insumo) e `COUNT_NO_CMV_GROUPS` | 37 |
| CMV por grupo (backend) | Contagem completa, fechamento de ciclo e CMV pelos grupos de insumo que contam no CMV (Inventory 50); `COUNT_NO_CMV_GROUPS` | 35 e 36 (série dos grupos CMV) |
| Grupos e rotinas | Grupos, rotinas com quatro frequências, agenda calculada na leitura, rotina "Todos os insumos" | 02, 03, 25, 26 |
| Execução | Avulsa, por categoria, grupo ou item; composição congelada; ocorrência de rotina; atribuir e cancelar | 04 |
| Medição | Parcelas por unidade ou fardo, envio com movimento marcado, contagem cega para o estoquista | 05, 10 |
| Conferência | Recontagem (inclusive em lote), validação com pendências, causas em lista fechada, trilha de eventos | 06, 11, 19 |
| Baixa | "Validar e baixar" grava a baixa do bruto e, pela etiqueta, do semi-preparado; estorno com senha | 15, 16, 17, 20, 22 |
| Relatório | Consumo e CMV da semana, CMV por período, perdas declaradas, potes e faturamento | 18, 21, 23, 24, 27, 28 |
| Fechamento | Ciclo de fechamento, contagem tardia, CMV por ciclo sem estimativa, relatório da contagem parcial | 29, 30, 32 |
| Cartão do CMV | Equação do ciclo e anéis do estoque e da composição do CMV, com os valores da API | 33, 34 |
| Etiquetas e potes | Etiqueta não lida, descarte, saída sem leitura, pote irregular, nova etiqueta do lote | 31, 32 |
| Telas | Visão Geral, grupos, rotinas, progresso, conferência, resultado, relatório, CMV, responsivo | 07 a 14, 19 a 21, 24, 26, 32 e UI 17 |
| Verificação | Ponta a ponta V1 a V16 e C1 a C11, com as correções que ela pediu | Registros de verificação removidos do repositório em 2026-12-21 (antes em `archive/`) |
| Backend | Troca de unidade do insumo: grupos e itens não medidos passam para o novo; CMV, consumo e relatório somam o antigo e o novo como um só (`lineage.py`) | 44 |

Mudanças em outros módulos que a série pede estão nas specs deles (`inventory`, `production`, `operational`, `sales`, `tech-spec` e `transactions`), com o índice em [specs/stock-count](../../specs/stock-count/README.md).

## Onde está o código

- `backend/src/modules/stock_count/database/model.py`: tabelas, enums e constraints.
- `backend/src/modules/stock_count/services/`: `recurrence.py` e `schedule.py` (datas e agenda), `composition.py` e `executions.py` (ciclo de vida), `measurements.py` e `movement_check.py` (medição), `review.py`, `divergence.py`, `recount.py` e `validation.py` (conferência e validação), `write_off.py` e `reversal.py` (baixa e estorno), `cmv.py` e `closings.py` (CMV e ciclos), `report.py`.
- `backend/src/modules/inventory/services/count_reads.py`: leituras públicas usadas pela contagem.
- `frontend/src/features/stock-count/`: `views/`, `components/`, `composables/`, `schemas/`, `service.ts` e `route.ts`.
- API em `/api/v1/stock-count`. Papéis: admin e estoquista entram; escrita de rotinas, atribuir, recontar, validar e corrigir é do admin. O estoquista não vê valores.

## Pendências conhecidas


Vêm do [CHANGELOG](./CHANGELOG.md) (entradas de 2026-12-07) e das revisões das specs. Nada aqui bloqueia o uso.

- **Remodelagem:** a verificação ponta a ponta no navegador (roteiro §6) ainda não foi feita; o PR único para a `develop` está aberto (PR 55). O texto "Você enviou esta contagem..." do `ResultHeader` (responsável da contagem) ficou da época do envio único e aguarda decisão.
- **Melhorias de uso (63 a 66):** não verificadas no navegador; o `downgrade` da migração `95598b92b5a7` não foi rodado. As duas heads com as migrações das vendas foram unidas na revisão vazia `a254a9f3626b` (2026-12-31).
- **Gaveta de pendências:** a última mudança não foi reverificada no navegador, porque o banco local não tinha contagem com pendências.
- **Aviso "Imprima a nova etiqueta do lote":** lê só a primeira página da trilha (50 eventos). Uma contagem com mais eventos depois da validação pode deixar um pote de fora.
- **Modo medição (70):** conferido no Chromium com toque emulado e a API local; não conferido em aparelho real (teclado do sistema, câmera, área segura do iPhone).
- **Relatório da contagem (67):** conferido no navegador só com dados de exemplo (Storybook), sem a API. Sem frame no Figma.
- **Figma:** há divergências com o frame, algumas ainda aguardando decisão do usuário. Estão no [CHANGELOG de 2026-12-07](./CHANGELOG.md), nas seções "Divergências".
- **Sobras negativas no anel da composição:** se uma sobra de contagem for estornada num ciclo posterior, a linha não aparece e a legenda deixa de fechar com o CMV total (ver a Revisão 1 da [Stock-Count 34](../../specs/stock-count/completed/SPEC-34-FRONT-CYCLE-CMV-RINGS-STOCK-COUNT.md)). Aguarda decisão do usuário.
- **Ajuste de custo (Stock-Count 42 e 43, 2026-12-22):** a parcela fica fora do CMV; o valor aparece sem sinal e o operador da conta diz se soma ou subtrai. O subtítulo do detalhe do ciclo ainda diz "saldo inicial + entradas − saldo final", sem o ajuste (fora do escopo).
- **Suíte contra o Neon:** não rodada antes do PR. O usuário dispensou por ora (2026-12-04).
- **Cabeçalho da Stock-Count 32:** diz "parcial". As Revisões 6, 13, 16 e 17 da própria spec registram o CMV por ciclo, o relatório e os avisos como implementados.
- **Outros módulos ligados à série:** navegador não verificado em Production 23 e Transactions 21; Inventory 42 com pendências; Operational 13 sem frames aprovados. Situação na spec de cada uma.

**Fora do escopo** (registrado em [COMO-FUNCIONA](./COMO-FUNCIONA.md), §11): botão "foi perda" na leitura, saldo estimado, perda por pessoa, importação de compras por XML, tendência entre semanas e tolerâncias configuráveis.

## Decisões em vigor

- Base do módulo: [ACORDO](./ACORDO.md), decisões 1 a 33.
- Baixa pela contagem e pela etiqueta, CMV por ciclo e revisões: [ACORDO-CONTAGEM-E-ETIQUETA](./ACORDO-CONTAGEM-E-ETIQUETA.md), decisões 81 a 178.
- [ADR-002](./adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md) (bruto pela contagem, semi pela etiqueta) e [ADR-003](./adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) (ciclos e CMV).
