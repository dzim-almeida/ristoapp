# Stock-Count 62 — Religar as vendas no CMV e no relatório

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Backend (uma constante e testes) + documentação + verificação no navegador |
| Dependências | Sales [25](../../sales/completed/SPEC-25-MANUAL-REVENUE-SALES.md), [26](../../sales/completed/SPEC-26-CLOSED-DAYS-SALES.md), [27](../../sales/completed/SPEC-27-OVERLAP-CONFIRMATION-SALES.md), [28](../../sales/completed/SPEC-28-WINDOW-SUMMARY-SALES.md) e [29](../../sales/completed/SPEC-29-FRONT-REVENUE-CLOSED-DAYS-OVERLAP-SALES.md); Stock-Count [59](./SPEC-59-LAST-SALES-DAY-STOCK-COUNT.md), [60](./SPEC-60-SALES-IN-CMV-REPORT-STOCK-COUNT.md) e [61](./SPEC-61-FRONT-SALES-DAY-CMV-STOCK-COUNT.md); **grupo A da remodelagem de vendas:** Sales [30](../../sales/completed/SPEC-30-NUMBERS-VALUE-QUESTION-SALES.md), [31](../../sales/completed/SPEC-31-INCOMPLETE-REVENUE-SALES.md) e [32](../../sales/completed/SPEC-32-FRONT-READ-REVENUE-SALES.md), Stock-Count [68](./SPEC-68-INCOMPLETE-REVENUE-REASON-STOCK-COUNT.md) e [69](./SPEC-69-FRONT-REVENUE-LABELS-STOCK-COUNT.md) |
| Bloqueia     | Lote 3 do Painel. É a **última spec do [lote 2](../../dashboard/README.md)**, depois da Dashboard 06 |
| Referência   | [Acordo](../../../docs/sales/ACORDO-VENDAS-E-CMV.md) decisão **228** e §5; [ADR-003 de vendas](../../../docs/sales/adr/ADR-003-DIA-DE-VENDAS-DO-FECHAMENTO.md); decisão 147 do [acordo da contagem](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) |

> **Revisão 1 (2026-12-31) — dependência nova ([acordo da remodelagem](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) 229 a 239):** só religar depois do grupo A. Hoje o sistema pode multiplicar o faturamento pela quantidade ou somar só parte dos produtos, sem avisar: o CMV % sairia errado com aparência de certo, contra a 218. Antes de ligar, o admin confere no histórico o faturamento dos lançamentos já gravados. Critério de aceite acrescentado na §9.

> **Revisão 2 (2026-12-31):** a `develop` foi unida à `feat/dashboard`, que tem a Sales 24. Dentro dessa branch, o pré-requisito abaixo está cumprido.

> **Revisão 3 (2026-12-31) — liberada pelo usuário e conferida com o código:** à pergunta "Posso incluir no lote 2 a volta da comparação com vendas?", ele respondeu "Sim eu libero a religacao". Entra como última spec do lote 2 do Painel, em commit próprio, na `feat/dashboard`. Implementar espera a aprovação das outras specs do lote. O que mudou na conferência:
>
> - **Testes medidos com a chave ligada**, numa cópia fora do repositório: 2.044 testes (Contagem inteira, Vendas inteira, Compras inteira e os de Estoque e Fichas que tocam contagem). **Quebram só os 4 da §6.1**, com os valores previstos nela.
> - **O caminho de volta entra nos testes do lote:** as specs novas fixam a chave em cada caso (Stock-Count 70 §6.4).
> - **A suíte inteira do backend roda aqui**, uma vez, com a chave ligada. Ela saiu da Dashboard 06.
> - **Arquivos e documentos** das §3 e §6.2 atualizados: quase todos os comentários do frontend que a tabela citava já não existem.
> - **Vendas antigas e tarefas do admin:** §6.4, com a **decisão D** do usuário em aberto.
> - **Fluxos do navegador** reescritos na §6.3, porque as telas de Vendas mudaram depois do roteiro.

