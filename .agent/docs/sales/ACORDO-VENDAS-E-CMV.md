# Acordo — vendas de volta à contagem e ao CMV

_Última atualização: 2026-12-30 · Status: **fechado**. As recomendações [U] e as nove specs foram aprovadas pelo usuário em 2026-12-30, com a 222 corrigida e o P5 confirmado; os detalhes [P] seguem como nas specs aprovadas. **Implementado** e religado em 2026-12-31 (Stock-Count 62)._

> **Revisão 1 (2026-12-30), decidida pelo usuário:** (a) a **222** muda: o CMV % do período é calculado só com os ciclos de faturamento confiável, e a tela diz quantos entraram. Na versão anterior, um só ciclo sem faturamento confiável escondia a porcentagem do período; como a tela lista os últimos 12 meses, ela poderia ficar meses vazia. (b) **P5**: as telas novas seguem sem frame no Figma.

> **Revisão 2 (2026-12-30), numeração:** as specs de vendas desta série passam a ser **Sales 25 a 29**. A 23 e a 24 já existem na `feat/dashboard`, e a 24 dela ("uma venda é uma porção") é pré-requisito para religar ([roteiro](../../specs/sales/ROTEIRO-IMPLEMENTACAO-VENDAS-E-CMV.md) §1.1).

> **Revisão 3 (2026-12-31):** o [acordo da remodelagem](./ACORDO-REMODELAGEM-VENDAS.md) reforça a **218** (faturamento de parte dos produtos só vale depois de confirmado, 234) e a **228** (religar espera também o grupo A daquela série).

> **Situação (2026-12-31):** a leitura está ligada. O texto abaixo descreve o ponto de partida.

As vendas foram desligadas da contagem de propósito enquanto o módulo era remodelado (decisão 147 do [acordo da contagem e da etiqueta](../stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md)). A tela de vendas continua funcionando e gravando lançamentos, mas o CMV e o relatório da contagem não leem nada deles. Esta série corrige o que daria número errado e só então religa a leitura.

**Numeração:** começa na **205**, depois da 204 do [acordo da remodelagem](../stock-count/ACORDO-REMODELAGEM-CONTAGEM.md), porque a série revisa decisões da contagem. As decisões 1 a 36 do [acordo de vendas](./ACORDO.md) têm numeração própria e são citadas como "Vendas 24". **Origem:** `[U]` aprovada pelo usuário em 2026-12-30; `[P]` proposta do agente.

---

## 1. Contexto

### 1.1. Material lido

Acordos de vendas e da contagem, ADRs 002 a 004 da contagem, [ADR-001](./adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md) e [ADR-002](./adr/ADR-002-IMPORTACAO-DE-ARQUIVO-NO-SERVIDOR.md) de vendas, código dos módulos `sales` e `stock_count` (backend e frontend) no commit `45f0734e` da `develop`.

### 1.2. Fatos do código que moldaram as decisões

| # | Fato | Fonte |
|---|------|-------|
| F1 | A leitura das vendas está atrás de uma constante: `SALES_COMPARISON_ENABLED = False` | `backend/src/modules/stock_count/constants.py` |
| F2 | O CMV % usa como janela o dia operacional (vira às 4 h) do corte anterior mais um até o do corte final. O corte é a **finalização** do admin (204), não a medição | `services/cmv.py` (`_revenue`), `services/measurements.py` (`submit`) |
| F3 | O relatório da contagem usa outra regra: dia de calendário da **medição** de cada insumo | `services/report.py` (`_sales_window`) |
| F4 | Um movimento não lançado entre a medição e o corte aparece só na contagem seguinte (204). O dia de vendas correto é o da medição, não o do corte | [Acordo da remodelagem](../stock-count/ACORDO-REMODELAGEM-CONTAGEM.md), 204 |
| F5 | Um lançamento só conta se estiver inteiro dentro da janela. Dia sem lançamento é falta, e qualquer falta anula o faturamento | `modules/sales/services/expected.py` (`_read`) |
| F6 | O registro manual nunca grava faturamento (`revenue=None`), e um lançamento sem valor anula o faturamento da janela toda | `modules/sales/services/planning.py`, `expected.py` (`_revenue`) |
| F7 | Períodos sobrepostos só geram aviso ao lançar. Na leitura, os dois lançamentos somam, sem aviso | Vendas 24; `expected.py` |
| F8 | O esperado do relatório não segue a troca de unidade do insumo (o insumo novo substitui o antigo): o consumo gravado no antigo some | `services/report.py`; `services/lineage.py` já tem `spread` e `sum_quantities` |
| F9 | O CMV faz uma consulta de vendas por ciclo | `services/cmv.py` (`_cycle_outs`) |
| F10 | O lançamento nunca é editado, só estornado. `total_revenue` e `covered_revenue` são nulos juntos (`CHECK coverage_valid`). O faturamento é o do relatório inteiro, inclusive dos produtos em "Ignorar"; a cobertura diz quanto dele tem ficha | `modules/sales/database/model.py`, `services/planning.py` |
| F11 | Confirmar um lançamento já trava o contador da empresa (`next_code_number`), o que serializa as confirmações | `modules/sales/database/repository.py` |
| F12 | O cozinheiro recebe outro schema da contagem (`CookExecutionOut`), sem valores | `services/executions/reading.py` |

