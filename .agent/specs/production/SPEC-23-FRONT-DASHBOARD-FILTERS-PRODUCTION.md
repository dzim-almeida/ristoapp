# Production 23 — Produções por conclusão e rendimento; Lotes "2 a 3 dias"; atalho de "Validade a revisar"

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (escrita em 2026-12-03) |
| Camada       | Frontend |
| Dependências | Production 22 (`closed_from`, `closed_to` e `yield` na API), Inventory 37 (`status=in_2_to_3_days` em Lotes), Production 04 (lista de ordens) e 08 (Lotes) |
| Bloqueia     | Dashboard 09, 11 e 12 (atalhos "2 a 3 dias", "Ver na tabela de produções", a faixa "Rendimento baixo" e "Validade a revisar") |
| Referência   | [Acordo do dashboard](../../docs/dashboard/ACORDO.md) decisões 11, 44, 46 e 57; F14, F20 e F26; [Production 22](./completed/SPEC-22-DASHBOARD-YIELD-PRODUCTION.md) |

> **Revisão 1 (2026-12-04) — decisão 57 do acordo:** entra o parâmetro que abre a fila "Validade a revisar".

---

## 1. Objetivo

Os atalhos do Painel abrem listas já filtradas, e duas delas moram na feature `production`: a **lista de Produções** (concluídas no período do painel e rendimento) e **Lotes** (faixa "2 a 3 dias" dos riscos de vencimento). Esta spec acrescenta os filtros na URL e na tela, e o parâmetro que abre a fila "Validade a revisar" pelo atalho das pendências (decisão 57).

## 2. Escopo

**Dentro do escopo**
- Produções: período pela **conclusão** (`?fechadas-de=<ISO>&fechadas-ate=<ISO>`) e filtro de rendimento (`?rendimento=baixo|abaixo-do-planejado`).
- Lotes: `?situacao=2-a-3-dias`, com a opção "2 a 3 dias" na lista de situação.
- Chips que mostram e limpam os filtros que o Painel mandou.
- Visão Geral de Produções: `?revisar=validade` abre a gaveta "Validade a revisar".

