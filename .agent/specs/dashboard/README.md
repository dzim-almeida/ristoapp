# Specs do Painel — RistoApp

Módulo `dashboard`, só de leitura. Base: [especificação](../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md), [visão](../../docs/dashboard/VISAO-DE-NEGOCIO.md), [arquitetura](../../docs/dashboard/ARQUITETURA.md), [Figma](../../docs/dashboard/figma/LINKS.md) e [plano dos lotes](../../docs/dashboard/PLANO-DOS-LOTES.md).

**Situação (2026-12-31):** lote 2 **aprovado pelo usuário** ("Aprovo tudo"), com as decisões A a D fechadas. **Concluído em 2026-12-31**: as 14 specs.

A volta das vendas ([Stock-Count 62](../stock-count/completed/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md)) foi liberada pelo usuário em 2026-12-31 e fecha o lote.

## 1. Lote 2 — backend, na ordem

| Ordem | Spec | O que entrega, em uma linha | Situação | Depende de |
|-------|------|-----------------------------|----------|------------|
| 1 | [Stock-Count 73](../stock-count/completed/SPEC-73-CLOSINGS-READ-STOCK-COUNT.md) | Quais contagens completas existem, quais ficaram com insumo sem contar e em que grupo cada insumo estava | Concluída (2026-12-31) | — |
| 2 | [Stock-Count 74](../stock-count/completed/SPEC-74-CMV-READING-STOCK-COUNT.md) | Quanto cada ciclo gastou, por insumo e por caminho, e o que as fichas previam | Concluída (2026-12-31) | 1 |
| 3 | [Stock-Count 72](../stock-count/completed/SPEC-72-NESTED-PRODUCTION-STOCK-COUNT.md) | "Produção" com o mesmo valor na Contagem e no Painel (decisão A) | Concluída (2026-12-31) | 2 |
| 4 | [Inventory 71](../inventory/completed/SPEC-71-LOSSES-BY-CAUSE-INVENTORY.md) | Quanto se perdeu por causa: estragou, caiu, venceu | Concluída (2026-12-31) | — |
| 5 | [Inventory 72](../inventory/completed/SPEC-72-DASHBOARD-READS-INVENTORY.md) | Se o grupo conta no CMV, em quantas compras se pagou mais e a compra anterior de cada insumo | Concluída (2026-12-31) | — |
| 6 | [Sales 44](../sales/completed/SPEC-44-DISH-SALES-READ-SALES.md) | Quanto cada prato e cada bebida vendeu, sem contar em dobro uma semana lançada duas vezes | Concluída (2026-12-31) | — |
| 7 | [Tech-spec 39](../tech-spec/completed/SPEC-39-DISH-HEALTH-TECH-SPEC.md) | O selo Lucrativo, Equilibrado ou Alerta com a mesma régua da ficha | Concluída (2026-12-31) | — |
| 8 | [Dashboard 01](./completed/SPEC-01-FOUNDATION-PERIODS-DASHBOARD.md) | O módulo e o campo de período: último ciclo, novembro, ciclo em aberto, e o que ficou de fora | Concluída (2026-12-31) | 1 |
| 9 | [Dashboard 02](./completed/SPEC-02-CMV-DASHBOARD.md) | Números do topo, estoque, caminho do CMV, perdas, grupos e resultado por ciclo | Concluída (2026-12-31) | 2, 4, 5, 6, 8 |
| 10 | [Dashboard 03](./completed/SPEC-03-ITEMS-LIST-DASHBOARD.md) | Os insumos de cada grupo e a página "Ver todos" | Concluída (2026-12-31) | 9 |
| 11 | [Dashboard 04](./completed/SPEC-04-DISHES-DASHBOARD.md) | O gráfico e a lista de pratos | Concluída (2026-12-31) | 6, 7, 8 |
| 12 | [Dashboard 05](./completed/SPEC-05-PURCHASES-DASHBOARD.md) | O que encareceu, de quem se comprou mais e onde se pagou mais caro | Concluída (2026-12-31) | 5, 8 |
| 13 | [Dashboard 06](./completed/SPEC-06-FULL-EXAMPLE-DASHBOARD.md) | O novembro do exemplo conferido número a número, com e sem vendas | Concluída (2026-12-31) | 1 a 12 |
| 14 | [Stock-Count 62](../stock-count/completed/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md) | As vendas voltam ao CMV: CMV %, "Vendas" e gasto acima do previsto. Commit próprio, fácil de desfazer; a suíte do backend uma vez | Concluída (2026-12-31) | todas |

Um commit por spec, na `feat/dashboard`. Por spec, só os testes dos arquivos dela; a suíte do backend roda uma vez, na 14, com as vendas ligadas ([plano](../../docs/dashboard/PLANO-DOS-LOTES.md) §2). O Painel funciona com a chave ligada ou desligada: ela é o caminho de volta.

