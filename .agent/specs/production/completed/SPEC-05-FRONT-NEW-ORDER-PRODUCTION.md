# Production 05 — Nova Produção

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-29) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Production 01, Production 04 |
| Bloqueia     | Production 06 |
| Referência   | [Acordo](../../../docs/production/ACORDO.md) decisões 2, 3, 10, 12, 17, 19, 33 e 38; Figma `Nova Produção - Seleção de Preparos` (`480-286`), com a tabela "Insumos" de `Ordem de Produção #OP-2026-084` (`480-2`) levada para cá (decisão 10), em [`figma/LINKS.md`](../../../docs/production/figma/LINKS.md); [Production 01](./SPEC-01-MODULE-ORDER-OPENING-PRODUCTION.md) §4 e §5 |

> **Revisão 1 (2026-10-29) — implementação e conferência visual:** (1) **Fonte visual:** plano B da skill `design` (Figma MCP sem autenticação): `Nova Produção - Seleção de Preparos.svg` e a tabela "Insumos" de `Ordem de Produção #OP-2026-084` (copiado sem o `#`), renderizados a 1280 px e comparados com a tela real. **Divergências justificadas:** o campo de volume usa o `BaseField` com o rótulo "Quantidade" acima, e não o rótulo em linha "Quantidade / Lote:" do Figma (padrão dos formulários do app; o "Lote" saiu pela decisão 12); a busca mantém o rótulo "Buscar sub-receita" só para leitores de tela, porque o Figma não tem rótulo visível. (2) **Defeito achado no navegador e corrigido:** depois de escolher uma ficha, o texto digitado continuava no campo (o `ComboboxInput` do Reka guarda o próprio texto; a prop `search` não o controla); a busca agora é remontada com uma `key` nova a cada escolha. (3) O `BaseDecimalInput` grava o volume com as 3 casas ("3.000") ao montar; o caso 12 espera esse texto. (4) A story `NewProductionView` tem a página vazia e três stories de composição (cards e tabela "Insumos" com disponível, parcial e em falta), porque a seleção vive no composable da página e não dá para pré-carregá-la. (5) Conferido no navegador com dado real: busca por nome e categoria, escolha por clique e por teclado, prévia consolidada de duas fichas (Tomate "Parcial" com 9 kg pedidos e 5 kg livres), botão desabilitado com a dica, abertura de duas OPs (OP-2026-005 e OP-2026-006, na ordem enviada) com o aviso na Visão Geral, 375 px sem rolagem horizontal e axe-core sem violações. (6) Fora da lista: `utils.ts` ganhou `trimDecimal` e `createdNotice`; `fixtures.ts` ganhou as fichas escolhidas e a prévia; os testes dos componentes ficaram em `components/new-order.test.ts`.

> **Revisão 2 (2026-12-04) — Production 21:** a prévia da Nova Produção não mostra mais saldo livre, status nem "Estoque OK"/"Atenção necessária": as colunas são Insumo, Qtd. necessária e Usar primeiro (até 3 lotes, "Nenhum lote válido" no semi sem lote, "—" no bruto). O cartão da receita perde o selo de estoque e o confirmar só depende de receita válida; sai a recusa `INSUFFICIENT_FREE_STOCK`.

---

## 1. Objetivo

Trocar a tela provisória de `/producao/nova` pela **Nova Produção**: buscar sub-receitas ativas, montar a seleção com o volume de cada uma, ver ao vivo a prévia consolidada dos insumos contra o saldo livre e abrir as OPs de uma vez (decisões 2, 10 e 12).

## 2. Escopo

**Dentro do escopo:** busca de sub-receitas, cards da seleção com o volume, prévia consolidada, cartão "Responsável", rodapé com as ações, abertura e volta para a Visão Geral com o aviso dos códigos.

**Fora do escopo:** impressora, lote e etiquetas (acordo §7); Prato Final (decisão 3).

## 3. Inventário: o que o Figma mostra

