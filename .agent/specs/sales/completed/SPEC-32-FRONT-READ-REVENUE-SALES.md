# Sales 32 — Faturamento lido, "por unidade ou total?" e valores que faltam (telas de hoje)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Sales 30](./SPEC-30-NUMBERS-VALUE-QUESTION-SALES.md), [Sales 31](./SPEC-31-INCOMPLETE-REVENUE-SALES.md) |
| Bloqueia     | [Sales 34](./SPEC-34-RESALE-SUGGESTIONS-SALES.md) (no ar), Sales 36 e 37, [Stock-Count 62](../../stock-count/completed/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md) |
| Referência   | [Acordo](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) decisões **229 a 238**. **Sem frame no Figma** (decisão do usuário nesta série) |

> **Revisão 1 (2026-12-31), implementação.** (1) `value` da linha não lida é `.nullable().optional()`, e não `.default(null)` (§6): ausente é a API antiga, que mostra "Quantidade inválida"; `null` é célula vazia. (2) A regra de quando mandar `value_confirmed` num reenvio de colunas está no `ColumnsForm`, que sabe qual campo mudou; o `resend` só repassa. (3) Componente a mais: `UnreadValuesNotice.vue`, os valores não lidos da §8.2, para a página da Sales 37 reaproveitar. (4) `PAIR_CHANGED` e `PAIR_FAILED` viraram `POSTING_CHANGED` e `CONFIRMATION_FAILED`, usadas também aqui. (5) O cartão "Cobertura da receita" mantém o nome: os nomes novos das partes sem texto nesta spec são da remodelagem seguinte (258). (6) Suíte completa no fim do grupo C; navegador (V1 a V4), axe e larguras na sessão corretiva de UX ([roteiro](../ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md) §4).
>
> **Revisão 2 (2026-12-31), sessão de UX no navegador.** (1) Com a conferência pronta, os valores não lidos aparecem só no aviso dos produtos sem valor, com o texto da célula ("valor não lido no arquivo: “1.327”"): eram dois avisos para o mesmo produto. (2) Com um produto só, "O faturamento está certo sem ele"; sem produto em branco, sai a frase "não serão perguntados de novo", que não valia. (3) Abaixo de 640 px o botão do faturamento a confirmar desce, e "R$" não se separa do número (`WholeText`). (4) Pergunta aberta recebe o foco.

---

## 1. Objetivo

O admin vê quanto o sistema leu do arquivo, responde o que ele não sabe e confirma um faturamento incompleto, já nas telas de hoje, antes da página nova.

## 2. Escopo

**Dentro do escopo:** três componentes que a página nova reaproveita (Sales 37); o faturamento no envio, na conferência, no detalhe e no histórico; aceitar sugestão de item de revenda na resposta, para a Sales 34 poder entrar no ar.

**Fora do escopo:** a página única, os nomes novos nas partes não tocadas, cartões no celular, colunas de arquivo recusado.

## 3. Inventário do Figma

Não há frame. Blocos: `BaseAlert`, `BaseButton`, `BaseCheckbox`, `BaseStatCard`, `BaseDialog`. Referência visual: `RecipeImportMissingItems.vue`.

## 4. Estrutura de arquivos

Em `frontend/src/features/sales/`. "Fica" = reaproveitado pela Sales 37 sem mudança.

| Arquivo | Ação | O quê | Fica? |
|---------|------|-------|-------|
| `components/ValueQuestion.vue` + teste | criar | A pergunta (§8.1) | sim |
| `components/MissingValueNotice.vue` + teste | criar | Produtos sem valor, com a caixa (§8.3) | sim |
| `components/SkippedRowsDialog.vue` + teste | alterar / criar teste | Texto da quantidade; "linhas não lidas" | sim |
| `components/ColumnsForm.vue` + teste | alterar | Resumo com as colunas de valor; `value_confirmed` | sim |
| `components/SuggestionCell.vue` + teste | alterar | Sugestão de item de revenda | sim |
| `composables/useImportFile.ts` | alterar | `answerValue`, `value_confirmed` no reenvio | sim |
| `composables/usePairing.ts` + teste | alterar | `accept` com item de revenda | sim |
| `composables/useConfirmValue.ts` | criar | §7 | sim |
| `views/NewPostingView.vue`, `ReviewView.vue`, `PostingDetailView.vue` + testes | alterar | Ligar os componentes | só o detalhe |
| `components/ReviewSummaryCards.vue`, `PostingResultCards.vue`, `PostingsTable.vue` + testes | alterar | Faturamento | a tabela |
| `schemas/import.schema.ts`, `pairing.schema.ts`, `posting.schema.ts`, `review.schema.ts` + testes | alterar | §6 | sim |
| `service.ts`, `types.ts`, `utils.ts`, `constants.ts`, `fixtures.ts` + testes | alterar | §6 e §7 | sim |
| `README.md` | alterar | Componentes novos | sim |