## 1.1. Lote 3 — telas, na ordem

**Situação (2026-12-31):** **concluídas**, na ordem abaixo. Tinham sido **aprovadas pelo usuário** ("Aprovo, pode implementar em um sessão dedicada com opus 5.6"), sem ressalvas. Valem as recomendações apresentadas com as specs, e tudo o que elas marcam como "a aprovar" está aprovado como está escrito:

1. O grupo se chama "Preparos"; "Produção" fica só no caminho do CMV.
2. A causa "Vencida" é lilás.
3. Quem não é admin e abre `/painel` vai para o início do seu perfil.
4. As frases de fornecedores não têm artigo antes do nome.
5. O gráfico agrupado por mês tem o título "Resultado por mês".
6. Os textos, estados e filtros sem desenho no Figma ficam como nas specs.

| Ordem | Spec | O que entrega, em uma linha | Situação | Depende de |
|-------|------|-----------------------------|----------|------------|
| 1 | [UI 22](../components/completed/SPEC-22-DASHBOARD-BASE-UI.md) | Cores de gráfico, número grande, painel suspenso e painel inferior nos componentes base | Concluída (2026-12-31) | — |
| 2 | [Dashboard 07](./completed/SPEC-07-FRONT-FOUNDATION-DASHBOARD.md) | Ler as rotas, guardar o período no endereço e escrever valores e datas sempre igual | Concluída (2026-12-31) | 1 |
| 3 | [Dashboard 08](./completed/SPEC-08-FRONT-PERIOD-FIELD-DASHBOARD.md) | O campo do período, com meses, anos e Personalizado | Concluída (2026-12-31) | 1, 2 |
| 4 | [NAV-03](../nav/completed/SPEC-03-HOME-BY-ROLE-NAV.md) | Admin abre no Painel, estoquista em Estoque, cozinheiro em Produções | Concluída (2026-12-31) | — |
| 5 | [Dashboard 09](./completed/SPEC-09-FRONT-PAGE-NUMBERS-STOCK-DASHBOARD.md) | A página: os quatro números, os avisos, os estados e o Estoque contado | Concluída (2026-12-31) | 1 a 4 |
| 6 | [Dashboard 10](./completed/SPEC-10-FRONT-PATH-LOSSES-DASHBOARD.md) | Onde foi gasto: CMV por caminho e perdas por causa | Concluída (2026-12-31) | 5 |
| 7 | [Dashboard 11](./completed/SPEC-11-FRONT-GROUPS-DASHBOARD.md) | Grupos e insumos, com a conta de cada um | Concluída (2026-12-31) | 5 |
| 8 | [Dashboard 12](./completed/SPEC-12-FRONT-DISHES-CHART-DASHBOARD.md) | O gráfico de pratos | Concluída (2026-12-31) | 5 |
| 9 | [Dashboard 13](./completed/SPEC-13-FRONT-PRICES-SUPPLIERS-DASHBOARD.md) | O que encareceu e de quem se comprou | Concluída (2026-12-31) | 5 |
| 10 | [Dashboard 14](./completed/SPEC-14-FRONT-CYCLE-RESULTS-DASHBOARD.md) | O resultado de cada ciclo | Concluída (2026-12-31) | 5, 8 |
| 11 | [Dashboard 15](./completed/SPEC-15-FRONT-LIST-PAGES-DASHBOARD.md) | As quatro páginas "Ver todos" e a conferência do lote | Concluída (2026-12-31) | 3 a 10 |

Por spec, só os testes dos arquivos dela; a suíte do frontend roda uma vez, na última.

## 2. Rotas

Todas `GET /api/v1/dashboard/...`, só admin, com os mesmos parâmetros de período.

| Rota | Conteúdo | Spec |
|------|----------|------|
| `/periods` | Opções do filtro e o período escolhido, com datas e avisos | 01 |
| `/cmv` | Tudo o que sai dos ciclos | 02 |
| `/items` | Insumos, paginado | 03 |
| `/dishes/chart` | Pontos do gráfico | 04 |
| `/dishes` | Pratos, paginado | 04 |
| `/purchases` | Preço dos insumos e fornecedores, os 5 maiores | 05 |
| `/prices` | Preços, paginado | 05 |
| `/suppliers` | Fornecedores, paginado | 05 |

## 3. Decisões do usuário

**A, B e C: aprovadas em 2026-12-31**, com a recomendação ([visão](../../docs/dashboard/VISAO-DE-NEGOCIO.md) §7, decisões 23 a 25). **D: fechada em 2026-12-31**, com outra resposta: nada a fazer (decisão 26).