> **Revisão 4 (2026-12-31, implementação):**
>
> - **Suíte completa do backend com as vendas ligadas:** 4.969 testes; 4.968 passaram. O que falhou, `test_stock_count_foundation.py::test_the_public_contract_exposes_no_model`, não tem relação com a chave: repetia à mão a lista do contrato, que cresceu nas Stock-Count 70 e 71. Agora ele só confere que nenhum model sai no contrato; os nomes são do `test_architecture.py`. Rodado de novo o arquivo dele: verde.
> - **Casos 36 e 37** são um teste só, `test_as_it_goes_live`. Com a chave desligada nos arquivos que têm os dois lados, só ele falha, como deve: ele confere a constante de verdade.
> - **Navegador:** os 12 fluxos conferidos na pilha local, em 1280 px, e os de V8 também em 390 px. O V1 é na finalização, não na validação: a pergunta do dia fica em "Finalizar contagem".
> - **A decisão D segue em aberto** e não bloqueia esta spec: nenhuma das opções muda o código. O V12 mostrou o problema ("Vendas" maior que o CMV e "Não explicado" negativo) e a saída recomendada: cancelar e lançar de novo acerta os dois.

> **Pré-requisito fora da série:** a Sales 24 do Painel ("uma venda é uma porção", hoje na `feat/dashboard`) precisa estar na `develop` antes de religar. Sem ela, o esperado de pratos com mais de uma porção sai errado, contra a decisão 218. Ver o [roteiro](../../sales/ROTEIRO-IMPLEMENTACAO-VENDAS-E-CMV.md) §1.1.

---

## 1. Objetivo

Ligar a leitura das vendas depois que tudo o que daria número errado foi corrigido, acertar os testes e os documentos que dizem que ela está desligada, e verificar a série inteira no navegador.

## 2. Escopo

**Dentro do escopo:** a constante, os testes que afirmam o contrário, comentários do código, documentação e a verificação final.

**Fora do escopo**
- Tirar a constante: ela é o caminho de volta (ADR-003 §5).
- Qualquer regra nova. Defeito achado na verificação: corrigir na spec dona, com teste e nota de revisão.

## 3. Arquivos afetados

