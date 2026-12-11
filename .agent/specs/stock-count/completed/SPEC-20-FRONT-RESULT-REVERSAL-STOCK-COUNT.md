# Stock-Count 20 — Resultado e estorno da contagem (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-04) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Stock-Count 28 (dados que faltavam do Figma), Stock-Count 16 (validação grava a baixa), Stock-Count 17 (estorno), Stock-Count 19 (cabeçalho, alertas e rodapé da tabela da conferência) |
| Bloqueia     | Stock-Count 21 ("Ver relatório" leva ao relatório) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 114 e 129; [acordo da baixa](../../../docs/stock-count/archive/ACORDO-BAIXA.md) decisões 56 a 58; [Stock-Count 17](./SPEC-17-REVERSE-STOCK-COUNT.md) §4 e §5; Figma F07 a F13 em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md); revista pela Revisão 8 do acordo (D7 e D8, 2026-12-06; Revisão 6) |

> **Revisão 1 (2026-12-03) — escrita em conjunto:** o usuário pediu para escrever todas as specs pendentes de uma vez. As perguntas abertas ficaram com a recomendação, a confirmar na revisão do conjunto: (1) o atalho "Ajustar estoque" (Transactions 19) sai do resultado, porque a validação já baixa (D1); (2) a trilha mostra só os eventos que a API grava; "Sobra aceita sem explicação" e "Etiqueta devolvida pela contagem" do F07 ficam de fora até o backend gravar esses eventos (D2); (3) as recusas do estorno (F09) agrupam os `details` por código, com "Ver lote"/"Ver {código}" quando o texto traz o código (D3).


> **Revisão 2 (2026-12-03) — respostas da revisão do conjunto:** (1) a D2 deixa de valer: a trilha mostra "Sobra aceita sem explicação" (`surplus_accepted`, com a justificativa) e "Etiqueta devolvida pela contagem" (`label_returned`, com lote e porção), da Stock-Count 28; (2) a D1 vale com apagamento aprovado pelo usuário: saem `useAdjustStock`, `AdjustStockButton`, `adjustmentRequest`, a ponte `shared/composables/useStockAdjustment.ts` (e o teste) e o `StockAdjustmentHost` (e o `App.vue` deixa de montá-lo). As outras decisões da Revisão 1 continuam a confirmar.


> **Revisão 3 (2026-12-04) — implementação:** (1) a D1 foi aplicada com os apagamentos da Revisão 2; o resultado não tem mais "Ajustar estoque" e "Ver movimentações" do menu do insumo leva à tela de movimentações na mesma aba, filtrada pelo nome do insumo; (2) F09: a API manda só os nomes dos insumos (`COUNT_SUPERSEDED`, `COUNT_REVERSAL_BALANCE`) e "Insumo: ETIQUETA" (`COUNT_REVERSAL_LABELS`), sem a contagem nem a data ("A {código} gravou este insumo em {data}" fica de fora); o link "Ver {código}" ou "Ver lote" só aparece quando o texto traz `CT-` ou `L-` (D3); (3) o estorno aberto da lista não sabe as linhas antes de confirmar (a trilha não está carregada): o F08 diz "As linhas da contagem são estornadas."; depois do estorno, o aviso lê as linhas do evento `reversed`; (4) "Contagem corretiva" no menu da lista leva ao resultado e abre o diálogo lá (estado da navegação `action: 'correct'`); (5) o aviso "Compra lançada depois da validação" do F12 não foi feito: a API não informa a compra posterior; (6) o menu do insumo no resultado é só do admin, com "Ver rodadas" sempre, "Ver movimentações" e "Ver etiquetas" no semi-preparado; (7) a trilha marca o primeiro envio como "Contagem enviada (corte)" (§9.4); (8) o aviso depois de "Validar e baixar" virou "Contagem validada. O estoque foi baixado."; (9) arquivos de apoio fora da tabela do §4: `ItemLabelsDrawer.vue` (novo, "Ver etiquetas"), `REPORT_ROUTE_NAME` e `LOTS_ROUTE_NAME` em `constants.ts`, `StockCountView.vue` (diálogo do estorno e corretiva pela lista), `ReviewHeaderCards.vue` (os cartões do resultado usam a completude da execução quando não há pendências), `useValidateExecution.ts` (texto do aviso), `ExecutionMenu.test.ts`, `App.vue` e `App.test.ts`, o comentário de `useDeclaredLoss.ts` e de `DeclaredLossHost.vue` e os READMEs de `movements` e `shared/composables`; `EventTimeline.vue` não precisou mudar (os textos vêm de `utils.ts`).

