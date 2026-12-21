# Stock-Count 14 — Correções do usuário nas telas de contagem (2026-11-26)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-26) |
| Camada       | Frontend (Vue 3 + TypeScript) e backend do próprio módulo (sem migração) |
| Dependências | [Stock-Count 06](./SPEC-06-REVIEW-VALIDATION-STOCK-COUNT.md) (eventos e lotes), [Stock-Count 07](./SPEC-07-FRONT-BASE-OVERVIEW-STOCK-COUNT.md) a [Stock-Count 13](./SPEC-13-FRONT-RESPONSIVE-STOCK-COUNT.md), [Transactions 19](../../transactions/completed/SPEC-19-FRONT-ADJUSTMENT-LINK-TRANSACTIONS.md) |
| Bloqueia     | — |
| Referência   | Lista de correções do usuário de 2026-11-26 (itens 1 a 8; do item 8 só a barra de filtros da Medição, com a referência [Figma B2](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb?node-id=1280-1190) (seção "Correção — Medição (3 opções)" `1274:1190`, frame `1280:1190`, anotação `1280:2212`)); [acordo](../../../docs/stock-count/ACORDO.md) decisões 3, 5, 13, 14, 17, 29, 33 e 35 |

> **Resultado (2026-11-26):** critérios 1 a 9 atendidos (o 9, item 8, acrescentado depois, a pedido do usuário); verificação no navegador no [relatório](../../../docs/stock-count/archive/VERIFICACAO-V1-V16.md), "Correções de 2026-11-26". Fora do escopo: a seta do teclado não troca o cartão de opção no navegador, nem no da ficha técnica (componente compartilhado, decisão 9).

---

## 1. Objetivo

Aplicar as correções pedidas depois de usar as telas de Contagens: troca de responsável visível no histórico, lotes esgotados fora da tabela, ajuste de estoque sem sair da tela, acuracidade com cor por faixa, "Contagens" no lugar de "Execuções" (aba antes de Rotinas), botões de adicionar que não competem com o de concluir, modalidade em cartões de opção como na ficha técnica e a barra de filtros da Medição.

## 2. Escopo

**Dentro:** os itens 1 a 8 do §6 (do 8, só a barra de filtros).

