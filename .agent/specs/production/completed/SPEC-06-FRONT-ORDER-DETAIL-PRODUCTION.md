# Production 06 — Detalhe da OP e diálogos de concluir e cancelar

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-29) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Production 02, Production 03, Production 05 |
| Bloqueia     | — (fim da série; verificação final do roteiro) |
| Referência   | [Acordo](../../../docs/production/ACORDO.md) decisões 12, 14, 15, 16, 17, 20, 21, 26, 30, 34 e 37; Figma `Produção de Molho de Tomate Rústico` (`480-868`), em [`figma/LINKS.md`](../../../docs/production/figma/LINKS.md); [Production 02](./SPEC-02-COMPLETION-CANCELLATION-PRODUCTION.md) §4 e §5; [Production 03](./SPEC-03-LIST-SUMMARY-DETAIL-PRODUCTION.md) §5 |

> **Revisão 1 (2026-10-29) — implementação, conferência visual e verificação final:** (1) **Fonte visual:** plano B da skill `design` (Figma MCP sem autenticação): `Produção de Molho de Tomate Rústico - RistoApp.svg` (frame `480-868`) renderizado a 1280 px e comparado com a tela real; ajustes: "Cancelar produção" com contorno e texto vermelhos e ícone `X`, "Concluir produção" com check simples. Sem frame (decisão 7): card de custos, informação do cancelamento e os dois diálogos, nos layouts da §9. (2) Os diálogos só emitem `confirm`; a página chama a API pelo `useCloseOrder` e passa o `feedback` de volta (regra do frontend §2). (3) "Cancelada sem uso" não mostra o card de custos (não há valor); a perda mostra "Valor da perda". (4) Testes agrupados: componentes de leitura em `components/order-detail.test.ts` e diálogos em `components/closing-dialogs.test.ts`; os casos 01 e 02 em `order.schema.test.ts` e `closing-form.schema.test.ts`. (5) Fora da lista: `utils.ts` ganhou `yieldVariance` e `formatVariance`; `constants.ts`, `MOVEMENTS_ROUTE_NAME` e `RECIPE_ROUTE_NAME` como texto; `fixtures.ts` com os detalhes. (6) **Verificação final do roteiro (§4), skill `verify`, opção A com a configuração `frontend-api`:** V1 a V8 ✅ com uma conta de cada papel e uma segunda empresa (detalhes no `CHANGELOG.md`).

> **Revisão 2 (2026-12-04) — Production 21:** o detalhe da OP não mostra saldo nem bloqueia "Concluir produção" por estoque. Os insumos pendentes mostram Quantidade da receita, Usar primeiro e Etiquetas lidas; os fechados, Estimado da ficha, Lido na OP e Custo da ficha. Entra a seção "Etiquetas lidas nesta OP" com "Devolver". O cancelamento com perda usa as cinco causas novas, e o sem uso exige devolver as leituras antes.

---

## 1. Objetivo

Trocar a tela provisória de `/producao/:orderId` pelo **detalhe da OP**: cabeçalho, rendimento, ficha técnica, insumos com saldo ao vivo enquanto pendente, custos para quem vê valores e as duas ações do documento, **Concluir produção** e **Cancelar produção** (sem uso ou com perda), em diálogos sem frame no Figma (decisões 7, 14 a 16 e 34).

## 2. Escopo

**Dentro do escopo:** view do detalhe nos três status, diálogo de conclusão com o Δ% ao vivo e a confirmação acima de ±20%, diálogo de cancelamento com os dois cartões, abertura do diálogo pela `query.acao` (Production 04 D3), link "Ver lançamentos".

**Fora do escopo:** impressão e etiquetas (acordo §7); "desfazer conclusão" (decisão 25).

## 3. Inventário: o que o Figma mostra

