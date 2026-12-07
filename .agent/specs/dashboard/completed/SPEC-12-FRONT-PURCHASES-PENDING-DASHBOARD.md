# Dashboard 12 — Frontend: compras e pendências (maiores compras do ciclo e o que pede ação hoje)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07), com as stories com axe e a verificação visual adiadas para a passada final (pedido do usuário) |
| Camada       | Frontend |
| Dependências | Dashboard 06 (`GET /dashboard/purchases-pending`), Dashboard 07 (base, `keepPrevious`) e 08 (`CycleSelect`, regra de esqueleto por card, cores); Transactions 22 (destino das compras), Inventory 47 (`custo=sem`, `nivel`) e Production 25 (Lotes) |
| Bloqueia     | Dashboard 15 (`purchasesPendingSchema` e `DESTINATIONS.purchasesPending`) |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 26 a 28, 42, 49, 50, 58, 74, 77, 98, 107, 116 e 121; frames D1 (`1913:1251`), S1 (`1924:1252`), S3 (`1927:1453`), S5 (`1928:1465`), S7 (`1931:1938`), R1 (`1937:1326`) e R2 (`1937:1868`) do Figma `uQ1EIUdvEy6pG1Uu570cXb` |

> **Revisão 3 (2026-12-07) — ciclo fechado e frames finais (acordo, decisões 98, 107, 116, 121 e 122 a 124; Dashboard 06 reescrita):** (1) as "Maiores compras" são **as do ciclo**, com o **filtro de ciclo próprio** do card (S7; `CycleSelect` da Dashboard 08) e o subtítulo "Recebido no ciclo, estornos descontados · total de R$ 12.100,00"; (2) as "Pendências" têm **cinco células** (Insumos zerados, Lotes vencidos, Contagens aguardando validação, Contagens atrasadas, Insumos com saldo sem custo) e o **aviso do fechamento incompleto** "Ciclo sem fechamento completo: faltam {n} insumos ›" (frame S3); saem "Validade a revisar" (decisão 107) e "Vendas atrasadas" (a rota não as traz); (3) o subtítulo é "O que pede ação hoje, {dd/mm}" e o selo "Hoje" fica ao lado do título (decisão 74); (4) o atalho das compras usa o ciclo (`from_at` e `to_at`) e os destinos seguem a Transactions 22. O texto anterior está no git: `git show 9123e9d2:.agent/specs/dashboard/SPEC-12-FRONT-PURCHASES-PENDING-DASHBOARD.md`.

> **Revisão 4 (2026-12-07) — fechamento (sessão de frontend):** feita sem os atalhos ("Ver movimentações ›", as células de pendência clicáveis, o aviso de fechamento como link e "Ver contagens" saem). Entregue: `purchases-pending.schema.ts` (o contrato de compras e pendências), `usePurchasesPending` (ciclo local, `keepPrevious`), `TopPurchasesCard` (cinco maiores, total com estornos descontados, `CycleSelect` da Dashboard 08, esqueleto só do card), `PendingsCard` (só as pendências acima de zero, o aviso do fechamento incompleto e "Nenhuma pendência") e `PurchasesPendingSection` (escolha do ciclo, aviso de ciclo sumido com o texto da Dashboard 08). **Pendentes:** stories com axe e verificação visual (D1, R1, R2), na passada final. **Não verificado** até lá.

> **Atalhos adiados (2026-12-07):** por pedido do usuário, esta spec **não implementa os atalhos** no primeiro passo: nada de links "Ver … ›", células ou barras clicáveis e `DESTINATIONS`. As telas entregam os mesmos números e textos **sem link**, e os destinos (§6) entram num passo final do roteiro (Dashboard, "Atalhos"). O contrato dos destinos continua valendo para esse passo, e os critérios e casos de teste de atalho só contam nele.

---

## 1. Objetivo

Montar a seção **"Compras e pendências"** (frame D1): **"Maiores compras do período"** (os 5 insumos de maior valor recebido num ciclo fechado, com filtro de ciclo) e **"Pendências"** (o que pede ação **hoje**, com um atalho por número e o aviso do fechamento incompleto).

## 2. Escopo

**Dentro do escopo**
- Os dois cards, o filtro de ciclo das compras (estado local), os estados e os atalhos (§6).

