# Roteiro de implementação — vendas de volta à contagem e ao CMV

| Campo | Valor |
|-------|-------|
| Série | Nove specs: Sales 25 a 29 e Stock-Count 59 a 62 |
| Acordo | [Vendas de volta à contagem e ao CMV](../../docs/sales/ACORDO-VENDAS-E-CMV.md), decisões 205 a 228 |
| ADR | [ADR-003](../../docs/sales/adr/ADR-003-DIA-DE-VENDAS-DO-FECHAMENTO.md) |
| Branch | `feat/sales-cmv` (uma para a série, um commit por spec, PR único para a `develop` no fim, só a pedido do usuário) |
| Situação | **Concluída.** Passos 1 a 8 em 2026-12-30; passo 9 (religar) em 2026-12-31, na `feat/dashboard`, com os fluxos V1 a V11 conferidos |

Este roteiro fixa a ordem, os cuidados e a verificação. A regra está na spec.

---

## 1. Passos

| Passo | Spec | Módulo (skill `doc`) | Camada | Depende de | Skills |
|-------|------|----------------------|--------|------------|--------|
| 1 | [Sales 25 — Valor no registro manual](./completed/SPEC-25-MANUAL-REVENUE-SALES.md) | `sales` | Backend | — | `tdd` |
| 2 | [Sales 26 — Dias sem vendas](./completed/SPEC-26-CLOSED-DAYS-SALES.md) | `sales` | Backend + migração | — | `tdd`, `migration` |
| 3 | [Sales 27 — Período repetido](./completed/SPEC-27-OVERLAP-CONFIRMATION-SALES.md) | `sales` | Backend + migração | 2 | `tdd`, `migration` |
| 4 | [Sales 28 — Leitura única](./completed/SPEC-28-WINDOW-SUMMARY-SALES.md) | `sales` | Backend | 1, 2, 3 | `tdd` |
| 5 | [Stock-Count 59 — Último dia de vendas](../stock-count/completed/SPEC-59-LAST-SALES-DAY-STOCK-COUNT.md) | `stock-count` | Backend + migração | 3 (cadeia de migração) | `tdd`, `migration` |
| 6 | [Stock-Count 60 — Vendas no CMV e no relatório](../stock-count/completed/SPEC-60-SALES-IN-CMV-REPORT-STOCK-COUNT.md) | `stock-count` | Backend | 4, 5 | `tdd` |
| 7 | [Sales 29 — Telas de vendas](./completed/SPEC-29-FRONT-REVENUE-CLOSED-DAYS-OVERLAP-SALES.md) | `sales` | Frontend | 1, 2, 3 | `tdd`, `design` |
| 8 | [Stock-Count 61 — Telas da contagem e do CMV](../stock-count/completed/SPEC-61-FRONT-SALES-DAY-CMV-STOCK-COUNT.md) | `stock-count` | Frontend | 6, 7 | `tdd`, `design` |
| 9 | [Stock-Count 62 — Religar](../stock-count/completed/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md) | `stock-count` | Backend + docs | todas, **e a Sales 24 do Painel na `develop`** (§1.1) | `tdd`, `verify` |

```mermaid
flowchart LR
  S25["Sales 25"] --> S28["Sales 28"]
  S26["Sales 26"] --> S27["Sales 27"] --> S28
  S27 --> C59["Stock-Count 59"] --> C60["Stock-Count 60"]
  S28 --> C60 --> C61["Stock-Count 61"] --> C62["Stock-Count 62"]
  S25 & S26 & S27 --> S29["Sales 29"] --> C61
```

**Cadeia de migração:** `d953578246e2` (head em 2026-12-30, já com a `develop` unida) → Sales 26 → Sales 27 → Stock-Count 59. Antes de gerar cada uma, `uv run alembic heads`. Se a `develop` ganhou migração nova, parar e avisar (skill `migration` §1.3).

### 1.1. Trabalho paralelo: a `feat/dashboard`

> **Resolvido (2026-12-31):** a `develop` foi unida à `feat/dashboard`, e o passo 9 foi feito nela. A Sales 24 chega à `develop` no mesmo PR do Painel.

A `feat/dashboard`, ainda fora da `develop` em 2026-12-30, tem as **Sales 23** (custo do prato gravado na venda) e **Sales 24** (uma venda é uma porção). Por isso esta série começa na 25.

- **Bloqueia só o passo 9.** Sem a Sales 24, o esperado de um prato com 4 porções sai 4 vezes maior, e "Vendas" e "não explicado" sairiam errados na tela. Os passos 1 a 8 não dependem dela, porque a leitura continua desligada.
- **Ao chegar no passo 9:** conferir se a Sales 24 está na `develop`. Se estiver, unir a `develop` à série e seguir. Se não, parar e avisar o usuário. Não unir a `feat/dashboard` por conta própria.
- **Lançamentos anteriores à Sales 24** guardam o consumo da conta antiga e não são recalculados (§6.4 dela). Afeta só pratos com porções ou rendimento diferentes de 1. O faturamento e o CMV % não mudam.
- **Arquivos em comum:** `sales/database/model.py`, `services/confirming.py`, `services/planning.py`, `tests/test_architecture.py` e as migrações (`5d2b8e60f1a4`, `e6a3c91d7f52`). Quem unir por último confere `alembic heads` com uma ponta só.

### 1.2. Segunda dependência do passo 9 (2026-12-31)

O passo 9 espera também o **grupo A** da [remodelagem de vendas](./ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md) (Sales 30 a 32, Stock-Count 68 e 69): sem ele, o faturamento pode sair multiplicado ou parcial, sem aviso.

