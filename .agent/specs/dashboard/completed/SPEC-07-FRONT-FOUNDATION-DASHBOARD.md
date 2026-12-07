# Dashboard 07 — Frontend: feature, cabeçalho, invólucro das seções e estados

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07), com as stories com axe e a verificação visual adiadas para a passada final (pedido do usuário) |
| Camada       | Frontend (Vue 3 + TanStack Query) |
| Dependências | Dashboard 01 (`/dashboard/context`, `CycleQuery`) e as rotas das Dashboard 02 a 06 e 13 (só os nomes e as consultas); NAV-03 (Painel só do admin); UI-01 a UI-16 (componentes base) |
| Bloqueia     | Dashboard 08 a 12, 14 e 15 |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 37, 49, 51, 68, 73, 102 a 124; [situação de 07/12](../../../docs/dashboard/SITUACAO-2026-12-07.md); frames D1 (`1913:1251`), S1 (`1924:1252`), S4 (`1928:1306`), S5 (`1928:1465`), S6 (`1931:1326`), R1 (`1937:1326`) e R2 (`1937:1868`) do Figma `uQ1EIUdvEy6pG1Uu570cXb` |

> **Revisão 5 (2026-12-07) — fechamento:** a spec sai de `active/` com a base entregue (commits `0dee1a68` e a sequência da `feat/dashboard-front`). **Revisão: stories+axe e verificação visual adiadas para a passada final (pedido do usuário).** Ficam como **não verificado** até lá: `DashboardView.stories.ts` com axe, e a comparação com os frames D1, S4, S5, S6, R1 e R2. A divergência do `BaseIconTile` sem tom `danger` (âmbar) segue **pendente**: a decisão de ampliar o componente é da passada final, porque `shared/components` está fora dos "Arquivos afetados".

> **Revisão 4 (2026-12-07) — implementação (sessão de frontend):** a base está no código e nos testes (45 casos da feature, `vue-tsc` e lint dos arquivos tocados). Divergências registradas: (1) o `BaseIconTile` não tem tom `danger`; o ícone de erro (S5) e o cadeado (S6) usam `amber`, o tom mais próximo, até a UI-01 ganhar o tom (pede a decisão, não é mudança de componente de `shared/` nesta spec); (2) `retry` é `retryOnce`: uma nova tentativa só para falha de rede ou de servidor, nunca para 4xx (um 403 `FORBIDDEN_ROLE` não se repete); (3) o schema das seções é `z.unknown()` até a spec de cada seção (08 a 12 e 14) trazer o seu; as seções mostram só o espaço reservado, sem nota nem conteúdo; (4) o teste do 403 simula a falha na fronteira do serviço, porque o `AxiosError` do mock não passa no `instanceof` de `toApiError` (em produção o cliente e o `toApiError` usam o mesmo módulo); (5) o `aria-labelledby` aponta para a raiz do `BaseSectionHeader`, então o nome acessível da seção inclui a nota da direita; (6) **pendentes:** `DashboardView.stories.ts` (com axe) e a verificação visual pelo frame final (D1, S4, S5, S6, R1, R2), que exige a stack local com o backend e a sessão; o Figma MCP voltou a responder, mas a comparação não rodou. A spec fica em `active/` até esses dois itens.

> **Revisão 3 (2026-12-07) — reescrita pelo painel sem período (acordo, decisões 102 a 124):** a spec era a base de um painel com **seletor de período na URL** (`usePeriod`, ‹ ›, "Personalizado", selo "Rateado" e "Estimado", avisos de primeira contagem e de recuo para a semana). Nada disso existe mais: o painel **não tem filtro de período** (decisões 120 e 121); os quatro cards do topo ficam no **último ciclo fechado** e o filtro, quando existe, é **por card** e escolhe entre os 8 últimos ciclos (Dashboard 08, 09 e 12). A base passa a ser: o cliente do contexto e das seis seções, o cabeçalho do frame D1, o invólucro de seção com os estados dos frames S4 e S5, a tela de acesso negado do frame S6 e a grade responsiva dos frames R1 e R2. O texto anterior está no git: `git show 9123e9d2:.agent/specs/dashboard/SPEC-07-FRONT-FOUNDATION-DASHBOARD.md`.

