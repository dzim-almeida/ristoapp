# Acordo — dashboard

_Última atualização: 2026-12-03 · Status: fechado para o backend (decisões leves da §2-G confirmadas pelo usuário em 2026-12-03, gráficos em SVG próprio mantidos); as 24 specs da §5 foram escritas em 2026-12-03 e aguardam a validação do usuário (divergências na P10); frontend aguarda os frames da P9_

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
| F11 | A perda declarada não grava linha no livro e não guarda custo. A lista dela já mostra ao admin um valor estimado pelo custo médio de agora. A tabela ainda não está na `develop` nem na `main`. **Conferido em 2026-12-03:** `StockDeclaredLoss` na `feat/count-and-label` não tem coluna de custo (a decisão 36 pede migração) | `inventory/database/model.py` (`StockDeclaredLoss`), `inventory/services/declared_losses.py` (`_outs`), Inventory 29 e 35 |
| F12 | O período de Movimentações filtra pela data do lançamento, não pela data do fato | Inventory 29 §4, `inventory/database/repository.py` |
| F13 | A rota do Painel não tem `roles`: todos os papéis a abrem, e ela é a home. O cozinheiro não vê números de estoque | `features/dashboard/route.ts`, decisão 122 das contagens |
| F14 | Lotes só filtra Válido, Vencendo (< 24 h), Vencido e Esgotado, sem guardar na URL. Estoque não filtra saldo sem custo. O filtro `below_minimum` do Estoque inclui os zerados (`out_of_stock` + `critical` + `low`) | `inventory/schemas/lots.py`, `inventory/schemas/items.py` |
| F15 | `GET /stock-count/cmv?start&end` (admin) já devolve o CMV por dia operacional com selo exato, rateado ou estimado, `inexact_days`, `inexact_value`, `revenue` e `cmv_percent`. O dia vira às 4 h. Período de até 366 dias, sem terminar depois de hoje (`CMV_PERIOD_INVALID`) | Stock-Count 23 §4 e §5 (`feat/count-and-label`) |
| F16 | `GET /stock-count/executions/{id}/report` (admin) devolve, por insumo, o não explicado em R$, a banda e `judged`, mais o `WeekCmvOut` e `last_complete_count_at` na Visão Geral | Stock-Count 18 §4 e §5 (`feat/count-and-label`) |
| F17 | O `stock_count/public.py` está **vazio** ("nenhum módulo o consome"): o painel precisa de um contrato novo para ler a contagem | `backend/src/modules/stock_count/public.py` (`feat/count-and-label`) |
| F18 | O livro-razão grava `effective_at` (data do fato); `get_daily_ledger_totals` e `get_period_ledger_totals` leem os totais por dia e por tipo, **sem** a compra e o saldo inicial. `GET /inventory/movements` filtra o período pela data do lançamento (decisão 30 segue pendente) | Inventory 28, 29 §4 e Stock-Count 18 e 23 (`feat/count-and-label`) |
| F19 | `sales/public.py` expõe `get_sales_period` (faturamento e esperado por dia, com `single_day`) e `get_expected_consumption`. Não há leitura de "já lançou venda", de ranking por prato nem de vendas atrasadas | Sales 20 (`feat/count-and-label`) |
| F20 | `production/public.py` expõe `get_completed_order_costs` e `get_item_estimates`. Não há leitura do rendimento por período, e a lista de Produções filtra o período pela abertura e não filtra rendimento baixo (`OrdersQuery`) | Production 20 (`feat/count-and-label`) |
| F21 | `recipes/public.py` expõe custos teóricos, categorias e uso do insumo, **não** o CMV% e o lucro por ficha (`final_dish_financials` e `health_of` ficam em `recipes/costing.py`) | `recipes/public.py`, `recipes/costing.py` |
| F22 | Cada módulo só lê o outro pelo `public.py`, e o `tests/test_architecture.py` falha na violação | `rules/backend-architecture.md` §4 |

## 2. Decisões

### A. Abertura, período e visão financeira

