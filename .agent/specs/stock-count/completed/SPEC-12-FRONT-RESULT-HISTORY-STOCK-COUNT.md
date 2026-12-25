# Stock-Count 12 — Resultado, histórico e contagem corretiva

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-26) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Stock-Count 06](./SPEC-06-REVIEW-VALIDATION-STOCK-COUNT.md) (backend, Revisão 1), [Stock-Count 11](./SPEC-11-FRONT-REVIEW-VALIDATION-STOCK-COUNT.md), [Transactions 19](../../transactions/completed/SPEC-19-FRONT-ADJUSTMENT-LINK-TRANSACTIONS.md) |
| Bloqueia     | — (última spec da série; depois vêm o roteiro e a verificação final) |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO.md) decisões 3, 7, 8, 13, 14, 29, 31, 33 e 34; Figma "23 · Resultado — Contagem concluída" (`1117:2`), "23-1 · Cabeçalho — contagem já corrigida" (`1117:546`), "23-2 · Dica ao passar o mouse no botão de ajuste" (`1121:22`), "24 · Resultado — Estoquista após o envio" (`1118:2`), "25 · Estados" (`1118:464`) e "26 · Anotações" (`1118:654`), em [`figma/LINKS.md`](../../../docs/stock-count/archive/figma/LINKS.md); skill `design` |

> **Revisão (2026-12-21):** a contagem corretiva pede o nome da contagem (1 a 80 caracteres, sem sugestão), como primeiro campo do `CorrectionDialog`; `toCorrectionBody` e `useCreateCorrection` mandam `name` e traduzem o `VALIDATION_ERROR` do nome ([Stock-Count 55](./SPEC-55-FRONT-NEW-COUNT-NAME-CARDS-STOCK-COUNT.md) §8.8).

---

## 1. Objetivo

O **resultado** de uma contagem (`/contagem/execucoes/:executionId/resultado`), em dois formatos:

1. **Admin, contagem concluída:** o resultado imutável, com a trilha de eventos, o botão de três pontos que leva ao **"Ajustar estoque"** de cada item divergente, a **Contagem corretiva** e o aviso de contagem já corrigida;
2. **Estoquista, depois do envio (e depois de validada):** o mesmo resultado em **somente leitura**, **sem valores em R$ nem custo** (decisão 13 esclarecida), com o "Ajustar estoque" que a decisão 14 lhe garante.

## 2. Escopo

**Dentro do escopo**
- A rota e a view; a ligação com o atalho de Movimentações; a trilha de eventos; o diálogo da contagem corretiva; os estados; o service dos eventos e da correção; os testes.

**Fora do escopo**
- Conferir e validar (Stock-Count 11); o atalho de URL em Movimentações (Transactions 19); exportação (acordo §7.2); a conciliação automática (acordo §7.1).

## 3. Inventário do Figma

