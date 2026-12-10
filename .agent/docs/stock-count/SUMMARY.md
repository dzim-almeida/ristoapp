# Stock-Count — Resumo da implementação

_Última atualização: 2026-12-10 (revisão antes do merge na `develop`: estado do topo e do bloco ADR-003 corrigidos); 2026-12-06 (série dos ciclos de fechamento, ADR-003: planejamento); 2026-12-04 (série da baixa pela contagem e pela etiqueta, Stock-Count 15 a 28 com as specs de outros módulos; blocos anteriores mantidos); 2026-11-26 (Stock-Count 14)_

**Backend e frontend implementados** na `feat/count-and-label` (séries da baixa pela contagem e pela etiqueta, ADR-002, e dos ciclos de fechamento, ADR-003). **A validação da contagem escreve no livro-razão** (a baixa do bruto pela contagem e das etiquetas; o estorno a desfaz) e o CMV sai por ciclo fechado. Os blocos abaixo foram escritos em ordem e não foram reescritos: os dois primeiros descrevem a fase em que a Contagem só observava (decisão 1, caso 34 da Stock-Count 06), que as séries seguintes substituíram. Estado detalhado e pendências: [`PROGRESSO-CONTAGEM-E-ETIQUETA.md`](./PROGRESSO-CONTAGEM-E-ETIQUETA.md) §8.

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
- **Não verificado:** ~~o `downgrade -1` da migração `5a09cf00f85f`~~ (verificado em 2026-12-03, Revisão 3 da Stock-Count 01) e a suíte contra o Neon (sem `TEST_DB`), prevista para antes do PR.
- Divergências internas das specs resolvidas na Revisão 2 de cada uma (ex.: recontar contagem concluída responde `EXECUTION_STATUS_INVALID`; o resultado lista só os contados): confirmar com o time.
- Fuso por empresa e título dinâmico no breadcrumb seguem fora da V1 (roteiro §6).

## Frontend (série UI 17, Transactions 19 e Stock-Count 07 a 12)

> Bloco do frontend, acrescentado ao fim da série em 2026-11-26 sem reescrever o do backend: a pendência "Frontend inteiro" acima fica resolvida, exceto a verificação ponta a ponta V1 a V16.

| Área | Entrega | Spec |
|------|---------|------|
| Componentes | `BaseProgress`, `BaseChipGroup` e `BaseButton variant="dashed"` | UI 17 |
| Movimentações | Atalho `?novo=ajuste&insumo=&sentido=&quantidade=&motivo=` que abre "Nova Movimentação" preenchido | Transactions 19 |
| Visão Geral | `/contagem`: indicadores, abas Rotinas e Execuções com filtros na URL, menu da rotina (pausar, retomar, cancelar o dia) | 07 |
| Grupos | `/contagem/grupos` e o formulário com lista ordenada e diálogo de insumos | 08 |
| Rotinas e avulsa | Criar, editar e detalhar rotinas (prévia do servidor, memória ao criar grupo, iniciar, histórico) e a contagem avulsa nos quatro escopos | 09 |
| Progresso e medição | Ficha, progresso, grupos, enviar, atribuir, cancelar; medição com parcelas e salvamento automático em fila por item | 10 |
| Conferência | Resultado com cor e sinal, causas, movimentados, recontagem, exclusão, rodadas e validação (só admin) | 11 |
| Resultado | Resultado do admin e do estoquista (sem valores), "Ajustar estoque", trilha de eventos e contagem corretiva | 12 |

**Arquivos principais:** `frontend/src/features/stock-count/` (README da pasta), com `route.ts` (rotas filhas de `/contagem`, `requireAdmin`), `service.ts` (todos os endpoints, validados por zod), `composables/useMeasurementAutosave.ts` e `useSaveTracker.ts` (salvamento) e `views/` (nove telas).

**Pendências do frontend:**
- ~~Verificação ponta a ponta V1 a V16 do roteiro~~: feita em 2026-11-26 (bloco abaixo); falta o responsivo do V16.
- Adaptações de celular e tablet que viraram rolagem lateral ou ficaram de fora (cartões por item no histórico, na conferência e no resultado; gaveta do item no tablet; barra de total no topo da medição), registradas na Revisão 1 de cada spec.
- `BaseInput` sem `type="time"` e `type="date"`: o horário e a data da rotina usam máscara (sugestão para `shared/`).


## Verificação ponta a ponta (V1 a V16)

> Bloco acrescentado em 2026-11-26 pela sessão de verificação, sem reescrever os blocos do backend e do frontend. Relatório completo em [`VERIFICACAO-V1-V16.md`](./VERIFICACAO-V1-V16.md).

