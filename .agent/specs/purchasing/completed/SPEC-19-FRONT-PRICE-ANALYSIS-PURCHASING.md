# Purchasing 19 — Análise de preços da compra Concluída (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 08](./SPEC-08-FRONT-RECEIVE-PURCHASE-PURCHASING.md) e [09](./SPEC-09-FRONT-PURCHASE-CLOSING-PURCHASING.md) de frontend (`PurchaseReceive`, a compra Concluída em leitura); [Purchasing 14](./SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS-PURCHASING.md) (base da série); backend [Purchasing 13](./SPEC-13-PRICE-ANALYSIS-PURCHASING.md) **com a Revisão 1** (`quantity_effect`, `without_reference_paid`, `not_received_estimated`, `estimated_total` por linha) |
| Bloqueia     | — (a Purchasing 18 liga para a vista pelo menu ⋯; funciona antes desta spec abrindo a compra) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 9, 10, 16, 17, 21 e 22; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) A-01 a A-03; decisão 7 do design da Onda 3 ([`LINKS.md`](../../../docs/purchasing/figma/LINKS.md)); [aprendizado do contrato](../../../docs/purchasing/learn/2026-12-19-design-field-without-contract-check-first.md). Frame **Compra 07 · Análise de preços (compra Concluída)** (`2149:2717`). **Sem frame:** redução de preço, nada recebido, `PURCHASE_NOT_COMPLETED`, celular |

> **Aprovada pelo usuário em 2026-12-19** ("Aprovo cada uma"), com os desenhos mínimos "proposta, a aprovar" (textos sem frame do §8.3 e estados do §9.6); o que o usuário pedir diferente na verificação visual entra como Revisão.
>
> **Gate (original):** não verificada contra a pilha real até a Purchasing 13 (com a Revisão 1) estar implementada; até lá, `axios-mock-adapter` e API simulada (ver a Revisão 1 no fim: a pilha real foi exercitada depois).

## 1. Objetivo

Na compra **Concluída**, um alternador **"Entregas · Análise de preços"** mostra a comparação entre o **preço de referência** congelado no "Feito" e o **preço pago** em cada entrega (A-01 a A-03): resumo com **Estimado**, **Pago** e **Diferença**, uma **barra** estimado × pago, um **texto** que separa o efeito do preço ("Os preços subiram R$ 2,70 (+1,3%) nos 5 insumos comparados.") do **resto da diferença** (insumo sem referência, o que não veio, a quantidade) e um **cartão por Pedido** com a tabela por insumo. Só leitura.

## 2. Escopo

**Dentro:** alternador na compra Concluída (`?vista=analise`); `GET /purchases/{id}/price-analysis`, schema e `usePriceAnalysis`; resumo (três valores, barra, legenda, explicação) e cartões por Pedido (cabeçalho com totais, tabela, rodapé com o efeito do preço no Pedido); textos montados só com campos da resposta, sem refazer a conta (identidade da Purchasing 13 §6.3); estados (carregando, erro, `PURCHASE_NOT_COMPLETED`, nada recebido, redução de preço, celular).

**Fora:** análise de compra Feita ou Cancelada (A-01); histórico de preço, gráficos, ordenação, busca, paginação, detalhe expandido (Purchasing 13 §2; `LINKS.md`); imprimir ou exportar.

## 3. Figma (resumo)

