# Acordo — dashboard

_Última atualização: 2026-12-07 (respostas da rodada de specs de tela, decisões 125 a 137, §O; painel sem filtro de período e respostas da Dashboard 01, decisões 102 a 124, §N; revisão pela ADR-003 da `feat/count-and-label` e período por ciclo fechado, decisões 79 a 92, §M; a revisão de 05/12, decisões 64 a 78, segue valendo onde a §M não a revê) · Status: fechado para o backend (decisões leves da §2-G confirmadas pelo usuário em 2026-12-03, gráficos em SVG próprio mantidos), revisto em 2026-12-04 contra a `feat/count-and-label` (decisões 54 a 58) e com o gráfico do CMV redesenhado e aprovado (decisões 59 a 62) e o período da contagem decidido (63 a 67) e os textos alinhados aos frames (68), o "Estoque no fim" só em período que termina em contagem (69) o estado da primeira contagem (70), a comparação do período em andamento (71) a aba de perdas (72) e a faixa de avisos com os selos de tempo, aprovados no frame GI3 (73 e 74), e a faixa fica só com os cinco avisos do desenho (75); as 30 specs da §5 foram aceitas pelo usuário em 2026-12-05; a implementação começa sobre a `feat/count-and-label`, já mergeada na `feat/dashboard` (76, revê a 38)_

## 1. Contexto

### 1.1. Material lido

- Documento do usuário "RistoApp • Dashboard de estoque: decisões de produto e próximos passos" (2026-12-03), fora do repositório.
- Frame do painel no Figma (`1307:3821`), que orienta disposição, proporções e hierarquia. Os números e os textos dele não valem como regra.
- Branch `feat/count-and-label`, commit `8874942`.
- Revisão de 2026-12-03 (depois do preview): `origin/feat/count-and-label` na ponta `6c705a1`, com as séries da contagem e da etiqueta (Stock-Count 15 a 18, 23, 25, 27 e 28; Inventory 28 a 36; Sales 20; Production 20) já concluídas no backend, ainda fora da `develop`.
- `figma/LINKS.md`: frames aprovados e revisões pedidas pelo usuário nas rodadas de preview.

### 1.2. Fatos do sistema que moldaram as decisões

| # | Fato | Fonte |
|---|------|-------|
| F1 | ~~A série da contagem está incompleta (estorno e relatório não escritos).~~ **Revisto em 2026-12-03:** a validação grava no livro, e o estorno (Stock-Count 17), o relatório e o CMV da semana (18), o CMV por período (23) e as perdas declaradas vistas pela contagem (27) estão concluídos no backend da `feat/count-and-label`, ainda fora da `develop` | Specs concluídas em `origin/feat/count-and-label`, `.agent/specs/stock-count/README.md` |
| F2 | A venda não baixa estoque: grava o consumo esperado pela ficha do dia, com o custo daquele momento | Sales 20, `sales/database/model.py` (`SalePostingLine`) |
| F3 | Um lançamento só conta numa janela quando o período inteiro dele cabe nela. Dia sem lançamento deixa a janela sem comparação | `sales/services/expected.py` |
| F4 | A ficha classifica o CMV% em Rentável (< 28), Equilibrado (28 a 35) e Alerta (> 35) | `recipes/constants.py`, `recipes/costing.py` (`health_of`) |
| F5 | CMV% da ficha = custo de insumos por porção ÷ preço. Lucro líquido unitário = preço − custo consolidado por porção (insumos, mão de obra, adicionais e taxas) | `recipes/costing.py` (`final_dish_financials`) |
| F6 | A ficha guarda só o `is_active` atual, sem histórico | `recipes/database/model.py` |
| F7 | O bruto só baixa na contagem: a diferença contada inclui o consumo normal, e a acuracidade deu lugar ao "não explicado" | ADR-002 do `stock-count`, decisão 29 revista; 114, 116 e 118 |
| F8 | A tela de resultado da contagem mantém a acuracidade (R14) | `stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md` |
| F9 | Rendimento baixo é desvio abaixo de −20% sobre o planejado | `production/constants.py`, `production/services/closing.py` |
| F10 | Não há fornecedor em nenhum model, e `purchasing` é uma tela provisória | models do backend, `features/purchasing` |
| F11 | A perda declarada não grava linha no livro e não guarda custo. A lista dela já mostra ao admin um valor estimado pelo custo médio de agora. A tabela ainda não está na `develop` nem na `main`. **Conferido em 2026-12-03:** `StockDeclaredLoss` na `feat/count-and-label` não tem coluna de custo (a decisão 36 pede migração). **Desde a Inventory 39 (2026-12-05):** a coluna `unit_cost` existe e guarda o custo da declaração | `inventory/database/model.py` (`StockDeclaredLoss`), `inventory/services/declared_losses.py` (`_outs`), Inventory 29 e 35 |
| F12 | O período de Movimentações filtra pela data do lançamento, não pela data do fato | Inventory 29 §4, `inventory/database/repository.py` |
| F13 | A rota do Painel não tem `roles`: todos os papéis a abrem, e ela é a home. O cozinheiro não vê números de estoque | `features/dashboard/route.ts`, decisão 122 das contagens |
| F14 | Lotes só filtra Válido, Vencendo (< 24 h), Vencido e Esgotado, sem guardar na URL. Estoque não filtra saldo sem custo. O filtro `below_minimum` do Estoque inclui os zerados (`out_of_stock` + `critical` + `low`) | `inventory/schemas/lots.py`, `inventory/schemas/items.py` |
| F15 | `GET /stock-count/cmv?start&end` (admin) já devolve o CMV por dia operacional com selo exato, rateado ou estimado, `inexact_days`, `inexact_value`, `revenue` e `cmv_percent`. O dia vira às 4 h. Período de até 366 dias, sem terminar depois de hoje (`CMV_PERIOD_INVALID`) | Stock-Count 23 §4 e §5 (`feat/count-and-label`) |
| F16 | `GET /stock-count/executions/{id}/report` (admin) devolve, por insumo, o não explicado em R$, a banda e `judged`, mais o `WeekCmvOut` e `last_complete_count_at` na Visão Geral | Stock-Count 18 §4 e §5 (`feat/count-and-label`) |
| F17 | O `stock_count/public.py` está **vazio** ("nenhum módulo o consome"): o painel precisa de um contrato novo para ler a contagem. **Desde a Stock-Count 29 (2026-12-05):** o contrato existe | `backend/src/modules/stock_count/public.py` (`feat/count-and-label`) |
| F18 | O livro-razão grava `effective_at` (data do fato); `get_daily_ledger_totals` e `get_period_ledger_totals` leem os totais por dia e por tipo, **sem** a compra e o saldo inicial. `GET /inventory/movements` filtra o período pela data do lançamento (decisão 30 segue pendente) | Inventory 28, 29 §4 e Stock-Count 18 e 23 (`feat/count-and-label`) |
| F19 | `sales/public.py` expõe `get_sales_period` (faturamento e esperado por dia, com `single_day`) e `get_expected_consumption`. Não há leitura de "já lançou venda", de ranking por prato nem de vendas atrasadas | Sales 20 (`feat/count-and-label`) |
| F20 | `production/public.py` expõe `get_completed_order_costs` e `get_item_estimates`. Não há leitura do rendimento por período, e a lista de Produções filtra o período pela abertura e não filtra rendimento baixo (`OrdersQuery`) | Production 20 (`feat/count-and-label`) |
| F21 | `recipes/public.py` expõe custos teóricos, categorias e uso do insumo, **não** o CMV% e o lucro por ficha (`final_dish_financials` e `health_of` ficam em `recipes/costing.py`) | `recipes/public.py`, `recipes/costing.py` |
| F22 | Cada módulo só lê o outro pelo `public.py`, e o `tests/test_architecture.py` falha na violação | `rules/backend-architecture.md` §4 |
| F23 | As vendas serão provavelmente lançadas uma vez por semana. O CMV Teórico só existe por dia em lançamento de um dia | Informado pelo usuário em 2026-12-04; `sales/services/expected.py` (`get_sales_period`) |
| F24 | O relatório da contagem soma o "Não explicado" **com sinal**: a sobra abate a falta | `features/stock-count/components/ReportSummaryCards.vue` (`feat/count-and-label`, `f3d3cdf`) |
| F25 | O filtro por tipo de `GET /inventory/movements` olha o tipo da própria linha: o estorno de uma compra é do tipo `reversal` e fica fora de `movement_type=purchase`. Os cards do topo de Movimentações dizem "no mês" com qualquer período | `inventory/database/repository.py` (`list_ledger`), `features/movements/components/MovementsSummaryCards.vue` (`feat/count-and-label`) |
| F28 | O corte da contagem é o instante do **primeiro envio** (`cut_at`); a recontagem não o move. O envio não pede nada. O dia do corte vira às 4 h no CMV por período, e à meia-noite na janela de vendas do relatório da contagem | `stock_count/services/measurements.py`, `cmv.py`, `report.py` (`feat/count-and-label`) |
| F27 | `get_period_cmv` devolve, em `windows[]`, o CMV inteiro de cada intervalo fechado que toca o período (mesmo o que começa antes dele) e, em `days[]`, os dias estimados depois do último corte | `stock_count/services/cmv.py` (`feat/count-and-label`) |
| F26 | Há uma fila "Validade a revisar", só do admin: leituras de etiqueta cujo aviso de validade ainda não foi visto | `inventory/public.py` (`list_expiry_alerts`), `production/routers/orders.py` (`/expiry-alerts`), `features/production/views/ProductionView.vue` (`feat/count-and-label`) |

## 2. Decisões

### A. Abertura, período e visão financeira

