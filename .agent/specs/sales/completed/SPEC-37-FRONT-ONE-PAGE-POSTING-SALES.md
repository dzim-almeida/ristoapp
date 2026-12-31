# Sales 37 — Lançar vendas em uma página

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Sales 33](./SPEC-33-OPERATIONAL-DAY-SALES.md), [Sales 35](./SPEC-35-PARTIAL-PREVIEW-COLUMNS-SALES.md), [UI 21](../../components/completed/SPEC-21-IMPORT-FILE-UPLOAD-SLOTS-UI.md), [Sales 36](./SPEC-36-FRONT-PRODUCTS-CONSUMPTION-TABLES-SALES.md) |
| Bloqueia     | [Sales 38](./SPEC-38-FRONT-POSTING-RESULT-SALES.md), [Sales 41](./SPEC-41-FRONT-HISTORY-SALES.md) |
| Referência   | [Acordo](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) decisões **240 a 246, 248 a 251, 255, 257 a 259**. Sem frame no Figma. Referência de tela: [Tech-spec 29](../../tech-spec/completed/SPEC-29-FRONT-IMPORT-TECH-SPEC.md) e `ImportRecipesView.vue` |

> **Revisão 1 (2026-12-31), implementação.** (1) `ColumnsForm` mostra sempre os campos (o link da página é que abre), com o resumo das colunas salvas em cima; o "Ajustar" saiu. Na escolha de um arquivo recusado, coluna de valor deixada sem escolha não é enviada, para o servidor procurar de novo. (2) O arquivo recusado fica no rascunho (`RefusedUpload`), e não se perde ao sair da página. (3) O diálogo de lote virou `PairingBatchDialog`, e os textos dele dizem "fica fora do consumo esperado" no lugar de "não entra na comparação" (259). (4) `SkippedRowsDialog` virou aviso, e a ação dos avisos vai dentro do texto, para descer em 390 px (o espaço `actions` do `BaseAlert` não quebra a linha). (5) Saíram `localDay`, `countFilled`, `filledLabel`, `missingQuantity` e o que sobrou deles em `useManualLines`, sem uso. (6) "Cobertura da receita" do histórico e do detalhe virou "Faturamento com ficha ou revenda", para o critério do `grep`; os textos que ainda falam em comparação nessas duas telas são das Sales 41 e 42. (7) Depois de um `NOTHING_TO_POST`, a barra volta ao normal assim que o admin muda alguma coisa. (8) Navegador (V1 a V9) na sessão corretiva de UX; axe e larguras conferidos nas stories com Playwright. Só os testes de vendas foram rodados.
>
> **Onde ficaram os casos das telas que saíram.** `ReviewView`: conferência, cartões e clique duplo nos casos 05, 09 e 16; avisos em `PostingNotices`; caixas, sobreposição e `value_confirmed` no caso 14; erros no 15 e no 10; revenda no manual no 12; releituras depois de lançar em "reads the stock and the counts again". `PairingView`: leitura única das ligações no 05 e 09; recusa de destino, desfazer com a sugestão, "Aceitar todas", falha da leitura e os lotes em "the products (moved from the pairing screen)" e em `PairingBatchDialog`; marcar como revenda em `TargetPicker` e `usePairing`. `FileDropzone`: PDF no caso 08, o resto em `ImportFileUpload` e `utils`. Deixaram de existir: voltar ao envio depois de recarregar (`usePostingDraftGuard`), a barra de etapas, o "Voltar" entre telas e o botão "Limpar".
>
> **Revisão 2 (2026-12-31), sessão de UX no navegador.** (1) O foco vai para "Confira" quando os produtos chegam (antes parava no envio), para o erro do arquivo recusado e para a conferência depois de "Ler o relatório". (2) Arquivo recusado por colunas: a barra diz "Diga quais são as colunas do relatório.", e o campo sem escolha mostra "Escolha a coluna". (3) A dica do período só aparece quando vale para o período do campo. (4) Registro manual: sem cartões nem o aviso de faturamento antes do primeiro item; títulos "1. Período das vendas" e "2. Informe o que foi vendido"; subtítulo e apoio próprios; o campo do faturamento perdeu o título repetido. (5) Aba de consumo sem nenhum produto pronto: "Ligue os produtos para ver o consumo esperado.", sem tabela vazia. (6) "Ver colunas usadas" alinhado ao texto; "De 10/12 a 13/12 já estão..." com maiúscula. (7) Rotina medida com cliques reais: "Escolher arquivo" e "Lançar vendas".
>
> **Revisão 3 (2026-12-31), decisão do usuário.** Sem produto a ligar e com ignorados, a barra diz "nada a ligar · 72 ignorados" (1: "1 ignorado"), e o cartão "Produtos a ligar", "Nada a ligar". "Tudo ligado" fica só para quando nenhum foi ignorado. Muda a §8.5 e a linha "Pronto" da §8.7.

