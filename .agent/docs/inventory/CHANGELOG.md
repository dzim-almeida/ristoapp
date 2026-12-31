# Inventory — Histórico de alterações

> Entradas anteriores a 2026-12-18: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-31 — Inventory 71: perdas por causa (backend)
**Módulos afetados:** inventory (backend). Sem rota, sem migração.
### Adicionado
- `get_loss_totals` no `public.py`, para o Painel: quanto se perdeu por intervalo de datas, insumo e causa, com o mesmo total que o CMV chama de perdas. "Vencida" vem do descarte de lote vencido e da etiqueta descartada na contagem; perda manual, com texto livre, fica sem causa.

## 2026-12-31 — União da `develop` com a `feat/dashboard` (backend)
**Módulos afetados:** inventory (backend). Migração de união `3bfe3babe9a6`, sem operação.
### Corrigido
- `get_group_refs` devolve também a posição da cor do grupo. Sem isso, abrir contagem por grupo de insumo daria erro depois da união.

## 2026-12-30 — Textos de preparo e "Situação" (Tech-spec 35)
**Módulos afetados:** inventory (frontend)
### Alterado
- Grupo "Preparos": "Insumos produzidos pelos preparos" e "…vêm das fichas de preparo." "Status" vira "Situação" nos filtros de insumos e categorias.

## 2026-12-30 — Inventory 70: o grupo de sistema passa a se chamar "Preparos" (backend)
**Módulos afetados:** inventory, tech-spec e production (backend). Migração de dados `d953578246e2`.
### Alterado
- O grupo de sistema "Produção" vira "Preparos" em todas as empresas; um grupo comum com esse nome vira "Preparos (comprados)". "Preparos" e "Produção" são reservados.
- Mensagens: "Este insumo vem de um preparo", "Só preparos abrem ordem de produção", "níveis de preparos", "Os insumos ainda não têm custo" e o grupo "Preparos" das categorias de ficha.
### Atenção na publicação
- Antes da migração em produção, rodar a consulta da Inventory 70 §6.1 e avisar as empresas listadas.

## 2026-12-30 — Inventory 69: excluir o insumo produzido pelo contrato público (backend)
**Módulos afetados:** inventory (backend). Sem migração.
### Adicionado
- `delete_semi_prepared` e `claim_item_references` no `public.py`, para a exclusão de ficha (Tech-spec 33). Recusa o insumo com qualquer lançamento além de saldo inicial e estorno, lote, contagem ou grupo de contagem.

## 2026-12-30 — Novo insumo com o nome no endereço
**Módulos afetados:** inventory (frontend).
### Adicionado
- `/estoque/insumos/novo?nome=` preenche o nome do insumo. Usado pela importação de fichas ([achado 9](../tech-spec/VERIFICACAO-IMPORTACAO.md)).

## 2026-12-30 — Inventory 68: contrato para a importação de fichas
**Módulos afetados:** inventory (backend). Sem migração e sem mudança de rota.
### Adicionado
- `get_item_catalog` e `get_conservation_mode_catalog` no `public.py`: todos os insumos e todos os modos da empresa, ativos ou não, numa consulta cada, sem saldo e sem custo.
### Alterado
- `SemiPreparedRequest` aceita `min_stock` e `max_stock` vazios: o insumo produzido nasce com "limites pendentes". Um limite informado continua conferido.
### Corrigido
- Teste da lista por nível (`test_ledger.py`) ainda esperava a ordem anterior à revisão 6 da Inventory 03 e deixava o CI da `develop` vermelho.

## 2026-12-30 — Insumos inativos no fim da lista de estoque (revisão 6 da Inventory 03)
**Módulos afetados:** inventory (backend). Sem migração.
### Alterado
- `GET /items`: os insumos inativos vêm depois de todos os ativos, na ordem por nome e na ordem por nível, contando a lista inteira e não cada página. Na Visão Geral de Estoque, que abre em "Todos os status", eles ficam nas últimas páginas.

## 2026-12-27 — Inventory 67: compras por insumo e fornecedor e preço de referência (backend)
**Módulos afetados:** inventory (backend). Sem rota nem migração.
### Adicionado
- `get_purchase_totals` no `inventory/public.py`: quanto entrou de cada insumo, por fornecedor, em cada intervalo de datas. O total bate com o de compras do CMV, e compra estornada não conta no preço.
- `get_supplier_last_purchases`: a última compra de cada insumo com cada fornecedor até um momento, pela data da compra. Nas duas, o insumo que trocou de unidade aparece como um só, na unidade nova.