1. O painel responde: custo do consumo no último período medido, estoque de hoje e insumos ou lotes que pedem atenção. Funciona sem vendas lançadas.
2. O painel abre no último intervalo exato entre duas contagens completas validadas. O seletor atua nos indicadores de período e no gráfico; estoque e alertas mostram a posição atual, com data própria. _(a evolução do CMV por contagem fica fora do seletor, 61)_
3. Quatro cards: CMV do período (R$, datas e selo de precisão; % só com faturamento positivo e comparável), valor do estoque no fim do período (posição histórica no corte; sem ela, informar), compras recebidas (data de recebimento, considerando estornos) e perdas declaradas (declarações válidas com custo; avisar quando parte não tem valor). _(selo e cor revistos pelas 40 e 41)_
4. Variação só contra o intervalo anterior equivalente. Verde e vermelho só quando a leitura é favorável ou desfavorável com justificativa. Base anterior zero: diferença em R$. Histórico ausente, incompleto ou estimado: sem comparação. _(revista pela 41)_
5. Gráfico "CMV apurado × CMV ideal pelas vendas". Apurado pelas movimentações na data do fato; ideal pelo vendido, com o custo daquelas vendas. Abre em R$; % exige receita positiva e cobertura compatível. _(nomes revistos pela 39; gráfico substituído pelas 59 e 61)_
6. Precisão: **Exato** entre cortes validados, **Rateado** na parte de um intervalo fechado, **Estimado** depois do último corte (com base fechada suficiente). Só com a primeira contagem completa: mostrar a data do corte e esperar a próxima. _(selo só em rateado ou estimado, 40)_
7. Card "Diferença entre CMVs" = apurado − ideal (em % do mesmo faturamento, em pontos percentuais). Vendas parciais ou ausentes: sem diferença global, com o motivo. _(nomes pela 39; quem nunca lançou venda não vê o card, 42; o card virou parte do card do período, 59 e 60)_
8. A faixa amarela de cobrança de vendas sai. Entra um card informativo sobre o benefício de importar vendas, com a ação "Consultar vendas" (texto e posição fecham no design). _(revista pela 43)_
9. Card "Perdas declaradas por causa", mesma base do card do topo, causas do acordo da contagem, atalho para a aba "Perdas declaradas" no mesmo período (decisão 32). Descarte de lote de semi-preparado fica fora.

### B. Valor e saúde do estoque

10. Rosca por categoria à esquerda, com o valor registrado atual no centro; a categoria abre o Estoque filtrado. Saldo positivo sem custo: mostrar o valor conhecido e a cobertura. Data e hora da posição e data da última contagem completa.
11. "Estoque abaixo do mínimo" com os zerados incluídos e explícitos; cada número abre exatamente a mesma população. _(divisão em duas partes pela 45)_
12. "Riscos de vencimento" em lotes com saldo: Vencidos, até 3 dias (inclui hoje) e de 4 a 7 dias, pelo dia local do restaurante. Aviso condicional de semi-preparado com saldo sem lote. _(faixas revistas pela 44)_

### C. Vendas e cardápio (2026-12-03)

13. A seção mantém os dois cards, cada um com a sua referência de tempo: "Desempenho de vendas" segue o período; "CMV unitário do cardápio" é a **Ficha atual** e não segue o seletor. _(revista pela 42 para quem nunca lançou venda)_
14. O CMV unitário usa a classificação da ficha (F4), com os mesmos rótulos e cores. Legenda: até 28% · 28–35% · acima de 35%.
15. O ranking lista só pratos com venda maior que zero. Com cobertura integral, uma linha "N fichas ativas sem venda no período".
16. O ranking usa a regra de janela de F3. Lançamento que cruza a borda fica fora e o card avisa a cobertura parcial.
17. O ranking agrupa pela ficha ou pelo insumo pareado; produtos ignorados no pareamento ficam fora. Revenda entra, na categoria "Revenda".
18. O filtro usa as categorias de ficha, com "Todas" como padrão.
19. O CMV unitário lista fichas finais ativas com preço, do maior CMV% para o menor, os 5 primeiros, com atalho para as fichas. CMV% igual ao da ficha (F5). Revenda fica fora (não tem preço de venda). Contador discreto "N fichas sem preço".
20. A tabela é Prato · Custo · Preço · Lucro · CMV%, por porção. O lucro é o "Lucro líquido unitário" da ficha (F5), **sem nota explicativa** **(corrigido)**: o usuário entende o que é esse lucro.

### D. Produção e contagens (2026-12-03)

21. "Confiabilidade do estoque" destaca o **não explicado** em R$ (consumo medido que produções, vendas e perdas declaradas não explicam), com a cobertura ("N de M insumos com comparação") e os 3 insumos de maior valor. Substitui a acuracidade do desenho. Depende do relatório por contagem (P2).
22. O card usa a **última contagem completa** validada, fora do seletor, com a data. Enquanto não houver nenhuma completa, usa a última validada, marcada "parcial: faltam N insumos". Contagem estornada sai do cálculo e o card volta para a anterior. **(corrigido em 2026-12-05, decisão 65)** Antes era a última validada, parcial ou completa.
23. "Faltas estimadas" sai do painel; "Sobras encontradas" em R$ fica como número secundário. Sem vendas, o insumo de uso direto aparece como "sem vendas para comparar" e não entra no valor.
24. "Desvio de rendimento": o contador usa o selo atual de rendimento baixo (abaixo de −20%), como "N de M ordens com rendimento baixo". A lista mostra as 4 receitas com pior desvio médio, mesmo acima de −20%. _(revista pela 46: sem lista de receitas)_
25. O rendimento segue o seletor e considera só ordens concluídas (a perda das canceladas já está em "Perdas declaradas"). Desvio por receita ponderado pelo volume: (total obtido − total planejado) ÷ total planejado. Só percentual, sem R$, com atalho para Produções. _(revista pela 46: sem desvio médio por receita)_

### E. Compras e pendências (2026-12-03)

26. A seção se chama "Compras e Pendências".
27. No lugar dos fornecedores, "Maiores compras do período": os 5 insumos com maior valor recebido, com a mesma base do card "Compras recebidas" (data de recebimento, descontando estornos) e atalho para Movimentações no mesmo período.
28. O card "Pendências" mostra só o que pede ação: contagens aguardando validação, contagens atrasadas, vendas atrasadas ("lançadas até DD/MM", pelo ritmo configurado em Vendas) e insumos com saldo sem custo. Reflete hoje, fora do seletor. Pendência zerada some; sem nenhuma, "Nenhuma pendência". Quem nunca lançou venda não vê a de vendas.

### F. Acesso, datas e ajustes da revisão (2026-12-03)

29. O Painel é só do admin. O estoquista começa no Estoque e o cozinheiro em Produções.
30. Movimentações passa a filtrar o período pela **data do fato**, para o clique do painel bater com o card.
31. Períodos do seletor: "Último intervalo entre contagens" (padrão), Dia, Semana, Quinzena, Mês e Datas livres, pelas regras das decisões 131 e 132 das contagens (dia vira às 4 h). Substitui os atalhos do desenho. _(rótulo "Datas livres" vira "Personalizado", 48)_
32. "Ver perdas declaradas" abre a aba "Perdas declaradas" de Movimentações, porque a declaração não gera movimentação.
~~33. Lotes e Validade ganha os filtros "até 3 dias" e "4 a 7 dias".~~ Substituída pela 44: a faixa "4 a 7 dias" saiu, e o único filtro novo de Lotes é "2 a 3 dias".
34. Estoque ganha o filtro "saldo sem custo".
35. Os cliques no CMV apurado abrem o relatório da contagem.

36. A perda declarada **grava o custo por unidade no momento da declaração** **(corrigido)**. Corrigir a quantidade ou a unidade recalcula o total com o mesmo custo; insumo sem custo na hora fica sem valor, e o card avisa quantas estão assim. O card, a divisão por causa e a aba "Perdas declaradas" leem o mesmo valor, no lugar da estimativa pelo custo de agora (revê a Inventory 29). Aceito: um custo errado na hora fica gravado; o caminho é cancelar e declarar de novo. As perdas já gravadas recebem o custo do momento em que foram gravadas, tirado do livro (confirmado pelo usuário em 2026-12-05).

### G. Arquitetura, dependência e revisões do design (2026-12-03)

Decisões 37 e 38 foram escolhidas pelo usuário entre três opções (recomendação A nas duas). As de 39 a 52 vêm do preview aprovado no Figma (`figma/LINKS.md`) e **revisam** as decisões citadas; as 49 a 52 e as marcadas **(leve)** eram recomendações do agente e foram **confirmadas pelo usuário em bloco em 2026-12-03**, com os gráficos em SVG próprio, sem biblioteca (51).