1. O painel responde: custo do consumo no último período medido, estoque de hoje e insumos ou lotes que pedem atenção. Funciona sem vendas lançadas.
2. O painel abre no último intervalo exato entre duas contagens completas validadas. O seletor atua nos indicadores de período e no gráfico; estoque e alertas mostram a posição atual, com data própria.
3. Quatro cards: CMV do período (R$, datas e selo de precisão; % só com faturamento positivo e comparável), valor do estoque no fim do período (posição histórica no corte; sem ela, informar), compras recebidas (data de recebimento, considerando estornos) e perdas declaradas (declarações válidas com custo; avisar quando parte não tem valor). _(selo e cor revistos pelas 40 e 41)_
4. Variação só contra o intervalo anterior equivalente. Verde e vermelho só quando a leitura é favorável ou desfavorável com justificativa. Base anterior zero: diferença em R$. Histórico ausente, incompleto ou estimado: sem comparação. _(revista pela 41)_
5. Gráfico "CMV apurado × CMV ideal pelas vendas". Apurado pelas movimentações na data do fato; ideal pelo vendido, com o custo daquelas vendas. Abre em R$; % exige receita positiva e cobertura compatível. _(nomes revistos pela 39)_
6. Precisão: **Exato** entre cortes validados, **Rateado** na parte de um intervalo fechado, **Estimado** depois do último corte (com base fechada suficiente). Só com a primeira contagem completa: mostrar a data do corte e esperar a próxima. _(selo só em rateado ou estimado, 40)_
7. Card "Diferença entre CMVs" = apurado − ideal (em % do mesmo faturamento, em pontos percentuais). Vendas parciais ou ausentes: sem diferença global, com o motivo. _(nomes pela 39; quem nunca lançou venda não vê o card, 42)_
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
22. O card usa a última contagem validada, fora do seletor, com a data e a marca "completa" ou "parcial: faltam N insumos". Contagem estornada sai do cálculo e o card volta para a validada anterior.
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

36. A perda declarada **grava o custo por unidade no momento da declaração** **(corrigido)**. Corrigir a quantidade ou a unidade recalcula o total com o mesmo custo; insumo sem custo na hora fica sem valor, e o card avisa quantas estão assim. O card, a divisão por causa e a aba "Perdas declaradas" leem o mesmo valor, no lugar da estimativa pelo custo de agora (revê a Inventory 29). Aceito: um custo errado na hora fica gravado; o caminho é cancelar e declarar de novo.

### G. Arquitetura, dependência e revisões do design (2026-12-03)

Decisões 37 e 38 foram escolhidas pelo usuário entre três opções (recomendação A nas duas). As de 39 a 52 vêm do preview aprovado no Figma (`figma/LINKS.md`) e **revisam** as decisões citadas; as 49 a 52 e as marcadas **(leve)** eram recomendações do agente e foram **confirmadas pelo usuário em bloco em 2026-12-03**, com os gráficos em SVG próprio, sem biblioteca (51).

37. **Módulo `dashboard` no backend, uma rota por seção.** Novo módulo `backend/src/modules/dashboard`, só leitura e só admin (`403 FORBIDDEN_ROLE` para os demais). Cada seção do painel tem a própria rota e falha sozinha. O módulo lê os outros **só pelo `public.py`** (F22); o que ainda não existe ali ganha uma spec curta de contrato no módulo dono (F17, F19 a F21). Respostas sem cache (`NO_STORE_PREFIXES`).
38. **A implementação só começa depois que a `feat/count-and-label` entrar na `develop`.** As specs são escritas agora, lendo o código de `origin/feat/count-and-label`; a `feat/dashboard` recebe a `develop` e o PR do dashboard sai sem a contagem.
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
51. **Tokens** (leve): na implementação valem os da UI-01 (títulos em Plus Jakarta Sans, `primary` `#DC2626`), não os do preview. A tabela do cardápio usa os rótulos e cores da ficha (`Lucrativo`, `Equilibrado`, `Alerta CMV`). Gráficos em SVG na própria feature, sem biblioteca (como a Stock-Count 24, D3).
52. **Período padrão e comparação** (leve): sem dois cortes completos, o seletor abre na semana atual (como a Stock-Count 24, D2). O "intervalo anterior equivalente" é a janela fechada anterior no "Último intervalo entre contagens" e, nos demais modos, o período de mesmo tamanho imediatamente antes. O estoquista abre no Estoque e o cozinheiro em Produções (29), por spec de navegação.
53. **CMV unitário do cardápio: contador de custo incompleto** (revê 19; vem da Tech-spec 20 D1). Toda ficha final tem preço (constraint do banco), então "N fichas sem preço" seria sempre zero. O contador vira **"N fichas com custo incompleto"** (insumo sem custo médio, que entra com custo zero no CMV% da linha). **A confirmar com o usuário.**