## 2. Pontos de atenção e "pronto quando"

| Passo | Atenção | Pronto quando |
|-------|---------|---------------|
| 1 | O total não é rateado entre os itens. Zero é recusado | 10 casos passam |
| 2 | A trava vem antes do contador, depois da trava de insumos. Ler só depois de travar | 21 casos passam, e 18 e 19 falham sem a trava |
| 3 | O servidor grava só os ids recebidos, nunca "todos os que se sobrepõem" | 19 casos passam |
| 4 | Toca dois arquivos do `stock_count` como chamadores, sem mudar resultado. Atualizar `rules/backend-architecture.md` | 21 casos passam, e a suíte da contagem não muda além de `test_cmv_revenue.py` |
| 5 | O estoquista lê o detalhe e a trilha: nenhum dos dois pode mostrar o dia | 26 casos passam; 22 e 23 falham sem o `for_update` |
| 6 | A soma da composição é igual ao CMV, sempre. O CMV em R$ não muda | 35 casos passam, incluindo os oito cenários medidos no acordo |
| 7 | A caixa de "vendas diferentes" nasce desmarcada, e a lista mostra tudo o que vai ser confirmado | 18 casos passam, lint e tipos verdes |
| 8 | Com a leitura desligada, as telas são idênticas às de hoje | 18 casos passam, lint e tipos verdes |
| 9 | Commit só da constante, dos testes e dos documentos, para poder reverter sozinho | §5 inteira com evidência |

**Em todos os passos de backend (decisão 220):** permissão, isolamento, estorno e concorrência no que se aplicar. Teste de corrida precisa disputar de verdade: um lado pausa num ponto conhecido, o outro parte durante a pausa, e o teste falha com a trava desligada ([aprendizado](../../docs/_shared/learn/2026-12-23-concurrent-test-that-never-races.md)).

**Data nos testes:** relógio fixo em todo teste que compara com hoje, no backend e no frontend ([aprendizado](../../docs/_shared/learn/2026-12-29-test-date-without-pinned-clock-expires.md)).

**Migração na nuvem:** o `downgrade -1` pede confirmação do usuário (`AGENT.md` §6.2) e pode ser recusado pelo ambiente. O teste de migração em banco próprio cobre a descida da Stock-Count 59.

## 3. Perguntas respondidas pelo usuário (2026-12-30)

| # | Pergunta | Resposta | Passos |
|---|----------|--------------|--------|
| 1 | As telas sem frame no Figma (P5 do acordo) seguem sem design, com os componentes que já existem? | **Sim**, como na remodelagem da contagem | 7 e 8 |
| 2 | O CMV % do período exige **todos** os ciclos dos últimos 12 meses confiáveis? | **Não** (222 corrigida): usa só os ciclos confiáveis, os mesmos no CMV e no faturamento, e a tela diz quantos entraram | 6 e 8 |

Respondidas por regra do projeto, só para ciência: a rota do dia de vendas é `PATCH`, não `PUT` (Stock-Count 59 §4.2); `POST /closed-days` aceita um intervalo (Sales 26 D1).

## 4. Verificação de cada passo

Durante o passo, só os testes tocados. No fim dele, uma vez: suíte inteira do lado afetado e, no frontend, lint e tipos. Revisão pela skill `code-review` no formato da §3 dela, antes de cada commit.

## 5. Verificação final ponta a ponta

No passo 9, com a skill `verify`, banco local e contas fictícias. Os ciclos precisam de dias entre os fechamentos: ver a Stock-Count 62 §6.3.

| # | Fluxo | Esperado |
|---|-------|----------|
| V1 | Finalizar um fechamento contado à tarde ou à noite, e outro contado de manhã | Sugere o próprio dia e a véspera. "Confirmar depois" finaliza sem dia |
| V2 | Registro manual com valor e sem valor | Cobertura de 100%; sem valor, o aviso na conferência e no detalhe |
| V3 | Marcar um dia e um intervalo sem vendas; tentar um dia com venda; desmarcar | Lista certa; recusa com o código do lançamento |
| V4 | Lançar a mesma semana duas vezes, sem e com "São vendas diferentes"; resolver no detalhe | Lança sempre; o par pendente aparece nos dois e some ao confirmar |
| V5 | Lançar venda sobre dia marcado | Aviso na conferência; a marcação some depois |
| V6 | Ciclo com cada motivo: dia não confirmado, dia faltando, período repetido, sem valor, lançamento que atravessa | Nenhum CMV %, o texto certo e a ação que leva à solução. Resolvido, a porcentagem aparece |
| V7 | Corrigir o dia de um fechamento validado | A trilha mostra de e para; o CMV em R$ não muda; o CMV % muda |
| V8 | CMV por período, ciclo e relatório da mesma contagem, no computador e em 390 px | Mesmos números; "Vendas" na composição; a soma fecha; sem corte lateral |
| V9 | Cancelar um lançamento da janela | O ciclo volta a "faltam vendas" |
| V10 | Estoquista e cozinheiro; e o admin de outra empresa | Nada de dia de vendas, faturamento ou CMV %; na outra empresa, nenhum dado da primeira |

## 6. Entrega

- Um commit por spec, em inglês, Conventional Commits, com a spec movida para `completed/` e o `CHANGELOG.md` do módulo.
- `SUMMARY.md` dos dois módulos no fim da série.
- PR para a `develop` só quando o usuário pedir. A migração roda antes do backend novo no ar.
- **Voltar atrás:** reverter o commit do passo 9 desliga a leitura. Nenhum dado se perde (ADR-003 §5).