Frame **Compra 07 · Análise de preços (compra Concluída)** (`2149:2717`), lido pelo Figma MCP (`get_metadata`) em 2026-12-19; sem imagem (proxy): **comparação visual não verificada contra o frame**. Breadcrumb "Início › Compras › Compra" (título estático; o frame diz "CP-0041"); cabeçalho da 09 sem mudança ("Voltar para Compras", nome + "Concluída", "CP-0041 · Feita em … · Concluída em …"); alternador `BaseSegmentedControl` "Entregas" · "Análise de preços" (`legend` "Visão da compra", tom `brand`); resumo `BaseCard` com três blocos e divisória: "Estimado na compra" R$ 236,00 · "Pago" R$ 255,70 · "Diferença" +R$ 19,70; barra "Estimado" + "Diferença (a mais)" em vermelho; legenda ● "Estimado R$ 236,00" · ● "Pago a mais R$ 19,70" · "Pago R$ 255,70 · 108,3% do estimado"; explicação com ícone: "Os preços subiram R$ 2,70 (+1,3%) nos 5 insumos comparados." e "O resto da diferença (R$ 17,00) não é preço: +R$ 42,00 de Batata asterix, que não tinha preço de referência, e −R$ 25,00 de Rúcula, que não veio."; cartão por Pedido: `BaseIconTile` `Truck`, fornecedor, "4 insumos", à direita "Estimado R$ 95,80", "Pago R$ 114,90", "Diferença +R$ 19,10" ("Sem fornecedor" por último); colunas INSUMO · RECEBIDO · REFERÊNCIA · PAGO · DIFERENÇA POR UN. · IMPACTO; linha comparada ("Tomate italiano", "H-008 · Hortifrúti", "9 kg", "R$ 5,20/kg", "R$ 5,60/kg" e "R$ 50,40", "+R$ 0,40/kg" e "+7,7%", selo "+R$ 3,60"); sem referência (selo "Sem referência", "R$ 4,20/kg" e "R$ 42,00", "—" e "—"); não veio (selo "Não veio" `X`, referência, pago "—", o motivo, "fora dos totais"); "Valor corrigido" (`Pencil`) sob o nome; rodapé do Pedido "Os preços subiram R$ 2,10 (+3,0%) neste Pedido". **Diferenças:** unidades "maço" → do sistema; a API junta "não veio" e "recebimento estornado" em `cancelled`: a tela mostra "Não veio" com o motivo (D5); `AppHeader` existente.

**3.1 Campo × API (Purchasing 13 §5 com a Rev. 1; nenhum campo faltando):** Estimado, Pago, Diferença = `totals.estimated_total`, `paid_total`, `difference`; "108,3% do estimado" = `paid_total / estimated_total` **calculado na tela** (razão de dois totais da resposta, só para o texto; sem `estimated_total`, o texto sai); "Os preços subiram … nos 5 insumos" = `price_impact`, `price_impact_percent`, `compared_count`; "O resto da diferença (R$ 17,00)" = `difference − price_impact`; "+R$ 42,00 de Batata asterix" = linhas `received` com `reference_price = null` (`item.name`, `paid_total`; soma em `without_reference_paid`); "−R$ 25,00 de Rúcula" = linhas `cancelled` (`item.name`, `estimated_total` congelado; soma em `not_received_estimated`); efeito da quantidade (o frame não mostra) = `quantity_effect` (texto proposto §8.3); por Pedido = `orders[].estimated_total`, `paid_total`, `difference`, `price_impact`, `price_impact_percent`, `supplier`; "4 insumos" contado na tela (linhas com o mesmo `supplier.id`); recebido = `received_quantity_display` + `item.unit`; referência, pago, totais = `reference_price`, `paid_unit_price`, `paid_total`; diferença por un. e % = `unit_difference`, `unit_difference_percent`; impacto = `price_impact`; "Valor corrigido", "Não veio", motivo = `corrected`, `status = cancelled`, `cancel_reason`.

## 4. Arquivos afetados

`frontend/src/features/purchasing/`: **alterar** `constants.ts` (§8.1), `types.ts` (`PriceAnalysis`, `PriceAnalysisLine`, `PriceAnalysisTotals`), `utils.ts` + `utils.test.ts` (casos 1 a 9), `service.ts` + `service.test.ts` (10), `components/PurchaseReceive.vue` (alternador na Concluída e vista da análise) + `.test.ts` (13 a 16); **criar** `schemas/price-analysis.schema.ts` + `.test.ts` (11, 12), `composables/usePriceAnalysis.ts`, `components/PriceAnalysisPanel.vue` + `.test.ts` (17 a 22), `PriceAnalysisBar.vue`, `PriceAnalysisOrderCard.vue` + `.test.ts` (23 a 27). README da feature ganha as linhas.