- **V1 a V15 ✅** com frontend e backend juntos (Postgres local), conferindo console, rede e o JSON de cada resposta: a cega e o estoquista não recebem nenhum campo de valor; `stock_movements` não muda na validação nem no clique de "Ajustar estoque" (16 → 16 → 17 só ao confirmar em Movimentações); cozinheiro com `403` em 37 de 37 rotas; empresa B com `404`.
- **V16 ❌ parcial:** nenhuma tela rola a página na horizontal em 1280, 768 e 390 px, mas a maior parte das adaptações dos frames 13, 20 e 26 não existe (cartões por item no celular, gaveta do item no tablet, barra de total, ficha recolhida, filtros em painel). A lista tela a tela está no relatório. A pendência "Adaptações de celular e tablet" acima continua.
- **Corrigido nesta verificação** (Stock-Count 11, revisões 3 e 4): a conferência relia o resultado depois de pedir recontagem ou cancelar (três `409 RESULT_NOT_AVAILABLE`); a gaveta de rodadas mostrava "12 l" em vez de "12 L".
- **A decidir com o usuário:** na rotina diária, "Cancelar o dia" e "Iniciar" agem sobre hoje enquanto a linha mostra a atrasada (conforme a Stock-Count 03 e a 09 D6); sugestões menores (coluna de ações cortada com nomes longos em 1280 px, rascunho acima de 1.000 insumos habilitado, itens fora da recontagem editáveis na tela) no relatório.
- **Não verificado:** lotes do semi-preparado e excluídos com dados, medição aberta pelo estoquista na tela, parte do responsivo (❔ no relatório) e o fluxo real de Sales (o aviso de vendas foi exercitado com linhas manuais no banco local).

## Responsivo (Stock-Count 13)

> Bloco acrescentado em 2026-11-26 pela sessão do responsivo, sem reescrever os anteriores: a pendência "Adaptações de celular e tablet" do bloco do frontend e o V16 da verificação ficam resolvidos.

- **Feito:** as anotações dos frames 13, 20 e 26 em tablet (768) e celular (390), sem regressão em 1280: cartões por item, painel "Filtros", "+" com menu, busca e barras fixas no topo, ficha recolhível, gaveta do item na conferência, ações das tabelas sem corte. Base: `BaseTable stacked` (opt-in, UI-04 Revisão 7), `composables/useScreen.ts` (`usePhone`, `useTablet`) e `components/FiltersPanel.vue`.
- **Verificado no navegador:** 11 telas × 3 larguras sem rolagem da página e com `axe` sem violações; tabela em [`VERIFICACAO-V1-V16.md`](./VERIFICACAO-V1-V16.md), "Responsivo fechado em 2026-11-26".
- **Ficou como padrão do sistema (⚠️):** diálogos sem tela cheia no celular e o de insumos a 640 px no tablet (`BaseDialog`); indicadores um por linha no celular.
- **A decidir:** abas de escopo da avulsa cortando "Todos os insumos" em 1024 px (fora das larguras verificadas). Seguem as decisões abertas da verificação (rotina diária atrasada, rascunho acima de 1.000 insumos, itens fora da recontagem editáveis).

## Correções do usuário (Stock-Count 14)

> Bloco acrescentado em 2026-11-26 pela sessão das correções, sem reescrever os anteriores. Spec: [Stock-Count 14](../../specs/stock-count/completed/SPEC-14-FRONT-CORRECTIONS-STOCK-COUNT.md).

- **Feito (itens 1 a 8 da lista do usuário; do 8, só a barra de filtros da Medição):** troca de responsável visível na trilha do progresso, da conferência e do resultado; lotes esgotados fora da faixa de lotes; "Ajustar estoque" abre a "Nova Movimentação" na própria tela (ponte `shared/composables/useStockAdjustment.ts`, host `features/movements/components/StockAdjustmentHost.vue` no `App.vue`); acuracidade com cor por faixa; "Contagens" no lugar de "Execuções" e a aba antes de Rotinas; "Adicionar insumos" secundário; modalidade em cartões de opção; na Medição, abas e busca juntas no topo do cartão dos itens, com a busca no resto da linha (opção B2).
- **Contrato:** sem endpoint novo; `started` ganha `details.responsible`; `GET .../lots` sem lotes `depleted`. A Contagem continua sem escrever no livro-razão: o ajuste é o `POST /inventory/movements`.
- **Verificado no navegador:** 24 de 25 checagens, com `stock_movements` contado antes e depois (só muda ao confirmar no painel, e a tela continua no resultado entre ajustes). Relatório: [`VERIFICACAO-V1-V16.md`](./VERIFICACAO-V1-V16.md), "Correções de 2026-11-26".
- **Fora do escopo:** do item 8, o "Recolher grupos", as linhas de grupo e a Medição inteira numa tela (decisão do usuário).
- **A decidir / achado do componente:** a seta do teclado não troca o cartão de opção no navegador (modalidade e tipo da ficha técnica, `BaseOptionCardGroup`).