| # | Pergunta | Recomendação e motivo | Alternativas descartadas |
|---|----------|-----------------------|----------------------------|
| **A** | Um caldo usado num molho conta duas vezes em "Produção". Quem corrige? | **Contagem e Painel, com o mesmo valor.** Quem clica no CMV do Painel cai na Contagem: dois valores para "Produção" tirariam a confiança. O total do CMV não muda | *Só o Painel:* a Contagem fica como está e os dois números diferem quando há preparo dentro de preparo. A Stock-Count 72 é descartada |
| **B** | O que o gráfico de Pratos mostra quando faltam vendas em parte do período? | **As quantidades dos ciclos com vendas confiáveis, dizendo quantos** ("vendas de 1 de 2 ciclos"). Sem nenhum, a ficha de hoje. É a mesma regra do CMV % (decisão 222) e mantém o desenho aprovado (tela 6) | *Tudo ou nada:* um dia faltando tira as quantidades do período inteiro. Muda uma condição na Dashboard 04 §6.1. *Somar o que foi lançado:* conta em dobro uma semana lançada duas vezes. Muda a Sales 44 e a Dashboard 04 |
| **C** | O sistema já grava "Vencida" como causa de perda, e o desenho tem seis causas sem ela. Onde ela aparece? | **Causa própria, "Vencida", só quando existir.** É a perda que mais se evita comprando menos, e somá-la a outra a esconde. O desenho ganha uma sétima cor | *Dentro de "Estragou":* mantém as seis causas do desenho. Muda uma linha na Dashboard 02 §6.5. *Dentro de "Sem causa informada":* diz que falta uma causa que foi informada |
| **D** | O que fazer com vendas antigas de pratos com mais de uma porção? | **Nada.** Resposta do usuário: "Não se preocupa com isso, tá? Porque isso já foi corrigido no sistema e não tem nenhum restaurante hoje que tem esse problema." Informação dele, não conferida em banco | Relançar desde a última contagem completa; relançar todo o histórico |

## 4. Bloco da tela → campo → rota

Conferido com os textos dos frames do Figma em 2026-12-31. "Tela" = a tela monta a frase com os campos.