> **Revisão 6 (2026-12-06) — [Revisão 8 do acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md#revisão-8--conferência-validação-e-estorno-da-leitura-2026-12-06) (D7 e D8):** revisão formal, só de documento; o código desta spec não muda aqui. A tela nova é da [Stock-Count 32](./SPEC-32-FRONT-CLOSING-CYCLES-STOCK-COUNT.md), pelo frame F07n (proposta, rodada 5).
>
> **Revisão 7 (2026-12-06) — frontend pendente:** o backend de D3 (`kept_surpluses`, Stock-Count 16, Revisão 5) já existe; os textos, as opções da pendência e o que a Revisão 6 pede nesta spec continuam **sem código no frontend**, para a sessão de revisão das specs de frontend (Stock-Count 32). O contrato de `discards`, `read_reversals` e `password` ainda não existe no backend (bloqueios na Revisão 5 da Stock-Count 16).
> 1. **Sem Causa no Resultado (D7; revisa a R14 do registro do Figma).** A coluna CAUSA sai da tabela do resultado (F07n; o F11 do estoquista já não tinha). Deixam de valer "tabela com CAUSA em texto" (§3, F07), "CAUSA é texto" (§9.2) e "CAUSA em texto" (caso 4). As causas gravadas continuam na API (`causes`), sem tela.
> 2. **"Estoque atual" (D8).** O F07n diz "Estoque atual" no lugar de "Esperado". F07, F10 e F11 (rodada 2, aprovados) continuam com "Esperado" até o usuário confirmar a troca.
> 3. **Fica para depois (decisão do usuário na oitava revisão da rodada 5):** alinhar o F07n com a Conferência. Ele ainda traz "Líquido", os percentuais, os chips "sem leitura" e "Sobra aceita" e o evento "Etiqueta devolvida pela contagem" (§9.4 e Revisão 2), que não valem nos frames novos (D1, D3 e Q5A). Sem decisão nesta revisão.

> **Revisão 8 (2026-12-07), revisão de frontend (decisões 168 a 178; A3 do acordo):** (1) **Rótulo:** a Revisão 7 deixou "Esperado" dos frames F07, F10 e F11 para depois da confirmação do usuário. A A3 (aprovada em 2026-12-06) já dá essa confirmação: a troca foi feita no Figma nos 11 textos "ESPERADO" da Rodada 2 · F em 2026-12-07. Sai a pendência do item 2 da Revisão 7. (2) As decisões 168 a 178 não mudam o estorno da contagem (`reverseExecution`, com `password`). (3) O contrato de `discards`, `read_reversals` e `password` citado na Revisão 7 é de `ValidateRequest` (Stock-Count 19, Revisão 8); o backend já aceita os três campos. O item 3 da Revisão 7 (alinhar o F07n com a Conferência) continua em aberto. Código não alterado.

---

## 1. Objetivo

Depois de "Validar e baixar", o resultado diz que o estoque foi baixado (114) e mostra o que foi gravado. O admin pode estornar a contagem inteira, com senha e justificativa (56 a 58, 129); a contagem estornada continua visível, marcada, e deixa de ser corte de CMV.

## 2. Escopo

**Dentro do escopo**

- Resultado validado (F07), estornado (F10) e do estoquista (F11): cabeçalho, faixa do estorno, cartões, tabela com alertas, rodapé e trilha.
- Diálogo "Estornar contagem" (F08) e a recusa com a lista (F09).
- Menus do F13 (lista de contagens, insumo no resultado, cabeçalho).
- Estados do F12 do resultado e do estorno.

**Fora do escopo**

- O relatório ("Ver relatório"): Stock-Count 21. A conferência: Stock-Count 19.
- A contagem corretiva: continua como hoje.

## 3. Inventário do Figma

| Frame | O que entra | Componente |
|-------|-------------|------------|
| F07 | "{nome}" com selo CONCLUÍDA; "Validada por {nome} em {data} às {hora}. O estoque foi baixado."; "Ver relatório" (primário) e menu do cabeçalho; os cartões RESPONSÁVEL, CORTE, COMPOSIÇÃO, ORIGEM (Stock-Count 19); ACURACIDADE, FALTAS, SOBRAS, LÍQUIDO; tabela com CAUSA em texto e ALERTAS ("Sobra aceita", "Dentro da tolerância", "{n} sem leitura", "Devolvida e não achada", "Sem leitura"); rodapé da tabela; "Histórico da contagem" / "Trilha de tudo o que aconteceu, do mais novo ao mais antigo." | `ResultView`, `ResultHeader`, `ResultTable`, `EventTimeline` |
| F08 | "Estornar a contagem {código}?" / "{nome} · validada em {data} às {hora}"; aviso âmbar "A contagem inteira é desfeita" / "{n} linhas são estornadas. A etiqueta que a contagem baixou volta a "Guardada", e a que ela devolveu volta a "Usada". O CMV das duas semanas vizinhas vira uma janela só."; Justificativa ("Mínimo de 10 caracteres.") e "Sua senha"; "Para corrigir só um insumo sem estornar, use a contagem corretiva."; "Voltar" e "Estornar contagem" | `ReverseCountDialog` |
| F09 | "Não é possível estornar" / "Nada foi desfeito."; grupos: `COUNT_SUPERSEDED` (linha por insumo, "A {código} gravou este insumo em {data}." e "Ver {código}"), "Etiqueta devolvida pela contagem já saiu de novo" ("Ver lote"), "Desfazer a sobra deixaria o lote negativo" ("Ver lote"); "Entendi" | `ReverseCountDialog` (estado) |
| F10 | Selos CONCLUÍDA e "Estornada"; "Estornada por {nome} em {data} às {hora}."; faixa vermelha "Contagem estornada: "{justificativa}"" / "O estoque voltou ao que era antes da validação. Esta contagem não é mais corte de CMV."; "Contagem corretiva" no cabeçalho; a trilha com "Contagem estornada" ("{justificativa}". {n} linhas desfeitas.) | `ResultView`, `ReversedNotice` |
| F11 | Estoquista: o mesmo sem R$, sem menu do cabeçalho e com "Só o administrador confere e valida. Você vê o resultado em modo de leitura." | `ResultView` |
| F12 | Validada "Contagem validada. O estoque foi baixado."; estornada "Contagem estornada. {n} linhas desfeitas."; "Senha incorreta." no campo; `COUNT_ALREADY_REVERSED` "Esta contagem já foi estornada."; "Compra lançada depois da validação": "Entrada recebida antes do corte e lançada depois da validação: a diferença aparece na semana seguinte."; "Resultado ainda não disponível" / "O resultado só aparece depois que a contagem é enviada."; carregar e erro de hoje | Vários |
| F13 | Lista (concluída): Ver resultado, Ver relatório, Contagem corretiva, Estornar contagem; insumo no resultado: Ver rodadas, Ver movimentações, Ver etiquetas; cabeçalho (admin): Contagem corretiva, Estornar contagem | `ExecutionsTable`, `ResultItemMenu`, `ExecutionMenu` |

## 4. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/stock-count/schemas/execution.schema.ts` | alterar | `reversed_at`, `reversed_by_name`, `reversal_reason` e `validated_by_name` (`validated_at` já existe) |
| `features/stock-count/schemas/review-actions.schema.ts` | alterar | `reverseCountSchema` (justificativa 10 a 500, senha) |
| `features/stock-count/service.ts` | alterar | `reverseExecution(id, { password, reason })` |
| `features/stock-count/composables/useReverseExecution.ts` | criar | Mutação e erros (§7) |
| `features/stock-count/composables/useAdjustStock.ts` (+ teste), `components/AdjustStockButton.vue`, `adjustmentRequest` em `utils.ts` | apagar | D1 |
| `features/stock-count/components/ReverseCountDialog.vue` | criar | F08 e F09 |
| `features/stock-count/components/ReversedNotice.vue` | criar | Faixa do F10 |
| `features/stock-count/components/ResultHeader.vue` | alterar | Subtítulo, selo "Estornada", "Ver relatório", menu |
| `features/stock-count/components/ExecutionMenu.vue`, `ResultItemMenu.vue`, `ExecutionsTable.vue` | alterar | F13 |
| `features/stock-count/components/ResultTable.vue` | alterar | Sem `AdjustStockButton`; alertas do resultado; CAUSA em texto |
| `features/stock-count/components/StatusBadge.vue` | alterar | Selo "Estornada" ao lado de "Concluída" quando `reversed_at` |
| `features/stock-count/components/EventTimeline.vue`, `utils.ts` | alterar | Textos de `validated` e `reversed` (§9.4) |
| `features/stock-count/views/ResultView.vue` | alterar | §9 |
| `features/stock-count/README.md` | alterar | Arquivos novos e apagados |
| `ResultView.stories.ts` | alterar | Validada, estornada e estoquista |
| Testes do §11 | alterar | — |

Conferido no código (2026-12-03): o resultado de hoje tem `AdjustStockButton` na tabela (Transactions 19) e `CorrectedNotice`; a trilha aceita `event_type` desconhecido como "Evento registrado"; o backend grava `validated` com `details` `{ items, lines, completeness, ... }` e `reversed` com `{ items, lines }` e a justificativa em `reason`; não há evento de sobra aceita nem de etiqueta devolvida.

### 4.1. Testes existentes que quebram

| Arquivo | O que fazer |
|---------|-------------|
| `composables/useAdjustStock.test.ts` e os casos de `adjustmentRequest` em `utils.test.ts` | Apagar com os arquivos (D1) |
| `components/ResultTable.test.ts`, `ResultParts.test.ts` | Sem "Ajustar estoque"; alertas; casos 4 a 6 |
| `views/ResultView.test.ts` | Casos 7 a 13 |

## 5. Contrato consumido

| Rota | Uso |
|------|-----|
| `GET /stock-count/executions/{id}` | `reversed_at`, `reversed_by_name`, `reversal_reason`, `completeness`, `cut_at` |
| `GET .../result`, `.../result/summary`, `.../events` | Como na Stock-Count 19 |
| `POST .../reversal` `{ password, reason }` (admin) | `200 ExecutionOut` |

## 6. Rotas e navegação

Sem rota nova. "Ver relatório" leva à rota do relatório da Stock-Count 21 (`contagem-relatorio`); até ela, o botão não aparece. "Ver {código}" (F09) leva ao resultado daquela contagem pelo código (busca na lista); "Ver lote" a `producao-lote`.

## 7. Ações e erros

| Ação | Sucesso | Erro → texto |
|------|---------|--------------|
| Estornar contagem | Fecha; "Contagem estornada. {n} linhas desfeitas." (`tone="success"`, `n` do evento `reversed`); execução, resultado e trilha recarregam | `INVALID_PASSWORD` → "Senha incorreta." no campo; `COUNT_ALREADY_REVERSED` → "Esta contagem já foi estornada." e recarrega; `COUNT_SUPERSEDED`, `COUNT_REVERSAL_BALANCE`, `COUNT_REVERSAL_LABELS` → estado F09 com os `details`; `EXECUTION_STATUS_INVALID` → a mensagem da API |

## 8. Schemas

```ts
export const reverseCountSchema = z.object({
  reason: z.string().trim().min(10, 'Escreva ao menos 10 caracteres.').max(500, 'A justificativa pode ter até 500 caracteres.'),
  password: z.string().min(1, 'Informe a sua senha.'),
})
```

A senha vai como digitada, sem `trim`.

## 9. Componentes e telas

### 9.1. Cabeçalho

- Subtítulo: "Validada por {validated_by_name} em {data} às {hora}. O estoque foi baixado." (validada) ou "Estornada por {reversed_by_name} em {data} às {hora}." (estornada).
- Admin, validada: "Ver relatório" (primário) e o menu com "Contagem corretiva" e "Estornar contagem". Estornada: "Contagem corretiva" (secundário), sem estorno. Estoquista: só "Ver relatório", sem menu.
- `ReversedNotice` (F10) abaixo do cabeçalho na estornada.

### 9.2. Corpo

Os cartões do cabeçalho e o rodapé da tabela são os da Stock-Count 19. Na tabela do resultado, CAUSA é texto ("Não identificada", "Quebra", "Desperdício", "Consumo não registrado" e os códigos antigos do histórico) e ALERTAS troca "Sobra acima da tolerância" por "Sobra aceita" (`surplus_status === 'accepted'`). O estoquista vê o aviso de leitura do F12 e os cartões sem R$ (`ReadOnlySummaryCards`, como hoje).

### 9.3. `ReverseCountDialog`

Estado `form` (F08): o aviso usa `lines` do evento `validated` (busca o primeiro `validated` da trilha; sem ele, "As linhas da contagem são estornadas."); Justificativa e "Sua senha" com olho. Estado `refused` (F09): agrupa `details` pelo código do erro, com os títulos do F09 (`COUNT_SUPERSEDED` → "Há uma contagem posterior destes insumos", `COUNT_REVERSAL_LABELS` → "Etiqueta devolvida pela contagem já saiu de novo", `COUNT_REVERSAL_BALANCE` → "Desfazer a contagem deixaria o estoque negativo"); cada linha com o texto de `details` e o link quando o texto traz um código `CT-` ou `OP-` (D3); "Entendi" fecha.

### 9.4. Trilha

- `validated`: "Contagem validada" / "Atestado: todas as compras da janela estão lançadas. {lines} linhas gravadas."
- `reversed`: "Contagem estornada" / "\"{reason}\". {lines} linhas desfeitas."
- `submitted`: "Contagem enviada (corte)" no primeiro envio.

### 9.5. Menus (F13)

- `ExecutionsTable` (concluída, admin): Ver resultado, Ver relatório, Contagem corretiva, Estornar contagem (abre o diálogo na própria lista); estornada: sem "Estornar contagem".
- `ResultItemMenu`: Ver rodadas, Ver movimentações, Ver etiquetas (semi; abre a gaveta das etiquetas do insumo, `GET .../items/{id}/labels`, só leitura).

## 10. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Sai o "Ajustar estoque" do resultado | A validação baixa o estoque (114); o atalho da Transactions 19 lançava o ajuste à mão, e o ajuste saiu do app (Inventory 29). A ponte `shared/composables/useStockAdjustment` e o `StockAdjustmentHost` (feature `movements`) ficam sem chamador: apagá-los é pergunta da revisão do conjunto |
| D2 | A trilha mostra só os eventos gravados | Sobra aceita e etiqueta devolvida não viram evento no backend; inventar linha a partir do resultado mudaria a ordem e o autor |
| D3 | Recusas do estorno agrupadas por código, com link quando o texto traz o código | `details` é texto; o F09 agrupa por motivo |
| D4 | Estornar também pela lista de contagens | O F13 põe a ação no menu da linha |

## 11. Critérios de aceite

- [x] O resultado validado diz que o estoque foi baixado e mostra alertas e trilha do F07, sem "Ajustar estoque".
- [x] O admin estorna com senha e justificativa; a recusa mostra a lista do F09.
- [x] A estornada mostra o selo, a faixa e a trilha do F10; não oferece estornar de novo.
- [x] O estoquista vê o resultado em leitura, sem R$ e sem menu.
- [x] Os casos da §12 passam; `npm run test`, `vue-tsc` e `lint` limpos.

## 12. Casos de teste

**Schemas**
1. Execução com os campos do estorno.
2. `reverseCountSchema`: justificativa curta e senha vazia.

**`composables/useReverseExecution.test.ts`**
3. Sucesso invalida execução, resultado e trilha; `INVALID_PASSWORD` no campo; recusas viram `refused` com `details`.

**Componentes**
4. `ResultTable` sem "Ajustar estoque"; "Sobra aceita" e CAUSA em texto.
5. `ResultHeader`: subtítulos de validada e estornada; botões por papel.
6. `ReverseCountDialog`: F08 com as linhas; F09 agrupado com os links.

**`views/ResultView.test.ts`**
7. Validada (admin): "O estoque foi baixado."; "Ver relatório"; menu com corretiva e estorno.
8. Estornar: envia senha e justificativa; aviso de sucesso.
9. `COUNT_ALREADY_REVERSED` mostra o texto e recarrega.
10. Estornada: selo, faixa com a justificativa, sem "Estornar contagem".
11. Estoquista: modo de leitura, sem R$, sem menu.
12. Trilha: `validated` e `reversed` com os textos do §9.4.
13. `ExecutionsTable`: menu da concluída com "Estornar contagem" só para o admin e só sem `reversed_at`.

> **Revisão 4 (2026-12-04), [Stock-Count 21](./SPEC-21-FRONT-REPORT-STOCK-COUNT.md):** "Ver relatório" no cabeçalho do resultado aparece só para o admin: o relatório tem valores em R$ e a rota é do admin.

> **Revisão 5 (2026-12-04) — verificação ponta a ponta, F11:** o aviso de sucesso do estorno diz só "{n} linha(s) do estoque desfeita(s).", sem repetir "Contagem estornada", que já está no título.
> **Revisão 9 (2026-12-07), [Stock-Count 32](./SPEC-32-FRONT-CLOSING-CYCLES-STOCK-COUNT.md) (concluída em parte):** resultado sem coluna Causa e com "Estoque atual"; a resolução da sobra fica no card da conferência ("Entrada na sobra" ou "Manter o estoque atual").