---

## 1. Objetivo

Enviar o relatório, conferir e lançar sem sair da página. Com os produtos já ligados: enviar, comparar o total com o caixa, lançar.

## 2. Escopo

**Dentro do escopo:** a página nas fases de envio e conferência, por arquivo e manual; escolha de colunas em arquivo recusado; período sugerido; barra fixa; rascunho que não se perde ao trocar de modo; saída das telas antigas.

**Fora do escopo:** resultado na página (Sales 38; até lá, lançar abre o detalhe, como hoje); histórico; regras de sugestão.

## 3. Inventário do Figma

Não há frame. Da tela de fichas vêm: cabeçalho com voltar, cartão do arquivo, avisos com ação ao lado, quatro cartões, tabela com abas, barra presa ao pé.

| Fichas | Vendas |
|--------|--------|
| Guia "1. Baixe o modelo" | Não existe: o relatório vem do caixa |
| Corrigir no Excel e reenviar | Ligar o produto na própria tabela |
| Marcar o que entra | Não existe: entra tudo; o que não interessa fica em "Ignorar" |
| Diálogo antes de gravar | Não existe (246) |
| Filtro e abas por tipo de ficha | Abas "Produtos vendidos" e "Consumo esperado" |

## 4. Estrutura de arquivos

Em `frontend/src/features/sales/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `views/NewPostingView.vue` + teste e stories | reescrever | Monta a página |
| `composables/useNewPosting.ts` + teste | criar | Fase, conferência, barra, lançar (§7) |
| `composables/usePeriodSuggestion.ts` | criar | §7.3 |
| `components/PostingUploadCard.vue` | criar | Arquivo, período e colunas |
| `components/PostingNotices.vue` + teste | criar (`git mv` de `ReviewNotices`) | Avisos na ordem da §8.4 |
| `components/PostingSummaryCards.vue` + teste | criar (`git mv` de `ReviewSummaryCards`) | §8.5 |
| `components/ColumnsForm.vue` + teste | alterar | Funciona sem arquivo aceito (§8.3) |
| `components/ManualEntryPanel.vue`, `ManualLinesTable.vue`, `ManualRevenueField.vue`, `PeriodForm.vue`, `OverlapNotice.vue` + testes | alterar | Textos; cartões no celular |
| `store.ts` + teste | alterar | §7.1 |
| `composables/useImportFile.ts`, `usePostingPreview.ts`, `useConfirmPosting.ts`, `usePeriodCheck.ts`, `usePairing.ts` | alterar | §7 |
| `service.ts` + teste | alterar | `previewPosting(body, { partial })` |
| `schemas/period.schema.ts` + teste, `utils.ts` + teste, `constants.ts`, `README.md` | alterar | Limite em hoje; `suggestPeriod`; textos |
| `route.ts` + teste | alterar | §5 |
| `views/PairingView.*`, `views/ReviewView.*`, `components/FileDropzone.*`, `PostingStepper.vue`, `CoverageCard.vue`, `composables/usePostingDraftGuard.*` | remover | Telas e peças que a página substitui |

Conferido: `PAIRING_ROUTE_NAME` e `REVIEW_ROUTE_NAME` de Vendas só são usados em `features/sales` (a Contagem tem um `REVIEW_ROUTE_NAME` próprio, de outro valor). Quem chega de fora usa `vendas-novo` (`stock-count/components/CycleSalesPanel.vue`), que não muda.

## 5. Rota e navegação

| Endereço | Resultado |
|----------|-----------|
| `/vendas/novo` | A página. Título da aba: "Lançar vendas" |
| `/vendas/novo?modo=manual` | Modo manual |
| `/vendas/novo?de=2026-12-03&ate=2026-12-05` | Período preenchido, se for válido; inválido é ignorado. A URL fica limpa |
| `/vendas/novo/pareamento`, `/vendas/novo/conferencia` | Redirecionam para `/vendas/novo` (mesmos nomes de rota) |

## 6. Contrato consumido

`POST /imports`, `/links/*`, `/postings/preview?partial=true`, `/postings`; `GET /periods/check`, `/status`, `/closed-days`. `previewSchema` ganha `pending_products: z.number().int().default(0)`.

## 7. Dados

### 7.1. Rascunho (`store.ts`)

- `setSource` só troca o modo: **não apaga** arquivo, ligações, itens nem valor (248). `setImport` não apaga o registro manual, e `addLine` não apaga o arquivo.
- `resetSource(source)` limpa um modo e o período: usado depois de lançar. `reset()` limpa tudo: usado por "Cancelar".
- `hasContent`: há arquivo lido, item adicionado ou valor digitado, nos dois modos.
- Continua só na memória. Sair da página e voltar mantém tudo; recarregar perde, e o navegador pergunta (`beforeunload`) se `hasContent`.

### 7.2. Conferência (`useNewPosting`)

- **Fase:** `upload` (sem arquivo aceito, ou manual sem itens) → `review` → `posting`.
- Ao aceitar um arquivo sem pergunta do "Valor": `/links/resolve` e, com período válido, a conferência.
- A conferência roda de novo, com espera de 500 ms, quando muda o período, uma ligação, um item manual ou o valor. Só a última resposta vale. Enquanto calcula, os números ficam esmaecidos (`aria-busy`) e "Lançar vendas" fica desligado.
- `partial: true` só com produto a ligar. `409 PRODUCT_NOT_LINKED` (API antiga) vira o texto da aba, sem erro.
- **"São vendas diferentes"** desmarca quando a lista de lançamentos muda, e não a cada cálculo. A caixa dos produtos sem valor, quando a lista de produtos muda.
- Arquivo novo recusado: o anterior sai, como nas fichas. Ninguém lança achando que é outro.
- Os bytes do arquivo são copiados para a memória ao escolher (Tech-spec 29 §5): sem isso, salvar a planilha no Excel derruba o reenvio das colunas no Chrome.

### 7.3. Período sugerido

```ts
/** From the first day still open after the last posting to yesterday, without the marked days at both ends.
 *  null when everything is posted, or without any posting. */