| Elemento | Texto exato |
|----------|-------------|
| **Cabeçalho, admin (`1117:2`)** | Breadcrumb "Início › Contagem › Resultado"; "Voltar para Contagem"; título "{rotina} · CT-0031" e o selo "Concluída"; o botão "Contagem corretiva"; "Validada por Carlos André em 24/11 às 10:02. Esta contagem não muda mais."; ficha com o estágio "VALIDADA" ("Hoje, 10:02" e "por Carlos André") |
| **Corrigida (`1117:546`)** | "Esta contagem foi corrigida por CT-0032. O resultado original continua aqui, sem alteração." · "Ver CT-0032" |
| **Vendas atrasadas** | O mesmo aviso da conferência (Stock-Count 11) |
| **Resumo e tabela, admin** | Os quatro cartões, os filtros e a tabela da conferência, **sem o seletor de causa** (a causa vira texto, "Quebra" ou "Não identificada") e com a última coluna **sem cabeçalho**: um botão de três pontos nas linhas com diferença, que leva direto a Movimentações; nota "Os três pontos levam direto a Movimentações, já preenchido. A contagem nunca altera o saldo sozinha." |
| **Dica (`1121:22`)** | "Ajustar estoque" · "Um clique abre Movimentações com o insumo, a direção, a quantidade e o motivo "Contagem CT-0031" preenchidos." |
| **Histórico da contagem** | "Histórico da contagem" · "Trilha de tudo o que aconteceu, do mais novo ao mais antigo."; cada evento com a hora, o título e o detalhe: "10:02 · Contagem validada" ("2 itens movimentados aceitos."); "09:40 · Recontagem pedida" ("Vodka Importada 1 L: "Diferença de 4 garrafas parece erro de contagem." Rodada 2."); "09:15 · Contagem enviada · Marcos Silva" ("15 itens, 1 excluído."); "08:05 · Item excluído" ("Água com Gás 500 ml: "Garrafa quebrada, item descontinuado.""); "07:32 · Contagem iniciada · Marcos Silva" ("Rotina semanal, modalidade cega.") |
| **Estoquista (`1118:2`)** | Selo "Aguardando validação"; "Você enviou esta contagem. O administrador vai conferir e validar. Aqui você só consulta o resultado."; ficha com "Resultado só depois do envio" e "Enviada"; aviso "Valores em R$ e custos aparecem só para o administrador."; cartões "ACURACIDADE" `86%` ("12 de 14 itens sem divergência"), "COM DIVERGÊNCIA" `3` ("2 faltas e 1 sobra"), "CONTADOS" `14` ("de 15 itens"), "EXCLUÍDOS" `1` ("pelo administrador"); tabela com INSUMO · ESPERADO · FÍSICO · DIFERENÇA · ALERTAS (sem valor nem causa); rodapé "Exibindo 1 a 7 de 15 itens" · "Somente leitura. Dúvidas sobre algum item? Fale com o administrador."; bloco de excluídos como o do admin |
| **Estados (`1118:464`)** | Os da Stock-Count 11: carregando, "Resultado ainda não disponível", sem divergência, filtro sem resultado, erro e 404 |
| **Papéis e adaptação (`1118:654`)** | Resultado concluído (admin): imutável; "Contagem corretiva" no cabeçalho; histórico abaixo da tabela. Estoquista: mesma tela, só leitura; **"Ajustar estoque" aparece também para ele** (decisão 14), sem valores nem custo. Tablet: o histórico abaixo da tabela em largura total; a tabela do estoquista sem "Esperado". Celular: histórico recolhido por padrão, a coluna de ação vira um botão no cartão do item, cartões por item sem barra de ações |

**Sobras e divergências do desenho (registradas):**
(a) a **contagem corretiva** não tem frame (o `REVISOES-DAS-SPECS.md` §7 a lista como a desenhar): o botão existe no cabeçalho, mas o fluxo é o diálogo proposto no §9.5, aprovado pelo usuário em 2026-11-25 como desenho mínimo; versão de tablet e celular das telas de resultado: só descrita;
(b) o frame 24 do estoquista mostra "de 15 itens" (somando o excluído) e "Exibindo 1 a 7 de 15"; a API lista só os contados: "de 14 itens" (Stock-Count 11 D8);
(c) o desenho do estoquista **não mostra** o "Ajustar estoque", mas a anotação 26 diz que ele o vê (decisão 14): a tela o mostra (§9.3);
(d) o estoquista vê o resultado também depois da validação (o frame só desenha o `awaiting_validation`): mesma tela, com o aviso trocado por "Validada por {nome} em {data}. Esta contagem não muda mais.";
(e) o breadcrumb com o código é estático (Stock-Count 07 D2).

