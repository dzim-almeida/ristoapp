# Purchasing 07 — Sugestão de Compras no rascunho (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 06 de frontend](./SPEC-06-FRONT-PURCHASE-DRAFT-PURCHASING.md) (editor, `addLine`, `PurchaseLineRow`); [Purchasing 03](./SPEC-03-RECOMMENDATIONS-PURCHASING.md) (backend, Rev. 1: `GET /purchases/recommendations` sem quantidade nem valor) |
| Bloqueia     | — |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 3, 11 e 19; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) P-02, §8, §12; Figma **Pedidos 01 · Novo pedido** (`2112:1725`), cartão "Sugestão de Compras" (`2112:2234`) ([LINKS](../../../docs/purchasing/figma/LINKS.md), decisão 3); [revisões da Onda 2](../../../docs/purchasing/figma/REVISOES-ONDA-2.md) §3; estados sem frame aprovados em 2026-12-18 |

> **Revisão 1 (2026-12-19, usuário):** o cartão passa de âmbar para a cor da marca em tom bem suave; as linhas têm colunas de largura fixa (Estoque, Uso médio, Previsão, Incluir) com o nome da coluna uma vez no cabeçalho (no celular o nome fica sob o valor); quantidades com duas casas e `un` sempre inteira (`6 un`, `3,70 kg/dia`).
>
> **Gate:** verificação contra a pilha real **não verificada** até a Purchasing 03 (backend); até lá, API simulada.
>
> **Revisão 1 (2026-12-19) — implementada.** Desvios: (1) a linha vinda da sugestão aplica o preço de referência do fornecedor quando a lista de fornecedores chega (observador no `PurchaseLineRow`, só para linhas com `packages: null`); (2) o foco em "Quantidade" da linha nova foi feito no `PurchaseDraftEditor` (`addAndFocus`), valendo também para a busca. `DraftLine.packages` aceita `null` (nota também na Purchasing 06). **Não verificado:** navegador e pilha real.

## 1. Objetivo

Mostrar no rascunho os **insumos que precisam ser comprados** (P-02, decisão 19), num cartão acima de "Insumos da compra": estoque, uso médio, "Acaba em ~N dias" com data prevista ou "Abaixo do mínimo", e **Incluir**, que põe o insumo na compra com o fornecedor sugerido e **quantidade em branco** (sem quantidade nem valor, Purchasing 03 Rev. 1). A sugestão incluída sai da lista.

## 2. Escopo

**Dentro:** cartão "Sugestão de Compras" no slot `recommendations` do `PurchaseDraftEditor` (Purchasing 06 §9.2), na Nova compra e no rascunho; leitura `GET /purchasing/purchases/recommendations`, schema, chave e consulta; os 4 primeiros e "Ver todas as N"; Incluir; lista sem os insumos já na compra; estados (carregando, erro sem travar o rascunho, sem base de consumo, nenhuma sugestão, todas já incluídas); linha incluída com estoque e uso preenchidos e fardos lidos ao abrir (§8.4).

**Fora:** quantidade, fardo ou valor sugeridos; filtros, estratégias (Abastecer, Esvaziar, Ideal) e "Adicionar todos" (acordo §7); configurar janela e dias-alvo; sugestão na compra Feita (o cartão só existe no rascunho).

## 3. Figma (resumo)

Cartão "Sugestão de Compras" (`2112:2234`, lido em 2026-12-18): cabeçalho com `Sparkles`, título "Sugestão de Compras", chip com o número (= sugestões ainda não na compra) e botão "Ver todas as N" (`ChevronDown`, fantasma) / "Mostrar menos" (`ChevronUp`), só com mais de 4; linha: nome, "SKU · categoria", "12,5 kg" / "estoque", "3,7 kg/dia" / "uso médio", chip "Acaba em ~3 dias" + "previsão 21/12" ou "Abaixo do mínimo" + "mínimo 5 L", botão "Incluir" (`Plus`, borda vermelha); fornecedor saiu do cartão (vem preenchido na linha incluída). **Diferenças:** fundo e bordas laranja do frame → tokens `amber` (depois, marca suave, Rev. 1); os dois chips são `BaseBadge amber` com `Clock` (sem tom laranja separado, UI-01); linhas em `bg-surface`. **Sem frame (desenho mínimo aprovado, proposta §3.10):** sem base de consumo, nenhuma sugestão, carregando, erro, celular.

