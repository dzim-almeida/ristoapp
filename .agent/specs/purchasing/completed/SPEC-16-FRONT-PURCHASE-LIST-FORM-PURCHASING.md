# Purchasing 16 — Nova lista e Editar lista: salvar, inativar e excluir (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 15 de frontend](./SPEC-15-FRONT-PURCHASE-LISTS-PURCHASING.md) (rotas `listas`, `PurchaseListItemsTable`, textos do calendário, `usePurchaseList`); [Purchasing 14](./SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS-PURCHASING.md) (service e schemas); [Purchasing 06](./SPEC-06-FRONT-PURCHASE-DRAFT-PURCHASING.md) (`PurchaseItemSearchField`, `useLeaveGuard`, `useNotice`); backend [Purchasing 10](./SPEC-10-PURCHASE-LISTS-PURCHASING.md) (`POST`, `PATCH`, `DELETE /purchase-lists`) |
| Bloqueia     | — |
| Referência   | Decisões 1, 2 e 3 do design da Onda 3 ([`LINKS.md`](../../../docs/purchasing/figma/LINKS.md)); [`REVISOES-ONDA-3.md`](../../../docs/purchasing/figma/REVISOES-ONDA-3.md) §4 (decisões leves 6, 7, 9); [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) R-01. Frame **Listas de compra 03 · Editar lista** (`2149:2600`). **Sem frame:** Nova lista, diálogos de excluir, inativar e sair sem salvar, estados (§9.5, §9.6) |

> **Revisão 1 (2026-12-19, usuário):** os dias da semana ficam ao lado de "Frequência" e "Começa em" numa linha abaixo; em lista nova "Começa em" acompanha o primeiro dia dos dias escolhidos até ser digitado; o cabeçalho "Insumos da lista" vem antes da busca; **a D4 muda:** a busca passa a trazer a última compra (`last_purchase`: quantidade, preço, data): o insumo incluído mostra "6 kg · 18/12" (ou "Sem compras ainda") em vez de "—".
>
> **Aprovada pelo usuário em 2026-12-19** ("Aprovo cada uma"), com os desenhos mínimos "proposta, a aprovar" (Nova lista §9.1, diálogos §9.5, estados §9.6); o que o usuário pedir diferente na verificação visual entra como Revisão. **Q-F2** (§11, D3) respondida em 2026-12-19: **A** (prévia calculada na tela).
>
> **Gate (original):** não verificada contra a pilha real até a Purchasing 10 estar implementada; até lá, `axios-mock-adapter` e API simulada (o critério de aceite 9 registra a verificação final com a pilha real).

## 1. Objetivo

Cadastrar e editar uma **lista de compra** (R-01): nome, descrição, situação (Ativa/Inativa), **quando comprar** (diária, semanal com dias, quinzenal, mensal com dia e data de início) e **insumos**, num formulário único com "Salvar lista". Da mesma tela: **inativar** (pela situação, com confirmação) e **excluir** (as compras feitas com ela continuam).

## 2. Escopo

**Dentro:** rotas `/compras/listas/nova` e `/compras/listas/:listId/editar`; um formulário para as duas (`PurchaseListFormView`) com três cartões (Dados da lista, Quando comprar, Insumos da lista) e barra de ações no fim; busca de insumo (a da Nova compra), remover, limite de 100, insumo repetido; próximas datas calculadas na tela (Q-F2 A); Salvar (`POST` ou `PATCH` com `expected_updated_at` e lista completa de insumos), inativar com confirmação, excluir com confirmação, sair sem salvar, `PURCHASE_LIST_CHANGED`, erros por campo e por insumo.

**Fora:** reordenar insumos (a ordem é a de inclusão); quantidade, unidade, fardo ou fornecedor por insumo (decisão 2 do design); horário, responsável, lembrete, fuso editável (Purchasing 10 D2, D4); ativar ou inativar direto do detalhe ou da lista (Purchasing 10 D11: a situação muda no Salvar).