---

## 1. Objetivo

Criar a base da feature `dashboard`: o cliente do `GET /dashboard/context` e das seis rotas de seção, o **cabeçalho** (título, a posição de "agora", a quantidade de ciclos e o "Último ciclo fechado"), o **invólucro de cada seção** com rótulo, nota à direita, carregando, erro e vazio, a **tela de acesso negado** e a **grade** da página em desktop, tablet e celular. As specs 08 a 12, 14 e 15 só trocam o conteúdo de cada seção. Cada seção tem a própria consulta e falha sozinha (decisão 37).

## 2. Escopo

**Dentro do escopo**
- Estrutura da feature, rota, view, `service`, `schemas` (zod) do contexto, `types`, `constants`, `utils` de formatação.
- `useDashboardContext` e `useDashboardSection` (consulta de uma seção, com o ciclo escolhido no card quando houver).
- `DashboardHeader`, `DashboardSection`, `SectionError`, `TimeBasisChip`, `DashboardForbidden` e o esqueleto da página (S4).
- A ordem das seções e um espaço reservado para cada spec seguinte (§7.5).

**Fora do escopo**
- O conteúdo dos cards e dos gráficos (Dashboard 08 a 12 e 14) e a faixa de avisos (Dashboard 15): aqui só o espaço dela.
- O filtro de ciclo de cada card: o componente é da Dashboard 08 (`CycleSelect`), e as 09 e 12 o reaproveitam.
- Qualquer conta de calendário ou de ciclo: vem pronta do backend (Dashboard 01).
- Seletor de período, "Comparado com", selo "Rateado" ou "Estimado" e avisos de recuo: **não existem mais** (decisões 120 e 121).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/dashboard/route.ts` | alterar | Já com `roles: ['admin']` (NAV-03); o `component` aponta para a view nova |
| `features/dashboard/views/DashboardView.vue` | alterar | Troca o placeholder (§7) |
| `features/dashboard/service.ts` | criar | `dashboardService.getContext()` e `getSection(name, query, schema)` (§6) |
| `features/dashboard/schemas/context.schema.ts` | criar | `contextSchema` (zod) do `ContextOut`, com `cycleRefSchema` e `closingSchema` |
| `features/dashboard/types.ts`, `constants.ts` | criar | Tipos, `SectionName`, `dashboardKeys`, `STALE_TIME_MS`, `SELECTOR_CYCLES` |
| `features/dashboard/utils.ts` (+ `.test.ts`) | criar | `formatCycleRange`, `formatPosition`, `cyclesPillLabel` (§7.1) |
| `features/dashboard/composables/useDashboardContext.ts` | criar | Consulta do contexto |
| `features/dashboard/composables/useDashboardSection.ts` | criar | Consulta genérica de seção (§6) |
| `features/dashboard/components/DashboardHeader.vue` | criar | §7.1 |
| `features/dashboard/components/DashboardSection.vue` | criar | Invólucro (§7.2) |
| `features/dashboard/components/SectionError.vue` | criar | Card de erro do frame S5 (§7.3) |
| `features/dashboard/components/DashboardSkeleton.vue` | criar | Esqueleto da página do frame S4 (§7.4) |
| `features/dashboard/components/DashboardForbidden.vue` | criar | Frame S6 (§7.6) |
| `features/dashboard/components/TimeBasisChip.vue` (+ `.test.ts`) | criar | Selo neutro com o texto recebido ("Hoje", "Ficha atual"), sobre o `BaseBadge` |
| `features/dashboard/fixtures.ts` | criar | Contexto de teste: 8 ciclos, 3 ciclos (S1), nenhum ciclo (S2) |
| `features/dashboard/views/DashboardView.stories.ts` | criar | Os estados da §8 |
| `features/dashboard/README.md` | alterar | Arquivos novos (§5 do AGENT.md) |
| Testes da §12 | criar | — |

Conferido no código (2026-12-07):
- `shared/components` tem `BaseSelect`, `BaseSegmentedControl`, `BaseSkeleton`, `BaseAlert`, `BaseEmptyState`, `BaseIconTile`, `BaseCard`, `BaseBadge`, `BaseButton`, `BaseIconButton`, `BaseSectionHeader`, `BaseStatCard`, `BaseTable`; **não há biblioteca de gráfico** no `package.json` (decisão 51: SVG próprio).
- `shared/layout/MainLayout/navigation.ts` exporta `HOME_ROUTE_NAME = 'painel'`, `STOCK_HOME_ROUTE_NAME = 'estoque'`, `PRODUCTION_HOME_ROUTE_NAME = 'producao'` e `homeRouteNameFor(role)`; é o que a tela de acesso negado usa para o botão.
- O padrão de consulta é `useQuery` com `queryKey` por `computed` (`useExecutions`); o `http` e os envelopes zod vêm de `shared/api` (`successEnvelope`, `ApiError`, `toApiError`).
- `shared/utils/decimal.ts` tem `formatMoney(value: string | null)`; os valores em R$ chegam como texto e **não** viram `number` em conta alguma.
- `features/dashboard/` hoje tem só `README.md`, `route.ts` e `views/DashboardView.vue` (placeholder com `ModuleUnderConstruction`).
- Não há formatador de data e hora em `shared/utils`; `features/inventory/utils.ts` tem um `formatDateTime`, e **a feature não importa de outra** (regra da arquitetura): `formatPosition` nasce aqui, em `utils.ts`, no fuso do navegador (D6).

## 4. Contrato consumido

| Rota | Quem usa | Parâmetros |
|------|----------|------------|
| `GET /dashboard/context` (Dashboard 01) | Cabeçalho e o seletor de ciclo dos cards | nenhum |
| `GET /dashboard/financial` (Dashboard 02) | Dashboard 08 (e os quatro cards do topo) | `cmv_cycle`, `losses_cycle` |
| `GET /dashboard/count-history` (Dashboard 13) | Dashboard 14 | nenhum |
| `GET /dashboard/stock` (Dashboard 03) | Dashboard 09 (e a faixa, Dashboard 15) | nenhum |
| `GET /dashboard/sales-menu` (Dashboard 04) | Dashboard 10 | `category` |
| `GET /dashboard/production-count` (Dashboard 05) | Dashboard 11 | nenhum |
| `GET /dashboard/purchases-pending` (Dashboard 06) | Dashboard 12 (e a faixa) | `cycle` |

Todas só para `admin`. Erros tratados aqui: `403 FORBIDDEN_ROLE` (§7.6) e qualquer outro erro da consulta de uma seção (§7.3). O `404 DASHBOARD_CYCLE_NOT_FOUND` de um ciclo escolhido é tratado pelo card que o escolheu (Dashboard 08), não pelo invólucro.

## 5. Schemas

```ts
// schemas/context.schema.ts
export const cycleRefSchema = z.object({
  execution_id: z.string().uuid(),
  code: z.string(),                        // "CT-0082"
  start_day: z.string(),                   // "2026-11-23" (restaurant day, text)
  end_day: z.string(),
  start_cut_at: z.string(),                // ISO, kept as text
  end_cut_at: z.string(),
  from_at: z.string(),                     // +1 µs applied by the backend: pass back verbatim
  to_at: z.string(),
  revised_at: z.string().nullable(),
})