## 3. Consequências

### Mapa dos campos (revisão conjunta de 2026-12-03)

"Período" segue o seletor. "Hoje" mostra a posição atual, com data e hora.

| Indicador | Origem | Referência | Sem dados | Clique |
|-----------|--------|------------|-----------|--------|
| CMV do período | Linhas do livro pela data do fato, menos compra e saldo inicial | Período | Espera a próxima contagem completa | Relatório da contagem |
| Valor do estoque no fim | Posição histórica do livro | Período (corte final) | "Sem posição no corte" | Estoque |
| Compras recebidas | Entradas e estornos, pela data do fato | Período | R$ 0,00 | Movimentações |
| Perdas declaradas e causas | Declarações não canceladas, com o custo gravado (36) | Período | R$ 0,00; avisar as sem valor | Aba "Perdas declaradas" |
| Gráfico e diferença entre CMVs | Livro e consumo esperado das vendas | Período | Sem ideal ou sem diferença, com o motivo | Relatório da contagem; Vendas |
| Rosca do estoque | Saldo × custo médio, por categoria | Hoje | Cobertura dos itens sem custo | Estoque por categoria |
| Abaixo do mínimo e zerados | Níveis `below_minimum` e `out_of_stock` | Hoje | 0 | Estoque filtrado |
| Riscos de vencimento | Lotes com saldo | Hoje | 0 | Lotes filtrado |
| Desempenho de vendas | Vendas lançadas | Período | Mensagem curta | Vendas |
| CMV unitário | Ficha atual | Hoje | "Nenhuma ficha com preço" | Fichas técnicas |
| Desvio de rendimento | Ordens concluídas | Período | "Nenhuma ordem concluída" | Produções |
| Confiabilidade do estoque | Relatório da contagem | Última validada | "Nenhuma contagem validada" | Relatório da contagem |
| Maiores compras | Mesma base de "Compras recebidas" | Período | "Nenhuma compra no período" | Movimentações |
| Pendências | Contagem, Vendas, Estoque | Hoje | "Nenhuma pendência" | Tela de cada pendência |

**Revisões do mapa (decisões 39 a 46):** CMV Real e CMV Teórico no lugar de apurado e ideal; selo só em rateado ou estimado; "Desempenho de vendas", "Diferença entre CMVs" e "Vendas atrasadas" não existem para quem nunca lançou venda; "Riscos de vencimento" com Vencidos, Em 24 horas e 2 a 3 dias; "Desvio de rendimento" com a contagem "N de M ordens" e as três faixas, sem lista; "Confiabilidade" com os dois números lado a lado.

## 4. Endpoints e códigos de erro

Prefixo `/api/v1/dashboard`, todas `GET`, só admin, sem cache (decisão 37). Query comum do período: `mode` (`last_interval`, `day`, `week`, `fortnight`, `month`, `custom`), `start` e `end` (datas, só em `custom` e nos modos de dia que o frontend calcula). Seção "hoje" ignora o período e devolve a data e a hora da posição.