| Elemento | Nesta spec |
|----------|------------|
| Breadcrumb "Início › Produção › Ordem de Produção › Molho de Tomate Rústico" | "Início › Produções › Ordem de Produção" (título estático da rota, como o detalhe do insumo) |
| "Impressora: Conectado" e rodapé "HARDWARE CONECTADO: TP-80 TH" / "RISTOAPP PRODUCTION ENGINE V2.1.2" | Sobras de design (acordo §7) |
| "← Voltar para #OP-2026-084" | "Voltar para Produções" (a OP é a própria página, decisão 2) |
| Título "Molho de Tomate Rústico" | `h1` com o nome copiado da ficha e o `OrderStatusBadge` ao lado (decisão 30) |
| "Parte da #OP-2026-084" · "Criado em: 24/04/2026" | "OP-2026-084 · Aberta em 24/04/2026 14:32 por {autor}"; pendente com "aberta há…"; fechada com "Concluída/Cancelada em … por …" |
| Card "RENDIMENTO ESPERADO 15.0 L" / "5× a ficha base de 3,0 L" | "Rendimento esperado 15 L" / "Rendimento da ficha: 3 L" (sem bateladas, decisão 12). Concluída: "Rendido 12 L" e "−20,00% do previsto", com o selo "Rendimento baixo" quando for o caso |
| Card "FICHA TÉCNICA" "REC-001 · Molho de Tomate Rústico" com "Abrir ficha técnica" e ícone de link externo | Mantido; link para a rota `ficha-tecnica` (todos os papéis leem a ficha) |
| Cartão "Insumos da produção" / "6 insumos para este lote" | "{n} insumos desta produção" |
| Colunas "INSUMO", "QTD. NECESSÁRIA", "SALDO EM ESTOQUE", "STATUS ESTOQUE"; selos "DISPONÍVEL" | Mantidas na pendente, com `StockStatusBadge` (Production 05); fechada: §9.3 |
| Rodapé "Todos os insumos têm saldo suficiente para este lote." / "ESTOQUE OK" | "…para esta produção."; com falta, "Há {n} insumo(s) com saldo insuficiente…" / "ATENÇÃO NECESSÁRIA", como a prévia |
| Botões "× Cancelar produção" (contorno vermelho) e "✓ Concluir produção" | Mantidos, só na pendente |
| Pontos decimais ("45.0 kg", "0.75 kg") | Vírgula e sem zeros à direita (V8) |

As tabelas seguem os frames (a de insumos do `480-868`, com as colunas da OP fechada na §9.3). Sem frame: card de custos, informação do cancelamento e os dois diálogos (decisão 7). Layout proposto nas §9.4 a §9.6, com os componentes base já usados no app.

## 4. Estrutura de arquivos

```
frontend/src/features/production/
├── service.ts                          # ALTERAR — getOrder, completeOrder, cancelOrder
├── schemas/order.schema.ts             # ALTERAR — orderSchema (detalhe), closedOrderSchema
├── schemas/closing-form.schema.ts      # CRIAR — formulários de conclusão e cancelamento
├── composables/
│   ├── useOrder.ts                     # CRIAR — GET /orders/{id}; 404 como "não encontrada"
│   └── useCloseOrder.ts                # CRIAR — concluir e cancelar, tradução dos erros
├── components/
│   ├── OrderHeader.vue                 # CRIAR — título, status, código, datas e autor
│   ├── OrderYieldCard.vue · OrderRecipeCard.vue · OrderCostCard.vue · OrderCancellationInfo.vue
│   ├── OrderItemsTable.vue             # CRIAR — insumos (pendente e fechada)
│   ├── CompleteOrderDialog.vue         # CRIAR — §9.5
│   └── CancelOrderDialog.vue           # CRIAR — §9.6
└── views/OrderDetailView.vue           # ALTERAR — troca a tela provisória
```

Testes ao lado; story `OrderDetailView.stories.ts` com pendente (ok e com falta), concluída (admin e cozinheiro) e cancelada (sem uso e com perda).

## 5. Rota e navegação

Rota `producao-ordem` (Production 04), `props.orderId`. `query.acao=concluir|cancelar` abre o diálogo quando a OP está pendente e sai da URL (`replace`). "Abrir ficha técnica" → `ficha-tecnica` (`params.recipeId`). "Ver lançamentos" (admin e estoquista, OP fechada com lançamentos, decisão 37) → `movimentacoes` com `busca` = código, `periodo=personalizado`, `de` e `ate` = dia do fechamento (os filtros da Transactions 05).