export const contextSchema = z.object({
  generated_at: z.string(),
  cycles: z.array(cycleRefSchema),         // newest first, up to 8
  latest_closing: closingSchema.nullable(),
})
```

Regra do cliente (decisão 118 do acordo, P4 da Dashboard 01): `from_at`, `to_at` e os cortes são **texto que volta para a API sem passar por `Date`** (o JavaScript perde os microssegundos). Só os campos `*_day` viram data de tela, e sem fuso: o texto `YYYY-MM-DD` é cortado e remontado como "dd/mm", sem `new Date` local, para não trocar o dia em fuso negativo. **O rótulo de um ciclo começa no dia seguinte ao corte anterior** (frame D1: "23/11 a 29/11" com "Saldo inicial · no corte de 22/11"): `start_day` é o dia do **corte** (22/11) e `formatCycleRange` mostra `start_day + 1 dia` (soma por `Date.UTC`, sem fuso, vira o mês e o ano) até `end_day` (Dashboard 08 §7.9). O "corte de {dd/mm}" mostra os dias sem soma.

## 6. Dados: serviço e consultas

```ts
// service.ts
type SectionName = 'financial' | 'count-history' | 'stock' | 'sales-menu' | 'production-count' | 'purchases-pending'
dashboardService.getContext(): Promise<Context>
dashboardService.getSection<T>(name: SectionName, query: Record<string, string | undefined>, schema: ZodType<T>): Promise<T>
```

`getSection` remove do `query` as chaves `undefined` (nenhuma vai à URL como "undefined") e valida a resposta com o `schema` da spec dona da seção.

`useDashboardSection(name, schema, query)` roda `useQuery` com:

- `queryKey = dashboardKeys.section(name, query)`, em que `query` é o objeto reativo (`computed`) dos filtros **do próprio card** (`cmv_cycle`, `losses_cycle`, `category`, `cycle`); sem filtro, a chave é só o nome. Um ciclo escolhido nunca reaproveita o dado de outro (cada ciclo tem a chave dele);
- `staleTime` de 60 s (`STALE_TIME_MS`), `refetchOnWindowFocus` ligado, **sem polling**;
- **sem `placeholderData`** por padrão nas consultas com ciclo na chave: trocar o ciclo mostra o esqueleto, não o número do ciclo anterior. A opção `keepPrevious: true` (usada por `financial`, `purchases-pending` e `sales-menu`, em que a resposta traz **outros** cards que o filtro não muda) mantém a resposta anterior, e **cada card que depende do filtro** compara o ciclo (ou a categoria) da resposta com o pedido e mostra o esqueleto enquanto forem diferentes (Dashboard 08 §6). As sem filtro mantêm o dado enquanto recarregam em segundo plano (`isFetching` não troca o conteúdo por esqueleto: só `isPending` troca);
- `retry: 1` (uma nova tentativa antes de mostrar o erro, para não segurar o esqueleto por tempo demais).

O contexto e as seis seções começam **em paralelo**; nenhuma espera o contexto (D1). O contexto só alimenta o cabeçalho e o seletor de ciclo dos cards; a seção que usa o filtro manda `undefined` até a pessoa escolher, e o backend devolve o último ciclo.

## 7. Telas e componentes

### 7.1. Cabeçalho (`DashboardHeader`, frame D1)

- À esquerda: título **"Visão Geral da Empresa"** e subtítulo **"Custos, estoque, produção e vendas do restaurante."** (o item do menu continua "Painel", decisão 68).
- À direita, em cima, duas pílulas neutras (`BaseBadge`, estilo de contorno, 36 px de altura como no frame):
  1. ícone de calendário e **"Posição de {dd/mm/aaaa}, {HH:mm}"**, de `generated_at` do contexto (`formatPosition`). É a hora da consulta, não a do último ciclo;
  2. **"Últimos {n} ciclos"** (`cyclesPillLabel`), com `n = cycles.length` do contexto; **"Último ciclo"** quando `n = 1`; **"Nenhuma contagem completa"** quando `n = 0` (texto do frame S2; P1).
- Abaixo das pílulas, alinhado à direita, em texto pequeno: **"Último ciclo fechado: {dd/mm} a {dd/mm/aaaa}"** (`formatCycleRange` do primeiro ciclo: do dia seguinte a `start_day` até `end_day`); **"Sem ciclo fechado"** quando `n = 0`.
- Carregando o contexto: as duas pílulas e a linha em `BaseSkeleton`; título e subtítulo aparecem sempre.
- Erro no contexto: título, subtítulo e a linha "Não foi possível carregar o último ciclo." (texto de apoio vermelho, sem botão: as seções têm o delas); as seções **seguem** (D1).

A faixa de avisos (Dashboard 15) fica logo abaixo do cabeçalho; esta spec reserva o espaço (§7.5).

### 7.2. Invólucro de seção (`DashboardSection`)

Recebe `label` (o rótulo em caixa alta pequena, "VISÃO FINANCEIRA"), `note` (opcional, o texto à direita, cinza: "Último ciclo · 23/11 a 29/11/2026"), `state` (`pending | error | ready | empty`), `errorTitle` e um `onRetry`; o conteúdo vai num slot. Renderiza:

| Estado | O que mostra |
|--------|--------------|
| `pending` | O rótulo e a nota (se já conhecida) e o esqueleto do conteúdo (`slot#skeleton`; sem ele, um bloco `BaseSkeleton` de altura fixa); `aria-busy="true"` na seção |
| `error` | O rótulo e o `SectionError` (§7.3), no lugar do conteúdo |
| `empty` | O rótulo e o slot `empty` (cada spec de seção traz o seu `BaseEmptyState`, padrão A da decisão 49) |
| `ready` | O rótulo, a nota e o slot padrão |