## 4. Arquivos afetados

`frontend/src/features/purchasing/`: **alterar** `constants.ts` (`RECOMMENDATIONS_COLLAPSED`, textos), `types.ts` (`Recommendation`, `Recommendations`), `utils.ts` + `utils.test.ts` (casos 1 a 5), `service.ts` + `service.test.ts` (casos 6 a 8), `components/PurchaseDraftEditor.vue` (preenche o slot) + `.test.ts` (17, 18), `components/PurchaseLineRow.vue` (fardos pelo `useItemPackages` quando a linha não as tem) + `.test.ts` (19); **criar** `schemas/recommendation.schema.ts`, `composables/useRecommendations.ts`, `composables/useItemPackages.ts`, `components/RecommendationsCard.vue` + `.test.ts` (9 a 16), `components/RecommendationRow.vue`.

Base: `RecommendationsOut` (Purchasing 03 Rev. 1) traz `generated_at`, `consumption_base`, `total`, `items[]` (`item`, `category`, `balance`, `projected_balance`, `daily_consumption`, `coverage_days`, `min_stock`, `max_stock`, `reasons`, `suggested_supplier`, `suggested_supplier_source`, `window`), **sem** preço, última compra nem fardos; `GET /inventory/items/{item_id}` devolve `ItemOut` com `packages[]` (`id`, `name`, `factor`, `factor_display`, `is_active`, `in_use`), para admin e estoquista.

## 5. Rota e navegação

Sem rota nova: o cartão vive na tela do rascunho (Purchasing 06 §5).

## 6. Contrato consumido

- `GET /purchasing/purchases/recommendations` → `SuccessResponse[RecommendationsOut]` (Purchasing 03 §4, §5); sem parâmetros; até 50 itens, o que acaba primeiro; `total` = quantos entrariam sem o limite; erros `FORBIDDEN_ROLE`, rede, 5xx, `INVALID_RESPONSE`: estado de erro **dentro do cartão**. `consumption_base = "none"` não é erro (Purchasing 03 D7). `projected_balance`, `daily_consumption`, `min_stock`, `max_stock` na unidade de exibição (`item.unit`), 3 casas; `coverage_days` 1 casa.
- `GET /inventory/items/{item_id}` → `ItemOut`; a tela lê só `packages`; erro: a linha oferece só as unidades com a dica do §8.4.

## 7. Schemas (`schemas/recommendation.schema.ts`)

`recommendationReasonSchema` = `coverage | below_min`. `recommendationSchema`: `item` (`itemRefSchema`), `category`, `balance`, `projected_balance`, `daily_consumption`, `coverage_days` (`decimalText`), `min_stock | null`, `max_stock | null`, `reasons` (≥ 1), `suggested_supplier | null`, `suggested_supplier_source | null`, `window` (`start`, `end`, `days`, `cycles` > 0, `last_count_code`). `recommendationsSchema`: `generated_at`, `window_min_days`, `target_days`, `consumption_base` (`ready | none`), `total`, `items` (≤ 50). `itemPackagesSchema` (linhas incluídas pela sugestão, não salvas): `packages: packageRefSchema.extend({ is_active })[]`.

## 8. Dados

