# Stock-Count 10 — Progresso e Medição: salvamento automático, envio, atribuição e cancelamento

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-26) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Stock-Count 04](./SPEC-04-EXECUTION-LIFECYCLE-STOCK-COUNT.md) e [Stock-Count 05](./SPEC-05-MEASUREMENT-STOCK-COUNT.md) (backend, Revisão 1), [Stock-Count 07](./SPEC-07-FRONT-BASE-OVERVIEW-STOCK-COUNT.md), [Stock-Count 09](./SPEC-09-FRONT-ROUTINES-AD-HOC-STOCK-COUNT.md), [UI 17](../../components/completed/SPEC-17-COUNT-BASE-COMPONENTS-UI.md) |
| Bloqueia     | [Stock-Count 11](./SPEC-11-FRONT-REVIEW-VALIDATION-STOCK-COUNT.md) |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO.md) decisões 5, 6, 8, 12, 13, 17, 21, 25, 26, 27 e 28; Figma "15 · Contagem — Progresso" (`1106:2`), "15-1 · Enviar contagem — itens pendentes" (`1106:247`), "16 · Medição — Contagem cega" (`1112:2`), "17 · Medição — Contagem aberta" (`1107:374`), "18 · Estados — Medição" (`1107:750`), "19 · Estados — Avulsa, Progresso e Medição" (`1108:2`), "22 · Diálogos" (`1116:2`, diálogos 1 e 4) e "20 · Anotações" (`1109:2`), em `figma/LINKS.md` (arquivo removido); skill `design` |

> **Revisão (2026-12-21):** o progresso e a medição passam a ser por **cartão**: só o responsável do cartão mede, "Enviar cartão" fecha o cartão em só leitura, o admin finaliza a contagem (`POST /executions/{id}/submit` vira "Finalizar contagem") e só o admin atribui e cancela; `SubmitDialog` virou `FinalizeDialog`, `useSubmitExecution` virou `useFinalizeExecution` e `ExecutionActions` perdeu `isResponsible` ([Stock-Count 56](./SPEC-56-FRONT-CARD-PROGRESS-FINALIZE-STOCK-COUNT.md)).

---

## 1. Objetivo

As duas telas de quem **conta**: **Progresso** (`/contagem/execucoes/:executionId`: ficha, quanto foi contado, grupos a abrir, aviso de outra contagem aberta, ações **Enviar contagem**, **Iniciar** (rascunho), **Assumir** ou **Atribuir** e **Cancelar contagem**) e **Medição** (`/contagem/execucoes/:executionId/grupos/:groupId`: itens de um grupo com **parcelas** (quantidade e unidade ou fardo), total, selo, saldo esperado (só na aberta) e **salvamento automático** com versão, erro e conflito).

## 2. Escopo

**Dentro:** as duas rotas e views, componentes, service de execuções e itens, salvamento automático, diálogos de enviar (pendentes), cancelar e atribuir, testes e README.

**Fora:** excluir item, recontagem e validar (11); resultado (12); "Excluir item" **não** aparece na medição (achado 5.6: entra na conferência); modo offline (acordo §7.2); tela própria do rascunho (o progresso a cobre, §9.1).

## 3. Inventário do Figma