O rótulo é um `<h2>` visualmente pequeno (`BaseSectionHeader`); o título dos cards dentro dele é `<h3>`. Cada seção é uma `<section aria-labelledby>`.

Rótulos e notas, na ordem da página (decisão 61; frames D1, S5):

| Seção | Rótulo | Nota à direita |
|-------|--------|----------------|
| Financeiro | VISÃO FINANCEIRA | "Último ciclo · {dd/mm} a {dd/mm/aaaa}" |
| Evolução | EVOLUÇÃO POR CONTAGEM | "Últimos {n} ciclos · fechamentos de ciclo" |
| Estoque | VALOR E SAÚDE DO ESTOQUE | "Posição de {dd/mm/aaaa}, {HH:mm} · última contagem completa em {dd/mm}" |
| Vendas | VENDAS E CARDÁPIO | "{dd/mm} a {dd/mm/aaaa}" (o ciclo que a seção segue; Dashboard 10) |
| Produção | PRODUÇÃO E CONTAGENS | — |
| Compras | COMPRAS E PENDÊNCIAS | — |

Cada nota vem da resposta da própria seção (não do contexto): quem a monta é a spec da seção, e o invólucro só a exibe. Assim a nota nunca contradiz o conteúdo (por exemplo, ao escolher outro ciclo no card).

