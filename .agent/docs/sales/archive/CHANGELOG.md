# sales — Histórico de alterações (arquivo)

Entradas antigas movidas de [`../CHANGELOG.md`](../CHANGELOG.md) por `.agent/tools/rotate_changelogs.py`, da mais nova para a mais antiga.

## 2026-12-31 — Sales 36: tabelas de produtos vendidos e de consumo esperado (frontend)
**Módulos afetados:** sales (frontend). Sem frame no Figma.
### Adicionado
- `ProductsTable` (no lugar da `PairingTable`): filtro de situação, "Vendido" numa coluna só, ações ao lado do produto abaixo de 1280 px, cartões no celular, ficha inativa na sugestão e foco na próxima linha depois de ligar.
- `ConsumptionTable` para a conferência e o detalhe: do insumo mais caro para o mais barato, % do total e "Sem custo"; vinte por página.
### Alterado
- Nomes da remodelagem (ligação, "A ligar", "Comprado") e preço por unidade como "R$ 25,00 / kg".
### Removido
- `ReviewItemsTable` e `PostingItemsTable`.

## 2026-12-31 — Sales 35: consumo com produtos a ligar e colunas reconhecidas no erro (backend)
**Módulos afetados:** sales (backend). Sem migração.
### Adicionado
- `POST /postings/preview?partial=true`: produto sem ligação fica fora do consumo e conta em `pending_products`; a cobertura é do relatório inteiro. O lançamento continua exigindo tudo ligado.
### Alterado
- `IMPORT_COLUMNS_NOT_FOUND` diz quais colunas faltam e devolve as reconhecidas em `details` (`detected.*`).

## 2026-12-31 — Sales 34: sugestão de item de revenda e ficha inativa (backend)
**Módulos afetados:** sales (backend). Sem migração.
### Adicionado
- A sugestão procura também nos itens de revenda (até 500, em `un`); no empate vale a ficha. "Aceitar todas" liga os de confiança alta.
- `inactive_recipe` no produto sem ligação e sem sugestão segura, quando uma ficha inativa tem o mesmo nome ou quase.

## 2026-12-31 — Sales 33: o dia operacional em todo o módulo (backend)
**Módulos afetados:** sales (backend). Sem migração.
### Alterado
- "Hoje" vira às 4 h de São Paulo no ano do código, no mês do cartão, no atraso e no período, por um relógio só (`services/clock.py`).
- `PERIOD_INVALID` recusa início ou fim depois de hoje (antes, depois de amanhã). A data do aviso de arquivo repetido é a de São Paulo.

## 2026-12-31 — Sales 32: faturamento lido nas telas de hoje (frontend)
**Módulos afetados:** sales (frontend). Sem frame no Figma. Verificação no navegador pendente.
### Adicionado
- No envio, a pergunta "por unidade ou total?", o faturamento lido e os valores não lidos; na conferência, os produtos sem valor com a caixa de confirmação; no detalhe, "Faturamento a confirmar" com o botão e quem confirmou; o cartão "Faturamento" na conferência e no resultado.
- Sugestão de item de revenda no pareamento (a API passa a mandá-la na Sales 34).
### Alterado
- O histórico troca a coluna "Cobertura" por "Faturamento" (R$, parte com ficha ou revenda, "A confirmar"). "Linhas ignoradas" viram "linhas não lidas", com o motivo e o texto da quantidade.

## 2026-12-31 — Sales 31: faturamento incompleto só vale depois de confirmado (backend)
**Módulos afetados:** sales (backend), stock-count (só a leitura das vendas). Migração `a77b57b483d2`.
### Adicionado
- `POST /postings/{posting_id}/value-confirmation`; `value_confirmed` e `value_unread` no corpo; `missing_value` na conferência; `total_revenue` e `value_pending` na lista; no detalhe, os produtos sem valor e quem confirmou. O produto confirmado em branco não pergunta de novo.
- `SalesSummary.incomplete_value`: lançamento a confirmar tira o faturamento e a parte com ficha da janela; o consumo esperado não muda.
### Alterado
- A migração marca "a confirmar" os lançamentos de arquivo com parte dos produtos sem valor (P2). Faturamento e cobertura gravados não mudam.