## 2026-12-27 — Inventory 66: cor fixa do grupo de insumo (backend)
**Módulos afetados:** inventory (backend). Migração `e6a3c91d7f52`.
### Adicionado
- Cada grupo guarda a posição da cor na paleta (1, 2, 3...). Um grupo novo recebe a menor posição livre; apagar, renomear ou criar outros não muda a dele. Os grupos atuais foram numerados pela ordem de criação, e Produção fica sem posição. Nenhuma tela nem resposta da API mudou.

## 2026-12-23 — Troca da unidade de medida por um insumo novo (Inventory 62, 63 e 64)
**Módulos afetados:** inventory (backend e frontend); tech-spec, purchasing, production, stock-count e sales (backend); transactions (tipo de lançamento novo). Migração `9c1e5a7f3b28`. [ADR-004](./adr/ADR-004-TROCA-DE-UNIDADE-E-CUSTO-MANUAL.md).
### Adicionado
- "Trocar unidade de medida" (admin, com senha), para insumo comprado e ativo **com ou sem movimentação**. A pessoa diz quanto o estoque atual vale na unidade nova; sem saldo, quanto vale 1 da unidade nova. Uma segunda tela mostra ficha por ficha a quantidade nova e o custo, e deixa corrigir.
- Nasce um insumo novo com o nome, o SKU, a categoria, o grupo, os limites, os fornecedores com o preço convertido e **exatamente o mesmo valor de estoque**. O antigo vira "Queijo (antigo, kg, 23/12/2026)", sem SKU, inativo e travado, no código e no banco.
- Fichas, compras em aberto, listas, grupos, contagem ainda não medida e ordens pendentes passam para o novo. Os fardos não passam: a página pede para cadastrar de novo.
- `POST /items/{id}/unit-change/preview` e `POST /items/{id}/unit-change`: o que se confirma é o que foi conferido (`review_token`); qualquer mudança no meio pede nova conferência, e a mesma confirmação repetida devolve a troca já feita.
- Trava de vínculos por empresa (`hold_item_references`) e teste-guarda que classifica toda chave estrangeira para insumo.
### Removido
- `POST /items/{id}/base-unit-change` e a tela "Trocar unidade base".
### Corrigido
- O link entre dois insumos mantinha na página o aviso e o formulário do anterior.
### Verificado
- Estresse com commits reais, 5 rodadas seguidas: 40 trocas contra cerca de 990 pedidos simultâneos por rodada, sem `500`, sem deadlock e sem vínculo no antigo. 1.000 fichas trocadas em 1,4 s.
- No navegador: troca de um insumo com ficha, compra, lista, grupo e fardos; insumo antigo; cadastro do fardo; CMV do ciclo em R$ 0,00. As duas telas da troca também em 390 px.

## 2026-12-23 — Mensagem de exclusão de insumo em uso
**Módulos afetados:** inventory (backend). Acordo da unidade e do custo, decisão 43.
### Corrigido
- `ITEM_IN_USE` culpava só as fichas técnicas. Agora cita todos os vínculos que barram a exclusão: "Este insumo está em uso em fichas, compras, listas, grupos de contagem ou vendas e não pode ser excluído. Inative-o, se não usa mais."

## 2026-12-22 — Unidade de referência no ajuste do custo médio (revisão 2 da Inventory 60 e da 61)
**Módulos afetados:** inventory (backend e frontend). Sem migração.
### Adicionado
- Campo "Unidade de referência" em "Ajustar custo médio": kg ou g, L ou ml; `un` fixa. O custo atual, o rótulo e a prévia seguem a unidade escolhida.
- `POST /items/{id}/cost-adjustment` aceita `unit` opcional; outra grandeza responde `422 UNIT_NOT_ALLOWED`. O corpo sem `unit` funciona como antes.
### Corrigido
- Insumo em `g` ou `ml` aceita o custo por kg ou L com centavos (R$ 10,85/kg), que por grama não cabia em 4 casas.
### Limitação conhecida
- `average_cost` continua com 4 casas por unidade de exibição: num insumo em `g`, os cartões do detalhe mostram R$ 10,90/kg para um custo de R$ 10,85/kg. O valor do estoque e o livro usam o custo exato.

