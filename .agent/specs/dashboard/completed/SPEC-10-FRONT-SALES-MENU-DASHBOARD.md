# Dashboard 10 — Frontend: vendas e cardápio (desempenho de vendas do último ciclo e CMV unitário do cardápio)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07), com as stories com axe e a verificação visual adiadas para a passada final (pedido do usuário) |
| Camada       | Frontend |
| Dependências | Dashboard 04 (`GET /dashboard/sales-menu`), Dashboard 07 (base, `keepPrevious`) e 08 (tokens de cor) |
| Bloqueia     | — |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 13 a 20, 42, 43, 49, 51, 53, 74, 82, 86, 99, 112, 119 e 121; frames D1 (`1913:1251`), S1 (`1924:1252`), S2 (`1927:1264`), S5 (`1928:1465`), R1 (`1937:1326`) e R2 (`1937:1868`) do Figma `uQ1EIUdvEy6pG1Uu570cXb` |

> **Revisão 2 (2026-12-07) — ciclo fechado e frames finais (acordo, decisões 82, 86, 93, 99, 112, 117, 119 e 121):** (1) o "Desempenho de vendas" **segue o último ciclo fechado** (subtítulo "Unidades vendidas · ciclo 23/11 a 29/11"), sem seletor de período e **sem faturamento** (a linha de faturamento e "sem faturamento" saem; a resposta não traz receita); (2) o **filtro de categoria** (frame D1: "Todas as categorias") é **estado local do card**, fora da URL (Dashboard 07 D3; sai o `?cat=`); (3) o selo "Hoje" do cardápio vira **"Ficha atual"** só (decisão 68 e frame D1); (4) a nota "{n} fichas ativas sem venda **no ciclo**", a cobertura parcial e o estado novo **`no_window`** (dois fechamentos no mesmo dia: o ciclo não tem dia de venda); (5) a tabela do cardápio ganha as colunas e os selos do frame ("40,6% · Alerta", "32,1% · Equilibrado", "27,7% · Lucrativo") e a nota "{n} fichas com custo incompleto"; (6) a "Menos vendidos" agora tem frame (alternância "Mais vendidos | Menos vendidos"); (7) cores das barras: `--rs-chart-green`; (8) **a legenda de faixas do cardápio** ("Lucrativo até 28% · Equilibrado 28–35% · Alerta acima de 35%") **sai** por pedido do usuário (2026-12-07): comprimia os dados da tabela, e o selo do CMV% já diz a classificação. O texto anterior está no git: `git show 9123e9d2:.agent/specs/dashboard/SPEC-10-FRONT-SALES-MENU-DASHBOARD.md`.

> **Revisão 4 (2026-12-07) — fechamento (sessão de frontend):** feita sem os atalhos ("Ver vendas ›", "Consultar fichas técnicas ›", clique na linha e "Ver vendas" dos estados vazios saem). Entregue: `sales-menu.schema.ts`, `useSalesMenu` (categoria local, `keepPrevious`, com o esqueleto só do card de desempenho), `SalesMenuSection` (guarda a categoria, decide o layout e a etiqueta "CARDÁPIO" para quem nunca lançou venda, sem convite), `SalesPerformanceCard` (filtro com `BaseSelect`, "Mais vendidos | Menos vendidos" com `BaseSegmentedControl` só com mais de cinco grupos, cobertura parcial, `no_sales` e `no_window`), `RankingList` (barra proporcional à primeira linha, quantidade como texto sem zeros finais), `MenuCostsCard` (cinco fichas por CMV%, selo com a classificação, ícone de custo incompleto, sem legenda de faixas). **Divergência:** a tabela do cardápio é `<table>` simples, não `BaseTable` (a API do `BaseTable` não foi conferida nesta etapa); registrada para a passada final. **Pendentes:** `SalesMenuSection.stories.ts` com axe e a verificação visual (D1, R1, R2), na passada final.

> **Atalhos adiados (2026-12-07):** por pedido do usuário, esta spec **não implementa os atalhos** no primeiro passo: nada de links "Ver … ›", células ou barras clicáveis e `DESTINATIONS`. As telas entregam os mesmos números e textos **sem link**, e os destinos (§6) entram num passo final do roteiro (Dashboard, "Atalhos"). O contrato dos destinos continua valendo para esse passo, e os critérios e casos de teste de atalho só contam nele.