Base: `PurchaseView` escolhe `PurchaseReceive` para toda situação que não é rascunho; `PurchaseReceive` tem o cabeçalho e o conteúdo da Concluída em leitura (09); `BaseProgress` tem um valor só (`role="progressbar"`), sem segmento de cor própria: a barra de dois segmentos fica na feature (D3); `formatMoney`, `formatDecimal`, `compareDecimal`; `UNIT_LABELS`, `itemMeta`, `orderKey`, `sortOrders` em `utils.ts`.

## 5. Rota e navegação

Sem rota nova; em `compras-compra`: `vista` = `analise` abre a Análise (ausente ou outro valor = "Entregas"); só vale na compra **Concluída** (ignorado nas outras situações); trocar de vista grava a URL com `router.replace` (sem empilhar histórico), recarregar mantém; o menu ⋯ da Visão Geral (18) abre a compra já com `?vista=analise`.

## 6. Contrato consumido

`GET /purchasing/purchases/{purchase_id}/price-analysis` → `SuccessResponse[PriceAnalysisOut]` (Purchasing 13 §5); erros: `PURCHASE_NOT_COMPLETED` (409), `PURCHASE_NOT_FOUND` (404), `FORBIDDEN_ROLE`, rede, 5xx, `INVALID_RESPONSE`. Valores em R$ com 2 casas; preços por unidade de exibição com 4 casas (a tela mostra 2, `formatMoney`); percentuais com 1 casa; todos como texto (`decimalText`). Sinais: `unit_difference`, `price_impact` e `difference` positivos = **pagou mais**. A leitura só acontece com a vista aberta (`enabled`); resposta em cache por compra (`purchasingKeys.priceAnalysis(id)`); a Concluída só muda por cancelamento posterior, que invalida `purchasingKeys.all`.

## 7. Schemas — `schemas/price-analysis.schema.ts`

- `totalsShape` (todos `decimalText`): `estimated_total`, `paid_total`, `difference`, `compared_estimated`, `compared_paid`, `price_impact`, `price_impact_percent` (nullable), `quantity_effect`, `without_reference_paid`, `not_received_estimated` (Purchasing 13 Rev. 1).
- `priceAnalysisLineSchema`: `purchase_item_id`, `position`, `item` (`itemRefSchema`), `supplier` (`supplierRefSchema | null`), `status` (`received|cancelled`), `cancel_reason | null`, `ordered_quantity_display`, `received_quantity_display | null`, `received_at | null`, `received_without_supplier`, `corrected`, `reference_price | null`, `reference_source | null`, `paid_unit_price | null`, `unit_difference | null`, `unit_difference_percent | null`, `estimated_total | null`, `estimated_for_received | null`, `paid_total | null`, `price_impact | null`.
- `priceAnalysisSchema`: `purchase_id`, `code` (`/^CP-\d{4,}$/`), `name`, `placed_at`, `completed_at`, `totals`, `items_count`, `compared_count`, `without_reference_count`, `cancelled_count`, `corrected_count`, `orders` (`totalsShape` + `supplier | null`), `items`.

## 8. Dados