- **8.1 `constants.ts`:** `RECOMMENDATIONS_COLLAPSED = 4`; `RECOMMENDATIONS_STALE_MS = 5 * 60_000` (a lista só muda com contagem e entrada; D8).
- **8.2 `service.ts`:** `getRecommendations()` e `getItemPackages(itemId)` (`GET /inventory/items/{id}` → fardos ativos por nome).
- **8.3 `utils.ts` (puras):** `visibleRecommendations(items, lineItemIds)` (sem os já na compra, ordem da API); `forecastBadge(rec, generatedAt)` → `{ label, detail }`: com `coverage` em `reasons`: "Acaba em ~N dias" | "Acaba em ~1 dia" | "Acaba em menos de 1 dia" (cobertura < 1), detalhe "previsão dd/mm" (`generated_at + coverage_days`, fuso do navegador), N = cobertura arredondada half up; só `below_min`: "Abaixo do mínimo", detalhe "mínimo {min_stock} {unidade}"; um selo por linha; `dailyText(rec)` ("3,7 kg/dia"); `lineFromRecommendation(rec)` → `DraftLine` com quantidade `''`, medida = unidade de exibição, `supplierId = suggested_supplier?.id ?? null`, `category`, `stock { balance, projected_balance, daily_consumption, coverage_days }`, `packages: null`, `referencePrice: null` até a lista de fornecedores chegar (Purchasing 06 §8.3), `lastPurchase: null`. `DraftLine.packages` aceita `null` ("desconhecidas").
- **8.4 `useItemPackages(itemId, enabled)`:** `useQuery` com `purchasingKeys.itemPackages(itemId)` (`['purchasing','item-packages',itemId]`), só com a linha aberta **e** `line.packages === null`; carregando ou erro: o select mostra só as unidades (erro: dica "Não foi possível carregar os fardos." com "Tentar novamente"); depois de salvar a linha passa a ter `packages` pela Rev. 2 da Purchasing 02.
- **8.5 `useRecommendations()`:** `useQuery` com `purchasingKeys.recommendations()` e `staleTime` acima; só montada no rascunho.

## 9. Componentes

- **9.1 `RecommendationsCard.vue`** (props `lineItemIds`, `phone`; emite `include(line: DraftLine)`): fundo e borda do §3; cabeçalho `Sparkles`, `h2` "Sugestão de Compras", `BaseBadge` com o número de `visibleRecommendations`, e "Ver todas as N" / "Mostrar menos" (`BaseButton ghost`, `aria-expanded`) com mais de 4; lista dos 4 primeiros ou todos; com `total > 50`: "Mostrando as 50 que acabam primeiro." Estados: carregando = cabeçalho sem número e 3 `BaseSkeleton`; erro = `BaseAlert danger` compacto com "Tentar novamente" (o rascunho segue); `consumption_base = "none"` = "As sugestões aparecem depois de duas contagens validadas do estoque." (sem número nem lista); `items` vazio = "Nenhum insumo precisa de compra agora."; todas na compra = "Todas as sugestões já estão na compra." Incluir: `emit('include', lineFromRecommendation(rec))`; o editor chama `addLine` (linha no fim, aberta, foco em "Quantidade", Purchasing 06 §9.5); a sugestão sai da lista; remover a linha a devolve.
- **9.2 `RecommendationRow.vue`:** `bg-surface`, borda `amber-border`: nome (negrito) e "SKU · categoria"; estoque (`projected_balance` com unidade, negrito, "estoque" embaixo, à direita); uso médio (`dailyText`, "uso médio"); `BaseBadge amber` com `Clock` e `forecastBadge.label` com o `detail` embaixo; "Incluir" (`BaseButton secondary size="sm"`, `Plus`, `aria-label` "Incluir {insumo} na compra"), desabilitado com 100 linhas ("Limite de 100 insumos por compra."). Celular: nome em cima; estoque, uso e selo numa linha que quebra; "Incluir" em largura total.

## 10. Ações e erros

Incluir = linha nova na compra, sem chamar a API (vai no próximo salvar); erro da leitura = estado de erro no cartão, rascunho segue; cozinheiro não chega aqui (Purchasing 05); erro dos fardos = só unidades, dica e "Tentar novamente" (§8). Nenhuma escrita.

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | A sugestão incluída some da lista; o número do cabeçalho conta as que restam (LINKS, decisão 3) |
| D2 | Um selo por linha: "Acaba em" quando há `coverage`, senão "Abaixo do mínimo" (decisão 2 do design) |
| D3 | "~N dias" com N arredondado; menos de 1 dia → "Acaba em menos de 1 dia"; data = `generated_at + coverage_days` |
| D4 | Tons `amber` (depois marca suave, Rev. 1) para o cartão e os selos; a spec vence o hex do frame |
| D5 | Estados sem base, sem sugestão e todas incluídas mostram uma frase no cartão (o cartão não some; proposta §3.10) |
| D6 | Erro da sugestão fica no cartão, sem travar o rascunho (a sugestão é ajuda; T-03) |
| D7 | Linha vinda da sugestão lê os fardos ao abrir (`GET /inventory/items/{id}`); o preço vem dos fornecedores da linha (Purchasing 06 §8.3) |
| D8 | `staleTime` de 5 minutos |

