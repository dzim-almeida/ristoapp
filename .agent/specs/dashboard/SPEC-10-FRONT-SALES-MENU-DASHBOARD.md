# Dashboard 10 — Frontend: vendas e cardápio (desempenho, CMV unitário e convite para quem nunca lançou venda)

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (escrita em 2026-12-03; "Menos vendidos", filtro de categoria aberto e tablet/celular sem frame, ver P9) |
| Camada       | Frontend |
| Dependências | Dashboard 04 (`GET /dashboard/sales-menu`) e Dashboard 07 (base) |
| Bloqueia     | — |
| Referência   | [Acordo do dashboard](../../docs/dashboard/ACORDO.md) decisões 13 a 20, 42, 43, 49, 51 e 53; Figma P1 `1677:1513`, P2 `1702:1293`, P2-A `1702:1951`, E1 `1712:1317` |

> **Revisão 1 (2026-12-05) — decisão 74 do acordo (frame GI3):** o "CMV unitário do cardápio" leva o `TimeBasisChip` "Hoje" ao lado do título; o "Desempenho de vendas" não leva selo. A referência do card é o selo "Ficha atual" do frame (decisão 68), no lugar de "Ficha de hoje".

---

## 1. Objetivo

Montar a seção "Vendas e cardápio": **"Desempenho de vendas"** (ranking dos pratos, segue o período, com cobertura e filtro de categoria) e **"CMV unitário do cardápio"** (ficha de hoje, não segue o período). Para quem nunca lançou venda (decisão 42), o primeiro card some, o cardápio ocupa a linha inteira (seção "Cardápio") e entra o **card informativo** com "Consultar vendas" (decisão 43).

## 2. Escopo

**Dentro do escopo**
- Os dois cards, o filtro de categoria na URL, os estados (P1, P2, P2-A, E1) e o card informativo.
- Tabela do cardápio com os rótulos e cores da ficha (decisão 51).
- Os atalhos (§6).

