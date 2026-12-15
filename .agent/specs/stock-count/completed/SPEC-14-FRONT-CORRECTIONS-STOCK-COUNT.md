# Stock-Count 14 — Correções do usuário nas telas de contagem (2026-11-26)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-26) |
| Camada       | Frontend (Vue 3 + TypeScript) e backend do próprio módulo (sem migração) |
| Dependências | [Stock-Count 06](./SPEC-06-REVIEW-VALIDATION-STOCK-COUNT.md) (eventos e lotes), [Stock-Count 07](./SPEC-07-FRONT-BASE-OVERVIEW-STOCK-COUNT.md) a [Stock-Count 13](./SPEC-13-FRONT-RESPONSIVE-STOCK-COUNT.md), [Transactions 19](../../transactions/completed/SPEC-19-FRONT-ADJUSTMENT-LINK-TRANSACTIONS.md) |
| Bloqueia     | — |
| Referência   | Lista de correções do usuário de 2026-11-26 (itens 1 a 8; do item 8 só a barra de filtros da Medição, por decisão do usuário, com a referência [Figma B2](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb?node-id=1280-1190) (seção "Correção — Medição (3 opções)" `1274:1190`, frame `1280:1190`, anotação `1280:2212`)); [acordo](../../../docs/stock-count/ACORDO.md) decisões 3, 5, 13, 14, 17, 29, 33 e 35 |

> **Resultado (2026-11-26):** critérios 1 a 9 atendidos (o 9, item 8, acrescentado depois, a pedido do usuário); verificação no navegador no [relatório](../../../docs/stock-count/archive/VERIFICACAO-V1-V16.md), "Correções de 2026-11-26". Observação fora do escopo: a seta do teclado não troca o cartão de opção no navegador, nem no da ficha técnica (componente compartilhado, §7 decisão 9).

---

## 1. Objetivo

Aplicar as sete correções que o usuário pediu depois de usar as telas de Contagens: troca de responsável visível no histórico, lotes esgotados fora da tabela, ajuste de estoque sem sair da tela, acuracidade com cor por faixa, "Contagens" no lugar de "Execuções" (e a aba antes de Rotinas), botões de adicionar que não competem com o de concluir e a modalidade em cartões de opção como na ficha técnica.

## 2. Escopo

**Dentro do escopo:** os itens 1 a 7 da §6.