O que se perde na Sales 37 é só a ligação em duas páginas antigas.

## 5. Rota e navegação

Nenhuma rota nova.

## 6. Contrato consumido e schemas

Todo campo novo tem padrão, para a tela nova ler a API antiga:

```ts
// import.schema.ts
value_question: valueQuestionSchema.nullable().default(null)      // importResultSchema
unread_value: z.string().nullable().default(null)                 // importedRowSchema
value: z.string().nullable().default(null), ambiguous: z.boolean().default(false)   // skippedRowSchema
value_confirmed: z.boolean().default(true)                        // importColumnsSchema: an old API never asks

// review.schema.ts
missing_value: missingValueSchema.default({ count: 0, accepted: 0, products: [] })  // previewSchema
missing_value_products: z.number().int().default(0), value_pending: z.boolean().default(false),
value_confirmed_at: instantSchema.nullable().default(null), value_confirmed_by_name: z.string().nullable().default(null)

// posting.schema.ts
total_revenue: decimalTextSchema.nullable().optional(), value_pending: z.boolean().default(false)

// pairing.schema.ts: arrives with Sales 34
kind: z.enum(['recipe', 'resale_item', 'ignore']), item: itemTargetSchema.nullable().default(null)
```

`total_revenue` da lista é opcional para separar "API antiga" (coluna mostra só a cobertura) de "sem valor" (`null`, "—").

**Corpos:** `value_confirmed` e `value_unread` **só vão quando `true`**: a API antiga recusa campo desconhecido.

## 7. Dados

- `useImportFile.answerValue(meaning: 'unit' | 'total')`: reenvia o arquivo com as cinco colunas da §6.3 da Sales 30 e `value_confirmed=true`. `resend(mapping)` manda `value_confirmed=true` quando a coluna de preço ou de total mudou, ou quando já estava confirmada.
- `ColumnMapping` ganha `value_confirmed?: 'true'`, enviado como campo do formulário.
- `productRows` inclui `value_unread: true` nas linhas com `unread_value`.
- `useConfirmValue()`: `confirm(postingId)`, no molde de `useConfirmOverlap`: grava a resposta em `salesKeys.posting(id)` e invalida `['sales']` e `['stock-count']`.
- `store.ts` não muda: `setImport` já zera o pareamento.

## 8. Componentes e textos

### 8.1. `ValueQuestion`

Aparece no envio, abaixo do arquivo, com `value_question`. `BaseAlert` `warning`, `live`:

- Título: **A coluna “Valor” é o preço de cada unidade ou o total vendido?**
- Texto: "Exemplo do arquivo: **PIZZA CALABRESA G**, 42 vendidos, com 2.058,00 na coluna."
- Duas linhas, cada uma com o seu botão (`BaseButton` `secondary` `sm`):

| Linha | Botão |
|-------|-------|
| "Se for o preço de cada unidade, o faturamento do arquivo é **R$ 86.436,00**." | **É por unidade** |
| "Se for o total vendido, o faturamento do arquivo é **R$ 2.058,00**." | **É o total** |

- Apoio: "Compare com o total do caixa. A resposta fica salva para os próximos arquivos."

O botão reenvia na hora: o escolhido mostra o carregamento e o outro fica desligado. Falha: "Não foi possível ler o arquivo com essa escolha. Tente de novo.", com os dois de volta. O nome da coluna vem de `column`.

### 8.2. Envio (`NewPostingView`)

