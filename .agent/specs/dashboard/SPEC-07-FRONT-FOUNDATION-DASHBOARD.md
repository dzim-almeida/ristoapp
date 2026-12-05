# Dashboard 07 — Frontend: feature, cabeçalho, seletor de período e estados das seções

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (escrita em 2026-12-03; **depende dos frames da P9 para fechar o desenho de carregando, erro, acesso negado, seletor em Dia/Semana/Quinzena/Mês e tablet/celular**) |
| Camada       | Frontend (Vue 3 + TanStack Query) |
| Dependências | Dashboard 01 (`/dashboard/context`), NAV-03 (Painel só do admin), UI-01 a UI-16 (componentes base) |
| Bloqueia     | Dashboard 08 a 12 e 14 |
| Referência   | [Acordo do dashboard](../../docs/dashboard/ACORDO.md) decisões 2, 6, 31, 40, 48, 49 e 51; Figma P1 `1677:1513`, P1-B (cabeçalho), P2-A `1702:1951`, E1 a E4 (`figma/LINKS.md`) |

> Os arquivos abaixo foram conferidos em `origin/feat/count-and-label` (2026-12-03). Esta spec **substitui** o placeholder `DashboardView.vue`. As specs 08 a 12 trocam os blocos de cada seção.

> **Revisão 1 (2026-12-04) — decisão 61 do acordo:** há uma seção a mais, "Evolução por contagem", logo abaixo da visão financeira (Dashboard 14). Ela usa o `DashboardSection`, mas tem consulta própria **sem o período** e não muda com o seletor: o que esta spec diz sobre o período valer para todas as seções e consultas não a inclui.

> **Revisão 2 (2026-12-05) — decisões 73 e 74 do acordo (frame GI3):** esta spec cria o `TimeBasisChip`, o selo de tempo que as specs 09 a 12 põem ao lado do título dos cards que não seguem o seletor; a faixa de avisos (Dashboard 15) entra entre o cabeçalho e os cards do topo; e a chave de cache de `stock` deixa de levar o período.

---

## 1. Objetivo

Criar a base da feature `dashboard`: o cliente do `GET /dashboard/context`, o período guardado na URL, o **cabeçalho no layout B** (título à esquerda; lista de período e campo de datas à direita; "Comparado com …" abaixo; decisão 48), os avisos de contexto (selo rateado ou estimado, primeira contagem, recuo para a semana) e o **invólucro de cada seção** com carregamento, erro e vazio, que as specs 08 a 12 reaproveitam. Cada seção tem a própria query e falha sozinha (decisão 37).

## 2. Escopo

**Dentro do escopo**
- Estrutura da feature, rota, view, `service`, `schemas` (zod), `types`, `constants`, `utils` de formatação.
- `usePeriod` (período na URL), `useDashboardContext`, `useDashboardSection` (query de uma seção com o mesmo período).
- `DashboardHeader`, `PeriodSelector`, `PeriodNotices` e `DashboardSection` (carregando, erro, vazio).
- Grade da página (desktop, tablet e celular) com as seções em ordem, cada uma com um espaço reservado para a spec seguinte.