### 7.3. Erro de seção (`SectionError`, frame S5)

Card branco de borda vermelha clara: ícone de alerta num `BaseIconTile` vermelho claro; título **"Não foi possível carregar {errorTitle}"**; texto **"Os outros blocos continuam atualizados. Verifique a conexão e tente de novo."**; botão primário **"Tentar novamente"** à direita, com ícone de recarregar, que chama o `refetch` **só daquela consulta** e fica `loading` enquanto roda.

`errorTitle` de cada seção: "o financeiro do ciclo", "a evolução por contagem", "o estoque", "vendas e cardápio", "produção e contagens", "compras e pendências". Mensagem da API, quando existir, **não** aparece aqui (o frame traz um texto fixo; a mensagem técnica fica no log).

A seção do **financeiro** carrega também os quatro cards do topo (Dashboard 08): quando ela falha, os quatro cards **somem** e o `SectionError` fica sob o rótulo da visão financeira, como no frame S5 (que não tem os cards do topo). Os outros blocos seguem.

### 7.4. Carregando (frame S4)

`DashboardSkeleton` (usado só na primeira carga, quando todas as consultas estão `pending`): cabeçalho com as pílulas em esqueleto, a faixa em uma barra, os quatro cards do topo, o cartão grande do CMV com o lateral de perdas, o gráfico de evolução e os blocos seguintes, com as mesmas alturas do conteúdo pronto para a página não pular. Depois da primeira carga, **cada seção** troca o próprio esqueleto de forma independente (§7.2, `pending`). `aria-busy` na página enquanto houver consulta pendente; sem animação para quem pede `prefers-reduced-motion`.