## 6. Contrato consumido

| Rota | Uso | Spec |
|------|-----|------|
| `GET /production/orders/{order_id}` | Detalhe | Production 03 §5 |
| `POST /production/orders/{order_id}/completion` | Concluir | Production 02 §4 |
| `POST /production/orders/{order_id}/cancellation` | Cancelar sem uso ou registrar perda | Production 02 §4 |

## 7. Schemas

- `orderSchema`: `OrderOut` da Production 03 §5 (estende o item da lista com `recipe_yield_quantity`, `output_item`, `closed_at`, `closed_by_name`, `loss_category`, `justification`, `items` e os valores em R$ anuláveis).
- `closedOrderSchema`: `ClosedOrderOut` da Production 02 §5.
- `completeFormSchema`: `actualQuantity` decimal > 0, até 3 casas, até 999999,999.
- `cancelFormSchema`: `kind` obrigatório (`unused` · `loss`); `category` obrigatória quando `loss` (`burn` · `contamination` · `weighing_error` · `other`); `justification` de 10 a 400 caracteres depois de tirar os espaços, mensagem "Escreva ao menos 10 caracteres." (mesma regra do backend, Production 02 D3).

## 8. Dados

- `useOrder(orderId)`: chave `productionKeys.order(id)`; `404` → `notFound`. O saldo dos insumos se atualiza ao voltar o foco da janela (padrão do TanStack Query), sem consulta periódica.
- `useCloseOrder`: depois de concluir ou cancelar, invalida `['production']` e `['inventory']` e mostra o aviso na página.
- Δ% ao vivo no diálogo: `(rendido − previsto) ÷ previsto × 100`, arredondado em 2 casas antes de comparar com 20 (−3 ÷ 15 dá exatamente −20,00 e não pede confirmação). O valor gravado é o da API.
- `ROLE_LABELS`, `LOSS_CATEGORY_LABELS` ("Queima", "Contaminação", "Erro de Pesagem", "Outro") e `CANCEL_KIND_LABELS` ("Insumos não usados", "Houve perda") em `constants.ts`.

## 9. Componentes

### 9.1. Página — `OrderDetailView.vue`

Voltar; `OrderHeader`; aviso (`BaseAlert`, 6 s); linha com `OrderYieldCard` e `OrderRecipeCard`; `OrderCostCard` (admin e estoquista, fechada); `OrderCancellationInfo` (cancelada); `OrderItemsTable`; rodapé de ações (pendente). Estados: esqueleto ao carregar; `404` → `BaseEmptyState` "Ordem de produção não encontrada." com "Voltar para Produções"; erro → "Não foi possível carregar a ordem de produção." com "Tentar de novo".

### 9.2. Cabeçalho e cards

- `OrderHeader`: nome, `OrderStatusBadge` (com os selos da Production 04), linha "OP-2026-084 · Aberta em {data e hora} por {autor}" e, na pendente, "aberta há…"; fechada: "Concluída em {data e hora} por {nome}" ou "Cancelada em …".
- `OrderYieldCard`: pendente e cancelada → "Rendimento esperado" {previsto} e "Rendimento da ficha: {ficha}"; concluída → "Rendido" {rendido}, "Previsto: {previsto}" e o Δ% ("−20,00% do previsto"), âmbar quando `low_yield`.
- `OrderRecipeCard`: "Ficha técnica", "{REC-001} · {nome}", link "Abrir ficha técnica".

### 9.3. Insumos — `OrderItemsTable.vue`

**Layout do Figma:** cartão e tabela "Insumos da produção" do frame `480-868`, nos três status. Na OP fechada, a mesma tabela troca as colunas de saldo e status pelas da tabela abaixo; o cartão, o cabeçalho e o rodapé continuam os do frame.

