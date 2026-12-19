# Purchasing 07 — Sugestão de Compras no rascunho (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 06 de frontend](./SPEC-06-FRONT-PURCHASE-DRAFT-PURCHASING.md) (editor do rascunho, `addLine`, `PurchaseLineRow`); [Purchasing 03](./SPEC-03-RECOMMENDATIONS-PURCHASING.md) (backend, Revisão 1: `GET /purchases/recommendations` sem quantidade nem valor) |
| Bloqueia     | — |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 3, 11 e 19; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) P-02, §8, §12; Figma **Pedidos 01 · Novo pedido** (`2112:1725`), cartão "Sugestão de Compras" (`2112:2234`) ([LINKS](../../../docs/purchasing/figma/LINKS.md), decisão 3 do usuário); [revisões da Onda 2](../../../docs/purchasing/figma/REVISOES-ONDA-2.md) §3; estados sem frame aprovados em 2026-12-18 |

> **Revisão 1 (2026-12-19):** (pedido do usuário) o cartão passa da cor âmbar para a cor da marca em tom bem suave; as linhas têm colunas de largura fixa (Estoque, Uso médio, Previsão, Incluir) com o nome de cada coluna uma vez no cabeçalho, e no celular o nome fica sob o valor; as quantidades têm duas casas e a unidade `un` é sempre inteira (`6 un`, `3,70 kg/dia`).

> **Gate:** a verificação contra a pilha real fica **não verificada** até a Purchasing 03 (backend) estar implementada. Até lá, API simulada.

---

## 1. Objetivo

Mostrar no rascunho os **insumos que precisam ser comprados** (P-02, decisão 19), num cartão acima de "Insumos da compra": estoque, uso médio, "Acaba em ~N dias" com a data prevista ou "Abaixo do mínimo", e **Incluir**, que põe o insumo na compra com o fornecedor sugerido e a **quantidade em branco** (sem quantidade nem valor sugeridos, Purchasing 03 Revisão 1). A sugestão incluída sai da lista.

## 2. Escopo

**Dentro do escopo**
- Cartão "Sugestão de Compras" no slot `recommendations` do `PurchaseDraftEditor` (Purchasing 06 §9.2), na Nova compra e no rascunho.
- Leitura `GET /purchasing/purchases/recommendations`, schema, chave e consulta.
- Os 4 primeiros e "Ver todas as N"; Incluir; a lista sem os insumos já na compra.
- Estados: carregando, erro (sem travar o rascunho), sem base de consumo, nenhuma sugestão, todas já incluídas.
- Linha incluída pela sugestão: estoque e uso já preenchidos; embalagens lidas ao abrir (§8.4).

**Fora do escopo**
- Quantidade, embalagem ou valor sugeridos: saíram (Purchasing 03 Revisão 1).
- Filtros, estratégias (Abastecer, Esvaziar, Ideal) e "Adicionar todos": fora do MVP (acordo §7; LINKS, divergências dos frames antigos).
- Configurar janela e dias-alvo: acordo §7.
- Mostrar a sugestão na compra Feita: o cartão só existe no rascunho.

---

## 3. Inventário do Figma

Cartão "Sugestão de Compras" do frame 01 (`2112:2234`), lido em 2026-12-18:

| Bloco | Frame | Esta spec |
|-------|-------|-----------|
| Cabeçalho | Ícone de brilho (`Sparkles`), título "Sugestão de Compras" (editado pelo usuário no arquivo), chip com o número ("6") | Igual; o número é o de sugestões que ainda não estão na compra (§9.1) |
| Botão do cabeçalho | "Ver todas as 6" (`ChevronDown`, fantasma) | "Ver todas as N" / "Mostrar menos" (`ChevronUp`); só com mais de 4 |
| Linha | Nome; "SKU · categoria"; "12,5 kg" / "estoque"; "3,7 kg/dia" / "uso médio"; chip "Acaba em ~3 dias" + "previsão 21/12", ou chip "Abaixo do mínimo" + "mínimo 5 L"; botão "Incluir" (`Plus`, borda vermelha) | Igual (§9.2) |
| Fundo e bordas | Laranja claro (`#fffaf5`, `#fed7aa`, `#fde0c2`), título `#9a3412` | Tokens `amber` (`bg-amber-soft`, `border-amber-border`, título `text-amber`); linhas em `bg-surface` (skill `design` §2.1) |
| Chips | "Acaba em" laranja (`#c2410c`), "Abaixo do mínimo" âmbar (`#b45309`) | Os dois `BaseBadge` `amber` com `Clock`: o sistema não tem um tom laranja separado (UI-01) |
| Fornecedor | Saiu do cartão (editado pelo usuário) | Não aparece; vem preenchido na linha incluída |