### 7.5. Grade e responsividade (frames D1, R1, R2)

A ordem fixa, de cima para baixo (decisão 61 e frame D1):

1. cabeçalho (§7.1);
2. faixa "Pede ação hoje" (Dashboard 15; espaço reservado);
3. quatro cards do topo (Dashboard 08, da consulta `financial`);
4. VISÃO FINANCEIRA (Dashboard 08);
5. EVOLUÇÃO POR CONTAGEM (Dashboard 14);
6. VALOR E SAÚDE DO ESTOQUE (Dashboard 09);
7. VENDAS E CARDÁPIO (Dashboard 10);
8. PRODUÇÃO E CONTAGENS (Dashboard 11);
9. COMPRAS E PENDÊNCIAS (Dashboard 12).

| Largura | Comportamento (frame) |
|---------|-----------------------|
| Desktop (≥ 1024 px, frame D1) | Coluna central de até 1280 px; quatro cards do topo em quatro colunas; as seções com dois blocos usam a divisão do frame (CMV com perdas ao lado, estoque em duas colunas) |
| Tablet (640 a 1023 px, frame R1, 768) | Cards do topo em **2 × 2**; todas as seções em **coluna única**; a faixa quebra em duas linhas; o cabeçalho põe as pílulas abaixo do título |
| Celular (< 640 px, frame R2, 390) | Coluna única; a faixa vira lista; as pílulas e a linha do último ciclo abaixo do título, em largura total; o detalhe de cada seção segue o frame R2 (barras, calculo do CMV em lista e tabelas em linhas), que **a spec de cada seção descreve** |

A mudança de coluna é por classes do Tailwind (`sm:`, `lg:`), sem JavaScript de largura.

### 7.6. Acesso negado (`DashboardForbidden`, frame S6)

Quando **o contexto ou qualquer seção** devolve `403 FORBIDDEN_ROLE` (a guarda do NAV-03 já barra quem não é admin, então o caso é o papel ter mudado com a página aberta), a view troca **toda a página** pela tela do frame, **dentro do `MainLayout`** (menu e topo continuam): um cartão grande e centralizado, `BaseIconTile` vermelho claro com cadeado, título **"Você não tem acesso ao painel"**, texto **"O painel inicial mostra custos e estoque de toda a empresa e é exclusivo para administradores. Peça acesso a quem administra o restaurante ou continue pelo menu."** e o botão primário **"Ir para {Estoque|Produções}"**, que faz `router.push({ name: homeRouteNameFor(role) })` com o papel da sessão (`stockist` → "Estoque", `cook` → "Produções"; para qualquer outro papel, "Ir para o início" leva ao `HOME_ROUTE_NAME`). Sem número de erro nem código na tela.

## 8. Estados

| Estado | Como aparece |
|--------|--------------|
| Primeira carga | `DashboardSkeleton` (§7.4) |
| Tudo pronto, 8 ciclos | Frame D1 |
| Menos de 8 ciclos (3 ciclos, S1) | Pílula "Últimos 3 ciclos"; as seções mostram o que têm (Dashboard 08 e 14) |
| Nenhum ciclo fechado (S2) | Pílula "Nenhuma contagem completa" e "Sem ciclo fechado"; cada seção mostra o próprio vazio (Dashboard 08 a 12) |
| Uma seção com erro (S5) | Só ela mostra o `SectionError`; as outras seguem |
| Contexto com erro | Cabeçalho com a linha de erro; as seções seguem |
| `403 FORBIDDEN_ROLE` | `DashboardForbidden` (§7.6) |
| Sem rede em todas as consultas | Cada seção com o próprio erro; nada de um erro geral |