**Fora do escopo**
- Do item 8, tudo além da barra de filtros: o botão "Recolher grupos", as linhas de grupo recolhíveis e a Medição inteira numa tela (decisão do usuário). A organização por grupo, o cartão de cada item, a rota e a API ficam como estão.
- Mudar rotas do frontend (`/contagem/execucoes/...`), rotas da API, tabelas, eventos e identificadores (`execution`): continuam como estão (§7, decisão 5).
- Os botões de criação dos cabeçalhos ("Nova rotina", "Nova contagem", "Novo grupo"): são a ação principal da tela de lista.
- Migração, dependência nova e contrato de outro módulo.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/services/executions.py` | alterar | Item 1: o evento `started` guarda `responsible` (nome) em `details` |
| `backend/src/modules/stock_count/services/review.py` | alterar | Item 2: `list_lots` lê só os lotes com saldo (válido, vencendo e vencido), sem os esgotados |
| `backend/tests/modules/stock_count/...` | alterar | Casos 1 a 3 |
| `frontend/src/features/stock-count/utils.ts` | alterar | Item 1: textos dos eventos `started` e `assigned`; item 4: `accuracyBand` |
| `frontend/src/features/stock-count/constants.ts` | alterar | Item 4: faixas e classes de cor; item 5: rótulos |
| `components/EventTimeline.vue` | alterar | Item 1: título e descrição genéricos (servem a qualquer situação) |
| `views/ExecutionProgressView.vue`, `views/ReviewView.vue` | alterar | Item 1: trilha "Histórico da contagem" também no progresso e na conferência; item 3 (resultado só) |
| `frontend/src/shared/composables/useStockAdjustment.ts` (+ teste) | criar | Item 3: ponte do painel de ajuste (`useStockAdjustment`, `requestStockAdjustment`, `registerStockAdjustmentHost`), só o contrato |
| `frontend/src/features/movements/components/StockAdjustmentHost.vue` (+ teste) | criar | Item 3: monta o `MovementDrawer` de sempre com o preset de ajuste pedido pela ponte |
| `frontend/src/App.vue`, `frontend/src/App.test.ts` | alterar | Item 3: monta o host uma vez, com sessão e fora da área do dispositivo; o teste ganha o `VueQueryPlugin` |
| `frontend/src/shared/composables/README.md`, `frontend/src/features/movements/README.md`, `frontend/src/features/stock-count/README.md` | alterar | Novos arquivos e a dependência pela ponte |
| `views/ResultView.vue`, `components/AdjustStockButton.vue`, `components/ResultTable.vue`, `composables/useAdjustStock.ts` (criar, + teste) | alterar | Item 3: "Ajustar estoque" é um botão (`BaseButton`/`BaseIconButton`) que pede o painel; a tela confirma "Ajuste de X registrado." |
| `components/AccuracyValue.vue` | criar | Item 4: o número com a cor da faixa e o nome da faixa para leitor de tela |
| `components/ResultSummaryCards.vue`, `ReadOnlySummaryCards.vue`, `ValidateDialog.vue`, `RoutineHistoryTable.vue` | alterar | Item 4: cor por faixa |
| `components/ExecutionsTable.vue`, `RoutineHistoryTable.vue`, `RoutineFormFields.vue`, `views/StockCountView.vue`, `views/RoutineDetailView.vue`, `schemas/filters.schema.ts` | alterar | Item 5: textos e ordem das abas |
| `components/OrderedItemsList.vue` | alterar | Item 6: "Adicionar insumos" em `secondary` |
| `views/MeasureView.vue` (+ teste) | alterar | Item 8: abas e busca no topo do cartão dos itens; a busca ocupa o resto da linha |
| `components/RoutineFormFields.vue`, `CountSettingsFields.vue`, `CorrectionDialog.vue`, `components/ModalityCards.vue` (criar, + teste) | alterar | Item 7: modalidade em `BaseOptionCardGroup`; `MODALITY_OPTIONS` sai de `constants.ts` |
| `.agent/docs/transactions/CHANGELOG.md`, `.agent/docs/components/CHANGELOG.md` | alterar | O host em `movements` e a ponte em `shared/composables` |
| Testes ao lado de cada arquivo | alterar | Casos da §10 |
| `.agent/docs/stock-count/ACORDO.md` | alterar | Revisão das decisões 3, 14 e 32 e o glossário de "Contagem" |
| Specs concluídas 06, 07, 08, 09, 10, 11, 12 e Transactions 19 | alterar | Notas de revisão (§8) |
| `.agent/docs/stock-count/VERIFICACAO-V1-V16.md` | alterar | Subseção "Correções de 2026-11-26" |

## 4. Contrato da API

- **`GET /executions/{id}/events`:** sem mudança de forma. O `details` do evento `started` passa a trazer `responsible` (texto, nome de quem conta quando a contagem inicia). Eventos antigos não têm a chave; a tela trata a ausência.
- **`GET /executions/{id}/items/{item_id}/lots`:** sem mudança de forma. Deixa de devolver lotes com `status = "depleted"` (saldo zero). Continua só leitura e só para semi-preparado.
- **Item 3:** nenhum endpoint novo. O ajuste é o `POST /inventory/movements` de Movimentações, com as permissões de hoje (admin e estoquista).

## 5. Schemas

Nenhum schema novo de resposta. Item 4 usa o `accuracy` que já vem no resumo e no histórico.

## 6. Especificação por item

### 6.1. Item 1 — Troca de responsável no histórico

**Diagnóstico.** O backend já grava `assigned` (`from`, `to`, autor e hora) ao atribuir, assumir e pedir recontagem com outro responsável, e o `GET .../events` devolve. A tela só mostra a trilha no **resultado** (a partir do envio): no progresso e na conferência, onde a troca acontece, não há histórico nenhum, e a trilha não diz quem era o responsável no início.

**Mudança**
1. A trilha "Histórico da contagem" (`EventTimeline`) aparece também no **progresso** (todas as situações) e na **conferência** (admin), abaixo do conteúdo, com a mesma leitura (`useExecutionEvents`). As ações já invalidam `['stock-count']`, então a trilha relê depois de atribuir, assumir, recontar, enviar e cancelar.
2. Evento `assigned`: título "Responsável alterado"; detalhe "De {from} para {to}."; a linha já mostra a hora e quem fez a troca (`actor_name`).
3. Evento `started`: o backend grava `details.responsible`; o detalhe vira "{origem}, modalidade {cega|aberta}. Responsável: {nome}." (sem a chave, como hoje).

### 6.2. Item 2 — Lotes esgotados fora da tabela

**Interpretação adotada:** "lotes acabados" são os lotes **esgotados** (saldo zero, `status = depleted` no Inventory). A faixa "Lotes de X" que abre sob a linha do semi-preparado (`ItemLotsRow`, na tabela da conferência e do resultado) listava todos os lotes do insumo, inclusive os esgotados, com "0,000". O próprio texto vazio da faixa já diz "Nenhum lote com saldo." Lotes vencidos com saldo continuam (ainda estão no estoque físico).

**Mudança:** no backend, `review.list_lots` lê os lotes do insumo por situação (`valid`, `expiring`, `expired`), cada uma com o limite de 100 de hoje, e devolve na ordem PVPS do Inventory (validade, produção, código). Filtrar no backend evita que lotes esgotados (que nunca são apagados e se acumulam) tomem a página. Sem mudança no `public.py` do Inventory (o `ListLotsQuery` já aceita `status`).

### 6.3. Item 3 — "Ajustar estoque" sem mudar de rota

**Decisão de arquitetura (aprovada pelo usuário em 2026-11-26, opção A de quatro):** ponte em `shared/composables/useStockAdjustment.ts` (contrato sem regra de negócio, como a ponte de sessão da Spec 09 §3.1); o host `features/movements/components/StockAdjustmentHost.vue` monta o `MovementDrawer` de sempre com o preset; o `App.vue` (composição) monta o host uma vez, com sessão e fora da área do dispositivo. `stock-count` só usa a ponte e não importa `movements`. O painel é o lateral "Nova Movimentação", por cima do resultado (não um diálogo central). Descartadas: exceção na regra para importar o `MovementDrawer` (B), levar o painel para `shared/` (C) e um formulário próprio (D).

Contrato da ponte:
- `requestStockAdjustment({ itemId, direction, quantity, reason })` → `Promise<{ status: 'created' | 'cancelled' | 'unavailable' }>`; um pedido aberto é cancelado por outro; sem host, `unavailable`.
- `useStockAdjustment()` → `{ available, request }`: o botão só aparece com `available`.
- `registerStockAdjustmentHost()` → `{ pending, settle, unregister }`, só para o host; ao sair o último host, o pedido aberto é cancelado.
- O host responde `cancelled` para o cozinheiro (mesma regra do botão de Movimentações).

Comportamento esperado (vale para qualquer opção):
- No resultado de contagem **Concluída** (decisão 14), "Ajustar estoque" abre, **na própria tela**, o painel "Nova Movimentação" de Movimentações, já preenchido como no atalho da Transactions 19 (Ajuste, insumo, sentido, quantidade = |diferença| e motivo "Contagem CT-NNNN").
- Nada é gravado ao abrir. Ao confirmar, o painel grava pelo `POST /inventory/movements` de sempre, fecha e a tela mostra "Ajuste de {insumo} registrado." O usuário continua no resultado e faz o próximo ajuste.
- A contagem concluída não muda (esperado, físico e diferença continuam os da validação). O resultado não mostra saldo atual, então nada da tabela relê; o painel lê o saldo atual do insumo a cada abertura.
- O atalho por URL (`/movimentacoes?novo=ajuste&...`) continua funcionando em Movimentações.
- Permissões: as do ajuste manual (admin e estoquista).

### 6.4. Item 4 — Acuracidade com cor por faixa

| Faixa | Cor (token) | Contraste no branco |
|-------|-------------|---------------------|
| ≥ 98% | `text-success-text` (verde, `#065f46`) | 8,4:1 |
| ≥ 95% e < 98% | `text-amber` (âmbar, `#b45309`) | 5,0:1 |
| ≥ 90% e < 95% | `text-danger` (vermelho, `#dc2626`) | 4,8:1 |
| < 90% | `text-danger-text` (vermelho escuro, `#991b1b`) | 8,3:1 |
| sem valor ("—") | `text-text` | — |