37. **Módulo `dashboard` no backend, uma rota por seção.** Novo módulo `backend/src/modules/dashboard`, só leitura e só admin (`403 FORBIDDEN_ROLE` para os demais). Cada seção do painel tem a própria rota e falha sozinha. O módulo lê os outros **só pelo `public.py`** (F22); o que ainda não existe ali ganha uma spec curta de contrato no módulo dono (F17, F19 a F21). Respostas sem cache (`NO_STORE_PREFIXES`).
38. ~~**A implementação só começa depois que a `feat/count-and-label` entrar na `develop`.**~~ _(substituída pela 76)_ As specs são escritas agora, lendo o código de `origin/feat/count-and-label`; a `feat/dashboard` recebe a `develop` e o PR do dashboard sai sem a contagem.
39. **Nomes dos CMVs** (revê os textos de 5 e 7): "apurado" vira **CMV Real** e "ideal" vira **CMV Teórico**. O card do topo continua "CMV do período". Gráfico "CMV REAL × TEÓRICO", subtítulo "Real: o que saiu do estoque. Teórico: o que as vendas pediam.". Diferença: "CMV real − CMV teórico".
40. **Selo de precisão só em período rateado ou estimado** (revê 3 e 6). Período exato não tem selo, nem no cabeçalho. A primeira contagem completa segue a decisão 6 (data do corte e espera).
41. **Cards do topo** (revê 3 e 4): título, valor e **uma** linha de comparação, com seta e **percentual** da variação contra o intervalo anterior equivalente (a diferença em R$ só volta com base anterior zero). A cor diz se a leitura é favorável ou desfavorável; estoque e compras ficam neutros. No CMV, a seta é do valor em R$ e a cor vem do percentual das vendas contra o intervalo anterior. **(leve)** Sem faturamento comparável, o CMV fica neutro. As datas ficam só na barra de período ("vs. 16 a 22/11").
42. **Quem nunca lançou venda não vê os blocos de venda** (revê 7 e 13 e o mapa): saem o card "Diferença entre CMVs", a linha do Teórico e "Desempenho de vendas"; o gráfico vira "CMV REAL"; o "CMV unitário do cardápio" ocupa a linha inteira (seção "Cardápio"); "Pendências" não traz "Vendas atrasadas"; a confiabilidade avisa os insumos de uso direto sem comparação. Quem usa vendas, mas não lançou no período, mantém os cards com o motivo. **(leve)** "Já lançou venda" = ao menos um lançamento válido, em qualquer data; cancelado ou estornado não conta.
43. **Card informativo de vendas** (revê 8): aparece **só para quem nunca lançou venda**, com a ação "Consultar vendas". Sai das telas de quem já lançou.
44. **Riscos de vencimento** (revê 12; substitui 33): faixas sem sobreposição **Vencidos**, **Em 24 horas** e **2 a 3 dias**; o selo "a vencer" soma as duas últimas; "4 a 7 dias" saiu. "24 horas" conta por hora; "2 a 3 dias" pelo dia local do restaurante. Lotes já filtra "Vencendo (< 24 h)" (F14); o filtro novo é só "2 a 3 dias".
45. **Estoque abaixo do mínimo** (revê 11): o botão vira o link "Ver insumos ›"; o total vai para o selo "12 insumos", dividido em "Zerados" (destacado) e "Com saldo, abaixo do mínimo", que somam o total. Cada número abre a própria população. O filtro `below_minimum` de hoje inclui os zerados (F14), então o atalho do "com saldo" pede um filtro novo no Estoque.
46. **Rendimento** (revê 24 e 25): sem lista de receitas e sem desvio médio. O destaque é "N de M ordens renderam menos que o planejado", com barra contínua em três faixas: rendimento baixo (mais de 20% a menos), um pouco abaixo (até 20% a menos) e no planejado ou acima. Atalho "Ver na tabela de produções". Só ordens concluídas, pelo seletor. **(leve)** "No planejado" não tem tolerância: desvio igual ou acima de zero. A lista de Produções passa a filtrar o período pela conclusão e o rendimento (F20).
47. **Confiabilidade do estoque** (mantém 21 a 23): "Não explicado" e "Sobras encontradas" lado a lado, e os 3 maiores abaixo. Sem vendas, o insumo de uso direto aparece como "sem vendas para comparar".
48. **Cabeçalho**: layout B, com o título à esquerda e a lista de período e o campo de datas à direita, "Comparado com …" abaixo. Subtítulo "Custos, estoque, produção e vendas do restaurante.". "Datas livres" vira **"Personalizado"**.
49. **Cards sem dados**: padrão A do sistema (`BaseEmptyState` e `BaseIconTile` de marca, título escuro, motivo abaixo), com os textos do mapa. No card do topo, o ícone ocupa o lugar do ícone da métrica.
50. **Cores de aviso**: urgente (Zerados, Vencidos) em vermelho claro; atenção (abaixo do mínimo com saldo, Em 24 horas) em âmbar claro, um âmbar por card; informação (2 a 3 dias e selos de total) neutro. Dado ausente fica neutro. **(leve)** Bloco com contagem zero fica neutro.
51. **Tokens** (leve): na implementação valem os da UI-01 (títulos em Plus Jakarta Sans, `primary` `#DC2626`), não os do preview. A tabela do cardápio usa os rótulos e cores da ficha (`Lucrativo`, `Equilibrado`, `Alerta CMV`). Gráficos em SVG na própria feature, sem biblioteca (como a Stock-Count 24, D3). _(cores dos gráficos na 62)_
52. **Período padrão e comparação** (leve): sem dois cortes completos, o seletor abre na semana atual (revista pela 70 quando há só um e pela 71 no período em andamento) (como a Stock-Count 24, D2). O "intervalo anterior equivalente" é a janela fechada anterior no "Último intervalo entre contagens" e, nos demais modos, o período de mesmo tamanho imediatamente antes. O estoquista abre no Estoque e o cozinheiro em Produções (29), por spec de navegação.
53. **CMV unitário do cardápio: contador de custo incompleto** (revê 19; vem da Tech-spec 20 D1). Toda ficha final tem preço (constraint do banco), então "N fichas sem preço" seria sempre zero. O contador vira **"N fichas com custo incompleto"** (insumo sem custo médio, que entra com custo zero no CMV% da linha). Confirmado pelo usuário em 2026-12-05.

### H. Revisão contra a `feat/count-and-label` (2026-12-04)

Conferido no commit `f3d3cdf` e nas correções ainda sem commit dele. A `feat/count-and-label` não muda: o que o painel precisar ajustar na contagem entra pela série do painel, depois da `develop` (decisão 38, pedido do usuário).

54. **"Não explicado" conta só as faltas, no painel e no relatório da contagem** (confirma 21, 23 e 47; usuário aceitou a recomendação). A sobra não abate a falta e aparece à parte. O relatório, que hoje soma com sinal (F24), é ajustado pela Stock-Count 30.
55. **O gráfico por dia perde a função e será redesenhado** **(corrigido)** (revê 5, 39 e 51 no que dizem do gráfico por dia; F23). Os nomes CMV Real e CMV Teórico e a diferença entre eles continuam. O desenho novo é o das decisões 59 a 62.
56. **O período é calculado no backend** (confirma a Dashboard 01 D2 a D5). A tela "CMV por período" da contagem não muda nesta série.
57. **"Validade a revisar" entra em "Pendências"** (revê 28; F26): conta os avisos que o admin ainda não viu, e o atalho abre a fila em Produções.
58. **Atalho de compras e rótulos de Movimentações** (correção das specs, sustenta 11 e 27; F25): a lista ganha `include_reversals`, para o atalho trazer a compra e o estorno dela, e os cards do topo passam a dizer o período escolhido.

### I. Gráfico do CMV redesenhado (2026-12-04)

Aprovado pelo usuário nas telas GH1 `1764:1521` e GH2 `1764:2137` (`figma/LINKS.md`).

59. **O período num card só** (revê 5, 7 e 39). Na visão financeira, que segue o seletor, o card "CMV REAL × TEÓRICO" mostra Teórico, Real e Diferença lado a lado e substitui o gráfico por dia e o card "Diferença entre CMVs"; ao lado ficam as perdas por causa. O Real diz quando é rateado ou estimado (40). Quem nunca lançou venda vê só o Real, no card "CMV REAL" (42).
60. **Teórico parcial** (revê 7). Com vendas incompletas, o card mostra o Teórico do que foi lançado, marcado "parcial", com quantos dias têm venda. A diferença continua sem aparecer, com o motivo e o atalho "Consultar vendas".
61. **"Evolução por contagem"** (revê 2, que punha o seletor sobre os gráficos, e 5). Seção própria, fora do seletor: os últimos 8 intervalos entre contagens completas, com Teórico e Real de cada um e a diferença embaixo; o trecho depois do último corte, até ontem, entra como **Real estimado**. Intervalo sem vendas completas mostra só o Real. Mouse ou foco abre a dica; clicar abre o relatório da contagem que fecha o intervalo; no celular, 4 intervalos e toque. Quem nunca lançou venda vê só o Real. Rota própria (37). O alternador "%" e "R$" sai.
62. **Um vermelho só nos gráficos** (revê 51 no que diz das cores dos gráficos): `#B91C1C` no Real, no Real estimado, em "Estragou", "Proteínas" e "Rendimento baixo". Verde, mostarda, azul e cinza como antes. Links, botões, alertas e o token `primary` não mudam. O usuário recusou a paleta de preto e cinza.

### J. O período da contagem (2026-12-04 e 2026-12-05)