## 2026-12-31 — Sales 30: números do relatório e a pergunta do "Valor" (backend)
**Módulos afetados:** sales (backend). Migração `142cf00e0f31` (`value_confirmed` em `sale_column_profiles`).
### Adicionado
- `POST /imports`: `value_question` ("por unidade ou total?"), `value_confirmed` no formulário e nas colunas, `unread_value` nas linhas, `value` e `ambiguous` nas linhas não lidas e o erro `IMPORT_NUMBERS_AMBIGUOUS`.
### Alterado
- A leitura aceita `R$`, espaços e milhar; o número ambíguo segue a pista do arquivo ou não é lido; valor negativo é "não lido"; total ilegível não vira preço × quantidade. Com a pergunta aberta, o arquivo vai sem faturamento.

## 2026-12-31 — Planejamento: remodelagem das telas de vendas (sem código)
**Módulos afetados:** sales, stock-count, components, transactions, inventory (docs)
### Adicionado
- [Acordo](../ACORDO-REMODELAGEM-VENDAS.md) (decisões 229 a 270), 17 specs (Sales 30 a 43, Stock-Count 68 e 69, UI 21) e o [roteiro](../../../specs/sales/ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md): números certos primeiro, depois o lançamento em uma página, depois histórico e detalhe.
### Alterado
- A Stock-Count 62 (religar o CMV %) passa a depender do grupo A. Notas de revisão nas specs e decisões que mudam, e na ADR-005 do `inventory` ("Faturamento" no lugar de "receita" em Vendas).
- O usuário aceitou as cinco recomendações do acordo (P1 a P5). `README.md` reescrito: vendas são só análise e não baixam o estoque.
- `SUMMARY.md`: o aviso de saldo desatualizado não é usado por nenhuma tela desde 2026-12-03.

## 2026-12-30 — Sales 29: valor, dias sem vendas e período repetido (frontend)
**Módulos afetados:** sales (frontend). Sem frame no Figma (decisão do usuário).
### Adicionado
- Registro manual com "Valor total vendido (opcional)"; diálogo "Dias sem vendas" no histórico (também por `/vendas?abrir=dias-sem-vendas`); "São vendas diferentes" na conferência e no detalhe.
- Avisos de dia marcado que a confirmação desfaz e de lançamento sem valor.
### Alterado
- O aviso de período repetido diz o efeito no CMV % em vez de "O sistema só avisa: você decide.". Vendas novas, dias marcados e pares confirmados releem a contagem.

## 2026-12-30 — Sales 28: leitura única das vendas para a contagem (backend)
**Módulos afetados:** sales, stock-count (backend, só os chamadores). Sem migração e sem rota.
### Alterado
- `get_sales_summaries` substitui `get_expected_consumption` e `get_sales_period`: várias janelas em até 4 consultas, com todos os motivos (dias que faltam em intervalos, lançamento que atravessa, par repetido), o faturamento, a parte com ficha e o esperado por insumo.
- Dia marcado como sem vendas conta como coberto; lançamento sem valor tira só o faturamento; período repetido sem confirmação não soma mais. Sai o teto de 366 dias e o dia a dia.
- Com a leitura desligada, CMV e relatório respondem o mesmo de antes.

## 2026-12-30 — Sales 27: confirmar que são vendas diferentes (backend)
**Módulos afetados:** sales (backend). Migração `e212c5a97d18` (tabela `sale_overlap_confirmations`).
### Adicionado
- O par de lançamentos com dias em comum pode ser declarado "vendas diferentes": ao lançar (`overlap_confirmations`) ou depois (`POST /sales/postings/{id}/overlap-confirmation`). Só os ids enviados são gravados; um par que surgiu depois da conferência continua pendente.
- Detalhe com `pending_overlaps` (até 10) e `pending_overlaps_total`; conferência com `overlaps_total`. Lançar sobre período repetido continua permitido.