- **8.1 `constants.ts`:** `PURCHASE_VIEW_OPTIONS` (`deliveries` "Entregas", `analysis` "Análise de preços"); `ANALYSIS_NAMES_MAX = 2` (até dois insumos pelo nome em "o resto da diferença"; mais viram "N insumos", proposta); `purchasingKeys.priceAnalysis(purchaseId)` (`['purchasing','price-analysis',purchaseId]`).
- **8.2 Service e composable:** `purchaseService.getPriceAnalysis(purchaseId)` (validado com `priceAnalysisSchema`); `usePriceAnalysis(purchaseId, enabled)` (`purchasingKeys.priceAnalysis`; sem nova tentativa em `PURCHASE_NOT_COMPLETED` e `PURCHASE_NOT_FOUND`).
- **8.3 `utils.ts` (puras; nenhuma soma de valores da resposta):** `signedMoney(value)` ("+R$ 19,70" | "−R$ 25,00" (U+2212) | "R$ 0,00"); `signedPercent(value | null)` ("+7,7%" | "−6,3%" | "0,0%"); `impactTone(value | null)` (`danger` pagou mais | `success` pagou menos | `neutral`); `paidShareText(totals)` ("Pago R$ 255,70 · 108,3% do estimado"; `null` com estimado 0); `priceEffectText(totals, comparedCount, scope: 'purchase'|'order')`: compra, > 0: "Os preços subiram R$ 2,70 (+1,3%) nos 5 insumos comparados." (aprovado); compra, < 0: "Os preços baixaram R$ 2,70 (−1,3%) nos 5 insumos comparados." (aprovado: "subiram/baixaram"); Pedido, > 0: "Os preços subiram R$ 2,10 (+3,0%) neste Pedido" (aprovado); Pedido, < 0: "Os preços baixaram R$ 2,10 (−3,0%) neste Pedido"; zero com comparados: "Os preços ficaram iguais nos N insumos comparados." / "… neste Pedido" (proposta); nenhum comparado: "Nenhum insumo tinha preço de referência para comparar." / "Nenhum insumo comparado neste Pedido." (proposta); singular "no 1 insumo comparado"; percentual omitido com `price_impact_percent` nulo; `restText(analysis)` (`null` quando `difference − price_impact` é 0; abre com "O resto da diferença (R$ 17,00) não é preço: " (aprovado), partes unidas por ", " e " e ", termina com "."; sem referência (recebidas com `reference_price` nulo, até `ANALYSIS_NAMES_MAX` por nome): "+R$ 42,00 de Batata asterix, que não tinha preço de referência" (aprovado); mais: "+R$ {without_reference_paid} de N insumos sem preço de referência" (proposta); não vieram (`cancelled` com `estimated_total`): "−R$ 25,00 de Rúcula, que não veio" (aprovado); mais: "−R$ {not_received_estimated} de N insumos que não vieram" (proposta); quantidade (`quantity_effect ≠ 0`): "+R$ X porque chegou mais do que o pedido" / "−R$ X porque chegou menos do que o pedido" (proposta)); `orderLines(analysis, order)` (linhas do Pedido: recebidas por posição, depois as canceladas; **implementada como `analysisOrderLines`**, Rev. 1); `analysisItemsNoun(count)` ("1 insumo" | "N insumos"). A soma das parcelas fecha com o "resto" pela identidade da 13 §6.3; a tela só escolhe o texto de cada parcela não zero.

## 9. Componentes