63. **Quem envia a contagem declara o dia que ela fecha** (resolve a P12; o usuário confirmou). No primeiro envio, a pessoa marca o último dia que a contagem representa, entre o dia do corte (hoje) e o anterior. **(corrigido em 2026-12-05, decisão 67)** Antes vinha preenchido pela hora do envio, primeiro como duas opções ("contei depois de fechar" e "contei antes de abrir") e depois como um campo de data. O dia declarado vale no CMV por período, no relatório da contagem e no painel: o intervalo vai do dia seguinte ao declarado numa contagem até o declarado na próxima. As movimentações continuam divididas pelo **instante** do corte; o que muda é a que dias, e a que vendas, cada intervalo corresponde. A recontagem não pergunta de novo, como não move o corte. Contagem enviada antes disso vale o dia operacional do corte.
64. **O envio mostra o período da contagem** (pedido do usuário; ajusta a 63). Na contagem de todos os insumos: "De {dia} até {dia}". O início vem preenchido e **não se edita**: é o dia seguinte ao fechado pela última contagem completa (confirmado pelo usuário em 2026-12-05). A pessoa marca o fim (67). Na primeira contagem completa não há início. Na contagem de parte dos insumos, não há um início único: cada insumo conta desde a própria última contagem, e o envio pede só o "até". Não existe um tipo "diária" ou "semanal", nem data de fim em branco: o que separa as contagens é a completude, que o sistema já calcula.
65. **Contagem parcial é conferência de alguns insumos** (o usuário confirmou: há contagens para verificar insumos, sem serem completas). Ela não substitui nem apaga a completa. A baixa continua em cada contagem, parcial ou completa. A contagem **completa** compara **desde a completa anterior**: a semana do relatório ("CMV da semana") e o "não explicado" de cada insumo somam os trechos das parciais do meio. Insumo que não estava na completa anterior compara desde a própria última contagem. A parcial segue comparando desde a última contagem de cada insumo. A Confiabilidade do painel usa a completa (22).
66. **O admin pode trocar o dia ao validar** (resolve a P13; o usuário confirmou em 2026-12-05). O diálogo de validar traz as mesmas duas opções, com o dia declarado marcado, e aceita o dia do corte ou o anterior (contados a partir do corte, não de hoje). A troca fica na trilha da contagem, com o dia antigo e o novo. Depois de validada, o dia não muda: só estornando a contagem.
67. **Sem inferência do dia** (pedido do usuário; resolve a P14). No envio, **nenhum dia vem marcado**: a pessoa marca hoje ou o dia anterior, vendo as duas datas, e o envio só sai com um marcado. O sistema só diz quais são os dois dias (o dia vira às 4 h, F28). Na validação vem marcado o que quem enviou declarou, que não é uma sugestão.
68. **Nos textos das telas valem os frames aprovados** (o usuário confirmou em 2026-12-05). Título "Visão Geral da Empresa" (o menu continua "Painel"); rosca "Valor em estoque"; card sem variação diz "Sem comparação", com o motivo quando há (": estimado", " · {n} sem valor"); card do CMV com vendas parciais diz "vendas parciais". Para os textos baterem, o CMV de um período estimado e as perdas com declaração sem valor deixam de ter variação (decisão 4).
69. **"Estoque no fim" só quando o período termina numa contagem** (o usuário confirmou em 2026-12-05; precisa a decisão 3). É a posição no corte da contagem completa que fecha o último dia do período, já com a baixa dela. Nos demais períodos, inclusive os em andamento, o card diz "Sem posição no corte · O período não termina em contagem". A rosca do estoque continua mostrando hoje (10).
70. **Com só a primeira contagem completa, vale a tela E2** (o usuário confirmou em 2026-12-05; revê a 52 nesse caso). No período padrão: "Aguardando contagem", CMV "Aguardando", estoque na posição daquela contagem, compras e perdas "Sem intervalo" e a visão financeira como aviso. **(leve)** As outras seções seguem a semana atual, como o frame mostra só o topo e a visão financeira. Sem nenhuma contagem, ou quando a pessoa escolhe outro período, nada muda.
71. **Período em andamento compara com os mesmos primeiros dias do período anterior** (o usuário confirmou em 2026-12-05; revê a 52): segunda e terça contra segunda e terça da semana passada, e o mesmo na quinzena e no mês. Período fechado segue comparando com o mesmo tamanho imediatamente antes.
72. **A "semana em aberto" da aba de perdas começa na última contagem completa** (o usuário confirmou em 2026-12-05; resolve a P15). Uma parcial não a reinicia. Entra na Stock-Count 31 e 32.

### K. Seletor e avisos (2026-12-05)

73. **Faixa "Pede ação hoje"** entre o cabeçalho e os quatro cards do topo, em uma linha, com um atalho por aviso: insumos zerados, lotes vencidos, contagens a validar, contagens atrasadas e vendas atrasadas (o usuário aprovou o frame GI3 em 2026-12-05). Sem aviso, a faixa não aparece. Os cards mais abaixo não mudam de lugar. Motivo: os avisos importantes ficavam no meio e no fim da página.
74. **Selo de tempo no card que não segue o seletor**, ao lado do título: "Hoje" (valor em estoque, abaixo do mínimo, riscos de vencimento, CMV unitário e pendências) e "Contagem de {dd/mm}" (confiabilidade) (GI3). A evolução já diz isso no cabeçalho da seção. A ordem aprovada no GH1 fica: números principais primeiro. A divisão da página em blocos por tempo (frames GI1 e GI2) foi **recusada** por tirar essa prioridade.
75. **A faixa fica só com os cinco avisos da 73** (o usuário decidiu em 2026-12-05; resolve a P16). "Validade a revisar" (57) e os lotes que vencem em 24 horas não entram: continuam nos cards "Pendências" e "Riscos de vencimento".

### L. Implementação (2026-12-05)

76. **A série é implementada sobre a `feat/count-and-label`** (pedido do usuário em 2026-12-05; substitui a 38). A `feat/dashboard` recebeu a `feat/count-and-label` (merges `fb44024` e `a162bcc`, este com as correções da verificação de 2026-12-04, F1 a F19), e a implementação segue o [roteiro](../../specs/dashboard/ROTEIRO-IMPLEMENTACAO.md) com a skill `series`. O PR da `feat/dashboard` para a `develop` leva também a contagem e a etiqueta, se a `feat/count-and-label` não tiver entrado antes. Correções novas da `feat/count-and-label` entram por merge dela na `feat/dashboard`. Os números das specs não colidem (P8).
77. **"Zerados" são só os insumos sem estoque com mínimo** (o usuário escolheu em 2026-12-05; precisa a F12 da `feat/count-and-label`, em que o insumo sem mínimo nunca está abaixo dele, mesmo zerado). Vale no card "Estoque abaixo do mínimo" (11 e 45) e na faixa (73). "Zerados" e "Com saldo, abaixo do mínimo" continuam somando o total, igual ao card "Abaixo do mínimo" do Estoque, e o atalho abre um filtro novo do Estoque, `below_minimum_out_of_stock`, com a mesma população. O filtro "Sem estoque" do Estoque não muda (Inventory 37, Revisão 2).
78. **Telas sem frame (P9) seguem os padrões do sistema** (o usuário escolheu em 2026-12-05): carregando, erro e acesso negado com os componentes `Base*` e os estados da UI-01; tablet e celular pelas regras dos frames aprovados, conferidos em 768 e 390 px; o período e a escolha do dia no envio e na validação da contagem (Stock-Count 32) pelo padrão dos diálogos da contagem. Ajustes saem da verificação visual (skill `design`), registrados como divergência intencional.

### M. Revisão pela ADR-003 e período por ciclo fechado (2026-12-07)

A `feat/count-and-label` foi corrigida em 2026-12-06. A ADR-003 (`origin/feat/count-and-label:.agent/docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md`, aceita pelo usuário; ainda não está nesta branch, por isso sem link) define o CMV por **ciclo de fechamento comum**, sem estimativa, sem rateio e sem visão diária, e suspende a comparação com vendas. A `feat/dashboard-front`, de 05/12, foi escrita sobre a branch anterior. Esta seção revê o que muda. Conferido em `origin/feat/count-and-label` (`44cb8b20`): `stock_count/schemas/cmv.py` (`CycleOut`, `CmvCyclesOut`), `stock_count/constants.py` (`SALES_COMPARISON_ENABLED = False`) e as rotas `GET /stock-count/routines/cmv` e `.../cmv/cycles/{execution_id}`.

79. **Período = ciclo fechado** (escolha do usuário em 2026-12-07; revê 2, 31, 52, 56 e 70 no que dizem do seletor). Ciclo é o intervalo entre dois fechamentos seguidos, cada um uma contagem completa validada (ADR-003 §2.1). O seletor lista **"Último ciclo"** (padrão) e os ciclos fechados anteriores. Saem Dia, Semana, Quinzena, Mês e "Personalizado". Sem ciclo fechado vale a tela E2 (70). Ciclo incompleto não é período: vira pendência (88). Na API, `mode`, `start` e `end` dão lugar a um id de fechamento: o backend resolve o ciclo pelo contrato da CAL.

80. **Fechamento sem dia declarado** (revê 63 a 67 e 69 no que dizem do dia e de "termina em contagem"). Qualquer contagem completa validada fecha o ciclo, no dia em que foi contada (ADR-003 §2.1.1; decisão 142 do acordo da contagem). Saem o "De … até", a escolha do dia no envio, o dia que a contagem fecha e a troca do dia na validação. Vale o instante do corte (`cut_at`). A contagem tardia de um insumo, datada no dia do fechamento, entra nesse mesmo fechamento (ADR-003 §2.1.4; decisão 145).

81. **CMV fechado, sem selo** (revê 3, 6 e 40). O CMV real do período é o `total` do ciclo, saldo inicial + entradas − saldo final (ADR-003 §2.2.6; decisão 146). Saem os selos Exato, Rateado e Estimado, e o "Real estimado" da evolução. Não há rateio por dia nem CMV estimado. Como cada ciclo termina num fechamento, **o estoque no fim é o `closing_value` (S1) do ciclo**, sempre disponível. Com isso o P5 fecha e a Inventory 38 (posição por instante) sai do plano (decisão 91).