**Fora:** do item 8, "Recolher grupos", linhas de grupo recolhíveis e a Medição inteira numa tela (organização por grupo, cartão do item, rota e API ficam); mudar rotas do frontend (`/contagem/execucoes/...`), rotas da API, tabelas, eventos e identificadores (`execution`) (decisão 5); botões de criação dos cabeçalhos ("Nova rotina", "Nova contagem", "Novo grupo"); migração, dependência nova e contrato de outro módulo.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/services/executions.py` | alterar | Item 1: o evento `started` guarda `responsible` (nome) em `details` |
| `backend/src/modules/stock_count/services/review.py` | alterar | Item 2: `list_lots` lê só lotes com saldo (válido, vencendo e vencido), sem esgotados |
| `backend/tests/modules/stock_count/...` | alterar | Casos 1 a 3 |
| `frontend/src/features/stock-count/utils.ts`, `constants.ts` | alterar | Itens 1, 4 e 5: textos de `started` e `assigned`, `accuracyBand`, faixas e classes, rótulos |
| `components/EventTimeline.vue`, `views/ExecutionProgressView.vue`, `views/ReviewView.vue` | alterar | Item 1: título e descrição genéricos; trilha "Histórico da contagem" também no progresso e na conferência |
| `frontend/src/shared/composables/useStockAdjustment.ts` (+ teste) | criar | Item 3: ponte do painel de ajuste (`useStockAdjustment`, `requestStockAdjustment`, `registerStockAdjustmentHost`), só o contrato |
| `frontend/src/features/movements/components/StockAdjustmentHost.vue` (+ teste) | criar | Item 3: monta o `MovementDrawer` de sempre com o preset pedido pela ponte |
| `frontend/src/App.vue`, `App.test.ts` | alterar | Item 3: monta o host uma vez, com sessão e fora da área do dispositivo; o teste ganha o `VueQueryPlugin` |
| `frontend/src/shared/composables/README.md`, `features/movements/README.md`, `features/stock-count/README.md` | alterar | Novos arquivos e a dependência pela ponte |
| `views/ResultView.vue`, `components/AdjustStockButton.vue`, `components/ResultTable.vue`, `composables/useAdjustStock.ts` (criar, + teste) | alterar | Item 3: "Ajustar estoque" é botão (`BaseButton`/`BaseIconButton`) que pede o painel; a tela confirma "Ajuste de X registrado." |
| `components/AccuracyValue.vue` | criar | Item 4: número com a cor da faixa e nome da faixa para leitor de tela |
| `components/ResultSummaryCards.vue`, `ReadOnlySummaryCards.vue`, `ValidateDialog.vue`, `RoutineHistoryTable.vue` | alterar | Item 4: cor por faixa |
| `components/ExecutionsTable.vue`, `RoutineHistoryTable.vue`, `RoutineFormFields.vue`, `views/StockCountView.vue`, `views/RoutineDetailView.vue`, `schemas/filters.schema.ts` | alterar | Item 5: textos e ordem das abas |
| `components/OrderedItemsList.vue` | alterar | Item 6: "Adicionar insumos" em `secondary` |
| `views/MeasureView.vue` (+ teste) | alterar | Item 8: abas e busca no topo do cartão dos itens |
| `components/RoutineFormFields.vue`, `CountSettingsFields.vue`, `CorrectionDialog.vue`, `components/ModalityCards.vue` (criar, + teste) | alterar | Item 7: modalidade em `BaseOptionCardGroup`; `MODALITY_OPTIONS` sai de `constants.ts` |
| `.agent/docs/transactions/CHANGELOG.md`, `.agent/docs/components/CHANGELOG.md` | alterar | O host em `movements` e a ponte em `shared/composables` |
| `.agent/docs/stock-count/ACORDO.md`, `VERIFICACAO-V1-V16.md` | alterar | Revisão das decisões 3, 14 e 32 e glossário de "Contagem"; subseção "Correções de 2026-11-26" |
| Specs concluídas 06 a 12 e Transactions 19 | alterar | Notas de revisão (§8) |
| Testes ao lado de cada arquivo | alterar | Casos da §10 |

## 4. Contrato da API

- **`GET /executions/{id}/events`:** sem mudança de forma. O `details` do `started` passa a trazer `responsible` (nome de quem conta ao iniciar). Eventos antigos não têm a chave; a tela trata a ausência.
- **`GET /executions/{id}/items/{item_id}/lots`:** sem mudança de forma. Deixa de devolver lotes `status = "depleted"` (saldo zero). Continua só leitura e só para semi-preparado.
- **Item 3:** nenhum endpoint novo; o ajuste é o `POST /inventory/movements` de Movimentações, com as permissões de hoje (admin e estoquista).

## 5. Schemas

Nenhum schema novo de resposta. O item 4 usa o `accuracy` que já vem no resumo e no histórico.

## 6. Especificação por item

### 6.1. Item 1 — Troca de responsável no histórico

O backend já grava `assigned` (`from`, `to`, autor e hora) ao atribuir, assumir e recontar com outro responsável; a tela só mostrava a trilha no **resultado**, e ela não dizia quem era o responsável no início.
1. A trilha "Histórico da contagem" (`EventTimeline`) aparece também no **progresso** (todas as situações) e na **conferência** (admin), abaixo do conteúdo (`useExecutionEvents`); as ações já invalidam `['stock-count']`, então relê depois de atribuir, assumir, recontar, enviar e cancelar.
2. `assigned`: título "Responsável alterado"; detalhe "De {from} para {to}."; a linha mostra hora e `actor_name`.
3. `started`: detalhe "{origem}, modalidade {cega|aberta}. Responsável: {nome}." (sem a chave, como antes).

### 6.2. Item 2 — Lotes esgotados fora da tabela

"Lotes acabados" = lotes **esgotados** (saldo zero, `status = depleted`). A faixa "Lotes de X" (`ItemLotsRow`, conferência e resultado) listava todos, inclusive esgotados com "0,000" (o texto vazio já diz "Nenhum lote com saldo."). Vencidos com saldo continuam (ainda estão no estoque físico). No backend, `review.list_lots` lê os lotes por situação (`valid`, `expiring`, `expired`), cada uma com o limite de 100, e devolve na ordem PVPS do Inventory (validade, produção, código). Filtrar no backend evita que esgotados (nunca apagados, se acumulam) tomem a página. Sem mudança no `public.py` do Inventory (`ListLotsQuery` já aceita `status`).

### 6.3. Item 3 — "Ajustar estoque" sem mudar de rota

**Arquitetura (aprovada em 2026-11-26, opção A de quatro):** ponte em `shared/composables/useStockAdjustment.ts` (contrato sem regra de negócio, como a ponte de sessão da Spec 09 §3.1); o host `features/movements/components/StockAdjustmentHost.vue` monta o `MovementDrawer` de sempre com o preset; o `App.vue` monta o host uma vez, com sessão e fora da área do dispositivo. `stock-count` só usa a ponte e não importa `movements`. O painel é o lateral "Nova Movimentação", por cima do resultado. Descartadas: exceção na regra para importar o `MovementDrawer` (B), levar o painel para `shared/` (C), formulário próprio (D).

Contrato da ponte:
- `requestStockAdjustment({ itemId, direction, quantity, reason })` → `Promise<{ status: 'created' | 'cancelled' | 'unavailable' }>`; um pedido aberto é cancelado por outro; sem host, `unavailable`.
- `useStockAdjustment()` → `{ available, request }`: o botão só aparece com `available`.
- `registerStockAdjustmentHost()` → `{ pending, settle, unregister }`, só para o host; ao sair o último host, o pedido aberto é cancelado.
- O host responde `cancelled` para o cozinheiro (mesma regra do botão de Movimentações).

Comportamento: no resultado de contagem **Concluída** (decisão 14), "Ajustar estoque" abre, **na própria tela**, o painel "Nova Movimentação" preenchido como no atalho da Transactions 19 (Ajuste, insumo, sentido, quantidade = |diferença|, motivo "Contagem CT-NNNN"). Nada é gravado ao abrir; ao confirmar, o painel grava pelo `POST /inventory/movements`, fecha e a tela mostra "Ajuste de {insumo} registrado."; o usuário continua no resultado. A contagem concluída não muda; o painel lê o saldo atual do insumo a cada abertura. O atalho por URL (`/movimentacoes?novo=ajuste&...`) continua em Movimentações. Permissões: as do ajuste manual (admin e estoquista).

### 6.4. Item 4 — Acuracidade com cor por faixa

| Faixa | Cor (token) | Contraste no branco |
|-------|-------------|---------------------|
| ≥ 98% | `text-success-text` (verde, `#065f46`) | 8,4:1 |
| ≥ 95% e < 98% | `text-amber` (âmbar, `#b45309`) | 5,0:1 |
| ≥ 90% e < 95% | `text-danger` (vermelho, `#dc2626`) | 4,8:1 |
| < 90% | `text-danger-text` (vermelho escuro, `#991b1b`) | 8,3:1 |
| sem valor ("—") | `text-text` | — |