| Rota | Seção | Devolve | Spec |
|------|-------|---------|------|
| `/dashboard/context` | Cabeçalho | Período resolvido (início, fim, rótulo), período de comparação, selo (`exact`, `prorated`, `estimated`, `none`), `last_complete_count_at`, `uses_sales` (decisão 42) e se há intervalo entre contagens | Dashboard 01 |
| `/dashboard/financial` | Visão financeira | Quatro cards (CMV, estoque no fim, compras recebidas, perdas declaradas), gráfico por dia (Real e Teórico), diferença entre CMVs e perdas por causa | Dashboard 02 |
| `/dashboard/stock` | Estoque (hoje) | Rosca por categoria e cobertura de custo, abaixo do mínimo (zerados e com saldo) e riscos de vencimento | Dashboard 03 |
| `/dashboard/sales-menu` | Vendas e cardápio | Desempenho de vendas (ranking, `category_id`, cobertura) e CMV unitário (5 maiores, "N fichas sem preço") | Dashboard 04 |
| `/dashboard/production-count` | Produção e contagem | Rendimento (N de M e três faixas) e confiabilidade (não explicado, sobras, 3 maiores, completa ou parcial) | Dashboard 05 |
| `/dashboard/purchases-pending` | Compras e pendências | Maiores compras e pendências (contagem aguardando validação, atrasada, vendas atrasadas, saldo sem custo) | Dashboard 06 |

Contratos de leitura que o módulo consome (spec no módulo dono): `stock_count` (CMV por período, último relatório, pendências), `inventory` (posição, riscos, compras, perdas declaradas com custo), `sales` (já lançou venda, ranking, vendas atrasadas), `recipes` (CMV unitário) e `production` (rendimento).

**Erros** (código estável, `422` para período e `403` para papel):

| Código | Status | Quando |
|--------|--------|--------|
| `FORBIDDEN_ROLE` | `403` | Estoquista ou cozinheiro (como no `stock_count`) |
| `DASHBOARD_PERIOD_INVALID` | `422` | `start` depois de `end`, período acima de 366 dias, `end` depois de hoje ou `custom` sem as duas datas (campo `start` ou `end`) |

Período sem contagem completa, sem venda ou sem dado **não é erro**: a seção responde `200` com o estado vazio e o motivo, como a decisão 49 mostra no desenho.

## 5. Mapeamento das specs

Proposta, a confirmar. Os números dos outros módulos seguem a ponta de `origin/feat/count-and-label` (Inventory 36, Stock-Count 28, Sales 21, Production 21, Transactions 20, Tech-spec 19, NAV 02, UI 17) e **podem mudar no merge** (P8). A coluna "Base" diz o que cada spec consome.

