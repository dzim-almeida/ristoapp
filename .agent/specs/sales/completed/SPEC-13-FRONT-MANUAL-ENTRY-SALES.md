# Sales 13 — Novo lançamento: registro manual, busca e adiciona (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-20) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Sales 04, Sales 10, Sales 11, Inventory 25 |
| Bloqueia     | Sales 14 |
| Referência   | [Acordo](../../../docs/sales/ACORDO.md) decisões 22, 24, 28 e 29; Figma "Registro Manual (Light)" (`653:2`), fileKey `uQ1EIUdvEy6pG1Uu570cXb`; [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3.9; skill `design` |

> **Revisão 1 (2026-11-20) — implementação e decisões do usuário:** (1) **`shared` aprovado:** o `BaseCombobox` não tinha grupos, opção desabilitada, texto à direita nem erro no popover; ganhou `group`/`disabled` na opção, os espaços `option` e `status` e a prop `searchOnly` (revisão 6 da UI-06). (2) **Sem `useProductSearch`:** a busca reaproveita o `useProductOptions` da Sales 12 (mesma rota, debounce de 300 ms); o mínimo de 2 letras fica no `ProductSearch` (termo mais curto pede a lista inicial). (3) **Período e rodapé na página:** o `ManualEntryPanel` é o cartão da busca e da lista; o período, o aviso de sobreposição e o rodapé ficam na `NewPostingView`, compartilhados com a importação (D6). "Limpar" e o aviso de recarga ficam só na importação (o frame não os tem). (4) **Quantidade:** `ManualLine.quantity` é `string | null`, o texto de ponto fixo do `BaseDecimalInput` ("6.500"); o schema aceita também a vírgula ("6,5"). O erro aparece sob o campo só depois de algo digitado (a linha nova não nasce vermelha). (5) **Casos 07 e 08:** o foco na quantidade e a marcação ficam em `ManualEntryPanel.test.ts` (o painel adiciona e marca; a busca só emite `add`); `ProductSearch.test.ts` cobre o Enter, a busca limpa e o erro sob o campo. (6) **Do frame:** "Exibindo {N} itens adicionados" no topo do cartão. Selo `PRATO` em tom `brand`, como pede o §9.3 (o frame usa cinza); a opção ativa usa o realce do sistema (vermelho claro) e a lista rola após 288 px (o frame mostra os três grupos inteiros). "Enter para adicionar" aparece na opção ativa, a partir de 640 px. (7) **Propostas usadas como escritas:** (a) a (d) do §3, "Marcando..." na opção enquanto o insumo é marcado e "Adicione ao menos um item." / "Use no máximo 200 itens." / "Este item já foi adicionado." no schema das linhas. (8) **Fora da lista:** `fixtures.ts` (`MANUAL_OPTIONS`, `manualLine`), `ManualEntryPanel.test.ts`, `store.setSource`/`addLine`/`removeLine`/`setQuantity` e `utils.manualKey`/`filledLabel`/`toManualLines`. Marcar invalida `['sales', 'options']`. (9) axe sem violações nas stories Manual, ManualComItens, ManualSemQuantidade, ManualBuscaAberta e SearchOnlyGrouped; no navegador, Enter adiciona, limpa a busca e leva o foco à quantidade em 1440 e 390 px (o controle de modo quebra a linha no celular, `wrap`). (10) Revisão `code-review`: aprovado com ressalvas (só sugestões).

> **Revisão 2 (2026-11-20) — verificação final:** no navegador, digitar um termo com a lista já aberta deixava o Enter sem efeito (o destaque ficava numa opção que saiu da lista). Corrigido no `BaseCombobox` (revisão 7 da UI-06); o Enter adiciona, limpa a busca e leva o cursor à quantidade.

> **Revisão 3 (2026-11-20) — sugestões da revisão aplicadas:** o erro da quantidade é calculado uma vez por linha num `computed`, não a cada uso no template.


> **Revisão 4 (2026-11-21) — barra de busca (relatório "Correções para Vendas", item 4):** a busca do registro manual entra no `BaseFilterBar` (largura livre, como as outras listas da UI 15) e o contador "Exibindo N itens adicionados" vai para o rodapé da tabela, que só aparece com itens. `ProductSearch` perdeu a largura fixa (`md:w-130`).

---

## 1. Objetivo

O segundo modo do lançamento (`/vendas/novo`, "Etapa 1 de 3"): o admin **pesquisa e adiciona** os pratos e itens de revenda vendidos e informa a quantidade de cada um (decisão 29, corrigida pelo usuário: a lista só mostra o que foi adicionado).

1. controle de modo "Importar relatório do caixa" / "Registrar manualmente" na tela de Novo Lançamento;
2. busca num campo só, em três grupos: pratos, itens de revenda e insumos que ainda não são de revenda ("Marcar como revenda e adicionar");
3. lista dos itens adicionados com a quantidade ao lado e remoção por linha;
4. o mesmo período, a mesma sugestão e o mesmo aviso de sobreposição do envio.

## 2. Escopo

**Dentro do escopo**
- O painel manual, a busca, a lista, a marcação na hora e a alteração da `NewPostingView` (controle de modo e etapas de 3).

**Fora do escopo**
- Conferência e confirmação (Sales 14); regras do backend (Sales 04 e 05).

## 3. Inventário do Figma

Frame `653:2` (lido em 2026-11-18).

| Elemento | Texto exato |
|----------|-------------|
| Topo | "Voltar para Vendas"; "Novo Lançamento"; "Pesquise os pratos e itens de revenda vendidos e informe a quantidade de cada um. Você confere o efeito no estoque antes de confirmar." |
| Etapas | "Registro · Conferência · Confirmação" e "Etapa 1 de 3" |
| Modo | "Importar relatório do caixa" · "Registrar manualmente" (ativo) |
| Período | "Período das vendas"; "Informe o período que as quantidades cobrem."; "Período" ("10/11/2026 – 17/11/2026"); "Sugerido a partir do último lançamento: de 10/11 até ontem."; "Duração" ("8 dias") |
| Busca aberta (texto "ca") | Grupo "Pratos": "Camarão à Moda da Casa (2 pessoas)" "REC-051 · Frutos do mar" com "Enter para adicionar"; "Carne de Sol G" "REC-038 · Carnes"; "Pizza de Calabresa G" "REC-014 · Pizzas" com **"Já adicionado"**. Grupo "Itens de revenda": "Cachaça Ypióca 1 L" "Insumo · Bebidas". Grupo "Insumos que ainda não são de revenda": "Caldo de cana (garrafa 300 ml)" "Insumo · Bebidas · não marcado como revenda" com **"Marcar como revenda e adicionar"** |
| Lista | Colunas "Item" · "Tipo" · "Quantidade vendida"; linhas: "Pizza de Calabresa G" "REC-014 · Pizzas" selo "PRATO" quantidade "6,5" e "un"; "Pizza Margherita G" · 4; "Executivo de Filé à Parmegiana" · 5; "Coca-Cola Zero 1 L" "Insumo · Bebidas" selo "REVENDA" · 10; "Chopp Brahma 350 ml" · 19; remoção por linha |
| Rodapé | "Cancelar" · "5 itens com quantidade" · primário "Continuar para a conferência" |

**Sobra e divergências registradas (a aprovar):** (a) o botão de remover da linha não tem texto no frame: tem o nome acessível "Remover {nome}"; (b) o estado vazio da lista não está desenhado: "Nenhum item adicionado." e "Pesquise acima e adicione os pratos e itens de revenda vendidos." (proposta); (c) a ordem das linhas é a de adição (a mais recente em cima, como a lista do frame); (d) o texto do rodapé com itens sem quantidade (§9.4) é proposto.

## 4. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/sales/views/NewPostingView.vue` | alterar | Controle de modo (`?modo=manual`), etapas de 3 (§5, §9.5) |
| `frontend/src/features/sales/store.ts` | alterar | Linhas manuais e `source` (§8) |
| `frontend/src/features/sales/service.ts` | alterar | `markItemAsResale` (§8) |
| `frontend/src/features/sales/types.ts` | alterar | `ManualLine`, `ProductOption` |
| `frontend/src/features/sales/constants.ts` | alterar | `MODE_OPTIONS`, textos |
| `frontend/src/features/sales/utils.ts` | alterar | Quantidade, rótulos de tipo, "já adicionado" (§9.1) |
| `frontend/src/features/sales/schemas/manual.schema.ts` | criar | Quantidade e linhas (§7) |
| `frontend/src/features/sales/composables/useManualLines.ts` | criar | Adicionar, remover, quantidades |
| `frontend/src/features/sales/composables/useProductSearch.ts` | criar | Busca com debounce |
| `frontend/src/features/sales/components/ManualEntryPanel.vue` | criar | O painel |
| `frontend/src/features/sales/components/ProductSearch.vue` | criar | Busca e resultados |
| `frontend/src/features/sales/components/ManualLinesTable.vue` | criar | Lista e quantidades |
| `frontend/src/features/sales/views/NewPostingView.test.ts` | alterar | Casos 12 e 13 |
| `frontend/src/features/sales/views/NewPostingView.stories.ts` | alterar | Story "Manual" (caso 14) |
| `frontend/src/features/sales/schemas/manual.schema.test.ts` | criar | Caso 01 |
| `frontend/src/features/sales/store.test.ts` | alterar | Caso 02 |
| `frontend/src/features/sales/utils.test.ts` | alterar | Casos 03 e 04 |
| `frontend/src/features/sales/components/ProductSearch.test.ts` | criar | Casos 05 a 09 |
| `frontend/src/features/sales/components/ManualLinesTable.test.ts` | criar | Casos 10 e 11 |

Conferido no código (2026-11-18):
- `NewPostingView` e o estado `store.ts` nascem na Sales 11 (`source` fixo em `'file'`; esta spec o torna `'file' | 'manual'`); o `PeriodForm`, o `OverlapNotice`, o `PostingStepper` (aceita 3 ou 4 etapas) e `usePeriodCheck` são reaproveitados sem mudança.
- `GET /sales/options/products?search=` devolve `recipes`, `resale_items`, `unmarked_items` (até 20 cada, com `category`; Sales 04 §5) e `POST /sales/options/items/{id}/resale` marca na hora.
- `BaseCombobox`, `BaseDecimalInput` (quantidade com casas) e `BaseSegmentedControl` existem em `shared/components`; o filtro de Movimentações usa o combobox.
- O corpo de conferência para o manual é `PostingRequest` com `lines: ManualLineIn[]` (`target_kind` `recipe`/`resale_item`, `recipe_id`/`item_id`, `quantity`; Sales 05 §5): o `store.ts` já guarda o necessário.

## 5. Rota e navegação

Sem rota nova: o modo vive em `/vendas/novo?modo=manual` (`?modo=arquivo` ou ausente = importação). Trocar de modo mantém o período já escolhido e **limpa** o estado do outro modo. "Voltar para Vendas" e "Cancelar" levam a `SALES_ROUTE_NAME`; "Continuar para a conferência" leva a `REVIEW_ROUTE_NAME` quando a rota existir (Sales 14).

## 6. Contrato consumido

| Chamada | Uso |
|---------|-----|
| `GET /sales/options/products?search=` | A busca (debounce de 300 ms, mínimo de 2 caracteres; vazio mostra os 20 primeiros de cada grupo ao abrir) |
| `POST /sales/options/items/{item_id}/resale` | "Marcar como revenda e adicionar" |
| `GET /sales/periods/check` e `GET /sales/status` | Período, como na Sales 11 |

| Código | Mensagem na tela |
|--------|------------------|
| `ITEM_NOT_MARKABLE` (422) | A mensagem do servidor ("Só insumos brutos ativos em unidades (un) podem ser itens de revenda."); o item não é adicionado |
| `ITEM_NOT_FOUND` (404) | "Este insumo não existe mais." |
| Rede / 5xx na busca | "Não foi possível pesquisar." no popover, com "Tentar novamente" |
| Rede / 5xx ao marcar | "Não foi possível marcar o insumo. Tente de novo." |

## 7. Schemas e tipos

`manual.schema.ts`: `manualQuantitySchema` (decimal em texto, `> 0`, até 3 casas, até `999999.999`; mensagens "Informe a quantidade.", "A quantidade deve ser maior que zero.", "Use no máximo 3 casas decimais.", "Quantidade acima do permitido.") e `manualLinesSchema` (1 a 200 linhas, sem destino repetido). Tipos: `ManualLine = { key: string; kind: 'recipe' | 'resale_item'; id: string; name: string; subtitle: string; quantity: string }` (`key` = `${kind}:${id}`), `ProductOption` (grupo, `id`, `name`, `subtitle`, `markable: boolean`).

## 8. Dados

`store.ts` ganha `source: 'file' | 'manual'` e `manualLines: ManualLine[]` (só memória; ADR-002). O corpo da conferência para o manual: `lines = manualLines.map(l => ({ target_kind: l.kind, recipe_id|item_id, quantity }))`. `markItemAsResale(itemId)` chama a rota e devolve o `ItemOption` atualizado; sucesso invalida `['sales', 'options']` (a lista do pareamento e da busca passa a ver o insumo como de revenda).

## 9. Componentes

1. **`utils.ts`:** `optionSubtitle(option)` ("REC-051 · Frutos do mar", "Insumo · Bebidas", "Insumo · Bebidas · não marcado como revenda"); `typeLabel(kind)` ("PRATO", "REVENDA"); `isAdded(lines, option)`; `countFilled(lines)` e `missingQuantity(lines)`.
2. **`ProductSearch.vue`:** `BaseCombobox` sem seleção persistente: o campo é o de busca (`aria-label="Pesquisar pratos e itens de revenda"`). Resultados nos três grupos do §3 (cabeçalhos "Pratos", "Itens de revenda", "Insumos que ainda não são de revenda"); a primeira opção ativa mostra "Enter para adicionar"; opção já adicionada aparece **desabilitada** com "Já adicionado"; opção do terceiro grupo mostra "Marcar como revenda e adicionar" no lugar. **Enter** (ou clique) adiciona o item, **limpa a busca e leva o cursor para o campo de quantidade da linha nova**; no terceiro grupo, marca na hora e então adiciona (o item só entra se a marcação der certo). Estado vazio da busca: "Nenhum resultado para "{texto}".".
3. **`ManualLinesTable.vue`:** tabela "Item · Tipo · Quantidade vendida" (nome, `optionSubtitle`, selo `PRATO` (tom `brand`) ou `REVENDA` (tom `info`), `BaseDecimalInput` com "un" ao lado, botão de remover com ícone e nome acessível "Remover {nome}"); a quantidade validada por `manualQuantitySchema` (erro embaixo do campo); linha nova entra no topo com o foco na quantidade. Vazio: o estado do §3 (b).
4. **`ManualEntryPanel.vue`:** o `PeriodForm` (Sales 11; texto "Informe o período que as quantidades cobrem."), o `OverlapNotice`, a busca, a lista e o rodapé: "Cancelar", o contador **"{N} itens com quantidade"** ("1 item com quantidade"), e **"Continuar para a conferência"**, habilitado com ≥ 1 linha, todas com quantidade válida e o período válido; havendo linha sem quantidade, o contador vira "Informe a quantidade de {N} item(ns)." e o botão fica desabilitado.
5. **`NewPostingView.vue` (alterada):** acrescenta `BaseSegmentedControl` "Importar relatório do caixa" / "Registrar manualmente" (a escolha vai para `?modo=`), troca o painel e o `PostingStepper` (`Registro · Conferência · Confirmação`, "Etapa 1 de 3"); o título e o subtítulo mudam no modo manual para os do §3.

## 10. Ações e erros

Adicionar, remover e digitar quantidades são locais (nada vai ao servidor até a conferência); só a marcação como revenda grava na hora. "Cancelar" esvazia o estado do manual e volta a `/vendas`.

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O modo manual vive na mesma rota, por `?modo=` | O frame é a mesma tela com outro painel; mantém o período ao alternar |
| D2 | Busca e adiciona, lista só com o adicionado | Decisão 29 corrigida pelo usuário; a lista pré-preenchida foi descartada |
| D3 | Marcar como revenda grava na hora, antes de adicionar | Decisão 28: a marcação aparece no estoque assim que o admin escolhe; se falhar, o item não entra |
| D4 | Linha sem quantidade bloqueia o continuar | Evita lançar menos do que o admin imaginou |
| D5 | Trocar de modo limpa o estado do outro | Duas fontes ao mesmo tempo gerariam um lançamento ambíguo |
| D6 | O período e o aviso reaproveitam a Sales 11 | Mesma regra e mesmo backend (`/periods/check`) |

## 12. Ajustes em outras specs e regras

- **Sales 11:** a decisão D6 dela se cumpre aqui (a aba manual entra por esta spec).
- **Sales 04, revisão 3** (feita): `category` nas opções.
- **Testes existentes:** `NewPostingView.test.ts` e `store.test.ts` da Sales 11 ganham os casos novos; nenhum caso antigo muda.

## 13. Critérios de aceite

- [x] O controle de modo alterna entre importação e registro manual sem perder o período; o estado do outro modo é limpo.
- [x] A busca mostra os três grupos com os textos do §3; "Já adicionado" desabilita; Enter adiciona e leva o cursor à quantidade.
- [x] "Marcar como revenda e adicionar" marca o insumo (aparece no estoque com o selo "Revenda") e o adiciona; falha não o adiciona.
- [x] A lista só mostra o adicionado, com quantidade ao lado e remoção por linha; aceita quantidade fracionária ("6,5").
- [x] O continuar respeita o §9.4; o corpo da conferência é o `PostingRequest` manual.
- [x] `vue-tsc`, lint, `npm run test` verdes; `axe` sem violações; verificação visual em 1440 e 390 px.

## 14. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `manual.schema.test.ts` | Quantidades "6,5", "0", "-1", "1,2345", "1000000", ""; 201 linhas; destino repetido | Válida só a primeira; erros com as mensagens do §7; 201 e repetido rejeitados |
| 02 | `store.test.ts` | `source` manual: adicionar, remover, `reset`; trocar de modo | Linhas certas; o outro estado limpo |
| 03 | `utils.test.ts` | `optionSubtitle`, `typeLabel` | Os três subtítulos e "PRATO"/"REVENDA" |
| 04 | `utils.test.ts` | `countFilled`/`missingQuantity` | Contagens certas |
| 05 | `components/ProductSearch.test.ts` | Buscar "ca" com os três grupos | Cabeçalhos e itens do §3; o primeiro com "Enter para adicionar" |
| 06 | `components/ProductSearch.test.ts` | Item já adicionado | Desabilitado, com "Já adicionado" |
| 07 | `components/ProductSearch.test.ts` | Enter num prato | Linha adicionada, busca limpa, foco na quantidade da linha nova |
| 08 | `components/ProductSearch.test.ts` | "Marcar como revenda e adicionar" com sucesso e com `ITEM_NOT_MARKABLE` | Marca e adiciona; no erro mostra a mensagem e não adiciona |
| 09 | `components/ProductSearch.test.ts` | Busca com erro de rede; sem resultado | Mensagens do §6 e do §9.2 |
| 10 | `components/ManualLinesTable.test.ts` | Linhas do §3; remover; quantidade inválida | Colunas, selos e "un"; remoção; erro embaixo do campo |
| 11 | `components/ManualLinesTable.test.ts` | Vazio | "Nenhum item adicionado." |
| 12 | `views/NewPostingView.test.ts` | Alternar para "Registrar manualmente" | Etapas de 3 e "Etapa 1 de 3"; `?modo=manual`; período mantido |
| 13 | `views/NewPostingView.test.ts` | Fluxo manual: adicionar 2 itens, quantidades, período, "Continuar" | Habilitado só completo; contador "2 itens com quantidade"; navega a `REVIEW_ROUTE_NAME` quando existe; com linha sem quantidade: "Informe a quantidade de 1 item(ns)." e desabilitado |
| 14 | `views/NewPostingView.stories.ts` | Story "Manual" (vazio, com itens, busca aberta) | `axe` sem violações |
