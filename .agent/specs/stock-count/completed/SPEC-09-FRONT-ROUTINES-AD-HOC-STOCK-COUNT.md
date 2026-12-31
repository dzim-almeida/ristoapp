# Stock-Count 09 — Rotinas (criar, editar e detalhes) e Contagem avulsa

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-26) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Stock-Count 03](./SPEC-03-ROUTINES-SCHEDULE-STOCK-COUNT.md) e [Stock-Count 04](./SPEC-04-EXECUTION-LIFECYCLE-STOCK-COUNT.md) (backend, Revisão 1), [Stock-Count 07](./SPEC-07-FRONT-BASE-OVERVIEW-STOCK-COUNT.md), [Stock-Count 08](./SPEC-08-FRONT-GROUPS-STOCK-COUNT.md), [UI 17](../../components/completed/SPEC-17-COUNT-BASE-COMPONENTS-UI.md) |
| Bloqueia     | [Stock-Count 10](./SPEC-10-FRONT-PROGRESS-MEASUREMENT-STOCK-COUNT.md) |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO.md) decisões 9 a 11, 13, 17, 19, 20, 22, 25, 35 e 37; Figma "6 · Rotina — Criar" (`1090:2`), "6-1 · Adicionar grupos" (`1092:26`), "7 · Rotina — Editar" (`1093:2`), "7-1 · Menu Ações" (`1093:323`), "8 · Rotina — Detalhes" (`1096:2`), "11 · Estados — Formulários" (`1100:2`, parte da rotina), "12 · Estados — Detalhes da rotina" (`1100:116`), "14 · Contagem avulsa — Nova" (`1105:2`), "14-1 · outros escopos" (`1105:284`), "19 · Estados — Avulsa, Progresso e Medição" (`1108:2`), "22 · Diálogos" (`1116:2`, o diálogo 2) e as anotações `1101:2` e `1109:2`, em `figma/LINKS.md` (arquivo removido); skill `design` |

> **Revisão (2026-12-21):** a contagem avulsa virou a "Nova Contagem" na [Stock-Count 55](./SPEC-55-FRONT-NEW-COUNT-NAME-CARDS-STOCK-COUNT.md): rota `/contagem/nova` (a `/contagem/avulsa` deixou de existir), nome obrigatório, parcial por grupo de insumo ou por insumo (sem categorias nem grupos de contagem) e seção "Cartões e responsáveis". `AdHocView`, `useAdHocForm` e o schema `ad-hoc-form` viraram `NewCountView`, `useNewCountForm` e `new-count-form`.

> **Revisão 6 (2026-12-14, [Stock-Count 37](./SPEC-37-FRONT-COUNT-KIND-STOCK-COUNT.md)):** "O que contar" da avulsa abre com os cartões Completa e Parcial; as abas da Parcial são Insumos, Categorias e Grupos (a aba "Todos os insumos" saiu) e a Completa mostra o aviso dos grupos que contam no CMV.


> **Revisão (2026-12-21):** telas removidas na [Stock-Count 54](./SPEC-54-FRONT-OVERVIEW-NO-ROUTINES-STOCK-COUNT.md) — as telas de rotina (criar, editar, detalhe e histórico) e o "Cancelar o dia"; a contagem avulsa continua até a Stock-Count 55.

---

## 1. Objetivo

Telas do **planejamento**: **Rotina — criar e editar** (`/contagem/rotinas/nova`, `/contagem/rotinas/:routineId/editar`: nome, instruções, responsável padrão, modalidade, frequência e horário, grupos e prévia das próximas ocorrências); **Rotina — detalhes** (`/contagem/rotinas/:routineId`: faixa da ocorrência atual, configuração, histórico de execuções e ações iniciar/continuar, pausar/retomar, cancelar o dia); **Contagem avulsa** (`/contagem/avulsa`: escolher o que contar, resumo deduplicado, responsável, modalidade e instruções; salvar rascunho ou iniciar).

## 2. Escopo

**Dentro:** as quatro rotas, views, componentes, composables, schemas e testes; o service de rotinas e execuções (criar, iniciar a ocorrência, cancelar o dia, pausar); a **memória do formulário da rotina** ao criar um grupo (§9.5).

