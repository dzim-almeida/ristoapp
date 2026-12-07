# Dashboard 09 — Frontend: valor e saúde do estoque (rosca, abaixo do mínimo e riscos de vencimento)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07), com as stories com axe e a verificação visual adiadas para a passada final (pedido do usuário) |
| Camada       | Frontend |
| Dependências | Dashboard 03 (`GET /dashboard/stock`), Dashboard 07 (base) e 08 (tokens de cor dos gráficos); Inventory 47 (filtros novos de Estoque: `nivel`, `custo=sem`) e Production 25 (filtro "2 a 3 dias" de Lotes e o destino de "Vencidos e a vencer", P1) |
| Bloqueia     | Dashboard 15 (`useStock` e `DESTINATIONS.stock`) |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 10 a 12, 44, 45, 49, 50, 62, 74, 77, 95, 107 e 111; frames D1 (`1913:1251`), S1 (`1924:1252`), S2 (`1927:1264`), S5 (`1928:1465`), R1 (`1937:1326`) e R2 (`1937:1868`) do Figma `uQ1EIUdvEy6pG1Uu570cXb` |

> **Revisão 4 (2026-12-07) — fechamento (sessão de frontend):** feita sem os atalhos ("Atalhos adiados"): sem "Ver … ›", sem "Consultar estoque por categoria ›", sem "Vencidos e a vencer ›" (o D3 fica para o passo de atalhos). Entregue: `schemas/stock.schema.ts`, `useStock` (sem filtro, reutilizado pela faixa da Dashboard 15), `StockSection` (um erro substitui os três cards, D4), `StockValueCard` com `DonutChart` em SVG próprio (até cinco linhas; o resto em "Outras categorias" somado com `addDecimal`, duas casas no valor e uma na participação), `BelowMinimumCard` e `ExpiryRisksCard` (o selo "a vencer" é a soma das duas últimas faixas). **Pendentes:** `StockSection.stories.ts` com axe e a verificação visual (D1, S1, S2, R1, R2), na passada final. **Não verificado** até lá.

> **Revisão 3 (2026-12-07) — painel sem período e frames finais (acordo, decisões 102 a 124; situação de 07/12):** a seção "Estoque" vira **"VALOR E SAÚDE DO ESTOQUE"** (frame D1) e é **a posição de hoje**, sem relação com o ciclo (a nota da seção diz "Posição de {data}, {hora} · última contagem completa em {dd/mm}"). Mudanças: (1) o **aviso de semi-preparado sem lote sai** (decisão 107; P1 da Dashboard 03: o frame D1 não o desenha); (2) o atalho único **"Vencidos e a vencer ›"** substitui os três links de vencimento do texto antigo (o frame traz um só; o destino depende da P1 da Production 25); (3) a rosca tem **5 cores**, não 6 (o frame mostra Proteínas, Laticínios, Mercearia, Bebidas e Outros); (4) `Zerados` abre `nivel=below_minimum_out_of_stock` (decisão 77, mantida); (5) as cores vêm dos tokens da Dashboard 08 §7.7 (`--rs-chart-theoretical` virou `--rs-chart-green`); (6) o selo "Hoje" (decisão 74) e a data da posição vêm do contexto da seção. O texto anterior está no git: `git show 9123e9d2:.agent/specs/dashboard/SPEC-09-FRONT-STOCK-DASHBOARD.md`.

> **Atalhos adiados (2026-12-07):** por pedido do usuário, esta spec **não implementa os atalhos** no primeiro passo: nada de links "Ver … ›", células ou barras clicáveis e `DESTINATIONS`. As telas entregam os mesmos números e textos **sem link**, e os destinos (§6) entram num passo final do roteiro (Dashboard, "Atalhos"). O contrato dos destinos continua valendo para esse passo, e os critérios e casos de teste de atalho só contam nele.

---

## 1. Objetivo

Montar a seção **"Valor e saúde do estoque"**, com a **posição de agora** em três cards (frame D1): a **rosca do valor registrado por categoria** ("Valor em estoque"), **"Estoque abaixo do mínimo"** (zerados e com saldo) e **"Riscos de vencimento"** (Vencidos, Em 24 horas e 2 a 3 dias). Cada número abre a tela de destino já filtrada pela mesma população (decisão 11). A seção não segue ciclo algum e não tem filtro.

