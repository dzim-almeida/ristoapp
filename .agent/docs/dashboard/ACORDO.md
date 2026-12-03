# Acordo — dashboard

_Última atualização: 2026-12-03 · Status: em discussão (campos fechados; falta o preview no Figma e o fechamento)_

## 1. Contexto

### 1.1. Material lido

- Documento do usuário "RistoApp • Dashboard de estoque: decisões de produto e próximos passos" (2026-12-03), fora do repositório.
- Frame do painel no Figma (`1307:3821`), que orienta disposição, proporções e hierarquia. Os números e os textos dele não valem como regra.
- Branch `feat/count-and-label`, commit `8874942`.

### 1.2. Fatos do sistema que moldaram as decisões

| # | Fato | Fonte |
|---|------|-------|
| F1 | A validação da contagem já grava no livro, mas a série está incompleta: 3 testes falham e o estorno (Stock-Count 17) e o relatório (18) não foram escritos | `stock_count/services/validation.py`, `PROGRESSO-CONTAGEM-E-ETIQUETA.md` |
| F2 | A venda não baixa estoque: grava o consumo esperado pela ficha do dia, com o custo daquele momento | Sales 20, `sales/database/model.py` (`SalePostingLine`) |
| F3 | Um lançamento só conta numa janela quando o período inteiro dele cabe nela. Dia sem lançamento deixa a janela sem comparação | `sales/services/expected.py` |
| F4 | A ficha classifica o CMV% em Rentável (< 28), Equilibrado (28 a 35) e Alerta (> 35) | `recipes/constants.py`, `recipes/costing.py` (`health_of`) |
| F5 | CMV% da ficha = custo de insumos por porção ÷ preço. Lucro líquido unitário = preço − custo consolidado por porção (insumos, mão de obra, adicionais e taxas) | `recipes/costing.py` (`final_dish_financials`) |
| F6 | A ficha guarda só o `is_active` atual, sem histórico | `recipes/database/model.py` |
| F7 | O bruto só baixa na contagem: a diferença contada inclui o consumo normal, e a acuracidade deu lugar ao "não explicado" | ADR-002 do `stock-count`, decisão 29 revista; 114, 116 e 118 |
| F8 | A tela de resultado da contagem mantém a acuracidade (R14) | `stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md` |
| F9 | Rendimento baixo é desvio abaixo de −20% sobre o planejado | `production/constants.py`, `production/services/closing.py` |
| F10 | Não há fornecedor em nenhum model, e `purchasing` é uma tela provisória | models do backend, `features/purchasing` |
| F11 | A perda declarada não grava linha no livro e não guarda custo. A lista dela já mostra ao admin um valor estimado pelo custo médio de agora. A tabela ainda não está na `develop` nem na `main` | `inventory/database/model.py` (`StockDeclaredLoss`), `inventory/services/declared_losses.py` (`_outs`), Inventory 29 |
| F12 | O período de Movimentações filtra pela data do lançamento, não pela data do fato | Inventory 29 §4, `inventory/database/repository.py` |
| F13 | A rota do Painel não tem `roles`: todos os papéis a abrem, e ela é a home. O cozinheiro não vê números de estoque | `features/dashboard/route.ts`, decisão 122 das contagens |
| F14 | Lotes só filtra Válido, Vencendo (< 24 h), Vencido e Esgotado, sem guardar na URL. Estoque não filtra saldo sem custo | `inventory/schemas/lots.py`, `inventory/schemas/items.py` |

## 2. Decisões

### A. Abertura, período e visão financeira

1. O painel responde: custo do consumo no último período medido, estoque de hoje e insumos ou lotes que pedem atenção. Funciona sem vendas lançadas.
2. O painel abre no último intervalo exato entre duas contagens completas validadas. O seletor atua nos indicadores de período e no gráfico; estoque e alertas mostram a posição atual, com data própria.
3. Quatro cards: CMV do período (R$, datas e selo de precisão; % só com faturamento positivo e comparável), valor do estoque no fim do período (posição histórica no corte; sem ela, informar), compras recebidas (data de recebimento, considerando estornos) e perdas declaradas (declarações válidas com custo; avisar quando parte não tem valor).
4. Variação só contra o intervalo anterior equivalente. Verde e vermelho só quando a leitura é favorável ou desfavorável com justificativa. Base anterior zero: diferença em R$. Histórico ausente, incompleto ou estimado: sem comparação.
5. Gráfico "CMV apurado × CMV ideal pelas vendas". Apurado pelas movimentações na data do fato; ideal pelo vendido, com o custo daquelas vendas. Abre em R$; % exige receita positiva e cobertura compatível.
6. Precisão: **Exato** entre cortes validados, **Rateado** na parte de um intervalo fechado, **Estimado** depois do último corte (com base fechada suficiente). Só com a primeira contagem completa: mostrar a data do corte e esperar a próxima.
7. Card "Diferença entre CMVs" = apurado − ideal (em % do mesmo faturamento, em pontos percentuais). Vendas parciais ou ausentes: sem diferença global, com o motivo.
8. A faixa amarela de cobrança de vendas sai. Entra um card informativo sobre o benefício de importar vendas, com a ação "Consultar vendas" (texto e posição fecham no design).
9. Card "Perdas declaradas por causa", mesma base do card do topo, causas do acordo da contagem, atalho para a aba "Perdas declaradas" no mesmo período (decisão 32). Descarte de lote de semi-preparado fica fora.