**Fora do escopo**
- O backend (Production 22 e Inventory 37).
- Mudar o período por abertura que já existe (`periodo`, `de`, `ate`).
- Rótulo de situação do lote na tabela: o lote em "2 a 3 dias" continua "Válido" (D3).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/production/types.ts` | alterar | `OrdersFilters` ganha `closedFrom`, `closedTo` e `yield`; `LotsFilters.status` aceita `'in_2_to_3_days'` |
| `frontend/src/features/production/schemas/filters.schema.ts` | alterar | `fechadas-de`, `fechadas-ate` (ISO) e `rendimento` (§5) |
| `frontend/src/features/production/schemas/lots-filters.schema.ts` | alterar | `situacao=2-a-3-dias` |
| `frontend/src/features/production/service.ts` | alterar | Envia `closed_from`, `closed_to`, `yield` e `status=in_2_to_3_days` |
| `frontend/src/features/production/composables/useOrdersFilters.ts`, `useLots.ts` | alterar | Novos campos em `setFilter` e `hasActiveFilters` |
| `frontend/src/features/production/components/OrdersFilters.vue` | alterar | Select "Rendimento" e chip do período do painel (§5) |
| `frontend/src/features/production/components/LotsFilters.vue` | alterar | Opção "2 a 3 dias" |
| `frontend/src/features/production/views/ProductionView.vue` | alterar | Lê `revisar=validade` e abre a gaveta (§5) |
| `frontend/src/features/production/constants.ts`, `fixtures.ts`, `README.md` | alterar | Rótulos; fixtures; nota |
| Testes do §8 | alterar/criar | — |

Conferido no código (2026-12-03):
- `readOrdersQuery` lê `busca`, `status` (`pendentes|concluidas|canceladas`), `categoria`, `periodo` (`todos|hoje|7-dias|mes|personalizado`), `de`, `ate` (`YYYY-MM-DD`) e `pagina`; `periodo` é pela **abertura**.
- `readLotsQuery` lê `busca`, `situacao` (`valido|vence-em-breve|vencido|esgotado`), `categoria` e `pagina`; `LOT_STATUS_TO_URL` mapeia os quatro status.
- A lista de ordens mostra o selo "Rendimento baixo" (Production 03) usando o `low_yield` da API.

## 4. Contrato consumido

`GET /production/orders?closed_from&closed_to&yield=below_planned|low` (Production 22 §4) e `GET /inventory/lots?status=in_2_to_3_days` (Inventory 37 §4). Os dois ignoram a abertura e combinam com os outros filtros.

## 5. Especificação

**Produções.**
- `?fechadas-de=<ISO>&fechadas-ate=<ISO>`: os dois, com fuso e `de < ate`, senão ignorados. Envia `closed_from` e `closed_to`. Com eles, a lista mostra só ordens fechadas (concluídas e canceladas); o Painel manda junto `status=concluidas`.
- `?rendimento=abaixo-do-planejado` (API `yield=below_planned`) ou `?rendimento=baixo` (API `yield=low`). Valor desconhecido: ignorado. Implica ordens concluídas (a API já garante); o select de situação **não** é bloqueado.
- Controles: um select **"Rendimento"** (Todos, "Abaixo do planejado", "Rendimento baixo") em `OrdersFilters`, e um chip **"Concluídas no período do painel: 23/11, 04:00 a 30/11, 04:00"** com "Limpar" enquanto `fechadas-*` estiver na URL. Ambos contam como filtro ativo.
- O período por abertura (`periodo`) segue independente (proposta: se os dois estiverem na URL, valem os dois, sem conflito).
- Os totais da lista no atalho do Painel são os de `below_planned` e `low` do card (Production 22 critério de aceite).

**Validade a revisar.** Na Visão Geral (`producao-visao-geral`), `?revisar=validade` abre a gaveta para o admin quando a fila carrega com ao menos um aviso. Fechar a gaveta tira o parâmetro da URL. Com a fila vazia, nada abre e o parâmetro sai. No dispositivo e para os outros papéis, é ignorado.

**Lotes.** `?situacao=2-a-3-dias` pede `status=in_2_to_3_days`. A opção "2 a 3 dias" entra na lista de situação depois de "Vence em breve". O texto de apoio (proposta): "Lotes que vencem a partir de 24 horas, até o terceiro dia."

## 6. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Chaves novas `fechadas-*` em vez de reaproveitar `de` e `ate` | `de`/`ate` são dias de calendário pela abertura; misturar com instantes por conclusão quebraria o significado e os links antigos |
| D2 | O chip do período do painel é só leitura | O período vem do Painel; editar à mão é pelo período de abertura que já existe |
| D3 | O lote em "2 a 3 dias" continua "Válido" na tabela | Inventory 37 D5: não é um status de saída; o filtro é só uma consulta |
| D4 | Filtro de rendimento com dois valores | São os dois que o Painel usa (Production 22 D4); YAGNI para as outras faixas |
| D5 | O atalho de validade abre a gaveta que já existe, sem tela nova | É a mesma fila que o número conta (acordo, decisões 11 e 57) |

## 7. Critérios de aceite

- [ ] `?status=concluidas&fechadas-de&fechadas-ate&rendimento=abaixo-do-planejado` lista exatamente as ordens do contador "N de M" do Painel.
- [ ] `?rendimento=baixo` lista as do selo "Rendimento baixo", subconjunto da anterior.
- [ ] `?situacao=2-a-3-dias` lista os lotes do contador "2 a 3 dias" do Painel.
- [ ] `?revisar=validade` abre a fila com o mesmo número de avisos da pendência.
- [ ] Os chips mostram os filtros do Painel e "Limpar" os remove; inválidos são ignorados.
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes.

## 8. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `filters.schema.test.ts` | Lê `fechadas-de`/`fechadas-ate` e `rendimento`; ISO sem fuso, `de >= ate` ou só um dos dois são ignorados; `rendimento=x` é ignorado |
| 2 | `filters.schema.test.ts` | Escreve de volta só o que difere do padrão |
| 3 | `service.test.ts` | Envia `closed_from`, `closed_to` e `yield` (`below_planned` e `low`); sem eles, nada |
| 4 | `useOrdersFilters.test.ts` | Os filtros novos contam em `hasActiveFilters`, voltam para a página 1 e "Limpar" os remove |
| 5 | `OrdersFilters.test.ts` | O select "Rendimento" e o chip "Concluídas no período do painel" (só com `fechadas-*`) |
| 6 | `ProductionView.test.ts` | Abrir com os parâmetros do atalho pede à API os filtros e mostra a lista |
| 7 | `lots-filters.schema.test.ts` | Lê e escreve `situacao=2-a-3-dias`; `service` envia `status=in_2_to_3_days` |
| 8 | `LotsFilters.test.ts` | A opção "2 a 3 dias" existe e emite a mudança |
| 9 | `LotsView.test.ts` | Abrir `?situacao=2-a-3-dias` mostra a lista e o selo da linha continua "Válido" |
| 10 | `ProductionView.test.ts` | Admin com avisos: `?revisar=validade` abre a gaveta, e fechar tira o parâmetro |
| 11 | `ProductionView.test.ts` | Fila vazia, outro papel ou dispositivo: a gaveta não abre |
