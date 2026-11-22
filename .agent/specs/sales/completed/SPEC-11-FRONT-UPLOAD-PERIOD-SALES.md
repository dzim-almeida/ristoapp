# Sales 11 — Novo lançamento: envio do arquivo e período (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-20) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Sales 02, Sales 04, Sales 10 |
| Bloqueia     | Sales 12 |
| Referência   | [Acordo](../../../docs/sales/ACORDO.md) decisões 9, 18 a 23 e 36; [ADR-002](../../../docs/sales/adr/ADR-002-IMPORTACAO-DE-ARQUIVO-NO-SERVIDOR.md); Figma "Novo Lançamento - Envio (Light)" (`644:2`), fileKey `uQ1EIUdvEy6pG1Uu570cXb`; [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3.9; skill `design` |

> **Revisão 1 (2026-11-20) — implementação:** (1) **Contrato real:** campo de coluna enviado vazio desliga a coluna opcional no backend (`choose_columns`); o reenvio manda as cinco chaves (`''` = "Nenhuma") e o caso 05 confere isso, no lugar de "só com valor". O primeiro envio manda só o arquivo. (2) O caso 04 confere a chamada ao `http.post` (corpo `FormData`, `{ headers: { 'Content-Type': undefined }, timeout: 60_000 }`): no jsdom o `FormData` não é o do navegador e o cabeçalho final do adaptador simulado não diz nada; o `boundary` real fica para o fluxo V1 no navegador. (3) `/vendas` virou rota-mãe (`redirect` para a filha `vendas-historico`, `SALES_HISTORY_ROUTE_NAME`), com a filha `novo`; o nome `vendas` continua o do menu e do breadcrumb. (4) O aviso de "envio perdido" chega pelo estado da navegação do router (`router.options.history.state.salesNotice`), não pelo `window.history`, para funcionar com qualquer histórico. (5) "Limpar" esvazia o envio e reaplica a sugestão do período; "Cancelar" esvazia tudo e volta (achado da revisão). (6) Sem o seletor de modo (entra com a Sales 13). (7) Diferenças de aparência pelo padrão do sistema, a aprovar nas capturas: rótulos em caixa alta do `BaseField` (também em "Duração"), "Limpar" como botão `ghost`, ícone triangular no aviso. (8) Fora da lista: `fixtures.ts` (`importResult`, `OVERLAP`), `composables/usePostingDraftGuard.test.ts`, chave `salesKeys.periodCheck` e as constantes do envio. (9) axe sem violações nas stories Vazio, Lido, ComAviso e Erro; capturas em 1440 e 390 px sem rolagem horizontal. Os testes da view foram escritos depois da view; os demais, vistos falhando por asserção. (10) Revisão `code-review`: aprovado com ressalvas.

> **Revisão 2 (2026-11-20) — sugestões da revisão aplicadas:** ao trocar um arquivo já lido, o cartão do arquivo fica e mostra "Lendo o arquivo..." ao lado do "Trocar arquivo", desabilitado até a resposta.


> **Revisão 3 (2026-11-21) — campo de duração (relatório "Correções para Vendas", item 2):** "Duração" deixa de ser um selo e vira um `BaseInput` somente leitura dentro de um `BaseField`, no mesmo formato do campo "Período" (`PeriodForm.vue`). O teste do caso 14 confere o valor, o `readonly` e o rótulo.

> **Revisão 4 (2026-11-22) — aviso de sobreposição (pedido do usuário):** o aviso "Já existem vendas lançadas em parte desse período" mostra só os dias já lançados; a frase "Lançar de novo baixaria esses dias duas vezes. O sistema só avisa: você decide." saiu (`OverlapNotice.vue`). Continua só aviso, sem bloquear (decisão 24).

---

## 1. Objetivo

A primeira etapa do lançamento por arquivo (`/vendas/novo`, "Etapa 1 de 4"):

1. **enviar** o relatório do caixa (CSV ou Excel) e mostrar o que foi lido;
2. **confirmar as colunas** detectadas (código, nome, quantidade, valor, total) e refazer a leitura se o admin ajustar;
3. informar o **período** das vendas, com a sugestão a partir do último lançamento, a duração e o **aviso de sobreposição**;
4. guardar tudo no **estado do lançamento** (`store.ts`), na memória da página, e seguir para o pareamento.

## 2. Escopo

**Dentro do escopo**
- A view `NewPostingView` (só o modo "Importar relatório do caixa"), o estado do lançamento, o envio multipart, o seletor de período, o "stepper" e os avisos.

**Fora do escopo**
- A aba "Registrar manualmente" e o painel dela: Sales 13 (que altera esta view para acrescentar o controle de modo).
- Pareamento (Sales 12), conferência (Sales 14).

## 3. Inventário do Figma

Frame `644:2` (lido em 2026-11-18), no estado "arquivo já lido".

| Elemento | Texto exato |
|----------|-------------|
| Topo | Link "Voltar para Vendas"; título "Novo Lançamento"; "Envie o relatório de vendas por produto do caixa (CSV ou Excel) ou registre as quantidades manualmente. Você confere o efeito no estoque antes de confirmar." |
| Etapas | "Envio", "Pareamento", "Conferência", "Confirmação" e "Etapa 1 de 4" |
| Modo | "Importar relatório do caixa" (ativo) · "Registrar manualmente" |
| Arquivo | Título "Arquivo do relatório"; "Relatório de vendas por produto gerado pelo caixa. PDF não é aceito."; cartão do arquivo: nome ("curva_abc_de_vendas_17_11_2026.csv"), "14 KB · CSV · 169 produtos lidos", botão "Trocar arquivo"; dica "Até 5 MB e 5.000 linhas, em CSV ou Excel (.xlsx)." |
| Colunas | Título "Colunas do relatório"; "Diga qual coluna é o código, o nome e a quantidade do produto. O sistema guarda essa escolha para os próximos envios."; aviso "Colunas reconhecidas pelo cabeçalho do arquivo. Confira e ajuste se precisar."; campos "Código do produto" (`codigo`), "Nome do produto" (`nome`), "Quantidade vendida" (`quantidade`), "Valor unitário (opcional)" (`valor`), "Total vendido (opcional)" (`total`); dica "Sem o total, a cobertura é mostrada só por unidades." |
| Período | Título "Período das vendas"; "O arquivo não traz as datas. Informe o período que o relatório cobre."; campo "Período" ("08/11/2026 – 17/11/2026"); "Sugerido a partir do último lançamento: de 10/11 até ontem."; "Duração" ("10 dias") |
| Aviso | Título "Já existem vendas lançadas em parte desse período"; "08/11 e 09/11 já estão no lançamento VD-2026-007 (03/11 a 09/11/2026). Lançar de novo baixaria esses dias duas vezes. O sistema só avisa: você decide." |
| Rodapé | "Cancelar" · "Limpar" · "169 produtos lidos" · primário "Continuar para o pareamento" |

**Sobra e divergências registradas (a aprovar):** (a) o estado vazio do envio (antes de escolher o arquivo) não está desenhado: esta spec propõe uma área de soltar com "Arraste o arquivo aqui ou escolha no computador" e o botão "Escolher arquivo"; (b) o estado "colunas já salvas" também não: propõe o resumo "Usando as colunas salvas: código = codigo, nome = nome, quantidade = quantidade." e o botão "Ajustar" (abre os campos); (c) a decisão 9 pede que a tela **avise** que recarregar perde o envio: texto proposto "Os dados do envio ficam só nesta página. Se você recarregar, envie o arquivo de novo." abaixo do rodapé; (d) o botão "Registrar manualmente" só aparece depois da Sales 13.

## 4. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/sales/store.ts` | criar | Estado do lançamento em curso (§8) |
| `frontend/src/features/sales/route.ts` | alterar | Rota filha `vendas-novo` (§5) |
| `frontend/src/features/sales/service.ts` | alterar | `importFile`, `checkPeriod` (§8) |
| `frontend/src/features/sales/types.ts` | alterar | Tipos da leitura e do período |
| `frontend/src/features/sales/constants.ts` | alterar | Limites, textos de erro, tamanho do arquivo |
| `frontend/src/features/sales/utils.ts` | alterar | Sugestão de período, duração, dias sobrepostos, tamanho (§9) |
| `frontend/src/features/sales/schemas/import.schema.ts` | criar | Zod de `ImportOut` e de `PeriodCheckOut` |
| `frontend/src/features/sales/schemas/period.schema.ts` | criar | Regras do período no formulário |
| `frontend/src/features/sales/composables/useImportFile.ts` | criar | Envio e reenvio com mapeamento |
| `frontend/src/features/sales/composables/usePeriodCheck.ts` | criar | Validação e sobreposição |
| `frontend/src/features/sales/composables/usePostingDraftGuard.ts` | criar | Volta ao envio se o estado se perdeu |
| `frontend/src/features/sales/components/PostingStepper.vue` | criar | Etapas e "Etapa N de M" |
| `frontend/src/features/sales/components/FileDropzone.vue` | criar | Área de soltar e cartão do arquivo |
| `frontend/src/features/sales/components/ColumnsForm.vue` | criar | Colunas do relatório |
| `frontend/src/features/sales/components/PeriodForm.vue` | criar | Período, duração e sugestão |
| `frontend/src/features/sales/components/OverlapNotice.vue` | criar | Aviso de sobreposição |
| `frontend/src/features/sales/components/SkippedRowsDialog.vue` | criar | Linhas ignoradas |
| `frontend/src/features/sales/views/NewPostingView.vue` | criar | A tela |
| `frontend/src/features/sales/views/NewPostingView.stories.ts` | criar | Stories (caso 18) |
| `frontend/src/features/sales/views/NewPostingView.test.ts` | criar | Casos 14 a 17 |
| `frontend/src/features/sales/store.test.ts` | criar | Casos 01 a 03 |
| `frontend/src/features/sales/service.test.ts` | alterar | Casos 04 e 05 |
| `frontend/src/features/sales/utils.test.ts` | alterar | Casos 06 a 09 |
| `frontend/src/features/sales/schemas/period.schema.test.ts` | criar | Caso 10 |
| `frontend/src/features/sales/components/FileDropzone.test.ts` | criar | Casos 11 e 12 |
| `frontend/src/features/sales/components/ColumnsForm.test.ts` | criar | Caso 13 |

Conferido no código e em teste descartável (2026-11-18):
- **`axios` com `FormData` (acordo §6.3, decisão 36):** o cliente fixa `Content-Type: application/json` (`shared/api/client.ts:20`). Teste descartável no scratchpad com `axios` 1.20.0 (o da `package.json`) e uma instância com o mesmo cabeçalho: sem ajuste, o corpo seguiu **como JSON** (34 bytes, `application/json`); com `headers: { 'Content-Type': undefined }` o `axios` montou o `multipart/form-data` com o `boundary` (315 bytes); `false` omitiu o cabeçalho (sem `boundary`, quebra o servidor); `'multipart/form-data'` explícito também gerou o `boundary`. **Decisão: `{ 'Content-Type': undefined }` na chamada.** O teste foi no adaptador de Node; o do navegador (XHR) deve se comportar igual e **fica para a verificação no navegador** (skill `verify`, fluxo V1).
- O limite de 15 s do cliente (`timeout: 15_000`, `client.ts:19`) é curto para 5 MB: a chamada do envio passa `timeout: 60_000`.
- `BaseDateRangePicker` existe (`shared/components`), com `max`; é o do filtro de Movimentações (`MovementsFilters.vue`).
- Não existe componente de etapas (`Stepper`) em `shared/components`: ele nasce **local** (`PostingStepper.vue`), por servir a cinco telas só desta feature; se outra feature precisar, vira spec `UI`.
- A rota do pareamento só existe depois da Sales 12: o botão "Continuar" navega por nome e, se a rota não existir (`router.hasRoute`), permanece na tela (a regra vale só até a Sales 12).

## 5. Rota e navegação

`{ path: 'novo', name: NEW_POSTING_ROUTE_NAME, component: () => import('./views/NewPostingView.vue'), meta: { title: 'Novo Lançamento' } }` como filha de `vendas` (a mãe ganha `children`; Sales 10 §5). O breadcrumb é "Início › Vendas › Novo Lançamento". "Voltar para Vendas" e "Cancelar" levam a `SALES_ROUTE_NAME`; **"Cancelar"** e **"Limpar"** esvaziam o estado.

## 6. Contrato consumido

| Chamada | Uso |
|---------|-----|
| `POST /sales/imports` (multipart: `file` e os campos de coluna) | Ler o arquivo e refazer a leitura ao ajustar colunas |
| `GET /sales/periods/check?period_start=&period_end=` (Sales 04, revisão 2) | Validar o período e listar as sobreposições |
| `GET /sales/status` (Sales 09) | Sugestão de período (`posted_until`) |

| Código | Mensagem na tela |
|--------|------------------|
| `IMPORT_FILE_UNSUPPORTED` | "Use um arquivo CSV ou Excel (.xlsx) do relatório de vendas do caixa." (sob a área de soltar) |
| `IMPORT_FILE_TOO_LARGE` | "O arquivo passa de 5 MB. Gere o relatório de um período menor." |
| `IMPORT_TOO_MANY_ROWS` | "O arquivo tem mais de 5.000 linhas. Gere o relatório de um período menor." |
| `IMPORT_COLUMNS_NOT_FOUND` | A mensagem do servidor ("Não encontramos as colunas de código e quantidade. Gere o relatório agrupado por Produto/Serviço.") e a lista dos cabeçalhos lidos (`details`); com `field` de coluna, o erro vai no campo da coluna |
| `IMPORT_DUPLICATED_CODES` | A mensagem do servidor e os códigos repetidos (`details`) |
| `IMPORT_EMPTY` | "O arquivo não tem nenhuma venda para lançar." |
| `FILE_ALREADY_POSTED` (409) | A mensagem do servidor ("Este arquivo já foi lançado em 15/11/2026 (VD-2026-004).") e o link "Abrir lançamento" (`POSTING_ROUTE_NAME`, só se a rota existir) |
| `PERIOD_INVALID` / `PERIOD_TOO_LONG` (422) | A mensagem do servidor, no campo "Período" |
| Rede / 5xx / tempo esgotado | "Não foi possível ler o arquivo. Tente de novo." |

Antes de enviar, a tela confere a **extensão** (`.csv`, `.xlsx`) e o **tamanho** (5 MB) com as mesmas mensagens; o servidor continua a autoridade.

## 7. Schemas e tipos

`import.schema.ts` valida `ImportOut` (Sales 02 §5): `file`, `columns`, `rows`, `skipped`, `total_units`, `total_revenue`, `reversed_postings`; e `PeriodCheckOut` (`overlaps`). `period.schema.ts`: `periodSchema` com as regras do backend (início ≤ fim; início e fim ≤ amanhã; ≤ 92 dias contando os dois dias) e as mesmas mensagens ("O fim do período deve ser depois do início.", "O fim do período não pode passar de amanhã.", "O início do período não pode passar de amanhã.", "O período pode ter no máximo 92 dias."). Tipos: `ImportedFile`, `ImportColumns`, `ImportedRow`, `SkippedRow`, `PostingPeriod = { start: string; end: string }`.

## 8. Dados

**Estado do lançamento (`store.ts`, Pinia, só memória):** `source` (`'file'`), `file` (`ImportedFile`), `columns`, `rows`, `skipped`, `totals`, `reversedPostings`, `period` e o **objeto `File`** (guardado fora da reatividade, `shallowRef`, para reenviar com outro mapeamento). Ações: `setImport(result, file)`, `setPeriod(period)`, `reset()`. **Nunca vai para `localStorage` nem `sessionStorage`** (ADR-002: recarregar perde o envio). As telas seguintes (Sales 12 e 14) leem o mesmo estado e acrescentam o que é delas (pareamento, linhas manuais).

**`service.ts`:**
```ts
async importFile(file: File, mapping?: ColumnMapping): Promise<ImportResult> {
  const body = new FormData()
  body.append('file', file)
  for (const [key, value] of Object.entries(mapping ?? {})) if (value) body.append(key, value)
  // The default header is JSON: without this the body would not be multipart (tested, axios 1.20.0)
  const { data } = await http.post('/sales/imports', body, { headers: { 'Content-Type': undefined }, timeout: 60_000 })
  return importEnvelope.parse(data).data
}
```
`checkPeriod(period)` chama `GET /sales/periods/check`. `ColumnMapping` usa as chaves `code_column`, `name_column`, `quantity_column`, `price_column`, `total_column`.

## 9. Componentes

1. **`utils.ts`:** `suggestPeriod(postedUntil, today)`: início = `min(postedUntil + 1 dia, ontem)` e fim = `ontem` (datas locais do navegador, decisão 22: o backend devolve só `posted_until`); sem `posted_until`, **sem sugestão** (campos vazios, sem a frase). `periodDays(start, end)` (os dois dias contados: "10 dias", "1 dia"). `overlapDays(period, overlap)`: a interseção em texto: um dia "08/11", dois "08/11 e 09/11", mais "de 08/11 a 12/11". `formatFileSize(bytes)` ("14 KB", "1,2 MB").
2. **`FileDropzone.vue`:** sem arquivo: área de soltar e o botão "Escolher arquivo" (`accept=".csv,.xlsx"`); lendo: `BaseSpinner` e "Lendo o arquivo..."; com arquivo: cartão com o nome, `"{tamanho} · {CSV|Excel} · {N} produtos lidos"`, "Trocar arquivo" e a dica de limites. Erros do §6 sob a área.
3. **`ColumnsForm.vue`:** cinco `BaseSelect` com os `headers` lidos; os opcionais têm "Nenhuma" no topo. Trocar um valor reenvia o arquivo com o mapeamento completo (`useImportFile.resend`); enquanto reenvia, os campos ficam desabilitados. `source = "detected"` ou `"form"` mostra o aviso "Colunas reconhecidas pelo cabeçalho do arquivo. Confira e ajuste se precisar."; `source = "profile"` mostra o resumo e o botão "Ajustar" (§3, b).
4. **`PeriodForm.vue`:** `BaseDateRangePicker` com `max` = amanhã; a frase de sugestão e o botão implícito (a sugestão já preenche); "Duração" calculada; erros do `periodSchema` e do servidor no campo. Cada mudança válida chama `usePeriodCheck` (debounce de 300 ms).
5. **`OverlapNotice.vue`:** `BaseAlert` âmbar com o título e o texto do §3 (uma linha por lançamento, no máximo 3, depois "e mais N lançamentos"); só avisa.
6. **`PostingStepper.vue`:** as etapas com a atual destacada e "Etapa N de M"; `steps` por prop (4 no arquivo, 3 no manual).
7. **`SkippedRowsDialog.vue`** (proposta, a aprovar): aviso "{N} linhas ignoradas" com "Ver linhas" abaixo do cartão do arquivo; o diálogo lista linha, código, nome e o motivo: "Quantidade inválida", "Sem código", "Sem nome"; botão "Fechar".
8. **`NewPostingView.vue`:** cabeçalho, `PostingStepper`, `FileDropzone`, `ColumnsForm`, `PeriodForm`, `OverlapNotice`, aviso de `reversed_postings` ("Este arquivo já foi lançado em 15/11 e estornado em 16/11." em `BaseAlert` informativo, com o código do lançamento) e o rodapé: "Cancelar", "Limpar", o contador "{N} produtos lidos" e **"Continuar para o pareamento"** (habilitado com arquivo lido, colunas válidas e período válido). Avisos de recarga do §3 (c).
9. **`usePostingDraftGuard`:** nas telas seguintes, sem estado (`file` ausente) redireciona para `NEW_POSTING_ROUTE_NAME` com o aviso "Os dados do envio se perderam ao recarregar a página. Envie o arquivo de novo."

## 10. Ações e erros

Escolher ou soltar o arquivo envia na hora; "Trocar arquivo" e "Limpar" esvaziam o estado antes de novo envio; reenvio por mudança de coluna mantém o período já escolhido. Todo erro do §6 aparece sem perder o que já estava na tela (o arquivo anterior só é trocado quando o novo é lido sem erro).

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `Content-Type: undefined` no envio, `timeout` de 60 s | Teste descartável: sem isso o `axios` manda JSON; 15 s não cobre 5 MB |
| D2 | O `File` fica na memória do estado, nunca em armazenamento do navegador | ADR-002 e decisão 9: sem rascunho; reenviar permite trocar as colunas |
| D3 | O período é validado e checado pelo backend (`/periods/check`) | A tela só mostra o aviso da sobreposição com dados do servidor (decisão 24) |
| D4 | A sugestão de período usa datas locais do navegador | Decisão 22: o backend devolve só `posted_until` |
| D5 | Stepper local | Só esta feature o usa; vira `UI` se outra precisar |
| D6 | A aba manual entra pela Sales 13 | Evita acoplar duas specs e um painel inexistente |
| D7 | Linhas ignoradas listadas em diálogo | O servidor as devolve (Sales 02 D3); o admin precisa ver o que não entrou |

## 12. Ajustes em outras specs e regras

- **Sales 04, revisão 2** (feita): `GET /periods/check`.
- **Sales 02:** nenhuma mudança; o `ImportOut` é consumido como está.
- `rules/frontend-architecture.md`: nenhuma; `features/sales/store.ts` segue o padrão de store por feature.
- **Testes existentes:** nenhum quebra.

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