| Elemento | Nesta spec |
|----------|------------|
| Breadcrumb "Início › Produção › Nova Produção" | "Início › Produções › Nova Produção" (rota) |
| "Impressora: Conectado" no cabeçalho | Sobra de design (acordo §7) |
| Botão "← Voltar para Produção" | "Voltar para Produções" → Visão Geral |
| Título "Nova Produção" | `h1` |
| Subtítulo "Preencha as informações técnicas para o controle de estoque e preparo. Pesquise fichas técnicas de pratos e subproduções para montar o lote da cozinha." | "Escolha as sub-receitas e o volume de cada uma. Os insumos ficam reservados até a produção ser concluída ou cancelada." (sem pratos nem lote, decisão 3) |
| Cartão "Buscar Ficha Técnica" / "Selecione subproduções ativas ou pratos finalizados para adicionar à ordem" / busca "Buscar por prato, código ou subprodução..." | "Buscar Ficha Técnica" / "Selecione sub-receitas ativas para adicionar à produção" / `BaseCombobox` "Buscar sub-receita por nome, categoria ou ingrediente..." (a busca da API não tem código, Tech-spec 04) |
| Cartão "Pedidos" com o chip "#OP-2026-085" e "1 receitas selecionadas" | "Pedidos" / "Preparos selecionados para entrar em linha de produção"; o chip sai (o código só existe depois de criar, decisão 33); "1 sub-receita selecionada" · "3 sub-receitas selecionadas" |
| Card da ficha: "SUBPRODUÇÃO • MOLHOS", chip "REC-001", selo "Insumos validados em estoque", nome, "Rendimento da Ficha: 3,0 L", campo "Quantidade / Lote: 3.0 L", menu `⋮` | "SUB-RECEITA • {CATEGORIA}", código, selo do status (§9.3), nome, "Rendimento da ficha: 3 L", campo "Quantidade" com a unidade (decisão 12, sem "Lote") e botão "Remover" no lugar do `⋮` (D2) |
| Tabela "Insumos" de `480-2`: "INSUMO CONSOLIDADO", "QTD. NECESSÁRIA", "SALDO EM ESTOQUE", "STATUS ESTOQUE" e rodapé "Há 2 insumos com saldo insuficiente ou parcial…" / "ATENÇÃO NECESSÁRIA" | Cartão "Insumos" entre "Pedidos" e "Responsável" (decisão 10); a coluna de saldo vira "Saldo livre"; rodapés da §9.4 |
| Cartão "Responsável" / "Identificação do operador autenticado no sistema para registro do lote" com avatar, nome e "Chef Executivo" | "Identificação do operador autenticado, registrada na ordem de produção"; avatar, nome e o papel ("Administrador", "Estoquista", "Cozinheiro"): o cargo ainda não existe (`useCurrentUser`, TODO dos cargos) |
| Rodapé: "Cancelar", "Limpar seleção", "1 preparos selecionados", "✓ Confirmar Pedido de Produção" | Mantidos, com a concordância ("1 sub-receita selecionada") |

Medidas finas pelo Figma MCP na implementação (skill `design` §1.2).

## 4. Estrutura de arquivos

```
frontend/src/features/production/
├── service.ts                          # ALTERAR — searchSubRecipes, getRecipe, previewOrders, openOrders
├── schemas/new-order.schema.ts         # CRIAR — prévia, abertura, ficha escolhida, sub-receita da busca
├── composables/
│   ├── useSubRecipeSearch.ts           # CRIAR — busca com espera de 300 ms, mínimo 2 letras
│   ├── useOrderSelection.ts            # CRIAR — fichas escolhidas, volumes, validação
│   ├── useOrderPreview.ts              # CRIAR — POST /orders/preview com espera de 400 ms
│   └── useOpenOrders.ts                # CRIAR — POST /orders e tradução dos erros
├── components/
│   ├── SelectedRecipeCard.vue          # CRIAR — card de uma ficha da seleção
│   ├── OrderPreviewTable.vue           # CRIAR — insumos consolidados
│   ├── StockStatusBadge.vue            # CRIAR — Disponível · Parcial · Em falta (reusado na Production 06)
│   └── OperatorCard.vue                # CRIAR — "Responsável"
└── views/NewProductionView.vue         # ALTERAR — troca a tela provisória
```

Testes ao lado; story `NewProductionView.stories.ts` com seleção disponível, parcial e em falta.

## 5. Rota e navegação

Rota `producao-nova` (Production 04). "Voltar para Produções" e "Cancelar" vão para a Visão Geral; a abertura também, com o aviso.

## 6. Contrato consumido

| Rota | Uso | Spec |
|------|-----|------|
| `GET /recipes/recipes?search&recipe_type=sub_recipe&status=active&page_size=10` | Sugestões da busca (todos os papéis) | Tech-spec 04 |
| `GET /recipes/recipes/{recipe_id}` | Rendimento e unidade da ficha escolhida (preenche o volume) | Tech-spec 03 |
| `POST /production/orders/preview` | Prévia ao vivo | Production 01 §4 |
| `POST /production/orders` | Abertura | Production 01 §4 |