| Bloco e telas | O que aparece | Campo | Rota |
|---------------|---------------|-------|------|
| **Campo do período** (todas) | "Novembro · 2 ciclos", "Último ciclo", "Ciclo em aberto", "Desde o início do uso" | `selected.period`, `stage`, `first_month`, `last_month`, `year`, `cycles` | `/periods` |
| | "26/10 a 03/12", "desde 03/12", "até hoje" | `selected.start_day`, `end_day`, `stage` | `/periods` |
| **Lista do filtro** (10, 10-2) | Último ciclo, Últimos 3 ciclos, com datas | `last_cycle`, `last_3_cycles` | `/periods` |
| | Meses com "2 ciclos" ou "sem ciclo" | `months` (mês ausente = sem ciclo) | `/periods` |
| | "Setembro a novembro"; anos; "Desde 03/12, sem CMV" | `last_3_months`; `years`; `open_since` | `/periods` |
| **Personalizado** (10-1) | Contagens, "Incompleta", "3 ciclos · 12/10 a 03/12" | `counts[]` com `complete` e `closes_cycle` | `/periods` |
| **Avisos do período** (7, 8, 9, 14) | Em aberto, primeira contagem, nenhuma contagem, mês sem ciclo | `selected.stage`, `start_day` | `/periods` |
| | "Dois ciclos ficaram fora…: 3 insumos não foram contados em 09/11", "Ver contagem" | `selected.excluded[]` | `/periods` |
| **Aviso das vendas** (6, 6-1) | "Faltam vendas de 4 dias" | `sales.status`, `reasons`, `missing_days_count` | `/cmv` |
| | "Ele vai de 01/12 a 06/12", "Ver lançamento" | `sales.crossing_postings[]` | `/cmv` |
| **Números do topo** (1 a 9) | CMV, estoque, compras e perdas | `summary` | `/cmv` |
| **Estoque contado** (1 a 9, 14) | Total, "Na contagem de 03/12 · CT-0021", grupos com valor e % | `stock.count`, `total`, `groups[]` | `/cmv` |
| | Cor do bloco | `groups[].group.color_position`, `kind` | `/cmv` |
| **CMV por caminho** (1 a 6, 14-2) | Vendas, Produção, Perdas, Ajustes e outras saídas, Não explicado, total | `path` | `/cmv` |
| | "Não lançadas" · "Incompletas" · "Saída sem registro" | `path.sales` nulo e `sales.status` | `/cmv` |
| **Perdas por causa** (1 a 9) | Total, "6 causas", valor de cada | `losses` | `/cmv` |
| | Datas do link para Movimentações | `selected.start_day`, `end_day` | `/periods` |
| **Grupos e insumos** (1 a 6, 14) | "Estoque inicial + compras · estoque final", CMV, % | `groups.rows[]` com `in_block` | `/cmv` |
| | Preparos: "+ produzido − saiu" | `produced_value`, `left_value` | `/cmv` |
| | "+ ajuste de custo R$ 300"; CMV negativo | `cost_adjustments_value`; `cmv` | `/cmv` |
| | "Outros 5 grupos"; Total; "Limpeza, fora do CMV"; "3 grupos" | `groups.others`; `total`; `outside`, `outside_purchases_value` | `/cmv` |
| | Grupo aberto e "Ver os 18 insumos" | linhas e `meta.total_items`, com `group_id` e `page_size=5` | `/items` |
| **Pratos** (todas, 14-1) | Pontos, dica, tamanho | `dishes[]`: `cost`, `cmv_percent`, `health`, `sold` | `/dishes/chart` |
| | "com os valores das fichas de hoje" | `source` | `/dishes/chart` |
| | "3 pratos fora do gráfico" | `out_of_chart` | `/dishes/chart` |
| **Preço dos insumos** (1 a 9, 14) | "Comparado com outubro", "com a compra anterior" | `prices.comparison` | `/purchases` |
| | %, "R$ 420,00 a mais", "R$ 62,00 → R$ 67,00 por kg", "Última compra em 12/09" | `prices.rows[]` | `/purchases` |
| **Fornecedores** (1 a 9) | Total, 5 maiores, "Outros 3", "Sem fornecedor" | `suppliers` | `/purchases` |
| | "Pago acima do menor preço: R$ 120" e a frase | `overpaid_value`, `overpaid_items_total`, `top_overpaid` | `/purchases` |
| **Resultado por ciclo** (1 a 6, 14) | Pontos, ciclo anterior, por mês | `results.cycles[]`, `months[]`, `chart_by`, `chart_unit` | `/cmv` |
| | Tabela, subtotal do mês e total | `cycles[]`, `months[]`, `total` | `/cmv` |
| | "Faltam vendas de 4 dias", "Lançamento cruza" | `cycles[].sales` | `/cmv` |
| | "3 insumos não contados em 09/11", "Incompleta", "Fora dos dados" | `cycles[].excluded`, `missing_at` | `/cmv` |
| | "24 dias", R$ por ciclo (tela 5) | `cycles[].days`, `cmv` | `/cmv` |
| **Ver todos: por insumo** (11) | Colunas, busca, grupo, ordem, "1 a 20 de 186" | `ItemRowOut` e `meta` | `/items` |
| **Ver todos: por grupo** (11-1) | Até 11 linhas | `groups.rows[]` | `/cmv` |
| **Ver todos: pratos** (11-1) | Custo, CMV %, situação, vendidos, "Sem preço próprio", "Ficha sem custo" | `DishRowOut` com `issue` | `/dishes` |
| **Ver todos: preços** (11-1) | Antes, agora, variação, "84 kg", diferença | `PriceRowOut` | `/prices` |
| **Ver todos: fornecedores** (11-1) | Comprado, %, pago acima, "Sem comparação" | `SupplierRowOut` | `/suppliers` |

Os estados de carregando e erro (14) são da tela: uma rota que falha afeta só os blocos dela.

### 4.1. Dados que o contrato traz e o Figma ainda não desenha

Textos para o usuário aprovar no lote 3. O dado existe em todos os casos.

| Situação | Campo |
|----------|-------|
| Insumo cadastrado com saldo no meio do ciclo: "+ saldo inicial" na conta do grupo | `initial_balance_value` |
| Período que pula um ciclo incompleto: o estoque mudou nos ciclos que ficaram de fora | `outside_change_value` |
| Comparação desligada, se um dia for preciso voltar atrás: "Não lançadas" seria falso para quem lançou | `sales.status = "off"` |
| Quantos ciclos entraram no CMV %, no previsto e nos pratos | `cycles_with_revenue`, `cycles_with_quantities`, `cycles_with_sales` |
| Outros motivos de falta de vendas: dia não confirmado, período repetido, lançamento sem valor | `sales.reasons` e as listas |
| "Acima do previsto" pode estar maior que o real. São o **maior valor entre os ciclos**, não o total do período: não mostrar o número. Texto sugerido, com qualquer um acima de zero: "Pode estar maior que o real: há produtos ignorados ou pratos sem custo completo nas vendas." | `ignored_products`, `missing_cost_products` |
| Custo estimado do prato | `estimated` |
| Grupo apagado, sem cor | `kind = "removed"` |
| A causa "Vencida" (decisão C, aprovada; falta a cor) | `cause = "expired"` |

**Limite conhecido:** o link "Ver perdas em Movimentações" lista as perdas de todos os grupos, inclusive os que não contam no CMV (uma perda de Limpeza, por exemplo). O total do Painel usa só os grupos do CMV, como o resto da tela.