| Tela | Texto exato |
|------|-------------|
| **Progresso (`1106:2`)** | Breadcrumb "Início › Contagem › Progresso"; "Voltar para Contagem"; título "{rotina}" (ou "Contagem avulsa") e código "CT-0031"; selo "Em andamento"; botão primário "Enviar contagem" e menu de três pontos; **ficha**: "Responsável" (avatar, nome, papel), "Modalidade" ("Cega" e "Sem saldo na tela"; ou "Aberta" e "Saldo esperado visível"), "Iniciada" ("Hoje, 07:32" e "há 2 horas"), "Origem" ("Rotina semanal" e "Prevista Seg 24/11"; "Contagem avulsa"; "Contagem corretiva" e "Corrige CT-0025") e faixa "Instruções"; aviso "2 insumos desta contagem também estão em CT-0030, que está aberta. Você pode contar normalmente."; progresso: número grande "6", "de 15 insumos contados · 1 excluído · Salvo automaticamente às 07:48", barra, contadores "6 Contados" · "8 Pendentes" · "1 Excluídos" e "1 insumo está em mais de um grupo e conta uma vez no total."; seção "Grupos" · "Abra um grupo para medir os insumos. A ordem segue a da rotina."; cartão por grupo com selo ("Parcial"), nome, "4 de 6 insumos", "1 excluído" e "Continuar" |
| **Enviar com pendentes (`1106:247`)** | Diálogo "Há itens sem medição" · "Conte todos os itens ou peça ao administrador para excluir o que não puder ser contado." · "8 itens pendentes" · lista "{insumo} · Sem medição" (cinco) e "e mais 3 itens" · "Fechar" · "Ver itens pendentes" |
| **Medição (`1112:2`, `1107:374`)** | Breadcrumb "Início › Contagem › Medição"; "Voltar ao progresso"; título "{grupo}" com "Salvo às 07:48", código "CT-0031" e "As medições são salvas automaticamente."; ficha enxuta ("Responsável", "Modalidade", "Progresso do grupo": "4 de 6 insumos · Bebidas e Bar") e instruções; na **aberta**: "Contagem aberta: o saldo esperado aparece em cada item. Conte o que existe e informe a quantidade."; abas "Todos 6" · "Pendentes 2" · "Contados 4" e busca "Buscar por nome ou código..."; **cada item**: nome, "TOTAL" e valor ("41 un"), "BEB-001 · Bebidas · un", medição(ões) (quantidade e unidade ou fardo: "3" + "Caixa com 12 un"), "Adicionar medição", selo ("Contado", "Pendente", "Zero informado") e, na aberta, "Saldo esperado: 48 un"; para zero, a dica "Zero é uma medição válida."; rodapé "6 itens neste grupo" e "Voltar ao progresso" |
| **Estados da medição (`1107:750`)** | Indicador (cabeçalho e total do item): "Salvando…", "Salvo às 07:48", "Erro ao salvar"; "Enviar contagem" desabilitado com medição sendo salva; erro de rede no item: "Erro ao salvar" · "Não foi possível salvar esta medição. Verifique a conexão." · "Tentar novamente" (valor digitado fica); 422: o texto da API no campo; conflito (409): "Este item foi alterado por outra pessoa. Mostramos o valor atual; confira e, se precisar, meça de novo." · "Entendi" |
| **Estados (`1108:2`)** | Carregando: cabeçalho (código e situação) visível e esqueleto do resto. Enviada: "Contagem enviada. Aguardando validação do administrador. As medições não podem mais ser alteradas." Cancelada: "Contagem cancelada por Marcos Silva em 24/11 às 09:10. Motivo: "Contagem aberta por engano." As medições ficam guardadas." Não responsável: "Você não é o responsável por esta contagem (Marcos Silva). Assuma a contagem para medir." · "Assumir contagem". Erro: "Não foi possível carregar a contagem" · "Verifique sua conexão e tente novamente." · "Tentar novamente"; 404: "Contagem não encontrada" · "Ela pode ter sido removida ou não pertence a esta empresa." · "Voltar para Contagem". Aba sem itens: "Nenhum item pendente" · "Todos os itens deste grupo já foram contados." · "Ver todos os itens". Item excluído: só leitura, "Excluído por Carlos André: "Garrafa quebrada, item descontinuado."" e selo "Excluído" |
| **Cancelar contagem (`1116:2`, diálogo 1)** | "Cancelar a contagem CT-0031?" · "{rotina} · Em andamento" · "As medições e o histórico ficam guardados. A contagem passa a Cancelada e não pode ser retomada." · "Motivo" (obrigatório, contador "27/500") · "Voltar" · "Cancelar contagem" |
| **Assumir ou atribuir (`1116:2`, diálogo 4)** | "Quem conta a CT-0031?" · "CT-0031 · Em andamento · Hoje o responsável é Marcos Silva." · opções "Assumir a contagem" ("Você passa a ser o responsável e pode medir.") e "Atribuir a outra pessoa" ("Escolha um administrador ou estoquista ativo.") com select "Novo responsável" · "As medições já feitas continuam com a autoria de quem as fez." · "Voltar" · "Confirmar" |
| **Papéis e adaptação (`1109:2`)** | Admin: menu "Assumir ou atribuir" e "Cancelar contagem"; **"Enviar contagem" só para o responsável**; só mede se for o responsável (assume antes); na aberta vê "Saldo esperado". Estoquista: "Enviar contagem" só se responsável; menu só "Cancelar contagem" (a própria); na cega nunca vê saldo, custo nem diferença. Tablet: grupos em duas colunas, aviso de outra contagem em largura total, ficha da medição só com responsável e progresso, medições numa faixa abaixo do nome e total à direita. Celular: grupos em coluna única, "Enviar contagem" fixo no rodapé, total vira barra no topo, ficha recolhida (abre ao toque), item vira cartão com medições empilhadas, quantidade abre teclado numérico |

**Divergências do desenho (registradas):** (a) o frame 16 (cega) é o 17 sem "Saldo esperado"; o `LINKS.md` aponta `1107:2`, o nó atual é `1112:2`; (b) o exemplo "6,5 un" recusado com "Use unidades inteiras para este insumo." supõe regra que o backend **não** tem (`un` aceita até 3 casas): a tela mostra o texto da API (05, `MEASUREMENT_INVALID`); (c) a anotação do frame 20 diz que "Enviar contagem" só aparece ao responsável e corta a frase; esta spec o **mostra desabilitado** ao admin não responsável, com a dica "Assuma a contagem para enviar." (a API aceitaria; a tela é mais estrita de propósito, D6); (d) o rascunho (`draft`) não tem frame: o progresso o cobre, sem "Iniciada" e com "Iniciar contagem" no lugar de "Enviar contagem"; (e) com o responsável padrão da rotina desativado, o início da 09 reaproveita `AssignDialog`; (f) o breadcrumb do desenho traz código e grupo; o título é estático (07 D2).

## 4. Estrutura de arquivos