## 7. Schemas

- `subRecipeOptionSchema`: `id`, `code`, `name`, `category: { name }` (só o que a sugestão mostra; o resto do item da lista é ignorado).
- `chosenRecipeSchema`: `id`, `code`, `name`, `category: { name }`, `yield_quantity`, `yield_unit: z.enum(['kg', 'l', 'un'])`, `is_active` (do `GET /recipes/recipes/{id}`).
- `orderPreviewSchema` e `createdOrderSchema` com os campos de `OrderPreviewOut` e `CreatedOrderOut` (Production 01 §5); `stockStatusSchema = z.enum(['available', 'partial', 'missing'])`.
- Volume: texto decimal > 0, até 3 casas, até 999999,999 (mesma regra do `OrderQuantity`).

## 8. Dados

- `useOrderSelection`: lista ordenada `{ recipe, quantity }`; ficha repetida não entra (a sugestão some da lista); até 20 (`SELECTION_MAX`); ao escolher, busca a ficha e preenche o volume com o rendimento dela.
- `useOrderPreview`: chave `productionKeys.preview(selection)`; só consulta com a seleção não vazia e todos os volumes válidos; espera de 400 ms depois da última mudança; `keepPreviousData` para a tabela não piscar.
- `useOpenOrders`: `POST /orders` com a seleção; sucesso → invalida `['production']` e `['inventory']` e navega para a Visão Geral com `state.productionNotice`.

## 9. Componentes

### 9.1. Página — `NewProductionView.vue`

Ordem: voltar, título e subtítulo; "Buscar Ficha Técnica"; "Pedidos"; "Insumos" (só com seleção); "Responsável"; rodapé. Seleção vazia: "Pedidos" mostra "Nenhuma sub-receita selecionada. Use a busca acima para começar."

### 9.2. Busca

`BaseCombobox` com o texto digitado; sugestões "{nome}" com a descrição "{REC-001} · {categoria}"; dica "Digite ao menos 2 letras."; vazio "Nenhuma sub-receita ativa encontrada."; ao escolher, a busca limpa. Com 20 fichas, o campo fica desabilitado com a dica "Limite de 20 sub-receitas por produção."

### 9.3. Card — `SelectedRecipeCard.vue`

Linha de cima: "SUB-RECEITA • {CATEGORIA}", chip do código, `StockStatusBadge` do `status` da OP na prévia: `available` "Insumos validados em estoque" (verde), `partial` "Saldo parcial" (âmbar), `missing` "Insumos em falta" (vermelho); sem prévia ainda, sem selo. Nome; "Rendimento da ficha: 3 L". À direita: `BaseDecimalInput` "Quantidade" (`places=3`, sufixo da unidade) e botão "Remover" (ícone `X`, rótulo acessível "Remover {nome}"). Volume inválido: mensagem no campo ("Informe um volume maior que zero.").

### 9.4. Insumos — `OrderPreviewTable.vue`

**Layout do Figma:** cartão e tabela "Insumos" do frame `480-2` (cabeçalho com ícone, colunas, selos de status à direita e rodapé com o resumo), movidos para esta tela (decisão 10). Mudam só o que as decisões pedem: "Saldo em estoque" vira "Saldo livre" (decisão 4) e os selos e textos de rodapé abaixo.

| Coluna | Conteúdo |
|--------|----------|
| Insumo | Nome; selo "Inativo" quando `is_active` false (decisão 20) e "Semi-preparado" quando `kind = semi_prepared` (decisão 6) |
| Qtd. necessária | `required_quantity` com a unidade |
| Saldo livre | `free_quantity` com a unidade; vermelho quando o status não é `available` |
| Status | `StockStatusBadge`: "Disponível" · "Parcial" · "Em falta" |

Rodapé: `can_open` → ícone de check e "Todos os insumos têm saldo livre suficiente para esta produção." à esquerda e "ESTOQUE OK" à direita (verde); senão, ícone de alerta e "Há {n} insumo(s) com saldo livre insuficiente ou parcial para esta produção." e "ATENÇÃO NECESSÁRIA" (vermelho). Carregando a primeira prévia: esqueleto. Erro da prévia: a mensagem no rodapé, com "Tentar de novo".

### 9.5. Responsável — `OperatorCard.vue`

Avatar, nome da sessão e o rótulo do papel (`ROLE_LABELS` próprio da feature, como `movements`).

### 9.6. Rodapé