- Cartão "Arquivo do relatório", com o arquivo lido e sem pergunta: "Faturamento lido: **R$ 9.266,92**. Confira com o total do caixa." Sem valor nenhum: "O arquivo não tem valores de venda." Em `aria-live`.
- Valores não lidos (`unread_value`), `BaseAlert` `warning`: título "1 valor não foi lido" ou "{n} valores não foram lidos"; lista "PIZZA CALABRESA G: “1.200”", com 10 e "Ver todos ({n})"; apoio "Corrija no arquivo e envie de novo, ou confirme o faturamento sem eles na conferência."
- "Continuar para o pareamento" fica desligado com a pergunta aberta, com o texto "Responda o que a coluna “Valor” traz para continuar."
- **Linhas não lidas** (`SkippedRowsDialog`): "1 linha não lida" ou "{n} linhas não lidas", botão "Ver linhas". Motivos: "Sem código"; "Sem nome"; "Quantidade vazia"; "Quantidade inválida: “abc”"; ambígua: "“1.200” pode ser 1200 ou 1,2".
- **Colunas salvas:** "Usando as colunas salvas: código = codigo, nome = nome, quantidade = quantidade, valor unitário = valor, total = total." Só com preço: "valor unitário = Valor (preço de cada unidade)". Só com total: "total = Valor". Nenhum: "sem coluna de valor".
- A dica de "Total vendido (opcional)" passa a "Sem o total, o faturamento é o valor unitário vezes a quantidade."

### 8.3. `MissingValueNotice`

Na conferência, com `missing_value.count > 0`. `BaseAlert` `warning`:

- Título: "1 produto está sem valor de venda" ou "{n} produtos estão sem valor de venda"
- Texto: "O faturamento lido, R$ 6.265,09, não inclui esses produtos. Confirme se eles são vendidos sem valor, como itens de rodízio e brindes."
- Lista: "NHOQUE RODIZIO · 4 un" e, com `unread`, "· valor não lido no arquivo". Até 20 da API; acima disso, "e mais {n}". Mostra 5 e "Ver todos ({n})".
- Caixa: **"O faturamento está certo sem eles"**, apoio "Os produtos em branco não serão perguntados de novo." Nasce desmarcada e volta a desmarcar quando a lista muda.
- Sem marcar, o lançamento segue: "Você pode lançar sem confirmar. O faturamento desses dias fica a confirmar no lançamento."

`accepted > 0` não mostra aviso.

### 8.4. Conferência, resultado, detalhe

- Cartão **"Faturamento"**, primeiro da fila, nos dois conjuntos de cartões: valor em R$; legenda "Confira com o total do caixa" (conferência); "A confirmar: {n} produtos sem valor" quando pendente; "—" e "Sem valor de venda" sem valor.
- Detalhe pendente, `BaseAlert` `warning`: título "Faturamento a confirmar"; texto "{n} produtos deste lançamento estão sem valor de venda. O faturamento de R$ 6.265,09 não inclui esses produtos." (1: "1 produto deste lançamento está…"); botão **"O faturamento está certo"**. Sucesso: "Faturamento de {código} confirmado."
- Confirmado depois ou ao lançar: linha "Faturamento confirmado por Rafael Souza em 30/12/2026 às 09:12, com {n} produtos sem valor."

### 8.5. Histórico

A coluna "Cobertura" vira **"Faturamento"**, na mesma largura: R$ na primeira linha, "92% com ficha ou revenda" embaixo. Pendente: selo `amber` "A confirmar". Sem valor: "—" e "sem valor". API antiga (`total_revenue` ausente): só a porcentagem.

### 8.6. Sugestão de revenda

`SuggestionCell` com `kind = 'resale_item'`: "Revenda · Coca-Cola lata 350 ml"; motivos "Mesmo nome do item de revenda.", "Nome quase igual ao do item de revenda." e "Nome parecido: confira antes de aceitar." `accept` liga como `resale_item`.

## 9. Ações e erros

| Ação | Código | Tela |
|------|--------|------|
| Enviar | `IMPORT_NUMBERS_AMBIGUOUS` | Mensagem da API no envio (já é o caminho dos `IMPORT_*`) |
| Confirmar faturamento | `POSTING_ALREADY_REVERSED`, `POSTING_NOT_FOUND` | "O lançamento mudou. Os dados foram atualizados.", com o detalhe relido |
| Idem | `NOT_FOUND` ou outro | "Não foi possível confirmar. Tente de novo." |