## 2026-12-22 — Inventory 61: "Ajustar custo médio" no detalhe do insumo (frontend)
**Módulos afetados:** inventory (frontend). Usa a Inventory 60. Sem frame no Figma.
### Adicionado
- "Ajustar custo médio" no menu "Ações" do detalhe do insumo comprado e ativo (admin e estoquista).
- Diálogo com o custo atual, o custo novo por unidade de exibição (4 casas), o motivo (3 a 200 caracteres, com contador), a prévia "Valor do estoque: R$ X → R$ Y" (ou o texto de sem saldo) e a nota de que as saídas lançadas não mudam e o ajuste não entra no CMV.
- Depois de salvar, o insumo da resposta vai para o cache, o histórico de movimentações é relido e aparece "Custo médio ajustado para R$ 40,00 / kg.". Custo igual ao atual fecha com "O custo médio já era esse." sem chamar a API.
### Alterado
- Rodapé do menu dos insumos com movimentação: "Insumos com movimentações não podem ser excluídos nem trocar de unidade base."
### Verificado
- Vitest do `inventory` (56 arquivos), `vue-tsc -p tsconfig.app.json` e lint.

## 2026-12-22 — Inventory 60: ajuste manual do custo médio (backend)
**Módulos afetados:** inventory (backend, migração `e3a91c5d7b20`), transactions (estorno e histórico), stock-count (marcador da contagem aberta). Acordo da unidade e do custo, decisões 3 a 10; ADR-004.
### Adicionado
- Tipo `cost_adjustment` no livro-razão: quantidade zero, valor igual à diferença do valor do estoque, custo novo em `unit_cost` e `average_cost_after`, motivo obrigatório e sem documento (`CHECK` `cost_adjustment_shape`; `quantity_not_zero` aceita o tipo).
- `POST /api/v1/inventory/items/{item_id}/cost-adjustment` (admin e estoquista): custo novo por unidade de exibição (`UnitPrice`) e motivo de 3 a 200 caracteres. Responde o insumo atualizado; custo igual ao atual não grava. Recusa inativo (`ITEM_INACTIVE`), produzido (`SEMI_PREPARED_MANAGED_BY_RECIPE`) e insumo de outra empresa (`ITEM_NOT_FOUND`). Sem saldo, grava linha de valor zero e o insumo ganha o custo; ele deixa de ser "recém-criado".
- `GET /movements` devolve e filtra o tipo: custo por unidade de exibição, diferença no valor, `is_reversible: false`.
### Alterado
- `replay_average` (estornos): o ajuste fixa a média e o que veio antes deixa de pesar; sem saldo, vale o custo do ajuste quando ele veio depois da última entrada com custo.
- Marcador da contagem (`get_latest_markers`): o número é o da última linha que não é ajuste; saldo e média seguem a última linha. `get_lines_since` deixa o ajuste de fora: ajustar o custo não força recontagem, e a baixa usa o custo ajustado.
### Decisões
- Estornar uma compra anterior ao ajuste mantém o custo ajustado (spec, caso 9), mas o estorno tira a compra pelo custo dela: nesse caso o livro deixa de somar o valor do estoque. Pendência aberta para o usuário (ver o `SUMMARY.md`).
### Verificado
- Suíte do backend inteira (`TEST_DB=local`), `alembic upgrade head` e `alembic check` no Postgres local. `downgrade` não rodado (pede confirmação, `AGENT.md` §6.2).

## 2026-12-21 — Inventory 65: leituras públicas dos insumos contáveis por grupo de insumo (backend)
**Módulos afetados:** inventory (backend, `public.py`). Sem rota nova.
### Adicionado
- `get_group_refs`: id e nome dos grupos de insumo da empresa entre os pedidos (id desconhecido ou de outra empresa fica de fora).
- `list_countable_item_ids_of_groups`: os insumos contáveis (ativos, ou inativos com saldo) dos grupos pedidos, contem ou não no CMV, por categoria e nome, com `limit`. Base da parcial por grupo de insumo da Stock-Count 52.
### Alterado
- `repository.list_countable_item_ids` aceita `group_ids` (padrão `None`: sem mudança de resultado).
### Corrigido
- —

