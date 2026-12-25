# Stock-Count 09 — Rotinas (criar, editar e detalhes) e Contagem avulsa

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-26) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Stock-Count 03](./SPEC-03-ROUTINES-SCHEDULE-STOCK-COUNT.md) e [Stock-Count 04](./SPEC-04-EXECUTION-LIFECYCLE-STOCK-COUNT.md) (backend, Revisão 1), [Stock-Count 07](./SPEC-07-FRONT-BASE-OVERVIEW-STOCK-COUNT.md), [Stock-Count 08](./SPEC-08-FRONT-GROUPS-STOCK-COUNT.md), [UI 17](../../components/completed/SPEC-17-COUNT-BASE-COMPONENTS-UI.md) |
| Bloqueia     | [Stock-Count 10](./SPEC-10-FRONT-PROGRESS-MEASUREMENT-STOCK-COUNT.md) |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO.md) decisões 9 a 11, 13, 17, 19, 20, 22, 25, 35 e 37; Figma "6 · Rotina — Criar" (`1090:2`), "6-1 · Adicionar grupos" (`1092:26`), "7 · Rotina — Editar" (`1093:2`), "7-1 · Menu Ações" (`1093:323`), "8 · Rotina — Detalhes" (`1096:2`), "11 · Estados — Formulários" (`1100:2`, parte da rotina), "12 · Estados — Detalhes da rotina" (`1100:116`), "14 · Contagem avulsa — Nova" (`1105:2`), "14-1 · outros escopos" (`1105:284`), "19 · Estados — Avulsa, Progresso e Medição" (`1108:2`), "22 · Diálogos" (`1116:2`, o diálogo 2) e as anotações `1101:2` e `1109:2`, em [`figma/LINKS.md`](../../../docs/stock-count/archive/figma/LINKS.md); skill `design` |

> **Revisão (2026-12-21):** a contagem avulsa virou a "Nova Contagem" na [Stock-Count 55](./SPEC-55-FRONT-NEW-COUNT-NAME-CARDS-STOCK-COUNT.md): rota `/contagem/nova` (a `/contagem/avulsa` deixou de existir), nome obrigatório, parcial por grupo de insumo ou por insumo (sem categorias nem grupos de contagem) e seção "Cartões e responsáveis". `AdHocView`, `useAdHocForm` e o schema `ad-hoc-form` viraram `NewCountView`, `useNewCountForm` e `new-count-form`.

> **Revisão 6 (2026-12-14) — contagem completa ou parcial ([Stock-Count 37](./SPEC-37-FRONT-COUNT-KIND-STOCK-COUNT.md)):** "O que contar" da contagem avulsa passa a abrir com os cartões Completa e Parcial; as abas da Parcial são Insumos, Categorias e Grupos (a aba "Todos os insumos" saiu) e a Completa mostra o aviso dos grupos que contam no CMV.

> **Revisão (2026-12-21):** telas removidas na [Stock-Count 54](./SPEC-54-FRONT-OVERVIEW-NO-ROUTINES-STOCK-COUNT.md) — as telas de rotina (criar, editar, detalhe e histórico) e o "Cancelar o dia"; a contagem avulsa continua até a Stock-Count 55.

---

## 1. Objetivo

Quatro telas do **planejamento**:

1. **Rotina — criar e editar** (`/contagem/rotinas/nova`, `/contagem/rotinas/:routineId/editar`): nome, instruções, responsável padrão, modalidade, frequência e horário, os grupos, e a prévia das próximas ocorrências;
2. **Rotina — detalhes** (`/contagem/rotinas/:routineId`): a faixa da ocorrência atual, a configuração, o histórico de execuções, e as ações (iniciar ou continuar, pausar e retomar, cancelar o dia);
3. **Contagem avulsa** (`/contagem/avulsa`): escolher o que contar (todos, categorias, grupos ou itens), o resumo deduplicado, responsável, modalidade e instruções; salvar como rascunho ou iniciar.

## 2. Escopo

**Dentro do escopo**
- As quatro rotas, views, componentes, composables, schemas e testes; o service de rotinas e de execuções (criar, iniciar a ocorrência, cancelar o dia, pausar); a **memória do formulário da rotina** ao ir criar um grupo (§9.5).

**Fora do escopo**
- Progresso, medição, envio, atribuição e cancelamento da contagem (Stock-Count 10); conferência e validação (11); resultado e contagem corretiva (12); o formulário de grupo (08).
- O menu de três pontos da Visão Geral usa os mesmos itens de "Pausar", "Retomar" e "Cancelar o dia" que esta spec entrega nos hooks `useSetRoutineStatus` e `CancelDayDialog`; a Visão Geral os reutiliza (Stock-Count 07, `RoutineRowMenu`).

## 3. Inventário do Figma