## 2026-12-30 — Sales 26: dias sem vendas (backend)
**Módulos afetados:** sales (backend). Migração `1634bed524c8` (tabela `sale_closed_days`).
### Adicionado
- `GET`, `POST` e `DELETE /sales/closed-days`, do admin: um dia ou um intervalo de até 31 dias, só dias até hoje (dia operacional, vira às 4 h) e até 366 dias atrás. Dia com venda confirmada recusa (`409 DAY_HAS_SALES`); desmarcar guarda quem e quando.
- Confirmar um lançamento desfaz, na mesma transação, as marcações do período; a conferência avisa antes (`closed_days`).
- Trava consultiva por empresa entre marcar, desmarcar e confirmar.

## 2026-12-30 — Sales 25: total vendido no registro manual (backend)
**Módulos afetados:** sales (backend). Sem migração.
### Adicionado
- `POST /sales/postings` e `/preview` aceitam `revenue` (opcional, maior que zero, até 2 casas) no registro manual: grava `total_revenue = covered_revenue`, com cobertura de 100%. Sem ele, nada muda. Arquivo com `revenue` responde `422` (decisão 219).

## 2026-12-30 — Planejamento: vendas de volta à contagem e ao CMV (sem código)
**Módulos afetados:** sales, stock-count (docs)
### Adicionado
- [Acordo](../ACORDO-VENDAS-E-CMV.md) (decisões 205 a 228) e [ADR-003](../adr/ADR-003-DIA-DE-VENDAS-DO-FECHAMENTO.md): dia de vendas confirmado no fechamento, dia sem vendas, valor no registro manual, período repetido bloqueia o CMV % e a ordem das nove specs.
- As nove specs (Sales 25 a 29 e Stock-Count 59 a 62) e o [roteiro](../../../specs/sales/ROTEIRO-IMPLEMENTACAO-VENDAS-E-CMV.md), aprovados pelo usuário com um ajuste: o CMV % do período usa só os ciclos confiáveis (222). A rota do dia de vendas passou de `PUT` para `PATCH`, pelo contrato da API.

## 2026-12-27 — Sales 24: uma venda é uma porção (backend)
**Módulos afetados:** sales, tech-spec (backend, `recipes`: `portions` no contrato). Sem migração.
### Corrigido
- O consumo esperado de um prato vendido passa a ser o de uma porção, como a ficha calcula custo e preço. Um prato importado com 4 porções esperava 4 vezes mais insumo. A conferência e a confirmação mostram o mesmo número.
- O rendimento antigo de um prato (diferente de 1) também sai da conta.
### Decisões
- Uma venda é uma porção (usuário, 2026-12-27). Lançamentos já gravados não são recalculados.

## 2026-12-27 — Sales 23: custo do prato gravado na venda (backend)
**Módulos afetados:** sales (backend). Migração `5d2b8e60f1a4`.
### Adicionado
- Ao confirmar um lançamento, cada produto guarda o custo de uma unidade, o preço do cardápio (só pratos) e se faltava custo de algum insumo. Mudanças depois da confirmação não alteram esses valores.
### Decisões
- Só vale para lançamentos novos: os antigos ficam sem custo. Nenhuma tela nem resposta da API mudou.

## 2026-12-23 — Sales 22: revenda ligada ao caixa na troca de unidade do insumo (backend)
**Módulos afetados:** sales (backend). Sem migração.
### Adicionado
- Insumo vendido no caixa não troca de unidade: a recusa diz qual produto e pede para desfazer a ligação em Vendas. Lançamentos antigos não mudam.

## 2026-12-21 — Amostra do caixa montada nos testes (testes do backend)
**Módulos afetados:** sales (testes do backend; nenhum código de produção)
### Alterado
- O CSV e o `.xlsx` da amostra "Curva ABC de Vendas" saíram de `anexos/`. Os testes montam os dois em memória por `backend/tests/modules/sales/sales_sample.py`, com as mesmas linhas e valores (Sales 02, Revisão 2). O [acordo](../ACORDO.md) §1.1 registra a remoção.

## 2026-12-13 — Sem tag de módulo no cabeçalho (frontend)
**Módulos afetados:** sales (frontend)
### Alterado
- "Módulo de vendas" sai do cabeçalho do Histórico.