82. **Sem comparação com o teórico** (revê 5, 7, 39, 42, 59, 60 e 61 no que diz do teórico). A comparação com vendas e o CMV % ficam suspensos até o módulo de vendas voltar (ADR-003 §2.2.7; decisão 147). Sai a comparação "CMV REAL × TEÓRICO": fica o card **"CMV do período"** com o Real. Saem a linha do Teórico, a diferença, o teórico parcial, o gráfico "Esperado em R$ por dia" (Sales 22) e a faixa de vendas do card. Quando o módulo voltar, a chave é `SALES_COMPARISON_ENABLED` (`stock_count/constants.py`): o contrato já devolve `revenue` e `cmv_percent` como `null` enquanto ela estiver desligada.

83. **Evolução por ciclo** (revê 61). Os últimos 8 ciclos fechados, só com o Real de cada um, sem trecho depois do último corte e sem o alternador "%" e "R$". Clicar abre o relatório do ciclo (`GET /stock-count/routines/cmv/cycles/{execution_id}`). Mouse, foco, toque e os 4 itens no celular seguem a decisão 61.

84. **Ciclo revisado** (nova; ADR-003 §2.2.8; decisão 148). Ciclo com revisão (`revisions` não vazia) mostra o selo "revisado em {data}", com o motivo, no card do CMV e na evolução. Estorno em ciclo já validado entra com a data de hoje: o ciclo original não muda, só fica marcado. É o único selo que sobra no CMV (81).

85. **Compras e perdas pela janela do ciclo** (revê 3, 9, 27 e 58 no que dizem da janela). Compras recebidas e maiores compras usam as entradas do ciclo, pelo instante de corte. O `entries_value` do contrato soma **compras e saldos iniciais**: o card de compras precisa do valor só de compras, então o contrato da Stock-Count 33 o expõe separado (ou o dashboard soma o livro sem os saldos iniciais). Perdas declaradas: as do ciclo, com o custo gravado (decisão 36).

86. **Rendimento, vendas e cardápio** (revê 13 e 25 no que dizem do seletor). Rendimento e o ranking de vendas seguem o ciclo. O CMV unitário da ficha ("Ficha atual") não muda: não é CMV realizado e já fica fora do seletor (13).

87. **Comparação contra o ciclo anterior** (revê 4, 41, 52 e 71). Cada card compara com o ciclo fechado imediatamente antes, com a regra da decisão 4 (base zero: diferença em R$). Sai a comparação de período em andamento (71), porque só existe ciclo fechado. Sem ciclo anterior: "Sem comparação · primeiro ciclo".

88. **Ciclo sem fechamento completo** (revê 28 no que diz das pendências). "Pendências" mostra "Ciclo sem fechamento completo: faltam N insumos" quando o `incomplete` do período ou a contagem em curso tem insumos sem medição (ADR-003 §2.1.4; a validação aponta a pendência, sem bloquear). A Confiabilidade segue na última contagem completa validada (22).

89. **Parcial** (confirma 65 no que diz do efeito). Contagem parcial atualiza o estoque e o custo médio, não fecha ciclo, não muda o período e é datada na data da contagem (ADR-003 §2.1.2 e §3). O ciclo mostra quantas parciais teve (`partial_counts`), porque elas explicam a diferença de custo médio. Sai a "Evolução por contagem" que tinha a parcial como trecho.

90. **Frames (reabre P9)**. Faltam frames do seletor de ciclos, do card CMV sem teórico, da evolução por ciclo e do selo "revisado em". O desenho de 04/12 (GH1 e GH2, com Teórico e diferença) e o seletor de 05/12 ficam para trás. A spec de tela só sai depois do novo frame.

91. **Mapa de números (reabre P8)**. A numeração de 05/12 colide com a `feat/count-and-label` de 06/12. O mapa abaixo vale na renumeração, que sai **no merge com a CAL**, na mesma passada: arquivos, títulos, referências e comentários do código (que citam esses números). Não é feita antes, para não deixar comentários de código apontando para specs de outro módulo.

| Número em 05/12 | Número novo | Por que |
|-----------------|-------------|---------|
| Inventory 37 | **43** | A CAL tem a Inventory 37 (concluída, outra spec) |
| Inventory 38 | **sai** | P5 fechado pela decisão 81 |
| Inventory 39 | **45** | A CAL tem a 39 |
| Inventory 40 | **46** | A CAL tem a 40 |
| Inventory 41 | **47** | A CAL tem a 41 |
| Production 22 | **24** | A CAL tem a 22 |
| Production 23 | **25** | A CAL tem a 23, ativa |
| Transactions 21 | **22** | A CAL tem a 21, ativa |
| Stock-Count 29 | **33** | A CAL tem a 29 (fechamento de ciclos) |
| Stock-Count 30 | **34** | A CAL tem a 30 (CMV por ciclo) |
| Stock-Count 31 e 32 (dia do fechamento) | **substituídas** | Decisão 80; a CAL tem 31 e 32 |
| Sales 22, Tech-spec 20, NAV 03 | mantêm | Sem colisão: a CAL tem Sales até a 21, Tech-spec até a 19 e NAV até a 02 |
| Dashboard 01 a 15 | mantêm | Módulo próprio |

92. **Situação de cada spec sob a ADR-003** (o que muda em cada uma; as que mudam ganham nota de revisão no arquivo, como manda a skill `doc`):

| Spec (número novo) | Situação | O que muda |
|--------------------|----------|-----------|
| Inventory 43 (37) | Mantida | Leituras de hoje sem mudança de contrato |
| Inventory 38 (sai) | **Substituída** | Posição por instante sai (81). Código em `1e2f7d84` fica só se algo mais usar |
| Inventory 45 (39), 46 (40), 47 (41) | Mantidas | Custo na perda (36), data do fato (30), filtros de Estoque e Lotes |
| Stock-Count 33 (29) | **Revisar** | `stock_count/public.py` está vazio na CAL. O contrato novo lista ciclos, lê um ciclo e separa compras de saldos (85) |
| Stock-Count 34 (30) | **Revisar** | Relatório e "não explicado" só com faltas (54). Conferir se a CAL já traz o ajuste de `f3e0e56d` |
| Stock-Count 31 e 32 (dia do fechamento) | **Substituídas** | Decisão 80 |
| Production 24 (22), 25 (23) | Mantidas | Rendimento e filtros de Produções; a janela segue o ciclo (86) |
| Transactions 22 (21) | Mantida | Data do fato; o período do painel vem do ciclo (79) |
| Sales 22 | **Revisar** | Sai o "Esperado em R$ por dia" (82). Ranking pela janela do ciclo (86) |
| Tech-spec 20 | Mantida | CMV unitário da ficha (86) |
| NAV 03 | Mantida | Painel só do admin |
| Dashboard 01 | **Revisar** | Período = ciclo, comparação com o ciclo anterior, contexto por ciclo (79, 87) |
| Dashboard 02 | **Revisar** | Cards e gráfico: CMV do período, estoque no fim, compras, perdas; sem teórico (81 a 85) |
| Dashboard 03 e 09 | Mantidas | Estoque é posição de hoje |
| Dashboard 04 e 10 | **Revisar** | Ranking pelo ciclo; sem comparação com teórico (86) |
| Dashboard 05 e 11 | **Revisar** | Rendimento pelo ciclo; confiabilidade na última contagem completa (86, 89) |
| Dashboard 06 e 12 | **Revisar** | Compras pelo ciclo; pendências do ciclo (85, 88) |
| Dashboard 13 e 14 | **Revisar** | Histórico de contagens vira evolução por ciclo (83) |
| Dashboard 07 e 08 | **Revisar** | Fundação e financeira: seletor de ciclos e cards (79, 82, 90) |
| Dashboard 15 | Mantida | Faixa de avisos (73 a 75) |

**Pendências novas da revisão** (ver §6): P17 a P20.

93. **Card "Consultar vendas" sai das telas** (usuário, 2026-12-07; resolve P17). Enquanto a comparação com vendas estiver suspensa (decisão 82), quem nunca lançou venda não vê o convite. O card volta quando `SALES_COMPARISON_ENABLED` ligar.

94. **Selo "revisado em" enquanto o ciclo estiver na evolução** (usuário, 2026-12-07; resolve P18; revê 84 no tempo do selo). O selo aparece nos últimos 8 ciclos fechados, que são os que a evolução mostra. Depois disso, o ciclo sai da tela e o selo some junto.

95. **Dois cards de estoque com rótulo** (usuário, 2026-12-07; resolve P20). "Hoje" mostra a posição atual, com data e hora. "Fim do ciclo" mostra o S1 do ciclo selecionado. Cada número diz de que momento é.

96. ~~**Ciclo em aberto mostra compras e perdas, sem CMV**~~ **(superada pela decisão 122, 2026-12-07)** (usuário, 2026-12-07; resolve P21). Entre o último fechamento e agora, o painel mostra compras e perdas com o rótulo "Em aberto · sem CMV até o próximo fechamento". O CMV continua só no ciclo fechado (ADR-003 §2.2.6).

97. **Ciclo identificado pelo id do fechamento final** (usuário, 2026-12-07; resolve P23 e a pergunta de identificador). O seletor manda o `execution_id` do fechamento final, e a janela sai do próprio fechamento. Não usa datas, porque dois fechamentos no mesmo dia quebrariam a janela.

98. **Compras separadas dos saldos iniciais no contrato** (usuário, 2026-12-07; resolve P22). O contrato do painel expõe compras separadas. O `entries_value` da CAL, que soma compras e saldos iniciais, fica para o CMV. O card "Compras recebidas" lê só compras.

99. **Contador de fichas com custo incompleto** (usuário, 2026-12-07; resolve a decisão 53, que estava "a confirmar"). O contador conta fichas com algum insumo sem custo médio: "N fichas com custo incompleto". Essa linha entra com custo zero no CMV %. Contar insumos fica como detalhe dentro da ficha.