### B. Valor e saúde do estoque

10. Rosca por categoria à esquerda, com o valor registrado atual no centro; a categoria abre o Estoque filtrado. Saldo positivo sem custo: mostrar o valor conhecido e a cobertura. Data e hora da posição e data da última contagem completa.
11. "Estoque abaixo do mínimo" com os zerados incluídos e explícitos; cada número abre exatamente a mesma população.
12. "Riscos de vencimento" em lotes com saldo: Vencidos, até 3 dias (inclui hoje) e de 4 a 7 dias, pelo dia local do restaurante. Aviso condicional de semi-preparado com saldo sem lote.

### C. Vendas e cardápio (2026-12-03)

13. A seção mantém os dois cards, cada um com a sua referência de tempo: "Desempenho de vendas" segue o período; "CMV unitário do cardápio" é a **Ficha atual** e não segue o seletor.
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
24. "Desvio de rendimento": o contador usa o selo atual de rendimento baixo (abaixo de −20%), como "N de M ordens com rendimento baixo". A lista mostra as 4 receitas com pior desvio médio, mesmo acima de −20%.
25. O rendimento segue o seletor e considera só ordens concluídas (a perda das canceladas já está em "Perdas declaradas"). Desvio por receita ponderado pelo volume: (total obtido − total planejado) ÷ total planejado. Só percentual, sem R$, com atalho para Produções.

### E. Compras e pendências (2026-12-03)

26. A seção se chama "Compras e Pendências".
27. No lugar dos fornecedores, "Maiores compras do período": os 5 insumos com maior valor recebido, com a mesma base do card "Compras recebidas" (data de recebimento, descontando estornos) e atalho para Movimentações no mesmo período.
28. O card "Pendências" mostra só o que pede ação: contagens aguardando validação, contagens atrasadas, vendas atrasadas ("lançadas até DD/MM", pelo ritmo configurado em Vendas) e insumos com saldo sem custo. Reflete hoje, fora do seletor. Pendência zerada some; sem nenhuma, "Nenhuma pendência". Quem nunca lançou venda não vê a de vendas.

### F. Acesso, datas e ajustes da revisão (2026-12-03)

29. O Painel é só do admin. O estoquista começa no Estoque e o cozinheiro em Produções.
30. Movimentações passa a filtrar o período pela **data do fato**, para o clique do painel bater com o card.
31. Períodos do seletor: "Último intervalo entre contagens" (padrão), Dia, Semana, Quinzena, Mês e Datas livres, pelas regras das decisões 131 e 132 das contagens (dia vira às 4 h). Substitui os atalhos do desenho.
32. "Ver perdas declaradas" abre a aba "Perdas declaradas" de Movimentações, porque a declaração não gera movimentação.
33. Lotes e Validade ganha os filtros "até 3 dias" e "4 a 7 dias".
34. Estoque ganha o filtro "saldo sem custo".
35. Os cliques no CMV apurado abrem o relatório da contagem.

36. A perda declarada **grava o custo por unidade no momento da declaração** **(corrigido)**. Corrigir a quantidade ou a unidade recalcula o total com o mesmo custo; insumo sem custo na hora fica sem valor, e o card avisa quantas estão assim. O card, a divisão por causa e a aba "Perdas declaradas" leem o mesmo valor, no lugar da estimativa pelo custo de agora (revê a Inventory 29). Aceito: um custo errado na hora fica gravado; o caminho é cancelar e declarar de novo.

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

## 4. Endpoints e códigos de erro

_A preencher no fechamento._

## 5. Mapeamento das specs

_A preencher no fechamento._

## 6. Pontos pendentes

- ~~P1. Lucro na tabela do cardápio.~~ Fechado na decisão 20.
- **P2. Dependência:** o "não explicado" (decisão 21) vem do relatório por contagem (Stock-Count 18), ainda não escrito.
- ~~P3. Compras e Qualidade dos Dados.~~ Fechado nas decisões 26 a 28.
- ~~P4. Revisão conjunta dos campos.~~ Fechada: mapa da §3 e decisões 29 a 36.
- **P5. Dependência:** conferir a integração completa da baixa por contagem (F1), a posição histórica valorizada e os custos históricos do ideal.
- **P6. Dependências de outras entregas:** Stock-Count 16 (em andamento), 17, 18 e 21 (relatório); Transactions 20 (aba "Perdas declaradas"); filtros novos em Lotes e Estoque (F14); data do fato no filtro de Movimentações (decisão 30); custo gravado na perda declarada, com migração (decisão 36).
- **P7. Preview no Figma:** página separada, na estrutura do desenho `1307:3821`. Conferir intervalo exato com vendas, vendas parciais, sem vendas, primeira contagem, período rateado e estimado, e os atalhos com as mesmas quantidades dos contadores. Depois do aceite, o acordo fecha e vêm as specs.

## 7. Fora do escopo (registrado)

- Specs: só depois do acordo fechado e do design aprovado.
- Metas de CMV configuráveis por empresa.
- Ranking de fornecedores, até existir o módulo Compras.