Na API antiga nenhum botão de confirmar aparece, porque `value_pending` é `false`.

## 10. Larguras e acessibilidade

- **1280 e 768 px:** linha da pergunta com o botão à direita; cartões como hoje, com quebra para duas linhas. **390 px:** botão embaixo do texto, na largura toda, sem rolagem lateral nos blocos novos.
- Pergunta e avisos com `live`; botões com nome próprio, sem depender da linha ao lado; valores em texto, nunca só na cor.
- Depois de responder, o foco vai para o faturamento lido (`tabindex="-1"`).

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A resposta reenvia o arquivo | O servidor continua sendo o único que lê número (ADR-002) |
| D2 | Dois botões, não opções de rádio | Um clique resolve, e a seta do teclado num grupo de rádio dispararia o reenvio sem querer. Nenhuma resposta sugerida: seria o palpite de volta (233) |
| D3 | Faturamento no lugar da coluna de cobertura | A tabela já usa a largura toda em 1280 px |
| D4 | Schema aceita `resale_item` antes de a API mandar | Valor novo num `enum` derruba a resposta inteira (F13) |

## 12. Critérios de aceite

- [x] Arquivo com "Valor" sem total: o lançamento não segue sem resposta, e a segunda vez não pergunta. (Por testes da tela e da API.)
- [x] O faturamento do envio, da conferência, do detalhe e do histórico é o mesmo texto.
- [x] Nenhum lançamento é confirmado sem a caixa ou o botão.
- [x] Contra a API anterior, envio, pareamento, conferência, lançamento, detalhe e histórico funcionam como hoje. (Por testes dos schemas com as respostas antigas; contra uma API antiga em execução não foi visto.)
- [x] axe sem violações nas stories novas; `test`, `lint` e `vue-tsc -p tsconfig.app.json` verdes. Suíte completa verde em 2026-12-31, no fim do grupo C: backend 4588, frontend 4167, `vue-tsc`, lint, build e `alembic check`. axe sem violações nas telas, com o backend, em 2026-12-31.
- [x] No navegador (skill `verify`), com o backend, em 2026-12-31: V1 a V4 do [roteiro](../ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md).

## 13. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 01 | `ValueQuestion.test.ts` | Exemplo, os dois totais, os dois botões, desligados enquanto lê |
| 02 | `useImportFile` (em `NewPostingView.test.ts`) | Cada resposta manda as colunas certas e `value_confirmed` |
| 03 | `ColumnsForm.test.ts` | Trocar o nome não confirma; trocar o preço confirma; quatro resumos |
| 04 | `NewPostingView.test.ts` | Pergunta aberta desliga o continuar; faturamento lido; sem valores |
| 05 | `NewPostingView.test.ts` | Valores não lidos: 1, 12 com "Ver todos" |
| 06 | `SkippedRowsDialog.test.ts` | Cada motivo, singular e plural |
| 07 | `MissingValueNotice.test.ts` | Singular, plural, não lido, "e mais", caixa desmarcada, volta ao mudar a lista |
| 08 | `ReviewView.test.ts` | Sem marcar: corpo sem `value_confirmed`; marcando: `true` |
| 09 | `utils.test.ts` | `productRows` só põe `value_unread` quando verdadeiro |
| 10 | `PostingDetailView.test.ts` | Pendente, confirmar, erro com releitura, confirmado por quem, cancelado sem botão |
| 11 | `PostingsTable.test.ts` | R$, a confirmar, sem valor e API antiga |
| 12 | schemas | Respostas da API antiga passam; `resale_item` passa |
| 13 | `SuggestionCell.test.ts`, `usePairing.test.ts` | Sugestão de revenda e o aceite |
| 14 | `useConfirmValue` | Invalida `['sales']` e `['stock-count']` |

**Testes existentes que mudam:** `ReviewSummaryCards.test.ts`, `PostingResultCards` (em `PostingDetailView.test.ts`, linha 68), `PostingsTable.test.ts`, `ColumnsForm.test.ts` (resumo) e as fixtures `importResult`, `preview`, `posting`, `POSTINGS`.
