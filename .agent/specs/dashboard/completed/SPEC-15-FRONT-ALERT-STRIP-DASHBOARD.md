# Dashboard 15 — Frontend: faixa de avisos "Pede ação hoje"

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07), com as stories com axe e a verificação visual adiadas para a passada final (pedido do usuário) |
| Camada       | Frontend |
| Dependências | Dashboard 07 (base e espaço da faixa), 09 (`useStock` e `DESTINATIONS.stock`) e 12 (`usePurchasesPending`, o schema e `DESTINATIONS.purchasesPending`) |
| Bloqueia     | — |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 2, 28, 42, 73, 75, 77, 107 e 116; frames D1 (`1913:1251`), S1 (`1924:1252`), S2 (`1927:1264`), S3 (`1927:1453`), S5 (`1928:1465`), R1 (`1937:1326`) e R2 (`1937:1868`) do Figma `uQ1EIUdvEy6pG1Uu570cXb` |

> **Revisão 2 (2026-12-07) — painel sem período e frames finais (acordo, decisões 107, 116 e 121):** (1) sai "Vendas atrasadas" (a rota `purchases-pending` não a traz mais, Dashboard 06) e entra o sexto aviso **"Fechamento incompleto ›"** do frame S3 (`incomplete_closing` da Dashboard 06); (2) as pendências **não têm mais período** (sem `mode=last_interval`: a consulta da faixa é a mesma das "Pendências", sem ciclo escolhido); (3) a faixa é **o resumo e as "Pendências" são o detalhe**, com os mesmos números (decisão 116); (4) o texto de erro "Não foi possível ver todos os avisos." e o "Tentar novamente" agora têm frame (S5); (5) o tablet e o celular têm frames (R1 quebra em duas linhas, R2 vira lista). O texto anterior está no git: `git show 9123e9d2:.agent/specs/dashboard/SPEC-15-FRONT-ALERT-STRIP-DASHBOARD.md`.

> **Revisão 1 (2026-12-05) — decisão 77:** o aviso "Zerados" usa o mesmo número e o mesmo atalho do card "Estoque abaixo do mínimo": só insumos sem estoque com mínimo, e o atalho abre `estoque` com `?nivel=below_minimum_out_of_stock&status=active`.

> **Revisão 1 (2026-12-07) — fechamento (sessão de frontend):** a faixa vira `AlertStrip` (com `useAlertStrip` e a função pura `buildAlerts`, testada), entre o cabeçalho e os cards do topo. Os avisos saem sem link, como nas outras seções ("Atalhos adiados"). **Divergência:** `usePurchasesPending` aceita a chamada sem ciclo (a mesma consulta que a seção, pela chave `{}`), sem mudar a sua assinatura. **Pendentes:** stories com axe e verificação visual (D1, S3, S5, R1, R2), na passada final. **Não verificado** até lá.

> **Atalhos adiados (2026-12-07):** por pedido do usuário, esta spec **não implementa os atalhos** no primeiro passo: nada de links "Ver … ›", células ou barras clicáveis e `DESTINATIONS`. As telas entregam os mesmos números e textos **sem link**, e os destinos (§5 (o destino de cada aviso)) entram num passo final do roteiro (Dashboard, "Atalhos"). O contrato dos destinos continua valendo para esse passo, e os critérios e casos de teste de atalho só contam nele.

---

## 1. Objetivo

Mostrar, entre o cabeçalho e os quatro cards do topo, uma faixa de uma linha com o que pede ação **hoje**, com um atalho por aviso. Os cards mais abaixo continuam como estão: a faixa só aponta para o que não pode ficar no fim da página.

## 2. Escopo

**Dentro do escopo**
- A faixa, os seis avisos, os estados e os atalhos.