**Sem frame (desenho mínimo aprovado em 2026-12-18, proposta §3.10):** sem base de consumo, nenhuma sugestão, carregando, erro, celular.

---

## 4. Estrutura de arquivos

```
frontend/src/features/purchasing/
├── constants.ts                               # ALTERAR — RECOMMENDATIONS_COLLAPSED, textos (§8.1)
├── types.ts                                   # ALTERAR — Recommendation, Recommendations
├── utils.ts                                   # ALTERAR — forecastBadge, lineFromRecommendation, visibleRecommendations (§8.3)
├── utils.test.ts                              # ALTERAR — casos 1 a 5
├── service.ts                                 # ALTERAR — getRecommendations, getItemPackages (§8.2)
├── service.test.ts                            # ALTERAR — casos 6 a 8
├── schemas/
│   └── recommendation.schema.ts               # CRIAR — §7
├── composables/
│   ├── useRecommendations.ts                  # CRIAR — a consulta
│   └── useItemPackages.ts                     # CRIAR — embalagens de uma linha sem `packages` (§8.4)
├── components/
│   ├── RecommendationsCard.vue                # CRIAR — o cartão (§9.1)
│   ├── RecommendationsCard.test.ts            # CRIAR — casos 9 a 16
│   ├── RecommendationRow.vue                  # CRIAR — uma sugestão (§9.2)
│   ├── PurchaseDraftEditor.vue                # ALTERAR — preenche o slot `recommendations`
│   ├── PurchaseDraftEditor.test.ts            # ALTERAR — casos 17 e 18
│   ├── PurchaseLineRow.vue                    # ALTERAR — embalagens pelo `useItemPackages` quando a linha não as tem
│   └── PurchaseLineRow.test.ts                # ALTERAR — caso 19
```

Conferido (2026-12-18): o `RecommendationsOut` da Purchasing 03 Revisão 1 traz `generated_at`, `consumption_base`, `total` e `items[]` com `item`, `category`, `balance`, `projected_balance`, `daily_consumption`, `coverage_days`, `min_stock`, `max_stock`, `reasons`, `suggested_supplier`, `suggested_supplier_source` e `window`; **não** traz preço, última compra nem embalagens. `GET /inventory/items/{item_id}` devolve `ItemOut` com `packages[]` (`id`, `name`, `factor`, `factor_display`, `is_active`, `in_use`; `backend/src/modules/inventory/schemas/items.py:279`), para admin e estoquista.

---

## 5. Rota e navegação

Sem rota nova: o cartão vive na tela do rascunho (Purchasing 06 §5).

---

## 6. Contrato consumido

| Chamada | Resposta | Erros tratados |
|---------|----------|----------------|
| `GET /purchasing/purchases/recommendations` | `SuccessResponse[RecommendationsOut]` (Purchasing 03 §4, §5) | `FORBIDDEN_ROLE`, rede, 5xx, `INVALID_RESPONSE`: estado de erro **dentro do cartão** |
| `GET /inventory/items/{item_id}` | `SuccessResponse[ItemOut]`; a tela lê só `packages` | Erro: a linha oferece só as unidades, com a dica do §8.4 |

- Sem parâmetros. Até 50 itens, do que acaba primeiro; `total` diz quantos entrariam sem o limite.
- `consumption_base = "none"` não é erro: é o estado "sem base" (Purchasing 03 D7).
- `projected_balance`, `daily_consumption`, `min_stock` e `max_stock` vêm na unidade de exibição do insumo (`item.unit`), 3 casas; `coverage_days` com 1 casa.

---

## 7. Schemas (`schemas/recommendation.schema.ts`)

```ts
export const recommendationReasonSchema = z.enum(['coverage', 'below_min'])

export const recommendationSchema = z.object({
  item: itemRefSchema,
  category: z.string(),
  balance: decimalText,
  projected_balance: decimalText,
  daily_consumption: decimalText,
  coverage_days: decimalText,
  min_stock: decimalText.nullable(),
  max_stock: decimalText.nullable(),
  reasons: z.array(recommendationReasonSchema).min(1),
  suggested_supplier: supplierRefSchema.nullable(),
  suggested_supplier_source: suggestionSourceSchema.nullable(),
  window: z.object({
    start: isoDateTime,
    end: isoDateTime,
    days: decimalText,
    cycles: z.number().int().positive(),
    last_count_code: z.string(),
  }),
})

export const recommendationsSchema = z.object({
  generated_at: isoDateTime,
  window_min_days: z.number().int(),
  target_days: z.number().int(),
  consumption_base: z.enum(['ready', 'none']),
  total: z.number().int().nonnegative(),
  items: z.array(recommendationSchema).max(50),
})

// Lines added from a suggestion and not saved yet: only the packages of GET /inventory/items/{id}
export const itemPackagesSchema = z.object({
  packages: z.array(packageRefSchema.extend({ is_active: z.boolean() })),
})
```