**Fora:** progresso, medição, envio, atribuição e cancelamento da contagem (10); conferência e validação (11); resultado e corretiva (12); formulário de grupo (08). "Pausar", "Retomar" e "Cancelar o dia" da Visão Geral reaproveitam `useSetRoutineStatus` e `CancelDayDialog` daqui (07, `RoutineRowMenu`).

## 3. Inventário do Figma

| Tela | Texto exato |
|------|-------------|
| **Rotina — criar (`1090:2`)** | Breadcrumb "Início › Contagem › Nova rotina"; "Voltar para Contagem"; título "Criar Rotina de Contagem"; subtítulo "Defina o que contar, quem conta e com que frequência."; seção "Dados da rotina" · "Identificação, instruções e responsável padrão."; "Nome da rotina" (obrigatório); "Instruções para quem conta" (opcional, contador "104/1000"); "Responsável padrão" (select) e "Modalidade" (obrigatória, "Cega" ou "Aberta"); apoios "Quem recebe a contagem quando ela abre. Pode ser trocado em cada execução." e "Cega: quem conta não vê saldo, custo nem diferença. Só o admin escolhe Aberta, e a escolha não muda depois que a rotina inicia uma contagem."; seção "Frequência e programação" · "Quando a contagem deve abrir."; "Frequência" (Semanal), "Horário previsto" (08:30), "Fuso horário" ("America/Sao_Paulo (Brasília)", só leitura); "Dias da semana" (obrigatório; DOM SEG TER QUA QUI SEX SÁB); "Próximas ocorrências: Seg 24/11 · Seg 01/12 · Seg 08/12. O horário só ordena a lista do dia; o atraso conta por dia."; seção "Grupos de insumos" · "Os grupos que serão contados nesta rotina."; cada grupo: nome, "18 insumos", descrição e "Remover"; resumo "3 grupos · 38 insumos únicos · 3 insumos aparecem em mais de um grupo e são contados uma vez."; botão tracejado "Adicionar grupo"; barra "Cancelar" · "Salvar rotina" |
| **Adicionar grupos (`1092:26`)** | Diálogo "Adicionar grupos" · "Escolha os grupos ativos que entram na rotina."; busca "Buscar grupo por nome ou descrição..."; cada grupo com caixa, nome, "18 insumos" e descrição; o já na rotina desabilitado com "Já está na rotina"; rodapé: link "Criar novo grupo" · "Cancelar" · "Adicionar 2 grupos" |
| **Rotina — editar (`1093:2`)** | Título "Editar Rotina de Contagem"; "Última alteração por Marcos Silva em 12/11/2026."; aviso "As alterações valem a partir da próxima ocorrência. Contagens já abertas mantêm a configuração com que foram iniciadas."; modalidade travada: "Modalidade travada: esta rotina já iniciou contagens e a modalidade não muda depois disso."; botão "Salvar alterações" |
| **Menu da rotina (`1093:323`)** | "Pausar rotina" e dica "Pausar esconde as próximas ocorrências. As já gravadas permanecem."; (anotação 13) "Cancelar o dia"; para a pausada, "Retomar rotina" |
| **Rotina — detalhes (`1096:2`)** | Breadcrumb "Início › Contagem › {nome}"; "Voltar para Contagem"; título com selo "Ativa"; as instruções; botões "Editar rotina" (secundário) e "Continuar contagem" (primário) ou "Iniciar"; faixa "Ocorrência atual · Prevista para" com código ("CT-0031"), data ("Seg 24/11 · 08:30"), selo "Em andamento" e "Progresso · 6 de 15 insumos · 40%" com barra; cartão "Recorrência" ("Semanal · Seg 08:30"), "Responsável" (avatar e nome), "Modalidade" ("Cega"), "Grupos" ("3 grupos · 38 insumos" e "Ver grupos"), "Próxima: Seg 01/12"; seção "Histórico de execuções" · "Contagens desta rotina, da mais recente para a mais antiga."; filtros "Últimos 30 dias", "Responsável", "Situação"; colunas CÓDIGO · DATA · RESPONSÁVEL · SITUAÇÃO · ITENS · ACURÁCIA; linha "CT-0027", "Seg 17/11" com "Concluída às 15:30", responsável, selo, "15 de 15" ou "14 de 15 · 1 excluído", "93%"; "Dia cancelado" com "—" e "—"; rodapé "Exibindo 1 a 5 de 12 execuções" |
| **Estados da rotina (`1100:2`, `1100:116`)** | Nome repetido: "Já existe uma rotina com este nome. Escolha outro nome."; sem dia: "Escolha ao menos um dia da semana."; sem grupo: "Nenhum grupo na rotina" · "Adicione ao menos um grupo ativo com insumos para salvar a rotina."; erro de rede: "Erro ao salvar" · "Não foi possível salvar. Verifique sua conexão e tente novamente." · "Tentar novamente"; carregando: esqueleto do formulário e dos três blocos do detalhe; histórico vazio: "Nenhuma execução ainda" · "As contagens desta rotina aparecem aqui assim que a primeira for iniciada."; erro: "Não foi possível carregar a rotina" · "Verifique sua conexão e tente novamente. Se o problema continuar, avise o administrador." · "Tentar novamente"; 404: "Rotina não encontrada"; **pausada:** selo "Pausada", sem o botão vermelho, aviso "Rotina pausada. Nenhuma nova ocorrência será gerada; as já gravadas permanecem." e "Retomar rotina" no menu, histórico visível |
| **Cancelar o dia (`1116:2`, diálogo 2)** | Título "Cancelar o dia desta rotina?"; "{rotina} · {Ter 18/11/2026} · Ocorrência atrasada"; "Motivo" (obrigatório) com "Explique por que este dia não será contado..." e contador "0/500"; "O dia fica registrado como cancelado e deixa de contar como "não realizada". A rotina segue normalmente nas próximas datas."; "Voltar" · "Cancelar o dia" (desabilitado sem motivo) |
| **Contagem avulsa (`1105:2`)** | Breadcrumb "Início › Nova contagem"; "Voltar para Contagem"; título "Nova Contagem Avulsa"; subtítulo "Escolha o que contar. Uma contagem avulsa abre uma vez e não se repete."; cartão "O que contar" · "Escolha como selecionar os insumos ativos." com abas "Todos os insumos · Categorias · Grupos · Itens"; em Grupos: "Selecione um ou mais grupos ativos. Um insumo que está em mais de um grupo entra uma vez.", busca "Buscar grupo por nome..." e lista com caixa, nome e "18 insumos"; cartão **"Resumo da contagem"** com número grande ("38") e "insumos únicos", abas "Por grupo" e "Avisos", cada grupo com seu total, e avisos "3 insumos aparecem em mais de um grupo e entram uma vez.", "2 insumos inativos ficam de fora." e "Limite de 1.000 insumos por contagem."; cartão "Responsável e modalidade" · "Quem conta e se o saldo aparece durante a contagem." com "Responsável" e "Modalidade" (Cega/Aberta), apoios "Só o admin escolhe. O estoquista cria a contagem para si." e "Cega: quem conta não vê saldo, custo nem diferença. Só o admin escolhe Aberta."; "Instruções para quem conta" (opcional); barra "Cancelar" · "Salvar rascunho" · "Iniciar contagem" |
| **Avulsa, outros escopos (`1105:284`)** | Todos: "Todos os insumos ativos entram na contagem: bruto, revenda e semi-preparado." e "212 insumos ativos"; Categorias: lista com caixa por categoria e total ("46 insumos em 2 categorias"); Itens: "Buscar insumo por nome ou código..." e "3 insumos selecionados" |
| **Avulsa, estados (`1108:2`)** | Carregando: esqueleto da lista e do resumo, botões desabilitados. Vazia: "0" e "Nenhum insumo ativo na seleção. Escolha outro grupo, categoria ou item." Grande demais: "1.240" e "A seleção passa de 1.000 insumos. Divida em mais de uma contagem." ("Iniciar contagem" desabilitado) |
| **Papéis e adaptação (`1101:2`, `1109:2`)** | Rotina: só o admin cria, edita e pausa; o estoquista vai à Visão Geral; no detalhe o estoquista só vê "Iniciar" ou "Continuar contagem" nas rotinas em que é responsável, sem "Editar rotina" nem menu, e vê o resultado só das contagens enviadas. Avulsa: o estoquista cria só para si, sempre cega (responsável e modalidade travados) e pode iniciar direto. Tablet: a ocorrência quebra em duas linhas, a configuração vira 2×2 e o histórico esconde "Itens"; o resumo da avulsa sobe ao topo, os escopos viram abas rolantes. Celular: coluna única, chips em duas linhas, "Adicionar grupo" em largura total, ações fixas no rodapé; o resumo da avulsa fixo no rodapé com "Iniciar contagem"; histórico vira cartões |

