# Sales 12 — Pareamento dos produtos (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-20) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Sales 03, Sales 04, Sales 11, Inventory 25 |
| Bloqueia     | Sales 14 |
| Referência   | [Acordo](../../../docs/sales/ACORDO.md) decisões 12, 20 e 25 a 28; Figma "Pareamento (Light)" (`649:2`), fileKey `uQ1EIUdvEy6pG1Uu570cXb`; [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3.9; skill `design` |

> **Revisão (2026-12-31) — planejada, ainda não implementada ([acordo da remodelagem](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md)):** o pareamento deixa de ser uma tela: a tabela é refeita ([Sales 36](../SPEC-36-FRONT-PRODUCTS-CONSUMPTION-TABLES-SALES.md)) e vive na página única ([Sales 37](../SPEC-37-FRONT-ONE-PAGE-POSTING-SALES.md), 240).

> **Revisão 1 (2026-11-20) — implementação e decisões do usuário:** (1) **`shared` aprovado:** `BaseTable` ganhou `groupOf` e o espaço `group` (linha de grupo na largura toda, `scope="colgroup"`), para "Sem valor de venda" e "Mais vendidos"; teste e story `Grouped`; revisão na UI-04. (2) **Seletor:** lista plana do `BaseCombobox` (decisão do usuário), "Ignorar" primeiro e as opções na ordem dos grupos, cada uma com a descrição do grupo ("Ficha · REC-014 · Pizzas", "Item de revenda · Bebidas", "Insumo, ainda não é de revenda · Bebidas"); "Ignorar" tem a descrição "Não baixa estoque" (proposta). O rótulo do campo fica só para leitor de tela. (3) **Contrato real:** `POST /links/accept-suggestions` devolve `{ applied, result }`; o corpo usa decimais em texto. (4) O cartão de cobertura segue o frame (um cartão com a barra) e a nota do frame ("Pizza grande") virou o texto geral da Sales 14, mostrado quando há ignorados. (5) A aba da tabela é um `v-model` opcional (`tab`), para a story "Pareados". (6) A página volta à última que tem linhas quando uma linha sai da aba. (7) Fora da lista: `fixtures.ts` (pareamento), `store.ts` (`pairing`, `setPairing`, `updateProduct`), constantes e chaves de cache. (8) axe sem violações nas stories Pendentes, SemValorNoTopo, TudoPareado e Pareados; capturas em 1280 e 390 px sem rolagem horizontal. (9) Revisão `code-review`: aprovado com ressalvas (`busyKey` de uma linha só).
>
> **Revisão 2 (2026-11-20):** o carregamento por linha virou `busyKeys` (lista): duas ações rápidas em linhas diferentes deixam cada linha ocupada até a resposta dela.
>
> **Revisão 3 (2026-11-21) — Sales 17:** a [Sales 17](./SPEC-17-FRONT-PAIRING-BULK-SALES.md) mudou esta tela: o seletor não oferece mais "Ignorar" (botão na linha), a coluna "Sugestão" saiu (a sugestão fica sob o campo "Ligar a", com o "Aceitar"), os pendentes com sugestão vêm primeiro no grupo "Com sugestão", os cabeçalhos de grupo viraram faixas, e as linhas pareadas e ignoradas mostram uma etiqueta com as ações numa coluna à direita. Seleção e "Ignorar restantes" usam `POST /links/ignore` (Sales 16).
>
> **Revisão (2026-11-20) — UI 15:** busca e filtros passam ao `BaseFilterBar` e o contador "Exibindo N ..." sai da barra: o intervalo "Exibindo X a Y de N ..." fica só no rodapé da tabela (`BaseTableFooter`). Ver [UI 15](../../components/completed/SPEC-15-FILTER-BAR-UI.md).

## 1. Objetivo

Segunda etapa do lançamento por arquivo (`/vendas/novo/pareamento`, "Etapa 2 de 4"): ligar cada produto do caixa a uma **ficha**, a um **insumo de revenda** ou a **Ignorar**. (1) Mostrar a **cobertura** (receita e unidades) subindo conforme o admin liga; (2) listar os produtos em três abas (Pendentes, Pareados, Ignorados), **mais vendidos primeiro** e as linhas **sem valor** agrupadas no topo, com o aviso; (3) **sugerir** o destino (alta confiança, a revisar, ignorar) e **aceitar** uma a uma ou todas as de alta confiança; (4) **marcar como item de revenda e ligar** na hora (decisão 28); (5) só deixar **continuar** sem pendentes.

## 2. Escopo

**Dentro:** a `PairingView`, a tabela, a escolha do destino, o aceite e os cartões, sobre as rotas da Sales 03 e 04.

**Fora:** conferência (Sales 14); criar fichas (o pareamento só liga a fichas existentes; "Duplicar ficha" é sugestão fora da série, acordo §7).

## 3. Inventário do Figma

Frame `649:2` (tabela no padrão final do estoque, `figma/LINKS.md`).

| Elemento | Texto exato |
|----------|-------------|
| Topo | "Voltar para o envio"; "Pareamento dos Produtos"; etapas "Envio · Pareamento · Conferência · Confirmação" e "Etapa 2 de 4" |
| Cartão de cobertura | "COBERTURA DA RECEITA" `92%` "da receita gera baixa de estoque" · `88%` "das unidades" · `R$ 740,00` "em Ignorados (8%)" |
| Cartão de pendências | `12` "produtos pendentes" |
| Abas e ações | "Pendentes (12)", "Pareados (151)", "Ignorados (6)"; busca "Buscar produto..."; botão "Aceitar todas as sugestões (5)" |
| Colunas | "Produto do caixa" · "Vendido" · "Ligar a" · "Sugestão" (e a ação "Aceitar") |
| Grupo no topo | "Sem valor de venda" · "Pode ser brinde ou item de combo. Confira antes de ligar." |
| Linha | Nome ("NHOQUE AO MOLHO BOLONHESA RODIZIO"); "Código 001548"; "4 un" e "sem valor" (ou "R$ 313,89"); campo "Ficha, insumo ou Ignorar"; selo "Alta" / "Revisar" / "Ignorar" e o texto "Ficha: Nhoque ao Molho Bolonhesa (REC-063)"; botão "Aceitar" |
| Grupo seguinte | "Mais vendidos" · "Ordenados pela receita, para a cobertura subir mais rápido." |
| Insumo não marcado | Campo "Insumo: Chopp Brahma"; abaixo "Este insumo ainda não é de revenda. Marcar como item de revenda e ligar"; "Sem sugestão de ficha" |
| Marcadores | "Marcador de opção (valor R$ 0,01)" e "Marcador (nome entre parênteses)" com selo "Ignorar" |
| Rodapé | "Página 1 de 2"; "Voltar"; "Ligue ou ignore os 12 produtos pendentes para continuar."; primário "Continuar para a conferência" |

**Divergências registradas (a aprovar):** (a) o frame não desenha a escolha aberta de "Ligar a": lista com busca em três grupos (§9.3); (b) a aba "Pareados" não está desenhada: as linhas mostram o destino com "Trocar" e "Desfazer" (§9.4); (c) os avisos "Ficha inativa", "Insumo inativo" e "Deixou de ser de revenda" são propostos; (d) "Ignorados" mostra a soma e o percentual da receita ignorada no cartão, como o frame.

## 4. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/sales/route.ts` | alterar | Rota filha `vendas-pareamento` (§5) |
| `frontend/src/features/sales/service.ts` | alterar | `resolveProducts`, `saveLink`, `deleteLink`, `acceptSuggestions`, `searchProductOptions` (§8) |
| `frontend/src/features/sales/types.ts`, `constants.ts` | alterar | Tipos do pareamento; tamanho de página (10), textos, chaves de cache |
| `frontend/src/features/sales/utils.ts` | alterar | Cobertura e contagens locais, grupos, busca (§9.1) |
| `frontend/src/features/sales/store.ts` | alterar | Estado do pareamento (§8) |
| `frontend/src/features/sales/schemas/pairing.schema.ts` | criar | Zod de `ResolveOut`, `LinkOut` e opções |
| `frontend/src/features/sales/composables/usePairing.ts`, `useProductOptions.ts` | criar | Resolver, ligar, desfazer, aceitar; busca de destinos (debounce) |
| `frontend/src/features/sales/components/CoverageCard.vue`, `PairingTable.vue`, `TargetPicker.vue`, `SuggestionCell.vue` | criar | Cartão de cobertura; abas, grupos, linhas e paginação; escolha do destino; selo, texto e "Aceitar" |
| `frontend/src/features/sales/views/PairingView.vue` | criar | A tela |
| `frontend/src/features/sales/views/PairingView.stories.ts`, `PairingView.test.ts` | criar | Stories (caso 18); casos 12 a 17 |
| `frontend/src/features/sales/schemas/pairing.schema.test.ts` | criar | Caso 01 |
| `frontend/src/features/sales/utils.test.ts`, `service.test.ts` | alterar | Casos 02 a 05; 06 e 07 |
| `frontend/src/features/sales/components/PairingTable.test.ts`, `TargetPicker.test.ts` | criar | Casos 08 a 10; 11 |

Fatos conferidos: o backend (Sales 03) devolve ordem, vínculos, sugestões, contagens e cobertura em `POST /links/resolve`; `POST /links` valida o destino e aceita `mark_as_resale`; `accept-suggestions` aplica só as de alta confiança; `GET /options/products?search=` (Sales 04) traz os três grupos com `category`. O estado do envio vem do `store.ts` da Sales 11; `usePostingDraftGuard` devolve ao envio se o estado se perdeu. `BaseCombobox` (já usado nos filtros de Movimentações), `BaseTable`, `BasePagination`, `BaseBadge`, `BaseTooltip`, `BaseButton` e `BaseAlert` existem. A cobertura local repete a regra do backend (Sales 03 §6.1).

## 5. Rota e navegação

`{ path: 'novo/pareamento', name: PAIRING_ROUTE_NAME, component: () => import('./views/PairingView.vue'), meta: { title: 'Pareamento' } }` como filha de `vendas`. "Voltar para o envio" e "Voltar" levam a `NEW_POSTING_ROUTE_NAME` (o envio continua preenchido); "Continuar para a conferência" leva a `REVIEW_ROUTE_NAME` quando a rota existir (Sales 14). Sem estado, o guarda volta ao envio.

## 6. Contrato consumido

| Chamada | Uso |
|---------|-----|
| `POST /sales/links/resolve` | Uma vez ao entrar, com as linhas do estado |
| `POST /sales/links` | Ligar ou trocar o destino de um produto |
| `DELETE /sales/links/{id}` | Desfazer |
| `POST /sales/links/accept-suggestions` | "Aceitar todas as sugestões" |
| `GET /sales/options/products?search=` | Lista do campo "Ligar a" |

| Código | Mensagem na tela |
|--------|------------------|
| `LINK_TARGET_INVALID` (422) | A mensagem do servidor ("Escolha uma ficha ativa de prato final.", "O item de revenda precisa estar em unidades (un).", "Este insumo não é um item de revenda.") sob o campo da linha; o destino volta ao anterior |
| `LINK_NOT_FOUND` (404) | "Este vínculo já não existe." e a linha volta a pendente |
| `IMPORT_DUPLICATED_CODES` (422) no `resolve` | Volta ao envio com a mensagem |
| Rede / 5xx | "Não foi possível salvar o vínculo. Tente de novo." na linha; "Não foi possível carregar o pareamento." com "Tentar novamente" na tela |

## 7. Schemas e tipos

`pairing.schema.ts` valida `ResolveOut`, `LinkOut`, `SuggestionOut` e `ProductOptionsOut` (Sales 03 §5, Sales 04 §5). `ProductRow` = `ProductOut` com `quantity`, `unit_price`, `revenue` como decimais em texto. Tipos: `PairingProduct`, `LinkTarget`, `SuggestionConfidence`, `PairingTab = 'pending' | 'paired' | 'ignored'`.

## 8. Dados

`usePairing` chama `resolveProducts(rows)` ao entrar e guarda `products`, `coverage` e `counts` no `store.ts` (`pairing`). **Depois de cada ação o estado local é atualizado sem novo `resolve`** (5.000 linhas por ação seria caro): `saveLink` devolve o `LinkOut` que troca o produto para `linked`/`ignored`; `deleteLink` o devolve a `pending` ou `suggested` (a sugestão original é guardada no produto); `acceptSuggestions` devolve um `ResolveOut` completo que **substitui** a lista. Cobertura e contagens são **recalculadas localmente** (`computeCoverage`, `computeCounts`, §9.1). As opções do campo vêm de `useProductOptions(search)` (`queryKey` `['sales', 'options', term]`, debounce 300 ms, mínimo 2 caracteres, `staleTime` curto).

## 9. Componentes

1. **`utils.ts`:** `computeCoverage(products)` e `computeCounts(products)` (mesma regra do backend; um teste compara com os exemplos da Sales 03); `ignoredShare(products)` ("R$ 740,00" e "8%"); `groupProducts(products)` ("Sem valor de venda" primeiro, depois "Mais vendidos", ordem do backend); `matchesSearch(product, term)` (nome ou código, sem acento nem caixa).
2. **`CoverageCard.vue`:** percentual da receita (0 casa) com a frase, percentual das unidades, "R$ ... em Ignorados (N%)"; sem receita (`percent` nulo) mostra só as unidades e "Sem o total, a cobertura é mostrada só por unidades.". Cartão de pendências: "{N} produtos pendentes" ("1 produto pendente"; "Nenhum produto pendente").
3. **`TargetPicker.vue`:** `BaseCombobox` com placeholder "Ficha, insumo ou Ignorar"; ao abrir, primeiro "Ignorar" e depois os grupos "Fichas", "Itens de revenda" e "Insumos que ainda não são de revenda" (cada opção com nome e "REC-014 · Pizzas" ou "Insumo · Bebidas"); digitar busca no servidor (§8). Escolher ficha, insumo de revenda ou "Ignorar" **salva na hora** (`saveLink`, linha em carregamento); escolher um insumo **não marcado** mostra "Insumo: Chopp Brahma" e, abaixo, "Este insumo ainda não é de revenda." com o botão **"Marcar como item de revenda e ligar"** (salva com `mark_as_resale`).
4. **`PairingTable.vue`:** abas "Pendentes (N)", "Pareados (N)", "Ignorados (N)" (`BaseSegmentedControl`), busca, "Aceitar todas as sugestões (N)" (N = pendentes com sugestão de **alta confiança**; some em 0), a tabela do §3 com os grupos como linhas de cabeçalho e paginação de **10** linhas. **Pareados:** "Ligar a" mostra o destino (ficha "REC-014 · Pizza de Calabresa G" ou insumo) com **"Trocar"** (reabre o seletor) e **"Desfazer"** (`deleteLink`); avisos `RECIPE_INACTIVE` "Ficha inativa", `ITEM_INACTIVE` "Insumo inativo", `ITEM_NOT_RESALE` "Deixou de ser de revenda", cada um com tooltip ("A venda ainda baixa o estoque por esta ficha."). **Ignorados:** o produto e "Desfazer".
5. **`SuggestionCell.vue`:** selo "Alta" (verde), "Revisar" (âmbar) ou "Ignorar" (neutro) com o texto ("Ficha: Nome (REC-063)", "Marcador de opção (valor R$ 0,01)", "Marcador (nome entre parênteses)") e "Aceitar" (`saveLink` com o alvo sugerido); sem sugestão: "Sem sugestão de ficha".
6. **`PairingView.vue`:** topo, `PostingStepper`, os dois cartões, a tabela e o rodapé: "Voltar", "Ligue ou ignore os {N} produtos pendentes para continuar." (sem pendências: "Tudo pareado. Você pode continuar.") e **"Continuar para a conferência"**, habilitado só sem pendentes.

## 10. Ações e erros

Cada ação mostra carregamento só na linha; falha desfaz a mudança local e mostra o erro do §6 na linha. "Aceitar todas" mostra carregamento no botão e, em erro (tudo ou nada), "Nenhuma sugestão foi aplicada." mais o motivo. Voltar ao envio e retornar não perde os vínculos (salvos no servidor); a tela chama `resolve` de novo ao entrar.

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | O `resolve` roda ao entrar e depois o estado é local (evita reenviar até 5.000 linhas a cada vínculo) |
| D2 | Salvar na hora, sem botão "Salvar" (decisão 25: o vínculo vale sem confirmar o lançamento) |
| D3 | "Marcar como item de revenda e ligar" é botão na linha, depois de escolher o insumo (como no frame; a marcação muda o cadastro do insumo e fica explícita) |
| D4 | Página de 10 linhas (o frame mostra "Página 1 de 2" para 12 pendentes) |
| D5 | Sugestão "Revisar" nunca entra em "Aceitar todas" (decisão 26) |
| D6 | Continuar só sem pendentes, contando sugestões não aceitas (decisão 25) |

## 12. Ajustes em outras specs e regras

**Sales 04, revisão 3** (feita): `category` nas opções. **Inventory 25:** o item de revenda marcado aqui aparece no estoque com o selo "Revenda". Nenhum teste existente quebra.

## 13. Critérios de aceite

- [ ] A tela mostra a cobertura, as abas com contagens, o grupo "Sem valor de venda" no topo e "Mais vendidos" depois, com os textos do §3.
- [ ] Ligar a uma ficha, a um insumo de revenda e a "Ignorar" salva na hora e atualiza a cobertura e as contagens sem recarregar a lista.
- [ ] "Aceitar" e "Aceitar todas as sugestões" aplicam só as de alta confiança (a amostra do caixa sugere "Ignorar" para os 5 produtos a R$ 0,01 e os 3 nomes entre parênteses; fluxo V2).
- [ ] "Marcar como item de revenda e ligar" marca o insumo e liga (fluxo V4); o insumo passa a aparecer no registro manual.
- [ ] "Continuar" só habilita sem pendentes; a nota do contador "Pizza grande" é explicada na conferência (Sales 14).
- [ ] `vue-tsc`, lint, `npm run test` verdes; `axe` sem violações; verificação visual em 1440 e 390 px.

## 14. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `pairing.schema.test.ts` | `ResolveOut` completo e sem `suggestion`/`link` | Aceitos; campo obrigatório faltando é rejeitado |
| 02 | `utils.test.ts` | `computeCoverage` com os números da Sales 03 (caso 07) | Receita 100 de 200 → 50.0%; unidades 11 de 21 → 52.4% |
| 03 | `utils.test.ts` | `computeCounts` e `ignoredShare` | Contagens por status; "R$ 740,00" e "8%" para o exemplo |
| 04 | `utils.test.ts` | `groupProducts` | "Sem valor de venda" primeiro; a ordem do backend preservada |
| 05 | `utils.test.ts` | `matchesSearch("calabresa", ...)` com "CALABRESA G" e código "774" | Casa por nome e por código, sem acento nem caixa |
| 06 | `service.test.ts` | `saveLink` com `mark_as_resale` e `ignore` | Corpo `LinkIn` correto (sem ids no `ignore`) |
| 07 | `service.test.ts` | `searchProductOptions` | `search` na query; resposta validada |
| 08 | `components/PairingTable.test.ts` | Abas e contagens; busca | "Pendentes (12)"... ; filtra por nome |
| 09 | `components/PairingTable.test.ts` | Grupos e paginação | "Sem valor de venda" e "Mais vendidos"; "Página 1 de 2" com 10 por página |
| 10 | `components/PairingTable.test.ts` | "Aceitar todas" com N = 5; sem alta confiança | Botão com "(5)"; some em zero |
| 11 | `components/TargetPicker.test.ts` | Abrir, digitar "pizza", escolher ficha; escolher insumo não marcado | `saveLink` com a ficha; o insumo mostra a mensagem e o botão "Marcar como item de revenda e ligar" |
| 12 | `views/PairingView.test.ts` | Entrar sem estado | Volta ao envio com o aviso |
| 13 | `views/PairingView.test.ts` | Ligar uma linha | Linha vai para "Pareados"; cobertura e contagem sobem; sem novo `resolve` |
| 14 | `views/PairingView.test.ts` | Erro `LINK_TARGET_INVALID` | Mensagem na linha; o destino volta ao anterior |
| 15 | `views/PairingView.test.ts` | "Desfazer" | `DELETE` e a linha volta a pendente (com a sugestão original) |
| 16 | `views/PairingView.test.ts` | "Continuar" com pendentes e sem | Desabilitado com o texto "Ligue ou ignore os N produtos pendentes para continuar."; habilitado depois; navega a `REVIEW_ROUTE_NAME` quando existe |
| 17 | `views/PairingView.test.ts` | "Marcar como item de revenda e ligar" | `POST /links` com `mark_as_resale: true`; o destino aparece pareado |
| 18 | `views/PairingView.stories.ts` | Stories "Pendentes", "Pareados", "Sem valor no topo", "Tudo pareado" | `axe` sem violações |

> **Revisão (2026-11-20) — UI 15:** a barra de busca e filtros passa a ser o `BaseFilterBar` (uma linha quando cabe; senão a busca na largura total e os filtros embaixo) e o contador "Exibindo N ..." sai da barra, a pedido do usuário: o intervalo "Exibindo X a Y de N ..." fica só no rodapé da tabela (`BaseTableFooter`). Ver [UI 15](../../components/completed/SPEC-15-FILTER-BAR-UI.md).