100. **Código de 05/12 reescrito sobre o contrato de ciclo, uma spec por vez** (usuário, 2026-12-07; resolve P19). Sai o que depende de período por dias (`period.py` e as janelas), o dia declarado e a posição por instante. Ficam filtros de Estoque e Lotes, data do fato em Movimentações, custo gravado na perda e o contrato de vendas. A revisão é feita com a skill `series`.

101. **Renumeração no merge com a CAL, nesta sessão** (usuário, 2026-12-07; resolve P8 pelo mapa da decisão 91). Os números e os arquivos mudam antes de qualquer código novo, para que comentários e specs já nasçam com os números certos.

### N. Painel sem filtro de período (2026-12-07)

Decisões aceitas pelo usuário em 2026-12-07 e registradas aqui para as specs citarem por número. A tabela vem da [situação de 07/12](./SITUACAO-2026-12-07.md) §4, onde são S1 a S20: **a decisão 102 é a S1, e assim até a 121, que é a S20**. Onde o frame aplica estas decisões, o frame vale e a spec é reescrita para bater com ele; o que o frame não resolve vai para as perguntas da spec. A S19 (decisão 120) e a S20 (decisão 121) **substituem** o seletor de ciclos da decisão 79: o painel não tem filtro de período, e só os cards financeiros escolhem entre os últimos 8 ciclos fechados.

102. (S1) Há código na `feat/dashboard`: adaptar à CAL e reescrever só o invalidado.
103. (S2) A perda declarada é uma linha `waste` com custo, sem edição; desfazer é por estorno.
104. (S3) As perdas antigas aparecem "sem valor", fora do total, sem alterar o histórico.
105. (S4) O atalho do card de perdas leva a Movimentações filtradas por `waste`.
106. (S5) Causas de perda: Vencido, Estragou, Descarte da contagem, Queda ou quebra, OP cancelada e Outras causas.
107. (S6) "Validade a revisar" sai do painel; o atalho vira "Vencidos e a vencer", no estoque.
108. (S7) O "não explicado" sai do painel enquanto a comparação com vendas estiver desligada.
109. (S8) "Vendas atrasadas" fica escondida até a comparação com vendas voltar.
110. (S9) Sobras mantidas não entram em "Sobras encontradas".
111. (S10) "Última contagem completa" é só o fechamento de ciclo.
112. (S11) Janela de tempo `(corte anterior, corte]` para tudo que segue o ciclo.
113. (S12) A evolução mostra as últimas 8 contagens (fechamentos de ciclo).
114. (S13) Teórico e diferença ficam de fora, sem espaço reservado.
115. ~~(S14) Período nos cards: "vs. período".~~ Superada pela 120: sem filtro de período, não há "vs. período". Os cards do topo comparam com o ciclo anterior (decisão 87).
116. (S15) A faixa de avisos é o resumo; "Pendências" é o detalhe, com os mesmos números.
117. (S16) O CMV unitário do cardápio é só "Ficha atual".
118. (S17) Contraste: o cinza de notas e rótulos é `#64748b` no fundo branco e `#475569` sobre `#F4F6F8`.
119. (S18) O CMV % no cardápio é um selo com a classificação; a cor não é o único sinal.
120. (S19) O filtro de período sai do painel. Ele mostra a posição atual do estoque e as últimas 8 contagens.
121. (S20) Os cards financeiros fecham no último ciclo contado. O filtro existe só neles, entre os últimos 8 ciclos fechados.

Respostas do usuário sobre a Dashboard 01 (2026-12-07):

122. **Ciclo em aberto fora do painel** (supera a 96; resolve P1 da Dashboard 01). O painel não mostra compras e perdas do ciclo em aberto: os cards fecham no último ciclo contado (121). Se o bloco voltar, é seção nova; o `latest_closing.cut_at` do contexto já diz onde o ciclo em aberto começa.
123. **Contexto sem `uses_sales` e sem `sales_comparison_enabled`** (resolve P2 da Dashboard 01; reforça 8, 82 e 93). As seções de vendas leem do `sales` o que precisam. O `GET /dashboard/context` não consulta vendas.
124. **Ciclo fora do menu: `404 DASHBOARD_CYCLE_NOT_FOUND`** (resolve P4 da Dashboard 01; revê a §4 no que diz de `DASHBOARD_PERIOD_INVALID`). A query do ciclo é `cycle`, o `execution_id` do fechamento final (decisão 97).

### O. Respostas da rodada de specs (2026-12-07)

As 15 specs do painel (Dashboard 01 a 15) foram reescritas pelo ciclo fechado e pelos frames finais (D1, D2, S1 a S7, R1 e R2). O usuário aceitou as recomendações de todas as perguntas delas:

125. **Texto do cabeçalho e das notas** (Dashboard 07 P1, Dashboard 14 P1). "Últimos {n} ciclos" na pílula, na nota da evolução e no gráfico; "Nenhuma contagem completa" quando não há ciclo (S2). O "Últimas 8 contagens" do frame D1 está errado (8 ciclos pedem 9 contagens) e o frame é corrigido.
126. **Valores sempre com centavos** (Dashboard 08 P1, 09 P1 e 12 P3). Perdas por causa, rosca e maiores compras mostram `formatMoney` (R$ 3.200,00), apesar do frame D1 sem centavos.
127. **"Estoque no fim" sem atalho** (Dashboard 08 P4). O valor é o do fim do ciclo, e a tela `estoque` mostra o de hoje: o atalho enganaria.
128. **Selo "revisado em" também no card do CMV, com a razão** (Dashboard 08 P2, 14 P2). A razão da revisão (decisão 84) aparece no tooltip do selo e na dica do gráfico.
129. **Sem frame, como proposta** (Dashboard 08 P3, 02 P2 e P3). "Sobra maior que o consumo do ciclo" (CMV negativo), o termo "Saldos iniciais" na conta do CMV e "Sem comparação · ciclo anterior incompleto" ficam como proposta até um frame curto (P24).
130. **Fechamento incompleto** (Dashboard 12 P2, 15 P1 e P2). O aviso "Fechamento incompleto ›" da faixa e o da pendência só aparecem quando há fechamento incompleto, e abrem o **relatório do fechamento** (`contagem-relatorio`).
131. **Subtítulo das compras** (Dashboard 06 P1, 12 P1). "Recebido no ciclo, **estornos descontados** · total de R$ …", no lugar de "sem estornos" (o total é líquido). O frame S3 e D1 são corrigidos.
132. **"Vencidos e a vencer ›"** (Dashboard 09 P2; Production 25 P1, opção a). Lotes ganha a situação `vencidos-e-a-vencer`, o que pede uma spec curta de backend no `inventory` ainda **não escrita** (P25). Até lá o link fica escondido.
133. **Dashboard 13 fica como rota própria** (Dashboard 13 P1). A 14 é a tela. Cada seção continua falhando sozinha (decisão 37).
134. **Fuso da "Posição de"** (Dashboard 07 P3). Fuso do navegador, enquanto o contexto não trouxer o fuso da empresa; o dia do ciclo é texto sem fuso.
135. **Sem card de convite para vendas** (reafirma a 93). A Dashboard 10 não tem o card informativo; quem nunca lançou venda vê só a seção "CARDÁPIO". A primeira versão da Revisão 2 da Dashboard 10 o mantinha pela 43, e foi corrigida.
136. **Perguntas menores aceitas** (Dashboard 02 P1, 03 P1, 04 P1 e P2, 05 P1 e P2, 10 P2, 11 P1 e P2). Contagens parciais fora do contrato; sem aviso de semi-preparado sem lote; corte no meio do dia segue o dia; ciclo sem janela mostra "Sem dia de venda neste ciclo"; "Insumos contados" é o total do relatório; "—" com "Sem ciclo para comparar" quando as sobras não têm ciclo; dica no rótulo "Sobras encontradas"; "Ver vendas ›" em todos os estados.

137. **Atalhos adiados** (usuário, 2026-12-07: "Não precisa colocar os atalhos agora"). As telas do painel (Dashboard 08 a 12, 14 e 15) saem primeiro **sem links** para outras telas; os destinos (`DESTINATIONS`, "Ver … ›", células e barras clicáveis, os avisos da faixa) entram num passo final do roteiro. Por isso as specs de destino (Transactions 22, Production 25, Stock-Count 34 e o ajuste de Inventory 47) saem do caminho da primeira entrega.

Consequências para o desenho (já nas specs): o rótulo de um ciclo começa no dia seguinte ao corte anterior ("23/11 a 29/11" com "corte de 22/11"); a consulta de seção aceita `keepPrevious` e cada card compara o ciclo da resposta com o pedido; as cores dos gráficos têm `--rs-chart-green` e `--rs-chart-slate` no lugar de `--rs-chart-theoretical`; a legenda de faixas do "CMV unitário do cardápio" **sai** (pedido do usuário, 2026-12-07: comprimia a tabela).

## 3. Consequências

### Mapa dos campos (revisão conjunta de 2026-12-03)

"Período" segue o seletor. "Hoje" mostra a posição atual, com data e hora.