- **9.1 `PurchaseReceive.vue`:** só com `status === 'completed'`: abaixo do cabeçalho, `BaseSegmentedControl` (`legend` "Visão da compra", `tone="brand"`, `PURCHASE_VIEW_OPTIONS`) ligado a `?vista`; "Entregas" mostra o conteúdo da 08 e 09; "Análise de preços" troca o conteúdo por `PriceAnalysisPanel`; cabeçalho e `PurchaseClosedNotice` ficam nas duas vistas; nas outras situações nada muda.
- **9.2 `PriceAnalysisPanel.vue`** (prop `purchaseId`; `usePriceAnalysis`): (1) **resumo** (`BaseCard`): "Estimado na compra" (`formatMoney(estimated_total)`), "Pago" (`formatMoney(paid_total)`), "Diferença" (`signedMoney(difference)`, tom `impactTone`), com legendas aprovadas em cinza (D6): "preço de referência no Feito", "soma das entregas recebidas", "pago − estimado"; em coluna no celular, divisória no `sm`; (2) `PriceAnalysisBar` e legenda: ● "Estimado {R$}" · ● "Pago a mais {R$}" (com `difference > 0`) ou ● "Pago a menos {R$}" (proposta, `difference < 0`) · `paidShareText`; (3) **explicação** (fundo `surface-muted`, `Info`): `priceEffectText(totals, compared_count, 'purchase')` e, abaixo, `restText` quando não nulo; (4) um `PriceAnalysisOrderCard` por `orders` (ordem da API: fornecedores por nome, "Sem fornecedor" por último).
- **9.3 `PriceAnalysisBar.vue`** (props `estimated`, `paid`; barra de 12 px, cantos arredondados, `role="img"` com `aria-label` = `paidShareText`): pago **acima** do estimado (frame): segmento "Estimado" (`brand`; Rev. 1: tom neutro `text-muted`) ocupa `estimado / pago` e "Pago a mais" (`danger`) o resto; pago **abaixo** (sem frame, proposta): barra inteira = estimado, segmento "Pago" ocupa `pago / estimado` e o resto fica no fundo `surface-muted` ("Pago a menos"); igual: um segmento; estimado 0: sem barra. Larguras = proporção de dois totais da resposta (texto → número só para o estilo).
- **9.4 `PriceAnalysisOrderCard.vue`** (props `order`, `lines`; `BaseCard`): cabeçalho `BaseIconTile` `Truck`, fornecedor ou "Sem fornecedor", `analysisItemsNoun(lines.length)` embaixo, e à direita "Estimado", "Pago", "Diferença" (`signedMoney`, `impactTone`); tabela (`BaseTable`, `caption` "Análise de preços de {fornecedor}") com as colunas do §3: **comparada** (INSUMO nome + `itemMeta` + "Valor corrigido" (`BaseBadge info`, `Pencil`) com `corrected` e "Recebido sem fornecedor" (`neutral`, proposta) com `received_without_supplier`; RECEBIDO "9 kg"; REFERÊNCIA "R$ 5,20/kg"; PAGO "R$ 5,60/kg" e "R$ 50,40"; DIFERENÇA POR UN. `signedMoney(unit_difference)/kg` e `signedPercent`; IMPACTO `BaseBadge` com `signedMoney(price_impact)` no `impactTone`); **sem referência** (REFERÊNCIA `BaseBadge amber` "Sem referência"; DIFERENÇA POR UN. e IMPACTO "—"); **não veio** (`cancelled`: RECEBIDO `BaseBadge neutral` com `X` "Não veio"; REFERÊNCIA a congelada ou "Sem referência"; PAGO "—"; DIFERENÇA POR UN. o `cancel_reason` em cinza; IMPACTO "fora dos totais" em cinza); rodapé `Info` + `priceEffectText(order, comparados do Pedido, 'order')`; celular: cada linha vira cartão (nome e selos; "Recebido 9 kg · Referência R$ 5,20/kg"; "Pago R$ 5,60/kg · R$ 50,40"; "Diferença +R$ 0,40/kg (+7,7%) · Impacto +R$ 3,60"), cabeçalho empilha os três totais.
- **9.5 Tons (D4):** pagou mais `danger`, pagou menos `success`, igual ou sem valor `neutral` (Diferença do resumo e dos Pedidos e selo de Impacto).
- **9.6 Estados (proposta, a aprovar):** carregando = esqueletos do resumo e de um cartão de Pedido; erro = `BaseAlert danger` com a mensagem e "Tentar novamente"; `PURCHASE_NOT_COMPLETED` (compra deixou de ser Concluída, p. ex. cancelada em outra aba) = `BaseAlert info` com a mensagem do servidor ("A análise de preços fica disponível quando a compra é concluída."), a compra é relida e, sem ser Concluída, o alternador some; nada recebido (tudo cancelado) = resumo com "Pago R$ 0,00", barra só com o estimado no fundo, "Nenhum insumo tinha preço de referência para comparar." e o resto ("−R$ X de N insumos que não vieram"), Pedidos com linhas "Não veio"; redução de preço = "Os preços baixaram …", Diferença e Impacto verdes, barra do §9; cozinheiro = `forbidden`; celular = §9, alternador em largura total.

## 10. Ações e erros