## 2026-12-10 — Nomenclatura: "Produzido" nas telas e mensagens ([ADR-002](../../inventory/adr/ADR-002-NOMENCLATURA-DE-INSUMOS-E-FICHAS.md))
**Módulos afetados:** sales (frontend e mensagens do backend)
### Alterado
- Tabelas de lançamento e de conferência: o selo "Semi-preparado" vira "Produzido".
- Mensagens de erro: "Escolha uma ficha ativa de prato.", "Escolha um insumo comprado ativo." e "Só insumos comprados ativos em unidades (un) podem ser itens de revenda." (Inventory 45). Códigos não mudam.

## 2026-12-04 — Sales 21 Vendas sem baixa nem divergência (telas)
**Módulos afetados:** sales (frontend)
### Alterado
- Histórico (K01): subtítulo "Elas não baixam o estoque", três cartões (Lançamentos no mês, Consumo esperado, Cobertura da receita), cobertura "{x}% unidades" sem a contagem de divergência, selo "Cancelado" e "Cancelar lançamento" no menu da linha; lembrete e notas de rodapé com os textos novos.
- Conferência (K02) e resultado (K03): consumo esperado por insumo (Insumo, Esperado, Custo médio só na conferência, Valor), com busca e filtro "Todos os tipos" no cliente; cartões Fichas inativas e Produtos do caixa; aviso neutro "Este lançamento não baixou nada do estoque".
- Cancelar (K04) pede só a justificativa (10 a 400 caracteres); "Lançamento {código} cancelado. O estoque não mudou."; "Este lançamento já foi cancelado." fica no diálogo.
- Pareamento e Nova venda: "Ignorado" sem "não baixa", "não entra na comparação", "cancelado em".
- Filtro de situação na URL: `?situacao=cancelado` (aceita `estornado`).
### Removido
- Tela, rota, schemas, composables e componentes de divergência; tabela de abaixo do mínimo; senha do estorno. `/vendas/divergencias` redireciona para o histórico com "As divergências não existem mais: as vendas só comparam com a contagem."

## 2026-12-01 — Sales 20 Vendas só para análise
**Módulos afetados:** sales, inventory (contrato de vendas removido)
### Adicionado
- `sales/public.py`: `get_expected_consumption` (esperado por insumo, cada um na sua janela) e `get_sales_period` (cobertura, faturamento e o dia a dia), para a Contagem.
### Alterado
- Confirmar um lançamento não baixa mais o estoque: guarda o esperado pela ficha do dia e o valor pelo custo médio do momento. Conferência, resultado, histórico e cartões perderam saldo, falta e divergência.
- Cancelar um lançamento pede só a justificativa (`POST /sales/postings/{id}/reversal` sem `password`).
### Removido
- Rotas `/sales/shortfalls*`, a tabela `sale_shortfall_resolutions` e as colunas de baixa de `sale_posting_lines` (migração `c41f7a0d9e28`); o contrato de vendas do `inventory` (`sales_ledger.py`).
### Decisões
- Dia sem lançamento é dia faltante (decisão 61), mesmo com o restaurante fechado; limite registrado.

## 2026-11-23 — Divergências à vista
**Módulos afetados:** sales (frontend)
### Alterado
- Com divergência aberta, a página Vendas e o resultado do lançamento mostram acima dos cartões um aviso: quantos insumos (e em quantos lançamentos), o que isso causa e o botão "Resolver divergências".
- O cartão "Divergências abertas" diz "Resolver →" e ganha borda âmbar quando há divergência.
- "Resolver divergências" saiu do menu "Ações" do resultado do lançamento, que fica com "Estornar lançamento".

## 2026-11-22 — Sales 19 Pareamento v2 (telas)
**Módulos afetados:** sales (frontend), components (UI 16)
### Alterado
- Colunas com título: "Produto do caixa", "Qtd.", "Receita" (ou o selo "Sem valor"), "Sugestão do sistema" / "Ligado a" / "Situação" e "Ações".
- A sugestão mostra o destino, a confiança ("Alta confiança", "Revisar", "Sugere ignorar") e o motivo em uma linha; um ícone no cabeçalho explica como ela é feita.
- Ações em três posições fixas nas três abas: "Aceitar" (vermelho, só com sugestão), "Escolher"/"Trocar" e "Ignorar"/"Desfazer".
- "Escolher" e "Trocar" abrem a busca numa faixa sob a linha, com "Cancelar"; a tabela não tem mais um campo aberto por linha.
- Barra de seleção cinza neutra; etiquetas sem ícone de chapéu ou de caixa, na ordem "nome · código".
### Adicionado
- Seleção por linha, grupo e página também em Pareados e Ignorados, com "Desfazer selecionados" (confirmação e uma chamada a `POST /links/undo`).