## 9. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | As seções não esperam o contexto | Cada rota resolve o ciclo por conta própria (Dashboard 01 e 02); esperar o contexto atrasaria todas, e cada uma falha sozinha (decisão 37) |
| D2 | Sem `placeholderData` por padrão; `keepPrevious` só com a comparação por card | Mostrar o valor do ciclo anterior sob o título do novo seria número errado, mesmo por um instante; mas numa resposta com vários cards, esperar tudo piscaria os que o filtro não muda |
| D3 | Sem estado do painel na URL e sem `store` Pinia | O painel não tem filtro global (decisões 120 e 121); o filtro de cada card é estado local do card e some ao recarregar a página, que volta ao último ciclo |
| D4 | O erro do financeiro esconde os quatro cards do topo | O frame S5 mostra a página sem eles; os cards vêm da mesma consulta, e mostrar quatro cartões vazios ao lado de um erro confundiria |
| D5 | Texto de erro fixo, sem a mensagem da API | É o do frame S5; mensagem técnica na tela não ajuda quem administra o restaurante |
| D6 | `formatPosition` usa o fuso do navegador | A "Posição de" é a hora que a pessoa vê agora; o dia do ciclo (`*_day`) é texto e não passa por fuso (§5). O restaurante e o administrador, na prática, estão no mesmo fuso |
| D7 | `retry: 1` em vez do padrão do cliente | O esqueleto não deve segurar a página por três tentativas; o botão "Tentar novamente" cobre o resto |
| D8 | O acesso negado aparece na página, dentro do layout | É o frame S6 (a spec anterior mandava ir a `forbidden`) |

## 10. Ajustes em outras specs

- **NAV-01:** nota de revisão "a view do Painel é substituída pela Dashboard 07".
- **Dashboard 08:** o `CycleSelect` (o filtro por card, com os 8 ciclos fechados do contexto) nasce lá; as Dashboard 09 e 12 o reaproveitam.
- **Dashboard 15:** reserva o espaço da faixa abaixo do cabeçalho (§7.5).
- **Acordo:** P9 (frames) fica fechada para a base com os frames S4 a S6, R1 e R2; as telas de cada seção seguem nas specs delas.

## 11. Critérios de aceite

- [ ] O Painel abre sem parâmetro algum na URL e **não escreve** nela.
- [ ] O cabeçalho mostra título, subtítulo, "Posição de" (de `generated_at`), "Últimos {n} ciclos" e "Último ciclo fechado: {start_day + 1} a {end_day}" do primeiro ciclo (rótulo da Dashboard 08 §7.9) do contexto, e os textos de zero ciclo.
- [ ] O contexto e as seis seções disparam em paralelo; nenhuma espera outra.
- [ ] Uma seção com erro mostra o texto do frame S5 e "Tentar novamente", que recarrega só ela, sem afetar as outras; o erro do financeiro esconde os quatro cards do topo.
- [ ] `403 FORBIDDEN_ROLE` em qualquer consulta mostra o acesso negado do frame S6, dentro do layout, com o botão certo para cada papel.
- [ ] Trocar o ciclo de um card mostra o esqueleto **daquele** card (os outros não piscam) e nunca o número do ciclo anterior.
- [ ] Nenhuma data de ciclo passa por fuso (o dia vem do texto), nenhum `from_at`/`to_at` é alterado, nenhum valor em R$ vira `number`.
- [ ] Tablet (768) em 2 × 2 e coluna única, e celular (390) em coluna única, como R1 e R2.
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes.