**Fora do escopo**
- Rota nova no backend: a faixa usa `GET /dashboard/stock` e `GET /dashboard/purchases-pending`.
- Valores em R$, detalhes ou outros avisos além dos da §5 ("Validade a revisar", lotes que vencem em 24 horas, insumos com saldo sem custo e "Vendas atrasadas" não entram: decisões 75 e 107).
- Dispensar ou silenciar um aviso.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/dashboard/composables/useAlertStrip.ts` (+ `.test.ts`) | criar | Junta as duas consultas e monta a lista de avisos (§5) |
| `features/dashboard/components/AlertStrip.vue` (+ `.test.ts`) | criar | §6 |
| `features/dashboard/views/DashboardView.vue` | alterar | A faixa entre `DashboardHeader` e os cards do topo (espaço reservado pela Dashboard 07 §7.5) |
| `features/dashboard/views/DashboardView.stories.ts`, `fixtures.ts`, `README.md` | alterar | Estados da §6; arquivos novos |

## 4. Contrato consumido

- `stock` (Dashboard 03 §5): `below_minimum.out_of_stock` e `expiry.expired`. É a mesma consulta da seção de estoque (Dashboard 09, `useStock`, sem filtro).
- `purchases-pending` (Dashboard 06 §5): `pendings.counts_awaiting_validation`, `pendings.counts_overdue` e `pendings.incomplete_closing`. A faixa chama **sempre sem `cycle`** (a escolha do card de compras é outra chave de cache; as pendências ignoram o ciclo), então o número da faixa nunca depende do ciclo escolhido.

Os dois números de zerados e de vencidos da faixa são os do estoque; os de contagens e de fechamento são os das pendências. Os mesmos números aparecem nos cards de baixo (decisão 116).

## 5. Avisos

Nesta ordem; o que está em zero ou ausente não aparece.

| Aviso | Fonte | Texto (um · vários) | Marca | Destino |
|-------|-------|---------------------|-------|---------|
| Zerados | `out_of_stock` | "{n} insumo zerado" · "{n} insumos zerados" | vermelha | `estoque` com `?nivel=below_minimum_out_of_stock&status=active` |
| Vencidos | `expired` | "{n} lote vencido" · "{n} lotes vencidos" | vermelha | `producao-lotes` com `?situacao=vencido` |
| A validar | `counts_awaiting_validation` | "{n} contagem a validar" · "{n} contagens a validar" | âmbar | `contagem-visao-geral` |
| Atrasadas | `counts_overdue` | "{n} contagem atrasada" · "{n} contagens atrasadas" | âmbar | `contagem-visao-geral` |
| Fechamento | `incomplete_closing` | "Fechamento incompleto" | âmbar | `contagem-relatorio` com `incomplete_closing.execution_id` |

Os destinos são os de `DESTINATIONS` (Dashboard 09 e 12): o número da faixa e o do card abrem a mesma população. O aviso "Fechamento incompleto" não leva número (o card de pendências traz "faltam {n} insumos").

## 6. Comportamento

- **Desktop (frame D1):** cartão em uma linha, fundo âmbar claro, com o rótulo **"Pede ação hoje"** em negrito à esquerda; cada aviso é um link com ponto colorido, texto e "›".
- **Tablet (frame R1):** os avisos quebram para a segunda linha; **celular (frame R2):** o rótulo no alto e os avisos em **lista**, um por linha.
- **Sem nenhum aviso**, com as duas consultas carregadas: a faixa **não é renderizada** (decisão 73). Sem ciclo fechado (S2) ela aparece normalmente, com os avisos que houver.
- **Carregando** (qualquer das duas sem dado ainda): um `BaseSkeleton` da altura da faixa.
- **Erro** numa das consultas (frame S5): a faixa mostra os avisos da outra, o texto **"Não foi possível ver todos os avisos."** e o link vermelho **"Tentar novamente"** (refaz só a consulta que falhou). Se as duas falham, só o rótulo, o texto e o link. Erro nunca faz a faixa sumir.
- `403 FORBIDDEN_ROLE` em qualquer consulta: a página inteira vai para o acesso negado (Dashboard 07 §7.6); a faixa não trata.
- Acessível: região com nome "Pede ação hoje", avisos em lista; o sentido está no texto, não só na cor.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Zerados e vencidos vêm do `stock`; contagens e fechamento, do `purchases-pending` | É o que o frame S5 mostra (dois avisos de estoque ficam quando as pendências falham) e reaproveita as consultas das seções, sem requisição a mais |
| D2 | Some quando não há aviso | Decisão 73: a faixa não ocupa o topo à toa |
| D3 | O erro aparece na própria faixa | Sumir pareceria "nada pendente" |
| D4 | O fechamento incompleto é um aviso sem número | É o frame S3; o número vive na pendência |
| D5 | A consulta da faixa não leva `cycle` | O ciclo escolhido no card de compras mudaria a chave e recarregaria a faixa à toa |

## 8. Ajustes em outras specs

- **Dashboard 07:** o espaço entre o cabeçalho e os cards do topo (§7.5) é desta faixa.
- **Dashboard 12:** `usePurchasesPending` precisa aceitar uma chamada **sem** ciclo (a da faixa) ao lado da do card, e exportar o schema e os destinos.

## 9. Critérios de aceite

- [ ] A faixa fica entre o cabeçalho e os cards do topo e mostra só os avisos maiores que zero, na ordem da §5.
- [ ] Cada aviso abre a tela de destino na mesma população do número (conferido no navegador).
- [ ] Sem aviso, não há faixa; com uma consulta em erro, a faixa avisa e deixa tentar de novo (S5).
- [ ] O fechamento incompleto aparece como "Fechamento incompleto ›" e abre o relatório do fechamento (S3).
- [ ] Escolher outro ciclo no card de compras não muda nem recarrega a faixa.
- [ ] Tablet em duas linhas e celular em lista (R1 e R2).
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes; a tela confere com D1, S3 e S5 (skill `verify`).

## 10. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `useAlertStrip.test.ts` | Os cinco avisos na ordem, com singular e plural; zerados somem |
| 2 | `useAlertStrip.test.ts` | `incomplete_closing` nulo: sem o aviso; presente: "Fechamento incompleto" sem número |
| 3 | `useAlertStrip.test.ts` | Pede `purchases-pending` sem `cycle`; escolher um ciclo no card de compras não refaz a consulta da faixa |
| 4 | `useAlertStrip.test.ts` | Uma consulta em erro: avisos da outra e o sinal de incompleto; as duas em erro: só o sinal |
| 5 | `AlertStrip.test.ts` | Cada aviso leva ao destino da §5, com a query certa (`below_minimum_out_of_stock`, `vencido`, `contagem-relatorio` com o `execution_id`) |
| 6 | `AlertStrip.test.ts` | Sem avisos não renderiza; carregando mostra o esqueleto |
| 7 | `AlertStrip.test.ts` | Erro: "Não foi possível ver todos os avisos." e "Tentar novamente" chama o `refetch` da consulta que falhou |
| 8 | `AlertStrip.test.ts` | Região nomeada e lista |
| 9 | `DashboardView.test.ts` | A faixa vem antes dos cards do topo |
| 10 | `DashboardView.stories.ts` | D1, S3 (com fechamento incompleto), S5 (erro), tablet e celular |

## 11. Perguntas

| # | Pergunta | Recomendação |
|---|----------|--------------|
| P1 | O frame S1 mostra a faixa **sem** "Fechamento incompleto" e o S3 **com** ele; confirma que o aviso só entra quando há fechamento incompleto? | **Sim** (§5): é o que os dois frames mostram |
| P2 | "Fechamento incompleto ›" abre o relatório do fechamento (`contagem-relatorio`) ou a Visão Geral da contagem | **Relatório do fechamento**, igual à Dashboard 12 P2 |

> **Perguntas decididas em 2026-12-07:** o usuário aceitou as recomendações da tabela acima; elas valem como decisões 125 a 136 do acordo (§O).