Tudo em `frontend/src/features/stock-count/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `route.ts` | alterar | Duas filhas (§5) |
| `service.ts` | alterar | Execução, itens, medição, envio, atribuição, cancelamento (§8) |
| `schemas/execution-detail.schema.ts`, `item.schema.ts` | criar | `ExecutionOut`; `ItemOut` e `ItemOpenOut` |
| `schemas/measurement-form.schema.ts`, `execution-actions.schema.ts` | criar | Parcelas do formulário e corpo do `PATCH`; cancelar e atribuir |
| `composables/useExecution.ts`, `useExecutionItems.ts` | criar | Um `ExecutionOut`; itens de um grupo, filtros na URL |
| `composables/useStartExecution.ts`, `useSubmitExecution.ts`, `useAssignExecution.ts`, `useCancelExecution.ts` | criar | Iniciar o rascunho; enviar; assumir e atribuir; cancelar |
| `composables/useMeasurementAutosave.ts`, `useSaveTracker.ts` | criar | Salvamento de um item (§9.5); estado de salvamento da tela |
| `components/ExecutionHeaderCard.vue` | criar | Ficha (completa e enxuta); 11 e 12 a reaproveitam |
| `components/ExecutionStatusBanner.vue`, `OverlapNotice.vue`, `ProgressSummary.vue` | criar | Enviada, cancelada, não responsável; aviso de outra contagem; número, barra e contadores |
| `components/GroupProgressCard.vue`, `SubmitPendingDialog.vue` | criar | Cartão do grupo; "Há itens sem medição" |
| `components/CancelExecutionDialog.vue`, `AssignDialog.vue`, `ExecutionMenu.vue` | criar | Cancelar; "Quem conta?"; menu de três pontos |
| `components/MeasureItemCard.vue`, `MeasurementRow.vue`, `SaveIndicator.vue` | criar | Item com parcelas; quantidade e unidade ou fardo; "Salvando…", "Salvo às…", "Erro ao salvar" |
| `views/ExecutionProgressView.vue`, `MeasureView.vue` | criar | Progresso; medição |
| `views/*.stories.ts` | criar | Stories (caso 46) |
| `constants.ts`, `types.ts`, `utils.ts`, `fixtures.ts`, `README.md` | alterar | Unidades por base, rótulos, totais, exemplos |
| (testes) | criar | Casos 01 a 48, ao lado de cada arquivo |

Reaproveitado: o responsável é o único que mede (05, decisão 12): a API devolve `403 NOT_RESPONSIBLE` ao admin que não assumiu; a tela já impede. A API devolve `ItemOpenOut` (com `expected`) só na **aberta**, durante o preenchimento (05 §5): o frontend lê o campo se vier, nunca o pede nem calcula. `ItemOut.item` traz `base_unit` e `packages` ativos (05 R1): daí saem as opções do seletor (`g`: `kg` e `g`; `ml`: `l` e `ml`; `un`: `un`). `BaseDecimalInput` e `shared/utils/decimal.ts` (`addDecimal`, `multiplyDecimal`, `formatDecimal`, `compareDecimal`, usados por `features/movements`); `BaseDropdownMenu`, `BaseDialog`, `BaseAlert`, `BaseBadge`, `BaseAvatar`, `BaseSkeleton`, `BaseTextarea`, `BaseSelect`, `BaseSegmentedControl`, `BaseFilterBar`, `BaseProgress` (UI 17). Sessão: `features/auth/store.ts` (`user.id` × `responsible.id`). `onBeforeRouteLeave` e `beforeunload` avisam de alteração não salva (padrão do `sales`).

## 5. Rota e navegação

| Caminho | Nome | `meta.title` | Acesso |
|---------|------|--------------|--------|
| `execucoes/:executionId` | `contagem-execucao` | "Progresso" | admin e estoquista |
| `execucoes/:executionId/grupos/:groupId` | `contagem-medicao` | "Medição" | admin e estoquista |

`:groupId` é o id do **grupo congelado** (`ExecutionOut.groups[].id`, 04). Contagem sem grupos (avulsa de categorias, itens ou todos) mostra **um** cartão "Insumos da contagem" que abre `.../grupos/todos` (o literal `todos` lista todos os itens, sem filtro de grupo). "Voltar para Contagem" → Visão Geral; "Voltar ao progresso" → progresso.

## 6. Contrato consumido

`GET /stock-count/executions/{id}`, `GET /executions/{id}/items`, `PATCH /executions/{id}/items/{item_id}`, `POST /executions/{id}/start`, `/submit`, `/assign`, `/cancel`, `GET /stock-count/responsibles` (só admin).

| Código | Onde | Mensagem na tela |
|--------|------|------------------|
| `EXECUTION_NOT_FOUND` (404) | abrir | "Contagem não encontrada" · "Ela pode ter sido removida ou não pertence a esta empresa." |
| `EXECUTION_STATUS_INVALID` (409) | qualquer ação | Recarrega a contagem e mostra o aviso da situação nova (enviada, cancelada, concluída) |
| `NOT_RESPONSIBLE` (403) | medir, enviar, iniciar | "Você não é o responsável por esta contagem ({nome}). Assuma a contagem para medir." (e recarrega) |
| `ITEM_VERSION_CONFLICT` (409) | medir | O aviso do frame com "Entendi"; relê o item e mostra o valor atual |
| `ITEM_EXCLUDED`, `ITEM_NOT_EDITABLE` (409) | medir | "Este item foi excluído da contagem." e "Este item já foi enviado. Só os itens em recontagem podem ser alterados."; relê o item |
| `MEASUREMENT_INVALID` (422, `measurements.N.*`) | medir | O texto da API no campo da parcela |
| `ITEMS_PENDING` (422) | enviar | O mesmo diálogo "Há itens sem medição" |
| `ALL_ITEMS_EXCLUDED` (422) | enviar | "Todos os itens foram excluídos. Cancele a contagem." |
| `RESPONSIBLE_INVALID` (422, `responsible_id`) | atribuir | "Escolha um administrador ou estoquista ativo." |
| `EXECUTION_ACTION_FORBIDDEN` (403) | cancelar | "Você não pode cancelar esta contagem." |
| Rede ou 5xx | salvar | Erro por item do frame 18; o resto, o estado de erro do frame 19 |

## 7. Schemas e tipos

`ExecutionOut` (04 §5, R1), `ItemOut` e `ItemOpenOut` (05 §5, R1). Formulário de medição (`measurement-form.schema.ts`): por item, `rows: [{ quantity: string, unit: Unit | null, packageId: string | null }]` (1 a 20); cada linha: `quantity` decimal em texto, `>= 0`, até 3 casas, e exatamente um entre `unit` e `packageId`; corpo do `PATCH`: `{ version, measurements: [{ quantity, unit?, package_id? }] }`. Linha com quantidade em branco **não é enviada** (§9.5). Cancelar: `reason` de 10 a 500; atribuir: `responsibleId` (o próprio usuário ou outro). `types.ts`: `Execution`, `ExecutionItem`, `Measurement`, `GroupProgress`, `SaveState` (`idle`·`dirty`·`saving`·`saved`·`error`·`conflict`).

## 8. Dados

`service.ts`: `getExecution(id)`, `listExecutionItems(id, query)`, `saveMeasurements(id, itemId, body)`, `startExecution(id)`, `submitExecution(id)`, `assignExecution(id, responsibleId)`, `cancelExecution(id, reason)`. Itens: `group_id` (omitido em `todos`), `status` (`pending`·`counted`), `search`, `page`, `page_size` (50). URL: `?aba=todos|pendentes|contados&busca=&pagina=`. Chaves `stockCountKeys.execution(id)`, `.items(id, query)`; salvar uma medição **atualiza o item no cache** com a resposta (nova `version` e `total`) e invalida só `.execution(id)`; enviar, atribuir, cancelar e iniciar invalidam `['stock-count']`. Progresso e grupos se atualizam ao voltar de uma medição.

## 9. Componentes

1. **`ExecutionProgressView.vue`:** `ExecutionHeaderCard` (título, código, selo; "Enviar contagem" para o responsável, desabilitado com a dica "Assuma a contagem para enviar." para o admin não responsável e invisível para os outros; no **rascunho** o botão é "Iniciar contagem" e o selo "Rascunho"; `ExecutionMenu`); ficha com os quatro campos e instruções; `OverlapNotice` (`overlaps`: "{N} insumos desta contagem também estão em {CT-XXXX}, que está aberta. Você pode contar normalmente."; uma linha por execução); `ProgressSummary` (número, "de {total} insumos contados · {excluídos} excluído(s) · Salvo automaticamente às {hora}", `BaseProgress` com rótulo "Progresso da contagem: {counted} de {total} insumos", três contadores e, se a soma dos grupos passa do total, "{N} insumo(s) está(ão) em mais de um grupo e conta(m) uma vez no total."); seção "Grupos" com `GroupProgressCard`: selo **"Pendente"** (nada contado nem excluído), **"Parcial"** ou **"Completo"** (contados + excluídos = total), nome, "{contados} de {total} insumos", "{N} excluído(s)", botão "Continuar" (ou "Ver" se não aceita mais medição); `ExecutionStatusBanner` para enviada, cancelada e não responsável.
2. **`ExecutionMenu.vue`** ("Ações da contagem"): **admin:** "Assumir ou atribuir" (`AssignDialog`) e "Cancelar contagem"; **estoquista responsável:** só "Cancelar contagem". Cancelar só em `draft`, `in_progress`, `awaiting_validation`; nas outras o menu não aparece.
3. **`AssignDialog.vue`:** as duas opções do frame (rádio); "Atribuir a outra pessoa" abre "Novo responsável" (`GET /responsibles`, sem o atual); "Confirmar" chama `assign` (assumir = o próprio id). **`CancelExecutionDialog.vue`:** motivo com contador `/500`, "Cancelar contagem" desabilitado com < 10 caracteres; sucesso "Contagem cancelada." e vai à Visão Geral.
4. **`SubmitPendingDialog.vue`:** abre ao clicar "Enviar contagem" com `progress.pending > 0` **sem chamar a API**; "{N} itens pendentes", cinco primeiros nomes (`GET items?status=pending&page_size=6`) com "Sem medição" e "e mais {N−5} itens"; "Ver itens pendentes" leva à medição do primeiro grupo com pendência, aba "Pendentes"; "Fechar" fecha. Sem pendências chama `submit`; sucesso "Contagem enviada." e a tela vira "Enviada" (o admin vai à conferência pelo botão "Conferir contagem" do banner, 11). Um `ITEMS_PENDING` da API abre o mesmo diálogo.
5. **Salvamento automático (`useMeasurementAutosave` por item):** estados `idle`, `dirty`, `saving`, `saved`, `error`, `conflict`. Cada mudança marca `dirty` e agenda o envio **600 ms depois da última tecla**; só envia com **todas** as linhas com quantidade preenchida e válida (linha em branco mantém `dirty` sem chamada; o selo segue "Pendente"). **Escritas de um item em fila:** uma em voo; a próxima usa a `version` da anterior (nunca duas com a mesma). `200`: guarda `version`, `total`, `status`, vira `saved`. `MEASUREMENT_INVALID`: mensagem na linha, item `error` sem repetir sozinho. Rede ou 5xx: `error` com "Tentar novamente" (reenvia o que está na tela). `ITEM_VERSION_CONFLICT`: `conflict`: mostra o aviso, **descarta a edição local**, relê o item e volta a `idle` no "Entendi". Não há voltar item contado a pendente (a API exige ao menos uma parcela): remover a última parcela fica desabilitado; o caminho é informar zero. `useSaveTracker` (provido pela view) soma os estados: `SaveIndicator` ("Salvando…" se algum `saving`; "Erro ao salvar" se algum `error`; "Salvo às {hora}" da última resposta, ou o `last_saved_at` da API ao abrir) e desabilita "Enviar contagem" com `dirty`, `saving` ou `error`. Sair ou fechar a aba com alteração pendente avisa: "Há medições que ainda não foram salvas. Sair mesmo assim?".
6. **`MeasureItemCard.vue`:** nome, "TOTAL" e total, "{SKU} · {categoria} · {unidade}", linhas, "Adicionar medição" (até 20), selo (`Contado`, `Pendente`, `Zero informado` com total 0, `Excluído`) e, na aberta, "Saldo esperado: {expected}" na unidade de exibição. O total é o do servidor depois de salvar e, em edição, **calculado no cliente** (`toDisplayTotal`: soma na base e conversão para a unidade de exibição, mesmas casas do backend: base 4, exibição 3). Item excluído: só leitura, com motivo e quem excluiu. "Zero é uma medição válida." com total zero.
7. **`MeasurementRow.vue`:** `BaseDecimalInput` (`inputmode="decimal"`) e `BaseSelect` com as unidades da base e os **fardos ativos** do insumo (rótulo "{nome} com {fator} {unidade base}", ex.: "Caixa com 12 un"); remover a linha (desabilitado se única). A unidade inicial é a de exibição do insumo.
8. **`MeasureView.vue`:** cabeçalho com `SaveIndicator`, ficha enxuta, avisos (aberta; não responsável: campos desabilitados e banner com "Assumir contagem" para o admin), abas "Todos", "Pendentes", "Contados" com os totais do **grupo** (`GroupProgressOut`) e busca (`BaseFilterBar`), lista de `MeasureItemCard` paginada (`BaseTableFooter`: "Exibindo X a Y de N itens") e rodapé "{N} itens neste grupo" com "Voltar ao progresso". Aba sem itens: "Nenhum item pendente" · "Todos os itens deste grupo já foram contados." · "Ver todos os itens".
9. **Responsivo:** no celular o total do progresso vira barra no topo e "Enviar contagem" fica fixo no rodapé; a ficha da medição recolhe; as parcelas empilham.

## 10. Ações e erros

Iniciar (rascunho): progresso em andamento com "Contagem iniciada."; enviar "Contagem enviada."; atribuir "Responsável atualizado." (se assumiu, libera os campos); cancelar "Contagem cancelada." e volta à Visão Geral. `EXECUTION_STATUS_INVALID` e `NOT_RESPONSIBLE` recarregam a contagem e mostram o banner da situação nova; `404` mostra "Contagem não encontrada".

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Escritas do mesmo item em fila, cada uma com a `version` da resposta anterior | O servidor recusa a versão velha (decisão 26); sem fila, a digitação rápida geraria conflito contra si mesmo |
| D2 | Só envia quando todas as linhas têm quantidade | A API exige quantidade em toda parcela |
| D3 | Conflito de versão: descarta a edição local e mostra o valor atual | Decisão 12 do acordo: sem tela de resolução |
| D4 | Não há como desfazer "contado": informa-se zero | A API exige uma parcela (05); zero é medição válida |
| D5 | "Enviar contagem" calcula pendentes pelo `progress`, sem chamar a API | Evita uma ida ao servidor; a API segue sendo a regra |
| D6 | O admin não responsável vê "Enviar contagem" desabilitado | Frame 20 corta a frase; a regra do servidor é mais frouxa; mostrar e bloquear explica o caminho ("assuma") |
| D7 | O total em edição é calculado no cliente, o definitivo é o do servidor | Resposta imediata; a conversão repete a do estoque, com teste dos mesmos números |
| D8 | O rascunho usa a tela de progresso | Sem frame próprio; as ações são as mesmas |
| D9 | Um cartão "Insumos da contagem" para a avulsa sem grupos | Sem grupo congelado; a rota `todos` evita id inventado |

## 12. Ajustes em outras specs e regras

- **Stock-Count 07:** a linha de execução e "Continuar" abrem `contagem-execucao`. **09:** "Iniciar" e "Salvar rascunho" levam ao progresso; o diálogo de responsável do início reaproveita `AssignDialog`. **11 e 12:** reaproveitam `ExecutionHeaderCard`, `ExecutionStatusBanner` e `AssignDialog`.
- `docs/stock-count/figma/LINKS.md`: o frame 16 é `1112:2` (a linha diz `1107:2`); corrigir ao concluir. Nenhum teste existente quebra.

## 13. Critérios de aceite

- [x] O responsável mede por unidade e por fardo, adiciona e remove parcelas, informa zero, e vê o total certo na hora e depois de salvar.
- [x] O salvamento automático envia 600 ms depois da última tecla, em fila por item, e mostra "Salvando…", "Salvo às…" e "Erro ao salvar"; o conflito de versão mostra o aviso e relê o valor atual.
- [x] Na contagem cega nada de saldo aparece; na aberta, "Saldo esperado" por item.
- [x] "Enviar contagem" abre o diálogo de pendentes quando faltam itens e fica desabilitado com salvamento em andamento; só o responsável envia.
- [x] O admin assume ou atribui; o estoquista cancela só a própria; cancelar pede motivo.
- [x] Carregando, erro, 404, enviada e cancelada como no frame 19; `vue-tsc`, lint e `npm run test` inteiros verdes; `axe` sem violações; verificação visual (skill `design`) em 1440, 768 e 390 px.

## 14. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `schemas/item.schema.test.ts` | `ItemOut` e `ItemOpenOut` das fixtures | Passam; `expected` só no aberto |
| 02 | `schemas/measurement-form.schema.test.ts` | Quantidade negativa, com 4 casas, vazia; `unit` e `packageId` juntos | Recusados |
| 03 | `utils.test.ts` | `toDisplayTotal`: 3 caixas de 12 un + 5 un; 2 caixas de 5 kg + 500 g (em kg) | `41 un`; `10,500 kg` |
| 04 | `utils.test.ts` | `toDisplayTotal` com g e kg misturados e 4 casas | Igual ao do backend (`to_base`/`to_display`) |
| 05 | `utils.test.ts` | `groupStatus` (pendente, parcial, completo) | Pelo contado mais excluído contra o total |
| 06 | `service.test.ts` | `saveMeasurements`, `submitExecution`, `assignExecution`, `cancelExecution` | Rotas e corpos certos |
| 07 | `composables/useMeasurementAutosave.test.ts` | Digitar três vezes em 300 ms | Uma só chamada, 600 ms depois da última |
| 08 | `composables/useMeasurementAutosave.test.ts` | Linha com a quantidade em branco | Nenhuma chamada; item `dirty` e "Pendente" |
| 09 | `composables/useMeasurementAutosave.test.ts` | Duas edições durante uma escrita em voo | A segunda espera e usa a `version` da resposta |
| 10 | `composables/useMeasurementAutosave.test.ts` | `ITEM_VERSION_CONFLICT` | `conflict`; o valor local é descartado e o item relido |
| 11 | `composables/useMeasurementAutosave.test.ts` | Rede/5xx; "Tentar novamente" | `error`; o valor digitado fica; o reenvio manda o que está na tela |
| 12 | `composables/useMeasurementAutosave.test.ts` | `MEASUREMENT_INVALID` | A mensagem na linha; sem repetição automática |
| 13 | `composables/useSaveTracker.test.ts` | Itens `saving`, `error` e `saved` | O indicador certo; "Enviar" desabilitado com `dirty`, `saving` ou `error` |
| 14 | `components/MeasurementRow.test.ts` | Unidades de um insumo em g; em ml; em un | `kg`/`g`; `l`/`ml`; `un` |
| 15 | `components/MeasurementRow.test.ts` | Fardos ativas | Rótulo "Caixa com 12 un"; a inativa não aparece |
| 16 | `components/MeasurementRow.test.ts` | Remover a única linha | Desabilitado |
| 17 | `components/MeasureItemCard.test.ts` | Cega e aberta | Sem "Saldo esperado" na cega; com o valor na aberta |
| 18 | `components/MeasureItemCard.test.ts` | Selos: contado, pendente, zero, excluído | Os quatro com o texto do frame |
| 19 | `components/MeasureItemCard.test.ts` | Item excluído | Só leitura, com o motivo e o autor |
| 20 | `components/MeasureItemCard.test.ts` | Responsável diferente | Campos desabilitados |
| 21 | `components/SaveIndicator.test.ts` | Os três estados | "Salvando…", "Salvo às 07:48", "Erro ao salvar" |
| 22 | `components/ProgressSummary.test.ts` | 6 de 15 com 1 excluído | O número, a barra a 40% com o rótulo, os contadores e a frase dos repetidos |
| 23 | `components/GroupProgressCard.test.ts` | Pendente, parcial, completo; "Ver" sem medição | Selo, textos e botão certos |
| 24 | `components/OverlapNotice.test.ts` | Uma e duas execuções | A frase do frame; sem sobreposição, nada |
| 25 | `components/ExecutionMenu.test.ts` | Admin; estoquista responsável; estoquista não responsável; `completed` | Itens por papel; sem menu |
| 26 | `components/AssignDialog.test.ts` | Assumir; atribuir | `assign` com o próprio id; com o escolhido; "Confirmar" desabilitado sem escolha |
| 27 | `components/CancelExecutionDialog.test.ts` | Motivo de 5, 12 e 501 caracteres | Desabilitado; habilitado; recusa |
| 28 | `components/SubmitPendingDialog.test.ts` | 8 pendentes | "8 itens pendentes", cinco nomes e "e mais 3 itens" |
| 29 | `composables/useSubmitExecution.test.ts` | Sucesso; `ITEMS_PENDING`; `ALL_ITEMS_EXCLUDED` | "Contagem enviada."; o diálogo; a mensagem |
| 30 | `composables/useAssignExecution.test.ts` | Sucesso; `RESPONSIBLE_INVALID` | "Responsável atualizado."; a mensagem |
| 31 | `composables/useCancelExecution.test.ts` | Sucesso; `EXECUTION_ACTION_FORBIDDEN` | Vai à Visão Geral; a mensagem |
| 32 | `views/ExecutionProgressView.test.ts` | Responsável, em andamento | Ficha, progresso, grupos e "Enviar contagem" habilitado |
| 33 | `views/ExecutionProgressView.test.ts` | Admin não responsável | "Enviar contagem" desabilitado com a dica; o banner com "Assumir contagem" |
| 34 | `views/ExecutionProgressView.test.ts` | Pendentes e "Enviar contagem" | O diálogo, sem chamar a API |
| 35 | `views/ExecutionProgressView.test.ts` | Enviada; cancelada | Os banners do frame 19, sem botões de ação |
| 36 | `views/ExecutionProgressView.test.ts` | Rascunho | "Iniciar contagem" no lugar de "Enviar contagem" |
| 37 | `views/ExecutionProgressView.test.ts` | Avulsa sem grupos | Um cartão "Insumos da contagem" que abre `.../grupos/todos` |
| 38 | `views/ExecutionProgressView.test.ts` | Carregando, erro, 404 | Os estados do frame 19 |
| 39 | `views/MeasureView.test.ts` | Abas e busca na URL | Chamadas com `status`, `search`, `group_id`; os totais do grupo nas abas |
| 40 | `views/MeasureView.test.ts` | Aba sem itens | "Nenhum item pendente" e "Ver todos os itens" |
| 41 | `views/MeasureView.test.ts` | Digitar numa linha | O total muda na hora; depois do `200`, vira o do servidor |
| 42 | `views/MeasureView.test.ts` | Sair com alteração pendente | Pede "Há medições que ainda não foram salvas. Sair mesmo assim?" |
| 43 | `views/MeasureView.test.ts` | Não responsável | Campos desabilitados e o banner |
| 44 | `views/MeasureView.test.ts` | Contagem enviada ou cancelada | Só leitura |
| 45 | `route.test.ts` | Rotas e `meta.title` | Nomes e acesso certos |
| 46 | stories | "Progresso", "Medição cega", "Medição aberta", "Estados de salvamento", "Enviada", "Cancelada" | `axe` sem violações |
| 47 | `views/MeasureView.test.ts` | Contagem cega: nenhum texto "esperado" na tela | Ausente em todos os itens |
| 48 | `views/MeasureView.test.ts` | Remover a última parcela de um item contado | O botão desabilitado; "zero" é o caminho |

> **Revisão 1 (2026-11-26), na implementação:**
> - **Contrato real:** `ExecutionOut.responsible` é `{id, name}`, sem o papel: a ficha mostra o nome, sem "Estoquista" embaixo. A origem de rotina mostra o nome da rotina e "Prevista {dia}" (o contrato não diz "Rotina semanal"). `ItemOut` e `ItemOpenOut` são lidos por uma união (o aberto primeiro, para não perder o `expected`). O salvamento relê o item em `GET /executions/{id}/items/{item_id}` no conflito e quando o item sai da contagem (`ITEM_EXCLUDED`, `ITEM_NOT_EDITABLE`). `assign` vale em rascunho, em andamento e aguardando validação: o menu do admin mostra "Assumir ou atribuir" nas três.
> - **Arquivos:** `ExecutionOut` saiu de `schemas/preview.schema.ts` (Stock-Count 09) para `schemas/execution-detail.schema.ts`; `useExecution` já existia (Stock-Count 09). Os quatro composables de ação usam `composables/useExecutionActions.ts` (o tratamento comum dos erros e a invalidação), e os casos 29 a 31 estão em `composables/useExecutionActions.test.ts`. `useItemsFilters` fica em `useExecutionItems.ts`.
> - **Textos decididos aqui (sem frame):** concluída "Contagem concluída. As medições não podem mais ser alteradas."; estoquista que não é o responsável "Você não é o responsável por esta contagem ({nome}). Peça ao administrador para atribuí-la a você."; abas vazias "Nenhum item contado" e "Nenhum item neste grupo"; busca sem resultado "Nenhum item encontrado"; a dica do rascunho "Assuma a contagem para iniciar."; o diálogo de sair "Há medições que ainda não foram salvas. Sair mesmo assim?" com "Sair" e "Continuar medindo"; ao fechar a aba, o aviso é o do navegador. O admin vê "Conferir contagem" no cabeçalho de uma contagem enviada, quando a rota da Stock-Count 11 existir.
> - **"Enviar contagem" e o salvamento:** o progresso não tem campos de medição, então o bloqueio por salvamento pendente (§9.5) atua na saída da medição (o diálogo e o `beforeunload`). Um item ainda esperando os 600 ms ao sair do cartão (outra aba, outra página) é enviado na hora. Salvar uma medição invalida só a contagem e a lista de pendentes do diálogo.
> - **Stock-Count 09 (§12):** o diálogo "Quem conta?" do "Iniciar" da rotina continua próprio: ele repete o início com o responsável, e o `AssignDialog` troca o responsável de uma contagem que já existe.
> - **Aparência, padrões do sistema sobre o frame:** rótulos das abas da medição no `BaseSegmentedControl` (rolam de lado no celular); o seletor de unidade é o `BaseSelect`; no celular "Enviar contagem" fica fixo no rodapé, mas o total não vira uma barra no topo e a ficha não recolhe (empilha os quatro campos); o menu de três pontos fica numa linha própria no celular.
> - **Fora da lista:** `composables/useExecutionActions.ts`; `schemas/filters.schema.ts` (abas da medição na URL); `utils.ts` (`toDisplayTotal`, `groupStatus`, `itemBadge`, `startedText`, `relativeText`); `service.ts` (`toItemsParams`, `getExecutionItem`); `test-utils.ts` (a rota da medição); `README.md` da feature.
> - **Verificação:** 56 testes novos (casos 01 a 48 e os de apoio), suíte inteira do frontend (293 arquivos, 2163 testes), `vue-tsc` e lint; axe sem violações nas 9 stories (Progresso, Não responsável, Enviada, Cancelada, Rascunho; Medição cega, Medição aberta, Estados de salvamento, Enviada); Storybook no Chromium a 960 px de conteúdo, 768 e 390, sem rolagem horizontal da página, comparado com `1106:2`, `1107:374` e `1107:750` por `get_screenshot`.

> **Revisão 2 (2026-11-26), correções do usuário ([Stock-Count 14](./SPEC-14-FRONT-CORRECTIONS-STOCK-COUNT.md), item 1):** o progresso mostra a trilha "Histórico da contagem" (`EventTimeline`) abaixo dos grupos, em qualquer situação, para ver a troca de responsável ("Responsável alterado · quem fez", "De X para Y.") onde ela acontece.

> **Revisão 3 (2026-11-26), correções do usuário ([Stock-Count 14](./SPEC-14-FRONT-CORRECTIONS-STOCK-COUNT.md), item 8):** na Medição, as abas (agora "Todos (N) | Pendentes (N) | Contados (N)", no tom neutro) e a busca ficam juntas no topo de um cartão que contém os itens, e a busca ocupa o resto da linha (no celular, embaixo das abas, na largura toda), como a opção B2 do Figma (`1280:1190`). Organização por grupo, cartão do item, rota e API sem mudança. Design superado pela correção.

> **Revisão 4 (2026-12-04), [Stock-Count 19](./SPEC-19-FRONT-LABELS-PENDINGS-STOCK-COUNT.md):** o progresso ganha "Ler etiquetas", os cartões "Etiquetas lidas" e "Potes pesados" e as etiquetas por grupo; os grupos completos dizem "Revisar". O envio passa pelo `SubmitDialog`, que mostra o corte, e `SubmitPendingDialog` diz "Ainda falta medir". Na medição, o semi-preparado mostra as etiquetas lidas, o pote com o peso, "Sem lote (só se houver)" e "Não há etiquetas"; `ITEM_MOVED_WHILE_MEASURING` mostra "Medir de novo" (`restart: true`).

> **Revisão 5 (2026-12-04) — verificação ponta a ponta, F15 e F11:** a medição de uma contagem estornada mostra o aviso vermelho "Contagem estornada. O estoque voltou ao que era antes da validação. As medições não podem mais ser alteradas." no lugar de "Contagem concluída". Antes do primeiro envio, o corte aparece como "ao enviar, hoje (dd/mm/aaaa)", sem a hora de agora.

> **Revisão 6 (2026-12-07), revisão de frontend da série ADR-003 (decisões 168 a 178; A3 do acordo):** (1) a leitura de etiquetas e o texto do QR danificado (decisões 168 e 177) ficam com a [Stock-Count 19](./SPEC-19-FRONT-LABELS-PENDINGS-STOCK-COUNT.md), que é dona do leitor. (2) Rótulo: a Medição aberta mostra "Saldo esperado: X" e a frase "o saldo esperado aparece…" nos frames aprovados da Rodada 2 · E (seção `1527:2876`), e a Rodada 5 já traz "Estoque atual: X". Esses textos **não** foram alterados no Figma nesta revisão: a redação de "saldo esperado" depende de confirmação do usuário (em aberto).

> **Revisão 7 (2026-12-07), confirmação do usuário:** o rótulo "Saldo esperado: X" da Medição aberta (Rodada 2 · E) vira "Estoque atual: X" (10 textos trocados no Figma em 2026-12-07). As frases "o saldo esperado aparece…" e "Com saldo esperado" não mudaram e seguem como pendência de redação. Nenhum código mudou.

> **Revisão 8 (2026-12-07), confirmação de textos da série ADR-003 (REVISOES §8.4, item 2):** a frase "o saldo esperado aparece…" da Medição aberta é a mesma do cartão "Contagem aberta" e passa a ser **"O estoque atual aparece durante a contagem."** (confirmação do usuário de 2026-12-07; redação em [Stock-Count 14, Revisão 4](./SPEC-14-FRONT-CORRECTIONS-STOCK-COUNT.md)). "Com saldo esperado" continua sem redação confirmada, e a sessão não mudou código nem Figma.

> **Revisão 9 (2026-12-31):** filtros da medição (§8). O item medido continua na lista enquanto a pessoa está nela; ao sair (outra aba, grupo ou tela) a lista é relida, e as outras listas saem do cache no salvamento. A lista anterior só fica na tela em outra página ou busca da mesma aba e grupo; trocar de aba mostra o esqueleto. O salvamento de um cartão que já saiu da tela atualiza a lista e os contadores (`onSaved` virou prop do `MeasureItemCard`, no lugar do evento `saved`).