- `accuracyBand(accuracy)` em `utils.ts` devolve a faixa; as classes ficam em `constants.ts`. Só tokens do `style.css` (não há laranja no sistema: a faixa de 90 a 95 usa o vermelho claro e a de baixo o escuro).
- O número continua (a cor nunca é a única informação) e o nome da faixa vai num texto só para leitor de tela ("Acuracidade boa", "atenção", "baixa", "crítica").
- Onde: cartão "Acuracidade" do resultado e da conferência (admin), cartão do estoquista, diálogo "Validar contagem" e coluna "Acurácia" do histórico da rotina (tabela e cartão). A Visão Geral não mostra acuracidade.

### 6.5. Item 5 — "Contagens" no lugar de "Execuções" e a aba antes de Rotinas

- Todo texto de tela com "Execução/Execuções/execução/execuções" passa a "Contagem/Contagens/contagem/contagens": aba e título oculto da Visão Geral, coluna "Contagem / Origem", legenda e estados vazios da tabela, descrição do cabeçalho ("acompanhe as contagens"), "Histórico de contagens" da rotina, o rodapé de paginação ("N contagens"), a dica do responsável padrão ("Pode ser trocado em cada contagem"). As mensagens da API do módulo já dizem "contagem".
- Abas da Visão Geral: **Contagens, depois Rotinas**. A aba padrão acompanha a primeira: `/contagem` sem `aba` abre Contagens; `aba=rotinas` abre Rotinas. A palavra da URL da aba Contagens passa a `contagens` (texto visível na barra de endereço); `aba=execucoes` (links antigos) cai no padrão, que é a mesma aba.
- Colisão de nomes: o menu lateral diz "Contagem" (o módulo) e o título da página "Contagem"; a aba "Contagens 12" lista as contagens. Fica claro pelo número e pela posição; nenhum texto novo.