`accuracyBand(accuracy)` em `utils.ts` devolve a faixa; as classes ficam em `constants.ts`. Só tokens do `style.css` (sem laranja no sistema). O número continua (a cor nunca é a única informação) e o nome da faixa vai em texto só para leitor de tela ("Acuracidade boa", "atenção", "baixa", "crítica"). Onde: cartão "Acuracidade" do resultado e da conferência (admin), cartão do estoquista, diálogo "Validar contagem" e coluna "Acurácia" do histórico da rotina (tabela e cartão). A Visão Geral não mostra acuracidade.

### 6.5. Item 5 — "Contagens" no lugar de "Execuções"; aba antes de Rotinas

- Todo texto de tela com "Execução/Execuções/execução/execuções" passa a "Contagem/Contagens/contagem/contagens": aba e título oculto da Visão Geral, coluna "Contagem / Origem", legenda e vazios da tabela, "acompanhe as contagens", "Histórico de contagens" da rotina, rodapé "N contagens", dica do responsável padrão ("Pode ser trocado em cada contagem"). As mensagens da API já dizem "contagem".
- Abas da Visão Geral: **Contagens, depois Rotinas**; a padrão é a primeira: `/contagem` sem `aba` abre Contagens; `aba=rotinas` abre Rotinas. A palavra da aba Contagens na URL passa a `contagens`; `aba=execucoes` (links antigos) cai no padrão, a mesma aba.
- O menu lateral diz "Contagem" (módulo) e a aba "Contagens 12" lista as contagens: fica claro pelo número e posição; nenhum texto novo.