| Tela | Texto exato |
|------|-------------|
| **Rotina — criar (`1090:2`)** | Breadcrumb "Início › Contagem › Nova rotina"; "Voltar para Contagem"; título "Criar Rotina de Contagem"; subtítulo "Defina o que contar, quem conta e com que frequência."; seção "Dados da rotina" · "Identificação, instruções e responsável padrão."; "Nome da rotina" (obrigatório); "Instruções para quem conta" (opcional, contador "104/1000"); "Responsável padrão" (select, "Marcos Silva (Estoquista)") e "Modalidade" (obrigatória, escolha "Cega" ou "Aberta"); textos de apoio "Quem recebe a contagem quando ela abre. Pode ser trocado em cada execução." e "Cega: quem conta não vê saldo, custo nem diferença. Só o admin escolhe Aberta, e a escolha não muda depois que a rotina inicia uma contagem."; seção "Frequência e programação" · "Quando a contagem deve abrir."; "Frequência" (Semanal), "Horário previsto" (08:30), "Fuso horário" ("America/Sao_Paulo (Brasília)", só leitura); "Dias da semana" (obrigatório; DOM SEG TER QUA QUI SEX SÁB); "Próximas ocorrências: Seg 24/11 · Seg 01/12 · Seg 08/12. O horário só ordena a lista do dia; o atraso conta por dia."; seção "Grupos de insumos" · "Os grupos que serão contados nesta rotina."; cada grupo: nome, "18 insumos", a descrição e "Remover"; resumo "3 grupos · 38 insumos únicos · 3 insumos aparecem em mais de um grupo e são contados uma vez."; botão tracejado "Adicionar grupo"; barra final "Cancelar" · "Salvar rotina" |
| **Adicionar grupos (`1092:26`)** | Diálogo "Adicionar grupos" · "Escolha os grupos ativos que entram na rotina."; busca "Buscar grupo por nome ou descrição..."; cada grupo com caixa, nome, "18 insumos" e descrição; o que já está na rotina desabilitado, com "Já está na rotina"; rodapé: link "Criar novo grupo" · "Cancelar" · "Adicionar 2 grupos" |
| **Rotina — editar (`1093:2`)** | Título "Editar Rotina de Contagem"; "Última alteração por Marcos Silva em 12/11/2026."; o aviso "As alterações valem a partir da próxima ocorrência. Contagens já abertas mantêm a configuração com que foram iniciadas."; a modalidade travada: "Modalidade travada: esta rotina já iniciou contagens e a modalidade não muda depois disso."; o botão final "Salvar alterações" |
| **Menu da rotina (`1093:323`)** | "Pausar rotina" e a dica "Pausar esconde as próximas ocorrências. As já gravadas permanecem."; (anotação 13) "Cancelar o dia"; para a rotina pausada, "Retomar rotina" |
| **Rotina — detalhes (`1096:2`)** | Breadcrumb "Início › Contagem › {nome}"; "Voltar para Contagem"; título com o selo "Ativa"; as instruções; botões "Editar rotina" (secundário) e "Continuar contagem" (primário) ou "Iniciar"; faixa "Ocorrência atual · Prevista para" com o código ("CT-0031"), a data ("Seg 24/11 · 08:30"), o selo "Em andamento" e "Progresso · 6 de 15 insumos · 40%" com a barra; cartão com "Recorrência" ("Semanal · Seg 08:30"), "Responsável" (avatar e nome), "Modalidade" ("Cega"), "Grupos" ("3 grupos · 38 insumos" e "Ver grupos"), e "Próxima: Seg 01/12"; seção "Histórico de execuções" · "Contagens desta rotina, da mais recente para a mais antiga."; filtros "Últimos 30 dias", "Responsável", "Situação"; colunas CÓDIGO · DATA · RESPONSÁVEL · SITUAÇÃO · ITENS · ACURÁCIA; linha: "CT-0027", "Seg 17/11" com "Concluída às 15:30", responsável, selo, "15 de 15" ou "14 de 15 · 1 excluído", "93%"; "Dia cancelado" com "—" e "—"; rodapé "Exibindo 1 a 5 de 12 execuções" |
| **Estados da rotina (`1100:2`, `1100:116`)** | Nome repetido: "Já existe uma rotina com este nome. Escolha outro nome."; sem dia: "Escolha ao menos um dia da semana."; sem grupo: "Nenhum grupo na rotina" · "Adicione ao menos um grupo ativo com insumos para salvar a rotina."; erro de rede: "Erro ao salvar" · "Não foi possível salvar. Verifique sua conexão e tente novamente." · "Tentar novamente"; carregando: esqueleto do formulário e dos três blocos do detalhe; histórico vazio: "Nenhuma execução ainda" · "As contagens desta rotina aparecem aqui assim que a primeira for iniciada."; erro: "Não foi possível carregar a rotina" · "Verifique sua conexão e tente novamente. Se o problema continuar, avise o administrador." · "Tentar novamente"; 404: "Rotina não encontrada"; **pausada:** selo "Pausada", sem o botão vermelho, o aviso "Rotina pausada. Nenhuma nova ocorrência será gerada; as já gravadas permanecem." e "Retomar rotina" no menu, o histórico visível |
| **Cancelar o dia (`1116:2`, diálogo 2)** | Título "Cancelar o dia desta rotina?"; "{rotina} · {Ter 18/11/2026} · Ocorrência atrasada"; "Motivo" (obrigatório) com o espaço "Explique por que este dia não será contado..." e o contador "0/500"; "O dia fica registrado como cancelado e deixa de contar como "não realizada". A rotina segue normalmente nas próximas datas."; "Voltar" · "Cancelar o dia" (desabilitado sem o motivo) |
| **Contagem avulsa (`1105:2`)** | Breadcrumb "Início › Nova contagem"; "Voltar para Contagem"; título "Nova Contagem Avulsa"; subtítulo "Escolha o que contar. Uma contagem avulsa abre uma vez e não se repete."; cartão "O que contar" · "Escolha como selecionar os insumos ativos." com as abas "Todos os insumos · Categorias · Grupos · Itens"; em Grupos: "Selecione um ou mais grupos ativos. Um insumo que está em mais de um grupo entra uma vez.", busca "Buscar grupo por nome..." e a lista com caixa, nome e "18 insumos"; cartão **"Resumo da contagem"** com o número grande ("38") e "insumos únicos", as abas "Por grupo" e "Avisos", cada grupo com seu total, e os avisos "3 insumos aparecem em mais de um grupo e entram uma vez.", "2 insumos inativos ficam de fora." e "Limite de 1.000 insumos por contagem."; cartão "Responsável e modalidade" · "Quem conta e se o saldo aparece durante a contagem." com "Responsável" e "Modalidade" (Cega/Aberta), os apoios "Só o admin escolhe. O estoquista cria a contagem para si." e "Cega: quem conta não vê saldo, custo nem diferença. Só o admin escolhe Aberta."; "Instruções para quem conta" (opcional); barra "Cancelar" · "Salvar rascunho" · "Iniciar contagem" |
| **Avulsa, outros escopos (`1105:284`)** | Todos: "Todos os insumos ativos entram na contagem: bruto, revenda e semi-preparado." e "212 insumos ativos"; Categorias: a lista com caixa por categoria e o total ("46 insumos em 2 categorias"); Itens: "Buscar insumo por nome ou código..." e "3 insumos selecionados" |
| **Avulsa, estados (`1108:2`)** | Carregando: esqueleto da lista e do resumo, botões desabilitados. Seleção vazia: "0" e "Nenhum insumo ativo na seleção. Escolha outro grupo, categoria ou item." Grande demais: "1.240" e "A seleção passa de 1.000 insumos. Divida em mais de uma contagem." (o "Iniciar contagem" fica desabilitado) |
| **Papéis e adaptação (`1101:2`, `1109:2`)** | Rotina: só o admin cria, edita e pausa; o estoquista é levado à Visão Geral; no detalhe o estoquista só vê "Iniciar" ou "Continuar contagem" nas rotinas em que é responsável, sem "Editar rotina" nem o menu, e vê o resultado só das contagens enviadas. Avulsa: o estoquista cria só para si, sempre cega (responsável e modalidade aparecem travados) e pode iniciar direto. Tablet: a ocorrência quebra em duas linhas, a configuração vira 2×2 e o histórico esconde "Itens"; o resumo da avulsa sobe para o topo, os escopos viram abas rolantes. Celular: tudo em coluna única, os chips quebram em duas linhas, "Adicionar grupo" em largura total, ações fixas no rodapé; o resumo da avulsa fica fixo no rodapé com "Iniciar contagem"; o histórico vira lista de cartões |