"Cancelar" (secundário, volta), link "Limpar seleção" (esvazia a seleção), contagem "{n} sub-receita(s) selecionada(s)" e "Confirmar Pedido de Produção". O botão fica desabilitado com seleção vazia, volume inválido, prévia carregando ou `can_open` false (dica "Há insumos sem saldo livre suficiente."). Enviando: estado de carregamento, sem clique duplo.

## 10. Ações e erros

| Situação | Tela |
|----------|------|
| Sucesso | Visão Geral com o aviso "Ordem criada: OP-2026-085." ou "3 ordens criadas: OP-2026-085, OP-2026-086 e OP-2026-087." |
| `409 INSUFFICIENT_FREE_STOCK` (o livre mudou entre a prévia e a abertura) | Prévia recarregada; alerta com a mensagem da API e as linhas de `details` |
| `404 RECIPE_NOT_FOUND`, `422 RECIPE_INACTIVE` (`field = lines.{i}.recipe_id`) | Mensagem no card da linha `i` ("Esta ficha técnica está inativa."); o botão fica desabilitado até remover o card |
| `422` de validação no volume (`lines.{i}.quantity`) | Mensagem no campo do card |
| Outro erro | Alerta com a mensagem da API |

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Busca pela rota de lista das fichas, com rendimento lido da ficha escolhida | Sem endpoint novo (acordo §4.2); a lista não traz o rendimento |
| D2 | Botão "Remover" no lugar do menu `⋮` | É a única ação do card; um clique a menos |
| D3 | Botão de confirmar desabilitado quando a prévia mostra falta | A abertura seria recusada (`INSUFFICIENT_FREE_STOCK`); a tabela já diz o que falta |
| D4 | Prévia com espera de 400 ms | Digitar o volume não dispara uma requisição por tecla |
| D5 | Selo "Saldo parcial" para o status `partial` | O Figma só tem o selo verde; o âmbar segue o "ESTOQUE PARCIAL" da tabela de `480-2` |

## 12. Critérios de aceite

- [ ] Tela conforme a §3, conferida lado a lado com o frame `480-286` (e a tabela de `480-2`) a 1280 px (skill `design` §3), divergências justificadas.
- [ ] Seleção de várias sub-receitas com volume preenchido pelo rendimento; prévia consolidada ao vivo.
- [ ] Abertura cria as OPs e volta com o aviso dos códigos; erros da §10 nos lugares certos.
- [ ] Todos os papéis abrem.
- [ ] Casos da §13, `vue-tsc`, `lint`, suíte do frontend e story sem violações do axe.

## 13. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `new-order.schema.test.ts` | Prévia com uma OP e consolidado | Aceita |
| 02 | idem | Volume "0", "1,2345", "abc" | Recusados |
| 03 | `useOrderSelection.test.ts` | Escolher Molho (rende 3 L) | Card com volume "3"; repetida não entra; 21ª recusada |
| 04 | `useOrderPreview.test.ts` | Três mudanças de volume em 200 ms | Uma requisição |
| 05 | idem | Volume inválido num card | Sem requisição |
| 06 | `SelectedRecipeCard.test.ts` | Status `available`, `partial`, `missing` e sem prévia | Os três selos; nenhum |
| 07 | `OrderPreviewTable.test.ts` | Tomate `partial`, Alho `available` | Saldo livre do Tomate em vermelho; rodapé "Há 1 insumo…" e "ATENÇÃO NECESSÁRIA" |
| 08 | idem | Todos `available` | "Todos os insumos têm saldo livre suficiente…" e "ESTOQUE OK" |
| 09 | idem | Insumo inativo e semi-preparado | Selos "Inativo" e "Semi-preparado" |
| 10 | `NewProductionView.test.ts` | Seleção vazia | Mensagem de vazio; confirmar desabilitado; sem cartão "Insumos" |
| 11 | idem | `can_open` false | Confirmar desabilitado com a dica |
| 12 | idem | Abrir duas | `POST /orders` com as duas linhas; navega com "2 ordens criadas: OP-2026-085 e OP-2026-086." |
| 13 | idem | `409 INSUFFICIENT_FREE_STOCK` | Alerta com as linhas de `details`; prévia recarregada |
| 14 | idem | `422 RECIPE_INACTIVE` na linha 1 | Mensagem no segundo card |
| 15 | idem | "Limpar seleção" | Seleção vazia |
| 16 | `OperatorCard.test.ts` | Cozinheiro "Ana Souza" | Nome e "Cozinheiro" |