---

## 1. Objetivo

Montar a seção **"Vendas e cardápio"** (frame D1): **"Desempenho de vendas"** (os mais e os menos vendidos do **último ciclo fechado**, com filtro de categoria, cobertura de lançamentos e a nota de fichas sem venda) e **"CMV unitário do cardápio"** (as 5 fichas de maior CMV%, pela ficha de agora). Para quem nunca lançou venda (decisão 42), o primeiro card some e o cardápio ocupa a linha inteira (seção "Cardápio"); **não há convite** para importar vendas (decisão 93).

## 2. Escopo

**Dentro do escopo**
- Os dois cards, o filtro de categoria (estado local) e os estados.
- Tabela do cardápio com os rótulos e cores da ficha (decisão 51).
- Os atalhos (§6).

**Fora do escopo**
- Calcular ranking, cobertura, CMV% ou classificação: vem do backend.
- Faturamento e comparação do CMV com vendas (decisão 82).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/dashboard/schemas/sales-menu.schema.ts` | criar | Zod do `SalesMenuOut` (Dashboard 04 §5) |
| `features/dashboard/composables/useSalesMenu.ts` | criar | `useDashboardSection('sales-menu', schema, query, { keepPrevious: true })` com a categoria local |
| `features/dashboard/components/SalesPerformanceCard.vue` | criar | Ranking, filtro e cobertura (§5.1) |
| `features/dashboard/components/RankingList.vue` | criar | Linhas do ranking, com barra |
| `features/dashboard/components/MenuCostsCard.vue` | criar | Tabela do cardápio (§5.2) |
| `features/dashboard/components/SalesMenuSection.vue` | criar | Junta, guarda a categoria e decide o layout (§5.4) |
| `features/dashboard/constants.ts`, `utils.ts` | alterar | `DESTINATIONS.salesMenu`, `HEALTH_LABELS`, `formatQuantity` |
| `features/dashboard/views/DashboardView.vue`, `fixtures.ts`, `README.md` | alterar | Usa a seção; fixtures; arquivos novos |
| Testes da §9 | criar | — |

Conferido no código (2026-12-07):
- `shared/components` tem `BaseTable`, `BaseSelect`, `BaseSegmentedControl`, `BaseBadge`, `BaseEmptyState`, `BaseAlert`; a ficha usa os rótulos "Lucrativo", "Equilibrado" e "Alerta" (decisão 51; o frame abrevia "Alerta CMV" para "Alerta" dentro do selo); `health` chega como `profitable|balanced|alert`.
- Rotas de destino: `fichas-tecnicas`, `ficha-tecnica` (`:recipeId`), `vendas`.

## 4. Contrato consumido

`GET /dashboard/sales-menu?category=all|resale|<id>` (Dashboard 04 §4 e §5): `SalesMenuOut(cycle, uses_sales, category, category_options, performance, menu_costs)`. A categoria é **estado local** da seção (`all` por padrão; omitida da URL da API quando `all`); recarregar a página volta a "Todas as categorias" (Dashboard 07 D3). Erros: os da Dashboard 07.

## 5. Componentes e textos

### 5.1. Desempenho de vendas (`performance != null`)

- Título "Desempenho de vendas", subtítulo "Unidades vendidas · ciclo {dd/mm} a {dd/mm}" (`formatCycleShort` da Dashboard 08 §7.9 com o dia seguinte ao corte; sem o ano) e, à direita, o **filtro de categoria** (`BaseSelect`: "Todas as categorias", cada `category_options[i].name` e "Revenda").
- Alternância **"Mais vendidos | Menos vendidos"** (`BaseSegmentedControl`) entre `top` e `bottom`; com `total_groups <= 5` (`bottom` vazio) o controle não aparece.
- Linhas (até 5): nome, barra horizontal em `--rs-chart-green` (largura proporcional à quantidade da primeira linha, só desenho) e a quantidade à direita, **"96 un."** (`formatQuantity`: sem zeros finais; todas em "un.", como o frame).
- Rodapé: link **"Ver vendas ›"** → `vendas`; à direita, em texto pequeno, **"{n} fichas ativas sem venda no ciclo"** ("1 ficha ativa…") quando `dishes_without_sales > 0` (decisão 15). Nunca com cobertura parcial nem em "Revenda" (o backend já manda `null`).
- **Cobertura** (`state`): `ready`, sem aviso; `partial`, aviso discreto sob o subtítulo "{covered_days} de {days} dias com vendas lançadas" e, com `left_out_postings > 0`, "· {n} lançamento(s) fora do ciclo"; `no_sales` (nenhuma venda inteira no ciclo): padrão A, "Nenhuma venda lançada neste ciclo" com "Ver vendas ›"; `no_window`: padrão A, "Sem dia de venda neste ciclo" / "Dois fechamentos no mesmo dia: o ciclo não tem dia de venda." (P2 da Dashboard 04). Sem ciclo fechado (`cycle` nulo, `performance` nulo, `uses_sales` verdadeiro): padrão A, "Aparece depois da segunda contagem completa".
- Trocar a categoria: o card mostra o esqueleto **dele** enquanto a resposta traz outra `category` (Dashboard 07 §6, regra da Dashboard 08 §6); o cardápio ao lado não pisca.

### 5.2. CMV unitário do cardápio (`menu_costs`)

- Título "CMV unitário do cardápio" com o selo **"Ficha atual"** (`TimeBasisChip`); subtítulo "Custo e preço por porção".
- Tabela `BaseTable` de até 5 linhas: **PRATO · CUSTO · PREÇO · LUCRO · CMV%** (por porção, na ordem do backend: maior CMV% primeiro). O CMV% vai num selo com o percentual e a classificação: **"40,6% · Alerta"** (vermelho claro), **"32,1% · Equilibrado"** (cinza escuro) e **"27,7% · Lucrativo"** (verde claro); o texto de `cmv_percent` sai como vem, com vírgula. Linha com `missing_cost` leva um ícone de aviso com `aria-label="Custo incompleto"`.
- "Lucro" é o lucro líquido unitário, **sem nota explicativa** (decisão 20).
- Rodapé: link **"Consultar fichas técnicas ›"** → `fichas-tecnicas`; à direita, **"{n} fichas com custo incompleto"** quando `missing_cost_count > 0` (decisão 53; dica: "Um insumo sem custo conta como zero, e o CMV% pode estar menor que o real."). **Sem legenda de faixas** (o frame D1 a desenha, mas o usuário pediu para tirá-la em 2026-12-07: ela comprime os dados da tabela; o selo já traz o nome da classificação).
- Clique na linha abre `ficha-tecnica` (`recipeId`).
- `total_dishes == 0`: padrão A, "Nenhuma ficha com preço".

### 5.3. `SalesMenuSection` e layout

`DashboardSection` (`label` "VENDAS E CARDÁPIO", `note` "{dd/mm} a {dd/mm/aaaa}" do ciclo da resposta; sem ciclo, sem nota). Quem usa vendas: os dois cards lado a lado (frame D1: ranking à esquerda, cardápio à direita), em coluna única no tablet e no celular (frames R1 e R2). Quem nunca lançou venda: `label` **"CARDÁPIO"** e o CMV unitário em linha inteira, **sem convite** (decisão 93: o card "Consultar vendas" sai das telas enquanto a comparação com vendas estiver suspensa). O estado local da categoria vive aqui e vai para a consulta.

## 6. Destinos

`vendas`, `fichas-tecnicas`, `ficha-tecnica` (`recipeId`); nomes em `DESTINATIONS.salesMenu`, conferidos contra o router por teste.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A categoria é estado local, sem URL | O painel não escreve na URL (Dashboard 07 D3); a escolha de um card vale a sessão da página |
| D2 | `keepPrevious` com esqueleto só no card de desempenho | A resposta traz o cardápio, que o filtro não muda; sem isso, o filtro piscaria a tabela |
| D3 | Todas as quantidades em "un." | É o frame D1; o ranking mistura prato e revenda e a unidade comum é a venda |
| D4 | Barra proporcional à primeira linha, em `number` | É geometria de desenho; a quantidade exibida vem do texto |
| D5 | Sem card de convite para quem nunca lançou venda | Decisão 93 (usuário, 2026-12-07): o card sai das telas até `SALES_COMPARISON_ENABLED` ligar; o frame final também não o desenha |

## 8. Critérios de aceite

- [ ] O ranking mostra até 5 pratos do **último ciclo**, com a barra e "n un."; "Menos vendidos" só aparece com mais de 5 grupos.
- [ ] O filtro de categoria (Todas as categorias, categorias, Revenda) recorta só o ranking, mostra o esqueleto só do card e não escreve na URL.
- [ ] A cobertura parcial, `no_sales`, `no_window` e o ciclo ausente têm o estado da §5.1; "n fichas ativas sem venda no ciclo" só com cobertura integral.
- [ ] O CMV unitário mostra 5 fichas por CMV% decrescente, com o selo "Ficha atual", a classificação, o ícone de custo incompleto e **sem** legenda de faixas; não muda com o filtro.
- [ ] Quem nunca lançou venda vê "Cardápio" em linha inteira, sem convite; nunca vê "Desempenho de vendas".
- [ ] Nenhum faturamento na tela.
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes; os estados conferem com D1 e R1/R2 no navegador (skill `verify`).

## 9. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `sales-menu.schema.test.ts` | Aceita com e sem `performance`; recusa `health` e `state` desconhecidos |
| 2 | `utils.test.ts` | `formatQuantity`: "96", "2,5", "0,5" (sem zeros finais, com vírgula) |
| 3 | `SalesPerformanceCard.test.ts` | Título, subtítulo "ciclo 23/11 a 29/11" (início no dia seguinte ao corte) e o filtro com "Todas as categorias", as categorias e "Revenda" |
| 4 | `SalesPerformanceCard.test.ts` | Trocar a categoria muda a consulta; o esqueleto aparece enquanto a resposta traz outra `category` |
| 5 | `SalesPerformanceCard.test.ts` | `partial`: aviso "n de m dias com vendas lançadas" e "lançamento(s) fora do ciclo" |
| 6 | `SalesPerformanceCard.test.ts` | "n fichas ativas sem venda no ciclo" só quando maior que zero (singular e plural) |
| 7 | `SalesPerformanceCard.test.ts` | `no_sales`, `no_window` e `cycle` nulo: cada vazio no padrão A com o texto certo |
| 8 | `RankingList.test.ts` | Nome, barra proporcional e "96 un."; alternância "Mais vendidos | Menos vendidos"; sem `bottom`, sem o controle |
| 9 | `MenuCostsCard.test.ts` | Colunas, selo "Ficha atual", os três selos de CMV% com texto e cor por `health`; sem legenda de faixas |
| 10 | `MenuCostsCard.test.ts` | `missing_cost` com ícone e `aria-label`; "n fichas com custo incompleto" só quando maior que zero |
| 11 | `MenuCostsCard.test.ts` | Clique na linha abre a ficha; "Consultar fichas técnicas ›"; sem fichas: "Nenhuma ficha com preço" |
| 12 | `SalesMenuSection.test.ts` | `uses_sales` verdadeiro: dois cards; falso: "CARDÁPIO" em linha inteira, sem desempenho e sem convite |
| 13 | `SalesMenuSection.test.ts` | A categoria não vai para a URL do navegador; recarregar volta a "Todas" |
| 14 | `SalesMenuSection.test.ts` | Carregando, erro com "Tentar novamente"; o cardápio não pisca ao trocar a categoria |
| 15 | `constants.test.ts` | Os nomes de rota existem no router |
| 16 | `SalesMenuSection.stories.ts` | D1, parcial, sem venda, sem janela, nunca lançou venda (sem convite), tablet e celular |

## 10. Perguntas

| # | Pergunta | Recomendação |
|---|----------|--------------|
| P1 | ~~Manter o card informativo de quem nunca lançou venda?~~ | **Fechada pela decisão 93**: o card sai das telas (corrigido nesta rodada; a primeira versão da Revisão 2 o mantinha) |
| P2 | "Ver vendas ›" aparece também quando não há venda no ciclo | **"Ver vendas ›"** em todos os estados: é a tela onde se lança e se vê (aceita em 2026-12-07) |

> **Perguntas decididas em 2026-12-07:** a P2 foi aceita; a P1 ficou fechada pela decisão 93 (sem convite). Valem as decisões 125 a 136 do acordo (§O).
