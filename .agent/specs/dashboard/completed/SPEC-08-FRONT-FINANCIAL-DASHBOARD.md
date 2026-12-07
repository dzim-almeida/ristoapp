# Dashboard 08 — Frontend: visão financeira (quatro cards do topo, CMV do ciclo e perdas por causa)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07), com as stories com axe e a verificação visual adiadas para a passada final (pedido do usuário) |
| Camada       | Frontend |
| Dependências | Dashboard 02 (`GET /dashboard/financial`), Dashboard 07 (base, `DashboardSection`, `useDashboardSection`), Transactions 22 (destinos de Movimentações pelo ciclo), Stock-Count (relatório do ciclo, rota `contagem-relatorio`) |
| Bloqueia     | Dashboard 09, 11, 12 e 14 (o `CycleSelect` e as cores dos gráficos) |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 35, 62, 79 a 124; [situação de 07/12](../../../docs/dashboard/SITUACAO-2026-12-07.md); frames D1 (`1913:1251`), D2 (`1935:1326`), S1 (`1924:1252`), S2 (`1927:1264`), S3 (`1927:1453`), S5 (`1928:1465`), S7 (`1931:1938`), R1 (`1937:1326`) e R2 (`1937:1868`) do Figma `uQ1EIUdvEy6pG1Uu570cXb` |

> **Revisão 4 (2026-12-07) — fechamento:** a spec sai de `active/` com a base entregue. **Revisão: stories+axe e verificação visual adiadas para a passada final (pedido do usuário).** Ficam como **não verificado**: `DashboardView.stories.ts` com axe e a comparação com os frames D1, S2, S3, S7, R1 e R2. O `BaseIconTile` sem tom danger segue como divergência intencional (âmbar), pendente da passada final.

> **Revisão 3 (2026-12-07) — implementação (sessão de frontend):** feita sem os atalhos (pedido do usuário, "Atalhos adiados"). Entregue: `financial.schema.ts` (contrato completo), `useFinancial`, `FinancialSection`, `FinancialCards`, `CmvCycleCard` (a conta do CMV com o termo de saldos iniciais só acima de zero; o selo de revisão, P2), `CycleSelect` sobre o `BaseDropdownMenu` com a marca de seleção e os selos, `LossesByCause` (seis causas, rótulos e cores, valores com centavos, P1), `NoCycleCard` (S2), `VariationLine` sem cor de tom, tokens `--rs-chart-*` em `style.css`. Divergências: (1) sem links "Ver … ›" e sem "Ver contagens" (atalhos adiados); (2) o valor negativo sai como "-R$ 120,00" (sinal antes do R$), que o `formatMoney` não faz sozinho; (3) P4: o "Estoque no fim" não tem atalho. **Processo:** a Dashboard 07 segue em `active/` com pendências, e esta spec fica fora de `active/`; a coordenadora decide a ativação. **Pendentes:** stories com axe e verificação visual (D1, S2, S3, S7, R1, R2); os quatro cards ficam sem a faixa de avisos (Dashboard 15).

> **Revisão 2 (2026-12-07) — reescrita pelo ciclo fechado (acordo, decisões 79 a 124):** a spec descrevia o período do seletor global: o card "CMV REAL × TEÓRICO" (Teórico, Real e Diferença), o selo "Rateado"/"Estimado", "% das vendas", "vs. {período}" e as perdas por causa como links por causa. Nada disso existe: o CMV é o **do ciclo fechado**, sem teórico, sem estimativa e sem faturamento (decisões 81, 82 e 114); os quatro cards do topo ficam **sempre no último ciclo** e só o card "CMV do período" e o de "Perdas por causa" têm o **filtro de ciclo próprio** (S7; decisões 120 e 121); a conta do CMV é mostrada como **"Como o CMV foi calculado"** (Saldo inicial + Compras − Saldo final = CMV Real, frame D1); a variação não tem cor (Dashboard 02 D2); a revisão de um ciclo aparece como "revisado em {dd/mm}" (decisão 84). Entram o fechamento incompleto (S3) e o estado sem ciclo (S2). O texto anterior está no git: `git show bbf6c693:.agent/specs/dashboard/SPEC-08-FRONT-FINANCIAL-DASHBOARD.md`.

> Os frames são lidos pelo Figma MCP na implementação (skill `design`); os textos abaixo são os do frame, e o que **não tem frame** está marcado "proposta".