| Ordem | Spec | Módulo | Camada | Conteúdo | Depende de |
|-------|------|--------|--------|----------|------------|
| 1 | Inventory 37 | `inventory` | Backend | Leituras de hoje: valor por categoria com cobertura de custo, abaixo do mínimo com saldo, lotes por faixa (Vencidos, Em 24 horas, 2 a 3 dias), insumos com saldo sem custo, semi com saldo sem lote; filtros novos de Estoque e Lotes (decisões 10 a 12, 34, 44 e 45) | `feat/count-and-label` na `develop` |
| 2 | Inventory 38 | `inventory` | Backend | Posição valorizada em uma data (valor do estoque no fim do período; decisões 3 e 10; P5). Compras recebidas e maiores compras **não** pedem contrato novo: saem do `get_period_ledger_totals` (Stock-Count 18), somadas no `dashboard` (Dashboard 02 e 06) | Inventory 37 |
| 3 | Inventory 39 | `inventory` | Backend | Custo por unidade gravado na perda declarada (migração), correção que recalcula com o mesmo custo, total e divisão por causa no período, contagem das sem valor (decisões 9 e 36; revê a Inventory 29) | Inventory 38 |
| 4 | Inventory 40 | `inventory` | Backend | Período de `GET /inventory/movements` e do resumo pela data do fato (decisão 30) | Inventory 39 |
| 5 | Stock-Count 29 | `stock_count` | Backend | `public.py` com o CMV por período, o último relatório validado (não explicado, sobras, 3 maiores, completa ou parcial), as janelas entre cortes e as pendências de contagem (decisões 2, 6, 21, 22 e 28) | Stock-Count 23 e 18 |
| 6 | Sales 22 | `sales` | Backend | Contrato: já lançou venda (42), desempenho e ranking pela regra de janela (F3, decisões 13 e 15 a 18), esperado em R$ por dia, vendas atrasadas (28) | Sales 20 |
| 7 | Tech-spec 20 | `recipes` | Backend | Contrato: CMV unitário das fichas finais ativas (CMV%, custo, preço, lucro líquido), contagem de fichas com custo incompleto (decisão 53), categorias (decisões 14 e 18 a 20) | Tech-spec 17 |
| 8 | Production 22 | `production` | Backend | Contrato: rendimento por período das ordens concluídas (N de M e faixas); filtros de Produções por conclusão e rendimento (decisões 24, 25 e 46) | Production 20 |
| 9 | Dashboard 01 | `dashboard` | Backend | Módulo, papel admin, período, comparação, `GET /dashboard/context` e `DASHBOARD_PERIOD_INVALID` (decisões 2, 4, 6, 31, 37, 40 e 52) | 5, 6 |
| 10 | Dashboard 02 | `dashboard` | Backend | `GET /dashboard/financial` (decisões 3, 5, 7, 9, 39 a 43) | 3, 5, 9 |
| 11 | Dashboard 03 | `dashboard` | Backend | `GET /dashboard/stock` (10 a 12, 44 e 45) | 1, 9 |
| 12 | Dashboard 04 | `dashboard` | Backend | `GET /dashboard/sales-menu` (13 a 20, 42) | 6, 7, 9 |
| 13 | Dashboard 05 | `dashboard` | Backend | `GET /dashboard/production-count` (21 a 25, 46 e 47) | 5, 8, 9 |
| 14 | Dashboard 06 | `dashboard` | Backend | `GET /dashboard/purchases-pending` (26 a 28) | 1, 2, 5, 6, 9 |
| 15 | NAV 03 | `nav` | Frontend | Painel só do admin; estoquista começa no Estoque e o cozinheiro em Produções (decisão 29), com guarda que redireciona para a página inicial do papel | `feat/count-and-label` |
| 16 | Dashboard 07 | `dashboard` | Frontend | Feature, rota, cabeçalho B, seletor, `store`/`service`, estados de carregamento, erro e vazio (48 e 49; sem frame para carregando, erro e acesso negado) | 9, 15 |
| 17 | Dashboard 08 | `dashboard` | Frontend | Visão financeira: cards, gráfico CMV Real × Teórico, diferença e perdas por causa (P1, E1 a E4) | 10, 16 |
| 18 | Dashboard 09 | `dashboard` | Frontend | Estoque: rosca, abaixo do mínimo e riscos de vencimento | 11, 16 |
| 19 | Dashboard 10 | `dashboard` | Frontend | Vendas e cardápio, e o card informativo de quem nunca lançou venda (P2, P2-A) | 12, 16 |
| 20 | Dashboard 11 | `dashboard` | Frontend | Produção e contagem: rendimento e confiabilidade | 13, 16 |
| 21 | Dashboard 12 | `dashboard` | Frontend | Compras e pendências | 14, 16 |
| 22 | Inventory 41 | `inventory` | Frontend | Estoque: filtros novos na URL ("com saldo, abaixo do mínimo", "saldo sem custo"). O filtro "2 a 3 dias" de Lotes mora na Production 23, porque Lotes é da feature `production` | 1, 18 |
| 23 | Transactions 21 | `transactions` | Frontend | Movimentações: período pela data do fato e o atalho da aba "Perdas declaradas" no mesmo período (decisões 30 e 32) | 4 |
| 24 | Production 23 | `production` | Frontend | Produções: filtro de período pela conclusão e de rendimento (atalho da decisão 46); Lotes: filtro "2 a 3 dias" (decisão 44) | 8 |