**Divergências do desenho (registradas):** (a) só há a frequência **Semanal**; "Diária" sem campo extra; **Mensal** com "Dia do mês" (1 a 31, apoio "Em meses mais curtos, vale o último dia."); **Quinzenal** com "A partir de" (data, apoio "A cada 14 dias a partir desta data."); propostos, a aprovar; (b) "Criar novo grupo" "não perde o formulário" (nota do Figma), sem mostrar como: §9.5; (c) o breadcrumb do desenho traz o nome da rotina; o título é estático (07 D2); (d) a acurácia de **todas** as linhas só para o admin; a coluna não existe para o estoquista (frame 13); (e) o menu de três pontos de cada linha do histórico leva direto ao resultado (achado 6.8): botão de três pontos sem cabeçalho; (f) "Salvar rascunho" abre o progresso (10) com o botão "Iniciar contagem".

## 4. Estrutura de arquivos

Tudo em `frontend/src/features/stock-count/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `route.ts` | alterar | Quatro filhas (§5) |
| `service.ts` | alterar | Rotinas, prévia, responsáveis, ocorrências, execuções avulsas (§8) |
| `store.ts` | criar | Memória do formulário da rotina (§9.5) |
| `schemas/routine-form.schema.ts`, `routine-detail.schema.ts` | criar | Formulário da rotina; `RoutineOut` e prévia |
| `schemas/ad-hoc-form.schema.ts`, `preview.schema.ts`, `cancel-day.schema.ts` | criar | Formulário e `PreviewOut` da avulsa; cancelamento do dia |
| `composables/useRoutine.ts`, `useRoutineForm.ts`, `useRoutinePreview.ts` | criar | Um `RoutineOut`; formulário; `POST /routines/preview` com atraso |
| `composables/useSaveRoutine.ts`, `useSetRoutineStatus.ts` | criar | Criar e editar; pausar e retomar |
| `composables/useStartOccurrence.ts`, `useCancelDay.ts`, `useRoutineHistory.ts` | criar | "Iniciar"; "Cancelar o dia"; histórico |
| `composables/useAdHocForm.ts`, `useSelectionPreview.ts`, `useCreateExecution.ts` | criar | Formulário da avulsa; `POST /executions/preview` com atraso; rascunho e início |
| `components/RoutineFormFields.vue`, `ScheduleFields.vue` | criar | Dados da rotina; frequência, horário, dias e prévia |
| `components/RoutineGroupsSection.vue`, `AddGroupsDialog.vue` | criar | Lista dos grupos e resumo; seletor |
| `components/RoutineHeaderCard.vue`, `RoutineHistoryTable.vue`, `CancelDayDialog.vue` | criar | Faixa e configuração; histórico; diálogo |
| `components/SelectionScopeTabs.vue`, `SelectionSummary.vue`, `CountSettingsFields.vue` | criar | Formas de escolher; "Resumo da contagem"; responsável, modalidade e instruções |
| `views/RoutineFormView.vue`, `RoutineDetailView.vue`, `AdHocView.vue` | criar | Criar e editar; detalhes; avulsa |
| `views/*.stories.ts` | criar | Stories (caso 40) |
| `constants.ts`, `types.ts`, `utils.ts`, `fixtures.ts`, `README.md` | alterar | Opções, tipos, textos, exemplos |
| (testes) | criar | Casos 01 a 42, ao lado de cada arquivo |

Reaproveitado: `requireAdmin`, `constants.ts`, `GroupOptionOut`, `useGroupOptions`, `useCategoryOptions`, `searchItems` (07 e 08). Memória entre telas só em memória, como o `sales` (`features/sales/store.ts`, ADR-002). `BaseSegmentedControl` (modalidade e escopos); da **UI 17**: `BaseChipGroup` (dias), `BaseButton variant="dashed"`, `BaseProgress` (barra da ocorrência). `BaseDialog` md 512 px, `BaseTextarea` com `counter`, `BaseSelect`, `BaseField`, `BaseInput`. O estoquista chega à rotina pelas listas; a API devolve `can_start` por rotina (03 R1): a tela não repete a regra de papel.

## 5. Rota e navegação

| Caminho | Nome | `meta.title` | Acesso |
|---------|------|--------------|--------|
| `rotinas/nova` | `contagem-rotina-nova` | "Nova Rotina" | só admin (`requireAdmin`) |
| `rotinas/:routineId` | `contagem-rotina` | "Rotina" | admin e estoquista |
| `rotinas/:routineId/editar` | `contagem-rotina-editar` | "Editar Rotina" | só admin (`requireAdmin`) |
| `avulsa` | `contagem-avulsa` | "Contagem Avulsa" | admin e estoquista |

"Iniciar" e "Continuar contagem" levam a `contagem-execucao` (10); "Ver resultado" e a linha do histórico, ao `executionDestination` (07 §9.2). "Voltar para Contagem" → Visão Geral.

## 6. Contrato consumido

`POST/GET/PATCH /stock-count/routines`, `PATCH /routines/{id}/status`, `POST /routines/preview`, `GET /responsibles`, `GET /groups/options`, `GET /executions?routine_id=`, `POST /routines/{id}/occurrences`, `POST /routines/{id}/occurrences/cancel`, `POST /executions/preview`, `POST /executions`; `GET /inventory/categories/options` e `/inventory/items`.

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
| `EXECUTION_ACTION_FORBIDDEN` (403) | avulsa | "Você não pode fazer esta ação." (não deve ocorrer: campos do estoquista já travados) |
| Rede ou 5xx | qualquer | O estado de erro do frame ou o bloco "Erro ao salvar" |

## 7. Schemas e tipos

Respostas: `RoutineOut`, `RoutinePreviewOut`, `ResponsibleOut` (03 §5, R1), `ExecutionOut`, `PreviewOut` (04 §5, R1). Formulário da rotina (`routine-form.schema.ts`): `name` (2 a 120), `instructions` (até 1000, opcional), `defaultResponsibleId`, `modality`, `frequency`, `weekdays` (1 a 7 distintos, só semanal), `monthDay` (1 a 31, só mensal), `startsOn` (só quinzenal), `scheduledTime` (`HH:MM`), `groups` (1 a 20, sem repetidos); regras cruzadas como no backend (`weekly` exige dias, `monthly` o dia do mês, as outras recusam os dois). Avulsa (`ad-hoc-form.schema.ts`): `scope` (`all`·`categories`·`groups`·`items`), `categoryIds`, `groupIds`, `itemIds` (só o do escopo, 1+ fora de `all`), `responsibleId`, `modality`, `instructions` (até 1000). Cancelar o dia: `reason` de 10 a 500 caracteres.

## 8. Dados

`service.ts`: `getRoutine`, `createRoutine`, `updateRoutine`, `setRoutineStatus`, `previewRoutine`, `startOccurrence(routineId, date, responsibleId?)`, `cancelDay(routineId, date, reason)`, `previewSelection(body)`, `createExecution(body)`, `listExecutions({ routine_id, ... })` (07). Chaves `stockCountKeys.routine(id)`, `.routineHistory(id, query)`, `.selectionPreview(body)`; escritas invalidam `['stock-count']`. Histórico na URL: `?periodo=30-dias|90-dias|todo&responsavel=&situacao=&pagina=` (padrão 30 dias; responsável só admin). Prévia da rotina: `POST /routines/preview` 400 ms depois da última mudança de frequência, dias, dia do mês, data inicial ou grupos; da avulsa: `POST /executions/preview` 400 ms depois de mudar a seleção.

## 9. Componentes

1. **`RoutineFormView.vue`:** `useRoutineForm` (TanStack Form + schema); na edição, só o que mudou (`PATCH`); aviso "As alterações valem a partir da próxima ocorrência..." no topo da edição; modalidade **travada** (`modality_locked`) com o texto do frame; só o admin chega aqui (modalidade sempre habilitada). "Salvar rotina" ou "Salvar alterações" com `loading`; sair com alterações pede "Descartar as alterações?".
2. **`ScheduleFields.vue`:** `BaseSelect` de frequência (Diária, Semanal, Quinzenal, Mensal), horário (`type="time"`), fuso (desabilitado, "America/Sao_Paulo (Brasília)", decisão 9), `BaseChipGroup` dos dias, "Dia do mês" (mensal), "A partir de" (quinzenal); **prévia** "Próximas ocorrências: {3 datas}" e "O horário só ordena a lista do dia; o atraso conta por dia." de `previewRoutine` (sem calendário no frontend, decisão 37); sem dados: "Preencha a frequência para ver as próximas ocorrências."
3. **`RoutineGroupsSection.vue`:** grupos escolhidos (nome, "N insumos", descrição, "Remover"), resumo "{N} grupos · {U} insumos únicos · {S} insumos aparecem em mais de um grupo e são contados uma vez." (`group_count`, `unique_item_count`, `shared_item_count` da prévia; a frase dos repetidos só com `S > 0`) e `BaseButton variant="dashed"` "Adicionar grupo" (`Plus`). Sem grupo: "Nenhum grupo na rotina" · "Adicione ao menos um grupo ativo com insumos para salvar a rotina." Grupo que ficou inativo mostra o selo "Inativo" e não conta como ativo.
4. **`AddGroupsDialog.vue`:** `BaseDialog` md; lê `GET /groups/options` (até 200) e filtra no cliente por nome ou descrição; o já na rotina desabilitado com "Já está na rotina"; "Adicionar N grupos" desabilitado com 0; "Criar novo grupo" segue o §9.5.
5. **Memória do formulário (`store.ts`):** `useRoutineDraftStore` (Pinia) guarda **só em memória** os valores e o modo (nova ou editar, com id). "Criar novo grupo" grava os valores, fecha o diálogo e vai a `contagem-grupo-novo?retorno=contagem-rotina-nova` (ou `...-editar` com o id no store); ao salvar o grupo, a 08 volta à rotina, que **relê o store**, acrescenta o grupo criado (`id` no estado de navegação `createdGroupId`) e limpa o store. Salvar, cancelar ou recarregar também limpam: recarregar volta ao formulário vazio, como o `sales`.
6. **`RoutineDetailView.vue`:** `RoutineHeaderCard`, o aviso de pausada, o histórico (`RoutineHistoryTable`: `BaseTable` com as colunas do §3, filtros "Últimos 30 dias", "Responsável" e "Situação" em `BaseFilterBar`, rodapé "Exibindo X a Y de N execuções"; Acurácia some para o estoquista; coluna final com botão de três pontos **sem cabeçalho** que leva ao destino da execução (§3 e); "Dia cancelado" sem ação). Botão primário: "Continuar contagem" se há `open_execution` (leva ao progresso); "Iniciar" se `can_start` (inicia `startable_date` por `useStartOccurrence`; sucesso leva ao progresso); nenhum caso contrário. Se o `startOccurrence` diz que o responsável padrão foi desativado, abre "Quem conta?" com o seletor de responsáveis (só admin) e repete com `responsible_id`. Menu de três pontos (só admin): "Pausar rotina" ou "Retomar rotina" e "Cancelar o dia" (só com `startable_date`; abre `CancelDayDialog`).
7. **`CancelDayDialog.vue`:** o diálogo do frame; "Cancelar o dia" desabilitado com motivo < 10 caracteres; sucesso "Dia cancelado." e recarrega a rotina; a ocorrência some do detalhe e da lista (`startable_date` vira `null`).
8. **`AdHocView.vue`:** `SelectionScopeTabs` (`BaseSegmentedControl`: "Todos os insumos", "Categorias", "Grupos", "Itens"; o apoio muda com a aba), `SelectionSummary` (número grande, "insumos únicos", abas "Por grupo" e "Avisos" no escopo de grupos, avisos do `PreviewOut`: `skipped_inactive` → "{N} insumos inativos ficam de fora."; soma dos totais dos grupos menos `item_count` → "{N} insumos aparecem em mais de um grupo e entram uma vez."; sempre "Limite de 1.000 insumos por contagem."; `item_count = 0` → seleção vazia; `too_large` → seleção grande; "Iniciar contagem" desabilita nos dois), `CountSettingsFields` e a barra "Cancelar" · "Salvar rascunho" · "Iniciar contagem". **Admin:** responsável de `GET /responsibles` (padrão ele mesmo), modalidade livre (padrão "Cega"). **Estoquista:** responsável ele mesmo e "Cega", **travados** (desabilitados, com o apoio do frame). Categorias de `GET /inventory/categories/options`; itens de `searchItems` (08). "Salvar rascunho" cria `POST /executions` (`start: false`) e vai ao progresso; "Iniciar contagem", `start: true`.
9. **Responsivo:** no celular o resumo fica fixo no rodapé, acima da barra, com o número e "Iniciar contagem".

## 10. Ações e erros

Sucesso: criar rotina → detalhe com "Rotina criada."; editar "Rotina atualizada."; "Rotina pausada." e "Rotina retomada."; iniciar e avulsa abrem o progresso. Falha de rede ao salvar: "Erro ao salvar" com formulário preenchido. Erros de campo vão ao campo do frame; os de estado (`OCCURRENCE_*`, `ROUTINE_PAUSED`) a um `BaseAlert` vermelho no topo e recarregam a rotina. `404`: "Rotina não encontrada" com "Voltar para Contagem".

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Memória do formulário da rotina no store, só em memória | "Criar novo grupo" não pode perder o formulário (nota do Figma); padrão do `sales` (ADR-002) |
| D2 | A prévia das ocorrências vem do servidor (`POST /routines/preview`) | Calcular quinzenal e mês curto no navegador duplicaria a regra (decisão 37) |
| D3 | "Iniciar" usa `startable_date` e o botão some sem `can_start` | A API decide por papel, pausa e execução aberta |
| D4 | Estoquista cria avulsa só para si, cega, campos travados | Decisões 13 e 17 |
| D5 | Frequências sem desenho (Diária, Quinzenal, Mensal) seguem a seção da Semanal com um campo extra cada | Campos do backend (`month_day`, `starts_on`), a aprovar |
| D6 | "Cancelar o dia" só atua em `startable_date` | O desenho trata da ocorrência atrasada ou de hoje; cancelar feriado futuro (04 D5) não tem tela na V1 |
| D7 | "Salvar rascunho" abre o progresso | O desenho não mostra a tela do rascunho; o progresso com "Iniciar contagem" (10) a cobre |
| D8 | Grupo que ficou inativo na rotina continua na lista, com selo, e não conta como ativo | A regra "ao menos um ativo" é do servidor (`ROUTINE_NO_ACTIVE_GROUPS`) |

## 12. Ajustes em outras specs e regras

- **Stock-Count 07:** o menu da linha da rotina e "Nova rotina" apontam para rotas que passam a existir; `RoutineRowMenu` usa `useSetRoutineStatus` e `CancelDayDialog`. **Stock-Count 08:** `?retorno=` e `createdGroupId` no estado de navegação (`router.push({ name: retorno, state: { createdGroupId } })`). **UI 17:** `BaseChipGroup`, `BaseProgress` e o `BaseButton` tracejado precisam estar prontos.
- `AGENT.md` §1, `CODEMAP.md` e README de código: ao concluir a série. Nenhum teste existente quebra.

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