---

> **Revisão 1 (2026-12-19):** implementada. Desvios: (1) a linha vinda da sugestão aplica o preço de referência do fornecedor quando a lista de fornecedores chega (observador no `PurchaseLineRow`, só para linhas com `packages: null`); (2) o foco em "Quantidade" da linha nova foi feito no `PurchaseDraftEditor` (`addAndFocus`), valendo também para a busca. `DraftLine.packages` aceita `null` (nota também na Purchasing 06). Não verificado: navegador e pilha real.

## 8. Dados

### 8.1. `constants.ts` (acréscimos)

```ts
export const RECOMMENDATIONS_COLLAPSED = 4 // rows shown before "Ver todas as N" (frame 01)
export const RECOMMENDATIONS_STALE_MS = 5 * 60_000 // the list changes only with counts and entries
```

### 8.2. `service.ts` (acréscimos)

```ts
getRecommendations(): Promise<Recommendations>   // GET /purchasing/purchases/recommendations
getItemPackages(itemId): Promise<PackageRef[]>   // GET /inventory/items/{id} → active packages, by name
```

### 8.3. `utils.ts` (acréscimos, funções puras)

```ts
visibleRecommendations(items, lineItemIds): Recommendation[] // without the items already in the purchase, API order
forecastBadge(rec, generatedAt): { label: string; detail: string }
// reasons has 'coverage' → label "Acaba em ~N dias" | "Acaba em ~1 dia" | "Acaba em menos de 1 dia" (coverage < 1),
//   detail "previsão dd/mm" (generated_at + coverage_days, browser time zone);
// only 'below_min' → label "Abaixo do mínimo", detail "mínimo {min_stock} {unidade}"
// N = coverage rounded half up to a whole number; one badge per row (user: "no máximo um chip por linha")
dailyText(rec): string                                     // "3,7 kg/dia"
lineFromRecommendation(rec): DraftLine
// quantity '', measure the display unit, supplierId = suggested_supplier?.id ?? null, category,
// stock { balance, projected_balance, daily_consumption, coverage_days }, packages null (unknown),
// referencePrice null until the supplier list loads (Purchasing 06 §8.3), lastPurchase null
```

`DraftLine.packages` passa a aceitar `null` ("desconhecidas"): a Purchasing 06 sempre as conhece (busca ou Revisão 2); a linha vinda da sugestão, não.

### 8.4. `useItemPackages(itemId, enabled)`

`useQuery` com `purchasingKeys.itemPackages(itemId)` (chave nova: `['purchasing', 'item-packages', itemId]`), só quando a linha está aberta **e** `line.packages === null`. Enquanto carrega, o select de unidade mostra só as unidades; com erro, também, e a dica "Não foi possível carregar as embalagens." com "Tentar novamente". Depois de salvar, a linha passa a ter `packages` pela Revisão 2 da Purchasing 02.

### 8.5. `useRecommendations()`

`useQuery` com `purchasingKeys.recommendations()`, `staleTime: RECOMMENDATIONS_STALE_MS`. Só é montada no rascunho.

---

## 9. Componentes

### 9.1. `RecommendationsCard.vue`

Props: `lineItemIds: string[]`, `phone`. Emite `include(line: DraftLine)`.

Cartão com fundo e borda `amber` (§3). Cabeçalho: `Sparkles`, título "Sugestão de Compras" (`h2`), `BaseBadge` com o número de `visibleRecommendations`, e à direita "Ver todas as N" / "Mostrar menos" (`BaseButton ghost`, `aria-expanded`), só com mais de `RECOMMENDATIONS_COLLAPSED`. Lista: os 4 primeiros ou todos. Com `total > 50`, abaixo da lista: "Mostrando as 50 que acabam primeiro."

| Estado | Mostra |
|--------|--------|
| Carregando | Cabeçalho sem número e 3 linhas `BaseSkeleton` |
| Erro | `BaseAlert danger` compacto com a mensagem e "Tentar novamente"; o resto do rascunho funciona |
| `consumption_base = "none"` | Texto "As sugestões aparecem depois de duas contagens validadas do estoque." (sem número, sem lista) |
| `items` vazio | "Nenhum insumo precisa de compra agora." |
| Todas já na compra | "Todas as sugestões já estão na compra." |