| Situação | Colunas | Rodapé |
|----------|---------|--------|
| Pendente | Insumo · Qtd. necessária · Saldo em estoque · Status | Como a prévia da Production 05, com "saldo" no lugar de "saldo livre" |
| Concluída ou cancelada com perda | Insumo · Qtd. baixada · Valor (admin e estoquista: `posted_total_value` e `posted_unit_cost` por unidade) | "Ver lançamentos" (admin e estoquista) |
| Cancelada sem uso | Insumo · Qtd. reservada | "A reserva foi liberada. Nenhum insumo foi baixado." |

Insumo inativo ou semi-preparado com os selos da prévia. Saldo vermelho quando o status não é "Disponível".

### 9.4. Custos — `OrderCostCard.vue` (admin e estoquista)

Concluída: "Custo real" `real_cost` e `real_unit_cost` por unidade ("R$ 397,57" · "R$ 26,50 / L"); "Custo teórico da ficha" `theoretical_cost` e `theoretical_unit_cost`, com a nota "Só insumos, sem mão de obra." (decisão 22) e, com `theoretical_missing_cost`, "Algum insumo da ficha está sem custo registrado." Cancelada com perda: "Valor da perda" `loss_cost`. Cozinheiro: o card não aparece (a API manda `null`).

`OrderCancellationInfo`: "Cancelamento" com o tipo ("Insumos não usados" ou "Houve perda · {categoria}") e a justificativa.

### 9.5. Concluir — `CompleteOrderDialog.vue`

`BaseDialog` `md`, título "Concluir produção", descrição "{nome} · {código}".

- Campo "Rendimento real" (`BaseDecimalInput`, `places=3`, sufixo da unidade, foco ao abrir), com "Previsto: 15 L" ao lado e "Desvio: −20,00%" ao vivo abaixo.
- Texto: "Os insumos saem do estoque e {nome do semi-preparado} entra com o rendimento informado. A ordem não pode ser editada depois."
- \|Δ%\| > 20: aviso amarelo (padrão do aviso do modal de movimentação) "O rendimento está {x}% {abaixo|acima} do previsto. Confira o valor antes de concluir." e o botão muda para "Concluir mesmo assim" (decisão 14).
- Botões "Voltar" e "Concluir produção". Enviando: carregando, sem fechar por Esc.

### 9.6. Cancelar — `CancelOrderDialog.vue`

`BaseDialog` `md`, título "Cancelar produção", descrição "{nome} · {código}".

- `BaseOptionCardGroup` com dois cartões, nenhum marcado de início (D1): **"Insumos não usados"** — "Os insumos não saíram da despensa. A reserva é liberada e nada é lançado no estoque." · **"Houve perda"** — "Os insumos foram usados e perdidos. Eles saem do estoque como perda e não voltam para a despensa."
- "Houve perda": `BaseSelect` "Motivo da perda" (Queima, Contaminação, Erro de Pesagem, Outro).
- `BaseTextarea` "Justificativa" com contador (`maxlength=400`), nos dois casos.
- Botões "Voltar" e "Cancelar produção" (sem uso) ou "Registrar perda" (perda, tom de perigo).

## 10. Ações e erros

| Situação | Tela |
|----------|------|
| Concluir com sucesso | Diálogo fecha; aviso "Produção concluída."; a página mostra a OP concluída |
| Cancelar sem uso / registrar perda com sucesso | "Produção cancelada. A reserva foi liberada." / "Perda registrada." |
| `409 INSUFFICIENT_STOCK` | Alerta no diálogo com a mensagem e as linhas de `details`; o detalhe recarrega (os saldos mudaram) |
| `409 ORDER_NOT_PENDING` | Diálogo fecha; aviso com a mensagem da API; a página recarrega e mostra o status atual |
| `404 ORDER_NOT_FOUND` | Estado de não encontrada |
| `422` de validação | Mensagem no campo (`actual_quantity`, `justification`, `category`) |