### 1.3. Medições feitas com a constante ligada (testes descartáveis, CMV fechado de R$ 300)

| Cenário | Resultado hoje | Certo |
|---------|----------------|-------|
| Conta e finaliza às 22 h; semanal do dia 2 ao 8 | 30% | 30% |
| Conta às 8 h, antes de abrir; semanal do 1 ao 7 | sem CMV % | 30% |
| Conta às 8 h; lançamentos diários do 1 ao 8 | R$ 3.500 e 8,57% | R$ 2.800 e 10,71% |
| Conta às 22 h, finaliza às 10 h do dia seguinte; diários do 1 ao 9 | R$ 4.200 e 7,14% | R$ 3.500 e 8,57% |
| Um dia com o restaurante fechado | sem CMV % | com CMV % |
| Um registro manual sem valor | sem CMV % e sem motivo | sem CMV %, com motivo |
| A mesma semana lançada duas vezes | R$ 2.000 e 15%, sem aviso | não calcular |
| Insumo que trocou de unidade | esperado 0 | esperado 20 |

Permissão e isolamento conferidos e corretos hoje: estoquista e cozinheiro recebem `403` no CMV, no relatório e em vendas; dado de uma empresa não aparece na outra. Só 4 testes da contagem quebram ao ligar a constante, todos afirmando que vendas está desligada. **Não verificado:** telas no navegador, dados de produção e lançamentos simultâneos.

---

## 2. Decisões

### 2.1. Dia de venda do fechamento

| # | Decisão | Origem | Revisa |
|---|---------|--------|--------|
| 205 | Cada fechamento grava o **último dia de vendas incluído**. O sistema sugere pela hora da medição, e o admin confirma ao finalizar | [U] | 62, 131 |
| 206 | O **CMV % e o relatório da contagem usam essa mesma data**. A janela de um ciclo vai do dia seguinte ao último dia incluído no fechamento anterior até o último dia incluído no fechamento final | [U] | 62, 131 |
| 207 | **Sugestão:** usa a medição mais recente da contagem. Medição de 4 h até antes de 12 h → dia operacional **anterior** (contou antes de abrir); nos demais horários → o próprio dia operacional, que vira às 4 h (131). Se as medições caem em sugestões diferentes, a tela avisa que a contagem atravessou dias | [P] | — |
| 208 | **Limites:** o dia confirmado vai de um dia antes do dia operacional da primeira medição até o dia operacional da finalização. Fora disso, `422 SALES_DAY_INVALID` | [P] | — |
| 209 | **Sem confirmação, sem CMV %.** O fechamento sem dia confirmado, inclusive os que já existem, mostra o motivo "dia de vendas não confirmado". O dia sugerido nunca entra na conta sozinho. A finalização não é impedida por isso | [P], decorre da 218 | — |
| 210 | O admin pode **confirmar ou corrigir o dia depois**, inclusive de fechamento antigo ou já validado. Fica na trilha da contagem, com autor, data, valor anterior e valor novo. O CMV em R$ não muda: só o faturamento comparado | [P] | — |
| 211 | Recontagem e nova finalização **mantêm** o dia confirmado, salvo se o admin informar outro. Contagem tardia de um fechamento usa o dia do fechamento para o ciclo. Contagem parcial não tem dia confirmado: o relatório dela usa a regra da 207 em cada insumo, inclusive quando o ponto anterior é parcial | [P] | — |