> **Atalhos adiados (2026-12-07):** por pedido do usuário, esta spec **não implementa os atalhos** no primeiro passo: nada de links "Ver … ›", células ou barras clicáveis e `DESTINATIONS`. As telas entregam os mesmos números e textos **sem link**, e os destinos (§7.6) entram num passo final do roteiro (Dashboard, "Atalhos"). O contrato dos destinos continua valendo para esse passo, e os critérios e casos de teste de atalho só contam nele.

---

## 1. Objetivo

Montar, com os dados de `GET /dashboard/financial`, os **quatro cards do topo** (CMV do período, Estoque no fim, Compras recebidas, Perdas declaradas, todos do último ciclo fechado, com a variação sobre o ciclo anterior) e a seção **"Visão financeira"**: o card **"CMV do período"** com o filtro de ciclo, a conta "Como o CMV foi calculado" e o atalho do relatório, e o card **"Perdas por causa"** com o filtro de ciclo dele. Cria o `CycleSelect` (filtro por card, que as Dashboard 09 e 12 reaproveitam) e declara as cores dos gráficos (decisão 62).

## 2. Escopo

**Dentro do escopo**
- Os componentes da §7 e a leitura de `financial` (`useFinancial`, `financial.schema.ts`).
- Os estados: pronto, sem ciclo fechado (S2), fechamento incompleto (S3), carregando, erro, ciclo escolhido que sumiu, valor negativo.
- Os atalhos (§7.6), o `CycleSelect` (§7.4) e os tokens de cor dos gráficos (§7.7).