**Fora do escopo**
- Calcular valor, ranking ou contadores: vem do backend (Dashboard 06).
- As telas de destino e os filtros novos delas.
- "Validade a revisar" e "Vendas atrasadas" (saíram).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/dashboard/schemas/purchases-pending.schema.ts` | criar | Zod do `PurchasesPendingOut` (Dashboard 06 §5); a Dashboard 15 usa |
| `features/dashboard/composables/usePurchasesPending.ts` | criar | `useDashboardSection('purchases-pending', schema, query, { keepPrevious: true })` com o ciclo local |
| `features/dashboard/components/TopPurchasesCard.vue` | criar | §5.1 |
| `features/dashboard/components/PendingsCard.vue` | criar | §5.2 |
| `features/dashboard/components/PurchasesPendingSection.vue` | criar | Junta, guarda o ciclo e os estados (§5.3) |
| `features/dashboard/constants.ts`, `utils.ts` | alterar | `DESTINATIONS.purchasesPending`, `PENDING_CELLS` |
| `features/dashboard/views/DashboardView.vue`, `fixtures.ts`, `README.md` | alterar | Usa a seção; fixtures; arquivos novos |
| Testes da §9 | criar | — |

Conferido no código (2026-12-07): `movimentacoes` (`tipo=entrada&periodo=painel&de&ate`, Transactions 22), `estoque` (`nivel`, `custo=sem`, Inventory 47), `producao-lotes` (`situacao=vencido`) e `contagem-visao-geral` / `contagem-relatorio` existem ou chegam com as specs de destino; o `CycleSelect` e a regra de esqueleto por card vêm da Dashboard 08 (§6 e §7.4).

## 4. Contrato consumido

`GET /dashboard/purchases-pending?cycle=<execution_id>` (Dashboard 06 §4 e §5): `PurchasesPendingOut(purchases, pendings)`. O `cycle` é a escolha local do card de compras (omitido até a pessoa escolher); as pendências ignoram. Erros: `403 FORBIDDEN_ROLE` (Dashboard 07 §7.6) e `404 DASHBOARD_CYCLE_NOT_FOUND` com `field = "cycle"` (limpa a escolha e refaz, como a Dashboard 08 §7.4, com o aviso "O ciclo escolhido não existe mais. Mostrando o último.").

## 5. Componentes e textos

### 5.1. Maiores compras do período (`TopPurchasesCard`)

- Título "Maiores compras do período" e, à direita, o `CycleSelect` ("Ciclo: 23/11 a 29/11"). Subtítulo **"Recebido no ciclo, estornos descontados · total de {total_value}"** (P1: o total é líquido de estornos; o texto do frame, "sem estornos", muda para "estornos descontados").
- Até 5 linhas: nome do insumo, barra horizontal em `--rs-chart-green` (proporcional à primeira linha, só desenho) e o valor à direita (`formatMoney`); `share_percent` e `unit` na dica. Sem fornecedor (F10).
- Link **"Ver movimentações ›"** → `movimentacoes` com `tipo=entrada&periodo=painel&de={cycle.from_at}&ate={cycle.to_at}` (Transactions 22: a lista traz as compras e os estornos do ciclo). `from_at` e `to_at` vão **como vieram**.
- `state == no_purchases`: padrão A, "Nenhuma compra neste ciclo" (o select continua). `state == no_cycle`: padrão A, "Aparece depois da segunda contagem completa" (sem select).
- Trocar o ciclo: esqueleto só **deste** card enquanto o `purchases.cycle.execution_id` da resposta for diferente do pedido (Dashboard 08 §6); as pendências ao lado não pisam.

### 5.2. Pendências (`PendingsCard`)

- Título "Pendências" com o `TimeBasisChip` "Hoje"; subtítulo **"O que pede ação hoje, {dd/mm}"** (dia de `pendings.as_of`, fuso do navegador).
- Se `incomplete_closing` existe: um aviso âmbar de largura total, **"Ciclo sem fechamento completo: faltam {n} insumos ›"** ("falta 1 insumo"), que é um link → `contagem-relatorio` com o `execution_id` do fechamento (P2).
- **Grade de 2 colunas**, uma célula por pendência **maior que zero** (a zerada some e as outras reorganizam; com número ímpar, a última ocupa meia linha). Cada célula: rótulo pequeno, número em destaque e uma seta à direita; a célula inteira é o link.

| Campo | Rótulo | Cor do número | Destino |
|-------|--------|---------------|---------|
| `items_out_of_stock` | "Insumos zerados" | vermelho | `estoque` com `?nivel=below_minimum_out_of_stock&status=active` |
| `lots_expired` | "Lotes vencidos" | vermelho | `producao-lotes` com `?situacao=vencido` |
| `counts_awaiting_validation` | "Contagens aguardando validação" | âmbar | `contagem-visao-geral` |
| `counts_overdue` | "Contagens atrasadas" | âmbar | `contagem-visao-geral` |
| `items_without_cost` | "Insumos com saldo sem custo" | âmbar | `estoque` com `?custo=sem` |

- `total == 0` (inclui o aviso do fechamento): "Nenhuma pendência" (padrão A, neutro).
- A faixa "Pede ação hoje" (Dashboard 15) mostra os mesmos números: a faixa é o resumo, este card é o detalhe (decisão 116).

### 5.3. `PurchasesPendingSection`

`DashboardSection` (`label` "COMPRAS E PENDÊNCIAS", sem nota). Os dois cards lado a lado no desktop (frame D1: compras à esquerda e pendências à direita) e em coluna única no tablet e no celular (R1 e R2). A escolha do ciclo é estado local daqui, e a consulta usa `keepPrevious`. Erro de rota: o `SectionError` da Dashboard 07, no lugar dos dois.

## 6. Destinos

`DESTINATIONS.purchasesPending` guarda os nomes de rota e os parâmetros em texto: `movimentacoes`, `estoque`, `producao-lotes`, `contagem-visao-geral` e `contagem-relatorio`. Um teste confere que os nomes existem no router e que os valores de `nivel` e `situacao` são aceitos pelas telas de destino.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A célula zerada some em vez de mostrar "0" | Decisão 28: "pendência zerada some" |
| D2 | Zerados e vencidos em vermelho, o resto em âmbar | É o frame D1 e a decisão 50 (vermelho para o que é urgente) |
| D3 | O ciclo das compras é estado local, fora da URL | Dashboard 07 D3 |
| D4 | O aviso do fechamento incompleto fica no card de pendências | Frame S3; decisão 116 (a faixa é o resumo, o card é o detalhe) |
| D5 | Sem fornecedor no ranking | F10: o modelo não tem fornecedor |

## 8. Critérios de aceite

- [ ] As maiores compras listam até 5 insumos por valor, com o total "estornos descontados" do ciclo, e o atalho abre Movimentações com a mesma população e o mesmo valor do card "Compras recebidas" do ciclo.
- [ ] O filtro de ciclo do card muda **só** o card, com esqueleto dele e sem mostrar o ciclo anterior.
- [ ] As pendências mostram só o que é maior que zero, na cor do frame; cada célula abre o destino certo.
- [ ] O aviso do fechamento incompleto aparece com o número de insumos e abre o relatório do fechamento.
- [ ] Sem nenhuma pendência: "Nenhuma pendência"; as pendências não mudam com o ciclo escolhido.
- [ ] Tablet e celular em coluna única (R1 e R2).
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes; os estados conferem com D1, S3 e S7 no navegador (skill `verify`).

## 9. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `purchases-pending.schema.test.ts` | Aceita o corpo completo, com e sem `incomplete_closing`; recusa `state` desconhecido |
| 2 | `TopPurchasesCard.test.ts` | Título, subtítulo "Recebido no ciclo, estornos descontados · total de R$ 12.100,00", até 5 linhas na ordem, barra proporcional e valor |
| 3 | `TopPurchasesCard.test.ts` | "Ver movimentações ›" leva `tipo=entrada`, `periodo=painel` e `from_at`/`to_at` exatos (com microssegundos) |
| 4 | `TopPurchasesCard.test.ts` | `no_purchases` (com o select) e `no_cycle` (sem o select): padrão A |
| 5 | `TopPurchasesCard.test.ts` | O `CycleSelect` emite a escolha; escolher o último ciclo a limpa |
| 6 | `PendingsCard.test.ts` | Subtítulo "O que pede ação hoje, 07/12" e o selo "Hoje"; as cinco células com rótulo, número, cor e destino certos |
| 7 | `PendingsCard.test.ts` | A célula zerada some; número ímpar deixa a última em meia linha |
| 8 | `PendingsCard.test.ts` | Aviso "Ciclo sem fechamento completo: faltam 12 insumos ›" (singular com 1) e link para `contagem-relatorio` |
| 9 | `PendingsCard.test.ts` | `total == 0`: "Nenhuma pendência" |
| 10 | `PurchasesPendingSection.test.ts` | Trocar o ciclo: esqueleto só do card de compras enquanto a resposta traz outro ciclo; a consulta leva `cycle`; as pendências ficam |
| 11 | `PurchasesPendingSection.test.ts` | `404 DASHBOARD_CYCLE_NOT_FOUND` com `field = cycle` limpa a escolha, refaz e mostra o aviso |
| 12 | `PurchasesPendingSection.test.ts` | Carregando, erro com "Tentar novamente" (no lugar dos dois), conteúdo |
| 13 | `constants.test.ts` | Os nomes de rota existem no router; `nivel`, `situacao` e `custo` são aceitos pelas telas |
| 14 | `PurchasesPendingSection.stories.ts` | D1, S3, S7 (menu aberto), sem compras, sem pendências, tablet e celular |

## 10. Perguntas

| # | Pergunta | Recomendação |
|---|----------|--------------|
| P1 | O subtítulo do frame diz "sem estornos" e o total do card é **líquido** de estornos (a Dashboard 06 P1) | Mudar o texto para "Recebido no ciclo, já descontados os estornos" ou aceitar o "sem estornos" do frame se o total não os descontar (decidir com a Dashboard 06 P1) |
| P2 | O aviso de fechamento incompleto abre o **relatório** do fechamento incompleto, ou a Visão Geral da contagem | **Relatório do fechamento** (`contagem-relatorio`): ele lista os insumos que faltam |
| P3 | O frame mostra os valores das compras **sem centavos** ("R$ 3.200") | **Com centavos** (`formatMoney`), como na Dashboard 08 P1 |

> **Perguntas decididas em 2026-12-07:** o usuário aceitou as recomendações da tabela acima; elas valem como decisões 125 a 136 do acordo (§O).