## 2026-11-22 — Sales 18 Desfazer vários vínculos de uma vez
**Módulos afetados:** sales (backend)
### Adicionado
- `POST /sales/links/undo` `{ rows, codes }`: apaga os vínculos dos códigos (ficha, revenda ou ignorar), tudo ou nada, e devolve `{ applied, result }` com as sugestões dos produtos que voltaram a pendentes.
### Alterado
- O corpo de `/links/ignore` e `/links/undo` é o mesmo schema, `LinkCodesIn` (antes `IgnoreProductsIn`).

## 2026-11-22 — Aviso de período já lançado mais curto
**Módulos afetados:** sales (frontend)
### Alterado
- O aviso "Já existem vendas lançadas em parte desse período" (envio e conferência) mostra só os dias e os lançamentos; saiu a frase "Lançar de novo baixaria esses dias duas vezes. O sistema só avisa: você decide.".

## 2026-11-21 — Sales 17 Pareamento: ignorar em lote e linhas resolvidas mais claras (telas)
**Módulos afetados:** sales (frontend)
### Adicionado
- Seleção de produtos pendentes (por linha, por grupo e pela página) com a barra "N produtos selecionados" e "Ignorar selecionados"; "Ignorar restantes (N)" na barra da tabela. Os dois pedem confirmação, com o que muda, e salvam numa chamada a `POST /sales/links/ignore`.
- Botão "Ignorar" em cada linha pendente.
### Alterado
- Pendentes com sugestão vêm primeiro, no grupo "Com sugestão" (ficha alta, a revisar, sugestões de ignorar); os outros grupos são "Sem valor de venda" e "Sem sugestão · mais vendidos".
- Cabeçalhos de grupo viraram faixas com fundo próprio, bordas, ícone sólido e contador.
- A coluna "Sugestão" saiu: a sugestão e o "Aceitar" ficam sob o campo "Ligar a". O seletor não oferece mais "Ignorar" ("Buscar ficha ou insumo").
- Pareados e Ignorados: o destino é uma etiqueta ("Ficha", "Revenda", "Ignorado · não baixa estoque") e "Trocar", "Cancelar" e "Desfazer" ficam numa coluna à direita.
### Corrigido
- Desfazer um vínculo traz a sugestão de volta na hora, sem sair e voltar à tela (o servidor manda as linhas ligadas sem sugestão; a tela pede a da linha de novo).

## 2026-11-20 — Sales 16 Ignorar vários produtos de uma vez
**Módulos afetados:** sales (backend)
### Adicionado
- `POST /sales/links/ignore` `{ rows, codes }`: grava `ignore` para cada código sem vínculo, tudo ou nada, e devolve `{ applied, result }` como `accept-suggestions`. Código já vinculado fica como está; código fora das linhas é desconsiderado.
### Decisões
- Rota em lote em vez de uma chamada por linha (aprovado pelo usuário, relatório "Correções para Vendas" item 3).

## 2026-11-20 — Correções do relatório "Correções para Vendas" (itens 1, 2 e 4)
**Módulos afetados:** sales (frontend)
### Alterado
- Ritmo de lançamento: cada opção na cor do risco (diário verde, semanal âmbar, mensal vermelho), no cartão escolhido e no selo "Avisa depois de N dias".
- Período do envio: "Duração" é um campo somente leitura, no mesmo formato do campo "Período".
- Registro manual: a busca usa a barra de filtros (`BaseFilterBar`) e o contador "Exibindo N itens adicionados" vai para o rodapé da tabela.
- Conferência: abre em "Todos os insumos" (primeira aba), com os problemas no topo da lista.
- Resultado do lançamento: "Resolver divergências" e "Estornar lançamento" ficam num menu "Ações", como no detalhe do insumo.

