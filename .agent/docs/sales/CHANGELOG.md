# Sales — Histórico de alterações

> Entradas anteriores a 2026-12-31: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-31 — Vendas religadas na Contagem (Stock-Count 62)
**Módulos afetados:** stock-count (backend). Sem mudança no código de vendas.
### Alterado
- Os lançamentos passam a dar o CMV %, "Vendas" na composição do CMV e o esperado por insumo no relatório da contagem.

## 2026-12-31 — Sales 44: quanto cada prato vendeu no período (backend)
**Módulos afetados:** sales (backend). Sem rota, sem migração.
### Adicionado
- `get_dish_sales`: quantidade, custo e preço gravados de cada prato ou revenda por janela de dias, sem contar em dobro semana repetida; e os produtos ignorados ou sem custo. `get_posted_days`: do primeiro ao último dia lançado. Os dois para o Painel.
### Alterado
- O julgamento dos períodos (`read_windows`) é uma função só, usada também por `get_sales_summaries`. As respostas da Contagem não mudam.

## 2026-12-31 — União da `develop` com a `feat/dashboard` (backend)
**Módulos afetados:** sales (backend)
### Alterado
- A confirmação junta a remodelagem (período repetido, dias sem vendas, vendido sem valor) e o custo do prato gravado em cada produto (Sales 23). O consumo esperado divide pelas porções (Sales 24).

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