| Indicador | Origem | Referência | Sem dados | Clique |
|-----------|--------|------------|-----------|--------|
| CMV do período | Linhas do livro pela data do fato, menos compra e saldo inicial | Período | Espera a próxima contagem completa | Relatório da contagem |
| Valor do estoque no fim | Posição histórica do livro | Período (corte final) | "Sem posição no corte" | Estoque |
| Compras recebidas | Entradas e estornos, pela data do fato | Período | R$ 0,00 | Movimentações |
| Perdas declaradas e causas | Declarações não canceladas, com o custo gravado (36) | Período | R$ 0,00; avisar as sem valor | Aba "Perdas declaradas" |
| CMV Real × Teórico do período (59 e 60) | Livro e consumo esperado das vendas | Período | Teórico parcial ou sem diferença, com o motivo | Vendas |
| Evolução por contagem (61) | CMV e vendas de cada intervalo entre contagens | Últimos 8 intervalos | Intervalo sem vendas: só o Real | Relatório da contagem do intervalo |
| Rosca do estoque | Saldo × custo médio, por categoria | Hoje | Cobertura dos itens sem custo | Estoque por categoria |
| Abaixo do mínimo e zerados | Níveis `below_minimum` e `out_of_stock` | Hoje | 0 | Estoque filtrado |
| Riscos de vencimento | Lotes com saldo | Hoje | 0 | Lotes filtrado |
| Desempenho de vendas | Vendas lançadas | Período | Mensagem curta | Vendas |
| CMV unitário | Ficha atual | Hoje | "Nenhuma ficha com preço" | Fichas técnicas |
| Desvio de rendimento | Ordens concluídas | Período | "Nenhuma ordem concluída" | Produções |
| Confiabilidade do estoque | Relatório da contagem | Última completa validada (22) | "Nenhuma contagem validada" | Relatório da contagem |
| Maiores compras | Mesma base de "Compras recebidas" | Período | "Nenhuma compra no período" | Movimentações |
| Pendências | Contagem, Vendas, Estoque, avisos de validade (57) | Hoje | "Nenhuma pendência" | Tela de cada pendência |

**Revisões do mapa (decisões 39 a 46):** CMV Real e CMV Teórico no lugar de apurado e ideal; selo só em rateado ou estimado; "Desempenho de vendas", "Diferença entre CMVs" e "Vendas atrasadas" não existem para quem nunca lançou venda; "Riscos de vencimento" com Vencidos, Em 24 horas e 2 a 3 dias; "Desvio de rendimento" com a contagem "N de M ordens" e as três faixas, sem lista; "Confiabilidade" com os dois números lado a lado.

## 4. Endpoints e códigos de erro

Prefixo `/api/v1/dashboard`, todas `GET`, só admin, sem cache (decisão 37). Query comum do período: `mode` (`last_interval`, `day`, `week`, `fortnight`, `month`, `custom`), `start` e `end` (datas, só em `custom` e nos modos de dia que o frontend calcula). Seção "hoje" ignora o período e devolve a data e a hora da posição.

| Rota | Seção | Devolve | Spec |
|------|-------|---------|------|
| `/dashboard/context` | Cabeçalho | Período resolvido (início, fim, rótulo), período de comparação, selo (`exact`, `prorated`, `estimated`, `none`), `last_complete_count_at`, `uses_sales` (decisão 42) e se há intervalo entre contagens | Dashboard 01 |
| `/dashboard/financial` | Visão financeira | Quatro cards (CMV, estoque no fim, compras recebidas, perdas declaradas), Teórico e diferença do período e perdas por causa | Dashboard 02 |
| `/dashboard/count-history` | Evolução por contagem (sem a query do período) | Até 8 intervalos: Real, Teórico, diferença e a contagem que fecha cada um | Dashboard 13 |
| `/dashboard/stock` | Estoque (hoje) | Rosca por categoria e cobertura de custo, abaixo do mínimo (zerados e com saldo) e riscos de vencimento | Dashboard 03 |
| `/dashboard/sales-menu` | Vendas e cardápio | Desempenho de vendas (ranking, `category_id`, cobertura) e CMV unitário (5 maiores, "N fichas sem preço") | Dashboard 04 |
| `/dashboard/production-count` | Produção e contagem | Rendimento (N de M e três faixas) e confiabilidade (não explicado, sobras, 3 maiores, completa ou parcial) | Dashboard 05 |
| `/dashboard/purchases-pending` | Compras e pendências | Maiores compras e pendências (contagem aguardando validação, atrasada, vendas atrasadas, saldo sem custo, validade a revisar) | Dashboard 06 |

Contratos de leitura que o módulo consome (spec no módulo dono): `stock_count` (CMV por período, último relatório, pendências), `inventory` (posição, riscos, compras, perdas declaradas com custo), `sales` (já lançou venda, ranking, vendas atrasadas), `recipes` (CMV unitário) e `production` (rendimento).

**Erros** (código estável, `422` para período e `403` para papel):

| Código | Status | Quando |
|--------|--------|--------|
| `FORBIDDEN_ROLE` | `403` | Estoquista ou cozinheiro (como no `stock_count`) |
| `DASHBOARD_PERIOD_INVALID` | `422` | `start` depois de `end`, período acima de 366 dias, `end` depois de hoje ou `custom` sem as duas datas (campo `start` ou `end`) |

Período sem contagem completa, sem venda ou sem dado **não é erro**: a seção responde `200` com o estado vazio e o motivo, como a decisão 49 mostra no desenho.

## 5. Mapeamento das specs

> **Atenção (2026-12-07):** a tabela abaixo é a de 05/12, com os números e as janelas antigos. Valem o mapa de números da decisão 91 e a situação de cada spec da decisão 92, ambas na §M.

Aceita pelo usuário em 2026-12-05. Os números dos outros módulos seguem a ponta de `origin/feat/count-and-label` (Inventory 36, Stock-Count 28, Sales 21, Production 21, Transactions 20, Tech-spec 19, NAV 02, UI 17) e foram conferidos no merge (P8 fechado). A coluna "Base" diz o que cada spec consome.

| Ordem | Spec | Módulo | Camada | Conteúdo | Depende de |
|-------|------|--------|--------|----------|------------|
| 1 | Inventory 37 | `inventory` | Backend | Leituras de hoje: valor por categoria com cobertura de custo, abaixo do mínimo com saldo, lotes por faixa (Vencidos, Em 24 horas, 2 a 3 dias), insumos com saldo sem custo, semi com saldo sem lote; filtros novos de Estoque e Lotes (decisões 10 a 12, 34, 44 e 45) | `feat/count-and-label` (na `feat/dashboard`, 76) |
| 2 | Inventory 38 | `inventory` | Backend | Posição valorizada em uma data (valor do estoque no fim do período; decisões 3 e 10; P5). Compras recebidas e maiores compras **não** pedem contrato novo: saem do `get_period_ledger_totals` (Stock-Count 18), somadas no `dashboard` (Dashboard 02 e 06) | Inventory 37 |
| 3 | Inventory 39 | `inventory` | Backend | Custo por unidade gravado na perda declarada (migração), correção que recalcula com o mesmo custo, total e divisão por causa no período, contagem das sem valor (decisões 9 e 36; revê a Inventory 29) | Inventory 38 |
| 4 | Inventory 40 | `inventory` | Backend | Período de `GET /inventory/movements` e do resumo pela data do fato; `include_reversals` no filtro por tipo (decisões 30 e 58) | Inventory 39 |
| 4b | Stock-Count 31 | `stock_count` | Backend | O período da contagem: dia que fecha, envio, CMV por período e relatório; a completa compara desde a completa anterior (decisões 63 a 67; migração); a semana em aberto das perdas começa na última completa (72) | `feat/count-and-label` (na `feat/dashboard`, 76) |
| 5 | Stock-Count 29 | `stock_count` | Backend | `public.py` com o CMV por período, o último relatório validado (não explicado, sobras, 3 maiores, completa ou parcial), as janelas entre cortes e as pendências de contagem (decisões 2, 6, 21, 22 e 28) | Stock-Count 23, 18 e 31 |
| 6 | Sales 22 | `sales` | Backend | Contrato: já lançou venda (42), desempenho e ranking pela regra de janela (F3, decisões 13 e 15 a 18), totais de venda por janela com o Teórico em R$ (60 e 61), vendas atrasadas (28) | Sales 20 |
| 7 | Tech-spec 20 | `recipes` | Backend | Contrato: CMV unitário das fichas finais ativas (CMV%, custo, preço, lucro líquido), contagem de fichas com custo incompleto (decisão 53), categorias (decisões 14 e 18 a 20) | Tech-spec 17 |
| 8 | Production 22 | `production` | Backend | Contrato: rendimento por período das ordens concluídas (N de M e faixas); filtros de Produções por conclusão e rendimento (decisões 24, 25 e 46) | Production 20 |
| 9 | Dashboard 01 | `dashboard` | Backend | Módulo, papel admin, período, comparação, `GET /dashboard/context` e `DASHBOARD_PERIOD_INVALID` (decisões 2, 4, 6, 31, 37, 40 e 52) | 5, 6 |
| 10 | Dashboard 02 | `dashboard` | Backend | `GET /dashboard/financial` (decisões 3, 7, 9, 39 a 43, 59 e 60) | 3, 5, 6, 9 |
| 10b | Dashboard 13 | `dashboard` | Backend | `GET /dashboard/count-history` (decisão 61) | 5, 6, 10 |
| 11 | Dashboard 03 | `dashboard` | Backend | `GET /dashboard/stock` (10 a 12, 44 e 45) | 1, 9 |
| 12 | Dashboard 04 | `dashboard` | Backend | `GET /dashboard/sales-menu` (13 a 20, 42) | 6, 7, 9 |
| 13 | Dashboard 05 | `dashboard` | Backend | `GET /dashboard/production-count` (21 a 25, 46 e 47) | 5, 8, 9 |
| 14 | Dashboard 06 | `dashboard` | Backend | `GET /dashboard/purchases-pending` (26 a 28 e 57) | 1, 2, 5, 6, 9 |
| 15 | NAV 03 | `nav` | Frontend | Painel só do admin; estoquista começa no Estoque e o cozinheiro em Produções (decisão 29), com guarda que redireciona para a página inicial do papel | `feat/count-and-label` |
| 16 | Dashboard 07 | `dashboard` | Frontend | Selo de tempo (74); Feature, rota, cabeçalho B, seletor, `store`/`service`, estados de carregamento, erro e vazio (48 e 49; sem frame para carregando, erro e acesso negado) | 9, 15 |
| 17 | Dashboard 08 | `dashboard` | Frontend | Visão financeira: cards, card CMV Real × Teórico do período, perdas por causa e cores dos gráficos (GH1, GH2, E1 a E4; decisões 59, 60 e 62) | 10, 16 |
| 17b | Dashboard 14 | `dashboard` | Frontend | Evolução por contagem (GH1, GH2 e os estados GA; decisão 61) | 10b, 16, 17 |
| 18 | Dashboard 09 | `dashboard` | Frontend | Estoque: rosca, abaixo do mínimo e riscos de vencimento | 11, 16 |
| 19 | Dashboard 10 | `dashboard` | Frontend | Vendas e cardápio, e o card informativo de quem nunca lançou venda (P2, P2-A) | 12, 16 |
| 20 | Dashboard 11 | `dashboard` | Frontend | Produção e contagem: rendimento e confiabilidade | 13, 16 |
| 21 | Dashboard 12 | `dashboard` | Frontend | Compras e pendências | 14, 16 |
| 21b | Dashboard 15 | `dashboard` | Frontend | Faixa "Pede ação hoje" entre o cabeçalho e os cards do topo (decisão 73) | 16, 18, 21 |
| 22 | Inventory 41 | `inventory` | Frontend | Estoque: filtros novos na URL ("com saldo, abaixo do mínimo", "saldo sem custo"). O filtro "2 a 3 dias" de Lotes mora na Production 23, porque Lotes é da feature `production` | 1, 18 |
| 23 | Transactions 21 | `transactions` | Frontend | Movimentações: período pela data do fato, o atalho da aba "Perdas declaradas" no mesmo período, os estornos no atalho de compras e os cards com o período (decisões 30, 32 e 58) | 4 |
| 24 | Production 23 | `production` | Frontend | Produções: filtro de período pela conclusão e de rendimento (atalho da decisão 46); Lotes: filtro "2 a 3 dias" (decisão 44); atalho que abre "Validade a revisar" (57) | 8 |
| 25 | Stock-Count 30 | `stock_count` | Frontend | Relatório da contagem: "Não explicado" só com as faltas, sobras à parte (decisão 54) | `feat/count-and-label` (na `feat/dashboard`, 76) |
| 25b | Stock-Count 32 | `stock_count` | Frontend | Envio e validação da contagem com o período e a escolha do dia; o período na conferência e no relatório (decisões 63, 64, 66 e 67); legenda do card de perdas (72) | 4b |

