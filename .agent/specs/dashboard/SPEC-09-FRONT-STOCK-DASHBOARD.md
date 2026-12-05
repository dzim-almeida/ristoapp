# Dashboard 09 — Frontend: estoque de hoje (rosca, abaixo do mínimo e riscos de vencimento)

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (escrita em 2026-12-03; vazios e tablet/celular sem frame, ver P9) |
| Camada       | Frontend |
| Dependências | Dashboard 03 (`GET /dashboard/stock`), Dashboard 07 (base) e 08 (tokens de cor dos gráficos); Inventory 41 (filtros novos de Estoque) e Production 23 (filtro "2 a 3 dias" de Lotes) |
| Bloqueia     | — |
| Referência   | [Acordo do dashboard](../../docs/dashboard/ACORDO.md) decisões 10 a 12, 44, 45, 49, 50 e 62; Figma P1 `1677:1513`, P2 `1702:1293`, E2 a E4, GH1 `1764:1521` (cores) |

> **Revisão 1 (2026-12-04) — decisão 62 do acordo:** a rosca usa os tokens de cor dos gráficos (Dashboard 08 §7.7).

> **Revisão 2 (2026-12-05) — decisão 74 do acordo (frame GI3):** os três cards ("Valor em estoque", "Estoque abaixo do mínimo" e "Riscos de vencimento") levam o `TimeBasisChip` "Hoje" ao lado do título, também no estado vazio.

> **Revisão 3 (2026-12-05) — decisão 77 do acordo do dashboard (F12 da `feat/count-and-label`):** o link "Zerados" abre `?nivel=below_minimum_out_of_stock&status=active` (no lugar de `?nivel=out_of_stock`), para abrir a mesma população do contador (Inventory 37, Revisão 2; Inventory 41, Revisão 1). O caso 9 confere esse `nivel`.

---

## 1. Objetivo

Montar a seção "Estoque", que mostra **a posição de agora** (não segue o seletor, decisão 2) com três cards: a **rosca do valor registrado por categoria**, **"Estoque abaixo do mínimo"** (zerados e com saldo) e **"Riscos de vencimento"** (Vencidos, Em 24 horas, 2 a 3 dias). Cada número abre a tela de destino já filtrada pela mesma população (decisão 11 do acordo).

## 2. Escopo

**Dentro do escopo**
- Os três cards e o estado de cada um, a partir de `stock` (Dashboard 03 §5).
- Rosca SVG própria, sem biblioteca (decisão 51); legenda com valor e percentual.
- Os links e os parâmetros de URL dos destinos (§6).