### 6.6. Item 6 — Botões de adicionar

- No formulário do grupo, "Adicionar insumos" (cabeçalho da lista e estado vazio) usava o botão primário, da mesma cor de "Salvar grupo". Passa a `variant="secondary"` (contorno neutro com o ícone), padrão do sistema para ação de apoio.
- A rotina já usa `variant="dashed"` em "Adicionar grupo" (UI 17); fica. Os botões dentro dos diálogos ("Adicionar 3 insumos") são a ação de concluir **do diálogo** e continuam primários.
- Resultado: um único botão primário por tela, o que conclui.

### 6.7. Item 7 — Modalidade em cartões de opção

- Componente da feature `ModalityCards.vue` sobre `BaseOptionCardGroup` e `BaseOptionCard` de `shared/components` (os mesmos da escolha "Prato Final / Sub-receita" da ficha técnica: `tone="brand"`, `emphasis="strong"`, duas colunas).
- Cartões: **Contagem cega** (ícone `EyeOff`, "Quem conta não vê saldo, custo nem diferença.") e **Contagem aberta** (ícone `Eye`, "O saldo esperado aparece durante a contagem.").
- Props: `disabled` (todos os cartões desabilitados: focáveis e nunca selecionados, o padrão do `BaseOptionCard`) e `legend`.
- Usado na rotina (criar e editar, com a trava da decisão 35 e o aviso "Modalidade travada..."), na avulsa (travada em cega para o estoquista) e na contagem corretiva.