**Verificação final ponta a ponta** (skill `verify`): intervalo exato com vendas, vendas parciais, sem vendas, primeira contagem, período rateado e estimado, a evolução por contagem (com intervalo sem vendas e trecho estimado), uma contagem feita antes de abrir com vendas semanais, uma conferência parcial entre duas completas e cada atalho abrindo a mesma população do contador. Vai no roteiro, depois do design completo.

## 6. Pontos pendentes

- ~~P1. Lucro na tabela do cardápio.~~ Fechado na decisão 20.
- ~~P2. Dependência do relatório por contagem.~~ Fechado: a Stock-Count 18 está concluída na `feat/count-and-label` (F16). Falta o contrato público (F17, Stock-Count 29).
- ~~P3. Compras e Qualidade dos Dados.~~ Fechado nas decisões 26 a 28.
- ~~P4. Revisão conjunta dos campos.~~ Fechada: mapa da §3 e decisões 29 a 36.
- ~~P5. A conferir na Inventory 38: posição valorizada no fim do período.~~ Fechado pela decisão 81 (2026-12-07): o estoque no fim é o `closing_value` (S1) do ciclo, sem posição por instante. A Inventory 38 sai do plano.
- **P6. Dependências de outras entregas (reaberta em 2026-12-07 no merge com a CAL de 06/12).** Os três itens de código já estão escritos na `feat/dashboard-front` (filtros de Estoque em `83081d6b`, data do fato em `98396233`, custo gravado na perda em `b6f93fcf`), mas não foram conferidos contra a CAL de 06/12. Em `origin/feat/count-and-label` (`44cb8b20`) continuam sem código: o filtro "com saldo, abaixo do mínimo" (só existe `below_minimum`, que inclui os zerados), a data do fato em Movimentações e o custo em `StockDeclaredLoss`. Pendência: o merge com a CAL de 06/12 ainda não foi feito na `feat/dashboard` (decisão 76).
- ~~P7. Preview no Figma.~~ Aprovado em 2026-12-03 (`figma/LINKS.md`).
- **P8. Numeração das specs dos outros módulos (reaberta em 2026-12-07).** Fechada em 05/12 contra a CAL daquele dia. Contra a CAL de 06/12 colidem Inventory 37 a 41, Production 22 e 23, Transactions 21 e Stock-Count 29 a 32. O mapa novo está na decisão 91; a renumeração sai no merge com a CAL, na mesma passada que os arquivos e os comentários do código.
- **P9. Sem frame (reaberta em 2026-12-07, decisão 90).** Fechada na decisão 78 (padrões do sistema) para o desenho de 05/12, que a revisão muda. Faltam frames do seletor de ciclos, do card CMV sem teórico, da evolução por ciclo e do selo "revisado em". Lista original: carregando, erro e acesso negado; gráfico em %; "Menos vendidos"; filtro de categoria aberto; seletor em Dia, Semana, Quinzena e Mês; telas de destino dos atalhos; tablet e celular; o período e a escolha do dia no envio e na validação da contagem (Stock-Count 32); a faixa de avisos carregando, com erro e no celular, e a faixa e os selos nos estados E1 a E4 e GH2 (73 e 74).

- ~~P10. Escolhas do agente nas specs.~~ Aceitas pelo usuário em 2026-12-05: comparação do período em andamento mudada (decisão 71), contador de custo incompleto (53), "2 a 3 dias" a partir de 24 h (Inventory 37 D7) e custo das perdas já gravadas pelo momento da gravação (36). Também: a query do período usa `mode`, `anchor`, `start` e `end`, com o calendário calculado no backend, e a rota não devolve rótulo (Dashboard 01 D2 e D3; revê a §4).

- ~~P11. Gráfico do CMV (decisão 55).~~ Fechado em 2026-12-04 nas decisões 59 a 62.
- ~~P12. Dia da contagem × semana das vendas.~~ Fechado na decisão 63.
- ~~P13. O admin pode trocar o dia declarado?~~ Fechado na decisão 66: pode, ao validar.
- ~~P14. Hora que decide o dia já preenchido.~~ Fechado na decisão 67: não há preenchimento.
- ~~P15. Aba de perdas com conferências parciais.~~ Fechado na decisão 72.
- ~~P16. Outros avisos na faixa.~~ Fechado na decisão 75: não entram.

- ~~P17. Card informativo de vendas com a comparação suspensa.~~ Fechado na decisão 93 (2026-12-07): o card sai das telas até o módulo de vendas voltar.
- ~~P18. Ciclos com revisão antiga.~~ Fechado na decisão 94 (2026-12-07): o selo "revisado em" aparece enquanto o ciclo estiver na evolução (últimos 8 ciclos fechados).
- **P19. O que sai do código da `feat/dashboard-front` no merge com a CAL de 06/12.** O `stock_count/public.py` da dashboard-front (contrato de 05/12), as janelas por período, o "dia declarado" (decisões 63 a 67) e a posição por instante (`1e2f7d84`) não batem com o contrato de ciclo da CAL. A revisão do código acontece na implementação, uma spec de cada vez, com a skill `series`.
- ~~P20. Estoque de hoje e estoque no fim com o mesmo número?~~ Fechado na decisão 95 (2026-12-07): dois cards com rótulo, "Hoje" (posição atual, com data e hora) e "Fim do ciclo" (S1 do ciclo selecionado).
- ~~P21. Ciclo em aberto.~~ Fechado na decisão 96 (2026-12-07): compras e perdas desde o último fechamento, sem CMV, com o rótulo "Em aberto · sem CMV até o próximo fechamento".
- ~~P22. Compras sem saldo inicial.~~ Fechado na decisão 98 (2026-12-07): o contrato do painel expõe compras separadas dos saldos iniciais.
- ~~P23. Fechamentos no mesmo dia.~~ Fechado na decisão 97 (2026-12-07): o seletor usa o id do fechamento final (`execution_id`), não datas.
- **P24. Frames curtos pedidos (decisão 129).** O termo "Saldos iniciais" na conta do CMV, o CMV negativo, o selo "revisado em" dentro do card do CMV e o texto "ciclo anterior incompleto". As specs de tela trazem os textos como proposta.
- **P25. Spec curta de backend para Lotes: situação `vencidos-e-a-vencer` (decisão 132).** Fora das 30 specs; o link "Vencidos e a vencer ›" fica escondido (Dashboard 09 D3) até ela existir.
- ~~P9 para as telas.~~ Fechada em 2026-12-07 para as 15 specs: carregando (S4), erro (S5), acesso negado (S6), filtro aberto (S7), tablet (R1) e celular (R2) têm frame. O que ficou sem frame está em P24.

## 7. Fora do escopo (registrado)

- ~~Specs: só depois do acordo fechado e do design aprovado.~~ O design foi aprovado e o acordo está em fechamento; as specs vêm depois da confirmação das decisões leves.
- Metas de CMV configuráveis por empresa.
- Ranking de fornecedores, até existir o módulo Compras.