`PURCHASE_NOT_COMPLETED` (409) → estado do §9; `PURCHASE_NOT_FOUND` (404) → "Compra não encontrada" da `PurchaseView`; `FORBIDDEN_ROLE`, rede, 5xx, `INVALID_RESPONSE` → alerta com "Tentar novamente". Nenhuma escrita.

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Alternador dentro da compra Concluída, com `?vista=analise` (decisão 7 do design; o menu ⋯ da 18 abre direto e recarregar mantém a vista) |
| D2 | A tela não soma valores da resposta; textos pelas parcelas da Purchasing 13 (Rev. 1, D10 dela); "N% do estimado" é a única conta, entre dois totais, só para exibir |
| D3 | Barra de dois segmentos na feature, não o `BaseProgress` (um valor e uma cor só); se outra tela pedir, promover numa spec da série UI |
| D4 | Pagou mais em vermelho, menos em verde, igual neutro |
| D5 | Toda linha `cancelled` mostra "Não veio" com o motivo (a API não separa "não veio" de "recebimento estornado"; separar pediria campo novo na 13) |
| D6 | Legendas aprovadas "preço de referência no Feito", "soma das entregas recebidas" e "pago − estimado" sob os três valores (lista de textos do `LINKS.md`; proposta, a aprovar) |
| D7 | Até dois insumos pelo nome em cada parcela do resto; mais viram "N insumos" (proposta, a aprovar) |
| D8 | Linhas que não vieram no fim de cada Pedido (o frame mostra a Rúcula por último) |

## 12. Ajustes em outras specs e docs (ao concluir)

[Purchasing 09 de frontend](./SPEC-09-FRONT-PURCHASE-CLOSING-PURCHASING.md) (nota: a Concluída ganha o alternador "Entregas · Análise de preços", 19); `docs/purchasing/SUMMARY.md` e `CHANGELOG.md`; README da feature; [índice](../README.md).

## 13. Critérios de aceite

- [ ] A compra Concluída mostra "Entregas · Análise de preços"; as outras situações não; `?vista=analise` abre e mantém a Análise.
- [ ] Resumo com Estimado, Pago e Diferença, a barra, a legenda e "Pago R$ X · N% do estimado".
- [ ] "Os preços subiram/baixaram R$ X (Y%) nos N insumos comparados." e o resto da diferença com as parcelas que não são zero, nos textos do §8.3.
- [ ] Um cartão por Pedido ("Sem fornecedor" por último) com os totais, a tabela do §9.4 e "… neste Pedido".
- [ ] Estados do §9.6; 390 px sem rolagem horizontal.
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passam.
- [ ] Navegador (skill `verify`) com a API simulada; pilha real **não verificada** até a Purchasing 13 com a Revisão 1 (backend).

## 14. Casos de teste

Fixtures fictícias com os números do frame: estimado R$ 236,00, pago R$ 255,70, `price_impact` R$ 2,70 (1,3%), 5 comparados, `without_reference_paid` R$ 42,00 (um insumo), `not_received_estimated` R$ 25,00 (um insumo), `quantity_effect` R$ 0,00.

**`utils.test.ts`**
1. `signedMoney`: "19.70" → "+R$ 19,70"; "-25.00" → "−R$ 25,00"; "0.00" → "R$ 0,00".
2. `signedPercent` e `impactTone` para positivo, negativo, zero e nulo.
3. `paidShareText` → "Pago R$ 255,70 · 108,3% do estimado"; estimado 0 → `null`.
4. `priceEffectText` da compra: subiram (o texto aprovado); baixaram; igual; nenhum comparado; singular.
5. `priceEffectText` do Pedido: "Os preços subiram R$ 2,10 (+3,0%) neste Pedido"; percentual nulo sem parênteses.
6. `restText` com os números do frame → "O resto da diferença (R$ 17,00) não é preço: +R$ 42,00 de Batata asterix, que não tinha preço de referência, e −R$ 25,00 de Rúcula, que não veio.".
7. `restText` com três insumos sem referência → "+R$ … de 3 insumos sem preço de referência"; com `quantity_effect` −16,45 → a parcela da quantidade.
8. `restText` com `difference = price_impact` → `null`.
9. `orderLines`: só as do fornecedor do Pedido; "Sem fornecedor" junta as de `supplier` nulo; recebidas por posição e as que não vieram no fim.

**`service.test.ts`**
10. `getPriceAnalysis` chama `/purchasing/purchases/{id}/price-analysis` e valida; sem `quantity_effect` → erro de validação.

