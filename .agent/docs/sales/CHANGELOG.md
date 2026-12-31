# Sales — Histórico de alterações

> Entradas anteriores a 2026-12-13: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-31 — Revisão de UX no navegador (frontend)
**Módulos afetados:** sales e components (entrada própria). Sales 32, 36, 37, 38, 41 e 42, Revisão 2. V1 a V13 com o backend local, em 1280, 768 e 390 px.
### Corrigido
- Contagem do filtro "A ligar" parada depois de ligar; foco perdido ao ler o arquivo, recusar, ligar em lote, confirmar e cancelar.
- Em 768 px, ações do histórico e coluna "Ligado a" fora da tela; em 390 px, "R$" separado do número e busca cortada.
- O mesmo valor não lido em dois avisos; dica do período que não valia para o período do campo; cobertura no registro manual do histórico.
### Alterado
- A barra de lançar diz "nada a ligar · 72 ignorados" quando há produtos em "Ignorar", no lugar de "tudo ligado" (Sales 37, Revisão 3).
- Atraso e dias faltantes num aviso só; "Marcar sem vendas" fecha o diálogo ao marcar; quem nunca lançou vê só a lista vazia.
- Registro manual sem cartões vazios e com títulos próprios; "não mudou o estoque" vira uma linha no detalhe; ordem por faturamento em "Todas as situações".

## 2026-12-31 — Endereço com um dia que não existe (frontend)
**Módulos afetados:** sales (frontend). Sales 37 e 41, achado na revisão do fim da série.
### Corrigido
- `?de=` e `?ate=` com um dia que não existe (`2026-02-30`) quebravam a tela de lançar e o diálogo dos dias sem vendas; agora o período é ignorado.

## 2026-12-31 — Sales 43: restos da baixa de estoque (frontend, script e docs)
**Módulos afetados:** sales, components, transactions e stock-count (entradas próprias nos três).
### Removido
- Os componentes `StaleBalance*`, sem uso.
### Alterado
- Em Movimentações, a origem "Vendas" passa a "Vendas (antigas)".

## 2026-12-31 — Sales 42: detalhe com os produtos vendidos e cancelamento (frontend)
**Módulos afetados:** sales (frontend). Sem frame no Figma. Verificação no navegador pendente.
### Adicionado
- Aba "Produtos vendidos" (padrão; `?aba=consumo`), com quantidade, preço médio, faturamento, "% do total" e a que cada produto foi ligado, em cartões no celular.
### Alterado
- Cartões: Faturamento, Consumo esperado, Produtos vendidos e Período; o registro manual não mostra cobertura. Justificativa do cancelamento em campo de 3 linhas com contador. O subtítulo mostra o arquivo, e os textos não falam mais da comparação com a contagem.

## 2026-12-31 — Sales 41: histórico pelo faturamento do período, com os dias que faltam (frontend)
**Módulos afetados:** sales (frontend). Sem frame no Figma. Verificação no navegador pendente.
### Adicionado
- Bloco dos dias faltantes, com "Lançar" e "Marcar sem vendas" em cada intervalo; o diálogo dos dias sem vendas abre preenchido (também por `?abrir=dias-sem-vendas&de=&ate=`).
- Período "Mês passado"; quatro cartões do mesmo recorte, com o título dele; lista em cartões no celular.
### Alterado
- O filtro de período é o das datas das vendas; a coluna "Insumos" saiu; "Novo Lançamento" virou "Lançar vendas", e "Ritmo" virou "Frequência", em tons neutros. Textos sem a promessa da comparação com a contagem.

## 2026-12-31 — Sales 40: dias faltantes e atraso que desconta os dias sem vendas (backend)
**Módulos afetados:** sales (backend). Sem migração.
### Adicionado
- `GET /missing-days` (só admin): os dias sem lançamento nem marcação, em intervalos, do primeiro lançamento ao último, nos últimos 90 dias.
### Alterado
- `days_behind` e `overdue` contam desde o último dia coberto: os dias marcados sem vendas logo depois do último lançamento não são atraso.