**Fora do escopo**
- Calcular valor, percentual ou faixa: vem pronto do backend.
- As telas de Estoque e de Lotes e os filtros novos delas (Inventory 41 e Production 23).
- Cores de severidade fora do que a decisão 50 define.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/dashboard/schemas/stock.schema.ts` | criar | Zod do `StockOut` |
| `features/dashboard/composables/useStock.ts` | criar | `useDashboardSection('stock', stockSchema)` |
| `features/dashboard/components/StockValueCard.vue` | criar | Rosca, legenda e cobertura (§5.1) |
| `features/dashboard/components/DonutChart.vue` | criar | SVG da rosca (§5.1) |
| `features/dashboard/components/BelowMinimumCard.vue` | criar | §5.2 |
| `features/dashboard/components/ExpiryRisksCard.vue` | criar | §5.3 |
| `features/dashboard/components/StockSection.vue` | criar | Junta os três e os estados |
| `features/dashboard/constants.ts`, `utils.ts` | alterar | `DESTINATIONS.stock`, paleta da rosca, `formatAsOf` |
| `features/dashboard/views/DashboardView.vue`, `fixtures.ts`, `README.md` | alterar | Usa `StockSection`; fixtures; arquivos novos |
| Testes do §9 | criar | — |

Conferido no código (2026-12-03):
- O Estoque filtra por `?nivel=` com os valores da API (`below_minimum`, `out_of_stock`, `critical`...), `?categoria=<id>`, `?status=active|inactive|all` (padrão **todos** na URL, enquanto a API padrão é ativos) e `?tipo=`; a página de Lotes está em `producao-lotes` e filtra por `?situacao=valido|vence-em-breve|vencido|esgotado` (`features/production/schemas/lots-filters.schema.ts`).
- Os contadores de nível e de vencimento contam **só insumos ativos** (Dashboard 03); por isso os links do "abaixo do mínimo" levam `status=active`. A rosca e "sem custo" incluem inativos com saldo; esses links **não** levam `status` (todos).

## 4. Contrato consumido

`GET /dashboard/stock` (Dashboard 03 §5): `StockOut`. Sem parâmetro de período. Erros: os da Dashboard 07 §7.5.

## 5. Componentes e textos

### 5.1. Valor em estoque (rosca)

- Título "Valor em estoque" (o do frame; acordo, decisão 68) com a data e a hora da posição ("Posição de 03/12/2026, 14:32") e "Última contagem completa em 29/11/2026" quando existe (decisão 10).
- **Rosca à esquerda**, valor registrado atual (`total_value`) no centro; **legenda** à direita com categoria, valor e `share_percent`. Até 6 fatias; a maior usa `--rs-chart-real` (o vermelho único dos gráficos, "Proteínas" no frame) e as seguintes `--rs-chart-theoretical`, `--rs-chart-mustard`, `--rs-chart-blue` e `--rs-chart-grey`, como no GH1; o que passar vira "Outras" (soma, cinza, sem clique) (proposta, sem frame). A categoria abre o Estoque com `?categoria={id}`.
- Cobertura: `items_without_cost > 0` mostra "{n} insumos com saldo sem custo" e o link "Ver insumos" para o Estoque com `?custo=sem` (Inventory 41); o valor mostrado é a parte conhecida (decisão 10).
- Vazio (`categories` vazio): padrão A, "Nenhum insumo com saldo".
- Acessível: `role="img"` com resumo ("Valor total R$ x em n categorias") e a legenda como lista; as fatias não dependem só de cor (rótulo e valor na legenda).

### 5.2. Estoque abaixo do mínimo

- Título "Estoque abaixo do mínimo", link "Ver insumos ›" (no lugar do botão, ajuste de 2026-12-03) e o selo "{total} insumos" (neutro).
- Duas partes que somam o total: **"{n} Zerados"** (urgente, vermelho claro) e **"{n} Com saldo, abaixo do mínimo"** (atenção, âmbar claro). Bloco com zero fica **neutro** (decisão 50).
- Cada número é um link: Zerados abre `?nivel=out_of_stock&status=active`; com saldo, `?nivel=below_minimum_with_balance&status=active`; o selo e "Ver insumos ›", `?nivel=below_minimum&status=active`.
- Tudo zero: "Nenhum insumo abaixo do mínimo" (padrão A, tom neutro).

### 5.3. Riscos de vencimento

- Título "Riscos de vencimento" e o selo "{expiring_total} a vencer" (soma de Em 24 horas e 2 a 3 dias; decisão 44).
- Três linhas sem sobreposição: **Vencidos** (vermelho claro), **Em 24 horas** (âmbar claro) e **2 a 3 dias** (neutro); número de lotes em cada uma. Um âmbar por card (decisão 50). Zero fica neutro.
- Links para Lotes (`producao-lotes`): Vencidos `?situacao=vencido`; Em 24 horas `?situacao=vence-em-breve`; 2 a 3 dias `?situacao=2-a-3-dias` (Production 23). A barra de uma linha não leva `status` porque Lotes não tem esse eixo.
- Aviso condicional (`unlotted_items > 0`): "{n} semi-preparados com saldo sem lote" (decisão 12), informativo e sem link (a população não é filtrável).
- Tudo zero: "Nenhum lote em risco" (padrão A).

### 5.4. `StockSection`

Linha com a rosca e, ao lado, os dois cards de alerta empilhados (P1). Cada card tem o carregamento e o erro do `DashboardSection`; falhar um não derruba os outros (a seção é uma rota, mas os três são um só `StockOut`, então um erro da rota afeta os três).

## 6. Destinos

`DESTINATIONS.stock` guarda os nomes de rota e os parâmetros em texto: `estoque`, `producao-lotes`. Um teste confere que os nomes existem no router e que os valores de `nivel` e `situacao` estão entre os que as telas de destino aceitam.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Os links dos alertas de nível levam `status=active`; o de "sem custo" e o da rosca, não | O contador de nível só conta insumos ativos (Dashboard 03), mas a lista do Estoque abre com "todos"; sem o `status`, o número do painel e o total da lista divergiriam (decisão 11 do acordo) |
| D2 | "Outras" agrupa a cauda da rosca | A rosca com 15 fatias não se lê; o design aprovado não tem o caso (proposta) |
| D3 | O aviso de semi-preparado sem lote não tem link | Não existe filtro que devolva exatamente essa população |
| D4 | Um erro de rota derruba os três cards da seção | São uma rota só (decisão 37: "falha sozinha" é por seção, não por card) |

## 8. Critérios de aceite

- [ ] A rosca mostra o valor por categoria, o total no centro e a cobertura de custo; cada categoria abre o Estoque dela.
- [ ] "Zerados" e "Com saldo" somam o total do selo, e cada número abre exatamente a mesma população (conferido no navegador).
- [ ] As três faixas de vencimento não se sobrepõem, "a vencer" é a soma das duas últimas e cada uma abre Lotes na mesma população.
- [ ] Contagem zero fica neutra; uma só âmbar por card.
- [ ] A seção ignora o seletor de período e mostra a data da posição.
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes; a tela confere com o frame P1 (skill `verify`).

## 9. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `stock.schema.test.ts` | Aceita o `StockOut`; recusa `share_percent` não numérico |
| 2 | `DonutChart.test.ts` | Uma fatia por categoria; ângulos proporcionais; sem categorias: nada |
| 3 | `DonutChart.test.ts` | `role="img"` com resumo; a legenda é uma lista |
| 4 | `StockValueCard.test.ts` | Total no centro, legenda com valor e %, data da posição e última contagem completa |
| 5 | `StockValueCard.test.ts` | Mais de 6 categorias: as demais viram "Outras" sem link |
| 6 | `StockValueCard.test.ts` | Cobertura "n insumos com saldo sem custo" e link `?custo=sem`; sem custo faltando, nada |
| 7 | `StockValueCard.test.ts` | Categoria leva a `estoque` com `categoria={id}` |
| 8 | `StockValueCard.test.ts` | Vazio no padrão A |
| 9 | `BelowMinimumCard.test.ts` | Selo, Zerados e Com saldo; os links levam o `nivel` e o `status=active` certos |
| 10 | `BelowMinimumCard.test.ts` | Zerado em destaque; zero fica neutro; tudo zero: "Nenhum insumo abaixo do mínimo" |
| 11 | `ExpiryRisksCard.test.ts` | Três faixas, selo "a vencer" = soma; links para Lotes com `situacao` |
| 12 | `ExpiryRisksCard.test.ts` | Aviso de sem lote só com `unlotted_items > 0`; tudo zero: "Nenhum lote em risco" |
| 13 | `StockSection.test.ts` | Carregando, erro com "Tentar novamente" e conteúdo |
| 14 | `StockSection.test.ts` | Mudar o período não muda os dados mostrados (a seção ignora o seletor) |
| 15 | `constants.test.ts` | `DESTINATIONS.stock`: nomes de rota existem; `nivel` e `situacao` são aceitos pelas telas |
| 16 | `StockSection.stories.ts` | P1, vazio, tudo zerado |
| 17 | `StockSection.test.ts` | Os três cards com o selo "Hoje" |