## 12. Ajustes em outras specs e docs (ao concluir)

`docs/purchasing/SUMMARY.md` e `CHANGELOG.md`; `specs/purchasing/README.md`; `features/purchasing/README.md`; Purchasing 06 de frontend (nota: `DraftLine.packages` aceita `null`; `useItemPackages`).

## 13. Critérios de aceite

- [x] O rascunho e a Nova compra mostram o cartão "Sugestão de Compras" entre "Dados da compra" e "Insumos da compra", como o frame 01.
- [x] Cada sugestão mostra nome, "SKU · categoria", estoque, uso médio e um selo ("Acaba em ~N dias" com a previsão, ou "Abaixo do mínimo" com o mínimo).
- [x] "Incluir" põe o insumo na compra com o fornecedor sugerido e a quantidade em branco, e a sugestão some; remover a linha a traz de volta.
- [x] "Ver todas as N" mostra todas e "Mostrar menos" volta às 4.
- [x] Estados: carregando, erro com "Tentar novamente" sem travar o rascunho, sem base, nenhuma sugestão, todas incluídas.
- [x] A linha incluída lê os fardos ao abrir; com erro, oferece as unidades.
- [x] Em 390 px as sugestões empilham, com "Incluir" em largura total.
- [x] `npm run test`, `vue-tsc -p tsconfig.app.json` e `lint` passam; `check_harness` sem achados.
- [x] Verificação no navegador contra o cartão do frame `2112:1725` em 1280, 768 e 390 px com a API simulada; pilha real **não verificada** até a Purchasing 03 (backend).

## 14. Casos de teste

**`utils.test.ts`**
1. `visibleRecommendations` tira os insumos já na compra e mantém a ordem da API.
2. `forecastBadge` com `coverage` 2,6 → "Acaba em ~3 dias", "previsão {generated_at + 2,6 dias}"; 1,2 → "~1 dia"; 0,4 → "Acaba em menos de 1 dia".
3. `forecastBadge` só com `below_min` → "Abaixo do mínimo", "mínimo 5 L"; com os dois motivos, o de cobertura.
4. `dailyText`: "3,7 kg/dia", "6 un/dia".
5. `lineFromRecommendation`: quantidade em branco, unidade de exibição, fornecedor sugerido (ou nenhum), `stock` preenchido, `packages` `null`.

**`service.test.ts`**
6. `getRecommendations` lê o exemplo da Purchasing 03 §4.
7. `consumption_base: "none"` com `items: []` é aceito; motivo desconhecido → erro de validação.
8. `getItemPackages` devolve só as ativas, por nome.

**`components/RecommendationsCard.test.ts`**
9. Mostra as 4 primeiras e "Ver todas as 6"; clicar mostra as 6 e "Mostrar menos".
10. Linha com estoque, uso médio e o selo certo.
11. "Incluir" emite a linha com o fornecedor sugerido.
12. Insumo já na compra não aparece; o número do cabeçalho desconta.
13. Sem base: a frase das duas contagens, sem lista.
14. Nenhuma sugestão; todas incluídas: as frases do §9.1.
15. Erro: alerta e "Tentar novamente" refaz a leitura.
16. Com 100 linhas na compra, "Incluir" fica desabilitado com a dica.

**`components/PurchaseDraftEditor.test.ts` (acrescentar)**
17. O cartão fica entre "Dados da compra" e "Insumos da compra".
18. Incluir uma sugestão acrescenta a linha aberta e a tira do cartão; remover a linha a devolve.

**`components/PurchaseLineRow.test.ts` (acrescentar)**
19. Linha sem `packages`: ao abrir, lê os fardos e as acrescenta ao select; com erro, só as unidades e a dica.