## 2026-12-20 — Inventory 59: fornecedores no cadastro do insumo (frontend)
**Módulos afetados:** inventory (frontend). Usa a Inventory 58.
### Adicionado
- Seção "Fornecedores" no cadastro do insumo (`/estoque/novo`), depois das embalagens: busca de fornecedor ativo (só com 2 letras ou mais; os já escolhidos ficam desabilitados com "Já adicionado"), até 20 fornecedores com preço opcional por unidade de exibição e botão de remover.
- `POST /items` leva `suppliers` só quando há fornecedor escolhido; o corpo sem fornecedor é o de hoje. Erros por linha (`SUPPLIER_INACTIVE`, `SUPPLIER_NOT_FOUND`, preço recusado) com o foco na linha; nada é criado em caso de erro.
- Trocar a unidade (inclusive kg para g) limpa os preços digitados e avisa "A unidade mudou: informe os preços de novo."; os fornecedores ficam. "Cadastrar outro" esvazia a seção.
- A lista escolhida fica em estado local da tela (`useNewItemSuppliers`), fora de `ItemFormValues`: a edição do insumo e a troca de unidade base não mudam.
### Verificado
- Vitest inteiro, `vue-tsc -p tsconfig.app.json` e lint (ver o resumo). No navegador e contra a pilha real: não verificado.

## 2026-12-20 — Inventory 58: fornecedores no cadastro do insumo (backend)
**Módulos afetados:** inventory (backend). Contrato do `POST /items` (campo opcional novo). Sem migração.
### Adicionado
- `POST /inventory/items` aceita `suppliers` (`supplier_id` e `price` opcional por linha; até 20; sem repetido). O insumo, as embalagens, o saldo inicial e os vínculos com preço (com a primeira linha de histórico, origem `manual`) saem na mesma transação.
- Os fornecedores são travados (`FOR SHARE`, por id) e conferidos **antes** de qualquer escrita: `SUPPLIER_NOT_FOUND` (404) e `SUPPLIER_INACTIVE` (409) com `field = suppliers.{i}.supplier_id`; preço recusado em `suppliers.{i}.price`; repetido ou acima de 20, `422`. A fachada `supplier_bridge` ganha `lock_new_item_suppliers`, `stage_new_item_links` e `LockedSuppliers`.
- `errors.supplier_not_found` aceita `field`. A importação por planilha herda o campo vazio e não muda.
### Verificado
- Suíte do backend inteira (`TEST_DB=local`, 3472 testes), inclusive os casos de concorrência (sem o `FOR SHARE` o caso 16 falha). Sem model nem migração: `alembic check` não rodado.
## 2026-12-20 — Nomenclatura: "embalagem" do insumo passa a se chamar "fardo"
**Módulos afetados:** inventory, transactions, purchasing, stock-count (textos exibidos ao usuário, mensagens da API, testes e docs). Sem rota, migração, campo da API nem identificador de código alterado (`package`, `package_id`, `PACKAGE_*` continuam em inglês).
### Alterado
- A embalagem de compra do insumo (que facilita a entrada e a contagem) agora é "fardo" em toda a interface: "Fardos de compra", "Adicionar fardo", "Novo fardo", "Nome do fardo", "Fardo / unidade" (Entrada), "Quantidade de fardos", "Valor total dos fardos", "Unidade ou fardo" (compras e contagem), avisos e histórico do insumo ("Fardo Lata alterado").
- Mensagens da API ajustadas em gênero e número ("Fardo não encontrado.", "Este fardo está inativo…", "Informe a unidade ou o fardo, não os dois.", "Informe a quantidade de fardos sem casas decimais.").
- Docs e specs (inclusive as concluídas) trazem o novo termo; o texto histórico foi só reescrito na terminologia, sem mudar decisão.
### Mantido
- "Embalagem" no sentido físico continua: "Tipo de embalagem" e "Preço da embalagem" da ficha técnica, categoria "Descartáveis e Embalagens", motivo de perda "Embalagem danificada" e o exemplo do relatório de vendas.

## 2026-12-19 — Barra de ações flutuante (Inventory 57)
**Módulos afetados:** inventory (frontend)
### Alterado
- Novo insumo e Detalhe do insumo usam a `BaseActionBar` fora do cartão. Importar insumos e Trocar unidade base ficam como estavam.
- Os avisos de sucesso flutuam no rodapé (UI 20).