### 6.8. Item 8 — Barra de filtros da Medição (opção B2)

Referência: [Figma B2](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb?node-id=1280-1190) (seção "Correção — Medição (3 opções)" `1274:1190`, frame `1280:1190`, anotação `1280:2212`). Só a barra de filtros; o resto da Medição não muda.
- As abas "Todos (N) | Pendentes (N) | Contados (N)" (`BaseSegmentedControl` no tom neutro da B2: trilho cinza, aba escolhida em branco; contadores entre parênteses) e a busca (`BaseInput`) ficam **juntas, no topo de um mesmo cartão** (`data-part="items-card"`), com uma borda embaixo; os itens (os mesmos `MeasureItemCard`, o rodapé de página e os estados vazios, agora `h3`) vêm dentro do cartão, sob a barra.
- A busca ocupa **todo o espaço restante da linha** depois das abas (`w-full min-w-0 md:flex-1`) de 768 px para cima; no celular, as abas (que rolam de lado) ficam em cima e a busca embaixo, na largura toda.
- Sem "Recolher grupos", sem linhas de grupo e sem mudar rota nem API. O responsivo da Stock-Count 13 (ficha recolhível, indicador de salvamento fixo no celular) não muda.

## 7. Decisões desta spec

1. **Trilha no progresso e na conferência, não um histórico novo:** a troca acontece nessas telas; reaproveitar a trilha mostra a troca onde ela é feita, sem endpoint novo.
2. **`responsible` no `started`:** sem o responsável inicial, a cadeia "de quem para quem" começa no meio. É uma chave a mais num JSON já existente, sem migração.
3. **Lotes esgotados filtrados no backend, por situação:** filtrar na tela deixaria os esgotados ocuparem os 100 da página; três leituras pelo filtro existente do Inventory não mudam o contrato de outro módulo.
4. **Faixas 98 / 95 / 90:** as propostas pelo orquestrador; só tokens existentes.
5. **Rotas e identificadores ficam `execution`/`execucoes`:** a correção é de texto de tela; trocar as rotas quebraria links e não muda o que o usuário lê. Exceção: a palavra da aba na URL, que acompanha o rótulo.
6. **`secondary` em vez de `dashed` no grupo:** o botão do grupo fica no cabeçalho da lista (o `dashed` é o botão de largura total ao fim de uma lista, como na rotina).
7. **Design superado pela correção de 2026-11-26:** onde os frames aprovados mostram "Execuções", a aba Rotinas primeiro, a modalidade em controle segmentado, "Adicionar insumos" primário ou o ajuste abrindo Movimentações, vale a correção do usuário (divergência intencional).
8. **"Ajustar estoque" como `BaseButton`/`BaseIconButton`:** deixou de ser link; com a ação de botão, os primitivos substituem o `RouterLink` estilizado à mão (achado da revisão).
9. **Teclado dos cartões de opção:** no navegador, a seta não troca o cartão escolhido na modalidade **nem no tipo da ficha técnica** (mesmo `BaseOptionCardGroup`); o teste do componente simula a seta no jsdom. Fica como achado do componente compartilhado, fora do escopo, registrado no relatório.

## 8. Ajustes em outras specs

| Spec | Revisão |
|------|---------|
| Stock-Count 06 | Lotes sem os esgotados; `started` com `responsible` |
| Stock-Count 07 | Abas Contagens e Rotinas, aba padrão, textos |
| Stock-Count 08 | "Adicionar insumos" secundário |
| Stock-Count 09 | Modalidade em cartões; "Histórico de contagens"; acuracidade com cor |
| Stock-Count 10 | Trilha no progresso |
| Stock-Count 11 | Trilha na conferência; acuracidade com cor; lotes sem esgotados |
| Stock-Count 12 | "Ajustar estoque" na própria tela; acuracidade com cor; textos da trilha |
| Transactions 19 | O resultado da contagem abre o painel na própria tela; o atalho por URL continua |

