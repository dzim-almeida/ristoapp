# Production 25 — Produções por conclusão e rendimento; Lotes "2 a 3 dias"

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (escrita em 2026-12-03; ajustada em 2026-12-07) |
| Camada       | Frontend |
| Dependências | Merge da `feat/count-and-label` na `feat/dashboard` (decisões 76 e 101); Production 24 (`closed_from`, `closed_to` e `yield` na API), Inventory 43 (`status=in_2_to_3_days` em Lotes), Production 04 (lista de ordens) e 08 (Lotes) |
| Bloqueia     | Dashboard 09 e 11 (atalhos "2 a 3 dias", "Ver na tabela de produções" e a faixa "Rendimento baixo"); o atalho "Vencidos e a vencer" depende da P1 (§9) |
| Referência   | [Acordo do dashboard](../../docs/dashboard/ACORDO.md) decisões 11, 44, 46 e 86, e as decisões 6 ("Validade a revisar" sai; atalho "Vencidos e a vencer") e 11 (janela do ciclo) de 2026-12-07; F14 e F20; [Production 24](./completed/SPEC-24-DASHBOARD-YIELD-PRODUCTION.md) |

> **Revisão 2 (2026-12-07) — ajuste pela CAL de 06/12 (renumeração da decisão 91):** era a Production 23; o número 23 é da Production 23 da `feat/count-and-label` (`FRONT-LABEL-CHECK-LOT-LOSSES`). O que muda: (1) **sai o atalho "Validade a revisar"** (`?revisar=validade`, a gaveta, o caso 10 e o 11, e a D5): a fila não existe mais na CAL (`productionKeys` sem a chave dela, sem a rota `/production/expiry-alerts` e sem `list_expiry_alerts` no `inventory/public.py`; conferido em `f1a1ef9`), e a decisão 6 de 2026-12-07 tira "Validade a revisar" do painel. O atalho que a substitui, **"Vencidos e a vencer", no estoque**, ainda não tem destino fechado: é a P1 (§9). (2) **Período do painel por ciclo:** o chip "Concluídas no período do painel" mostra a janela do ciclo `(corte anterior, corte]` (decisões 11 e 86), que o painel manda como `fechadas-de = corte anterior + 1 µs` e `fechadas-ate = corte + 1 µs` (Production 24, Revisão 3; Inventory 46, D6). (3) Referências: Production 22 → 24, Inventory 37 → 43. Nenhuma linha desta spec foi implementada ainda.

> ~~**Revisão 1 (2026-12-04) — decisão 57 do acordo:** entra o parâmetro que abre a fila "Validade a revisar".~~ Desfeita na Revisão 2.

---

## 1. Objetivo

Os atalhos do Painel abrem listas já filtradas, e duas delas moram na feature `production`: a **lista de Produções** (concluídas no período do painel e rendimento) e **Lotes** (faixa "2 a 3 dias" dos riscos de vencimento). Esta spec acrescenta os filtros na URL e na tela.

## 2. Escopo

**Dentro do escopo**
- Produções: período pela **conclusão** (`?fechadas-de=<ISO>&fechadas-ate=<ISO>`) e filtro de rendimento (`?rendimento=baixo|abaixo-do-planejado`).
- Lotes: `?situacao=2-a-3-dias`, com a opção "2 a 3 dias" na lista de situação.
- Chips que mostram e limpam os filtros que o Painel mandou.

**Fora do escopo**
- O backend (Production 24 e Inventory 43).
- "Validade a revisar": saiu (Revisão 2). O destino de "Vencidos e a vencer" é a P1.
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
| `frontend/src/features/production/constants.ts`, `fixtures.ts`, `README.md` | alterar | Rótulos; fixtures; nota |
| Testes do §8 | alterar/criar | — |

Conferido no código (2026-12-03):
- `readOrdersQuery` lê `busca`, `status` (`pendentes|concluidas|canceladas`), `categoria`, `periodo` (`todos|hoje|7-dias|mes|personalizado`), `de`, `ate` (`YYYY-MM-DD`) e `pagina`; `periodo` é pela **abertura**.
- `readLotsQuery` lê `busca`, `situacao` (`valido|vence-em-breve|vencido|esgotado`), `categoria` e `pagina`; `LOT_STATUS_TO_URL` mapeia os quatro status.
- A lista de ordens mostra o selo "Rendimento baixo" (Production 03) usando o `low_yield` da API.

## 4. Contrato consumido

`GET /production/orders?closed_from&closed_to&yield=below_planned|low` (Production 24 §4) e `GET /inventory/lots?status=in_2_to_3_days` (Inventory 43 §4). Os dois ignoram a abertura e combinam com os outros filtros.

