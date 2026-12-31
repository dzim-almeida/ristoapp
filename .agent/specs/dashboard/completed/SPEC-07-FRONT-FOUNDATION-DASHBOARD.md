# Dashboard 07 — Base das telas: dados, período na URL e formatos

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (`features/dashboard`) |
| Dependências | [UI-22](../../components/completed/SPEC-22-DASHBOARD-BASE-UI.md); backend [Dashboard 01](./SPEC-01-FOUNDATION-PERIODS-DASHBOARD.md) a [05](./SPEC-05-PURCHASES-DASHBOARD.md) |
| Bloqueia     | Dashboard 08 a 15 |
| Referência   | [Arquitetura](../../../docs/dashboard/ARQUITETURA.md) §4; [índice](../README.md) §4 (bloco → campo → rota); [`LINKS.md`](../../../docs/dashboard/figma/LINKS.md), Paleta |

> **Revisão 1 (2026-12-31, implementação):** `useRouteTarget()` devolve uma função `(nome, destino)`, para servir às linhas de uma lista (um composable não roda dentro de `v-for`); fica em `composables/useRouteTarget.ts`. As cores têm um mapa de classes (`CHART_COLORS`), porque o Tailwind só encontra o nome por extenso. Os testes dos schemas das respostas ficaram num arquivo só (`responses.schema.test.ts`). `test-support/test-utils.ts` monta os composables nos testes. As fixtures foram gravadas das respostas reais do backend (mundo da Dashboard 06).

---

## 1. Objetivo

Tudo o que os blocos têm em comum e que não aparece sozinho na tela: ler as oito rotas, guardar o período no endereço e escrever dinheiro, datas e percentuais sempre do mesmo jeito.

## 2. Escopo

**Dentro do escopo:** schemas, `service`, consultas, período na URL, formatos, cores por sentido, nomes das rotas de destino.
**Fora do escopo:** qualquer componente ou tela (08 a 15). `/painel` continua com a tela provisória.

## 3. Arquivos afetados (`frontend/src/features/dashboard/`)