## Baixa pela contagem e pela etiqueta (Stock-Count 15 a 28)

> Bloco acrescentado em 2026-12-04 ao fim da série, sem reescrever os anteriores. Ele muda a frase do topo: **a validação da contagem agora escreve no livro-razão** (baixa do bruto pela contagem, do semi-preparado pela etiqueta). Decisões: [ADR-002](./adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md) e o [acordo](./ACORDO-CONTAGEM-E-ETIQUETA.md); andamento e commits: [`PROGRESSO-CONTAGEM-E-ETIQUETA.md`](./PROGRESSO-CONTAGEM-E-ETIQUETA.md).

| Área | Entrega | Spec |
|------|---------|------|
| Backend | Etiquetas no marcador da contagem; "Validar e baixar" com as pendências; estorno da validação | 15, 16, 17 |
| Backend | Relatório com consumo e CMV da semana; CMV por período no dia operacional; rotina "Todos os insumos"; aba "Perdas declaradas"; panelas, faturamento e eventos | 18, 23, 25, 27, 28 |
| Backend | Fim da reserva e da separação: código, rotas, tabelas (`76c98ea50f7d`) e o estado `separated` das etiquetas | 22 |
| Frontend | Etiquetas e pendências; resultado e estorno; relatório; CMV por período; rotina "Todos os insumos" | 19, 20, 21, 24, 26 |
| Outros módulos | Inventory 28 a 35, Production 20 e 21, Sales 20 e 21, Tech-spec 17 a 19, Transactions 20, Operational 09 a 11 | — |

**Pendências da série:**
- **Não verificado:** a suíte contra o Neon antes do PR (o usuário dispensou por ora em 2026-12-04). ~~O `downgrade -1` da migração `76c98ea50f7d`~~: verificado em 2026-12-04, com schema e dados (Revisão 3 da Stock-Count 22).
- ~~A Inventory 30 segue com a revisão R7 pendente~~: fechada em 2026-12-04 (Revisão 4 da Inventory 30; o código já cumpria a R7).
- O documento explicativo e o PDF do cliente são anteriores às Revisões 4 a 6 (§6 do progresso); P17, P23 e P25 com o cliente.
- ~~As cinco perguntas sobre o `shared`~~: fechadas pelo usuário e implementadas em 2026-12-04 (ícones no `BaseSegmentedControl`, tom `info` no `BaseAlert`, espaço `caption` no `BaseStatCard`, rótulo curto "Movimentações" no menu do cozinheiro, `PortionChips` e `LeftoverLabelDialog` apagados). O §9.5 da Stock-Count 24 passou a descrever os selos do G03 (escolha já registrada na Revisão 3).
- **Conferência com o Figma:** no navegador, para Inventory 32, Production 21 e Stock-Count 26 (L01, L03), e no responsivo para a Operational 10. A série inteira teve uma auditoria lendo o código contra os frames ([verificação](./VERIFICACAO-CONTAGEM-E-ETIQUETA.md), [anexo](./anexos/AUDITORIA-FIGMA-CONTAGEM-E-ETIQUETA.md)): das 2 altas, a G-1 foi corrigida e a I-1 ficou como está (decisão do usuário); as 17 médias e as 26 baixas seguem abertas; cerca de 45 frames secundários, os responsivos e os estados de erro e vazios não foram conferidos.

## Ciclos de fechamento e CMV fechado (ADR-003) — implementado

> **Atualização (2026-12-10):** a série foi implementada na `feat/count-and-label` (backend e frontend; verificação final C1 a C11 em 2026-12-07, com C8 ⛔). O texto abaixo é o do planejamento e foi mantido como registro; o estado real está no [`PROGRESSO-CONTAGEM-E-ETIQUETA.md`](./PROGRESSO-CONTAGEM-E-ETIQUETA.md) §8.