## 9. Critérios de aceite

- [x] 1. Depois de atribuir, assumir ou recontar com outro responsável, o progresso, a conferência e o resultado mostram "Responsável alterado · {quem fez}" com "De X para Y." e a hora; "Contagem iniciada" diz o responsável inicial.
- [x] 2. Um semi-preparado com um lote esgotado e um com saldo mostra só o lote com saldo na faixa de lotes da conferência e do resultado; pela API, `GET .../lots` não traz `depleted`.
- [x] 3. No resultado concluído, "Ajustar estoque" abre o painel preenchido sem mudar a URL; `stock_movements` só ganha uma linha ao confirmar; depois de confirmar, o painel fecha, aparece a confirmação e a tela continua no resultado; o atalho por URL continua abrindo o painel em Movimentações.
- [x] 4. A acuracidade tem a cor da faixa (§6.4) nos cartões, no diálogo de validar e no histórico da rotina, com o número e o nome da faixa para leitor de tela.
- [x] 5. Nenhum texto de tela do módulo diz "execução"; a Visão Geral abre na aba Contagens, que vem antes de Rotinas.
- [x] 6. O formulário do grupo tem um único botão primário ("Salvar grupo"/"Criar grupo").
- [x] 7. A modalidade aparece em dois cartões (rotina, avulsa, corretiva), com teclado e foco do `BaseOptionCardGroup`; travada depois da primeira contagem na rotina e para o estoquista na avulsa.
- [x] 8. Testes da §10 passando; suítes inteiras do backend e do frontend, `vue-tsc` e lint sem erros.
- [x] 9. Na Medição, as abas e a busca ficam no topo do mesmo cartão dos itens, a busca ocupa o espaço restante da linha em 1280, 768 e 390 px (no celular, embaixo das abas, na largura toda) e as abas e a busca continuam filtrando; sem regressão do responsivo da Stock-Count 13.

## 10. Casos de teste

**Backend (`tests/modules/stock_count/`)**
1. O evento `started` traz `details.responsible` com o nome do responsável.
2. `GET .../lots` de um semi-preparado com um lote esgotado e dois com saldo devolve só os dois, na ordem de validade.
3. Lote vencido com saldo continua na lista.

**`utils.test.ts`**
4. `eventText` do `assigned`: "De Bruna para Davi."; do `started` com e sem `responsible`.
5. `accuracyBand`: 100 e 98 → boa; 97,9 e 95 → atenção; 94,9 e 90 → baixa; 89,9 → crítica; `null` → nenhuma.

**Componentes e telas**
6. `ResultSummaryCards`/`ReadOnlySummaryCards`: o número da acuracidade tem a classe da faixa e o texto oculto.
7. `RoutineHistoryTable`: a célula de acurácia tem a classe da faixa; título "Nenhuma contagem ainda".
8. `ExecutionProgressView`: mostra "Histórico da contagem" com "Responsável alterado".
9. `ReviewView`: mostra a trilha.
10. `StockCountView`: a primeira aba é "Contagens" e é a padrão; sem "Execuç" no texto.
11. `filters.schema`: sem `aba` → `executions`; `aba=rotinas` → `routines`; a aba Contagens não escreve `aba`; a de Rotinas escreve `aba=rotinas`.
12. `OrderedItemsList`: "Adicionar insumos" não é primário.
13. `ModalityCards`: dois `radio`, escolher "Contagem aberta" emite `open`; desabilitado não muda.
14. `RoutineFormFields`/`CountSettingsFields`/`CorrectionDialog`: a modalidade é um `radiogroup` com os dois cartões; travada com os cartões desabilitados.
15. Item 3: `shared/composables/useStockAdjustment.test.ts` (sem host, com host, pedido trocado e host saindo), `features/movements/components/StockAdjustmentHost.test.ts` (abre preenchido, `created`, `cancelled`, cozinheiro), `composables/useAdjustStock.test.ts` (aviso só depois da gravação), `views/ResultView.test.ts` (abre sem mudar a URL, nenhuma escrita, aviso e permanência), `components/ResultParts12.test.ts` e `ResultTable.test.ts` (botão e emissão) e `App.test.ts` (host montado só com sessão).