| Arquivo | Ação | O quê |
|---------|------|-------|
| `constants.ts`, `types.ts`, `service.ts` | criar | §4 e §6 |
| `schemas/{common,periods,cmv,items,dishes,purchases}.schema.ts` | criar | §4.1 |
| `schemas/period-query.schema.ts` | criar | §5 |
| `composables/usePeriod.ts` | criar | §5 |
| `composables/{usePeriods,useCmv,useGroupItems,useDishChart,usePurchases}.ts` | criar | §4.2 |
| `utils/{format,period,index}.ts` | criar | §6 |
| `test-support/fixtures.ts` | criar | O novembro do exemplo ([especificação](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §10) nas cinco rotas do Painel |
| `README.md` | alterar | Nova estrutura |
| `*.test.ts` ao lado de cada um | criar | §9 |

## 4. Dados

### 4.1. Schemas

Um arquivo zod por arquivo de `backend/src/modules/dashboard/schemas/`, com os mesmos nomes de campo. Dinheiro, quantidade e percentual são texto decimal (`/^-?\d+(\.\d+)?$/`); datas são `YYYY-MM-DD`; meses, `YYYY-MM`. Nulo só onde o Pydantic declara `| None`.

Três listas aceitam valor desconhecido, para uma versão nova da API não derrubar a tela: `reasons` (texto), `cause` e `issue`. A tela trata o desconhecido com o texto geral de cada bloco.

### 4.2. Rotas e consultas

| Função do `service` | Rota | Composable |
|---------------------|------|------------|
| `getPeriods(period)` | `/dashboard/periods` | `usePeriods` |
| `getCmv(period)` | `/dashboard/cmv` | `useCmv` |
| `getItems(period, filters)` | `/dashboard/items` | `useGroupItems(period, groupId)`, só com o grupo aberto e `page_size=5` |
| `getDishChart(period)` | `/dashboard/dishes/chart` | `useDishChart` |
| `getPurchases(period)` | `/dashboard/purchases` | `usePurchases` |
| `getDishes`, `getPrices`, `getSuppliers` | `/dashboard/dishes`, `/prices`, `/suppliers` | Dashboard 15 |

- Chaves: `['dashboard', rota, period, ...filtros]`. O Painel dispara as quatro rotas dos blocos ao mesmo tempo, sem esperar `/periods`.
- `refetchOnMount: 'always'`: quem lança uma venda ou valida uma contagem e volta ao Painel vê o número novo. O dado guardado aparece enquanto o novo chega.
- Trocar de período mostra o esqueleto. Nunca o número do período anterior sob o nome do novo.
- Novas tentativas: a regra geral do `queryClient` (rede e 5xx, até duas).

## 5. Período no endereço

`usePeriod()` lê e grava o período na URL. O mesmo vale nas páginas "Ver todos", então um link copiado abre igual.

| Escolha | URL | Parâmetros da API |
|---------|-----|-------------------|
| Como a tela abre | sem nada | nenhum: a API escolhe o último ciclo, ou o ciclo em aberto se não há nenhum |
| Último ciclo | `?periodo=ultimo-ciclo` | `period=last_cycle` |
| Últimos 3 ciclos | `?periodo=ultimos-3-ciclos` | `period=last_3_cycles` |
| Personalizado | `?periodo=personalizado&de=<id>&ate=<id>` | `period=custom`, `first_count_id`, `last_count_id` |
| Mês | `?periodo=mes&mes=2026-11` | `period=month`, `month` |
| Últimos 3 meses | `?periodo=ultimos-3-meses` | `period=last_3_months` |
| Ano | `?periodo=ano&ano=2026` | `period=year`, `year` |
| Ciclo em aberto | `?periodo=em-aberto` | `period=open` |

- Escolha incompleta ou malformada (mês "2026-13", `de` sem `ate`, id que não é uuid) vale como "sem nada".
- `PERIOD_INVALID` (422) e `PERIOD_COUNT_NOT_FOUND` (404) limpam o período da URL, e a tela abre no padrão. O campo sempre mostra o período que está valendo.
- Grava com `router.replace`, mantém os filtros de outras chaves e tira `pagina`.

## 6. Formatos e constantes

### 6.1. `utils/format.ts` e `utils/period.ts`

| Função | Exemplo |
|--------|---------|
| `wholeMoney(value)` | "43100.00" → "R$ 43.100"; "-400.00" → "−R$ 400" (U+2212); "0.00" → "R$ 0" |
| `percent(value)` | "45.7" → "45,7%"; "100.0" → "100,0%"; nulo → "—" |
| `quantity(value, unit)` | "84.000", kg → "84 kg" |
| `shortDate(day)` | "03/12"; com ano, "03/12/2025", quando não é o ano corrente |
| `dayRange(start, end)` | "26/10 a 03/12"; com ano nas duas pontas quando uma delas não é do ano corrente |
| `monthName(month)`, `monthShort(month)` | "Novembro"; "Nov"; de outro ano, "Novembro de 2025" |
| `plural(n, um, muitos)` | "1 ciclo", "2 ciclos" |
| `periodTitle(selected)` | tabela abaixo |
| `periodDates(selected)` | "26/10 a 03/12"; aberto, "desde 03/12"; `no_count`, "até hoje"; `empty`, vazio |

Preços e "a mais / a menos" usam `formatMoney`, com 2 casas. A conta é em texto decimal, nunca em `number`; só a geometria dos gráficos usa `number`.

| `selected` | `periodTitle` |
|-----------|----------------|
| `last_cycle` | "Último ciclo" |
| `last_3_cycles` | "Últimos 3 ciclos"; com só 2 completos, "Últimos 2 ciclos" |
| `custom` | "Personalizado · 3 ciclos" |
| `month` | "Novembro · 2 ciclos"; sem ciclo, "Outubro · sem ciclo" |
| `last_3_months` | "Últimos 3 meses · 6 ciclos" |
| `year` | "Ano 2026 · 22 ciclos" |
| `stage` `open` ou `first_count` | "Ciclo em aberto" |
| `stage` `no_count` | "Desde o início do uso" |

### 6.2. Cores por sentido (`constants.ts`)

| Constante | Conteúdo |
|-----------|----------|
| `GROUP_COLORS` | Posições 1 a 10: `red`, `sky`, `forest`, `amber`, `indigo`, `mint`, `lilac`, `slate`, `cream`, `ice`; `preparations`: `teal`; `removed`: `silver`. Texto escuro sobre `amber`, `mint`, `lilac`, `cream`, `ice`, `teal` e `silver` |
| `PATH_COLORS` | Vendas `sky`, Produção `teal`, Perdas `red`, Ajustes `amber`, Não explicado `red` hachurado, Saída sem registro `sky` hachurado |
| `LOSS_CAUSES` | `spoiled` "Estragou" `red`; `prep_error` "Erro de preparo" `amber`; `unknown` "Sem causa informada" `gray`; `dropped` "Queda ou quebra" `sky`; `other` "Outro" `mint`; `contamination` "Contaminação" `indigo`; `expired` "Vencida" `lilac` (D3) |
| `SUPPLIER_COLORS` | `sky`, `forest`, `amber`, `indigo`, `mint`; Outros `slate`; Sem fornecedor `silver` |

### 6.3. Destinos

`ROUTES` guarda os nomes, e `useRouteTarget(name, location)` devolve `null` quando a rota não existe (story, teste ou spec ainda não feita): o texto fica sem link.

| Destino | Nome da rota |
|---------|--------------|
| Resultado da contagem | `contagem-resultado` |
| Nova contagem | `contagem-nova` |
| CMV por período / um ciclo | `contagem-cmv` / `contagem-ciclo` |
| Movimentações | `movimentacoes` |
| Lançar vendas / um lançamento | `vendas-novo` / `vendas-lancamento` |
| Insumo / ficha técnica / fornecedor | `estoque-insumo` / `ficha-tecnica` / `compras-fornecedor` |
| Páginas "Ver todos" | `painel-insumos`, `painel-pratos`, `painel-precos`, `painel-fornecedores` (Dashboard 15) |

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | A tela não soma nem calcula: percentuais, totais e "Outros" vêm da API |
| D2 | Reais inteiros nos valores do Painel, como no Figma. Como cada valor é arredondado sozinho, uma coluna pode diferir do total em R$ 1 |
| D3 | **"Vencida" em lilás (`#C2A8E6`), a aprovar.** Está na paleta, não é de outra causa e passa no teste de daltonismo contra as outras seis (menor diferença 10,8; o alvo é 8) |
| D4 | Grupo excluído em cinza (`#94A3B8`), com o nome gravado e "(excluído)" ao lado. **Texto a aprovar** |
| D5 | O nome do grupo vem da API: a tela diz **"Preparos"**, e não "Produção" como o desenho. É o nome que o sistema usa desde 2026-12-30. A parte do caminho continua "Produção" |
| D6 | Período inválido abre no padrão, sem mensagem: o campo já diz qual período está na tela |

## 8. Critérios de aceite

- [x] As respostas do exemplo de novembro passam nos schemas, com e sem vendas.
- [x] Cada escolha da §5 vai e volta pela URL sem perda.
- [x] `check_harness.py` sem achados (README da feature em dia).

## 9. Casos de teste

**`schemas/*.schema.test.ts`**
1. Cada rota: a fixture de novembro passa; um campo obrigatório a menos é recusado.
2. `path.sales`, `stock`, `groups` e `results` nulos passam; `reasons` com valor novo passa.

**`schemas/period-query.schema.test.ts`**
3. As oito escolhas da §5: URL → período → parâmetros da API → URL.
4. "2026-13", `de` sem `ate`, id inválido, ano "26" e `periodo` desconhecido: período padrão.

**`composables/usePeriod.test.ts`**
5. Escolher um mês grava a URL com `replace`, mantém `busca` e tira `pagina`.
6. `PERIOD_COUNT_NOT_FOUND` limpa só as chaves do período; erro de rede não limpa.

**`service.test.ts`**
7. Cada função chama a rota certa com os parâmetros; sem período, sem parâmetro de período.
8. `getItems` com grupo manda `group_id` e `page_size=5`.

**`composables/useCmv.test.ts`**
9. Trocar o período: carregando, sem o dado antigo. Voltar à tela: mostra o guardado e busca de novo.

**`utils/*.test.ts`**
10. `wholeMoney`, `percent`, `quantity`: exemplos da §6.1, arredondamento de "0.50" e "-0.40" ("R$ 0", sem sinal).
11. `periodTitle` e `periodDates`: uma linha por caso da tabela, com data de outro ano.