### 6.6. Item 6 — Botões de adicionar

No formulário do grupo, "Adicionar insumos" (cabeçalho da lista e estado vazio) passa de primário a `variant="secondary"`. A rotina já usa `variant="dashed"` em "Adicionar grupo" (UI 17); fica. Botões dentro de diálogos ("Adicionar 3 insumos") são a ação de concluir **do diálogo** e seguem primários. Resultado: um único primário por tela, o que conclui.

### 6.7. Item 7 — Modalidade em cartões de opção

`ModalityCards.vue` sobre `BaseOptionCardGroup` e `BaseOptionCard` (os da escolha "Prato Final / Sub-receita" da ficha técnica: `tone="brand"`, `emphasis="strong"`, duas colunas). Cartões **Contagem cega** (ícone `EyeOff`, "Quem conta não vê saldo, custo nem diferença.") e **Contagem aberta** (ícone `Eye`, "O saldo esperado aparece durante a contagem."). Props: `disabled` (cartões desabilitados: focáveis e nunca selecionados) e `legend`. Usado na rotina (criar e editar, com a trava da decisão 35 e o aviso "Modalidade travada..."), na avulsa (travada em cega para o estoquista) e na contagem corretiva.

### 6.8. Item 8 — Barra de filtros da Medição (opção B2)

Só a barra de filtros ([Figma B2](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb?node-id=1280-1190)); o resto da Medição não muda. As abas "Todos (N) | Pendentes (N) | Contados (N)" (`BaseSegmentedControl` no tom neutro da B2: trilho cinza, aba escolhida em branco, contadores entre parênteses) e a busca (`BaseInput`) ficam **juntas, no topo de um mesmo cartão** (`data-part="items-card"`), com borda embaixo; os itens (`MeasureItemCard`, rodapé de página e estados vazios, agora `h3`) vêm dentro do cartão, sob a barra. A busca ocupa **todo o espaço restante da linha** depois das abas (`w-full min-w-0 md:flex-1`) a partir de 768 px; no celular, abas (que rolam de lado) em cima e busca embaixo, largura toda. Sem "Recolher grupos", linhas de grupo, mudança de rota ou API. O responsivo da 13 (ficha recolhível, indicador de salvamento fixo) não muda.

## 7. Decisões desta spec

1. **Trilha no progresso e na conferência, não um histórico novo:** a troca acontece nessas telas; sem endpoint novo.
2. **`responsible` no `started`:** sem o responsável inicial, a cadeia "de quem para quem" começa no meio; chave a mais num JSON existente, sem migração.
3. **Lotes esgotados filtrados no backend, por situação:** filtrar na tela deixaria os esgotados ocuparem os 100 da página; três leituras pelo filtro existente não mudam contrato de outro módulo.
4. **Faixas 98 / 95 / 90:** propostas pelo orquestrador; só tokens existentes.
5. **Rotas e identificadores ficam `execution`/`execucoes`:** a correção é de texto de tela; trocar rotas quebraria links. Exceção: a palavra da aba na URL.
6. **`secondary` em vez de `dashed` no grupo:** o botão fica no cabeçalho da lista (`dashed` é o botão de largura total ao fim de uma lista, como na rotina).
7. **Design superado pela correção de 2026-11-26:** onde os frames aprovados mostram "Execuções", a aba Rotinas primeiro, modalidade em controle segmentado, "Adicionar insumos" primário ou o ajuste abrindo Movimentações, vale a correção do usuário (divergência intencional).
8. **"Ajustar estoque" como `BaseButton`/`BaseIconButton`:** deixou de ser link; os primitivos substituem o `RouterLink` estilizado à mão (achado da revisão).
9. **Teclado dos cartões de opção:** no navegador, a seta não troca o cartão escolhido na modalidade **nem no tipo da ficha técnica** (mesmo `BaseOptionCardGroup`); o teste simula a seta no jsdom. Achado do componente compartilhado, fora do escopo.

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