export function suggestPeriod(postedUntil: string | null, marked: ReadonlySet<string>, today: string): PostingPeriod | null
```

- `today` = `operationalToday(new Date())`. `marked` vem de `GET /closed-days` entre o dia seguinte ao último lançamento e ontem (no máximo os últimos 366 dias); falhou, sugere sem os dias marcados.
- Mais de 92 dias em aberto: sugere os 92 primeiros.
- Preenche só o campo vazio, uma vez. `?de=&ate=` vence a sugestão.

### 7.4. Lançar

Mesmo corpo da última conferência, com `overlap_confirmations` e `value_confirmed` só quando marcados. Um envio por vez. Sucesso: `resetSource`, invalida `['sales']`, `['inventory']` e `['stock-count']`, e abre o detalhe (a Sales 38 troca pelo resultado). Durante o envio, sair pela navegação é impedido, como nas fichas, com "Não feche esta página." na barra.

## 8. Tela e textos

### 8.1. Cabeçalho e modo

- "Voltar para Vendas" · Título **"Lançar vendas"** · Subtítulo: "Envie o relatório do caixa, confira o faturamento e lance. O estoque não muda."
- `BaseSegmentedControl`: "Relatório do caixa" e "Registro manual". Legenda: "Como lançar as vendas". Troca sem perguntar, porque nada se perde.

### 8.2. Cartão de envio

- Título "1. Envie o relatório"; apoio "Relatório de vendas por produto, em CSV ou Excel (.xlsx). PDF não é aceito." Com arquivo: título "Relatório do caixa", apoio "Enviou o arquivo errado? Troque aqui: o que você já ligou continua salvo."
- `ImportFileUpload` com `contents` "169 produtos · R$ 9.266,92", ou "169 produtos" sem valores; lendo: "Lendo o relatório…".
- Período no mesmo cartão, título "Período das vendas", apoio "O relatório não traz as datas. Informe os dias que ele cobre.", com a duração ao lado.
- Sugestão: "Sugerido: do dia seguinte ao último lançamento até ontem." Tudo lançado: "As vendas já estão lançadas até 30/12. Informe o período deste relatório."
- Aviso de período repetido fica na lista de avisos (§8.4), não aqui.

### 8.3. Colunas

Aparece dentro do cartão de envio em três casos:

| Caso | O que mostra |
|------|--------------|
| Arquivo recusado com `IMPORT_COLUMNS_NOT_FOUND` | Título "Diga quais são as colunas"; texto "Não reconhecemos a coluna de quantidade deste relatório." (várias: "as colunas de código e quantidade"); os cinco campos, já preenchidos com `detected.*`; botão **"Ler o relatório"**, desligado até código, nome e quantidade estarem escolhidos |
| Dúvida no "Valor" | `ValueQuestion` (Sales 32) e o link "Escolher outra coluna", que abre os campos |
| Lido sem dúvida | Só o link "Ver colunas usadas", que abre o resumo e os campos |

Com arquivo recusado, o `File` continua guardado para reenviar. Se faltarem as três colunas obrigatórias, acrescenta: "Confira se é o relatório de vendas por produto."

### 8.4. Avisos (`PostingNotices`)

Nesta ordem, cada um só quando existe, com a ação ao lado do texto (embaixo em 390 px):

| Aviso | Tom | Ação |
|-------|-----|------|
| "{n} linhas não lidas" · "Elas não entram no lançamento." | `warning` | Ver linhas |
| "{n} valores não foram lidos" (Sales 32) | `warning` | Ver todos |
| Produtos sem valor (`MissingValueNotice`) | `warning` | Caixa "O faturamento está certo sem eles" |
| "Já existem vendas lançadas em parte desse período" | `warning` | Caixa "São vendas diferentes" |
| "Este arquivo já foi lançado em 15/11 e cancelado em 16/11." | `neutral` | — |
| "10/11 está marcado como dia sem vendas. Ao lançar, a marcação é desfeita." | `neutral` | — |
| Sem valor nenhum: "Este lançamento não tem faturamento. O consumo esperado continua valendo." | `neutral` | Manual: "Informar o faturamento" (leva ao campo). Arquivo: "Escolher a coluna" |
| "{n} insumos estão sem custo e entram como zero no consumo esperado: {nomes}." | `neutral` | Ver consumo |
| "2 fichas inativas contam mesmo assim: {nomes}." e os itens de revenda inativos ou desmarcados | `neutral` | — |

Texto do período repetido: "08/11 e 09/11 já estão no lançamento VD-2026-007 (03/11 a 09/11/2026)." e "Você pode lançar mesmo assim. Se os dois tiverem as mesmas vendas, o faturamento desses dias conta em dobro: cancele um deles. Se forem vendas diferentes, marque abaixo." Todos os recebidos são listados, até 10.

### 8.5. Cartões

`BaseStatCard` `compact`, 2 por linha até 1279 px e 4 a partir daí. `<ul aria-label="Resumo do relatório">`.

| Cartão | Valor | Legenda |
|--------|-------|---------|
| Faturamento lido | R$ 9.266,92 ou "—" | "Confira com o total do caixa" · sem valor: "O arquivo não tem valores" · pendente: "Sem {n} produtos" |
| Produtos prontos | 164 | "92% do faturamento com ficha ou revenda"; sem valor, "88% das unidades com ficha ou revenda" |
| Produtos a ligar | 2 | "1 com sugestão", "Nenhum com sugestão" ou "Tudo ligado" |
| Ignorados | 3 | "R$ 0,15 do faturamento" ou "Nenhum" |

**Manual:** Faturamento informado ("Opcional: digite o total do caixa") · Itens vendidos ("{n} sem quantidade" ou "Todos com quantidade") · Consumo esperado (R$ e "{n} insumos"). Três cartões; nunca a cobertura, que ali é sempre 100%.

### 8.6. Conferência

- Título "2. Confira"; apoio "O que você liga fica salvo na hora e vale para os próximos relatórios."
- Abas (`BaseSegmentedControl` `brand`, `block` no celular): "Produtos vendidos (169)" e "Consumo esperado (58)".
- **Produtos vendidos:** `ProductsTable`. No manual: a busca e a tabela "Itens vendidos", com o campo "Faturamento do período (opcional)" acima, apoio "O total do caixa nos dias informados. Sem ele, o lançamento fica sem faturamento."
- **Consumo esperado:** total "R$ 2.104,30 esperados pelas fichas" e `ConsumptionTable`. Com pendentes: "Faltam {n} produtos a ligar: o consumo deles ainda não entra." Sem período: "Informe o período para ver o consumo esperado." Carregando: `BaseSkeleton`. Falha: "Não foi possível calcular o consumo esperado. Nada foi gravado." e "Tentar de novo".

### 8.7. Barra (`BaseActionBar`, nome "Lançamento das vendas")

"Cancelar" · situação · **"Lançar vendas"**. Presente desde o envio. A primeira linha que servir:

| Caso | Situação | Botão |
|------|----------|-------|
| Sem arquivo ou sem itens | "Envie o relatório para começar." · manual: "Adicione os itens vendidos." | desligado |
| Pergunta do "Valor" aberta | "Responda o que a coluna “Valor” traz." | desligado |
| Sem período ou inválido | "Informe o período das vendas." | desligado |
| Todos ignorados | "Todos os produtos estão em Ignorar: não há o que lançar." | desligado |
| Manual com quantidade faltando | "{período} · 1 item sem quantidade" ou "{n} itens sem quantidade" | desligado |
| Produtos a ligar | "21/12 a 30/12 · R$ 6.265,09 · 2 produtos a ligar" (1: "1 produto a ligar") | desligado |
| Pronto | "21/12 a 30/12 · R$ 6.265,09 · tudo ligado" · manual: "… · 12 itens" · sem valor: "… · sem faturamento · …" | ligado |
| Lançando | "Não feche esta página." | "Lançando…", com carregamento |

Um dia só: "30/12". Anos diferentes: "29/12/2026 a 04/01/2027". Nas outras telas, `formatPeriod` com início igual ao fim passa a devolver só "30/12/2026" (hoje repete a data). É o único formato de período do módulo; preço por unidade é sempre "R$ 25,00 / kg" (`formatUnitCost`).

### 8.8. Cancelar

Sem conteúdo, volta para Vendas. Com `hasContent`, `BaseConfirmDialog`: "Cancelar este lançamento?" · "O arquivo e os itens digitados saem da tela. O que você já ligou continua salvo." · "Continuar lançando" e "Cancelar lançamento".

## 9. Ações e erros

| Ação | Código | Tela |
|------|--------|------|
| Enviar | `IMPORT_COLUMNS_NOT_FOUND` | §8.3 |
| Enviar | `IMPORT_DUPLICATED_CODES`, outros `IMPORT_*` | Mensagem da API no envio, com a lista |
| Enviar | `FILE_ALREADY_POSTED` | Mensagem da API e "Abrir lançamento" |
| Conferir | `PERIOD_INVALID`, `PERIOD_TOO_LONG` | Mensagem no campo do período |
| Conferir | `LINK_TARGET_INVALID`, `DUPLICATED_LINE` | Mensagem da API acima da tabela |
| Lançar | `FILE_ALREADY_POSTED` | Aviso acima da barra, com "Abrir lançamento"; botão desligado |
| Lançar | `PRODUCT_NOT_LINKED` | "A ligação de um produto mudou. Confira os produtos a ligar.", com os produtos relidos |
| Lançar | `OVERLAP_INVALID`, `POSTING_NOT_FOUND` | "Um dos lançamentos repetidos mudou. Confira de novo.", com a conferência refeita e a caixa desmarcada |
| Lançar | `NOTHING_TO_POST` | Texto da barra (§8.7) |
| Lançar sem resposta (`status` 0) | — | "Não recebemos a resposta. O lançamento pode ter sido gravado: confira em Vendas antes de lançar de novo.", com "Ver Vendas" |
| Lançar | outro com resposta | "Não foi possível lançar. Nada foi gravado. Tente de novo." |

O erro de lançar fica logo acima da barra e recebe o foco, como nas fichas.

## 10. Larguras e acessibilidade

| Largura | Disposição |
|---------|-----------|
| 1280 px | Arquivo e período lado a lado no cartão; quatro cartões; tabelas sem rolagem |
| 768 px | Arquivo e período empilhados; cartões 2 × 2; tabela rola dentro do cartão |
| 390 px | Uma coluna; cartões 2 × 2 sem ícone; produtos e insumos em cartões; barra com a situação em cima e os dois botões embaixo |

A página nunca rola para o lado. Um `h1`; seções com título; foco: arquivo lido → título "Confira"; arquivo recusado → erro; pergunta respondida → faturamento lido. Mudança de fase, avisos e barra em regiões `aria-live` educadas; só erro usa `alert`. Nada depende só de cor. Movimento respeita `motion-reduce`.

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Barra visível desde o envio | Diz sempre o próximo passo, no lugar da barra de etapas |
| D2 | Sair da página dentro do sistema não pergunta | O rascunho continua na memória e volta inteiro; só "Cancelar" e recarregar perdem |
| D3 | Sem "Limpar" | "Trocar arquivo" e "Cancelar" cobrem os dois usos |
| D4 | Conferência automática, sem botão | A rotina ideal não tem esse passo; o cálculo não grava nada |
| D5 | Rotas antigas viram redirecionamento, e não erro | Endereço salvo continua útil |

## 12. Critérios de aceite

- [x] Relatório com tudo ligado: escolher o arquivo e clicar em "Lançar vendas" são os **dois únicos** cliques, com o período sugerido. _Por teste e no navegador._
- [x] Trocar de modo ida e volta não perde nada.
- [x] Os números da barra, dos cartões e do lançamento gravado são iguais.
- [x] Contra a API do grupo A (sem a Sales 33 e a 35), a página lança; só o consumo com pendências e as colunas pré-preenchidas faltam. _Por teste (`409` na conferência parcial; campos novos com padrão), não contra um servidor antigo._
- [x] `grep -rnE "receita|vínculo|pareamento|efeito no estoque|baixado|\(ns\)" frontend/src/features/sales --include=*.vue` não acha texto de tela.
- [x] Nenhum texto promete comparação com a contagem.
- [x] axe sem violações nas stories; `test`, `lint` e `vue-tsc` verdes. _axe ok nas stories._ Suíte completa verde em 2026-12-31, no fim do grupo C: backend 4588, frontend 4167, `vue-tsc`, lint, build e `alembic check`.
- [x] No navegador (skill `verify`): V1 a V9 do [roteiro](../ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md), em 1280 e 390 px. _Feito em 2026-12-31, com o backend; a conta do consumo por porção (Sales 24) não está nesta branch._

## 13. Casos de teste

Relógio fixo em todos.

| # | Arquivo | Caso |
|---|---------|------|
| 01 | `store.test.ts` | Trocar de modo nos dois sentidos; `resetSource`; `reset`; `hasContent` |
| 02 | `utils.test.ts` | `suggestPeriod`: em dia, um dia, marcados nas pontas e no meio, todos marcados, mais de 92 dias, sem lançamento |
| 03 | `utils.test.ts` | Texto da barra em cada linha da §8.7; `formatPeriod` e `formatUnitCost`: um dia, virada de ano, sem custo |
| 04 | `period.schema.test.ts` | Hoje aceito, amanhã recusado; 3 h e 5 h de São Paulo |
| 05 | `NewPostingView.test.ts` | Rotina: tudo ligado, dois cliques, corpo enviado |
| 06 | `NewPostingView.test.ts` | Cabeçalho desconhecido: campos com o reconhecido, "Ler o relatório", leitura |
| 07 | `NewPostingView.test.ts` | Pergunta do "Valor" bloqueia; respondida, segue |
| 08 | `NewPostingView.test.ts` | Arquivo novo recusado: o anterior some |
| 09 | `NewPostingView.test.ts` | Ligar um produto refaz a conferência uma vez; resposta atrasada é descartada |
| 10 | `NewPostingView.test.ts` | Consumo com pendentes, sem período, carregando, falha; `409` da API antiga |
| 11 | `NewPostingView.test.ts` | Todos ignorados |
| 12 | `NewPostingView.test.ts` | Manual: três cartões, sem cobertura, faturamento opcional, quantidade faltando no singular e no plural |
| 13 | `PostingNotices.test.ts` | Ordem, cada aviso no singular e no plural, ação de cada um |
| 14 | `NewPostingView.test.ts` | Caixas: desmarcam quando a lista muda, ficam quando só o consumo muda |
| 15 | `NewPostingView.test.ts` | Cada linha da §9; foco no erro |
| 16 | `NewPostingView.test.ts` | Clique duplo lança uma vez; sair durante o envio é impedido |
| 17 | `NewPostingView.test.ts` | Cancelar com e sem conteúdo; `beforeunload` |
| 18 | `NewPostingView.test.ts` | `?de=&ate=` válido e inválido; `?modo=manual` |
| 19 | `route.test.ts` | Redirecionamentos; estoquista e cozinheiro barrados |
| 20 | `ColumnsForm.test.ts` | Sem arquivo aceito: obrigatórias, reconhecidas, botão |

**Saem:** `PairingView.test.ts`, `ReviewView.test.ts`, `FileDropzone.test.ts`, `usePostingDraftGuard.test.ts`. Cada caso deles é conferido um a um: ou tem par acima, ou na Sales 36, ou a regra deixou de existir.