## 3. Figma (resumo)

Frame **Listas de compra 03 · Editar lista** (`2149:2600`), lido pelo Figma MCP (`get_metadata`) em 2026-12-19; sem imagem (proxy): **comparação visual não verificada contra o frame**. Breadcrumb "… › Listas de compra › Lista de compra › Editar" (título estático); "Voltar para a lista" (na Nova: "Voltar para Listas de compra"); `h1` "Editar lista" e "{nome} · Atualizada por {nome} em {data} às {hora}" (Nova: `h1` "Nova lista", sem a linha); cartão "Dados da lista" (`BaseSectionHeader`; "Nome da lista *" 2/3 e "Situação" `BaseSelect` 1/3 (só no Editar); "Descrição (opcional)" com contador `N/500`); cartão "Quando comprar" ("Frequência *" `BaseSegmentedControl` Diária · Semanal · Quinzenal · Mensal; "Começa em" `BaseInput` com ícone de calendário; "Dias da semana *" `BaseChipGroup` Seg … Dom; `Repeat` "Próxima compra: hoje, sáb 19/12 · depois seg 21/12"; "Dia do mês *" na mensal, sem frame, §9.3); cartão "Insumos da lista" (`PurchaseListItemsTable` com `removable` + `PurchaseItemSearchField`; selo e rodapé "N insumos" reais); barra fixa "Excluir lista" (lixeira, só no Editar) · "Alterações não salvas" · "Cancelar" · "Salvar lista" (primário, disquete). "Começa em" no passado no Editar é aceito sem mudar (só a **mudança** para antes de hoje é recusada, Purchasing 10 §6.5); unidades de exemplo ("maço") → as do sistema; `AppHeader` existente.

**3.1 Campo × API:** `name` (2 a 120), `status` (só `PATCH`), `description` (≤ 500; vazio → `null`), `frequency`, `weekdays` (ISO 1 a 7), `month_day` (1 a 31), `starts_on` (`YYYY-MM-DD`; no `POST` padrão hoje; no `PATCH` só se mudou), `item_ids` (lista completa, 1 a 100, sem repetir; a ordem é a posição), "Atualizada por … em …" = `updated_by_name`, `updated_at`. **"Próxima compra" enquanto edita:** não há rota de prévia (o detalhe traz `next_dates` do **gravado**); Q-F2 A: a tela calcula (D3). Fornecedor, última compra e referência de insumo **recém-incluído** vêm da busca (`PurchaseItemOptionOut`; com a Rev. 1, inclui `last_purchase`).

## 4. Arquivos afetados

`frontend/src/features/purchasing/`: **alterar** `route.ts` (`nova`, `:listId/editar`), `constants.ts` (§8.1), `types.ts` (`PurchaseListFormValues`, `PurchaseListFeedback`), `utils.ts` + `utils.test.ts` (casos 1 a 8), `components/PurchaseItemSearchField.vue` (props `placeholder` e `alreadyLabel`, padrões de hoje) + `.test.ts` (26); **criar** `schemas/purchase-list-form.schema.ts` + `.test.ts` (9 a 13), `composables/usePurchaseListForm.ts` + `.test.ts` (14 a 17), `useSavePurchaseList.ts` + `.test.ts` (18 a 25), `components/PurchaseListDataCard.vue`, `PurchaseListScheduleCard.vue` + `.test.ts` (27 a 30), `PurchaseListItemsCard.vue`, `PurchaseListFormBar.vue`, `views/PurchaseListFormView.vue` + `.test.ts` (31 a 40). README da feature ganha as linhas; `PurchaseListItemsTable.vue` (15) é usado com `removable` e `pendingItemIds`, sem mudança.