> Bloco acrescentado em 2026-12-06 pela sessão de planejamento, sem reescrever os anteriores. **Nada desta série está implementado**: o código continua como descrito no bloco "Baixa pela contagem e pela etiqueta". Decisões: [ADR-003](./adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) e o [acordo](./ACORDO-CONTAGEM-E-ETIQUETA.md), Revisão 7 (142 a 167). Specs, ordem, dependências e perguntas abertas: [índice do módulo](../../specs/stock-count/README.md#série-dos-ciclos-de-fechamento-adr-003-planejada).

| Lote | Specs (backlog) | O que vai mudar |
|------|-----------------|-----------------|
| Fechamento de ciclo e CMV | Inventory 37; Stock-Count 29 e 30; tela na Stock-Count 32 | Contagem "Todos os insumos" vira fechamento; parcial não fecha ciclo; contagem tardia datada no fechamento; CMV só de ciclos fechados, sem rateio, estimativa, dia a dia nem vendas; estorno em ciclo fechado com a data de hoje e "revisado em" |
| Leitura de etiqueta e pote | Inventory 38; Stock-Count 31; telas nas Inventory 41 e Production 23 | Leitura é baixa total (pote: o saldo inteiro); sem devolução nem sobra; o admin estorna a leitura; pote acima do saldo em mais de 5% é irregular, com nova etiqueta sugerida |
| OP e conclusão | Production 22 e 23 | Check "etiqueta lida" na conclusão; sem leitura dentro da OP; validade da ficha; cancelar com perda grava no livro até o saldo |
| Cozinheiro, PIN e perda | Inventory 39; Operational 12 e 13 | Perda grava no livro (insumo, lote, vencido com justificativa), com PIN no aparelho; só o admin estorna; o app do cozinheiro só consulta; Estoque com nome e unidade; sem "Minhas movimentações" |
| Movimentações do admin | Inventory 40; Transactions 21 | Saída, Perda e Ajuste de volta para admin e estoquista; sem a aba "Perdas declaradas" |
| Leitor | Inventory 42 | Só QR pela câmera; código digitado só para o admin |
| Processo de contagem e validação | Stock-Count 29, 31 e 32 | Insumo sem medição no fechamento como pendência que não bloqueia; etiqueta não lida classificada pelo validador; etiqueta usada achada corrigida pelo estorno |

**Divergências com o código confirmadas em 2026-12-06** (detalhe nas specs, §3 de cada uma): corte por contagem completa (`stock_count/database/repository.py:1345`, `complete_cuts`, usado em `services/cmv.py:133`); janelas, rateio e estimativa (`services/cmv.py`, linhas 87 a 99, 134 a 137 e 164 a 169); `CMV_PERIOD_MAX_DAYS = 366` em `constants.py`, contra os 135 dias da ADR-003 §8 (2); baixa automática da etiqueta não lida e do pote não lido (`services/write_off.py:186` a `:196`); quantidade exigida no pote (`inventory/services/label_uses.py:240`), devolução e sobra (`label_uses.py:341` e `:458`); estorno só de Entrada (`inventory/constants.py:44`, `REVERSIBLE_TYPES`) e sempre com a data da original (`inventory/services/movements.py:347`); rota de compra que recusa os tipos manuais (`inventory/routers/movements.py:28` a `:36`); perda declarada fora do livro, com edição pelo autor (`inventory/services/declared_losses.py`); descarte sem justificativa e aberto a todos os papéis no app (`inventory/services/lots.py:546`, `routers/lots.py:46`); rotas de escrita do app aceitando o cozinheiro (`CurrentContext` em leitura, perda, descarte, abrir, concluir e cancelar OP); validade herdada das leituras da OP (`inventory/services/production_output.py:62` a `:76` e `lots.create_lot`); conclusão da OP sem o check (`production/schemas/orders.py:97`); cancelamento com perda só declarado (`production/services/closing.py:258` a `:296`); "Digitar código" também no aparelho (`frontend/.../inventory/device/DeviceLabelReadingDialog.vue:64`); Estoque fechado ao cozinheiro (`frontend/.../inventory/route.ts:35`); sem `hypothesis` no `backend/pyproject.toml`. **Já atendem:** corte no primeiro envio (`services/measurements.py:341`), leitor só QR (`shared/components/BaseQrScanner/qr-decoder.ts:33` e `:59`), PIN criado pelo cozinheiro (`operational/services/pins.py:164`), operador sem PIN recusado (`pins.py:55`, `PIN_NOT_SET`), insumo inativo com saldo na composição do fechamento (`list_countable_item_ids`).

**Pendências da série:** nenhuma pergunta aberta: Q1 a Q10 foram respondidas em 2026-12-06 e aplicadas nas specs (Q4C é provisória, com a sugestão automática, Q4A, prevista numa spec própria); falta escrever Q8A e Q9A no acordo e na ADR-003; a rodada de design (as seis specs de frontend esperam por ela); a revisão do `AGENT.md` §1 e de `rules/backend-architecture.md` §4 (ADR-003 §9); P17, P23 e P25 com o cliente.