Conferidos no código em 2026-12-30.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/constants.py` | alterar | `SALES_COMPARISON_ENABLED = True` e o comentário |
| `backend/src/modules/stock_count/schemas/cmv.py`, `services/cmv.py`, `services/report.py` | alterar | Só os comentários e docstrings que dizem "off", "switched off" ou "147" |
| `backend/tests/modules/stock_count/test_cmv_cycles_api.py` | alterar | Caso 23, `test_sales_and_cmv_percent_stay_hidden`: continua passando, mas por outro motivo (dia não confirmado). Nome e docstring passam a dizer isso |
| `backend/tests/modules/stock_count/test_report_api.py`, `test_report_cycle.py` | alterar | §6.1 |
| `frontend/src/features/stock-count/` (`schemas/cmv.schema.ts`; `ReportConsumptionTable.test.ts` e `CountReportView.test.ts`) | alterar | Só os comentários que citam a leitura desligada ou a decisão 147. Nenhum código de tela muda |
| Documentos da §6.2 | alterar | — |

Antes de editar: `grep -rn "SALES_COMPARISON_ENABLED\|switched off\|decision 147\|(147)" backend/src backend/tests frontend/src`.

## 4. Contrato da API

Nenhuma mudança de formato. Os campos `sales`, `composition.sales`, `revenue`, `cmv_percent`, `sales_day`, `expected` e `sales_gaps` passam a ter valor.

**Ordem de publicação:** o frontend da série precisa estar no ar junto ou antes do backend. Os schemas toleram a falta dos campos novos (Sales 29 D5, Stock-Count 61 D6), então os dois saem no mesmo PR, sem passo manual além da migração.

## 5. Schemas

Nenhum.

## 6. Especificação técnica

### 6.1. Os quatro testes que afirmam o contrário

| Teste | Hoje | Depois |
|-------|------|--------|
| `test_report_api.py::test_the_first_count` | `sales_gaps == []` | `["no_previous_count"]` |
| `test_report_api.py::test_direct_use_without_sales` | `sales_gaps == []`; não julgado | Duas parciais no mesmo dia: `["empty_window"]`; continua não julgado, `expected` nulo |
| `test_report_api.py::test_direct_use_with_sales` | Vendas lançadas e nada comparado | `expected = "8.000"`, `expected_value` preenchido, julgado, com faixa. O período do lançamento é calculado com `suggested_sales_day` das duas medições: com datas de calendário, o teste mudaria de resultado conforme a hora em que roda |
| `test_report_cycle.py::test_sales_do_not_enter_the_report` | `(None, None, [])` | Vira `test_a_closing_without_a_confirmed_day_is_not_compared`: o insumo é o único da empresa, então as contagens são fechamentos, e a lacuna é `["sales_day_unconfirmed"]` |

Medido de novo em 2026-12-31, com a chave ligada: continuam sendo só estes 4. As specs novas do lote 2 não entraram na medição porque ainda não têm código. Depois de ligar, rodar a suíte inteira do backend: teste novo que quebre entra nesta tabela, com o motivo, antes de ser alterado.

Os testes da Stock-Count 60 que ligam a constante por `monkeypatch` continuam como estão. O caso 27 dela e o caso 21 da 59 (constante desligada) passam a desligá-la por `monkeypatch`: provam o caminho de volta.

### 6.2. Documentação

| Arquivo | O quê |
|---------|-------|
| `docs/stock-count/COMO-FUNCIONA.md` | §4 (relatório com vendas), §8 ("Sem vendas…": agora diz o motivo) e uma seção curta: dia de vendas, dias sem vendas, período repetido e quando o CMV % aparece |
| `docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md` | Nota de revisão nas decisões **131** e **135** e na **147** (encerrada: a leitura voltou), citando 205 a 228. As decisões **61** e **62** da baixa estão citadas pela 118 do mesmo arquivo: a nota entra nela |
| `docs/sales/ACORDO.md` | Nota nas decisões **24** (sobreposição bloqueia a leitura até confirmar) e **29** (valor opcional) |
| `docs/sales/ACORDO-VENDAS-E-CMV.md`, `adr/ADR-003-...md` | Situação: implementada, com a data |
| `docs/{sales,stock-count}/SUMMARY.md` e `CHANGELOG.md` | Entrega da série; saem as pendências "religar" e "ainda não alimentam o CMV", e "Vendas no CMV (desligado)" |
| `docs/dashboard/` (`VISAO-DE-NEGOCIO.md` decisão 20 e §11, `ARQUITETURA.md` §5, `PLANO-DOS-LOTES.md`, `SUMMARY.md`) | De "será religada no lote 2" para "religada", com a data |
| `specs/sales/ROTEIRO-IMPLEMENTACAO-VENDAS-E-CMV.md` | Situação do passo 9 e §1.1: a Sales 24 chega à `develop` junto com o Painel |
| `specs/sales/README.md` | A abertura ainda diz que o sistema "baixa os insumos": passa a dizer que as vendas só comparam. Situação das specs |
| `specs/README.md` | Linha do `sales` |
| `.agent/AGENT.md` §1 | `sales` ("vendas, só para análise") e `stock-count`, com as últimas specs |
| `.agent/CODEMAP.md` | A dependência de `stock-count` na tabela não cita `sales`, `production` nem `recipes`: conferir com `tests/test_architecture.py` e completar. O caminho `features/inventory/composables/useSalesStatus.ts` não existe mais: só as telas de Vendas leem `GET /sales/status`, então a frase sai |
| `rules/backend-architecture.md` | Conferir que o contrato do `sales` é o da Sales 28 |
| `docs/sales/README.md` | A linha "A leitura está desligada até a Stock-Count 62" sai. O arquivo é do time: propor o texto e esperar o aval |

### 6.3. Verificação no navegador

Com a skill `verify`, no banco local e com contas fictícias. São os fluxos V1 a V10 da §5 do [roteiro](../../sales/ROTEIRO-IMPLEMENTACAO-VENDAS-E-CMV.md), com estes ajustes para as telas de hoje:

| Fluxo | O que muda em relação ao roteiro |
|-------|----------------------------------|
| V2 | O aviso de "sem valor" aparece na página única de "Lançar vendas", não numa conferência à parte |
| V4 | O período repetido e "São vendas diferentes" ficam na mesma página e no detalhe do lançamento |
| V5 | O aviso do dia marcado fica na mesma página |
| V6 | Dois motivos a mais: "faturamento a confirmar" (produto sem valor num arquivo) e só dias sem vendas no ciclo. Cada um com a ação que resolve |
| V8 | O relatório tem gráficos e a aba "Ciclo": conferir "Vendas" na composição e o esperado por insumo |
| V11 (novo) | Prato de 4 porções: vender 1 espera um quarto da ficha no relatório da contagem |
| V12 (novo) | Um lançamento antigo gravado pela conta anterior, num ciclo com os dois dias confirmados, e o que a decisão D mandar fazer com ele |

As respostas do Painel com a chave ligada são conferidas por teste (Dashboard 02 a 06). As telas dele são do lote 3.

**Dados.** O caminho é o do [aprendizado de 2026-12-30](../../../docs/stock-count/learn/2026-12-30-closed-cycles-for-browser-checks.md): comprar com `received_at` no passado e mover o corte **antes** de validar. `backend/scripts/seed_cmv_cycles.py` monta ciclos pela API, mas todos com a hora de agora, e fechamentos do mesmo dia caem em `empty_window`. O script fica no scratchpad, não versionado. O dia de vendas se confirma pela tela.

### 6.4. Vendas já lançadas

Dois problemas diferentes, com soluções diferentes. **Nenhum se resolve por migração nem por mudança de dado gravado.**

**1. Faturamento multiplicado ou parcial** (acordo da remodelagem, fatos F2 e F3). Afeta o CMV %. O sistema não tem como detectar sozinho o valor multiplicado (decisão 237 de vendas).

**2. Consumo pela conta antiga.** Todo lançamento confirmado antes de o Painel ir ao ar usou `vendido × ficha ÷ rendimento`: em 2026-12-31, a `main` e a `develop` ainda não têm a Sales 24. Só erra em prato com mais de uma porção, ou com rendimento antigo diferente de 1. Afeta "Vendas", "Não explicado", o previsto e o esperado por insumo. **Não afeta** o CMV em R$, o faturamento nem o CMV %.

Num prato de 4 porções e rendimento 1, a venda antiga esperou os insumos de 4. Ela só está errada se a ficha era mesmo de 4 pratos: se o admin respondeu "Já são de 1 prato" (Tech-spec 28), a conta antiga estava certa.

**O que protege hoje:** ciclo só usa vendas quando o admin confirmou o dia de vendas nas **duas** contagens. Ciclo antigo sem dia confirmado continua sem CMV %, com o motivo. A exceção é o relatório de contagem **parcial**, que não pede confirmação e passa a mostrar o esperado com os lançamentos antigos.

**Decisão D (usuário, em aberto): o que fazer com o item 2.**

| Opção | O que acontece | Custo |
|-------|----------------|-------|
| **1. Começar do ciclo atual (recomendada)** | O admin confirma o dia de vendas só da última contagem completa em diante. Entre os lançamentos feitos desde ela, cancela e lança de novo os que têm prato de mais de uma porção | Poucos lançamentos. Os ciclos antigos seguem sem CMV % |
| 2. Relançar todo o histórico afetado | Os ciclos antigos também passam a ter "Vendas" pela conta nova | Muito trabalho, e o relançamento usa a ficha e o custo **de hoje**, não os do dia: troca um erro por outro |
| 3. Deixar como está | Nada a fazer | "Vendas" e "Não explicado" errados nos ciclos com esses pratos, sem nenhum aviso |

A recomendada não usa código novo. Nenhuma das três muda esta spec além do V12.

**O que o admin faz, e quando:**

| Quando | Tarefa |
|--------|--------|
| Antes da publicação | Em Vendas, comparar o faturamento de cada lançamento com o do relatório do caixa, começando pelos que caem depois da última contagem completa |
| Antes da publicação | Cancelar o que estiver multiplicado ou incompleto, com a justificativa |
| Antes da publicação | Anotar os pratos cuja ficha tem mais de uma porção e responder ao aviso "Esta ficha está com N porções" |
| Antes da publicação | Não confirmar o dia de vendas de contagens antigas |
| Depois da publicação | Lançar de novo os cancelados, respondendo se o "Valor" é por unidade ou total |
| Depois da publicação | Fazer o que a decisão D mandar com os lançamentos dos pratos anotados |
| Por último | Confirmar o dia de vendas da última contagem completa. O primeiro CMV % aparece quando a próxima contagem completa fechar o ciclo |

**Por que relançar só depois:** o lançamento feito antes da publicação ainda usa a conta antiga do consumo. Enquanto um cancelado não é relançado, o ciclo mostra "faltam vendas", nunca um número errado.

**Se alguma contagem antiga já tem o dia confirmado** (a tela existe desde a Stock-Count 61, e a confirmação se corrige, mas não se desfaz), o ciclo dela mostra o CMV % assim que as vendas voltarem. O admin confere também os lançamentos desse ciclo.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A constante fica | Desligar volta ao comportamento anterior sem migração nem publicação de código novo no frontend |
| D2 | Religar é a última spec e um commit próprio | Um `git revert` desse commit desliga a leitura sem desfazer o resto. O Painel continua funcionando, com `sales.status = "off"` |

## 8. Ajustes em outras specs

As notas de revisão da §8 de cada spec da série já devem ter sido aplicadas ao concluí-la. Aqui só se confere.

## 9. Critérios de aceite

- [x] O grupo A da remodelagem de vendas está na branch: um lançamento com faturamento a confirmar deixa o ciclo sem CMV %, com o motivo.
- [x] A Sales 24 do Painel está na branch: vender 1 de um prato de 4 porções espera um quarto da ficha (cumprido na `feat/dashboard`; provado por `test_sales_portions.py`).
- [x] `SALES_COMPARISON_ENABLED = True`, e a suíte inteira do backend verde com `TEST_DB=local uv run pytest`.
- [x] Os casos com a constante desligada continuam passando por `monkeypatch`.
- [x] `grep -rn "switched off\|while SALES_COMPARISON_ENABLED is off"` só acha o que descreve o desligamento por escolha.
- [x] `TEST_DB=local` com a chave desligada nos arquivos de teste do Painel e da Contagem que têm os dois lados: verdes, porque cada caso fixa a chave.
- [ ] A decisão D respondida (em aberto com o usuário; não bloqueia, Revisão 4). A lista de tarefas do admin está na §6.4.
- [x] Os 12 fluxos da verificação final com a evidência no relatório; o que não deu para verificar fica escrito, com o motivo.
- [x] CMV em R$ dos ciclos de teste igual antes e depois de ligar.
- [x] `python3 .agent/tools/check_harness.py` sem achados.

## 10. Casos de teste

Os quatro da §6.1 e mais dois em `backend/tests/modules/stock_count/test_cycle_sales_api.py`:

| # | Caso | Esperado |
|---|------|----------|
| 36 | Sem nenhum `monkeypatch`: dois fechamentos confirmados e a semana lançada | `cmv_percent` na lista, no ciclo e no relatório |
| 37 | O mesmo cenário com a constante desligada | Campos nulos, e `total`, parcelas e insumos idênticos aos do caso 36 |

Permissão, isolamento e estorno já estão nas specs 59 e 60 e rodam agora com a leitura ligada de verdade.