Base: `PurchaseItemSearchField` tem placeholder "Buscar insumo por nome para adicionar à compra" e "Já na compra" fixos (ganham props, sem mudar o uso da 06); `useLeaveGuard(isDirty)`; `BaseChipGroup` (UI 17) e o modelo de "Começa em" digitado `dd/mm/aaaa` estão em `stock-count/components/ScheduleFields.vue` (**não** importável: padrão repetido em `PurchaseListScheduleCard`); "Sair sem salvar?" e "Recarregar e descartar minhas alterações" já existem em `PurchaseDraftEditor.vue`; `BaseSegmentedControl` no tom `brand`.

## 5. Rota e navegação

Na rota-pai `listas` (15): `{ path: 'nova', name: PURCHASE_LIST_NEW_ROUTE_NAME, PurchaseListFormView, meta.title: 'Nova lista' }` antes de `:listId`; e, filho do pai `:listId` ao lado do detalhe, `{ path: 'editar', name: PURCHASE_LIST_EDIT_ROUTE_NAME, PurchaseListFormView, props: true, meta.title: 'Editar' }`. Breadcrumb "Início › Compras › Listas de compra › Nova lista" e "… › Lista de compra › Editar"; títulos da aba "Nova lista · RistoApp" e "Editar · RistoApp"; `h1` "Nova lista" e "Editar lista". Depois de salvar: `router.replace` para o detalhe (`PURCHASE_LIST_ROUTE_NAME`) com `state.notice` ("Lista de compra salva." / "Alterações salvas."), liberando o guarda; a resposta vai ao cache `purchasingKeys.purchaseList(id)`. Depois de excluir: `router.replace` para `PURCHASE_LISTS_ROUTE_NAME` com `state.notice` "Lista excluída.". "Cancelar" e "Voltar": para o detalhe (Editar) ou a lista de listas (Nova), pelo guarda.

## 6. Contrato consumido