## 2026-12-31 — Sales 39: histórico pela data das vendas, cartões num recorte só e busca (backend)
**Módulos afetados:** sales (backend). Sem migração.
### Adicionado
- `sales_from` e `sales_to` em `GET /postings` e `/postings/summary`: entra o lançamento com algum dia no período. O resumo ganha `postings`, `total_revenue`, `covered_percent`, `postings_without_value` e `postings_value_pending`.
- A busca acha também produto vendido (nome e código) e quem lançou.
### Alterado
- A lista vem pelo período das vendas, do mais novo ao mais velho; antes, pela data do lançamento.
- Mensagens da API: "cancelado" e "ligar", no lugar de "estornado" e "vínculo".

## 2026-12-31 — Sales 38: resultado do lançamento na mesma página (frontend)
**Módulos afetados:** sales (frontend).
### Adicionado
- Depois de "Lançar vendas", a própria página mostra o que entrou (`PostingResult`), com "Ver lançamento" e "Lançar outro período", e a lista "Para resolver": faturamento a confirmar, período repetido, insumos sem custo e linhas não lidas.
### Alterado
- Lançar não abre mais o detalhe; o período sugerido espera os dias serem lidos de novo.
### Removido
- Aviso "Lançamento ... confirmado" no detalhe.

## 2026-12-31 — Sales 37: lançar vendas em uma página (frontend)
**Módulos afetados:** sales (frontend). Sem frame no Figma.
### Adicionado
- `/vendas/novo` ("Lançar vendas"): enviar, conferir e lançar sem sair da página, com conferência automática, barra presa ao pé, período sugerido sem os dias marcados (`?de=&ate=`) e escolha de colunas em arquivo recusado.
### Alterado
- Trocar entre relatório e registro manual não apaga nada; o período vai até hoje (dia operacional); um dia só aparece uma vez.
- `/vendas/novo/pareamento` e `/conferencia` levam à página única.
### Removido
- Telas de pareamento e conferência, barra de etapas, `FileDropzone`, cartão de cobertura e a guarda do rascunho.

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
- [Acordo](./ACORDO-REMODELAGEM-VENDAS.md) (decisões 229 a 270), 17 specs (Sales 30 a 43, Stock-Count 68 e 69, UI 21) e o [roteiro](../../specs/sales/ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md): números certos primeiro, depois o lançamento em uma página, depois histórico e detalhe.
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
- [Acordo](./ACORDO-VENDAS-E-CMV.md) (decisões 205 a 228) e [ADR-003](./adr/ADR-003-DIA-DE-VENDAS-DO-FECHAMENTO.md): dia de vendas confirmado no fechamento, dia sem vendas, valor no registro manual, período repetido bloqueia o CMV % e a ordem das nove specs.
- As nove specs (Sales 25 a 29 e Stock-Count 59 a 62) e o [roteiro](../../specs/sales/ROTEIRO-IMPLEMENTACAO-VENDAS-E-CMV.md), aprovados pelo usuário com um ajuste: o CMV % do período usa só os ciclos confiáveis (222). A rota do dia de vendas passou de `PUT` para `PATCH`, pelo contrato da API.

## 2026-12-23 — Sales 22: revenda ligada ao caixa na troca de unidade do insumo (backend)
**Módulos afetados:** sales (backend). Sem migração.
### Adicionado
- Insumo vendido no caixa não troca de unidade: a recusa diz qual produto e pede para desfazer a ligação em Vendas. Lançamentos antigos não mudam.

## 2026-12-21 — Amostra do caixa montada nos testes (testes do backend)
**Módulos afetados:** sales (testes do backend; nenhum código de produção)
### Alterado
- O CSV e o `.xlsx` da amostra "Curva ABC de Vendas" saíram de `anexos/`. Os testes montam os dois em memória por `backend/tests/modules/sales/sales_sample.py`, com as mesmas linhas e valores (Sales 02, Revisão 2). O [acordo](./ACORDO.md) §1.1 registra a remoção.

## 2026-12-13 — Sem tag de módulo no cabeçalho (frontend)
**Módulos afetados:** sales (frontend)
### Alterado
- "Módulo de vendas" sai do cabeçalho do Histórico.