### 2.2. Cobertura do período

| # | Decisão | Origem | Revisa |
|---|---------|--------|--------|
| 212 | **Dia sem vendas:** só o admin marca, com autor e data gravados. O dia marcado conta como coberto, com faturamento zero | [U] | 61 |
| 213 | O sistema **recusa a marcação se já houver venda no dia**, isto é, se um lançamento confirmado e não estornado cobre o dia: `409 DAY_HAS_SALES` | [U] | — |
| 214 | Confirmar um lançamento que cobre um dia marcado **desfaz a marcação** na mesma transação, com aviso na conferência. Se esse lançamento for estornado, o dia volta a faltar e precisa ser marcado de novo. Desmarcar à mão também é do admin, e o registro da marcação desfeita é mantido com autor e data | [P] | — |
| 215 | Só dias já terminados ou o dia operacional de hoje podem ser marcados, até 366 dias atrás. Marcação e confirmação simultâneas são serializadas por empresa: nunca sobra um dia marcado com venda confirmada | [P], a serialização decorre da 220 | — |
| 216 | **Período repetido:** enquanto houver lançamentos confirmados com dias em comum, o CMV % e o esperado do ciclo **não são calculados**, até o admin confirmar que são vendas diferentes ou estornar um deles | [U] o CMV %; [P] o esperado | Vendas 24 |
| 217 | A confirmação vale para o **par** de lançamentos, com autor e data. O servidor só aceita pares da empresa, confirmados e de fato sobrepostos. Ela pode ser feita na conferência, sobre os lançamentos que o admin viu, ou depois, no detalhe do lançamento. Um par que surgiu entre a conferência e a confirmação continua pendente. A sobreposição continua **sem impedir o lançamento** | [P] | Vendas 24 |

### 2.3. Faturamento e número na tela

| # | Decisão | Origem | Revisa |
|---|---------|--------|--------|
| 218 | **Nunca mostrar número duvidoso.** Sem faturamento confiável, a tela mostra o motivo no lugar do CMV %. Com ele, mostra também quanto do faturamento tem ficha | [U] | 135 |
| 219 | **Valor no registro manual:** campo opcional, com o total vendido no período. Sem ele, o CMV % não aparece e a tela diz o motivo. O **esperado** continua valendo, porque só depende das quantidades | [U] o campo e o motivo; [P] o total por registro e o esperado | Vendas 29 |
| 220 | **Testes obrigatórios** em toda spec de backend da série: permissão, isolamento entre empresas, estorno e lançamentos simultâneos, no que se aplicar | [U] | — |
| 221 | Produto sem ficha ou em "Ignorar" **não anula** o CMV %: o faturamento é real e o CMV também. Ele afeta só o esperado, e por isso a porcentagem coberta fica ao lado | [P] | — |
| 222 | **(corrigido)** O CMV % do **período** consultado usa só os ciclos fechados com faturamento confiável, **os mesmos** no CMV e no faturamento, e a tela diz "calculado com N de M ciclos". É a soma do CMV deles sobre a soma do faturamento deles, nunca a média das porcentagens. Sem nenhum ciclo confiável, não há porcentagem | [U] | — |

### 2.4. Cálculo e alcance

| # | Decisão | Origem | Revisa |
|---|---------|--------|--------|
| 223 | **Vendas continuam só como análise:** não baixam estoque e não mudam o CMV em R$ | [U] | Mantém 118 (Sales 20) |
| 224 | "Vendas" entra na composição do CMV: valor esperado gravado em cada lançamento, só dos insumos brutos que contam no CMV do ciclo. O **não explicado** passa a ser bruto contado − bruto produzido − esperado das vendas. A soma da composição continua igual ao CMV, e o não explicado pode ficar negativo | [P] | — |
| 225 | O esperado **segue a troca de unidade** do insumo: o que foi gravado no antigo soma no novo, convertido | [P], correção de defeito (F8) | — |
| 226 | O CMV lê as vendas de **todos os ciclos numa consulta só** | [P], correção de desempenho (F9) | — |
| 227 | Faturamento, CMV %, esperado e marcações são **só do admin**. Nenhum campo desta série vai ao cozinheiro nem ao estoquista. A empresa vem sempre do `SecurityContext` | [P], mantém o que já vale | Mantém Vendas 33 |
| 228 | **Ordem:** regras e migração no backend, API, telas e, por último, religar. A constante só muda na última spec | [U] | 147, ao concluir |

