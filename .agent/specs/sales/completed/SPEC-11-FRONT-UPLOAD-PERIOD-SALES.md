# Sales 11 — Novo lançamento: envio do arquivo e período (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-20) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Sales 02, Sales 04, Sales 10 |
| Bloqueia     | Sales 12 |
| Referência   | [Acordo](../../../docs/sales/ACORDO.md) decisões 9, 18 a 23 e 36; [ADR-002](../../../docs/sales/adr/ADR-002-IMPORTACAO-DE-ARQUIVO-NO-SERVIDOR.md); Figma "Novo Lançamento - Envio (Light)" (`644:2`), fileKey `uQ1EIUdvEy6pG1Uu570cXb`; [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3.9; skill `design` |

> **Revisão (2026-12-31) — planejada, ainda não implementada ([acordo da remodelagem](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md)):** envio, colunas e período passam para a página única ([Sales 37](../SPEC-37-FRONT-ONE-PAGE-POSTING-SALES.md)); antes dela, a pergunta do "Valor" e o faturamento lido entram nesta tela ([Sales 32](../SPEC-32-FRONT-READ-REVENUE-SALES.md)).

> **Revisão 1 (2026-11-20) — implementação:** (1) **Contrato real:** campo de coluna enviado vazio desliga a coluna opcional no backend (`choose_columns`); o reenvio manda as cinco chaves (`''` = "Nenhuma") e o caso 05 confere isso, no lugar de "só com valor". O primeiro envio manda só o arquivo. (2) O caso 04 confere a chamada ao `http.post` (corpo `FormData`, `{ headers: { 'Content-Type': undefined }, timeout: 60_000 }`): no jsdom o `FormData` não é o do navegador; o `boundary` real fica para o fluxo V1 no navegador. (3) `/vendas` virou rota-mãe (`redirect` para a filha `vendas-historico`, `SALES_HISTORY_ROUTE_NAME`), com a filha `novo`; o nome `vendas` continua o do menu e do breadcrumb. (4) O aviso de "envio perdido" chega pelo estado da navegação do router (`router.options.history.state.salesNotice`). (5) "Limpar" esvazia o envio e reaplica a sugestão do período; "Cancelar" esvazia tudo e volta. (6) Sem o seletor de modo (entra com a Sales 13). (7) Diferenças de aparência a aprovar nas capturas: rótulos em caixa alta do `BaseField` (também em "Duração"), "Limpar" `ghost`, ícone triangular no aviso. (8) Fora da lista: `fixtures.ts` (`importResult`, `OVERLAP`), `composables/usePostingDraftGuard.test.ts`, chave `salesKeys.periodCheck` e constantes do envio. (9) axe sem violações nas stories Vazio, Lido, ComAviso e Erro; capturas em 1440 e 390 px sem rolagem horizontal. (10) Revisão `code-review`: aprovado com ressalvas.
>
> **Revisão 2 (2026-11-20):** ao trocar um arquivo já lido, o cartão fica e mostra "Lendo o arquivo..." ao lado do "Trocar arquivo", desabilitado até a resposta.
>
> **Revisão 3 (2026-11-21) — campo de duração (relatório "Correções para Vendas", item 2):** "Duração" vira um `BaseInput` somente leitura dentro de um `BaseField`, no formato do campo "Período" (`PeriodForm.vue`). O caso 14 confere o valor, o `readonly` e o rótulo.
>
> **Revisão 4 (2026-11-22) — aviso de sobreposição (pedido do usuário):** o aviso mostra só os dias já lançados; a frase "Lançar de novo baixaria esses dias duas vezes. O sistema só avisa: você decide." saiu (`OverlapNotice.vue`). Continua só aviso (decisão 24).

## 1. Objetivo

Primeira etapa do lançamento por arquivo (`/vendas/novo`, "Etapa 1 de 4"): (1) **enviar** o relatório do caixa (CSV ou Excel) e mostrar o que foi lido; (2) **confirmar as colunas** detectadas (código, nome, quantidade, valor, total) e refazer a leitura se o admin ajustar; (3) informar o **período**, com sugestão a partir do último lançamento, duração e **aviso de sobreposição**; (4) guardar tudo no **estado do lançamento** (`store.ts`, memória da página) e seguir para o pareamento.

## 2. Escopo

**Dentro:** a `NewPostingView` (só o modo "Importar relatório do caixa"), o estado do lançamento, o envio multipart, o seletor de período, o "stepper" e os avisos.

**Fora:** a aba "Registrar manualmente" (Sales 13, que altera esta view para o controle de modo); pareamento (Sales 12); conferência (Sales 14).

## 3. Inventário do Figma

Frame `644:2`, estado "arquivo já lido".

| Elemento | Texto exato |
|----------|-------------|
| Topo | Link "Voltar para Vendas"; título "Novo Lançamento"; "Envie o relatório de vendas por produto do caixa (CSV ou Excel) ou registre as quantidades manualmente. Você confere o efeito no estoque antes de confirmar." |
| Etapas | "Envio", "Pareamento", "Conferência", "Confirmação" e "Etapa 1 de 4" |
| Modo | "Importar relatório do caixa" (ativo) · "Registrar manualmente" |
| Arquivo | "Arquivo do relatório"; "Relatório de vendas por produto gerado pelo caixa. PDF não é aceito."; cartão: nome ("curva_abc_de_vendas_17_11_2026.csv"), "14 KB · CSV · 169 produtos lidos", botão "Trocar arquivo"; dica "Até 5 MB e 5.000 linhas, em CSV ou Excel (.xlsx)." |
| Colunas | "Colunas do relatório"; "Diga qual coluna é o código, o nome e a quantidade do produto. O sistema guarda essa escolha para os próximos envios."; aviso "Colunas reconhecidas pelo cabeçalho do arquivo. Confira e ajuste se precisar."; campos "Código do produto" (`codigo`), "Nome do produto" (`nome`), "Quantidade vendida" (`quantidade`), "Valor unitário (opcional)" (`valor`), "Total vendido (opcional)" (`total`); dica "Sem o total, a cobertura é mostrada só por unidades." |
| Período | "Período das vendas"; "O arquivo não traz as datas. Informe o período que o relatório cobre."; campo "Período" ("08/11/2026 – 17/11/2026"); "Sugerido a partir do último lançamento: de 10/11 até ontem."; "Duração" ("10 dias") |
| Aviso | "Já existem vendas lançadas em parte desse período"; "08/11 e 09/11 já estão no lançamento VD-2026-007 (03/11 a 09/11/2026). Lançar de novo baixaria esses dias duas vezes. O sistema só avisa: você decide." (a segunda frase saiu na revisão 4) |
| Rodapé | "Cancelar" · "Limpar" · "169 produtos lidos" · primário "Continuar para o pareamento" |

**Divergências registradas (a aprovar):** (a) estado vazio do envio não desenhado: área de soltar com "Arraste o arquivo aqui ou escolha no computador" e o botão "Escolher arquivo"; (b) estado "colunas já salvas" não desenhado: resumo "Usando as colunas salvas: código = codigo, nome = nome, quantidade = quantidade." e botão "Ajustar"; (c) a decisão 9 pede aviso de que recarregar perde o envio: "Os dados do envio ficam só nesta página. Se você recarregar, envie o arquivo de novo." abaixo do rodapé; (d) "Registrar manualmente" só aparece depois da Sales 13.

## 4. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/sales/store.ts` | criar | Estado do lançamento (§8) |
| `frontend/src/features/sales/route.ts` | alterar | Rota filha `vendas-novo` (§5) |
| `frontend/src/features/sales/service.ts` | alterar | `importFile`, `checkPeriod` (§8) |
| `frontend/src/features/sales/types.ts`, `constants.ts` | alterar | Tipos da leitura e do período; limites, textos de erro, tamanho |
| `frontend/src/features/sales/utils.ts` | alterar | Sugestão de período, duração, dias sobrepostos, tamanho (§9) |
| `frontend/src/features/sales/schemas/import.schema.ts`, `period.schema.ts` | criar | Zod de `ImportOut` e `PeriodCheckOut`; regras do período |
| `frontend/src/features/sales/composables/useImportFile.ts`, `usePeriodCheck.ts`, `usePostingDraftGuard.ts` | criar | Envio e reenvio com mapeamento; validação e sobreposição; volta ao envio se o estado se perdeu |
| `frontend/src/features/sales/components/PostingStepper.vue`, `FileDropzone.vue`, `ColumnsForm.vue`, `PeriodForm.vue`, `OverlapNotice.vue`, `SkippedRowsDialog.vue` | criar | Etapas; área de soltar e cartão; colunas; período; aviso de sobreposição; linhas ignoradas |
| `frontend/src/features/sales/views/NewPostingView.vue` | criar | A tela |
| `frontend/src/features/sales/views/NewPostingView.stories.ts`, `NewPostingView.test.ts` | criar | Stories (caso 18); casos 14 a 17 |
| `frontend/src/features/sales/store.test.ts` | criar | Casos 01 a 03 |
| `frontend/src/features/sales/service.test.ts`, `utils.test.ts` | alterar | Casos 04 e 05; 06 a 09 |
| `frontend/src/features/sales/schemas/period.schema.test.ts` | criar | Caso 10 |
| `frontend/src/features/sales/components/FileDropzone.test.ts`, `ColumnsForm.test.ts` | criar | Casos 11 e 12; 13 |

Fatos conferidos (teste descartável com `axios` 1.20.0): o cliente fixa `Content-Type: application/json` (`shared/api/client.ts`); sem ajuste, o `FormData` seguiu **como JSON**; com `headers: { 'Content-Type': undefined }` o `axios` montou o `multipart/form-data` com `boundary`; `false` omitiu o cabeçalho (sem `boundary`, quebra o servidor); `'multipart/form-data'` explícito também gerou o `boundary`. **Decisão: `{ 'Content-Type': undefined }`**; o teste foi no adaptador de Node, o do navegador (XHR) **fica para a verificação no navegador** (skill `verify`, fluxo V1). O `timeout: 15_000` do cliente é curto para 5 MB: o envio passa `timeout: 60_000`. `BaseDateRangePicker` existe (com `max`; é o do filtro de Movimentações). Não existe componente de etapas em `shared/components`: nasce **local** (`PostingStepper.vue`); se outra feature precisar, vira spec `UI`. A rota do pareamento só existe depois da Sales 12: "Continuar" navega por nome e, sem a rota (`router.hasRoute`), permanece na tela.

## 5. Rota e navegação

`{ path: 'novo', name: NEW_POSTING_ROUTE_NAME, component: () => import('./views/NewPostingView.vue'), meta: { title: 'Novo Lançamento' } }` como filha de `vendas` (Sales 10 §5). Breadcrumb "Início › Vendas › Novo Lançamento". "Voltar para Vendas" e "Cancelar" levam a `SALES_ROUTE_NAME`; **"Cancelar"** e **"Limpar"** esvaziam o estado.

## 6. Contrato consumido

| Chamada | Uso |
|---------|-----|
| `POST /sales/imports` (multipart: `file` e campos de coluna) | Ler o arquivo e refazer a leitura ao ajustar colunas |
| `GET /sales/periods/check?period_start=&period_end=` (Sales 04, revisão 2) | Validar o período e listar sobreposições |
| `GET /sales/status` (Sales 09) | Sugestão de período (`posted_until`) |

| Código | Mensagem na tela |
|--------|------------------|
| `IMPORT_FILE_UNSUPPORTED` | "Use um arquivo CSV ou Excel (.xlsx) do relatório de vendas do caixa." (sob a área de soltar) |
| `IMPORT_FILE_TOO_LARGE` | "O arquivo passa de 5 MB. Gere o relatório de um período menor." |
| `IMPORT_TOO_MANY_ROWS` | "O arquivo tem mais de 5.000 linhas. Gere o relatório de um período menor." |
| `IMPORT_COLUMNS_NOT_FOUND` | A mensagem do servidor ("Não encontramos as colunas de código e quantidade. Gere o relatório agrupado por Produto/Serviço.") e os cabeçalhos lidos (`details`); com `field` de coluna, o erro vai no campo |
| `IMPORT_DUPLICATED_CODES` | A mensagem do servidor e os códigos repetidos (`details`) |
| `IMPORT_EMPTY` | "O arquivo não tem nenhuma venda para lançar." |
| `FILE_ALREADY_POSTED` (409) | A mensagem do servidor ("Este arquivo já foi lançado em 15/11/2026 (VD-2026-004).") e o link "Abrir lançamento" (`POSTING_ROUTE_NAME`, só se a rota existir) |
| `PERIOD_INVALID` / `PERIOD_TOO_LONG` (422) | A mensagem do servidor, no campo "Período" |
| Rede / 5xx / tempo esgotado | "Não foi possível ler o arquivo. Tente de novo." |

Antes de enviar, a tela confere a **extensão** (`.csv`, `.xlsx`) e o **tamanho** (5 MB) com as mesmas mensagens; o servidor continua a autoridade.

## 7. Schemas e tipos

`import.schema.ts` valida `ImportOut` (Sales 02 §5: `file`, `columns`, `rows`, `skipped`, `total_units`, `total_revenue`, `reversed_postings`) e `PeriodCheckOut` (`overlaps`). `period.schema.ts`: `periodSchema` com as regras do backend (início ≤ fim; início e fim ≤ amanhã; ≤ 92 dias contando os dois dias) e as mesmas mensagens ("O fim do período deve ser depois do início.", "O fim do período não pode passar de amanhã.", "O início do período não pode passar de amanhã.", "O período pode ter no máximo 92 dias."). Tipos: `ImportedFile`, `ImportColumns`, `ImportedRow`, `SkippedRow`, `PostingPeriod = { start: string; end: string }`.

## 8. Dados

**Estado (`store.ts`, Pinia, só memória):** `source` (`'file'`), `file` (`ImportedFile`), `columns`, `rows`, `skipped`, `totals`, `reversedPostings`, `period` e o **objeto `File`** (`shallowRef`, fora da reatividade, para reenviar com outro mapeamento). Ações: `setImport(result, file)`, `setPeriod(period)`, `reset()`. **Nunca vai para `localStorage` nem `sessionStorage`** (ADR-002). As telas seguintes (Sales 12 e 14) leem o mesmo estado e acrescentam o que é delas.

**`service.ts`:** `importFile(file, mapping?)` monta um `FormData` com `file` e, por chave de `mapping` com valor, o campo (`code_column`, `name_column`, `quantity_column`, `price_column`, `total_column`) e faz `http.post('/sales/imports', body, { headers: { 'Content-Type': undefined }, timeout: 60_000 })` (o cabeçalho padrão é JSON: sem isso o corpo não seria multipart, testado), validando com o envelope de `ImportOut`. `checkPeriod(period)` chama `GET /sales/periods/check`.

## 9. Componentes

1. **`utils.ts`:** `suggestPeriod(postedUntil, today)`: início = `min(postedUntil + 1 dia, ontem)`, fim = `ontem` (datas locais do navegador, decisão 22); sem `posted_until`, **sem sugestão**. `periodDays` ("10 dias", "1 dia"). `overlapDays(period, overlap)`: um dia "08/11", dois "08/11 e 09/11", mais "de 08/11 a 12/11". `formatFileSize` ("14 KB", "1,2 MB").
2. **`FileDropzone.vue`:** sem arquivo: área de soltar e "Escolher arquivo" (`accept=".csv,.xlsx"`); lendo: `BaseSpinner` e "Lendo o arquivo..."; com arquivo: cartão com nome, `"{tamanho} · {CSV|Excel} · {N} produtos lidos"`, "Trocar arquivo" e a dica de limites. Erros do §6 sob a área.
3. **`ColumnsForm.vue`:** cinco `BaseSelect` com os `headers`; os opcionais têm "Nenhuma" no topo. Trocar um valor reenvia o arquivo com o mapeamento completo (`useImportFile.resend`); campos desabilitados enquanto reenvia. `source` "detected" ou "form" mostra o aviso "Colunas reconhecidas..."; "profile" mostra o resumo e "Ajustar" (§3, b).
4. **`PeriodForm.vue`:** `BaseDateRangePicker` com `max` = amanhã; frase de sugestão (a sugestão já preenche); "Duração" calculada; erros do `periodSchema` e do servidor no campo. Cada mudança válida chama `usePeriodCheck` (debounce 300 ms).
5. **`OverlapNotice.vue`:** `BaseAlert` âmbar com o título e o texto do §3 (uma linha por lançamento, no máximo 3, depois "e mais N lançamentos"); só avisa.
6. **`PostingStepper.vue`:** etapas com a atual destacada e "Etapa N de M"; `steps` por prop (4 no arquivo, 3 no manual).
7. **`SkippedRowsDialog.vue`** (a aprovar): aviso "{N} linhas ignoradas" com "Ver linhas"; o diálogo lista linha, código, nome e o motivo ("Quantidade inválida", "Sem código", "Sem nome"); botão "Fechar".
8. **`NewPostingView.vue`:** cabeçalho, `PostingStepper`, `FileDropzone`, `ColumnsForm`, `PeriodForm`, `OverlapNotice`, aviso de `reversed_postings` ("Este arquivo já foi lançado em 15/11 e estornado em 16/11." em `BaseAlert` informativo, com o código) e rodapé: "Cancelar", "Limpar", "{N} produtos lidos" e **"Continuar para o pareamento"** (habilitado com arquivo lido, colunas válidas e período válido). Aviso de recarga do §3 (c).
9. **`usePostingDraftGuard`:** nas telas seguintes, sem `file` redireciona para `NEW_POSTING_ROUTE_NAME` com "Os dados do envio se perderam ao recarregar a página. Envie o arquivo de novo."

## 10. Ações e erros

Escolher ou soltar o arquivo envia na hora; "Trocar arquivo" e "Limpar" esvaziam o estado antes de novo envio; reenvio por mudança de coluna mantém o período escolhido. Todo erro do §6 aparece sem perder o que estava na tela (o arquivo anterior só é trocado quando o novo é lido sem erro).

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | `Content-Type: undefined` no envio, `timeout` de 60 s (sem isso o `axios` manda JSON; 15 s não cobre 5 MB) |
| D2 | O `File` fica na memória do estado, nunca em armazenamento do navegador (ADR-002, decisão 9); reenviar permite trocar as colunas |
| D3 | O período é validado e checado pelo backend (`/periods/check`): o aviso de sobreposição vem do servidor (decisão 24) |
| D4 | A sugestão de período usa datas locais do navegador (decisão 22) |
| D5 | Stepper local (vira `UI` se outra feature precisar) |
| D6 | A aba manual entra pela Sales 13 |
| D7 | Linhas ignoradas listadas em diálogo (o servidor as devolve, Sales 02 D3) |

## 12. Ajustes em outras specs e regras

**Sales 04, revisão 2** (feita): `GET /periods/check`. **Sales 02:** `ImportOut` consumido como está. `rules/frontend-architecture.md`: nenhuma (`features/sales/store.ts` segue o padrão de store por feature). Nenhum teste existente quebra.

## 13. Critérios de aceite

- [ ] Enviar o CSV e o `.xlsx` da amostra mostra "169 produtos lidos", as colunas detectadas e o cartão do arquivo; o `.xlsx` dá o mesmo resultado (fluxo V1 da skill `verify`).
- [ ] O corpo do envio é `multipart/form-data` com o `boundary` (teste do `service` e verificação no navegador).
- [ ] Ajustar uma coluna reenvia o arquivo e atualiza as linhas; o perfil fica salvo para o próximo envio.
- [ ] O período sugere "de 10/11 até ontem" a partir do último lançamento, mostra a duração e o aviso de sobreposição; os erros de período aparecem no campo.
- [ ] Os erros do §6 aparecem com os textos acima; arquivo já lançado oferece "Abrir lançamento".
- [ ] Recarregar a página perde o envio e o aviso o diz; as telas seguintes voltam ao envio.
- [ ] `vue-tsc`, lint, `npm run test` verdes; `axe` sem violações; verificação visual em 1440 e 390 px.

## 14. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `store.test.ts` | `setImport` e `reset` | Estado cheio e depois vazio; o `File` não é proxy reativo |
| 02 | `store.test.ts` | Nada em `localStorage`/`sessionStorage` depois de `setImport` | Vazios |
| 03 | `store.test.ts` | `setPeriod` | Guarda início e fim |
| 04 | `service.test.ts` | `importFile(file)` com `http` de teste | Corpo `FormData` com `file`; cabeçalho `Content-Type` indefinido; `timeout` 60 s |
| 05 | `service.test.ts` | `importFile(file, mapping)` | Os campos `code_column`... só com valor |
| 06 | `utils.test.ts` | `suggestPeriod("2026-11-09", "2026-11-18")`; sem `posted_until`; `posted_until` = ontem | 10/11 a 17/11; sem sugestão; ontem a ontem |
| 07 | `utils.test.ts` | `periodDays` | 10 dias; 1 dia |
| 08 | `utils.test.ts` | `overlapDays` de 08–17/11 com 03–09/11; com 10/11 só; com 01–20/11 | "08/11 e 09/11"; "10/11"; "de 08/11 a 17/11" |
| 09 | `utils.test.ts` | `formatFileSize(14336)`, `(1258291)` | "14 KB", "1,2 MB" |
| 10 | `schemas/period.schema.test.ts` | Início > fim; fim depois de amanhã; 93 dias; 92 dias; um dia | Mensagens do §7; 92 dias e um dia passam |
| 11 | `components/FileDropzone.test.ts` | Escolher `.pdf`; arquivo de 6 MB | Erro do §6 sem chamar o servidor |
| 12 | `components/FileDropzone.test.ts` | Arquivo lido | Cartão "14 KB · CSV · 169 produtos lidos" e "Trocar arquivo" |
| 13 | `components/ColumnsForm.test.ts` | Trocar "Quantidade vendida" | `importFile` chamado com o mapeamento completo; campos desabilitados enquanto reenvia; `source` "profile" mostra o resumo |
| 14 | `views/NewPostingView.test.ts` | Fluxo feliz: arquivo, período, "Continuar" | Estado preenchido; navega a `PAIRING_ROUTE_NAME` quando existe; sem a rota, fica |
| 15 | `views/NewPostingView.test.ts` | `IMPORT_COLUMNS_NOT_FOUND`, `IMPORT_DUPLICATED_CODES`, `FILE_ALREADY_POSTED` | Mensagens e listas do §6; o botão continua desabilitado; "Abrir lançamento" só com a rota |
| 16 | `views/NewPostingView.test.ts` | Período sobreposto; arquivo estornado | `OverlapNotice` com "08/11 e 09/11 já estão no lançamento VD-2026-007 (03/11 a 09/11/2026)..."; o aviso do estorno |
| 17 | `views/NewPostingView.test.ts` | "Limpar" e "Cancelar" | Estado vazio; "Cancelar" volta a `/vendas` |
| 18 | `views/NewPostingView.stories.ts` | Stories "Vazio", "Lido", "Com aviso", "Erro" | `axe` sem violações |
