# Roteiro de implementação — vendas de volta à contagem e ao CMV

| Campo | Valor |
|-------|-------|
| Série | Nove specs: Sales 23 a 27 e Stock-Count 59 a 62 |
| Acordo | [Vendas de volta à contagem e ao CMV](../../docs/sales/ACORDO-VENDAS-E-CMV.md), decisões 205 a 228 |
| ADR | [ADR-003](../../docs/sales/adr/ADR-003-DIA-DE-VENDAS-DO-FECHAMENTO.md) |
| Branch | `feat/sales-cmv` (uma para a série, um commit por spec, PR único para a `develop` no fim, só a pedido do usuário) |
| Situação | Specs escritas em 2026-12-30, em revisão. Nada implementado |

Este roteiro fixa a ordem, os cuidados e a verificação. A regra está na spec.

---

## 1. Passos

| Passo | Spec | Módulo (skill `doc`) | Camada | Depende de | Skills |
|-------|------|----------------------|--------|------------|--------|
| 1 | [Sales 23 — Valor no registro manual](./SPEC-23-MANUAL-REVENUE-SALES.md) | `sales` | Backend | — | `tdd` |
| 2 | [Sales 24 — Dias sem vendas](./SPEC-24-CLOSED-DAYS-SALES.md) | `sales` | Backend + migração | — | `tdd`, `migration` |
| 3 | [Sales 25 — Período repetido](./SPEC-25-OVERLAP-CONFIRMATION-SALES.md) | `sales` | Backend + migração | 2 | `tdd`, `migration` |
| 4 | [Sales 26 — Leitura única](./SPEC-26-WINDOW-SUMMARY-SALES.md) | `sales` | Backend | 1, 2, 3 | `tdd` |
| 5 | [Stock-Count 59 — Último dia de vendas](../stock-count/SPEC-59-LAST-SALES-DAY-STOCK-COUNT.md) | `stock-count` | Backend + migração | 3 (cadeia de migração) | `tdd`, `migration` |
| 6 | [Stock-Count 60 — Vendas no CMV e no relatório](../stock-count/SPEC-60-SALES-IN-CMV-REPORT-STOCK-COUNT.md) | `stock-count` | Backend | 4, 5 | `tdd` |
| 7 | [Sales 27 — Telas de vendas](./SPEC-27-FRONT-REVENUE-CLOSED-DAYS-OVERLAP-SALES.md) | `sales` | Frontend | 1, 2, 3; resposta da pergunta 1 (§3) | `tdd`, `design` |
| 8 | [Stock-Count 61 — Telas da contagem e do CMV](../stock-count/SPEC-61-FRONT-SALES-DAY-CMV-STOCK-COUNT.md) | `stock-count` | Frontend | 6, 7; resposta da pergunta 1 (§3) | `tdd`, `design` |
| 9 | [Stock-Count 62 — Religar](../stock-count/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md) | `stock-count` | Backend + docs | todas | `tdd`, `verify` |

```mermaid
flowchart LR
  S23["Sales 23"] --> S26["Sales 26"]
  S24["Sales 24"] --> S25["Sales 25"] --> S26
  S25 --> C59["Stock-Count 59"] --> C60["Stock-Count 60"]
  S26 --> C60 --> C61["Stock-Count 61"] --> C62["Stock-Count 62"]
  S23 & S24 & S25 --> S27["Sales 27"] --> C61
```

**Cadeia de migração:** `f119b0841ec0` (head em 2026-12-30) → Sales 24 → Sales 25 → Stock-Count 59. Antes de gerar cada uma, `uv run alembic heads`. Se a `develop` ganhou migração nova, parar e avisar (skill `migration` §1.3).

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

## 3. Perguntas antes de implementar

| # | Pergunta | Recomendação | Impede |
|---|----------|--------------|--------|
| 1 | As telas sem frame no Figma (P5 do acordo) seguem sem design, com os componentes que já existem? | Sim, como na remodelagem da contagem | Passos 7 e 8 |
| 2 | O CMV % do período só aparece com **todos** os ciclos dos últimos 12 meses confiáveis, porque a tela não tem mais escolha de período (222 [P]). Manter? | Manter e mostrar "{N} de {M} ciclos sem faturamento confiável". A porcentagem de cada ciclo aparece desde o primeiro. Se incomodar no uso, voltar com a escolha de período numa spec própria | Passo 8 |

Respondidas por regra do projeto, só para ciência: a rota do dia de vendas é `PATCH`, não `PUT` (Stock-Count 59 §4.2); `POST /closed-days` aceita um intervalo (Sales 24 D1).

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