---

## 3. Consequências

- **Rotina do admin:** ao finalizar um fechamento, confirma um dia já preenchido. Para ter CMV %, precisa de vendas (ou dia marcado) em todos os dias do ciclo e do dia confirmado nos **dois** fechamentos do ciclo.
- **Relatório semanal do caixa que atravessa um fechamento** continua sem CMV %, porque não há como dividir o arquivo entre dois ciclos. A tela diz isso e orienta a lançar por período que termine no dia do fechamento.
- **Histórico:** o CMV % não aparece sozinho no passado. O admin confirma o dia dos fechamentos antigos que quiser analisar. Registro manual antigo sem valor não é editado: cancela e registra de novo.
- **Dados:** duas tabelas novas em `sales` (dias sem vendas e pares confirmados), uma coluna nova em `stock_count_executions`. Nenhum dado existente é alterado.
- **Contagem e estoque:** baixa, validação, estorno e CMV em R$ não mudam.
- **ADR:** a mudança de premissa (o dia de venda deixa de ser deduzido do corte) está na [ADR-003](./adr/ADR-003-DIA-DE-VENDAS-DO-FECHAMENTO.md).

## 4. Endpoints e códigos de erro (preliminar)

As specs fixam os corpos. Tudo com `AdminContext`.

| Método e rota | Efeito | Decisões |
|---------------|--------|----------|
| `POST /sales/postings` e `/preview` | Ganham `revenue` opcional (só no manual), os pares confirmados e o aviso de dia marcado | 214, 217, 219 |
| `GET /sales/closed-days?start&end` · `POST /sales/closed-days` · `DELETE /sales/closed-days/{day}` | Lista, marca e desmarca dias sem vendas | 212 a 215 |
| `POST /sales/postings/{posting_id}/overlap-confirmation` | Confirma que são vendas diferentes | 216, 217 |
| `POST /stock-count/executions/{execution_id}/submit` | Corpo opcional com o último dia de vendas | 205, 208, 209 |
| `PATCH /stock-count/executions/{execution_id}/sales-day` (era `PUT` na versão preliminar; o [contrato da API](../../rules/api-contract.md) §2 não usa `PUT`) | Confirma ou corrige depois | 210 |
| `GET /stock-count/cmv` (e ciclo) e relatório da contagem | Janela, faturamento, CMV %, cobertura, motivos e esperado | 206, 218, 221, 222, 224 |

| Código | Quando |
|--------|--------|
| `409 DAY_HAS_SALES` | Marcar dia coberto por lançamento confirmado |
| `422 SALES_DAY_INVALID` | Dia fora dos limites da 208, ou contagem que não é fechamento |
| `422 CLOSED_DAYS_INVALID` / `404 CLOSED_DAY_NOT_FOUND` | Dia fora dos limites da 215 / desmarcar dia não marcado (Sales 26) |
| `422 OVERLAP_INVALID` | Confirmar par sem dia em comum (Sales 27) |
| `404` / `403` | Recurso de outra empresa ou inexistente / papel sem permissão |

**Motivos na tela no lugar do CMV %:** dia de vendas não confirmado; dias sem lançamento (com a lista); lançamento que atravessa o fechamento; período repetido a confirmar (com os códigos); registro sem valor (com os códigos); nenhum dia de venda entre os fechamentos. Textos exatos na spec de frontend.

## 5. Mapeamento das specs

Specs escritas em 2026-12-30. Uma branch para a série (`feat/sales-cmv`), um commit por spec. Ordem, cuidados e verificação final no [roteiro](../../specs/sales/ROTEIRO-IMPLEMENTACAO-VENDAS-E-CMV.md).

