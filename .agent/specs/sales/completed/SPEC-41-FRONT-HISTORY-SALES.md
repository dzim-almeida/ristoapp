# Sales 41 — Histórico de vendas (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Sales 37](./SPEC-37-FRONT-ONE-PAGE-POSTING-SALES.md), [Sales 39](./SPEC-39-HISTORY-FILTERS-SALES.md), [Sales 40](./SPEC-40-MISSING-DAYS-SALES.md) |
| Bloqueia     | — |
| Referência   | [Acordo](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) decisões **256 a 259, 261 a 264**; fato F10. Sem frame no Figma |

> **Revisão 1 (2026-12-31), implementação.** (1) As opções do período dizem "Vendas de todas as datas", "Vendas deste mês", "Vendas do mês passado", "Vendas dos últimos 30 dias" e "Vendas dos últimos 90 dias" (contração em português); o campo ficou com 240 px. (2) Os rótulos da frequência são "Diária", "Semanal" e "Mensal", e as mensagens de erro do diálogo falam em "frequência". (3) Havendo lançamentos a confirmar e sem faturamento ao mesmo tempo, o cartão mostra os dois, separados por " · ". (4) Arquivo de apoio a mais: `PostingRevenue.vue`, o faturamento de um lançamento na tabela e no cartão do celular. (5) O foco volta depois da animação do diálogo: à linha, ao título do bloco ou, se o bloco sumiu, ao título da página. (6) A story passou a usar os espaçamentos do `MainLayout` e a registrar as rotas de lançar e de detalhe; larguras (1280, 768 e 390 px) e axe conferidos nela com Playwright: tabela sem rolagem em 1280, rolagem dentro do cartão em 768, cartões em 390. (7) Navegador (V10 a V13) na sessão corretiva de UX; suíte completa no fim do grupo C ([roteiro](../ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md) §4).
>
> **Revisão 2 (2026-12-31), sessão de UX no navegador.** (1) Atraso e dias faltantes juntos viram **um** aviso, "Faltam vendas para lançar": o atraso na primeira linha, com "Lançar o que falta", e os intervalos embaixo. Só um dos dois: como antes. (2) Quem nunca lançou não vê o lembrete: a lista vazia já diz, com o mesmo botão. (3) "Marcar" a partir de um intervalo fecha o diálogo, avisa e devolve o foco. (4) Abaixo de 1280 px o responsável vai para baixo do código, e a tabela cabe em 768 px com as ações à vista. (5) Registro manual sem "100% com ficha ou revenda", como a Sales 42 §7.1. (6) Busca "Código, arquivo, produto", sem corte. (7) Faturamento de milhão numa linha só nos cartões. (8) Botões do cabeçalho à direita do título em 1280 px.

---

## 1. Objetivo

A página de Vendas mostra o faturamento do período escolhido, os dias que faltam com a ação ao lado, e funciona no celular.

## 2. Escopo

**Dentro do escopo:** filtros, cartões, tabela e cartões do histórico, dias faltantes, lembrete, diálogo de frequência, textos. **Fora do escopo:** detalhe (Sales 42); gráfico.

## 3. Inventário do Figma

Não há frame. Blocos de hoje da `SalesView`, mais a lista com ação ao lado das fichas.

## 4. Estrutura de arquivos