**Fora do escopo**
- Calcular qualquer R$, percentual ou variação: tudo vem pronto de `financial` (Dashboard 02); o frontend só formata.
- A evolução por ciclo (Dashboard 14) e o relatório do ciclo (já existe, Stock-Count).
- O número de contagens parciais do ciclo (P1 da Dashboard 02).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/dashboard/schemas/financial.schema.ts` | criar | Zod do `FinancialOut` (Dashboard 02 §5), com `variationSchema`, `revisionSchema` (reaproveitados pela Dashboard 14) |
| `features/dashboard/types.ts`, `constants.ts` | alterar | Tipos; `DESTINATIONS` (§7.6); `LOSS_CATEGORY_LABELS` (§7.5) |
| `features/dashboard/composables/useFinancial.ts` | criar | `useDashboardSection('financial', financialSchema, query)` com os dois filtros (§6) |
| `features/dashboard/components/CycleSelect.vue` | criar | Filtro de ciclo por card (§7.4) |
| `features/dashboard/components/VariationLine.vue` | criar | Seta, % ou R$ e o rótulo ("vs. ciclo anterior") (§7.1); a Dashboard 14 reaproveita o formatador |
| `features/dashboard/components/MetricCard.vue` | criar | Card do topo (§7.1) |
| `features/dashboard/components/FinancialCards.vue` | criar | Os quatro cards (§7.2) |
| `features/dashboard/components/CmvCycleCard.vue` | criar | §7.3 |
| `features/dashboard/components/LossesByCause.vue` | criar | §7.5 |
| `features/dashboard/components/NoCycleCard.vue` | criar | Estado S2 (§7.8) |
| `features/dashboard/components/FinancialSection.vue` | criar | Junta tudo e os estados (§7.8) |
| `shared/assets/style.css` | alterar | Tokens de cor dos gráficos (§7.7) |
| `features/dashboard/views/DashboardView.vue` | alterar | Usa `FinancialSection` |
| `features/dashboard/utils.ts` | alterar | `formatVariation`, `formatCycleShort`, `formatDayMonth`, `noComparisonLabel` |
| `features/dashboard/fixtures.ts` | alterar | `financial` de teste: pronto, sem ciclo (S2), fechamento incompleto (S3), revisado, negativo |
| `features/dashboard/README.md` | alterar | Arquivos novos |
| Testes da §12 | criar | — |

Conferido no código (2026-12-07):
- `BaseStatCard` (UI-05) é um card de indicador sem seta de variação nem clique: o card do topo é um componente próprio da feature (D1), que reaproveita `BaseIconTile` e `BaseSkeleton`.
- `shared/components` tem `BaseSelect` e `BaseDropdownMenu`; o menu do frame S7 (rótulo de grupo, item com marca de seleção e selos à direita) não cabe no `BaseSelect` e o `CycleSelect` o monta sobre o `BaseDropdownMenu` (§7.4).
- `shared/utils/decimal.ts` tem `formatMoney(string | null)`; os valores chegam como texto e **não** viram `number`.
- Rotas: `contagem-relatorio` e `contagem-visao-geral` (`stock-count/constants.ts`), `estoque` e `movimentacoes`. A feature guarda os nomes como texto, sem importar de outra feature, e um teste confere que existem no router.
- As causas de perda do frame são as seis de `LossCategory` (Inventory 45): `expired`, `spoiled`, `count_discard`, `dropped`, `cancelled_order`, `other`. Os rótulos de `features/movements` (`LOSS_CAUSE_LABELS`) são de **outro** conjunto (Estragou, Queda ou quebra, Contaminação…): a feature tem os rótulos próprios (§7.5).
- Não há biblioteca de gráfico (decisão 51): a barra de perdas é uma `div` com `flex-grow` pelo valor.

## 4. Contrato consumido

`GET /dashboard/financial` (Dashboard 02 §4 e §5): `FinancialOut(state, top, cmv, losses, incomplete_closing)`, com os parâmetros `cmv_cycle` e `losses_cycle` (o `execution_id` de um `CycleRef` do contexto). Erros: `403 FORBIDDEN_ROLE` (Dashboard 07 §7.6) e `404 DASHBOARD_CYCLE_NOT_FOUND` com `field` `cmv_cycle` ou `losses_cycle` (§7.4). Valores em R$ e `change_percent` chegam como texto e **não** viram `number`; o percentual sai como vem, com vírgula (`pt-BR`) e sem o sinal (a seta diz o sentido).

## 5. Textos (do frame; "proposta" onde o frame não traz)

| Onde | Texto |
|------|-------|
| Cards do topo | "CMV do período", "Estoque no fim", "Compras recebidas", "Perdas declaradas" (rótulo pequeno em caixa alta) |
| Variação | "↑ 4,7% · vs. ciclo anterior"; "↓ 2,7% · vs. ciclo anterior"; base anterior zero: "↑ R$ 120,00 · vs. ciclo anterior"; igual: "→ 0,0% · vs. ciclo anterior" |
| Sem variação (`no_comparison`) | `first_cycle`: "Sem comparação · primeiro ciclo"; `not_adjacent`: "Sem comparação · ciclo anterior incompleto" (proposta, P3 da Dashboard 02); `without_value` (só perdas): "Sem comparação · {n} sem valor" em âmbar (frame D1), ou "Sem comparação · perdas antigas sem valor" quando o `n` do ciclo é zero e o do anterior não (proposta) |
| CMV do topo com `incomplete_closing` (S3) | no lugar da variação: "Faltam {n} insumos no fechamento" em âmbar; "Falta 1 insumo no fechamento" |
| Card do CMV | título "CMV do período"; subtítulo "CMV Real do ciclo: o que saiu do estoque."; rótulo "CMV REAL"; "↑ 4,7% · ciclo anterior: R$ 12.800,00" (sem vizinho: "Sem comparação · primeiro ciclo", ou o texto do `not_adjacent`) |
| Conta | "COMO O CMV FOI CALCULADO"; "Saldo inicial" / "no corte de {dd/mm}"; "+ Compras recebidas" / "entradas do ciclo"; "− Saldo final" / "no corte de {dd/mm}"; "= CMV Real" / "soma do ciclo"; com saldos iniciais no ciclo: "+ Saldos iniciais" / "lançados no ciclo" entre as compras e o saldo final (proposta, P2 da Dashboard 02) |
| Atalho do CMV | "Ver relatório do ciclo ›" |
| CMV negativo (sobra) | o valor com sinal ("−R$ 120,00") e, sob ele, "Sobra maior que o consumo do ciclo" (proposta) |
| Selo de revisão | "revisado em {dd/mm}" (âmbar claro), com a razão no tooltip (`revision.reason`, quando houver) |
| Perdas | rótulo "PERDAS POR CAUSA"; total em destaque; "{n} perdas antigas, sem valor, ficam fora do total" (âmbar; "1 perda antiga, sem valor, fica fora do total"); lista: "Vencido", "Estragou", "Descarte da contagem", "Queda ou quebra", "OP cancelada", "Outras causas"; "Ver perdas declaradas ›"; "Cores identificam causas, não gravidade." |
| Perdas sem nada | "Nenhuma perda declarada no ciclo" (padrão A) |
| Filtro | botão do CMV "Ciclo: 23/11 a 29/11"; botão das perdas "23–29/11"; cabeçalho do menu "CICLOS FECHADOS · ÚLTIMOS {n} CICLOS" (P1 da Dashboard 07); selos "Último ciclo" e "revisado em {dd/mm}" |
| Nota da seção | "Escolher outro ciclo muda só este card; os demais cards financeiros ficam no último ciclo." |
| Sem ciclo (S2) | ícone de gráfico; "Ainda não há ciclo fechado"; "CMV, estoque no fim, compras e perdas aparecem depois da segunda contagem completa validada. O estoque de hoje já está abaixo."; botão "Ver contagens" |
| Ciclo escolhido sumiu | "O ciclo escolhido não existe mais. Mostrando o último." (proposta, §7.4) |

O rótulo de um ciclo é "{dd/mm} a {dd/mm}" e **começa no dia seguinte ao corte anterior** (frame D1: "23/11 a 29/11" com "Saldo inicial · no corte de 22/11"): `formatCycleRange` e `formatCycleShort` somam um dia ao `start_day` (§7.9); o "corte de" mostra o `start_day` e o `end_day` sem soma.

## 6. Dados

`useFinancial(cmvCycle, losesCycle)` chama `useDashboardSection('financial', financialSchema, query, { keepPrevious: true })`, com `query = { cmv_cycle, losses_cycle }` (cada um `undefined` até a pessoa escolher). Os quatro cards do topo, o card do CMV e o de perdas vêm **da mesma resposta**, e trocar o ciclo de um card pede a resposta inteira de novo. Para o card trocado nunca mostrar o número do ciclo anterior **e** os outros não piscarem, a consulta usa `keepPrevious` (a Dashboard 07 §6 permite) e cada card decide sozinho:

- o **pedido** do card é a escolha dele ou, sem escolha, o `execution_id` do último ciclo (`top.cycle`);
- o card mostra o **esqueleto** enquanto o ciclo da resposta (`cmv.cycle.execution_id`, `losses.cycle.execution_id`) for diferente do pedido, e o conteúdo quando for igual (D3);
- os quatro cards do topo e o outro card seguem como estão.

Sem escolha, o primeiro carregamento é o do último ciclo e não passa por essa regra.

## 7. Componentes

### 7.1. `VariationLine` e `MetricCard`

`VariationLine` recebe `variation`, `noComparison`, o rótulo ("vs. ciclo anterior" ou "ciclo anterior: R$ …") e, nas perdas, `withoutValueCount`. Mostra seta (`ArrowUp`, `ArrowDown`, `ArrowRight` para `flat`), o valor (`change_percent` sem sinal e com vírgula, ou `formatMoney(abs(difference))` quando a base foi zero) e o rótulo. **Sem cor de tom**: texto neutro como no frame (D2 da Dashboard 02); o âmbar é só dos textos "Sem comparação · n sem valor" e "Faltam n insumos". Texto para leitor de tela: "subiu 4,7% em relação ao ciclo anterior" / "caiu …" / "ficou igual …".

`MetricCard`: rótulo, valor (`formatMoney`), ícone de métrica (`BaseIconTile`), a linha de apoio (slot) e, quando tem destino, é um `<a>` com `aria-label` (o "Estoque no fim" não tem). Estados: carregando (`BaseSkeleton`) e pronto.

### 7.2. `FinancialCards` (os quatro cards do topo)

Os quatro vêm de `top` e falam do último ciclo, sem filtro. Ícones lucide: `TrendingUp` (CMV, azulejo vermelho claro), `Boxes` (Estoque, verde claro), `Wallet` (Compras, azul acinzentado), `TriangleAlert` (Perdas, âmbar claro) (do frame D1; nomes exatos lidos na implementação). O **valor do CMV** usa o vermelho dos gráficos (`--rs-chart-real`, frame D1); os outros, a cor do texto. A linha de apoio:

| Card | Linha |
|------|-------|
| CMV do período | `top.cmv`: variação ou motivo; com `incomplete_closing`, "Faltam {n} insumos no fechamento" (S3) |
| Estoque no fim | `top.stock_end`: variação ou motivo |
| Compras recebidas | `top.purchases`: variação ou motivo |
| Perdas declaradas | `top.losses`: variação ou motivo (`without_value`, com `without_value_count`) |

Os valores do CMV negativos seguem a §5. Grade: 4 colunas (desktop), 2 × 2 (tablet, frame R1) e coluna única (celular, frame R2).

### 7.3. `CmvCycleCard`

Recebe `cmv` (`CmvBlock`). Do alto para baixo: título, subtítulo e o `CycleSelect` no canto direito; o traço vermelho curto e o rótulo "CMV REAL"; o valor grande em `--rs-chart-real`; a `VariationLine` com "ciclo anterior: {previous_value}"; o selo de revisão quando `revision` existe (ao lado do rótulo "CMV REAL"; proposta, o frame D1 não o desenha neste card, só no menu e na evolução, P2); o bloco **"Como o CMV foi calculado"** e o link "Ver relatório do ciclo ›".

O bloco de conta tem quatro termos na linha (desktop e tablet) e em **lista** no celular (frame R2: "Saldo inicial · corte de 22/11 … R$ 48.500,00", "+ Compras recebidas", "− Saldo final · corte de 29/11", "= CMV Real", este com fundo vermelho claro). O quarto termo é o `value`, com o rótulo "soma do ciclo" e o mesmo fundo vermelho claro. Se `calculation.initial_balances_value` for maior que zero, entra o termo "+ Saldos iniciais" entre as compras e o saldo final (a conta fecha: `opening + purchases + initial_balances − closing = value`).

### 7.4. `CycleSelect` (S7)

`CycleSelect` recebe a lista de ciclos (`context.cycles`, da Dashboard 07), o ciclo mostrado, `compact` (rótulo curto "23–29/11" para o card de perdas) e emite `select(executionId)`. O botão mostra "Ciclo: {rótulo}" (ou só o rótulo curto no `compact`). O menu (`BaseDropdownMenu`) tem o cabeçalho "CICLOS FECHADOS · ÚLTIMOS {n} CICLOS", um item por ciclo na ordem do contexto (do mais novo ao mais antigo), com a marca de seleção, o rótulo "{dd/mm} a {dd/mm}", e à direita os selos **"Último ciclo"** (o primeiro) e **"revisado em {dd/mm}"** (`cycles[i].revised_at`, dia no fuso do navegador). Teclado completo (setas, Enter, Esc) e `aria-haspopup="listbox"`.

Escolher o último ciclo **limpa** a escolha do card (volta a `undefined`). A escolha é estado local de `FinancialSection` (D4): cada card tem a sua e ela some ao recarregar a página.

**Ciclo escolhido que sumiu:** o `404 DASHBOARD_CYCLE_NOT_FOUND` de um dos dois parâmetros limpa a escolha daquele card (`field`), refaz a consulta e mostra, no lugar da nota da seção, "O ciclo escolhido não existe mais. Mostrando o último." até a próxima escolha. Qualquer outro erro da consulta é o erro de seção da Dashboard 07.

### 7.5. `LossesByCause`

Recebe `losses` (`LossesBlock`). Rótulo "PERDAS POR CAUSA", o total em destaque e o `CycleSelect compact` ao lado; o aviso âmbar das perdas sem valor quando `without_value_count > 0`; a **barra única dividida** entre as categorias (`flex-grow` pelo `value` como texto, sem `Number`; categoria de valor zero não entra na barra); a lista (cor, rótulo e valor) na ordem da resposta (maior valor primeiro); o link "Ver perdas declaradas ›" e a nota "Cores identificam causas, não gravidade.". As categorias são só as que a resposta traz. As causas **não são links** (a Transactions 22 não tem atalho por categoria, D7 dela).

| `category` | Rótulo | Cor (token) |
|------------|--------|-------------|
| `expired` | Vencido | `--rs-chart-real` (vermelho) |
| `spoiled` | Estragou | `--rs-chart-mustard` |
| `count_discard` | Descarte da contagem | `--rs-chart-green` |
| `dropped` | Queda ou quebra | `--rs-chart-blue` |
| `cancelled_order` | OP cancelada | `--rs-chart-slate` |
| `other` | Outras causas | `--rs-chart-grey` |

Categoria desconhecida (um valor novo do backend): rótulo "Outras causas" e a cor cinza, sem erro de tela.

### 7.6. Atalhos

`DESTINATIONS` em `constants.ts`, com os **nomes de rota** como texto:

| Card | Destino | Query |
|------|---------|-------|
| CMV do período (topo) | `contagem-relatorio` (`executionId = top.cycle.execution_id`) | — |
| Estoque no fim | — (sem destino: o valor é o do fim do ciclo, e `estoque` mostra o de hoje; P4) | — |
| Compras recebidas | `movimentacoes` | `tipo=entrada&periodo=painel&de={top.cycle.from_at}&ate={top.cycle.to_at}` (Transactions 22) |
| Perdas declaradas (topo) | `movimentacoes` | `tipo=descarte&periodo=painel&de={top.cycle.from_at}&ate={top.cycle.to_at}` |
| "Ver relatório do ciclo ›" | `contagem-relatorio` (`executionId = cmv.cycle.execution_id`) | — |
| "Ver perdas declaradas ›" | `movimentacoes` | a mesma query de descarte, com `from_at` e `to_at` do **ciclo do card de perdas** |
| "Ver contagens" (S2) | `contagem-visao-geral` | — |

`from_at` e `to_at` vão para a URL **como vieram** (texto, com os microssegundos), sem passar por `Date`.

### 7.7. Cores dos gráficos (decisão 62)

Em `shared/assets/style.css`, com o mapeamento em `@theme inline`:

```css
--rs-chart-real: var(--rs-primary-hover); /* #b91c1c: the CMV and the first series of the charts */
--rs-chart-green: #4b806c;
--rs-chart-mustard: #b78642;
--rs-chart-blue: #6e91be;
--rs-chart-slate: #475569;   /* "OP cancelada" of frame D1: reread with the design skill */
--rs-chart-grey: #929da8;
```

Substitui o `--rs-chart-theoretical` da versão anterior (não há mais Teórico): `--rs-chart-green` o assume. Vencido, "Proteínas" (Dashboard 09), "Rendimento baixo" (Dashboard 11) e as barras do CMV (Dashboard 14) usam `--rs-chart-real`. `--rs-primary`, links, botões e alertas não mudam.

### 7.8. `FinancialSection` e os estados

`FinancialSection` guarda as duas escolhas, chama `useFinancial` e usa o `DashboardSection` da Dashboard 07 (`label` "VISÃO FINANCEIRA", `note` "Último ciclo · {dd/mm} a {dd/mm/aaaa}", do `top.cycle`). Ela entrega **duas peças** à página: `FinancialCards` (logo abaixo da faixa) e a seção "Visão financeira" (CMV do ciclo, ao lado de perdas por causa, com a nota de rodapé "Escolher outro ciclo muda só este card…" quando algum dos dois cards mostra um ciclo que não é o último).

| Estado | Como aparece |
|--------|--------------|
| Pronto | Frame D1 |
| `state == no_cycle` | Só o `NoCycleCard` (S2), no lugar dos quatro cards e da seção (sem rótulo "Visão financeira") |
| `incomplete_closing` (S3) | O CMV do topo troca a variação por "Faltam {n} insumos no fechamento"; o resto igual |
| Carregando | Esqueleto dos quatro cards e da seção (frame S4) |
| Erro | O `SectionError` da Dashboard 07 sob "VISÃO FINANCEIRA"; os quatro cards somem (Dashboard 07 D4) |
| Trocando o ciclo de um card | Esqueleto só daquele card (§6) |

Quando `state == no_cycle` **com** `incomplete_closing` (um fechamento incompleto e nenhum ciclo), o `NoCycleCard` mostra o mesmo texto; o aviso do fechamento fica para a faixa e para as pendências (Dashboard 12).

### 7.9. Datas

`formatCycleRange(start_day, end_day)` e `formatCycleShort(start_day, end_day)` mostram o dia **depois** do `start_day` (soma de um dia numa data `YYYY-MM-DD` por `Date.UTC`, sem fuso; vira o mês e o ano certo) e o `end_day`. `formatDayMonth` corta o texto `YYYY-MM-DD`. O dia de `revised_at` (um instante) é o do fuso do navegador (D6 da Dashboard 07). Nenhuma outra conta de calendário.

## 8. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `MetricCard` próprio, sem estender `BaseStatCard` | O stat card não tem variação, seta nem clique; estendê-lo mudaria um componente de várias telas por uma só |
| D2 | Sem tom (cor) na variação | O frame D1 mostra todas em cinza e o CMV não tem % para julgar (Dashboard 02 D2); o vermelho do valor do CMV é a cor da série, não um julgamento |
| D3 | `keepPrevious` na consulta e esqueleto por card pelo ciclo pedido × ciclo da resposta | A resposta é uma só; sem isso, trocar o ciclo de um card piscaria os outros cinco, e sem a comparação o card mostraria o número do ciclo anterior sob o título novo |
| D4 | A escolha de ciclo é estado local do card, fora da URL | O painel não tem filtro global nem estado na URL (Dashboard 07 D3); recarregar volta ao último ciclo |
| D5 | O valor do CMV usa o vermelho dos gráficos | É o frame D1; o vermelho de `--rs-primary` (botões e links) não muda |
| D6 | As categorias de perda têm rótulos e cores próprios da feature | São as seis do inventário (Inventory 45), diferentes das causas do formulário de perda de Movimentações; a regra 3 da arquitetura proíbe importar de outra feature |
| D7 | Causas de perda sem atalho | A Transactions 22 só abre Movimentações no ciclo, sem categoria |
| D8 | O rótulo do ciclo começa no dia seguinte ao corte anterior | É o frame D1 ("23/11 a 29/11" com "corte de 22/11") e a legenda da evolução ("dia seguinte ao corte anterior até o corte") |
| D9 | O `no_cycle` troca os quatro cards e a seção por um cartão só | É o frame S2 |

## 9. Ajustes em outras specs

- **Dashboard 07:** a consulta aceita `keepPrevious` (§6) e a regra de "sem `placeholderData`" vale **por card**; os rótulos de ciclo somam um dia ao `start_day`; o texto da pílula com zero ciclos (S2).
- **Dashboard 12:** reaproveita o `CycleSelect` e a regra de esqueleto por card (§6).
- **Dashboard 14:** reaproveita `variationSchema`, `revisionSchema`, `formatVariation` e as cores.
- **Dashboard 15:** a faixa do frame S3 traz um sexto aviso, "Fechamento incompleto ›".

## 10. Critérios de aceite

- [ ] Os quatro cards mostram o valor do último ciclo e a variação sobre o ciclo anterior (seta, % e "vs. ciclo anterior"), sem cor de tom; o valor do CMV sai em vermelho.
- [ ] `no_comparison` mostra o motivo certo; perdas com `without_value` mostram "Sem comparação · n sem valor" em âmbar.
- [ ] Com fechamento incompleto, o CMV do topo mostra "Faltam n insumos no fechamento" no lugar da variação (S3).
- [ ] O card do CMV mostra a conta "Saldo inicial + Compras − Saldo final = CMV Real", que **fecha** com os valores devolvidos, o "ciclo anterior: R$ …" e o selo de revisão; o termo "Saldos iniciais" só aparece quando maior que zero.
- [ ] O `CycleSelect` lista até 8 ciclos, com "Último ciclo" e "revisado em"; escolher outro ciclo muda **só** o card dele, sem piscar os outros e sem nunca mostrar o número do ciclo anterior.
- [ ] As perdas por causa mostram a barra dividida na proporção dos valores, as seis categorias com os rótulos e cores do frame, o aviso das sem valor e "Cores identificam causas, não gravidade."
- [ ] Cada atalho abre o destino certo com `from_at` e `to_at` exatos do ciclo.
- [ ] Sem ciclo fechado, só o cartão do frame S2; erro mostra o `SectionError` e esconde os quatro cards.
- [ ] Nenhum valor em R$ vira `number`; `from_at` e `to_at` não passam por `Date`.
- [ ] Tablet em 2 × 2 com CMV e perdas em largura total (R1); celular com a conta em lista (R2).
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes; a tela confere com os frames no navegador (skill `verify`) em D1, S2, S3, S7 e R1/R2.

## 11. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `financial.schema.test.ts` | Aceita o `FinancialOut` pronto, o `no_cycle` e o com `incomplete_closing`; recusa `direction` e `no_comparison` desconhecidos |
| 2 | `utils.test.ts` | `formatVariation`: sobe com %, desce com %, base zero com R$, `flat`; sem sinal e com vírgula |
| 3 | `utils.test.ts` | `formatCycleRange` e `formatCycleShort`: `2026-11-22`/`2026-11-29` → "23/11 a 29/11/2026" e "23–29/11"; virada de mês, de ano e de fevereiro |
| 4 | `utils.test.ts` | `noComparisonLabel`: os três motivos, com e sem `without_value_count` |
| 5 | `VariationLine.test.ts` | Seta e texto pelo sentido, sem classe de cor de tom, texto para leitor de tela; "ciclo anterior: R$ …" |
| 6 | `VariationLine.test.ts` | `no_comparison`: "Sem comparação · primeiro ciclo", `not_adjacent` e `without_value` em âmbar |
| 7 | `MetricCard.test.ts` | Valor, carregando e clicável com `aria-label` |
| 8 | `FinancialCards.test.ts` | Os quatro cards com os valores de `top`; CMV em vermelho; os outros três na cor do texto |
| 9 | `FinancialCards.test.ts` | `incomplete_closing`: "Faltam 12 insumos no fechamento" no CMV, e "Falta 1 insumo" no singular |
| 10 | `FinancialCards.test.ts` | Perdas com `without_value`: "Sem comparação · 2 sem valor"; com `n = 0`, o texto das perdas antigas do ciclo anterior |
| 11 | `CmvCycleCard.test.ts` | Valor, "ciclo anterior: R$ 12.800,00", os quatro termos da conta, "no corte de 22/11" e "no corte de 29/11" |
| 12 | `CmvCycleCard.test.ts` | A soma dos termos exibidos fecha com o `value` (fixture com saldos iniciais: o termo extra aparece e a conta fecha); sem saldos iniciais, sem o termo |
| 13 | `CmvCycleCard.test.ts` | Selo "revisado em 10/11" com a razão no tooltip; sem revisão, sem selo |
| 14 | `CmvCycleCard.test.ts` | CMV negativo: sinal e "Sobra maior que o consumo do ciclo"; sem ciclo anterior: "Sem comparação · primeiro ciclo" |
| 15 | `CycleSelect.test.ts` | Lista na ordem do contexto, "Último ciclo" só no primeiro, "revisado em" onde `revised_at`; marca de seleção; teclado (setas, Enter, Esc) |
| 16 | `CycleSelect.test.ts` | Escolher o último ciclo emite a escolha vazia; `compact` mostra "23–29/11" |
| 17 | `LossesByCause.test.ts` | Ordem da resposta, barra dividida na proporção (`flex-grow` com o texto do valor), categoria de valor zero fora da barra, as seis cores e rótulos |
| 18 | `LossesByCause.test.ts` | Aviso das sem valor (plural e singular); categoria desconhecida cai em "Outras causas"; vazio no padrão A |
| 19 | `FinancialSection.test.ts` | Carregando, erro (cards somem), `no_cycle` (só o S2 com "Ver contagens"), pronto |
| 20 | `FinancialSection.test.ts` | Trocar o ciclo do CMV: o card dele em esqueleto enquanto a resposta traz o ciclo antigo, os outros cards intactos; depois mostra o novo; a consulta leva `cmv_cycle` |
| 21 | `FinancialSection.test.ts` | Trocar o ciclo das perdas muda só o card de perdas; `losses_cycle` na consulta; escolher o último ciclo limpa o parâmetro |
| 22 | `FinancialSection.test.ts` | `404 DASHBOARD_CYCLE_NOT_FOUND` com `field = cmv_cycle` limpa a escolha, refaz a consulta e mostra "O ciclo escolhido não existe mais. Mostrando o último." |
| 23 | `FinancialSection.test.ts` | A nota "Escolher outro ciclo muda só este card…" só aparece com um card fora do último ciclo |
| 24 | `constants.test.ts` | `DESTINATIONS`: cada nome de rota existe no router; os links levam `from_at` e `to_at` exatos (com microssegundos), `tipo=entrada` ou `tipo=descarte` e `periodo=painel` |
| 25 | `FinancialSection.stories.ts` | D1, S2, S3, S7 (menu aberto), erro, tablet e celular |

## 12. Perguntas

| # | Pergunta | Recomendação |
|---|----------|--------------|
| P1 | O frame D1 mostra as causas de perda **sem centavos** ("R$ 200", "R$ 140") e o total com ("R$ 640,00"). Seguir o frame ou mostrar sempre com centavos? | **Sempre com centavos** (`formatMoney`): o frame parece simplificação, e mostrar dois formatos na mesma lista confunde a soma |
| P2 | O selo "revisado em" não está desenhado dentro do card do CMV, só no menu (S7) e na evolução. Mostrá-lo também no card? | **Sim**, ao lado de "CMV REAL" (§7.3): quem olha um ciclo revisado precisa saber que o número mudou |
| P3 | A "Sobra maior que o consumo do ciclo" (CMV negativo) e o termo "Saldos iniciais" não têm frame | Manter como proposta e pedir um frame curto de confirmação (o negativo é raro; o saldo inicial, quase nunca) |
| P4 | O card "Estoque no fim" abriria `estoque` (estoque de **hoje**), mas o valor é o do **fim do ciclo**: o atalho enganaria. Decidido aqui: **sem atalho** (sem `<a>`); o estoque de hoje tem a seção dele logo abaixo | Confirmar |

> **Perguntas decididas em 2026-12-07:** o usuário aceitou as recomendações da tabela acima; elas valem como decisões 125 a 136 do acordo (§O).