## 4. Estrutura de arquivos

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/stock-count/route.ts` | alterar | A filha `resultado` (§5) |
| `frontend/src/features/stock-count/service.ts` | alterar | Eventos e correção (§8) |
| `frontend/src/features/stock-count/schemas/event.schema.ts` | criar | `EventOut` (se ainda não existe da 11) |
| `frontend/src/features/stock-count/schemas/correction-form.schema.ts` | criar | Formulário da contagem corretiva |
| `frontend/src/features/stock-count/composables/useExecutionEvents.ts` | criar | A trilha |
| `frontend/src/features/stock-count/composables/useCreateCorrection.ts` | criar | A contagem corretiva |
| `frontend/src/features/stock-count/components/ResultHeader.vue` | criar | Título, aviso de validada e de corrigida, botões |
| `frontend/src/features/stock-count/components/CorrectedNotice.vue` | criar | "Esta contagem foi corrigida por CT-0032..." |
| `frontend/src/features/stock-count/components/AdjustStockButton.vue` | criar | Três pontos e a dica |
| `frontend/src/features/stock-count/components/EventTimeline.vue` | criar | O histórico |
| `frontend/src/features/stock-count/components/CorrectionDialog.vue` | criar | A contagem corretiva |
| `frontend/src/features/stock-count/components/ReadOnlySummaryCards.vue` | criar | Os quatro cartões do estoquista |
| `frontend/src/features/stock-count/views/ResultView.vue` | criar | O resultado |
| `frontend/src/features/stock-count/views/ResultView.stories.ts` | criar | Stories (caso 34) |
| `frontend/src/features/stock-count/utils.ts` | alterar | `adjustmentLink`, textos dos eventos (§9.3, §9.4) |
| `frontend/src/features/stock-count/constants.ts`, `types.ts`, `fixtures.ts`, `README.md` | alterar | Parâmetros do atalho, rótulos de evento, exemplos |
| `.agent/docs/stock-count/figma/LINKS.md` | alterar | Ao concluir a série: o frame 16 (`1112:2`) e as notas das specs |
| (testes) | criar | Casos 01 a 36, ao lado de cada arquivo |

Conferido no código (2026-11-25):
- O atalho "Ajustar estoque" é a URL `movimentacoes?novo=ajuste&insumo=&sentido=aumento|reducao&quantidade=&motivo=` da **Transactions 19**; esta feature escreve os nomes em constantes próprias (a regra 3 do frontend não deixa importar de `features/movements`), conferidos por um teste (§14, caso 10).
- A rota `movimentacoes` existe e é aberta a admin e estoquista (`features/movements/route.ts:7-10`); o cozinheiro nem chega aqui.
- Os componentes de resultado (`ResultSummaryCards`, `ResultTable`, `ResultFilters`, `SignedValue`, `ItemLotsRow`, `ExcludedItemsBlock`, `SalesStatusNotice`) vêm da Stock-Count 11; para o estoquista os campos de valor **não existem** na resposta (Stock-Count 06, Revisão 1) e os componentes se adaptam (sem coluna de valor, sem causa, sem os cartões em R$).
- `GET /executions/{id}/events` devolve `EventOut` com `event_type` (`started`, `submitted`, `assigned`, `item_excluded`, `recount_requested`, `validated`, `cancelled`, `day_cancelled`), `item`, `actor_name`, `reason` e `details` (Stock-Count 06 §5, Revisão 1).
- `POST /executions/{id}/corrections` aceita `item_ids`, `responsible_id`, `modality`, `instructions` e `start` e devolve a execução avulsa vinculada (Stock-Count 06 §4 e §6.5).
- O estoquista só vê o resultado depois do envio; antes, `RESULT_NOT_AVAILABLE` (Stock-Count 06 D1).
- `BaseDialog`, `BaseDropdownMenu`, `BaseIconButton`, `BaseTooltip`, `BaseCheckbox`, `BaseSelect`, `BaseSegmentedControl` e `BaseAlert` existem.

## 5. Rota e navegação

| Caminho | Nome | `meta.title` | Acesso |
|---------|------|--------------|--------|
| `execucoes/:executionId/resultado` | `contagem-resultado` | "Resultado" | admin e estoquista |

A view decide pela situação e pelo papel: `awaiting_validation` e admin → redireciona à conferência; `completed` ou `awaiting_validation` (estoquista) → o resultado; `in_progress`, `draft` e `cancelled` sem envio → o estado "Resultado ainda não disponível" (`RESULT_NOT_AVAILABLE`) com "Voltar ao progresso". "Ajustar estoque" leva a `movimentacoes` (§9.3); "Ver CT-0032" e a contagem corretiva criada levam a `contagem-execucao`.

## 6. Contrato consumido

`GET /stock-count/executions/{id}`, `/result`, `/result/summary`, `GET /executions/{id}/items?status=excluded`, `GET /executions/{id}/items/{item_id}/lots`, `GET /executions/{id}/events`, `POST /executions/{id}/corrections`, `GET /stock-count/responsibles` (só admin); `GET /sales/status`.

| Código | Onde | Mensagem na tela |
|--------|------|------------------|
| `RESULT_NOT_AVAILABLE` (409) | abrir | "Resultado ainda não disponível" · "O resultado só aparece depois que a contagem é enviada" · "Voltar ao progresso" |
| `CORRECTION_NOT_ALLOWED` (409) | corretiva | "Só uma contagem concluída pode ser corrigida." (e a tela recarrega) |
| `ALREADY_CORRECTED` (409) | corretiva | "Esta contagem já foi corrigida por {código}." (o botão some e o aviso aparece) |
| `SELECTION_INVALID`, `SELECTION_EMPTY` (422) | corretiva | "Algum item da seleção não existe ou está inativo." e "Nenhum insumo ativo na seleção." |
| `RESPONSIBLE_INVALID` (422) | corretiva | "Escolha um administrador ou estoquista ativo." |
| `EXECUTION_NOT_FOUND` (404) | abrir | "Contagem não encontrada" |
| Rede ou 5xx | abrir; corretiva | O estado de erro do frame 25; "Não foi possível criar a contagem corretiva. Tente novamente." no diálogo |

## 7. Schemas e tipos

`ResultItemOut`, `ResultItemReadOut`, `ResultSummaryOut`, `ResultSummaryReadOut` (da Stock-Count 11), `EventOut` e `ExecutionOut` com `corrected_by` e `corrects`. Formulário da corretiva (`correction-form.schema.ts`): `itemIds` (1 ou mais, entre os itens contados), `responsibleId`, `modality` (`blind` · `open`), `instructions` (até 1000), `start` (booleano). Tipos: `ResultMode` (`admin` · `read-only`), `TimelineEntry` (`time`, `title`, `detail`).

## 8. Dados

`service.ts` ganha `listExecutionEvents(id, query)` (`page_size=50`, do mais novo ao mais antigo) e `createCorrection(id, body)`. As chaves e os filtros do resultado são os da Stock-Count 11 (`?busca=&grupo=&divergencia=&pagina=`; `sem-custo` só para o admin). Chaves `stockCountKeys.events(id)` e `.execution(id)`; criar a corretiva invalida `['stock-count']`.

## 9. Componentes

1. **`ResultView.vue`:** monta `ResultHeader`, `CorrectedNotice` (se `corrected_by`), `SalesStatusNotice` (só admin, Stock-Count 11 §9.3), o resumo, os filtros, `ResultTable`, `ExcludedItemsBlock` e `EventTimeline`. O modo (`admin` ou `read-only`) vem do papel: o admin vê valores e causa; o estoquista, não (D1).
2. **`ResultHeader.vue`:** selo, título, "Validada por {nome} em {data} às {hora}. Esta contagem não muda mais." (concluída) ou "Você enviou esta contagem. O administrador vai conferir e validar. Aqui você só consulta o resultado." (enviada, estoquista; se ele **não** é o responsável, "Esta contagem foi enviada. O administrador...") e a ficha (`ExecutionHeaderCard`). **"Contagem corretiva"** (só admin, só em `completed` e sem `corrected_by`) abre o `CorrectionDialog`. O estoquista vê o aviso "Valores em R$ e custos aparecem só para o administrador.".
3. **`AdjustStockButton.vue`** (uma por linha com diferença diferente de zero; botão de três pontos **sem cabeçalho de coluna**, `aria-label` "Ajustar estoque de {insumo}"; dica `BaseTooltip` "Ajustar estoque" com a frase do frame `1121:22`): `RouterLink` para `movimentacoes` com a query de `adjustmentLink(item, execution)`:
   - `novo=ajuste`, `insumo={item.id}` (o id do **insumo**, não o do item da contagem);
   - `sentido=aumento` se a diferença é positiva (sobra) e `reducao` se é negativa (falta);
   - `quantidade` = o valor absoluto da diferença na unidade de exibição, em ponto fixo e sem zeros à direita ("7", "0.25"); diferença de módulo menor que 0,001 não gera link;
   - `motivo=Contagem {código}` ("Contagem CT-0031", dentro dos 3 a 200 caracteres do painel).
   Só aparece em contagem `completed` (decisão 14) e para quem já pode ajustar (admin e estoquista, o que é todo mundo que chega aqui); vale também para semi-preparado (o painel trata o lote). **Nada é enviado por este clique:** o painel de Movimentações abre preenchido e a pessoa confirma lá. O `RouterLink` só existe se `movimentacoes` está registrada (D3).
4. **`EventTimeline.vue`:** do mais novo ao mais antigo; cada linha: hora (`HH:mm` do dia, com a data se não for hoje), título, autor e detalhe, pelo mapa `eventText`: `started` → "Contagem iniciada" + "{rotina|Contagem avulsa}, modalidade {cega|aberta}."; `submitted` → "Contagem enviada" + "{items} itens, {excluded} excluído(s)."; `assigned` → "Responsável alterado" + "{de} → {para}."; `item_excluded` → "Item excluído" + "{insumo}: "{motivo}"."; `recount_requested` → "Recontagem pedida" + "{insumo}: "{motivo}". Rodada {n}."; `validated` → "Contagem validada" + "{N} itens movimentados aceitos."; `cancelled` → "Contagem cancelada" + "{motivo}"; `day_cancelled` → "Dia cancelado" + "{motivo}". Evento de tipo desconhecido mostra "Evento registrado" (D5). No celular fica **recolhido** por padrão, com "Mostrar histórico".
5. **`CorrectionDialog.vue`** (sem frame, aprovado pelo usuário em 2026-11-25 como desenho mínimo): `BaseDialog` md; "Abrir uma contagem corretiva?" · "Uma nova contagem avulsa, ligada a CT-0031, com os itens abaixo. O resultado original não muda." · a lista dos itens contados com caixa (todos marcados; "Marcar com divergência" seleciona só os que têm diferença); "Responsável" (padrão: o admin) e "Modalidade" (`BaseSegmentedControl`, padrão "Cega"); "Instruções para quem conta" (opcional); "Voltar" · "Criar contagem corretiva". Cria com `start: false` e leva ao progresso do rascunho (a Stock-Count 10 mostra "Iniciar contagem").
6. **`ReadOnlySummaryCards.vue`** (estoquista): "ACURACIDADE", "COM DIVERGÊNCIA" ("{N} falta(s) e {M} sobra(s)", de `shortage_count` e `surplus_count`), "CONTADOS" ("de {total} itens") e "EXCLUÍDOS" ("pelo administrador"). O admin usa os cartões em R$ da Stock-Count 11.
7. **Responsivo:** o histórico abaixo da tabela em largura total; no celular recolhido; a tabela do estoquista sem "Esperado" no tablet; cada item vira um cartão com a ação (três pontos) dentro do cartão.

## 10. Ações e erros

Criar a corretiva mostra "Contagem corretiva criada." e leva ao progresso. `404` e `RESULT_NOT_AVAILABLE` mostram os estados do frame 25. Falha de rede ao abrir: o estado de erro com "Tentar novamente"; ao criar a corretiva: o aviso no diálogo, que continua aberto e preenchido.

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O modo (admin ou só leitura) é pelo papel, não por uma bandeira na URL | A API já devolve o formato certo por papel (Stock-Count 06 D9); a tela não pode mostrar o que não veio |
| D2 | "Ajustar estoque" é um link de URL preenchida; a contagem não escreve | Decisão 1 e 3 do acordo; Transactions 19 |
| D3 | O link só existe se a rota de Movimentações está registrada | `RouterLink` com nome inexistente lança erro (padrão do projeto) |
| D4 | O estoquista vê o "Ajustar estoque" | Decisão 14 e a anotação do frame 26 (o frame 24 não o desenha) |
| D5 | Evento de tipo desconhecido mostra "Evento registrado" | O backend pode acrescentar tipos; a tela não quebra |
| D6 | A contagem corretiva nasce como rascunho | O admin revisa os itens, o responsável e a modalidade antes de contar; iniciar é um passo claro no progresso |
| D7 | O estoquista vê o resultado depois de validada, com o aviso trocado | O frame desenha só o `awaiting_validation`; esconder o resultado depois de validar seria o oposto do que a decisão 8 quer |
| D8 | O resultado do estoquista não tem causa nem valor | Causa é decisão do admin na validação (Stock-Count 06) e valores são só do admin (decisão 13) |

## 12. Ajustes em outras specs e regras

- **Stock-Count 11:** exporta os componentes de resultado e o `SalesStatusNotice`; a 12 não os redefine.
- **Stock-Count 10:** o banner de "Enviada" leva o estoquista a "Ver resultado" (esta rota) e o admin a "Conferir contagem".
- **Transactions 19:** os nomes de parâmetro dela são o contrato; o caso 10 abaixo os confere do lado desta feature.
- `docs/stock-count/figma/LINKS.md` e `REVISOES-DAS-SPECS.md`: marcar executadas as revisões 1.1, 2.x, 5.x e 6.x ao concluir a série.
- `AGENT.md` §1 (linha do `stock-count` passa a "Implementado"), `CODEMAP.md`, `SUMMARY.md` e `CHANGELOG.md` do módulo: ao concluir a série. **Testes existentes:** nenhum quebra.

## 13. Critérios de aceite

- [x] O admin vê o resultado da contagem concluída (imutável), com a causa em texto, valores, lotes, itens excluídos e o histórico dos eventos.
- [x] O botão de três pontos de cada item divergente abre Movimentações já preenchido (insumo, sentido, quantidade e motivo "Contagem CT-NNNN"); nada é enviado sem a confirmação lá.
- [x] "Contagem corretiva" cria uma contagem avulsa ligada à original; a original mostra "corrigida por CT-NNNN" e o botão some.
- [x] O estoquista vê o resultado sem valores em R$, custo nem causa, e com o "Ajustar estoque".
- [x] Antes do envio e cancelada sem envio: "Resultado ainda não disponível"; os estados do frame 25 existem.
- [x] `vue-tsc`, lint e `npm run test` inteiros verdes; `axe` sem violações; verificação visual (skill `design`) em 1440, 768 e 390 px.

## 14. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `utils.test.ts` | `adjustmentLink`: falta de 7 un | `novo=ajuste`, `sentido=reducao`, `quantidade=7`, `motivo=Contagem CT-0031`, `insumo` do insumo |
| 02 | `utils.test.ts` | Sobra de 0,25 kg; de 3 un | `sentido=aumento`, `quantidade=0.25` e `3` |
| 03 | `utils.test.ts` | Diferença zero e menor que 0,001 | Sem link |
| 04 | `utils.test.ts` | Quantidade com zeros à direita ("7.500") | `7.5` |
| 05 | `utils.test.ts` | `eventText` para os oito tipos | Os títulos e detalhes do §9.4 |
| 06 | `utils.test.ts` | Tipo desconhecido | "Evento registrado" |
| 07 | `schemas/correction-form.schema.test.ts` | Nenhum item; instruções com 1001 | Inválidos |
| 08 | `service.test.ts` | `listExecutionEvents` e `createCorrection` | Rotas e corpos certos |
| 09 | `components/AdjustStockButton.test.ts` | Falta, sobra, zero; contagem não concluída | Link certo; sem botão no zero; sem botão fora de `completed` |
| 10 | `components/AdjustStockButton.test.ts` | Os nomes dos parâmetros | Iguais aos da Transactions 19 (`novo`, `insumo`, `sentido`, `quantidade`, `motivo`) |
| 11 | `components/AdjustStockButton.test.ts` | Sem a rota `movimentacoes` registrada | Sem link e sem erro |
| 12 | `components/AdjustStockButton.test.ts` | A dica | O texto do frame `1121:22` |
| 13 | `components/EventTimeline.test.ts` | Os cinco eventos do frame | Ordem, horas e textos do §3 |
| 14 | `components/EventTimeline.test.ts` | Celular | Recolhida por padrão; "Mostrar histórico" abre |
| 15 | `components/CorrectedNotice.test.ts` | `corrected_by` | O texto e o link "Ver CT-0032" |
| 16 | `components/CorrectionDialog.test.ts` | Itens marcados; "Marcar com divergência" | Só os divergentes marcados; "Criar contagem corretiva" desabilitado sem item |
| 17 | `components/ReadOnlySummaryCards.test.ts` | Dados do estoquista | Os quatro cartões sem R$ |
| 18 | `components/ResultHeader.test.ts` | Concluída (admin); enviada (estoquista responsável e não responsável); concluída (estoquista) | Os textos de cada caso |
| 19 | `components/ResultHeader.test.ts` | "Contagem corretiva" com e sem `corrected_by`; estoquista | Botão só quando concluída, sem correção e admin |
| 20 | `composables/useCreateCorrection.test.ts` | Sucesso | `POST` com os itens; vai ao progresso; "Contagem corretiva criada." |
| 21 | `composables/useCreateCorrection.test.ts` | `ALREADY_CORRECTED`, `CORRECTION_NOT_ALLOWED`, `SELECTION_*`, rede | As mensagens do §6; o diálogo continua aberto |
| 22 | `views/ResultView.test.ts` | Admin, `completed` | Cabeçalho, resumo em R$, tabela com causa em texto e três pontos, excluídos e histórico |
| 23 | `views/ResultView.test.ts` | Admin, `awaiting_validation` | Redireciona à conferência |
| 24 | `views/ResultView.test.ts` | Estoquista, `awaiting_validation` | Resultado sem valores nem causa, com o aviso "Valores em R$ e custos aparecem só para o administrador." e o rodapé "Somente leitura..." |
| 25 | `views/ResultView.test.ts` | Estoquista, `completed` | "Validada por..." e o "Ajustar estoque" |
| 26 | `views/ResultView.test.ts` | Nenhuma resposta do estoquista tem campo de valor; a tela não mostra "R$" | Ausente |
| 27 | `views/ResultView.test.ts` | `in_progress` e `cancelled` sem envio | "Resultado ainda não disponível" com "Voltar ao progresso" |
| 28 | `views/ResultView.test.ts` | Contagem já corrigida | O aviso e sem botão de corretiva |
| 29 | `views/ResultView.test.ts` | Sem divergência; filtro vazio; erro; 404 | Os textos do frame 25 |
| 30 | `views/ResultView.test.ts` | Filtros na URL | Chamadas com `search`, `group_id`, `divergence`; `sem-custo` só para o admin |
| 31 | `views/ResultView.test.ts` | Linha de semi-preparado | Lotes lidos sob demanda, só leitura |
| 32 | `views/ResultView.test.ts` | Contagem cega concluída | O admin vê esperado e físico; o estoquista também, pois o resultado já existe (a cegueira vale durante o preenchimento) |
| 33 | `route.test.ts` | Meta e acesso | Nome, título e papéis certos |
| 34 | stories | "Concluída (admin)", "Já corrigida", "Estoquista", "Corretiva", "Estados" | `axe` sem violações |
| 35 | `views/ResultView.test.ts` | Falha ao abrir os eventos | O resultado aparece; a trilha mostra seu próprio erro com "Tentar novamente" |
| 36 | `views/ResultView.test.ts` | Clicar em "Ajustar estoque" | Navega a `movimentacoes` com a query certa e **não** chama a API de movimentações |

> **Revisão 1 (2026-11-26), na implementação:**
> - **Pedido do usuário na revisão da tela (vale também para a Stock-Count 11):** a coluna do insumo passa a se chamar **"Insumos / Grupo"** e mostra só o nome e o grupo; o selo da diferença ao lado do nome e o percentual na linha de baixo saíram (repetiam a coluna "Diferença", que continua com o valor e o percentual).
> - **Contrato real:** `EventOut.details` por tipo (`started`: `scope`, `modality`, `items`; `submitted`: `items`, `excluded`; `assigned`: `from`, `to`; `item_excluded`: `name`; `recount_requested`: `round`, `responsible`; `validated`: `accepted_moved`, `items`; `day_cancelled`: `scheduled_for`). O detalhe de "Contagem enviada" usa os números do evento (`items` são os contados, sem o excluído). A trilha lê uma página de 50 eventos. A corretiva manda os ids dos itens da contagem (`ResultItem.id`), lidos inteiros quando o diálogo abre.
> - **Textos e aparência decididos aqui:** cada evento mostra o autor depois do título (o frame o mostra em quase todos); a ficha de uma contagem validada troca "Enviada" por "Validada" com "por {nome}" (frame 23); "Nenhum evento registrado.", "Não foi possível carregar o histórico.", "Ocultar histórico"; o rodapé do admin repete a nota do frame sobre os três pontos. A dica do "Ajustar estoque" é um `BaseTooltip` com a frase do frame `1121:22`. No celular o histórico recolhe; a tabela rola de lado (os cartões por item não foram feitos).
> - **Fora da lista:** `composables/useExecutionActions.ts` (guarda a resposta do último sucesso, para abrir a corretiva criada); `components/ResultTable.vue` e `ExecutionHeaderCard.vue` (o modo do resultado e a etapa "Validada"); `views/ExecutionProgressView.vue` ("Ver resultado" para o estoquista, §12); `utils.ts` (`adjustmentLink`, `eventText`, `timelineEntries`). O caso 10 importa `parseMovementPreset` de `features/movements` num teste (como `operational/route.test.ts` faz com `settings`), para conferir o contrato pelo próprio leitor da Transactions 19. O `REVISOES-DAS-SPECS.md` citado no §12 não existe no repositório: nada a marcar.
> - **Verificação:** 39 testes novos (casos 01 a 36 e os de apoio), suíte inteira do frontend, `vue-tsc` e lint; axe sem violações nas 5 stories (Concluída (admin), Já corrigida, Estoquista, Corretiva, Estados); Storybook no Chromium a 960 px de conteúdo, 768 e 390, sem rolagem horizontal da página, comparado com `1117:2` e `1118:2` por `get_screenshot`.

> **Revisão 2 (2026-11-26), correções do usuário ([Stock-Count 14](./SPEC-14-FRONT-CORRECTIONS-STOCK-COUNT.md), itens 1, 3 e 4):** "Ajustar estoque" deixa de ser link para Movimentações: é um botão que abre, **na própria tela**, o mesmo painel "Nova Movimentação" já preenchido, pela ponte `shared/composables/useStockAdjustment.ts` (o host `StockAdjustmentHost` de `movements` é montado pelo `App.vue`; opção A aprovada pelo usuário). Ao confirmar, o painel grava pelo `POST /inventory/movements`, fecha, a tela diz "Ajuste de {insumo} registrado." e o usuário segue no resultado para o próximo ajuste; a contagem não muda. Sem o host, o botão não aparece (substitui o caso 11 da rota ausente). `adjustmentLink` virou `adjustmentRequest`. Textos da trilha: "De X para Y." no `assigned` e "Responsável: X." no `started`. Acuracidade com cor por faixa. Revisão das decisões 3 e 14 do acordo.

> **Revisão 3 (2026-12-04), [Stock-Count 20](./SPEC-20-FRONT-RESULT-REVERSAL-STOCK-COUNT.md):** "Ajustar estoque" saiu do resultado, com `adjustmentRequest`, `useAdjustStock`, `AdjustStockButton`, a ponte `shared/composables/useStockAdjustment.ts` e o `StockAdjustmentHost` (a validação já baixa o estoque). O cabeçalho diz "O estoque foi baixado.", a contagem validada tem o menu "Contagem corretiva" e "Estornar contagem" (admin) e a trilha marca o primeiro envio como "(corte)".

> **Revisão 4 (2026-12-04), [verificação de 2026-12-04](../../../docs/stock-count/archive/VERIFICACAO-CONTAGEM-E-ETIQUETA.md), F2:** o Resultado não mostra mais o aviso de vendas (`SalesStatusNotice`), nem na contagem concluída ou estornada. Motivo: decisão 118 (vendas só análise), como na Revisão 7 da Stock-Count 11.

> **Revisão 5 (2026-12-07), revisão de frontend da série ADR-003 (decisões 168 a 178; A3 do acordo):** (1) **Rótulo:** onde esta spec cita o cabeçalho "Esperado" da tabela do resultado, ele vira "Estoque atual" (A3). A troca já foi feita no Figma nos frames aprovados da Rodada 2 · F, em 2026-12-07. (2) As decisões 168 a 178 não mudam o histórico nem o resultado desta spec.