`GET /purchasing/purchase-lists/{id}` (Editar) → `PurchaseListDetailOut` (`PURCHASE_LIST_NOT_FOUND`); `GET /purchasing/purchases/item-options?search=` → `PurchaseItemOptionOut[]` (Purchasing 02; erro de rede na própria busca, 06 §9.5); `POST /purchasing/purchase-lists` (`name`, `description?`, `frequency`, `weekdays?`, `month_day?`, `starts_on?`, `item_ids`) → `201 PurchaseListDetailOut` (erros `PURCHASE_LIST_NAME_TAKEN` (`name`), `PURCHASE_LIST_LIMIT_REACHED`, `PURCHASE_LIST_STARTS_IN_PAST` (`starts_on`), `ITEM_NOT_FOUND`, `SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, `ITEM_INACTIVE` (`item_ids.{i}`), `VALIDATION_ERROR`); `PATCH /purchasing/purchase-lists/{id}` (`expected_updated_at` + só o que mudou; `item_ids` completo quando os insumos mudaram) → `PurchaseListDetailOut` (os de cima menos o limite, `PURCHASE_LIST_CHANGED`, `PURCHASE_LIST_NOT_FOUND`); `DELETE .../{id}` → `204` (`PURCHASE_LIST_NOT_FOUND`). `weekdays` só na semanal e `month_day` só na mensal; ao trocar de frequência o `PATCH` manda `frequency` com o campo da nova e o outro `null` quando existia (`weekdays: null` ao sair da semanal, `month_day: null` ao sair da mensal; Purchasing 10 §5). Insumo que **já estava** na lista e ficou inativo não recusa o `PATCH` (Purchasing 10 D10); o erro vale para o que **entra**.

## 7. Schemas

- **7.1 `purchase-list-form.schema.ts`:** `name` (trim, 2 a 120: "Informe o nome da lista, com 2 a 120 caracteres."), `description` (≤ 500: "Use no máximo 500 caracteres."), `status`, `frequency`, `weekdays` (inteiros 1 a 7), `monthDay` (1 a 31 | null), `startsOn` (`YYYY-MM-DD` ou `null` enquanto o texto digitado não é um dia real), `startsOnChanged` (só data **mudada** é conferida contra hoje, Purchasing 10 §6.5), `items` (`listFormItemSchema` = `purchaseListItemSchema` da 14; ≤ 100: "Limite de 100 insumos por lista."); `superRefine`: semanal sem dias → `weekdays` "Escolha ao menos um dia da semana."; mensal sem dia → `monthDay` "Escolha o dia do mês."; `startsOn` nulo → "Informe a data no formato dd/mm/aaaa."; `startsOnChanged` e `startsOn < hoje` (São Paulo) → "A data de início não pode ser anterior a hoje."; sem insumos → `items` "Inclua ao menos um insumo.". Insumo incluído pela busca vira item por `listItemFromOption`.
- **7.2 `types.ts`:** `PurchaseListFormValues = z.input<typeof purchaseListFormSchema>`; `PurchaseListFeedback = { alert, stale, notFound, limit, fields }` (campos: `name`, `description`, `weekdays`, `monthDay`, `startsOn`, `items`, `items.{itemId}`).

## 8. Dados

- **8.1 `constants.ts`:** `FREQUENCY_OPTIONS` (`daily` Diária, `weekly` Semanal, `biweekly` Quinzenal, `monthly` Mensal); `LIST_WEEKDAY_CHIPS` (1 a 7 a partir de segunda, valor = dia ISO, rótulo `WEEKDAY_SHORT[weekday % 7]`); `MONTH_DAY_OPTIONS` (1 a 31); `PURCHASE_LIST_STATUS_OPTIONS` (`active` Ativa, `inactive` Inativa); `PURCHASE_LIST_FORM_FIELD_ORDER = ['name','description','weekdays','monthDay','startsOn','items']`; `LIST_TIMEZONE = 'America/Sao_Paulo'` (Purchasing 10 D4); avisos `PURCHASE_LIST_SAVED_NOTICE` ("Lista de compra salva."), `PURCHASE_LIST_UPDATED_NOTICE` ("Alterações salvas."), `PURCHASE_LIST_DELETED_NOTICE` ("Lista excluída."), `PURCHASE_LIST_GONE_NOTICE` ("Esta lista já tinha sido excluída."). **8.2 Service:** já existe (14) + `listPurchaseItemOptions` (06).
- **8.3 `utils.ts` (puras):** `localToday(now, timeZone = LIST_TIMEZONE)` (`YYYY-MM-DD` em São Paulo, `Intl.DateTimeFormat`); `previewNextDates(calendar, today, count = 2)` (espelha Purchasing 10 §6.4: diária; semanal nos dias ISO; quinzenal a cada 14 dias desde `starts_on`; mensal em `month_day` ou último dia do mês; nunca antes de `starts_on`; `[]` se incompleto); `listItemFromOption(option, position)` (fornecedor de `suggested_supplier` (`is_active` true, sem vendedor), `supplier_source` e referência da busca; `problem` nulo; `last_purchase` da busca, Rev. 1); `toListValues(detail | null, now)` (nova: `status` ativa, semanal sem dia, `startsOn` = hoje, `startsOnChanged` false, sem insumos); `toCreateListBody(values)`; `toUpdateListBody(values, baseline, expectedUpdatedAt)` (só o que mudou, §6); `countListChanges(values, baseline)`; `toListErrors(error, sentItemIds)`. Quando `previewNextDates` e o servidor divergirem, vale o servidor, que o detalhe mostra após salvar (D3).
- **8.4 `usePurchaseListForm(detail)`** (como `usePurchaseDraftForm`): `values`, `baseline`, `changeCount`, `isDirty`, `addItem(option)` (recusa repetido e acima de 100), `removeItem(itemId)`, `setFrequency(frequency)` (zera `weekdays` fora da semanal e `monthDay` fora da mensal), `setStartsOn(day | null)` (marca `startsOnChanged`), `reseed(detail)`, `discard()`, `pendingItemIds` (incluídos fora do `baseline`), `preview` (de `previewNextDates`, `now` lido uma vez por montagem); cópia por função própria (não `structuredClone`).
- **8.5 `useSavePurchaseList(listId)`:** `save(values, baseline, expectedUpdatedAt)`: valida, monta o corpo e chama `createPurchaseList`/`updatePurchaseList`; sucesso: `setQueryData(purchaseList(id))`, `invalidateQueries(purchasingKeys.all, refetchType: 'none')`, navega (§5); erro: `feedback = toListErrors(...)` com foco no primeiro campo (`PURCHASE_LIST_FORM_FIELD_ORDER`). `remove()`: `deletePurchaseList`; sucesso ou `PURCHASE_LIST_NOT_FOUND` remove do cache, invalida e vai à lista de listas com o aviso (excluída / já excluída); outro erro: `BaseAlert` no diálogo. `saving` e `deleting` desabilitam os botões; uma ação por vez.

## 9. Componentes

- **9.1 `PurchaseListFormView.vue`** (prop `listId?`; sem = Nova): cabeçalho (§3); `<form novalidate>` com `PurchaseListDataCard`, `PurchaseListScheduleCard`, `PurchaseListItemsCard`, `PurchaseListFormBar`; `BaseAlert` do `feedback.alert` acima do primeiro cartão (com "Recarregar e descartar minhas alterações" quando `stale`). **Nova lista (proposta, a aprovar):** `h1` "Nova lista", sem "Atualizada por…", **sem** "Situação" (nasce Ativa), **sem** "Excluir lista"; "Começa em" = hoje; frequência inicial "Semanal" sem dia (o erro só aparece ao salvar); insumos vazios com o estado do §9.6.
- **9.2 `PurchaseListDataCard.vue`:** `BaseCard` + `BaseSectionHeader` (`ClipboardList`, "Dados da lista"); grade `sm:grid-cols-3`: "Nome da lista" (`BaseField required`, `BaseInput`, `maxlength` 120, `sm:col-span-2`) e "Situação" (`BaseSelect`, só no Editar); "Descrição" (opcional, `BaseTextarea`, contador `N/500`); erros por props; `blur` emite para validar o campo.
- **9.3 `PurchaseListScheduleCard.vue`:** `BaseSectionHeader` (`CalendarDays`, "Quando comprar"); (1) "Frequência" (`BaseSegmentedControl tone="brand"`, `legend` "Frequência", `FREQUENCY_OPTIONS`) e "Começa em" (`BaseInput` com `CalendarDays`, máscara `##/##/####`, `inputmode="numeric"`, placeholder "dd/mm/aaaa"; vira `YYYY-MM-DD` só com dia real, como `ScheduleFields`); (2) semanal: "Dias da semana" (`fieldset` + `BaseChipGroup` com `LIST_WEEKDAY_CHIPS`, erro abaixo); (3) mensal (sem frame, proposta): "Dia do mês" (`BaseField required`, `BaseSelect` com `MONTH_DAY_OPTIONS`, placeholder "Escolha o dia", `hint` "Em meses mais curtos, vale o último dia.", `sm:max-w-xs`); (4) diária e quinzenal: só a linha 1 (a quinzenal conta 14 dias de "Começa em"); (5) prévia: `Repeat` + "Próxima compra:" + `nextDatesText({ next_dates: preview, due_today: preview[0] === today })` (15 §8.3); Inativa: "Lista inativa: fora do calendário." (proposta); incompleto: "Escolha os dias para ver a próxima compra." (proposta).
- **9.4 `PurchaseListItemsCard.vue` e `PurchaseListFormBar.vue`:** insumos: `BaseCard` com `PurchaseItemSearchField` (`placeholder` "Buscar insumo por nome para adicionar à lista", `alreadyLabel` "Já na lista", `existingKeys` = ids na lista, `disabled` com 100 e `disabledHint` "Limite de 100 insumos por lista.") e `PurchaseListItemsTable` (`removable`, `pendingItemIds`); escolher chama `addItem`, a lixeira `removeItem` (sem confirmação: só sai ao salvar); erro de insumo da API na linha dele (texto `danger` sob o nome) e em `items`. Barra (fixa no fim como `PurchaseDraftBar`; no celular, rodapé fixo com botões em largura total): "Excluir lista" (`ghost`, `Trash2`; só no Editar) · "Alterações não salvas" (com `isDirty`) · "Cancelar" · "Salvar lista" (primário, `Save`, `loading`; desabilitado sem mudança no Editar, com "Nenhuma alteração para salvar" no `title` e para leitores de tela).
- **9.5 Diálogos (proposta, a aprovar):** **Inativar** (ao Salvar com Ativa → Inativa): `BaseConfirmDialog neutral` "Inativar a lista?" · "A lista sai do calendário e deixa de aparecer como "Para hoje". Os insumos e as compras feitas com ela continuam, e você pode reativá-la depois." · "Inativar e salvar" / "Continuar editando" (reativar não pergunta). **Excluir:** `danger` "Excluir a lista {nome}?" · "A lista e os insumos dela são excluídos. As compras feitas com ela continuam." (texto do `LINKS.md`) · "Excluir lista" / "Continuar editando" (descarta alterações sem outra pergunta). **Sair sem salvar** (com `isDirty`): `neutral` "Sair sem salvar?" · "Há alterações desta lista que ainda não foram salvas. Se sair agora, elas serão perdidas." · "Sair sem salvar" / "Continuar editando".
- **9.6 Estados (proposta, a aprovar):** Editar carregando = esqueletos dos três cartões; `PURCHASE_LIST_NOT_FOUND` ao abrir = "não encontrada" da 15 §9.8; sem insumos = `BaseEmptyState` compacto "Nenhum insumo na lista" · "Busque os insumos que você compra sempre para incluir na lista."; busca sem resultado = "Nenhum insumo encontrado" (06); repetido = opção "Já na lista" desabilitada; 100 insumos = busca desabilitada com a dica; nome repetido = erro no campo com a mensagem do servidor; limite de listas (Nova) = `BaseAlert danger` acima dos cartões; data no passado = erro em "Começa em"; alteração por outra pessoa = `BaseAlert danger` com "Recarregar e descartar minhas alterações" (relê, refaz baseline e formulário); salvando/excluindo = botão com `loading`, outros desabilitados; cozinheiro = `forbidden`; celular = cartões em coluna, nome e situação empilhados, tabela em cartões, barra fixa no rodapé.

## 10. Ações e erros

| Código | Status | Onde aparece |
|--------|--------|--------------|
| `PURCHASE_LIST_NAME_TAKEN` | 409 (`name`) | Campo "Nome da lista" |
| `PURCHASE_LIST_STARTS_IN_PAST` | 422 (`starts_on`) | Campo "Começa em" |
| `PURCHASE_LIST_LIMIT_REACHED` | 409 | Alerta acima dos cartões (`limit`) |
| `PURCHASE_LIST_CHANGED` | 409 | Alerta com "Recarregar e descartar minhas alterações" (`stale`) |
| `PURCHASE_LIST_NOT_FOUND` | 404 | Salvar ou excluir: volta à lista de listas com "Esta lista já tinha sido excluída." |
| `ITEM_NOT_FOUND`, `SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, `ITEM_INACTIVE` | 404/409 (`item_ids.{i}`) | Na linha do insumo de índice `i` do corpo enviado (`sentItemIds[i]`) e o alerta "Revise os insumos marcados." |
| `VALIDATION_ERROR` | 422 (`name`, `description`, `weekdays`, `month_day`, `starts_on`, `item_ids`) | No campo (`month_day` → `monthDay`, `starts_on` → `startsOn`, `item_ids` → `items`) |
| `FORBIDDEN_ROLE`, rede, 5xx | — | Alerta com a mensagem do servidor; o formulário fica |

Decisão pelo `code` (`toApiError`).

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Um formulário para Nova e Editar, com Salvar único (decisão 3 do design; Purchasing 10 D11) |
| D2 | A situação muda no Salvar; inativar pede confirmação (tira a lista do calendário), reativar não |
| D3 | **Q-F2 — prévia calculada na tela (A, resposta do usuário, 2026-12-19):** `previewNextDates` repete a regra do calendário da Purchasing 10 §6.4 (São Paulo) só para exibir enquanto edita; quem decide é o servidor (o detalhe mostra depois de salvar). Alternativas descartadas: B (só o gravado: errada ao mudar a frequência; na Nova, nada) e C (rota `GET /purchase-lists/preview`, uma chamada por mudança); custo: regra duplicada pequena, testada com os mesmos casos do backend |
| D4 | O insumo incluído mostra fornecedor e referência da busca; "—" na última compra até salvar (**superada pela Revisão 1**: a busca traz `last_purchase`) |
| D5 | `PATCH` só com o que mudou; `item_ids` completo quando os insumos mudaram (Purchasing 10 §4.4, D10) |
| D6 | Erro de insumo pelo índice do corpo enviado (`sentItemIds`), como a 06 faz com as linhas |
| D7 | Excluir pede confirmação e descarta alterações não salvas (definitivo; as compras ficam, Purchasing 10 D8) |
| D8 | `PurchaseItemSearchField` ganha props de texto em vez de componente novo (mesma busca `item-options`, mínimo de 2 letras) |

## 12. Ajustes em outras specs e docs (ao concluir)

`docs/purchasing/SUMMARY.md` e `CHANGELOG.md`; README da feature; [índice](../README.md).

## 13. Critérios de aceite

- [x] Nova lista grava nome, descrição, calendário e insumos (`POST`) e abre o detalhe com "Lista de compra salva."; a lista nasce Ativa.
- [x] Editar lista abre com os valores gravados, a linha "Atualizada por …" e grava só o que mudou (`PATCH` com `expected_updated_at`), abrindo o detalhe com "Alterações salvas.".
- [x] Trocar a frequência mostra só o campo dela (dias, dia do mês) e a prévia "Próxima compra: …" acompanha; dados incompletos pedem os dias.
- [x] Incluir pela busca ("Já na lista" no repetido; limite de 100), remover pela lixeira.
- [x] Inativar pede confirmação; excluir pede confirmação e volta à lista de listas com "Lista excluída."; sair com alterações pergunta.
- [x] Erros do §10 no lugar certo; conflito oferece recarregar.
- [x] Em 390 px: cartões em coluna, barra fixa no rodapé, sem rolagem horizontal.
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passam; `check_harness.py` sem achados.
- [x] Navegador (skill `verify`) verificado com a pilha real (backend da Purchasing 10 já concluído), em 1280 e 390 px.

## 14. Casos de teste

**`utils.test.ts`**
1. `localToday` em 19/12/2026 01:30 UTC → "2026-12-18" (ainda 18 em São Paulo).
2. `previewNextDates` semanal seg, qua e sáb a partir de sáb 19/12 → `["2026-12-19", "2026-12-21"]`.
3. `previewNextDates` quinzenal a partir de 07/12 em 19/12 → `["2026-12-21", "2027-01-04"]`; mensal dia 31 em fevereiro → o último dia do mês.
4. `previewNextDates` com `starts_on` no futuro nunca devolve data antes dele; incompleto → `[]`.
5. `listItemFromOption`: fornecedor sugerido, origem e referência da busca; `last_purchase` e `problem` nulos.
6. `toCreateListBody`: semanal manda `weekdays` em ordem crescente e sem `month_day`; descrição vazia some.
7. `toUpdateListBody`: só o nome mudou → `expected_updated_at` e `name`; semanal → mensal → `frequency`, `month_day` e `weekdays: null`; `starts_on` só quando mudou; `item_ids` só quando os insumos mudaram.
8. `toListErrors`: `item_ids.1` vai para o segundo id enviado; `month_day` vira `monthDay`; `PURCHASE_LIST_CHANGED` → `stale`; `PURCHASE_LIST_LIMIT_REACHED` → `limit` e alerta.

**`schemas/purchase-list-form.schema.test.ts`**
9. Nome com 1 e com 121 caracteres → a mensagem do nome; descrição com 501 → limite.
10. Semanal sem dia → `weekdays`; mensal sem dia → `monthDay`.
11. `startsOn` nulo (texto inválido) → formato; mudado para ontem → "A data de início não pode ser anterior a hoje."; ontem sem mudar → aceito.
12. Sem insumos → "Inclua ao menos um insumo."; 101 → limite.
13. Valores válidos de cada frequência passam.

**`composables/usePurchaseListForm.test.ts`**
14. Nova: Ativa, semanal sem dia, hoje em "Começa em", sem insumos, `isDirty` falso.
15. `addItem` recusa o repetido e o 101º; `pendingItemIds` traz só os novos.
16. `setFrequency('monthly')` zera os dias; voltar ao valor gravado zera `changeCount`.
17. `reseed` depois de salvar: o novo detalhe vira o baseline e o formulário fica limpo.

**`composables/useSavePurchaseList.test.ts`**
18. Nova válida → `POST`, cache do detalhe preenchido, navega para o detalhe com o aviso.
19. Editar → `PATCH` com o corpo do caso 7 e o token; navega com "Alterações salvas.".
20. `PURCHASE_LIST_NAME_TAKEN` → erro no nome; foco no campo.
21. `PURCHASE_LIST_CHANGED` → `stale` com a mensagem do servidor.
22. `ITEM_INACTIVE` em `item_ids.0` → erro na linha do primeiro insumo e o alerta.
23. `PURCHASE_LIST_STARTS_IN_PAST` → erro em "Começa em".
24. `remove` → `DELETE`, navega para a lista de listas com "Lista excluída."; `404` → "Esta lista já tinha sido excluída.".
25. Erro de rede ao salvar mantém o formulário e mostra a mensagem.

**`components/PurchaseItemSearchField.test.ts` (alterar)**
26. Com `placeholder` e `alreadyLabel`, mostra os textos dados; sem eles, os da compra (regressão da Purchasing 06).

**`components/PurchaseListScheduleCard.test.ts`**
27. Semanal mostra os chips Seg a Dom; marcar Seg e Sáb emite `[1, 6]`.
28. Mensal mostra "Dia do mês" com a dica; diária e quinzenal, nem dias nem dia do mês.
29. "Começa em" aceita "21/12/2026" e emite "2026-12-21"; "31/02/2026" emite `null` e mantém o texto.
30. Prévia: "Próxima compra: hoje, sáb 19/12 · depois seg 21/12" (relógio simulado); incompleto: "Escolha os dias para ver a próxima compra."; Inativa: "Lista inativa: fora do calendário.".

**`views/PurchaseListFormView.test.ts`**
31. Nova: `h1` "Nova lista", sem "Situação", sem "Excluir lista", sem a linha "Atualizada por".
32. Editar: `h1` "Editar lista", a linha "{nome} · Atualizada por {nome} em … às …", valores gravados nos campos.
33. Incluir pela busca põe o insumo na tabela com "—" na última compra; a lixeira o remove.
34. Salvar sem mudança no Editar: botão desabilitado com a dica.
35. Mudar a situação para Inativa e salvar abre "Inativar a lista?"; "Inativar e salvar" envia `status: 'inactive'`; "Continuar editando" não envia.
36. "Excluir lista" abre o diálogo com "As compras feitas com ela continuam."; confirmar chama o `DELETE`.
37. Voltar com alterações abre "Sair sem salvar?"; "Sair sem salvar" sai; "Continuar editando" fica.
38. Conflito: "Recarregar e descartar minhas alterações" relê e o formulário volta ao servidor.
39. `PURCHASE_LIST_NOT_FOUND` ao abrir o Editar mostra o estado "não encontrada".
40. Rota: `/compras/listas/nova` e `/compras/listas/{id}/editar` resolvem para os nomes da Purchasing 14, com os breadcrumbs do §5.