**Fora do escopo**
- O conteúdo dos cards (Dashboard 08 a 12).
- Gráficos (Dashboard 08), listas e tabelas.
- Calcular semana, quinzena, mês ou o período de comparação: vêm do backend (Dashboard 01 D2).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/dashboard/route.ts` | alterar | Já com `roles: ['admin']` (NAV-03); o `component` aponta para a view nova |
| `features/dashboard/views/DashboardView.vue` | alterar | Troca o placeholder (§7) |
| `features/dashboard/service.ts` | criar | `dashboardService.getContext(query)` e uma função por seção (assinatura na §6) |
| `features/dashboard/schemas/period.schema.ts` | criar | `PeriodQuery` da URL ↔ da API; validação do `custom` |
| `features/dashboard/schemas/context.schema.ts` | criar | `contextSchema` (zod) do `ContextOut` |
| `features/dashboard/types.ts`, `constants.ts` | criar | Tipos, chaves de cache (`dashboardKeys`), tempos |
| `features/dashboard/utils.ts` (+ `.test.ts`) | criar | `formatPeriod`, `formatComparison`, `sealLabel`, `isPeriodValid` |
| `features/dashboard/composables/usePeriod.ts` | criar | Período na URL (§5) |
| `features/dashboard/composables/useDashboardContext.ts` | criar | Query do contexto |
| `features/dashboard/composables/useDashboardSection.ts` | criar | Query genérica de seção (§6) |
| `features/dashboard/components/DashboardHeader.vue`, `PeriodSelector.vue`, `PeriodNotices.vue`, `DashboardSection.vue` | criar | §7 |
| `features/dashboard/components/TimeBasisChip.vue` (+ `.test.ts`) | criar | Selo neutro com o texto recebido ("Hoje", "Contagem de {dd/mm}"), sobre o `BaseBadge` |
| `features/dashboard/fixtures.ts` | criar | Contexto de teste (intervalo exato, rateado, estimado, primeira contagem, recuo) |
| `features/dashboard/views/DashboardView.stories.ts` | criar | Os estados da §8 |
| `features/dashboard/README.md` | alterar | Arquivos novos (§5 do AGENT.md) |
| Testes da §12 | criar | — |

Conferido no código (2026-12-03):
- `shared/components` tem `BaseSelect`, `BaseSegmentedControl`, `BaseDateRangePicker`, `BaseSkeleton`, `BaseAlert`, `BaseEmptyState`, `BaseIconTile`, `BaseCard`, `BaseBadge`, `BaseButton`, `BaseIconButton`, `BaseSectionHeader`; não há biblioteca de gráfico no `package.json`.
- O padrão de estado na URL é `router.replace` com `computed(() => read…(route.query))` (`useGroupsFilters`); o padrão de query é `useQuery` com `queryKey` por `computed` (`useExecutions`); o `http` e os envelopes zod vêm de `shared/api` (`successEnvelope`).
- `shared/utils/decimal.ts` tem `formatMoney(value: string | null)`; os valores em R$ chegam como texto (`Decimal` do backend) e **não** viram `number` em conta alguma (`multiplyDecimal` e `addDecimal` existem se precisar).
- `HOME_ROUTE_NAME = 'painel'` e a rota é só do admin (NAV-03).

## 4. Contrato consumido

`GET /dashboard/context` (Dashboard 01 §5): `ContextOut`. Erros: `403 FORBIDDEN_ROLE` (vai para `forbidden`, §7.6) e `422 DASHBOARD_PERIOD_INVALID` (mensagem sob o seletor, §7.5).

## 5. Período na URL (`usePeriod`)

Query da página: `?modo=intervalo|dia|semana|quinzena|mes|personalizado&data=YYYY-MM-DD&de=YYYY-MM-DD&ate=YYYY-MM-DD` (nomes em português, como `?modo=` da Stock-Count 24). Mapeamento para a API: `intervalo → last_interval`, `dia → day`, `semana → week`, `quinzena → fortnight`, `mes → month`, `personalizado → custom`; `data → anchor`; `de → start`; `ate → end`.

- Padrão: `modo=intervalo` (decisão 2), sem outros parâmetros. Valor inválido cai no padrão (como Stock-Count 24 D2).
- Mudar o modo troca para o período **atual** daquele modo (`data` some); mudar `data` navega.
- `personalizado` só dispara a consulta quando `de` e `ate` são datas válidas, `de ≤ ate`, no máximo 366 dias e `ate` até hoje (validação do zod, mesma mensagem do backend: "Escolha um período de até 366 dias, que não termine depois de hoje."). Até lá, as seções ficam no vazio "Escolha as datas".
- Sempre `router.replace` (não enche o histórico); `data` só é gravado depois que o usuário navega com ‹ ›.
- Navegação ‹ ›: anterior = `data` é o dia anterior ao `start` devolvido pelo contexto; próximo = o dia depois do `end` devolvido. Em `intervalo` e `personalizado` não há ‹ ›. "Próximo" fica desabilitado quando o período é parcial (`is_partial`) ou termina hoje. O frontend **não calcula calendário**: só soma e subtrai um dia da data que o backend devolveu.

## 6. Serviço e consulta das seções

```ts
// service.ts
type SectionName = 'financial' | 'stock' | 'sales-menu' | 'production-count' | 'purchases-pending'
dashboardService.getContext(query: PeriodApiQuery): Promise<Context>
dashboardService.getSection<T>(name: SectionName, query: PeriodApiQuery & { category?: string }, schema: ZodType<T>): Promise<T>
```

`useDashboardSection(name, schema)` roda `useQuery` com `queryKey = dashboardKeys.section(name, apiQuery)`, `staleTime` de 60 s, `refetchOnWindowFocus`, **sem** `placeholderData` (trocar de período mostra o esqueleto, para nunca exibir número do período errado) e sem polling. As cinco seções e o contexto começam **em paralelo**; nenhuma espera o contexto (D1). `stock` ignora o período no backend e a chave dele **não leva o período** (D4); `purchases-pending` leva, por causa das maiores compras.

## 7. Telas e componentes

### 7.1. Cabeçalho (`DashboardHeader`, layout B)

- Título "Visão Geral da Empresa" (o do frame; o item do menu continua "Painel", acordo, decisão 68) e subtítulo "Custos, estoque, produção e vendas do restaurante." à esquerda.
- À direita: `PeriodSelector` (lista de período e, em `personalizado`, o `BaseDateRangePicker`); abaixo, "Comparado com {dd/mm a dd/mm}" quando há `comparison` (texto do Figma "vs. 16 a 22/11" nas barras de cada card).
- Rótulos da lista: "Último intervalo entre contagens" (padrão), "Dia", "Semana", "Quinzena", "Mês", "Personalizado" (decisão 31, 48).
- Mostra o período como "23/11 a 29/11/2026" (`formatPeriod`); um dia só é "03/12/2026".
- O selo aparece **só em `prorated` e `estimated`** (decisão 40), como `BaseBadge` ao lado do período: "Rateado" (âmbar claro) e "Estimado" (âmbar claro). Período exato não tem selo.
- Com `awaiting_day` (frame E2; acordo, decisão 70): no lugar das datas, "Aguardando contagem"; no lugar do "Comparado com", "Primeira contagem completa em {dd/mm/aaaa}". Sem selo. A lista segue em "Último intervalo entre contagens".
- Carregando o contexto: esqueleto do período e do "Comparado com".

### 7.2. Avisos (`PeriodNotices`, `BaseAlert` informativo, no máximo um por vez)

| Situação (do contexto) | Texto | Ação |
|------------------------|-------|------|
| `count_state == single` sem `awaiting_day` (a pessoa escolheu outro período) | "Primeira contagem completa em {data do corte}. O CMV começa na próxima." | "Ver contagens" (rota da Visão Geral da contagem) |
| `fell_back` (e `count_state != single`) | "Ainda não há um intervalo fechado entre duas contagens: mostrando a semana atual." | Nenhuma |

Com `awaiting_day`, **nenhum** aviso: o cabeçalho já diz (frame E2). As seções fora do topo e da visão financeira mostram a semana atual.
| `is_partial` no período | "{Semana|Quinzena|Mês} em andamento: os números vão até hoje." | Nenhuma |

Prioridade: primeira contagem, depois recuo, depois parcial. Os textos acima são a **proposta** do agente; o Figma não os traz (P9).

### 7.3. Invólucro de seção (`DashboardSection`)

`DashboardSection` recebe o resultado do `useQuery` da seção e um título; renderiza: **carregando** (`BaseSkeleton` em blocos do tamanho do conteúdo, `aria-busy`), **erro** (`BaseAlert` de erro com a mensagem da API ou "Não foi possível carregar esta seção." e o botão "Tentar novamente", que chama `refetch`) e o **conteúdo** (slot). A seção que falha não afeta as outras. O estado vazio de cada card é do conteúdo da spec dele (padrão A, decisão 49: `BaseEmptyState` e `BaseIconTile` de marca, título escuro e o motivo abaixo).

### 7.4. Grade e responsividade

Desktop (≥ 1024 px): a ordem do mapa, em uma coluna central de até 1280 px, com as seções empilhadas; os quatro cards do topo em quatro colunas. Tablet (640 a 1023 px): cards do topo em duas colunas e as seções em coluna única. Celular (< 640 px): coluna única, seletor em largura total. **Sem frame (P9):** esta é a proposta do agente, a validar.

### 7.5. Erros da query de contexto e do período

`DASHBOARD_PERIOD_INVALID` aparece como mensagem de campo sob o seletor (`field` `start`, `end` ou `anchor`) e as seções ficam no vazio "Escolha um período válido". Rede fora: `BaseAlert` de erro no topo com "Tentar novamente"; as seções seguem com o que já têm.

### 7.6. Acesso negado

Se a API devolver `403 FORBIDDEN_ROLE` (a guarda do NAV-03 já deveria ter barrado), a view faz `router.replace({ name: 'forbidden' })`. Não há tela própria.

## 8. Estados

| Estado | Como aparece |
|--------|--------------|
| Contexto carregando | Esqueleto no período e no "Comparado com"; seções em esqueleto |
| Intervalo exato | Sem selo, sem aviso |
| Rateado ou estimado | Selo no período |
| Primeira contagem | Aviso de primeira contagem |
| Sem contagem alguma | Semana atual com aviso de recuo |
| Período em andamento | Aviso "em andamento" |
| Período inválido | Mensagem sob o seletor |
| Seção com erro | Só aquela seção mostra o erro |

## 9. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | As seções não esperam o contexto | Cada rota resolve o período por conta própria (Dashboard 01 D8); esperar o contexto atrasaria todas |
| D2 | Sem `placeholderData` ao trocar de período | Mostrar o valor do período anterior sob o título do novo seria número errado, mesmo por um instante |
| D3 | ‹ › somam e subtraem um dia das datas do backend | O calendário (semana de segunda a domingo, quinzena, mês) é do backend (Dashboard 01 D2); o frontend não o duplica |
| D4 | O período fica fora da chave de `stock` e dentro das outras | `stock` não muda com o seletor; sem o período na chave, a seção e a faixa de avisos não recarregam à toa |
| D5 | Rótulos dos avisos propostos pelo agente | O Figma não tem esses textos (P9); ficam como proposta e entram na checagem de design |
| D6 | Sem `store` Pinia | Todo o estado é URL e cache de query; um store duplicaria |

## 10. Ajustes em outras specs

- **NAV-01**: nota de revisão "a view do Painel é substituída pela Dashboard 07".
- Acordo: P9 continua aberto até os frames.

## 11. Critérios de aceite

- [ ] O Painel abre no último intervalo entre contagens e escreve só o que a URL pede.
- [ ] Trocar o modo e navegar com ‹ › muda juntas as consultas que seguem o período (contexto e quatro seções; `stock` não) e nunca mostra número do período anterior.
- [ ] O selo só aparece em período rateado ou estimado; o aviso de primeira contagem e o de recuo aparecem nos casos certos.
- [ ] Uma seção com erro mostra o erro e "Tentar novamente" sem afetar as outras.
- [ ] `personalizado` inválido não faz requisição e mostra a mensagem.
- [ ] Nenhuma conta de calendário no frontend; nenhum valor em R$ vira `number`.
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes.

## 12. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `utils.test.ts` | `formatPeriod` com um dia, com várias datas e atravessando o ano |
| 2 | `utils.test.ts` | `formatComparison` e o texto "Comparado com 16/11 a 22/11" |
| 3 | `utils.test.ts` | `sealLabel`: `prorated` "Rateado", `estimated` "Estimado", `exact` e nulo sem rótulo |
| 4 | `utils.test.ts` | `isPeriodValid`: de ≤ ate, 366 dias, ate até hoje |
| 5 | `usePeriod.test.ts` | URL sem parâmetros: modo `intervalo`; valor inválido cai no padrão |
| 6 | `usePeriod.test.ts` | O mapeamento `semana → week`, `data → anchor`, `de/ate → start/end` |
| 7 | `usePeriod.test.ts` | Trocar o modo limpa `data`; navegar grava `data`; sempre `router.replace` |
| 8 | `usePeriod.test.ts` | ‹ › usam o `start` e o `end` do contexto; "próximo" desabilitado em período parcial |
| 9 | `usePeriod.test.ts` | `personalizado` inválido não habilita a consulta |
| 10 | `useDashboardSection.test.ts` | A chave leva o período, menos a de `stock`; trocar de período não reaproveita o dado antigo (sem placeholder) |
| 11 | `useDashboardSection.test.ts` | As seções disparam em paralelo, sem esperar o contexto |
| 12 | `service.test.ts` | `getContext` e `getSection` montam a query da API e validam a resposta com zod |
| 13 | `context.schema.test.ts` | Aceita o `ContextOut` completo; recusa `mode` desconhecido |
| 14 | `DashboardHeader.test.ts` | Título, subtítulo, lista de período com os seis rótulos e "Comparado com" |
| 15 | `DashboardHeader.test.ts` | Selo só em rateado e estimado |
| 16 | `PeriodSelector.test.ts` | `personalizado` mostra o seletor de datas; os outros modos mostram ‹ › e o período |
| 17 | `PeriodNotices.test.ts` | Primeira contagem em outro período, recuo e em andamento, com a prioridade da §7.2; com `awaiting_day`, nenhum aviso e o cabeçalho de espera |
| 18 | `DashboardSection.test.ts` | Esqueleto com `aria-busy`, erro com "Tentar novamente" que chama `refetch`, conteúdo no slot |
| 19 | `DashboardView.test.ts` | Contexto com `403 FORBIDDEN_ROLE` vai para `forbidden` |
| 20 | `DashboardView.test.ts` | Erro numa seção não derruba as outras; `DASHBOARD_PERIOD_INVALID` mostra a mensagem sob o seletor |
| 21 | `route.test.ts` | O Painel declara `roles: ['admin']` (NAV-03) e a view nova carrega sob demanda |
| 22 | `DashboardView.stories.ts` | Exato, rateado, estimado, primeira contagem, recuo, erro de seção |
| 23 | `TimeBasisChip.test.ts` | Mostra o texto recebido |