"Concluir produção" na página fica desabilitado, com a dica "Há insumos com saldo insuficiente.", quando algum insumo não está "Disponível": a API recusaria (decisão 14).

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Nenhum cartão marcado no cancelamento | O sistema não sabe se os insumos saíram (documento §2.3); a escolha tem de ser consciente |
| D2 | Δ% arredondado em 2 casas antes de comparar com 20 | Evita pedir confirmação em −20,00% por erro de ponto flutuante; a regra do selo é estritamente abaixo de −20 (Production 03 D4) |
| D3 | "Ver lançamentos" leva às Movimentações filtradas pelo código e pelo dia do fechamento | A busca já acha pelo código (Transactions 11); o filtro de período padrão é "hoje" e esconderia lançamentos de outro dia |
| D4 | Card de custos só para admin e estoquista, e só na OP fechada | Decisão 26; a pendente ainda não tem custo real |
| D5 | Concluir desabilitado com falta | Mesma regra da API, sem uma ida e volta para ouvir o `409` |

## 12. Critérios de aceite

- [ ] Detalhe conforme a §3, conferido lado a lado com o frame `480-868` a 1280 px (skill `design` §3), divergências justificadas; layouts sem frame da §9 aprovados na revisão.
- [ ] Pendente: insumos com saldo e status; concluir e cancelar pelos diálogos e pela `query.acao`.
- [ ] Concluída: rendido, Δ%, selo, custos (admin e estoquista) e lançamentos por insumo; cozinheiro sem R$.
- [ ] Cancelada: tipo, categoria, justificativa e valor da perda.
- [ ] Erros da §10 nos lugares certos.
- [ ] Casos da §13, `vue-tsc`, `lint`, suíte do frontend e story sem violações do axe.
- [ ] Fim da série: verificação final do roteiro (V1 a V8) com a skill `verify`.

## 13. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `order.schema.test.ts` | Detalhe pendente, concluído (admin e cozinheiro) e cancelado com perda | Aceitos |
| 02 | `closing-form.schema.test.ts` | Perda sem categoria; justificativa "   curta   "; com 401 caracteres | Recusados com as mensagens da §7 |
| 03 | `OrderItemsTable.test.ts` | Pendente com Tomate parcial | Saldo em vermelho, "Parcial", rodapé de atenção |
| 04 | idem | Concluída como admin e como cozinheiro | "Qtd. baixada" e "Valor"; sem "Valor" para o cozinheiro |
| 05 | idem | Cancelada sem uso | "Qtd. reservada" e o texto da reserva liberada |
| 06 | `OrderYieldCard.test.ts` | Concluída com 10,5 L de 15 L (Δ −30,00%, `low_yield`); com 12 L (Δ −20,00%) | "Rendido 10,5 L" e "−30,00% do previsto" em âmbar; "−20,00% do previsto" sem âmbar |
| 07 | `CompleteOrderDialog.test.ts` | Previsto 15, digita 12 | "Desvio: −20,00%"; sem aviso; botão "Concluir produção" |
| 08 | idem | Digita 11 | Aviso "…26,67% abaixo do previsto…"; botão "Concluir mesmo assim" |
| 09 | idem | Digita 19 | Aviso "…26,67% acima do previsto…" |
| 10 | idem | `409 INSUFFICIENT_STOCK` | Alerta com as linhas; detalhe recarregado |
| 11 | `CancelOrderDialog.test.ts` | Sem cartão escolhido | Confirmar desabilitado |
| 12 | idem | "Houve perda" | Select de motivo visível; botão "Registrar perda"; corpo `{ kind: 'loss', category, justification }` |
| 13 | idem | "Insumos não usados" | Sem select; botão "Cancelar produção"; corpo `{ kind: 'unused', justification }` |
| 14 | `OrderDetailView.test.ts` | `?acao=concluir` numa pendente | Diálogo aberto; `acao` sai da URL |
| 15 | idem | `?acao=cancelar` numa concluída | Nenhum diálogo |
| 16 | idem | `409 ORDER_NOT_PENDING` ao concluir | Diálogo fecha; aviso; página recarregada |
| 17 | idem | Pendente com insumo em falta | "Concluir produção" desabilitado com a dica |
| 18 | idem | Concluída, admin | "Ver lançamentos" com `busca`, `periodo=personalizado`, `de` e `ate` do dia do fechamento; cozinheiro sem o link |
| 19 | idem | `404` | "Ordem de produção não encontrada." |