## 5. Especificação

**Produções.**
- `?fechadas-de=<ISO>&fechadas-ate=<ISO>`: os dois, com fuso e `de < ate`, senão ignorados. Envia `closed_from` e `closed_to`. Com eles, a lista mostra só ordens fechadas (concluídas e canceladas); o Painel manda junto `status=concluidas`.
- `?rendimento=abaixo-do-planejado` (API `yield=below_planned`) ou `?rendimento=baixo` (API `yield=low`). Valor desconhecido: ignorado. Implica ordens concluídas (a API já garante); o select de situação **não** é bloqueado.
- Controles: um select **"Rendimento"** (Todos, "Abaixo do planejado", "Rendimento baixo") em `OrdersFilters`, e um chip **"Concluídas no período do painel: 23/11, 04:00 a 30/11, 04:00"** com "Limpar" enquanto `fechadas-*` estiver na URL. Ambos contam como filtro ativo.
- O período por abertura (`periodo`) segue independente (proposta: se os dois estiverem na URL, valem os dois, sem conflito).
- Os totais da lista no atalho do Painel são os de `below_planned` e `low` do card (Production 24 critério de aceite). O Painel manda a janela do ciclo com 1 µs a mais nas duas pontas (Revisão 2); a tela usa os instantes como vêm e mostra no chip as datas até o minuto.

~~**Validade a revisar.**~~ Saiu na Revisão 2.

**Lotes.** `?situacao=2-a-3-dias` pede `status=in_2_to_3_days`. A opção "2 a 3 dias" entra na lista de situação depois de "Vence em breve". O texto de apoio (proposta): "Lotes que vencem a partir de 24 horas, até o terceiro dia."

## 6. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Chaves novas `fechadas-*` em vez de reaproveitar `de` e `ate` | `de`/`ate` são dias de calendário pela abertura; misturar com instantes por conclusão quebraria o significado e os links antigos |
| D2 | O chip do período do painel é só leitura | O período vem do Painel; editar à mão é pelo período de abertura que já existe |
| D3 | O lote em "2 a 3 dias" continua "Válido" na tabela | Inventory 43 D5: não é um status de saída; o filtro é só uma consulta |
| D4 | Filtro de rendimento com dois valores | São os dois que o Painel usa (Production 24 D4); YAGNI para as outras faixas |
| ~~D5~~ | ~~O atalho de validade abre a gaveta que já existe, sem tela nova~~ | Saiu na Revisão 2: a fila não existe na CAL |

## 7. Critérios de aceite

- [ ] `?status=concluidas&fechadas-de&fechadas-ate&rendimento=abaixo-do-planejado` lista exatamente as ordens do contador "N de M" do Painel.
- [ ] `?rendimento=baixo` lista as do selo "Rendimento baixo", subconjunto da anterior.
- [ ] `?situacao=2-a-3-dias` lista os lotes do contador "2 a 3 dias" do Painel.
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
| ~~10~~ | — | Saiu na Revisão 2 |
| ~~11~~ | — | Saiu na Revisão 2 |
| 12 | `filters.schema.test.ts` | `fechadas-de` e `fechadas-ate` com microssegundos são lidos e escritos de volta iguais |

## 9. Perguntas em aberto

| # | Pergunta | Opções | Recomendação |
|---|----------|--------|--------------|
| P1 | Para onde vai o atalho **"Vencidos e a vencer", no estoque** (decisão 6 de 2026-12-07), que substitui "Validade a revisar"? Hoje Lotes (`producao-lotes`, feature `production`) filtra **uma** situação por vez (`valido`, `vence-em-breve`, `vencido`, `esgotado`, e "2 a 3 dias" desta spec), e o Estoque não filtra por validade | (a) Lotes com uma situação nova `vencidos-e-a-vencer` (vencidos, em 24 horas e 2 a 3 dias juntos), o que pede um valor novo de `status` na API (backend, fora da Inventory 43, que fica como está); (b) Lotes com `?situacao=vencido`, e "a vencer" fica nos atalhos "Em 24 horas" e "2 a 3 dias" do card "Riscos de vencimento"; (c) Estoque com um filtro novo de insumos com lote vencido ou a vencer (backend e frontend novos) | **(a)**: uma lista com a mesma população do número, como a decisão 11 pede, na tela onde os lotes já moram. Pede uma spec curta de backend no `inventory` e o frame da decisão 90, porque "no estoque" pode querer dizer a tela Estoque (c). Precisa da sua resposta antes de implementar o atalho |