**Fora do escopo**
- Calcular ranking, cobertura, CMV% ou classificação: vem do backend.
- Os textos finais do card informativo: valem os do frame P2 (lidos no Figma na implementação); o que não está no frame é "proposta".

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/dashboard/schemas/sales-menu.schema.ts` | criar | Zod do `SalesMenuOut` |
| `features/dashboard/composables/useSalesMenu.ts` | criar | Query com `category` da URL (`?cat=`) |
| `features/dashboard/components/SalesPerformanceCard.vue` | criar | Ranking, cobertura e filtro (§5.1) |
| `features/dashboard/components/RankingList.vue` | criar | Linhas do ranking |
| `features/dashboard/components/MenuCostsCard.vue` | criar | Tabela do cardápio (§5.2) |
| `features/dashboard/components/SalesInviteCard.vue` | criar | Convite (§5.3) |
| `features/dashboard/components/SalesMenuSection.vue` | criar | Junta e decide o layout (§5.4) |
| `features/dashboard/constants.ts`, `utils.ts` | alterar | `DESTINATIONS.salesMenu`, `HEALTH_LABELS` |
| `features/dashboard/views/DashboardView.vue`, `fixtures.ts`, `README.md` | alterar | Usa a seção; fixtures; arquivos novos |
| Testes do §9 | criar | — |

Conferido no código (2026-12-03):
- `shared/components` tem `BaseTable`, `BaseSelect`, `BaseSegmentedControl`, `BaseBadge`, `BaseEmptyState`, `BaseAlert`; a ficha usa os rótulos "Lucrativo", "Equilibrado" e "Alerta CMV" (decisão 51); `health` chega como `profitable|balanced|alert`.
- Rotas de destino: `fichas-tecnicas`, `ficha-tecnica` (`:recipeId`), `vendas`; `vendas-novo` é o lançamento.

## 4. Contrato consumido

`GET /dashboard/sales-menu?…&category=all|resale|<id>` (Dashboard 04 §5). A URL da página guarda o filtro em `?cat=` (`todas` omite, `revenda`, ou o `id`); valor inválido cai em `todas`.

## 5. Componentes e textos

### 5.1. Desempenho de vendas (`performance != null`)

- Título "Desempenho de vendas", **filtro de categoria** (`BaseSelect` com "Todas", as `category_options` e "Revenda") e, quando o estado é `partial`, o aviso **"Cobertura parcial"** (E1: "{covered_days} de {days} dias com vendas lançadas"; lançamento que cruza a borda: "{left_out_postings} lançamento(s) fora do período").
- Lista `top` (até 5): posição, nome, quantidade (sem unidade comum: "{n} porções" para ficha, "{n} un." para revenda; proposta) e faturamento quando não nulo. Linha de faturamento do período no rodapé só com `revenue`. Alternância **"Mais vendidos | Menos vendidos"** (`BaseSegmentedControl`) mostra `bottom` na segunda; sem `bottom` (≤ 5 pratos), o controle não aparece (proposta, "Menos vendidos" sem frame).
- Linha discreta **"{n} fichas ativas sem venda no período"** quando `dishes_without_sales > 0` (decisão 15). Nunca aparece com cobertura parcial nem em "Revenda".
- `no_sales`: padrão A, "Nenhuma venda lançada neste período" (proposta; o frame P2-A traz o formato) com o link "Ver vendas".
- Atalho "Ver vendas" → `vendas`.

### 5.2. CMV unitário do cardápio (`menu_costs`)

- Título "CMV unitário do cardápio" com o selo "Ficha atual" (decisões 13 e 68) e, discreto, **"{n} fichas com custo incompleto"** quando `missing_cost_count > 0` (decisão 53); a dica explica "um insumo sem custo conta como zero e o CMV% pode estar menor que o real".
- Tabela `BaseTable` de até 5 linhas: **Prato · Custo · Preço · Lucro · CMV%** (por porção). O CMV% leva a classificação da ficha (`BaseBadge`: Lucrativo, Equilibrado, Alerta CMV, mesmas cores da ficha); linha com `missing_cost` leva um ícone de aviso com `aria-label="Custo incompleto"`. Legenda "até 28% · 28–35% · acima de 35%".
- Lucro é o "Lucro líquido unitário", **sem nota explicativa** (decisão 20).
- Clique na linha abre a ficha (`ficha-tecnica`); "Ver fichas técnicas" abre `fichas-tecnicas`.
- `total_dishes == 0`: padrão A, "Nenhuma ficha com preço".

### 5.3. Convite para quem nunca lançou venda (`uses_sales == false`)

`SalesInviteCard` com o título, o texto e a ação **"Consultar vendas"** (→ `vendas`) do frame P2 (`1702:1293`); não aparece para quem já lançou venda, em nenhum estado (decisão 43).

### 5.4. Layout

Quem usa vendas: os dois cards lado a lado (P1), seção "Vendas e cardápio". Quem nunca lançou venda: seção **"Cardápio"**, o CMV unitário na linha inteira e o convite (P2). O título da seção vem de `uses_sales`.

## 6. Destinos

`vendas`, `fichas-tecnicas`, `ficha-tecnica` (`recipeId`); nomes em `DESTINATIONS.salesMenu`, conferidos contra o router por teste.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O filtro de categoria mora na URL (`?cat=`) e refaz a consulta da seção | Compartilhar o link mantém o recorte; a seção é uma rota só e o cardápio é refeito sem custo relevante |
| D2 | "Menos vendidos" como alternância sobre os mesmos 5 itens | O backend já devolve `bottom`; sem frame, o controle é o mínimo (P9) |
| D3 | Quantidade sem unidade comum | Porção e unidade de revenda não se somam; o ranking é por quantidade dentro do que cada linha significa |
| D4 | "Fichas com custo incompleto" no lugar de "sem preço" | Decisão 53 (Tech-spec 20 D1) |

## 8. Critérios de aceite

- [ ] O ranking mostra até 5 pratos, avisa cobertura parcial e a contagem de fichas sem venda só com cobertura integral.
- [ ] O filtro por categoria (Todas, categoria, Revenda) recorta o ranking e persiste na URL.
- [ ] O CMV unitário mostra 5 fichas por CMV% decrescente, com classificação, e não muda com o período.
- [ ] Quem nunca lançou venda vê "Cardápio" em linha inteira e o convite; nunca vê "Desempenho de vendas".
- [ ] Os estados P1, P2, P2-A e E1 conferem com os frames no navegador (skill `verify`).
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes.

## 9. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `sales-menu.schema.test.ts` | Aceita com e sem `performance`; recusa `health` desconhecido |
| 2 | `SalesPerformanceCard.test.ts` | Filtro de categoria com "Todas", as categorias e "Revenda"; muda a query |
| 3 | `SalesPerformanceCard.test.ts` | `partial`: aviso "Cobertura parcial" com os números certos |
| 4 | `SalesPerformanceCard.test.ts` | `dishes_without_sales` mostra a linha só quando maior que zero e informado |
| 5 | `SalesPerformanceCard.test.ts` | `no_sales`: vazio no padrão A com "Ver vendas" |
| 6 | `RankingList.test.ts` | Posição, nome, quantidade e faturamento; faturamento nulo some |
| 7 | `RankingList.test.ts` | Alternância "Mais vendidos | Menos vendidos"; sem `bottom`, sem o controle |
| 8 | `MenuCostsCard.test.ts` | Colunas, classificação e cor por `health`; legenda |
| 9 | `MenuCostsCard.test.ts` | `missing_cost` com ícone e `aria-label`; contador "n fichas com custo incompleto" |
| 10 | `MenuCostsCard.test.ts` | Clique na linha abre a ficha; "Ver fichas técnicas" |
| 11 | `MenuCostsCard.test.ts` | Sem fichas: "Nenhuma ficha com preço" |
| 12 | `SalesInviteCard.test.ts` | Texto e ação do frame; navega para `vendas` |
| 13 | `SalesMenuSection.test.ts` | `uses_sales` verdadeiro: dois cards lado a lado; falso: "Cardápio" em linha inteira + convite, sem desempenho |
| 14 | `SalesMenuSection.test.ts` | `?cat=` inválido cai em "Todas"; mudar a categoria refaz só esta seção |
| 15 | `SalesMenuSection.test.ts` | Carregando, erro com "Tentar novamente" |
| 16 | `constants.test.ts` | Os nomes de rota existem no router |
| 17 | `SalesMenuSection.stories.ts` | P1, P2, P2-A, E1 |
| 18 | `MenuCostsCard.test.ts` | Selo "Hoje" junto do título e "Ficha atual" |