| Ordem | Spec | Camada | Conteúdo | Decisões | Depende de |
|-------|------|--------|----------|----------|------------|
| 1 | [Sales 25](../../specs/sales/completed/SPEC-25-MANUAL-REVENUE-SALES.md) | Backend | Valor opcional no registro manual | 219 | — |
| 2 | [Sales 26](../../specs/sales/completed/SPEC-26-CLOSED-DAYS-SALES.md) | Backend + migração | Dias sem vendas | 212 a 215 | — |
| 3 | [Sales 27](../../specs/sales/completed/SPEC-27-OVERLAP-CONFIRMATION-SALES.md) | Backend + migração | Confirmação de período repetido | 216, 217 | Sales 26 (cadeia de migração) |
| 4 | [Sales 28](../../specs/sales/completed/SPEC-28-WINDOW-SUMMARY-SALES.md) | Backend | Leitura única das vendas para a contagem: motivos, cobertura, faturamento e valor esperado de várias janelas numa consulta | 216, 218, 219, 221, 226 | Sales 25, 26, 27 |
| 5 | [Stock-Count 59](../../specs/stock-count/completed/SPEC-59-LAST-SALES-DAY-STOCK-COUNT.md) | Backend + migração | Último dia de vendas no fechamento | 205, 207 a 211 | Sales 27 (cadeia de migração) |
| 6 | [Stock-Count 60](../../specs/stock-count/completed/SPEC-60-SALES-IN-CMV-REPORT-STOCK-COUNT.md) | Backend | CMV % e relatório com a mesma data, vendas na composição, troca de unidade | 206, 211, 218, 221, 222, 224 a 226 | Sales 28, Stock-Count 59 |
| 7 | [Sales 29](../../specs/sales/completed/SPEC-29-FRONT-REVENUE-CLOSED-DAYS-OVERLAP-SALES.md) | Frontend | Valor no manual, dias sem vendas, período repetido | 212 a 219 | Sales 25, 26, 27 |
| 8 | [Stock-Count 61](../../specs/stock-count/completed/SPEC-61-FRONT-SALES-DAY-CMV-STOCK-COUNT.md) | Frontend | Dia de vendas na finalização e depois; faturamento, CMV %, motivos e esperado, escondidos enquanto a leitura estiver desligada | 205 a 211, 218, 221, 222, 224 | Stock-Count 60 |
| 9 | [Stock-Count 62](../../specs/stock-count/completed/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md) | Backend + docs | Religar: constante, os 4 testes que afirmam o contrário, documentação, verificação no navegador | 228 | todas |

A Stock-Count 62 também corrige os textos que ainda dizem que a venda baixa estoque: `docs/sales/README.md` (é do time: propor), `specs/sales/README.md`, a referência a `useSalesStatus.ts` no `CODEMAP.md` e a linha do módulo no `AGENT.md` §1.

## 6. Pontos pendentes

Nada impede escrever as specs. Os itens [P] seguem a recomendação, salvo resposta contrária do usuário. Os que mais mudam o uso:

| # | Ponto | Recomendação |
|---|-------|--------------|
| P1 | 207: horário que separa "contou antes de abrir" de "contou depois de fechar" | 12 h. Restaurante que abre para o café da manhã corrige o dia ao confirmar |
| P2 | 209: finalizar sem confirmar o dia | Permitir; o CMV % fica pendente. Impedir travaria a contagem por um dado de análise |
| P3 | 224: mostrar "Vendas" na composição do CMV | Sim. O não explicado passa a ser só o que nem produção nem venda explicam |
| P4 | 214: lançar venda num dia marcado como sem vendas | Aceitar o lançamento e desfazer a marcação, com aviso. A venda é o dado mais forte |
| P5 | Telas novas sem frame no Figma | Dispensar o design e reaproveitar os componentes existentes, como na remodelagem (203). **Confirmado pelo usuário em 2026-12-30** |

## 7. Fora do escopo (registrado)

- Painel do admin com vendas e CMV: série própria, depois desta.
- CMV teórico completo pelas fichas (quanto deveria custar o que foi vendido, descendo às sub-receitas).
- Marcar um ciclo como "revisado" quando uma venda é lançada ou estornada depois do fechamento.
- Integração direta com o caixa e divisão de um relatório entre dois ciclos.