**Sobras e divergências do desenho (registradas):**
(a) o desenho só tem a frequência **Semanal**; "Diária", "Quinzenal" e "Mensal" seguem a mesma seção: Diária sem campo extra; **Mensal** com "Dia do mês" (1 a 31, apoio "Em meses mais curtos, vale o último dia."); **Quinzenal** com "A partir de" (data, apoio "A cada 14 dias a partir desta data."); propostos, a aprovar;
(b) "Criar novo grupo" dentro do seletor "não perde o formulário" (nota do Figma), mas o frame não mostra como: §9.5;
(c) o breadcrumb do desenho traz o nome da rotina ("Início › Contagem › Contagem Semanal de Bebidas"); o título é estático (Stock-Count 07 D2), com o nome no título da página;
(d) o desenho mostra a acurácia de **todas** as linhas só para o admin; a coluna não existe para o estoquista (frame 13);
(e) o menu de três pontos de cada linha do histórico leva direto ao resultado (achado 6.8): sem menu, um botão de três pontos sem cabeçalho;
(f) a avulsa mostra "Salvar rascunho"; o rascunho abre no progresso (Stock-Count 10) com o botão "Iniciar contagem".

## 4. Estrutura de arquivos

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/stock-count/route.ts` | alterar | Quatro filhas (§5) |
| `frontend/src/features/stock-count/service.ts` | alterar | Rotinas, prévia, responsáveis, ocorrências, execuções avulsas (§8) |
| `frontend/src/features/stock-count/store.ts` | criar | A memória do formulário da rotina (§9.5) |
| `frontend/src/features/stock-count/schemas/routine-form.schema.ts` | criar | Formulário da rotina |
| `frontend/src/features/stock-count/schemas/routine-detail.schema.ts` | criar | `RoutineOut` e a prévia |
| `frontend/src/features/stock-count/schemas/ad-hoc-form.schema.ts` | criar | Formulário da avulsa |
| `frontend/src/features/stock-count/schemas/preview.schema.ts` | criar | `PreviewOut` da avulsa |
| `frontend/src/features/stock-count/schemas/cancel-day.schema.ts` | criar | Formulário do cancelamento do dia |
| `frontend/src/features/stock-count/composables/useRoutine.ts` | criar | Um `RoutineOut` |
| `frontend/src/features/stock-count/composables/useRoutineForm.ts` | criar | Formulário e prévia |
| `frontend/src/features/stock-count/composables/useRoutinePreview.ts` | criar | `POST /routines/preview`, com atraso |
| `frontend/src/features/stock-count/composables/useSaveRoutine.ts` | criar | Criar e editar |
| `frontend/src/features/stock-count/composables/useSetRoutineStatus.ts` | criar | Pausar e retomar |
| `frontend/src/features/stock-count/composables/useStartOccurrence.ts` | criar | "Iniciar" |
| `frontend/src/features/stock-count/composables/useCancelDay.ts` | criar | "Cancelar o dia" |
| `frontend/src/features/stock-count/composables/useRoutineHistory.ts` | criar | Histórico (execuções da rotina) |
| `frontend/src/features/stock-count/composables/useAdHocForm.ts` | criar | Formulário da avulsa |
| `frontend/src/features/stock-count/composables/useSelectionPreview.ts` | criar | `POST /executions/preview`, com atraso |
| `frontend/src/features/stock-count/composables/useCreateExecution.ts` | criar | Rascunho e início |
| `frontend/src/features/stock-count/components/RoutineFormFields.vue` | criar | Dados da rotina |
| `frontend/src/features/stock-count/components/ScheduleFields.vue` | criar | Frequência, horário, dias e a prévia |
| `frontend/src/features/stock-count/components/RoutineGroupsSection.vue` | criar | Lista dos grupos e o resumo |
| `frontend/src/features/stock-count/components/AddGroupsDialog.vue` | criar | Seletor de grupos |
| `frontend/src/features/stock-count/components/RoutineHeaderCard.vue` | criar | Faixa da ocorrência e cartão de configuração |
| `frontend/src/features/stock-count/components/RoutineHistoryTable.vue` | criar | O histórico |
| `frontend/src/features/stock-count/components/CancelDayDialog.vue` | criar | O diálogo "Cancelar o dia" |
| `frontend/src/features/stock-count/components/SelectionScopeTabs.vue` | criar | As quatro formas de escolher |
| `frontend/src/features/stock-count/components/SelectionSummary.vue` | criar | O "Resumo da contagem" |
| `frontend/src/features/stock-count/components/CountSettingsFields.vue` | criar | Responsável, modalidade e instruções |
| `frontend/src/features/stock-count/views/RoutineFormView.vue` | criar | Criar e editar |
| `frontend/src/features/stock-count/views/RoutineDetailView.vue` | criar | Detalhes |
| `frontend/src/features/stock-count/views/AdHocView.vue` | criar | A avulsa |
| `frontend/src/features/stock-count/views/*.stories.ts` | criar | Stories (caso 40) |
| `frontend/src/features/stock-count/constants.ts`, `types.ts`, `utils.ts`, `fixtures.ts`, `README.md` | alterar | Opções, tipos, textos, exemplos |
| (testes) | criar | Casos 01 a 42, ao lado de cada arquivo |

Conferido no código (2026-11-25):
- **O que a Stock-Count 07 e 08 já deixam:** `requireAdmin`, `constants.ts` com os nomes de rota, `GroupOptionOut`, `useGroupOptions`, `useCategoryOptions` e `searchItems`; esta spec os reaproveita.
- Memória de formulário entre telas: o `sales` guarda o rascunho do lançamento **só em memória** (`features/sales/store.ts`, ADR-002 do `sales`: "recarregar volta ao envio com o aviso"); a mesma ideia serve aqui.
- `BaseSegmentedControl` serve à modalidade (escolha única) e aos escopos da avulsa; os dias da semana pedem o `BaseChipGroup` e o botão tracejado pede `BaseButton variant="dashed"`: a **UI 17**. `BaseProgress` (UI 17) desenha a barra da faixa da ocorrência.
- Os diálogos seguem o `BaseDialog` md de 512 px; `BaseTextarea` tem `counter` com `maxlength` (`BaseTextarea.vue:14-15`); `BaseSelect`, `BaseField` e `BaseInput` existem.
- O estoquista chega a `contagem-rotina` só pelas listas; a API devolve `can_start` por rotina (Stock-Count 03, Revisão 1), então a tela não repete a regra de papel.

## 5. Rota e navegação

| Caminho | Nome | `meta.title` | Acesso |
|---------|------|--------------|--------|
| `rotinas/nova` | `contagem-rotina-nova` | "Nova Rotina" | só admin (`requireAdmin`) |
| `rotinas/:routineId` | `contagem-rotina` | "Rotina" | admin e estoquista |
| `rotinas/:routineId/editar` | `contagem-rotina-editar` | "Editar Rotina" | só admin (`requireAdmin`) |
| `avulsa` | `contagem-avulsa` | "Contagem Avulsa" | admin e estoquista |

"Iniciar" e "Continuar contagem" levam a `contagem-execucao` (Stock-Count 10); "Ver resultado" e a linha do histórico levam ao destino da execução (`executionDestination`, Stock-Count 07 §9.2). "Voltar para Contagem" leva à Visão Geral.

## 6. Contrato consumido

`POST/GET/PATCH /stock-count/routines`, `PATCH /routines/{id}/status`, `POST /routines/preview`, `GET /responsibles`, `GET /groups/options`, `GET /executions?routine_id=`, `POST /routines/{id}/occurrences`, `POST /routines/{id}/occurrences/cancel`, `POST /executions/preview`, `POST /executions`; `GET /inventory/categories/options` e `GET /inventory/items`.

| Código | Onde | Mensagem na tela |
|--------|------|------------------|
| `ROUTINE_NAME_TAKEN` (409, `name`) | salvar | No campo: "Já existe uma rotina com este nome. Escolha outro nome." |
| `ROUTINE_RESPONSIBLE_INVALID` (422, `default_responsible_id`) | salvar | No campo: "Escolha um responsável ativo (administrador ou estoquista)." |
| `ROUTINE_GROUP_INVALID`, `ROUTINE_NO_ACTIVE_GROUPS` (422, `group_ids`) | salvar | No bloco de grupos: "Algum grupo escolhido não existe ou está inativo." e "Adicione ao menos um grupo ativo com insumos para salvar a rotina." |
| `ROUTINE_MODALITY_LOCKED` (409, `modality`) | salvar | "Esta rotina já iniciou contagens. A modalidade não muda depois disso." e o campo volta ao valor salvo |
| `ROUTINE_NOT_FOUND` (404) | abrir, salvar | "Rotina não encontrada" |
| `ROUTINE_PAUSED` (409) | iniciar, cancelar o dia | "A rotina está pausada. Retome-a para iniciar." |
| `OCCURRENCE_BLOCKED_BY_OPEN` (409) | iniciar | "Conclua ou cancele a contagem {código} antes de iniciar outra desta rotina." |
| `OCCURRENCE_INVALID_DATE`, `OCCURRENCE_ALREADY_STARTED`, `OCCURRENCE_CANCELLED` (422/409) | iniciar, cancelar o dia | "Esta data não pode ser iniciada.", "Este dia já foi iniciado e não pode ser cancelado.", "Este dia foi cancelado." e a tela recarrega a rotina |
| `ROUTINE_NO_ACTIVE_GROUPS` (422, sem campo) | iniciar | "A rotina não tem grupo ativo. Revise a rotina." |
| `RESPONSIBLE_INVALID` (422, `responsible_id`) | iniciar, avulsa | "O responsável padrão foi desativado. Escolha outro." (no diálogo de início, §9.3) e, na avulsa, "Escolha um responsável ativo (administrador ou estoquista)." |
| `SELECTION_EMPTY`, `SELECTION_TOO_LARGE`, `SELECTION_INVALID` (422) | avulsa | "Nenhum insumo ativo na seleção. Escolha outro grupo, categoria ou item.", "A seleção passa de 1.000 insumos. Divida em mais de uma contagem.", "Algum item da seleção não existe ou está inativo." |
| `EXECUTION_ACTION_FORBIDDEN` (403) | avulsa | "Você não pode fazer esta ação." (não deve ocorrer: os campos do estoquista já vêm travados) |
| Rede ou 5xx | qualquer | O estado de erro do frame ou o bloco "Erro ao salvar" |

## 7. Schemas e tipos

Respostas: `RoutineOut` e `RoutinePreviewOut`, `ResponsibleOut` (Stock-Count 03 §5, Revisão 1), `ExecutionOut` e `PreviewOut` (Stock-Count 04 §5, Revisão 1). Formulário da rotina (`routine-form.schema.ts`): `name` (2 a 120), `instructions` (até 1000, opcional), `defaultResponsibleId`, `modality`, `frequency`, `weekdays` (1 a 7 dias distintos, só semanal), `monthDay` (1 a 31, só mensal), `startsOn` (só quinzenal, data), `scheduledTime` (`HH:MM`), `groups` (1 a 20, sem repetidos); regras cruzadas por frequência como no backend (`weekly` exige dias, `monthly` o dia do mês, as outras recusam os dois). Avulsa (`ad-hoc-form.schema.ts`): `scope` (`all` · `categories` · `groups` · `items`), `categoryIds`, `groupIds`, `itemIds` (só o do escopo, com ao menos 1 fora de `all`), `responsibleId`, `modality`, `instructions` (até 1000). Cancelar o dia: `reason` de 10 a 500 caracteres.

## 8. Dados

`service.ts` ganha `getRoutine(id)`, `createRoutine`, `updateRoutine`, `setRoutineStatus`, `previewRoutine`, `startOccurrence(routineId, date, responsibleId?)`, `cancelDay(routineId, date, reason)`, `previewSelection(body)`, `createExecution(body)` e, no histórico, `listExecutions({ routine_id, ... })` (da Stock-Count 07). Chaves `stockCountKeys.routine(id)`, `.routineHistory(id, query)`, `.selectionPreview(body)`; as escritas invalidam `['stock-count']`. Filtros do histórico na URL: `?periodo=30-dias|90-dias|todo&responsavel=&situacao=&pagina=` (padrão 30 dias; o responsável só para o admin). Prévia da rotina: `POST /routines/preview` 400 ms depois da última mudança de frequência, dias, dia do mês, data inicial ou grupos; prévia da avulsa: `POST /executions/preview` 400 ms depois de mudar a seleção.

## 9. Componentes

1. **`RoutineFormView.vue`:** `useRoutineForm` (TanStack Form + schema); na edição, só envia o que mudou (`PATCH`); o aviso "As alterações valem a partir da próxima ocorrência..." no topo da edição; a modalidade vem **travada** (`modality_locked`) com o texto do frame; o seletor de modalidade tem "Aberta" desabilitado para quem não é admin (só o admin chega aqui, então sempre habilitado). "Salvar rotina" ou "Salvar alterações" com `loading`; sair com alterações pede "Descartar as alterações?".
2. **`ScheduleFields.vue`:** `BaseSelect` de frequência (Diária, Semanal, Quinzenal, Mensal), horário (`type="time"`), fuso (select desabilitado com "America/Sao_Paulo (Brasília)", decisão 9), `BaseChipGroup` (UI 17) dos dias, "Dia do mês" (mensal) e "A partir de" (quinzenal); **a prévia**: "Próximas ocorrências: {3 datas}" e a frase "O horário só ordena a lista do dia; o atraso conta por dia." vindas de `previewRoutine` (nenhum cálculo de calendário no frontend, decisão 37); sem dados suficientes mostra "Preencha a frequência para ver as próximas ocorrências."
3. **`RoutineGroupsSection.vue`:** a lista dos grupos escolhidos (nome, "N insumos", descrição, "Remover"), o resumo "{N} grupos · {U} insumos únicos · {S} insumos aparecem em mais de um grupo e são contados uma vez." (de `group_count`, `unique_item_count` e `shared_item_count` da prévia; a frase dos repetidos só aparece com `S > 0`) e o botão `BaseButton variant="dashed"` "Adicionar grupo" (`leadingIcon` `Plus`). Sem grupo: "Nenhum grupo na rotina" · "Adicione ao menos um grupo ativo com insumos para salvar a rotina." Um grupo que ficou inativo depois aparece com o selo "Inativo" e não conta para a regra de "ao menos um ativo".
4. **`AddGroupsDialog.vue`:** `BaseDialog` md; lê `GET /groups/options` (grupos ativos, até 200) e filtra no cliente pela busca (nome ou descrição); o que já está na rotina fica desabilitado com "Já está na rotina"; "Adicionar N grupos" fica desabilitado com 0; o link "Criar novo grupo" segue o §9.5.
5. **Memória do formulário (`store.ts`):** o store Pinia `useRoutineDraftStore` guarda **só em memória** os valores do formulário e o modo (nova ou editar, com o id). "Criar novo grupo" grava os valores, fecha o diálogo e vai a `contagem-grupo-novo?retorno=contagem-rotina-nova` (ou `...-editar` com o id no estado do store); ao salvar o grupo, a Stock-Count 08 volta à rotina, e o formulário **relê o store**, acrescenta o grupo recém-criado (o `id` volta no estado de navegação `createdGroupId`) e limpa o store. Salvar, cancelar ou recarregar a página também limpam: recarregar volta ao formulário vazio, como o rascunho do lançamento do `sales`.
6. **`RoutineDetailView.vue`:** `RoutineHeaderCard` (faixa e cartão), o aviso de pausada, o histórico (`RoutineHistoryTable`: `BaseTable` com as colunas do §3, filtros "Últimos 30 dias", "Responsável" e "Situação" em `BaseFilterBar`, rodapé "Exibindo X a Y de N execuções"; a coluna Acurácia some para o estoquista; a coluna final é um botão de três pontos **sem cabeçalho** que leva ao destino da execução (§3 e); "Dia cancelado" não tem ação). Botão primário: "Continuar contagem" se `open_execution` existe (leva ao progresso); "Iniciar" se `can_start` é verdadeiro (inicia `startable_date`: `useStartOccurrence`; sucesso leva ao progresso da nova execução); nenhum dos dois caso contrário. Se o `startOccurrence` responde que o responsável padrão foi desativado, abre o diálogo "Quem conta?" com o seletor de responsáveis (só admin) e repete o início com `responsible_id`. Menu de três pontos (só admin): "Pausar rotina" ou "Retomar rotina" e "Cancelar o dia" (visível só com `startable_date`; abre `CancelDayDialog` para essa data).
7. **`CancelDayDialog.vue`:** o diálogo do frame; "Cancelar o dia" fica desabilitado com o motivo abaixo de 10 caracteres; sucesso mostra "Dia cancelado." e recarrega a rotina; depois do cancelamento a ocorrência some do detalhe e da lista (`startable_date` vira `null`).
8. **`AdHocView.vue`:** `SelectionScopeTabs` (`BaseSegmentedControl`: "Todos os insumos", "Categorias", "Grupos", "Itens"; o texto de apoio muda com a aba), `SelectionSummary` (o número grande, "insumos únicos", as abas "Por grupo" e "Avisos" quando o escopo é de grupos, e os avisos do `PreviewOut`: `skipped_inactive` → "{N} insumos inativos ficam de fora."; soma dos totais dos grupos menos `item_count` → "{N} insumos aparecem em mais de um grupo e entram uma vez."; sempre "Limite de 1.000 insumos por contagem."; `item_count = 0` → o aviso de seleção vazia; `too_large` → o de seleção grande, e o "Iniciar contagem" desabilita nos dois), `CountSettingsFields` (responsável, modalidade, instruções) e a barra "Cancelar" · "Salvar rascunho" · "Iniciar contagem". **Admin:** o responsável vem do `GET /responsibles` (padrão: ele mesmo) e a modalidade é livre (padrão "Cega"). **Estoquista:** o responsável é ele mesmo e a modalidade "Cega", **travados** (campos desabilitados, com o apoio do frame). Categorias vêm de `GET /inventory/categories/options`; itens de `searchItems` (Stock-Count 08). "Salvar rascunho" cria `POST /executions` (`start: false`) e vai ao progresso; "Iniciar contagem", com `start: true`.
9. **Responsivo:** no celular o resumo fica fixo no rodapé da tela, acima da barra, com o número e o "Iniciar contagem".

## 10. Ações e erros

Criar rotina: sucesso vai ao detalhe com "Rotina criada."; editar: "Rotina atualizada."; pausar e retomar: "Rotina pausada." e "Rotina retomada."; iniciar: abre o progresso; avulsa: abre o progresso. Falha de rede ao salvar: o bloco "Erro ao salvar" e o formulário preenchido. Os erros de campo vão ao campo do frame; os de estado (`OCCURRENCE_*`, `ROUTINE_PAUSED`) vão a um `BaseAlert` vermelho no topo e recarregam a rotina. O `404` mostra "Rotina não encontrada" com "Voltar para Contagem".

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A memória do formulário da rotina vive no store, só em memória | "Criar novo grupo" não pode perder o formulário (nota do Figma) e rascunho persistente no navegador não é regra do projeto; é o padrão do `sales` (ADR-002) |
| D2 | A prévia das ocorrências vem do servidor (`POST /routines/preview`) | Calcular quinzenal e mês curto no navegador duplicaria a regra (decisão 37) |
| D3 | "Iniciar" usa `startable_date` e o botão some sem `can_start` | A API já decide por papel, pausa e execução aberta; a tela não repete a regra |
| D4 | O estoquista cria avulsa só para si, cega, com os campos travados | Matriz de papéis (decisão 13) e modalidade aberta só do admin (decisão 17) |
| D5 | Frequências sem desenho (Diária, Quinzenal, Mensal) seguem a seção da Semanal com um campo extra cada | O desenho só traz a Semanal; os campos extras são os do backend (`month_day`, `starts_on`), a aprovar |
| D6 | O diálogo "Cancelar o dia" só atua em `startable_date` | O desenho e o menu falam da ocorrência atrasada ou de hoje; cancelar um feriado futuro (backend, D5 da Stock-Count 04) não tem tela na V1 |
| D7 | "Salvar rascunho" abre o progresso | O desenho não mostra a tela do rascunho; o progresso com "Iniciar contagem" (Stock-Count 10) a cobre |
| D8 | Grupo que ficou inativo na rotina continua na lista, com selo, e não conta como ativo | A regra "ao menos um grupo ativo" é do servidor (`ROUTINE_NO_ACTIVE_GROUPS`) |

## 12. Ajustes em outras specs e regras

- **Stock-Count 07:** o menu da linha da rotina e o botão "Nova rotina" passam a apontar para rotas que existem; o `RoutineRowMenu` usa `useSetRoutineStatus` e `CancelDayDialog`.
- **Stock-Count 08:** o `?retorno=` e o `createdGroupId` no estado de navegação (a 08 já aceita o primeiro; o segundo é acrescentado ao salvar com retorno: `router.push({ name: retorno, state: { createdGroupId } })`).
- **UI 17:** `BaseChipGroup`, `BaseProgress` e o `BaseButton` tracejado precisam estar prontos.
- `AGENT.md` §1, `CODEMAP.md` e README de código: ao concluir a série. **Testes existentes:** nenhum quebra.

## 13. Critérios de aceite

- [x] O admin cria e edita rotinas com as quatro frequências, vê a prévia das ocorrências e dos insumos únicos, e a modalidade fica travada depois da primeira contagem iniciada.
- [x] "Criar novo grupo" a partir da rotina volta ao formulário **com tudo preenchido** e o grupo novo já escolhido.
- [x] O detalhe mostra a ocorrência atual, a configuração e o histórico (acurácia só para o admin); "Iniciar", "Continuar contagem", "Pausar", "Retomar" e "Cancelar o dia" funcionam e respeitam o papel.
- [x] A avulsa cobre os quatro escopos, mostra o resumo deduplicado e os avisos, salva rascunho e inicia; o estoquista só cria cega e para si.
- [x] Estados de carregando, vazio e erro como nos frames 11, 12 e 19; `vue-tsc`, lint e `npm run test` inteiros verdes; `axe` sem violações; verificação visual (skill `design`) em 1440, 768 e 390 px.

## 14. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `schemas/routine-form.schema.test.ts` | Nome, instruções, horário, grupos fora dos limites | Cada um recusado com a mensagem do frame |
| 02 | `schemas/routine-form.schema.test.ts` | Semanal sem dia; mensal sem dia do mês; diária com dias | Inválidos; a mensagem "Escolha ao menos um dia da semana." |
| 03 | `schemas/ad-hoc-form.schema.test.ts` | Escopo `groups` sem grupo; `all` com grupos | Inválidos; `all` aceita sem seleção |
| 04 | `service.test.ts` | `startOccurrence`, `cancelDay`, `previewSelection`, `createExecution` | Rotas e corpos certos |
| 05 | `composables/useRoutinePreview.test.ts` | Mudar os dias três vezes seguidas | Uma só chamada, 400 ms depois |
| 06 | `components/ScheduleFields.test.ts` | Frequência semanal; mensal; quinzenal; diária | Dias; "Dia do mês"; "A partir de"; nada extra |
| 07 | `components/ScheduleFields.test.ts` | A prévia | As três datas e a frase do frame; sem dados, o texto de preencher |
| 08 | `components/RoutineGroupsSection.test.ts` | Três grupos com 3 repetidos | "3 grupos · 38 insumos únicos · 3 insumos aparecem em mais de um grupo..." |
| 09 | `components/RoutineGroupsSection.test.ts` | Sem repetidos; sem grupos; grupo inativo | Sem a frase; o bloco vazio do frame; selo "Inativo" |
| 10 | `components/AddGroupsDialog.test.ts` | Buscar; marcar dois; "Adicionar 2 grupos" | Emite os dois; os já na rotina desabilitados |
| 11 | `store.test.ts` | Gravar, ler e limpar a memória | Só em memória; nada no `localStorage` |
| 12 | `composables/useSaveRoutine.test.ts` | Criar com sucesso | `POST` com os campos certos; vai ao detalhe; "Rotina criada." |
| 13 | `composables/useSaveRoutine.test.ts` | Editar só o nome | `PATCH` só com `name` |
| 14 | `composables/useSaveRoutine.test.ts` | `ROUTINE_NAME_TAKEN`, `ROUTINE_RESPONSIBLE_INVALID`, `ROUTINE_NO_ACTIVE_GROUPS`, `ROUTINE_MODALITY_LOCKED`, rede | Erro no campo certo, no bloco, no campo (modalidade volta ao salvo) e "Erro ao salvar" com o formulário intacto |
| 15 | `views/RoutineFormView.test.ts` | "Criar novo grupo" e voltar com `createdGroupId` | O formulário volta preenchido e com o grupo novo escolhido |
| 16 | `views/RoutineFormView.test.ts` | Edição de rotina com `modality_locked` | O campo travado com o texto do frame |
| 17 | `views/RoutineFormView.test.ts` | Estoquista abre as rotas de criar e editar | Redireciona à Visão Geral |
| 18 | `views/RoutineFormView.test.ts` | Sair com alterações | Pede "Descartar as alterações?" |
| 19 | `components/RoutineHeaderCard.test.ts` | Execução aberta 6 de 15 | "CT-0031", "Em andamento" e a barra a 40% com o rótulo acessível |
| 20 | `components/RoutineHistoryTable.test.ts` | Linhas: concluída, dia cancelado, "14 de 15 · 1 excluído" | Textos, acurácia e o botão de três pontos sem cabeçalho |
| 21 | `components/RoutineHistoryTable.test.ts` | Estoquista | Sem a coluna Acurácia e sem o filtro de responsável |
| 22 | `views/RoutineDetailView.test.ts` | Rotina com `open_execution` | "Continuar contagem" leva ao progresso |
| 23 | `views/RoutineDetailView.test.ts` | `can_start` verdadeiro; falso | "Iniciar" inicia `startable_date` e abre o progresso; nenhum botão |
| 24 | `views/RoutineDetailView.test.ts` | `startOccurrence` responde que o responsável foi desativado | O diálogo "Quem conta?" e o reenvio com `responsible_id` |
| 25 | `views/RoutineDetailView.test.ts` | `OCCURRENCE_BLOCKED_BY_OPEN` | O alerta com o código e a recarga |
| 26 | `views/RoutineDetailView.test.ts` | Rotina pausada | Selo "Pausada", o aviso, sem botão vermelho e "Retomar rotina" no menu |
| 27 | `views/RoutineDetailView.test.ts` | Histórico vazio; erro; 404 | Os textos do frame 12 |
| 28 | `views/RoutineDetailView.test.ts` | Estoquista responsável; não responsável | Só "Iniciar"/"Continuar"; sem botões |
| 29 | `components/CancelDayDialog.test.ts` | Motivo de 5 e de 12 caracteres; 501 | Desabilitado; habilitado; contador e recusa |
| 30 | `composables/useCancelDay.test.ts` | Sucesso; `OCCURRENCE_ALREADY_STARTED` | "Dia cancelado." e recarga; o alerta |
| 31 | `composables/useSetRoutineStatus.test.ts` | Pausar e retomar | `PATCH /status`; invalida; avisos |
| 32 | `components/SelectionScopeTabs.test.ts` | Trocar a aba | A seleção da outra aba se mantém ao voltar; o apoio muda |
| 33 | `components/SelectionSummary.test.ts` | Grupos com repetidos e inativos | Número, totais por grupo e os avisos do §9.8 |
| 34 | `components/SelectionSummary.test.ts` | `item_count` 0; `too_large` | Os avisos do frame 19 e o botão desabilitado |
| 35 | `components/CountSettingsFields.test.ts` | Admin; estoquista | Campos livres; travados com o apoio |
| 36 | `composables/useCreateExecution.test.ts` | "Salvar rascunho"; "Iniciar contagem" | `start` falso e verdadeiro; abre o progresso |
| 37 | `composables/useCreateExecution.test.ts` | `SELECTION_*`, `RESPONSIBLE_INVALID`, rede | Mensagens do §6 |
| 38 | `views/AdHocView.test.ts` | Os quatro escopos | O corpo certo de cada um |
| 39 | `views/AdHocView.test.ts` | Estados: carregando, erro, 404 | Esqueleto; bloco de erro |
| 40 | stories | "Rotina — criar/editar/detalhes", "Pausada", "Avulsa" em cada escopo | `axe` sem violações |
| 41 | `route.test.ts` | Rotas e `meta.title`; `requireAdmin` nas de criar e editar | Nomes e acesso certos |
| 42 | `views/RoutineDetailView.test.ts` | O menu da linha do histórico | Leva ao destino da execução; "Dia cancelado" sem ação |

> **Revisão 1 (2026-11-26), na implementação:**
> - **Contrato real:** a faixa "Ocorrência atual" lê o progresso em `GET /executions/{id}` (o `open_execution` da rotina traz só `id`, `code` e `status`): o service ganhou `getExecution` e a feature o `composables/useExecution.ts` (a Stock-Count 10 o reaproveita). `OCCURRENCE_BLOCKED_BY_OPEN` já vem com o código na mensagem do servidor, que a tela mostra como veio. `POST /routines/preview` só recebe o calendário coerente com a frequência: sem os dias (semanal), o dia do mês (mensal) ou a data inicial (quinzenal) a tela não pergunta e mostra "Preencha a frequência para ver as próximas ocorrências.".
> - **Campos sem tipo no `BaseInput`:** o `BaseInput` não aceita `type="time"` nem `type="date"`. "Horário previsto" usa máscara `##:##` e "A partir de" usa `dd/mm/aaaa`, devolvida como `YYYY-MM-DD` (uma data impossível fica como digitada, com o erro do campo). Ampliar o `BaseInput` é mudança em `shared/` e fica como sugestão.
> - **Textos decididos aqui (sem frame):** apoio das abas Categorias ("Selecione uma ou mais categorias. Entram os insumos ativos de cada uma.") e Itens ("Busque e escolha os insumos ativos que entram na contagem."); "Não foi possível carregar as opções" (avulsa); "Não foi possível carregar o histórico"; "Nenhuma execução encontrada" com filtros; "Não foi possível mudar a situação da rotina. Tente novamente."; "Não foi possível concluir a ação. Verifique sua conexão e tente novamente." (rede em iniciar e cancelar o dia); "Ocorrência de hoje" no diálogo quando a data não está atrasada; o título do diálogo "Quem conta?" com "O responsável padrão foi desativado. Escolha outro.". Sem ocorrência aberta, a faixa mostra "Próxima ocorrência" com o selo "Programada" ou "Atrasada"; a rotina pausada não tem faixa.
> - **"Ver grupos"** abre a lista dos grupos da rotina no próprio cartão (o frame não diz o destino).
> - **Overview (§12):** o menu da linha da rotina da Visão Geral ganhou "Cancelar o dia" (só com `startable_date` e sem execução aberta) e passa a pausar e retomar de verdade, com o aviso no topo.
> - **Formulário da avulsa:** o validador do formulário é uma função (só a lista da aba aberta é conferida; as outras ficam guardadas, caso 32). Como os campos não são `form.Field`, o erro de um envio recusado ficava preso e travava o próximo: o envio da avulsa e o da rotina rodam `form.validate('submit')` antes do `handleSubmit` (aprendizado em `docs/_shared/learn/2026-11-26-form-level-validator-error-sticks.md`).
> - **Aparência, padrões do sistema sobre o frame:** rótulos em caixa alta do `BaseField` (também "Modalidade" e "Dias da semana"), sem o asterisco; a modalidade sem ícones (o `BaseSegmentedControl` só tem texto); o resumo da avulsa em três colunas no desktop, sem as abas "Por grupo"/"Avisos" (os dois blocos cabem lado a lado); no celular as abas de escopo rolam de lado com o rótulo inteiro, a barra de ações fica fixa no rodapé com o total de insumos e sem "Cancelar" (o "Voltar para Contagem" fica no topo), o histórico da rotina rola de lado em vez de virar cartões (como a Visão Geral) e o "Continuar contagem"/"Iniciar" ocupa a linha inteira.
> - **Fora da lista:** `composables/useHistoryFilters.ts` (filtros do histórico na URL), `composables/useExecution.ts`, `utils.ts` (`weekdayDay`, `historyDays`, `historyStage`, `historyItems`, `accuracyText`, `instantTime`, `occurrenceError`), `schemas/filters.schema.ts` (histórico), `constants.ts` (chaves e opções), `components/RoutineRowMenu.vue`, `RoutinesTable.vue` e `views/StockCountView.vue` (§12), `views/GroupFormView.test.ts` (um caso de reenvio, que já passava) e `README.md` da feature.
> - **Verificação:** 66 testes novos (casos 01 a 42 e os de apoio), suíte inteira do frontend (276 arquivos, 2101 testes), `vue-tsc` e lint; axe sem violações nas 12 stories (Rotina: Criar, Editar, Erros ao salvar, Adicionar grupos; Detalhes, Pausada, Histórico vazio; Avulsa: Grupos, Todos, Grande demais, Itens, Estoquista); Storybook no Chromium a 960 px de conteúdo, 768 e 390, sem rolagem horizontal da página, comparado com `1090:2`, `1096:2`, `1100:116`, `1105:2`, `1105:284` e `1108:2` por `get_screenshot`.

> **Revisão 2 (2026-11-26), correções do usuário ([Stock-Count 14](./SPEC-14-FRONT-CORRECTIONS-STOCK-COUNT.md), itens 4, 5 e 7):** a modalidade (rotina, avulsa e corretiva) passa a dois cartões de opção (`ModalityCards` sobre `BaseOptionCardGroup`, como o tipo da ficha técnica), na largura toda, com a trava da decisão 35 e a do estoquista como cartões desabilitados; "Histórico de execuções" vira "Histórico de contagens"; a acurácia do histórico tem a cor da faixa (Stock-Count 14 §6.4). Design superado pela correção.

> **Revisão 3 (2026-12-04), [Stock-Count 26](./SPEC-26-FRONT-ALL-ITEMS-ROUTINE-STOCK-COUNT.md):** o formulário da rotina ganhou a seção "O que contar" ("Todos os insumos" ou "Grupos"), e a rotina nova abre em "Todos"; a seção de grupos virou o conteúdo de "Grupos", sem título próprio, e a mensagem de nenhum grupo passou a "Escolha ao menos 1 grupo, ou conte todos os insumos."; o cartão do detalhe passou a "O que conta"; o aviso do salvar virou `{ text, tone }` no estado da navegação; o `SELECTION_EMPTY` da avulsa "todos" tem texto próprio.

> **Revisão 4 (2026-12-04) — verificação ponta a ponta, F15:** a "Nova contagem" abre na aba "Todos os insumos" (`useAdHocForm`, `scope: 'all'`), e o campo do horário da rotina seleciona o valor ao receber o foco, para digitar por cima.

> **Revisão 5 (2026-12-07), revisão de frontend da série ADR-003 (decisões 168 a 178):** sem mudança nesta spec. Esta spec não cita leitura de etiquetas, validação nem o chip "Fecha o ciclo" (decisão 176, Stock-Count 32), e os frames desta spec não têm o rótulo "Esperado" da A3.