## 12. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `utils.test.ts` | `formatCycleRange` com `2026-11-22` e `2026-11-29`: "23/11 a 29/11/2026" (começa no dia seguinte ao corte); virada de mês e de ano; resultado igual em fuso negativo |
| 2 | `utils.test.ts` | `formatPosition`: "07/12/2026, 09:40" |
| 3 | `utils.test.ts` | `cyclesPillLabel`: 8 → "Últimos 8 ciclos"; 1 → "Último ciclo"; 0 → "Nenhuma contagem completa" |
| 4 | `context.schema.test.ts` | Aceita o contexto de 8, 3 e nenhum ciclo; recusa `execution_id` que não é UUID |
| 5 | `service.test.ts` | `getContext` e `getSection` montam a URL certa, descartam chaves `undefined` e validam a resposta com o zod |
| 6 | `useDashboardSection.test.ts` | A chave leva os filtros do card; ciclos diferentes têm chaves diferentes; trocar o ciclo não reaproveita o dado antigo (sem placeholder); com `keepPrevious`, a resposta anterior fica disponível para a comparação do card |
| 7 | `useDashboardSection.test.ts` | `isFetching` sem `isPending` não derruba o conteúdo; `retry` de uma tentativa |
| 8 | `useDashboardSection.test.ts` | As seis seções e o contexto disparam em paralelo, sem esperar o contexto |
| 9 | `DashboardHeader.test.ts` | Título, subtítulo, as duas pílulas e a linha do último ciclo com 8 ciclos |
| 10 | `DashboardHeader.test.ts` | Zero ciclos: "Nenhuma contagem completa" e "Sem ciclo fechado"; um ciclo: "Último ciclo" |
| 11 | `DashboardHeader.test.ts` | Contexto carregando: esqueleto nas pílulas; contexto com erro: linha de erro e título presentes |
| 12 | `DashboardSection.test.ts` | Os quatro estados da §7.2; `aria-busy` só em `pending`; rótulo como `h2` e `aria-labelledby` |
| 13 | `SectionError.test.ts` | Textos do frame S5; "Tentar novamente" chama o `refetch` uma vez e fica `loading` |
| 14 | `DashboardForbidden.test.ts` | Texto do frame S6; o botão "Ir para Estoque" (estoquista) e "Ir para Produções" (cozinheiro) navega para `homeRouteNameFor` |
| 15 | `DashboardView.test.ts` | Primeira carga mostra o esqueleto; depois, as seções na ordem da §7.5 |
| 16 | `DashboardView.test.ts` | Erro numa seção não derruba as outras; o erro do financeiro esconde os quatro cards |
| 17 | `DashboardView.test.ts` | `403 FORBIDDEN_ROLE` no contexto, ou em uma seção, mostra a tela de acesso negado |
| 18 | `DashboardView.test.ts` | A URL não ganha parâmetro algum durante o uso |
| 19 | `route.test.ts` | O Painel declara `roles: ['admin']` (NAV-03) e a view carrega sob demanda |
| 20 | `TimeBasisChip.test.ts` | Mostra o texto recebido ("Hoje", "Ficha atual") |
| 21 | `DashboardView.stories.ts` | Oito ciclos, três ciclos, nenhum ciclo, carregando, erro de seção, acesso negado |

## 13. Perguntas

| # | Pergunta | Recomendação |
|---|----------|--------------|
| P1 | O frame D1 escreve **"Últimas 8 contagens"** (e o S2, "Nenhuma contagem completa", que a spec mantém para zero ciclos) na pílula do cabeçalho, e a situação (S1) fala em "4 contagens, 3 ciclos". Mas o painel mostra **ciclos** (8 ciclos pedem 9 contagens completas), então "8 contagens" contradiz o gráfico e a nota "Últimos {n} ciclos" da evolução. Qual texto? | **"Últimos {n} ciclos"**, igual na pílula, na nota da evolução e no gráfico; trocar o frame D1 |
| P2 | O frame S5 mostra os quatro cards do topo **sumidos** quando o financeiro falha (D4). Aceitar, ou mostrar os cards com "—" e um aviso? | **Aceitar o frame** (D4): cards sem valor são pior que nenhum |
| P3 | A "Posição de" usa o relógio do navegador (D6). O restaurante pode ter fuso diferente do administrador? | **Manter o fuso do navegador** enquanto não houver `timezone` da empresa no contexto; o dia do ciclo já é texto sem fuso |

> **Perguntas decididas em 2026-12-07:** o usuário aceitou as recomendações da tabela acima; elas valem como decisões 125 a 136 do acordo (§O).