**`schemas/price-analysis.schema.test.ts`**
11. Linha cancelada com os campos de recebimento nulos e `estimated_total` preenchido é aceita.
12. `status: 'pending'` é recusado.

**`components/PurchaseReceive.test.ts` (alterar)**
13. Concluída: o alternador com "Entregas" escolhido e o conteúdo de hoje.
14. Escolher "Análise de preços" grava `?vista=analise` e mostra o painel; "Entregas" volta.
15. Feita e Cancelada: sem alternador, mesmo com `?vista=analise` na URL.
16. Abrir com `?vista=analise` na Concluída mostra a Análise direto.

**`components/PriceAnalysisPanel.test.ts`**
17. Resumo: "Estimado na compra R$ 236,00", "Pago R$ 255,70", "Diferença +R$ 19,70" em vermelho, com as legendas.
18. Legenda da barra: "Estimado R$ 236,00", "Pago a mais R$ 19,70", "Pago R$ 255,70 · 108,3% do estimado"; a barra com o `aria-label`.
19. Explicação com as duas frases do frame.
20. Redução: "Os preços baixaram …", Diferença verde, "Pago a menos".
21. Nada recebido: "Pago R$ 0,00", a frase de nenhum comparado e o resto dos que não vieram.
22. `PURCHASE_NOT_COMPLETED`: o alerta `info` com a mensagem do servidor; erro de rede: "Tentar novamente" refaz a leitura.

**`components/PriceAnalysisOrderCard.test.ts`**
23. Cabeçalho: fornecedor, "4 insumos", "Estimado R$ 95,80", "Pago R$ 114,90", "Diferença +R$ 19,10".
24. Linha comparada: "9 kg", "R$ 5,20/kg", "R$ 5,60/kg" e "R$ 50,40", "+R$ 0,40/kg" e "+7,7%", selo "+R$ 3,60" em vermelho.
25. Linha sem referência: "Sem referência", "R$ 4,20/kg" e "R$ 42,00", "—" nas duas últimas.
26. Linha que não veio: "Não veio", a referência, "—", o motivo e "fora dos totais"; corrigida: "Valor corrigido".
27. Rodapé "Os preços subiram R$ 2,10 (+3,0%) neste Pedido"; "Sem fornecedor" no título do Pedido sem fornecedor.

> **Revisão 1 (2026-12-19):** implementada. Desvios: (1) a função de Pedido da §8.3 chama-se `analysisOrderLines` (já existe `orderLines` em `utils.ts`, do recebimento); (2) o frame mostra "H-008 · Hortifrúti", mas a referência do insumo na resposta (`itemRefSchema`) não traz a categoria: a linha mostra só "SKU H-008" (`analysisItemMeta`), sem linha quando não há SKU; (3) a cor `brand` do app é vermelha e se confundiria com o vermelho de "Pago a mais": o segmento e o ponto de "Estimado" (e o "Pago" da barra de redução) usam o tom neutro `text-muted`, e o "Pago a menos" o fundo `border`; (4) o resto da diferença negativo aparece com sinal ("O resto da diferença (−R$ 12,00) …") e, com duas ou mais parcelas, a junção é ", e" como no frame; (5) `PurchaseReceive` avisa a `PurchaseView` pelo evento `notCompleted` do painel e relê a compra (`purchasingKeys.purchase`), e sem nova tentativa em qualquer erro (`retry: false`, como as outras leituras da feature); (6) com insumo recebido sem fornecedor sem referência, "Recebido sem fornecedor" aparece como selo `neutral` (proposta aprovada). **Pilha real:** a Purchasing 13 (com a Revisão 1) já está no backend, então a Análise foi verificada no navegador com ela (1280 e 390 px): alternador, `?vista=analise` mantida ao recarregar, resumo, barra, os dois textos, três Pedidos (um "Sem fornecedor"), linha comparada com subida e com baixa, sem referência, "Não veio" com o motivo, compra em que nada veio e a compra Feita sem alternador. Não verificado no navegador: `PURCHASE_NOT_COMPLETED` (só Vitest) e a comparação com o frame `2149:2717`.