Em `frontend/src/features/sales/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `components/MissingDays.vue` + teste | criar | §8.2 |
| `composables/useMissingDays.ts` | criar | Consulta `['sales', 'missing-days']` |
| `components/PostingsSummaryCards.vue`, `PostingsFilters.vue`, `PostingsTable.vue`, `PostingReminder.vue`, `RhythmDialog.vue`, `ClosedDaysDialog.vue` + testes | alterar | §8 |
| `components/SalesGuidanceCards.vue` | alterar | §8.6 |
| `composables/usePostingsFilters.ts`, `usePostingsSummary.ts` | alterar | Período pela data das vendas |
| `schemas/filters.schema.ts`, `posting.schema.ts` + testes | alterar | §6 |
| `service.ts`, `utils.ts`, `constants.ts`, `types.ts`, `fixtures.ts` + testes | alterar | `salesRange(preset, today)` no lugar de `periodStart` |
| `views/SalesView.vue` + teste e stories, `README.md` | alterar | — |

## 5. Rota e navegação

`/vendas` com os mesmos parâmetros. `periodo` ganha `mes-passado`. `?abrir=dias-sem-vendas` aceita `de` e `ate`, que preenchem o campo do diálogo.

## 6. Contrato consumido

- Lista e resumo com `sales_from` e `sales_to`. **Contra a API antiga** eles são recusados (`extra="forbid"`): esta spec só vai ao ar depois da Sales 39 (roteiro §5).
- `GET /missing-days`. `NOT_FOUND` ou outra falha: o bloco não aparece, e o resto da página funciona.
- `confirmed_from` deixa de ser enviado.

## 7. Dados

`salesRange(preset, today)`, com `today = operationalToday(new Date())`:

| Opção | De | Até |
|-------|----|-----|
| Todas as datas | — | — |
| Este mês | dia 1 | hoje |
| Mês passado | dia 1 do anterior | último dia do anterior |
| Últimos 30 dias, Últimos 90 dias | hoje − 29, − 89 | hoje |

Lançar, cancelar, marcar e desmarcar invalidam `['sales']`, que já cobre a consulta nova.

## 8. Tela e textos

### 8.1. Cabeçalho

"Vendas" · "Lance as vendas do caixa para acompanhar o faturamento e o consumo esperado pelas fichas. O estoque não muda." Botões: "Frequência: Semanal", "Dias sem vendas", **"Lançar vendas"**.

### 8.2. Dias faltantes (`MissingDays`)

Acima dos cartões, só quando faltam. `BaseAlert` `warning`:

- Título: "Falta 1 dia de vendas" ou "Faltam {n} dias de vendas". Apoio: "Nos últimos 90 dias, entre os lançamentos que você já fez."
- Uma linha por intervalo, do mais novo ao mais velho: "03/12 a 05/12 · 3 dias" ou "Ter 08/12"; botões **"Lançar"** (abre `/vendas/novo?de=&ate=`) e **"Marcar sem vendas"**.
- "Marcar sem vendas" abre o diálogo de dias sem vendas com o intervalo preenchido; confirmar é "Marcar", lá. Intervalo acima de 31 dias: o diálogo recebe os 31 primeiros e a mensagem do limite.
- 3 linhas e "Ver todos ({n})".

### 8.3. Lembrete

| Caso | Texto |
|------|-------|
| Nunca lançou | "Nenhuma venda lançada" · "Lance o primeiro período para acompanhar o faturamento." |
| Atrasado | "Vendas lançadas até 21/12, há 9 dias" · "Sua frequência é semanal. Lance o período que falta." |

Botão "Lançar vendas". `days_behind` já desconta os dias marcados (Sales 40): com desconto, "há {n} dias" vem dele.

### 8.4. Filtros e cartões

- Busca: "Buscar por código, arquivo ou produto...". Período: "**Vendas de** todas as datas", "este mês", "mês passado", "últimos 30 dias", "últimos 90 dias" (nome acessível "Filtrar pela data das vendas").
- **Cartões**, os quatro do mesmo recorte, com título da seção "Vendas de dezembro/2026", "Vendas de 02/12 a 31/12/2026" ou "Todas as vendas lançadas":

| Cartão | Valor | Legenda |
|--------|-------|---------|
| Faturamento | R$ | "{n} lançamentos a confirmar", "{n} sem faturamento" ou vazio |
| Consumo esperado | R$ | "Pelas fichas do dia de cada lançamento" |
| Com ficha ou revenda | 92% | "do faturamento" |
| Lançamentos | 6 | "Confirmados" |

- Com período filtrado, apoio embaixo: "Lançamentos que começam antes ou terminam depois entram inteiros."
- `BaseStatCard` `compact`, 2 × 2 até 1279 px.

### 8.5. Lista

- **Tabela** (a partir de 640 px): Lançamento (código; quando foi lançado) · Vendas de (período; "Excel · 169 produtos") · Faturamento (R$; "92% com ficha ou revenda"; selo "A confirmar") · Situação · Responsável · Ações. **Sai a coluna "Insumos"**: quantidade de insumos não ajuda a achar nem a comparar, e a largura vai para o faturamento.
- **Cartão** (abaixo de 640 px): período em destaque; código e situação; Faturamento, Origem, Lançado por, em rótulo e valor; botões "Ver lançamento" e, no confirmado, "Cancelar lançamento".
- Vazio: "Nenhum lançamento ainda." · "Lance as vendas do caixa para começar." · "Lançar vendas". Com filtro: "Nenhum lançamento com esses filtros." · "Limpar filtros".

### 8.6. Outros textos

| Onde | Passa a ser |
|------|-------------|
| Diálogo de frequência | Título "Frequência de lançamento"; "De quanto em quanto tempo você lança as vendas? O sistema avisa quando passar disso. Você pode lançar quando quiser."; botão "Salvar"; aviso "Frequência atualizada." Cartões e selos em tom neutro, com "Avisa depois de {n} dias" |
| Dias sem vendas | "Marque os dias em que o restaurante não vendeu. Eles contam como lançados, com faturamento zero." |
| Notas do rodapé | "Cancelar um lançamento pede só a justificativa: o estoque não muda." e "O consumo esperado é o que as fichas pedem para o que foi vendido. Quem baixa o estoque é a contagem e a leitura das etiquetas." |
| `SHORTFALLS_GONE` | "As divergências não existem mais: as vendas não mudam o estoque." |

`POSTINGS_EMPTY`, sem uso na tela, sai. O enum `rhythm` da API e o tipo `Rhythm` não mudam.

## 9. Ações e erros

Como hoje. Falha dos cartões mostra "—"; falha da lista, "Não foi possível carregar os lançamentos." e "Tentar de novo".

## 10. Larguras e acessibilidade

| Largura | O que conferir |
|---------|----------------|
| 1280 px | Tabela sem rolagem; quatro cartões numa linha |
| 768 px | Filtros em duas linhas; tabela rola dentro do cartão, com o código fixo |
| 390 px | Botões do cabeçalho empilhados; cartões do histórico; nada fora da tela |

Título da seção dos cartões ligado por `aria-labelledby`; mudança do recorte anunciada; ações dos dias com o intervalo no nome ("Lançar vendas de 03/12 a 05/12"); foco volta ao botão que abriu o diálogo ou, se a linha sumiu, ao título do bloco.

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Dias faltantes na página, e não num diálogo | É pendência com prazo: precisa ser vista |
| D2 | "Marcar sem vendas" passa pelo diálogo | Marcar por engano um dia com venda não lançada esconde a falta |
| D3 | Sem intervalo livre no filtro | As cinco opções cobrem a rotina; se fizer falta, a API já aceita |

## 12. Critérios de aceite

- [x] Cartões e lista mudam juntos ao trocar o período, e a seção diz qual é.
- [x] Marcar ou lançar um intervalo tira a linha sem recarregar.
- [x] Endereços salvos com `periodo=mes`, `situacao=estornado` e `aviso=divergencias` continuam abrindo.
- [x] `grep -rniE "ritmo|receita|contagem compara" frontend/src/features/sales --include=*.vue` não acha texto de tela.
- [x] axe sem violações; `test`, `lint` e `vue-tsc` verdes. _axe nas stories, com Playwright._ Suíte completa verde em 2026-12-31, no fim do grupo C: backend 4588, frontend 4167, `vue-tsc`, lint, build e `alembic check`.
- [x] No navegador: V10 a V13 do [roteiro](../ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md), com o backend, em 2026-12-31.

## 13. Casos de teste

Relógio fixo.

| # | Arquivo | Caso |
|---|---------|------|
| 01 | `utils.test.ts` | `salesRange`: cada opção, janeiro, 1 h da manhã do dia 1 |
| 02 | `filters.schema.test.ts` | `mes-passado`; valor antigo; inválido |
| 03 | `service.test.ts` | Parâmetros novos, sem `confirmed_from` |
| 04 | `MissingDays.test.ts` | Um dia, intervalo, 5 intervalos, 40 dias, nenhum |
| 05 | `SalesView.test.ts` | "Lançar" leva `de` e `ate`; "Marcar" abre preenchido; a linha some |
| 06 | `SalesView.test.ts` | Falha de `/missing-days`: resto da página inteiro |
| 07 | `PostingsSummaryCards.test.ts` | Título de cada recorte; a confirmar e sem faturamento, singular e plural; vazio |
| 08 | `PostingsTable.test.ts` | Tabela e cartão; cancelado sem "Cancelar lançamento" |
| 09 | `PostingReminder.test.ts` | Os dois casos e em dia |
| 10 | `RhythmDialog.test.ts` | Textos e tom neutro |
| 11 | `ClosedDaysDialog.test.ts` | Intervalo inicial; mais de 31 dias |

**Testes que mudam:** `SalesView.test.ts` (linhas 80, 166, 183 a 195, "Ritmo"), `RhythmDialog.test.ts` (33) e `utils.test.ts` (`periodStart`).