## 2. Escopo

**Dentro do escopo**
- Os três cards e o estado de cada um, a partir de `stock` (Dashboard 03 §5).
- Rosca SVG própria (decisão 51), legenda com valor e percentual.
- Os links e os parâmetros de URL dos destinos (§6).

**Fora do escopo**
- Calcular valor, percentual ou faixa: vem pronto do backend.
- As telas de Estoque e de Lotes e os filtros novos delas (Inventory 47 e Production 25).
- O aviso de semi-preparado sem lote (decisão 107).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/dashboard/schemas/stock.schema.ts` | criar | Zod do `StockOut` (Dashboard 03 §5) |
| `features/dashboard/composables/useStock.ts` | criar | `useDashboardSection('stock', stockSchema)`, sem filtro; a Dashboard 15 usa o mesmo |
| `features/dashboard/components/StockValueCard.vue` | criar | Rosca, legenda e cobertura (§5.1) |
| `features/dashboard/components/DonutChart.vue` | criar | SVG da rosca |
| `features/dashboard/components/BelowMinimumCard.vue` | criar | §5.2 |
| `features/dashboard/components/ExpiryRisksCard.vue` | criar | §5.3 |
| `features/dashboard/components/StockSection.vue` | criar | Junta os três, a nota e os estados (§5.4) |
| `features/dashboard/constants.ts`, `utils.ts` | alterar | `DESTINATIONS.stock`, `DONUT_COLORS`, `groupSlices`, `formatPositionNote` |
| `features/dashboard/views/DashboardView.vue`, `fixtures.ts`, `README.md` | alterar | Usa `StockSection`; fixtures; arquivos novos |
| Testes da §10 | criar | — |

Conferido no código (2026-12-07):
- O Estoque filtra por `?nivel=` com os valores da API, `?categoria=<id>`, `?status=active|inactive|all` (padrão **todos** na URL, enquanto a API padrão é ativos), `?tipo=` e, com a Inventory 47, `?custo=sem` e `nivel=below_minimum_out_of_stock|below_minimum_with_balance|below_minimum`. Lotes está em `producao-lotes` e filtra por `?situacao=valido|vence-em-breve|vencido|esgotado` e, com a Production 25, `2-a-3-dias`.
- Os contadores de nível e de vencimento contam **só insumos ativos** (Dashboard 03); por isso os links de "abaixo do mínimo" levam `status=active`. A rosca e "sem custo" incluem inativos com saldo; esses links **não** levam `status` (todos).
- `shared/utils/decimal.ts` tem `formatMoney` e `addDecimal`; o valor da rosca e as somas do grupo "Outras categorias" usam texto, sem `number`.

## 4. Contrato consumido

`GET /dashboard/stock` (Dashboard 03 §5): `StockOut(generated_at, value, below_minimum, expiry)`, sem parâmetro. Erros: os da Dashboard 07.

## 5. Componentes e textos

### 5.1. Valor em estoque (rosca)

- Título "Valor em estoque" com o `TimeBasisChip` "Hoje" ao lado; subtítulo "Distribuição por categoria · custo médio atual".
- **Rosca à esquerda**, com "Valor total" e `value.total_value` no centro; **legenda à direita**, uma linha por categoria: bolinha da cor, nome em negrito, valor e `share_percent` ("35%", sem o ",0" final). Cores na ordem: `--rs-chart-real`, `--rs-chart-green`, `--rs-chart-mustard`, `--rs-chart-blue`, `--rs-chart-grey` (frame D1: Proteínas, Laticínios, Mercearia, Bebidas, Outros).
- **Até 5 linhas.** Com mais de 5 categorias, as 4 de maior valor aparecem e as demais viram **"Outras categorias"** (cinza, valor somado com `addDecimal`, percentual somado, sem clique) (proposta, sem frame, D2).
- Cobertura: `items_without_cost > 0` mostra em âmbar "{n} com saldo sem custo, fora do valor" e leva a `estoque` com `?custo=sem` (decisão 10).
- Link do rodapé: **"Consultar estoque por categoria ›"** → `estoque` sem parâmetro. Cada categoria abre o Estoque com `?categoria={category_id}`.
- Vazio (`categories` vazio): padrão A, "Nenhum insumo com saldo".
- Acessível: `role="img"` com resumo ("Valor total R$ x em n categorias") e a legenda como lista; as fatias não dependem só de cor.

### 5.2. Estoque abaixo do mínimo

- Título "Estoque abaixo do mínimo", `TimeBasisChip` "Hoje" e o selo "{total} insumos" (neutro).
- Duas partes que somam o total: **"{n} Zerados"** (vermelho claro) e **"{n} Com saldo, abaixo do mínimo"** (âmbar claro). Bloco com zero fica **neutro** (decisão 50).
- Cada bloco é um link: Zerados → `estoque` com `?nivel=below_minimum_out_of_stock&status=active`; com saldo → `?nivel=below_minimum_with_balance&status=active`; o selo e "Ver insumos ›" → `?nivel=below_minimum&status=active`.
- Tudo zero: "Nenhum insumo abaixo do mínimo" (padrão A, neutro).

### 5.3. Riscos de vencimento

- Título "Riscos de vencimento", `TimeBasisChip` "Hoje" e o selo "{expiring_total} lotes a vencer" ("1 lote a vencer"; neutro).
- Três blocos sem sobreposição, com o número de lotes: **Vencidos** (vermelho claro), **Em 24 horas** (âmbar claro) e **2 a 3 dias** (neutro). Um âmbar por card (decisão 50). Zero fica neutro.
- Cada bloco é um link para `producao-lotes`: Vencidos `?situacao=vencido`; Em 24 horas `?situacao=vence-em-breve`; 2 a 3 dias `?situacao=2-a-3-dias` (Production 25).
- Link do rodapé: **"Vencidos e a vencer ›"** → `producao-lotes` com `?situacao=vencidos-e-a-vencer` (a lista com a mesma população do selo; **depende da resposta da P1 da Production 25**; até lá o link fica escondido, D3).
- Tudo zero: "Nenhum lote em risco" (padrão A).

### 5.4. `StockSection`

`DashboardSection` (`label` "VALOR E SAÚDE DO ESTOQUE", `note` "Posição de {dd/mm/aaaa}, {HH:mm} · última contagem completa em {dd/mm}", de `value.as_of` e `value.last_complete_count.day`; sem contagem completa, só "Posição de …"). Desktop: a rosca à esquerda e, ao lado, os dois cards de alerta empilhados (frame D1). Tablet e celular: coluna única na ordem rosca, abaixo do mínimo, vencimento (R1 e R2). Os três são um só `StockOut`: um erro da rota mostra o `SectionError` da Dashboard 07 no lugar dos três (D4). Sem ciclo fechado (S2), a seção aparece igual.

## 6. Destinos

`DESTINATIONS.stock` guarda os nomes de rota e os parâmetros em texto: `estoque` e `producao-lotes`. Um teste confere que os nomes existem no router e que os valores de `nivel` e `situacao` estão entre os que as telas de destino aceitam.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Os links de nível levam `status=active`; o de "sem custo" e o da rosca, não | O contador de nível só conta insumos ativos (Dashboard 03), mas a lista do Estoque abre com "todos"; sem o `status` o número e o total da lista divergiriam (decisão 11) |
| D2 | A rosca mostra 5 linhas e agrupa o resto em "Outras categorias" | O frame tem 5 cores; uma rosca com 15 fatias não se lê |
| D3 | "Vencidos e a vencer ›" fica escondido até a Production 25 P1 fechar | O destino exato (situação nova de Lotes) ainda não existe; não vale apontar para uma lista de outra população |
| D4 | Um erro de rota derruba os três cards | São uma rota só (decisão 37: "falha sozinha" é por seção, não por card) |
| D5 | Sem aviso de semi-preparado sem lote | Decisão 107 e frame D1 |
| D6 | A posição vem da própria resposta, não do cabeçalho | O `as_of` do estoque é o instante da leitura dele; o cabeçalho mostra a do contexto |

## 8. Ajustes em outras specs

- **Production 25 (P1):** o destino de "Vencidos e a vencer" fecha lá.
- **Dashboard 15:** usa `useStock` e `DESTINATIONS.stock` desta spec.

## 9. Critérios de aceite

- [ ] A rosca mostra o valor por categoria, o total no centro e a cobertura de custo; cada categoria abre o Estoque dela.
- [ ] "Zerados" e "Com saldo" somam o total do selo, e cada número abre exatamente a mesma população (conferido no navegador).
- [ ] As três faixas de vencimento não se sobrepõem, "a vencer" é a soma das duas últimas e cada uma abre Lotes na mesma população.
- [ ] Contagem zero fica neutra; um só âmbar por card; os três levam o selo "Hoje".
- [ ] A nota da seção mostra a posição e a última contagem completa; a seção não depende de ciclo.
- [ ] Tablet e celular em coluna única (R1 e R2).
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes; a tela confere com D1 no navegador (skill `verify`).

## 10. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `stock.schema.test.ts` | Aceita o `StockOut`, com e sem `last_complete_count`; recusa `share_percent` não numérico |
| 2 | `DonutChart.test.ts` | Uma fatia por categoria; ângulos proporcionais; sem categorias: nada |
| 3 | `DonutChart.test.ts` | `role="img"` com resumo; a legenda é uma lista |
| 4 | `StockValueCard.test.ts` | Total no centro, legenda com valor e % ("35%"), cores na ordem |
| 5 | `StockValueCard.test.ts` | Mais de 5 categorias: as 4 maiores e "Outras categorias" com a soma (`addDecimal`), sem link |
| 6 | `StockValueCard.test.ts` | Cobertura "n com saldo sem custo, fora do valor" e link `?custo=sem`; sem custo faltando, nada |
| 7 | `StockValueCard.test.ts` | Categoria leva a `estoque` com `categoria={id}`; rodapé "Consultar estoque por categoria ›" |
| 8 | `StockValueCard.test.ts` | Vazio no padrão A |
| 9 | `BelowMinimumCard.test.ts` | Selo, Zerados e Com saldo; os links levam o `nivel` e o `status=active` certos (`below_minimum_out_of_stock`) |
| 10 | `BelowMinimumCard.test.ts` | Zero fica neutro; tudo zero: "Nenhum insumo abaixo do mínimo" |
| 11 | `ExpiryRisksCard.test.ts` | Três faixas, selo "a vencer" = soma; links para Lotes com `situacao` |
| 12 | `ExpiryRisksCard.test.ts` | "Vencidos e a vencer ›" escondido enquanto a flag do destino estiver desligada (D3); tudo zero: "Nenhum lote em risco" |
| 13 | `StockSection.test.ts` | Carregando, erro com "Tentar novamente" (no lugar dos três) e conteúdo |
| 14 | `StockSection.test.ts` | Nota "Posição de 07/12/2026, 09:40 · última contagem completa em 29/11"; sem contagem completa, só a posição |
| 15 | `StockSection.test.ts` | Os três cards com o selo "Hoje" |
| 16 | `constants.test.ts` | `DESTINATIONS.stock`: nomes de rota existem; `nivel` e `situacao` são aceitos pelas telas |
| 17 | `StockSection.stories.ts` | D1, vazio, tudo zerado, tablet e celular |

## 11. Perguntas

| # | Pergunta | Recomendação |
|---|----------|--------------|
| P1 | O frame D1 mostra os valores da rosca **sem centavos** ("R$ 16.800", "R$ 48.000"), como as perdas da Dashboard 08 (P1 dela). Seguir o frame? | **Com centavos** (`formatMoney`), nos dois lugares, por consistência |
| P2 | "Vencidos e a vencer ›" (Production 25, P1): Lotes com situação nova (a), só Vencidos (b) ou filtro novo do Estoque (c)? | **(a)**, como a Production 25 recomenda; a Dashboard 09 mantém o link escondido até lá |

> **Perguntas decididas em 2026-12-07:** o usuário aceitou as recomendações da tabela acima; elas valem como decisões 125 a 136 do acordo (§O).