## 2026-12-19 — Purchasing 14: o botão "Fornecedores" saiu da Visão Geral de Estoque (frontend)
**Módulos afetados:** inventory (frontend), pedida pela [Purchasing 14](../../specs/purchasing/completed/SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS-PURCHASING.md).
### Alterado
- `InventoryView` perde o botão "Fornecedores" (Fornecedores passou para `/compras/fornecedores`, decisão 8 do design da Onda 3); `createInventoryRoutes` passa a receber só os redirecionamentos dos endereços antigos `/estoque/fornecedores…`.

## 2026-12-19 — Inventory 55 Revisão 3: quantidade da última compra (backend)
**Módulos afetados:** inventory (backend), pedida pela Purchasing 10. Sem rota, migração nem índice.
### Adicionado
- `LastPurchase.quantity_base`: a quantidade, na unidade-base, da mesma Entrada de `unit_cost` e `received_at` (a mais recente não estornada). O `supplier_id` continua o da última Entrada com fornecedor. Continuam duas consultas, qualquer que seja o número de insumos. Quem já lê `LastPurchase` ignora o campo novo.
### Verificado
- Casos 16 a 18 de `test_purchase_reads_public.py`; suítes do `inventory` e do `purchasing` verdes.

## 2026-12-19 — Inventory 56: fornecedores no detalhe do insumo (frontend)
**Módulos afetados:** inventory (frontend). Sem backend novo.
### Adicionado
- Cartão "Fornecedores" no `ItemDetailView`, depois dos fardos e antes do histórico (admin e estoquista; o cozinheiro não o vê e a rota nunca é chamada no ramo dele): fornecedores vinculados com preço na unidade de exibição, data e origem da última mudança (a API não tem rota de histórico), "Vincular fornecedor", "Editar preço" e "Desvincular" com confirmação. Cada ação grava na hora pelas rotas por par e relê a lista; nada depende do "Salvar alterações" do formulário do insumo.
- Estados: carregando, vazio, erro com "Tentar novamente", insumo inativo e limite de 20 (botão desabilitado com a dica), fornecedor inativo (selo; editar preço e desvincular seguem), insumo produzido (só a nota "Insumos produzidos não têm fornecedor.").
- Erros por `code` (vínculo já feito ou removido, fornecedor inativo ou inexistente, limite, insumo inativo, papel perdido, preço recusado).
- `inventoryService`: `listItemSuppliers`, `searchSuppliers`, `linkSupplier`, `setSupplierPrice`, `unlinkSupplier`; schemas, chaves de cache e rótulos de origem **próprios da feature** (as features não se importam; a cópia da `purchasing` não foi tocada).
### Verificado
- Vitest inteiro, `vue-tsc -p tsconfig.app.json` e lint (ver o resumo). No navegador e contra a pilha real: não verificado.

## 2026-12-19 — Inventory 54 Revisão 1: a Entrada com o mesmo custo é a dona do preço (backend)
**Módulos afetados:** inventory (backend), pedida pela Purchasing 04. Sem rota nem migração.
### Alterado
- `apply_price` ganha `take_ownership` (só a Entrada o usa): com o preço igual, passa `price_source = entry` e `price_movement_id` para a Entrada nova, sem histórico nem `price_updated_at` novo. O estorno da Entrada antiga deixa de devolver o preço anterior (correção só da quantidade).

## 2026-12-18 — Inventory 55: leituras de fornecedor, preço e última compra para Compras (backend)
**Módulos afetados:** inventory (backend). Sem rota, migração ou índice novo.
### Adicionado
- No `public.py`, para o `purchasing`: `get_item_supplier_links` (vínculos por insumo, com situação e preço), `get_last_purchases` (última Entrada não estornada, pela ordem do livro, e o último fornecedor) e `get_supplier_summaries` (nome, situação e vendedor principal), com os DTOs `ItemSupplierLink`, `LastPurchase` e `SupplierSummary`. Uma, duas e uma consulta, qualquer que seja o número de insumos ou fornecedores. As tabelas de fornecedor continuam atrás da fachada `supplier_bridge`.
- `StockItemInfo.max_stock` (unidade-base).
### Verificado
- 15 testes novos (casos 01 a 15) e a suíte do backend.