## 2026-11-20 — Barra de filtros e contador no rodapé (UI 15)
**Módulos afetados:** sales (frontend), components
### Alterado
- Histórico, Divergências e o cabeçalho do pareamento usam o `BaseFilterBar` (as abas como filtro, "Aceitar todas" no fim); o contador saiu das barras e fica no rodapé da tabela.

## 2026-11-20 — Sugestões das revisões da série aplicadas
**Módulos afetados:** sales (frontend), inventory, components
### Corrigido
- "Ritmo" lê o ritmo salvo quando o estado das vendas falha.
- Trocar o arquivo mostra "Lendo o arquivo..." e mantém o arquivo lido até a resposta.
- Pareamento: cada linha fica ocupada até a resposta da própria ação.
- Conferência sem período avisa e oferece o caminho de volta; o resultado tem nome de seção também carregando ou com erro.
### Alterado
- Erro da quantidade do registro manual calculado uma vez por linha; stories dos diálogos de resolução e estorno abrem sozinhas.

## 2026-11-20 — Verificação final da série (V1 a V14)
**Módulos afetados:** sales, components
### Corrigido
- Busca do registro manual: o Enter voltou a adicionar depois de um termo que troca as opções (`BaseCombobox`).
- Aviso do estorno: sem ponto duplo quando a justificativa termina em ponto.
### Verificado
- Envio do CSV e do `.xlsx`, pareamento, cobertura, item de revenda, conferência, confirmação, reenvio, período, resolução, estorno, lote vencido, aviso de saldo, papéis, empresa B e OP sem saldo depois de uma venda.

## 2026-11-20 — Sales 15 Divergências e estorno (telas)
**Módulos afetados:** sales (frontend)
### Adicionado
- `/vendas/divergencias`: cartões, busca e motivo na URL, tabela por insumo com "Resolver", "Ver lote" e a nota de cobertura parcial; o diálogo "Resolver divergência" com a baixa por lançamento, o custo do dia e o saldo depois.
- "Estornar lançamento" no resultado: justificativa de 10 a 400 caracteres e senha; senha errada fica no campo.
- "Como funciona" na própria página, como no frame.

## 2026-11-20 — Sales 14 Conferência e resultado (telas)
**Módulos afetados:** sales (frontend)
### Adicionado
- `/vendas/novo/conferencia`: cartões, avisos (sobreposição, arquivo estornado, fichas inativas), tabela com os problemas primeiro e o lote do semi-preparado; "Confirmar lançamento" uma vez só.
- `/vendas/:postingId`: cabeçalho com o selo, aviso de confirmação, cartões, insumos abaixo do mínimo e consumo por insumo.

## 2026-11-20 — Sales 13 Registro manual (telas)
**Módulos afetados:** sales (frontend), components
### Adicionado
- Modo "Registrar manualmente" (`?modo=manual`): busca em três grupos, "Marcar como revenda e adicionar", lista com quantidades e o contador do rodapé.

## 2026-11-20 — Sales 12 Pareamento (telas)
**Módulos afetados:** sales (frontend), components
### Adicionado
- `/vendas/novo/pareamento`: abas, grupos "Sem valor de venda" e "Mais vendidos", sugestões, "Aceitar todas", ligação a ficha, item de revenda ou Ignorar, e o cartão de cobertura.

## 2026-11-19 — Sales 11 Envio e período (telas)
**Módulos afetados:** sales (frontend)
### Adicionado
- `/vendas/novo`: envio do arquivo (multipart, 60 s), colunas detectadas ou salvas, linhas descartadas, período sugerido, duração e aviso de sobreposição; o rascunho fica só em memória.

## 2026-11-19 — Sales 10 Menu, histórico e ritmo (telas)
**Módulos afetados:** sales (frontend), router, components
### Adicionado
- Menu "Vendas" (só admin), histórico com cartões, filtros na URL, lembrete de atraso e o diálogo do ritmo; cabeçalho "Módulo de vendas" e códigos na cor da marca.