Incluir: `emit('include', lineFromRecommendation(rec))`; o editor chama `addLine` (a linha entra no fim, aberta, com o foco em "Quantidade", Purchasing 06 §9.5) e a sugestão sai da lista porque o insumo passou a estar nas linhas. Remover a linha da compra devolve a sugestão à lista.

### 9.2. `RecommendationRow.vue`

Linha `bg-surface` com borda `amber-border` e raio do cartão interno:

1. Nome (negrito) e "SKU · categoria".
2. Estoque: `projected_balance` com a unidade (negrito) e "estoque" embaixo, à direita.
3. Uso médio: `dailyText` e "uso médio" embaixo, à direita.
4. `BaseBadge amber` com `Clock` e o `forecastBadge.label`; embaixo o `detail`.
5. "Incluir": `BaseButton secondary size="sm"` com `Plus` e `aria-label` "Incluir {insumo} na compra".

Desabilitado (com a dica "Limite de 100 insumos por compra.") quando a compra tem 100 linhas.

Celular: o nome em cima; estoque, uso e o selo numa linha que quebra; "Incluir" em largura total.

---

## 10. Ações e erros

| Situação | Tela |
|----------|------|
| Incluir | Linha nova na compra, sem chamar a API (vai no próximo salvar) |
| Erro da leitura das sugestões | Estado de erro dentro do cartão (§9.1); o rascunho segue |
| Cozinheiro | Não chega aqui (rota de Compras, Purchasing 05) |
| Erro das embalagens | Só unidades no select, dica e "Tentar novamente" (§8.4) |

Nenhuma escrita nesta spec.

---

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A sugestão incluída some da lista; o número do cabeçalho conta as que restam | Decisão do usuário no design (LINKS, decisão 3: "Sugestão incluída sai da lista") |
| D2 | Um selo por linha: "Acaba em" quando há `coverage`; senão "Abaixo do mínimo" | "No máximo um chip por linha" (decisão 2 do design) |
| D3 | "~N dias" com N arredondado; menos de 1 dia → "Acaba em menos de 1 dia"; a data = `generated_at` + `coverage_days` | Texto aprovado ("Acaba em ~N dias", "previsão {dd/mm}"); `coverage_days` tem 1 casa; "~0 dias" não diz nada |
| D4 | Tons `amber` para o cartão e os dois selos | O sistema não tem laranja à parte (UI-01); a spec vence o hex do frame |
| D5 | Estados sem base, sem sugestão e todas incluídas mostram uma frase no cartão (o cartão não some) | Desenho aprovado (proposta §3.10): quem compra sabe que a sugestão existe e por que está vazia |
| D6 | Erro da sugestão fica no cartão, sem travar o rascunho | A sugestão é ajuda; montar a compra não depende dela (T-03) |
| D7 | Linha vinda da sugestão lê as embalagens ao abrir (`GET /inventory/items/{id}`) | A Purchasing 03 Revisão 1 tirou as embalagens da resposta; o preço vem dos fornecedores da linha (Purchasing 06 §8.3) |
| D8 | `staleTime` de 5 minutos | A lista só muda com contagem e entrada; voltar à aba não precisa reler |

## 12. Ajustes em outras specs e docs (ao concluir)

- `docs/purchasing/SUMMARY.md` e `CHANGELOG.md`; `specs/purchasing/README.md` (situação).
- `frontend/src/features/purchasing/README.md`: arquivos novos.
- Purchasing 06 de frontend: nota de revisão (`DraftLine.packages` aceita `null`; `useItemPackages`).

---

## 13. Critérios de aceite

- [x] O rascunho e a Nova compra mostram o cartão "Sugestão de Compras" entre "Dados da compra" e "Insumos da compra", como o frame 01.
- [x] Cada sugestão mostra nome, "SKU · categoria", estoque, uso médio e um selo ("Acaba em ~N dias" com a previsão, ou "Abaixo do mínimo" com o mínimo).
- [x] "Incluir" põe o insumo na compra com o fornecedor sugerido e a quantidade em branco, e a sugestão some; remover a linha a traz de volta.
- [x] "Ver todas as N" mostra todas e "Mostrar menos" volta às 4.
- [x] Estados: carregando, erro com "Tentar novamente" sem travar o rascunho, sem base, nenhuma sugestão, todas incluídas.
- [x] A linha incluída lê as embalagens ao abrir; com erro, oferece as unidades.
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
19. Linha sem `packages`: ao abrir, lê as embalagens e as acrescenta ao select; com erro, só as unidades e a dica.