**`views/MeasureView.test.ts` (item 8)**
16. As abas trazem os contadores entre parênteses ("Todos (6)", "Pendentes (4)", "Contados (2)") e continuam filtrando pela URL; a busca continua filtrando (caso 39 da Stock-Count 10, atualizado).
17. Abas e busca no topo do cartão dos itens, a busca com `w-full min-w-0 md:flex-1` e o controle no tom neutro; os itens dentro do cartão, depois da barra.
18. Celular: a barra empilha (`flex-col`, `md:flex-row`), a busca na largura toda; a barra de salvamento e a ficha recolhível continuam.

> **Revisão 1 (2026-12-04), [Stock-Count 19](./SPEC-19-FRONT-LABELS-PENDINGS-STOCK-COUNT.md):** o diálogo "Validar contagem" deixou de existir: "Validar e baixar" mostra SAI, SOBRAS, INSUMOS e CORTE, sem a acuracidade. A acuracidade com cor continua nos cartões do resultado e da conferência.

> **Revisão 2 (2026-12-04), [Stock-Count 20](./SPEC-20-FRONT-RESULT-REVERSAL-STOCK-COUNT.md):** o item 3 (o "Ajustar estoque" que abria a "Nova Movimentação" na própria tela) deixou de valer: o botão, a ponte `shared/composables/useStockAdjustment.ts` e o `StockAdjustmentHost` foram apagados.

> **Revisão 3 (2026-12-07), rótulo "Estoque atual" e uma pendência (confirmação do usuário de 2026-12-07; [PROGRESSO §8.5](../../../docs/stock-count/archive/PROGRESSO-CONTAGEM-E-ETIQUETA.md), item 5):** na §6.3 (Item 3), os valores da contagem concluída, que o corpo lista como "esperado, físico e diferença", passam a ser lidos como **"Estoque atual, físico e diferença"**. O corpo não foi reescrito. **Pendência:** a frase do cartão "Contagem aberta" da §6.7 ("O saldo esperado aparece durante a contagem.") não tem redação confirmada; não foi trocada, e a troca do rótulo "Estoque atual" não a altera. "Comportamento esperado" da §6.3 é o sentido comum da palavra e não muda. Nenhuma das decisões 168 a 178 toca esta spec; o frame B2 da Referência não muda de texto por elas. "ESPERADO VENDAS" e "CONSUMO ESPERADO" não aparecem aqui.

> **Revisão 4 (2026-12-07), redação do cartão "Contagem aberta" (escolha do usuário de 2026-12-07; [PROGRESSO §8.5](../../../docs/stock-count/archive/PROGRESSO-CONTAGEM-E-ETIQUETA.md), item 5):** a frase do cartão da §6.7, que o corpo traz como "O saldo esperado aparece durante a contagem.", passa a ser **"O estoque atual aparece durante a contagem."**. O corpo não foi reescrito. Esta nota fecha a pendência da Revisão 3. O Figma não foi alterado nesta revisão: a conexão com o Figma estava indisponível na sessão, e a frase do frame precisa ser trocada lá. "ESPERADO VENDAS" e "CONSUMO ESPERADO" seguem em aberto.

> **Revisão 5 (2026-12-07), conferência de textos da série ADR-003 ([REVISOES §8.4](../../../docs/stock-count/archive/figma/REVISOES-DAS-SPECS.md), item 1):** a redação da Revisão 4 segue confirmada. Divergência encontrada e **não alterada** nesta revisão: `ModalityCards.vue` (e o teste de `ModalityCards`) ainda mostra "O saldo esperado aparece durante a contagem.", porque a troca de código não foi feita. O Figma também precisa da troca. O corpo não foi reescrito.