**Verificação final ponta a ponta** (skill `verify`): intervalo exato com vendas, vendas parciais, sem vendas, primeira contagem, período rateado e estimado, e cada atalho abrindo a mesma população do contador. Vai no roteiro, depois do design completo.

## 6. Pontos pendentes

- ~~P1. Lucro na tabela do cardápio.~~ Fechado na decisão 20.
- ~~P2. Dependência do relatório por contagem.~~ Fechado: a Stock-Count 18 está concluída na `feat/count-and-label` (F16). Falta o contrato público (F17, Stock-Count 29).
- ~~P3. Compras e Qualidade dos Dados.~~ Fechado nas decisões 26 a 28.
- ~~P4. Revisão conjunta dos campos.~~ Fechada: mapa da §3 e decisões 29 a 36.
- **P5. A conferir na Inventory 38:** a posição histórica valorizada do estoque no fim do período (decisões 3 e 10). A baixa por contagem e o ideal já estão na `feat/count-and-label` (F15, F19).
- **P6. Dependências de outras entregas:** a `feat/count-and-label` na `develop` (decisão 38). Do que falta mesmo depois dela: filtros novos em Lotes e Estoque (F14), data do fato no filtro de Movimentações (decisão 30) e custo gravado na perda declarada, com migração (decisão 36), todos no mapa da §5.
- ~~P7. Preview no Figma.~~ Aprovado em 2026-12-03 (`figma/LINKS.md`).
- **P8. Numeração das specs dos outros módulos:** conferir os números no merge da `feat/count-and-label`, para não colidir com a série dela.
- **P9. Sem frame (pedir à sessão de design antes das specs de frontend):** carregando, erro e acesso negado; gráfico em %; "Menos vendidos"; filtro de categoria aberto; seletor em Dia, Semana, Quinzena e Mês; telas de destino dos atalhos; tablet e celular.

- **P10. Divergências das specs escritas, a validar (2026-12-03):**
  - **Consulta do período.** A API recebe `mode`, `anchor`, `start` e `end` (e o backend resolve semana, quinzena e mês pelo calendário), em vez de datas prontas e do rótulo do período que a §4 supunha (Dashboard 01 D2 a D5). Evita repetir a regra de calendário no frontend.
  - **Comparação** de cada modo e a regra do intervalo anterior: Dashboard 01 D4.
  - **Tom da "Diferença entre CMVs"** neutro (Dashboard 02 D4) e o conteúdo do `ReportRef` (D7).
  - **"Não explicado" e "Sobras encontradas"**: não explicado = soma das diferenças positivas (falta) e sobras = soma do módulo das negativas, só nos itens comparados (Dashboard 05 D1).
  - **"Menos vendidos"** já pronto no backend (Dashboard 04 D1); falta só o frame (P9).
  - **Decisão 53** (contador "custo incompleto"): Tech-spec 20 D1.
  - **Inventory 37 D7**, **Inventory 39** (retroalimentação das perdas já gravadas) e **Inventory 40** (nomes dos parâmetros `created_from`/`created_to` mantidos).
  - **Filtro de Lotes "2 a 3 dias"** movido da Inventory 41 para a Production 23 (feature `production`).
  - **NAV 03**: guarda de rota no `features/auth/route.ts` e menu do cozinheiro sem "Painel" (muda testes do `router.test.ts`).
  - **Propostas sem frame (P9)** marcadas como "proposta" nas specs de tela: estados de carregando, erro e acesso negado, categoria aberta, seletor nos modos Dia a Mês, destinos e tablet/celular.

## 7. Fora do escopo (registrado)

- ~~Specs: só depois do acordo fechado e do design aprovado.~~ O design foi aprovado e o acordo está em fechamento; as specs vêm depois da confirmação das decisões leves.
- Metas de CMV configuráveis por empresa.
- Ranking de fornecedores, até existir o módulo Compras.
