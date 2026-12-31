# Sales 17 — Pareamento: ignorar em lote, sugestões no topo e linhas resolvidas mais claras (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-21) — revisão 2 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Sales 12, Sales 16 |
| Bloqueia     | — |
| Referência   | [Sales 12](./SPEC-12-FRONT-PAIRING-SALES.md); [Sales 16](./SPEC-16-IGNORE-PRODUCTS-SALES.md); relatório "Correções para Vendas" (2026-11-20) item 3; [mockup aprovado](https://claude.ai/artifact/U8kdhTeoLaUTTi4xAJP4sE) (conversa de 2026-11-20, "Aprovo tudo"); skill `design` |

> **Revisão (2026-12-31) — planejada, ainda não implementada ([acordo da remodelagem](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md)):** a tabela é refeita, com as mesmas ações ([Sales 36](../SPEC-36-FRONT-PRODUCTS-CONSUMPTION-TABLES-SALES.md)).

> **Revisão 1 (2026-11-21) — verificação visual (Storybook, 1400 px):** com a coluna de seleção e a de ações, a tabela media 1091 px num cartão de 958 px e a coluna de ações ficava fora da tela. (1) A coluna "Sugestão" saiu: a sugestão (selo, texto e "Aceitar") fica sob o campo "Ligar a"; a linha sem sugestão não mostra nada ali. A tabela passou a medir 958 px. (2) A barra de seleção aparece **abaixo** da barra de filtros, que continua visível (a nota 1 do mockup dizia "no lugar"). (3) "Selecionar grupo" marca todas as linhas do grupo na busca atual, em todas as páginas; "Selecionar todos" do cabeçalho marca as da página. (4) `ignoreMany` leva o indicador `rest` (true para "Ignorar restantes"). (5) **Fora da lista:** `components/SuggestionCell.vue` (sem o texto "Sem sugestão de ficha", em linha, com o próprio "Aceitar"); `fixtures.ts` não mudou. Capturas: pendentes com seleção, Pareados e o diálogo; 390 px sem rolagem horizontal.
>
> **Revisão 2 (2026-11-21) — conclusão:** testes escritos antes do código (casos 01 a 14 falharam por asserção ou símbolo ausente; o 15 passou de primeira porque o composable do caso 03 já estava pronto). O `code-review` achou o diálogo no plural com um produto só ("Eles não vão"): corrigido, com teste. Verificação completa: `npm run test` (228 arquivos, 1818 testes), `vue-tsc` e lint sem erros.
>
> **Revisão 3 (2026-11-22) — Sales 19:** a [Sales 19](./SPEC-19-FRONT-PAIRING-V2-SALES.md) refez a tabela: a sugestão volta a ter coluna própria ("Sugestão do sistema", com motivo e ajuda), "Vendido" vira "Qtd." e "Receita", as ações ficam em três posições fixas com "Aceitar" primário, o seletor só abre no "Escolher" (faixa sob a linha, UI 16) e a seleção com "Desfazer selecionados" vale também em Pareados e Ignorados.

## 1. Objetivo

Resolver o item 3 do relatório na tela "Pareamento dos Produtos" (importação): (1) ignorar **vários** produtos (seleção) e **todo o restante** de uma vez; (2) **botão "Ignorar"** em cada linha pendente, no lugar de digitar "Ignorar" no seletor; (3) produtos **com sugestão sempre no topo**; (4) **cabeçalho de grupo** que não se confunde com as linhas; (5) linhas **pareadas e ignoradas** com o destino numa etiqueta e as ações numa coluna própria; (6) a **sugestão volta** depois de desfazer um vínculo.

## 2. Escopo

**Dentro:** `PairingTable`, `TargetPicker`, `usePairing`, `PairingView`, `service.ts`, `utils.ts` (grupos), `constants.ts`, testes e stories do pareamento.

**Fora:** "Desfazer selecionados" na aba Ignorados (adiado, pergunta 4 do mockup; pendência do `SUMMARY.md`; veio na Sales 18/19); a etiqueta "pela sugestão" do mockup (o servidor não guarda a origem do vínculo, D7); cartão de cobertura, rodapé da etapa e marcação de revenda (sem mudança).

## 3. Inventário do mockup

| Parte | O que mostra |
|-------|--------------|
| Barra da tabela | Busca, abas Pendentes/Pareados/Ignorados, "Ignorar restantes (N)" (secundário) e "Aceitar todas as sugestões (N)" (primário), só na aba Pendentes |
| Barra de seleção | Com linhas marcadas: "N produtos selecionados", "Limpar seleção" e "Ignorar selecionados" (abaixo da barra de filtros, revisão 1) |
| Grupos (Pendentes) | "Com sugestão" (fundo verde), "Sem valor de venda" (âmbar), "Sem sugestão · mais vendidos" (cinza); faixa com bordas, ícone sólido, título em negrito na cor do texto, contador e "Selecionar grupo" |
| Linha pendente | Caixa de seleção, produto, vendido, "Ligar a" (busca "Buscar ficha ou insumo"), sugestão (selo, texto, "Aceitar"; sob o campo, revisão 1), coluna de ações com "Ignorar" |
| Linha pareada | Etiqueta com ícone e tipo ("Ficha" ou "Revenda") e o destino; ações "Trocar" e "Desfazer" à direita |
| Linha ignorada | Etiqueta "Ignorado · não baixa estoque"; ação "Desfazer" à direita |
| Diálogo | "Ignorar N produtos?" / "Ignorar os N produtos restantes?", com as consequências e "Ignorar selecionados" / "Ignorar restantes" |

## 4. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/sales/service.ts` | alterar | `ignoreProducts(rows, codes)` → `POST /sales/links/ignore` |
| `frontend/src/features/sales/utils.ts` | alterar | `groupProducts` com o grupo `suggested` primeiro (alta, revisar, ignorar) |
| `frontend/src/features/sales/constants.ts` | alterar | Textos dos grupos e do diálogo, se preciso |
| `frontend/src/features/sales/composables/usePairing.ts` | alterar | `ignore`, `ignoreMany` (`ignoring`, `ignoreError`); `unlink` traz a sugestão de volta |
| `frontend/src/features/sales/components/PairingTable.vue` | alterar | Seleção, barras, grupos, coluna de ações, etiquetas |
| `frontend/src/features/sales/components/TargetPicker.vue` | alterar | Sem a opção "Ignorar"; placeholder "Buscar ficha ou insumo" |
| `frontend/src/features/sales/views/PairingView.vue` | alterar | Diálogo de confirmação do lote e o erro do lote |
| Testes e stories ao lado | alterar | Casos da §14 |

## 5. Rota e navegação

Sem mudança (`/vendas/novo/pareamento`).

## 6. Contrato consumido

| Rota | Uso |
|------|-----|
| `POST /sales/links/ignore` `{ rows, codes }` → `{ applied, result }` | "Ignorar selecionados" e "Ignorar restantes" (Sales 16) |
| `POST /sales/links/resolve` `{ rows: [uma linha] }` | Depois de "Desfazer", trazer a sugestão daquela linha |
| `POST /sales/links` `{ target_kind: 'ignore' }` | Botão "Ignorar" da linha |

| Código | Mensagem na tela |
|--------|------------------|
| Qualquer erro do lote | Alerta acima da tabela: "Nenhum produto foi ignorado. {mensagem da API}" |
| Erro do `resolve` depois de desfazer | Nenhum: a linha volta como pendente sem sugestão (o vínculo já foi apagado) |

## 7. Schemas e tipos

`acceptedEnvelope` é reaproveitado para a resposta de `/links/ignore` (mesma forma, Sales 16 D5).

## 8. Dados

- `usePairing.ignoreMany(products)`: `salesService.ignoreProducts(rows, products.map(code))`, `draft.setPairing(result.products)`; `ignoring` e `ignoreError` como `accepting` e `acceptError`. Devolve `true` no sucesso.
- `usePairing.ignore(product)`: `link(product, { target_kind: 'ignore' })`.
- `usePairing.unlink(product)`: depois do `DELETE`, se a linha não tem sugestão guardada, chama `resolveProducts([a linha do envio com a mesma chave])` e troca a linha pelo produto devolvido; com sugestão guardada, volta sem chamada.

## 9. Componentes

- **`PairingTable`:** mantém a seleção (chaves) da aba Pendentes; limpa ao trocar de aba, ao buscar e quando uma linha sai dos pendentes. Emite `ignore` (linha) e `ignoreMany` (lista), além dos eventos atuais. "Com sugestão" só na aba Pendentes.
- **`TargetPicker`:** só fichas e insumos.
- **`PairingView`:** `BaseConfirmDialog` para o lote, com as consequências: "Eles não vão baixar estoque, neste e nos próximos lançamentos."; "N têm sugestão de ficha, que deixa de valer." (só quando há); "A cobertura da receita continua em X%." (ignorar não a muda); "Você pode desfazer cada um na aba Ignorados.".

## 10. Ações e erros

| Ação | Resultado |
|------|-----------|
| "Ignorar" na linha | Salva na hora; a linha vai para Ignorados |
| Marcar linhas e "Ignorar selecionados" → confirmar | Uma chamada; as linhas vão para Ignorados; a seleção some |
| "Ignorar restantes (N)" → confirmar | Uma chamada com todos os pendentes (com ou sem sugestão) |
| "Selecionar grupo" | Marca ou desmarca todas as linhas do grupo na página filtrada |
| "Desfazer" | Volta para Pendentes com a sugestão |
| Falha do lote | Diálogo fecha, alerta acima da tabela, nada muda |

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | "Ignorar restantes" leva todos os pendentes, com ou sem sugestão (aprovado, pergunta 1 do mockup); o diálogo avisa quantos têm sugestão |
| D2 | "Ignorar" sai do seletor (aprovado, pergunta 3); o botão da linha faz o mesmo |
| D3 | Ordem do grupo "Com sugestão": ficha alta, ficha a revisar, sugestões de ignorar; dentro de cada uma, a ordem do servidor (as que mais sobem a cobertura primeiro) |
| D4 | Seleção vale para a aba Pendentes e as linhas filtradas; "Selecionar todos" do cabeçalho marca as da página (nunca inclui linha que o admin não vê) |
| D5 | O lote sempre passa pelo diálogo, a linha não (o lote é persistente e pode ter dezenas de produtos) |
| D6 | Depois de desfazer, a sugestão vem de um `resolve` de uma linha (o servidor manda as ligadas sem sugestão, Sales 03 §5; sem mudar a API) |
| D7 | Sem a etiqueta "pela sugestão" (o servidor não guarda a origem do vínculo) |
| D8 | "Trocar" mostra o seletor e a ação "Cancelar" no lugar de "Trocar" (antes não havia como sair do modo de troca sem escolher) |

## 12. Ajustes em outras specs e regras

**Sales 12:** nota de revisão (seletor sem "Ignorar", grupos, linhas resolvidas) apontando para esta spec. **Testes existentes que mudam:** `TargetPicker.test.ts` (opções sem "Ignorar"), `PairingTable.test.ts` (grupos, contagem de linhas), `PairingView.test.ts` (desfazer).

## 13. Critérios de aceite

- [x] Selecionar linhas, por linha, grupo ou página, e ignorar com uma chamada a `/links/ignore`, depois de confirmar.
- [x] "Ignorar restantes (N)" ignora todos os pendentes, depois de confirmar, e o diálogo diz quantos têm sugestão.
- [x] Botão "Ignorar" por linha; o seletor não oferece mais "Ignorar".
- [x] Na aba Pendentes, o grupo "Com sugestão" vem primeiro.
- [x] Cabeçalhos de grupo com fundo, bordas, ícone e contador.
- [x] Linhas pareadas e ignoradas com etiqueta e ações numa coluna à direita.
- [x] Desfazer um vínculo sem sugestão guardada traz a sugestão de volta.
- [x] Testes da §14, `vue-tsc` e lint verdes.

## 14. Casos de teste

**`usePairing.test.ts`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `ignoreMany` com dois produtos | `ignoreProducts` chamado com as linhas do envio e os dois códigos; o pareamento vira o `result` |
| 02 | `ignoreMany` com erro | `ignoreError` "Nenhum produto foi ignorado. …"; o pareamento não muda; devolve `false` |
| 03 | `unlink` de um vínculo sem sugestão | `deleteLink` e depois `resolveProducts` com uma linha; a linha volta `suggested` com a sugestão |
| 04 | `unlink` com o `resolve` falhando | A linha volta `pending`, sem erro na linha |

**`PairingTable.test.ts`**

| # | Caso | Esperado |
|---|------|----------|
| 05 | Ordem e grupos da aba Pendentes | "Com sugestão" primeiro (alta antes de revisar, ignorar por último), depois "Sem valor de venda" e "Sem sugestão · mais vendidos", cada um com o contador |
| 06 | Marcar duas linhas | A barra mostra "2 produtos selecionados"; "Ignorar selecionados" emite `ignoreMany` com as duas |
| 07 | "Selecionar grupo" e "Selecionar todos" | Marcam as linhas do grupo e as da página |
| 08 | Trocar de aba ou buscar | A seleção some |
| 09 | "Ignorar restantes (N)" | Emite `ignoreMany` com todos os pendentes; some quando não há pendente |
| 10 | Botão "Ignorar" da linha | Emite `ignore` com a linha |
| 11 | Linha pareada e ignorada | Etiqueta com o tipo e o destino; "Trocar"/"Desfazer" e "Desfazer" na coluna de ações; "Trocar" mostra o seletor e "Cancelar" |

**`TargetPicker.test.ts`**

| # | Caso | Esperado |
|---|------|----------|
| 12 | Opções | Fichas, itens de revenda e insumos não marcados, sem "Ignorar"; placeholder "Buscar ficha ou insumo" |

**`PairingView.test.ts`**

| # | Caso | Esperado |
|---|------|----------|
| 13 | Ignorar selecionados → confirmar | Diálogo com as consequências; uma chamada a `ignoreProducts`; contagem das abas atualizada |
| 14 | Ignorar restantes com erro | Alerta "Nenhum produto foi ignorado. …"; nada muda |
| 15 | Desfazer um vínculo vindo do servidor sem sugestão | A linha volta a Pendentes com a sugestão e o botão "Aceitar" |
