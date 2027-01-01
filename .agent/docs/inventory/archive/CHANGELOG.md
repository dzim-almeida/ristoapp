# inventory — Histórico de alterações (arquivo)

Entradas antigas movidas de [`../CHANGELOG.md`](../CHANGELOG.md) por `.agent/tools/rotate_changelogs.py`, da mais nova para a mais antiga.

## 2026-12-27 — Inventory 66: cor fixa do grupo de insumo (backend)
**Módulos afetados:** inventory (backend). Migração `e6a3c91d7f52`.
### Adicionado
- Cada grupo guarda a posição da cor na paleta (1, 2, 3...). Um grupo novo recebe a menor posição livre; apagar, renomear ou criar outros não muda a dele. Os grupos atuais foram numerados pela ordem de criação, e Produção fica sem posição. Nenhuma tela nem resposta da API mudou.

## 2026-12-23 — Troca da unidade de medida por um insumo novo (Inventory 62, 63 e 64)
**Módulos afetados:** inventory (backend e frontend); tech-spec, purchasing, production, stock-count e sales (backend); transactions (tipo de lançamento novo). Migração `9c1e5a7f3b28`. [ADR-004](../adr/ADR-004-TROCA-DE-UNIDADE-E-CUSTO-MANUAL.md).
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
**Módulos afetados:** inventory (frontend), pedida pela [Purchasing 14](../../../specs/purchasing/completed/SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS-PURCHASING.md).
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

## 2026-12-18 — Inventory 54: texto do erro `PURCHASE_MOVEMENT_NOT_REVERSIBLE` (Compra e Pedido)
**Módulos afetados:** inventory (backend, só texto).
### Alterado
- Mensagem passa a "Entradas de compras só podem ser estornadas pela compra, em Compras." (vocabulário Compra e Pedido, Revisão 2 da Inventory 54). Código, status e regra iguais.

## 2026-12-18 — Purchasing 01: botão "Fornecedores" na Visão Geral de Estoque (frontend)
**Módulos afetados:** inventory (frontend); purchasing. Sem mudança de API.
### Adicionado
- Botão "Fornecedores" (admin e estoquista) depois de "Grupos" na Visão Geral; `createInventoryRoutes(extraChildren)` pendura as rotas de fornecedores sob `estoque`.

## 2026-12-18 — Inventory 54: fornecedor na Entrada, origem `purchasing` e contrato de compras (backend)
**Módulos afetados:** inventory (backend); transactions (a Entrada e o estorno); purchasing (contrato para a Onda 2).
### Adicionado
- `stock_movements.supplier_id` (opcional, só em `purchase`, FK composta com `suppliers`), origem `purchasing` (`CHECK origin_valid` recriado) e os `CHECK` `supplier_only_on_purchase` e `purchasing_origin_types`, na migração `d301118bfa41`.
- `supplier_id` no corpo da Entrada (`POST /movements`): só fornecedor ativo e vinculado ao insumo (`404 SUPPLIER_NOT_FOUND`, `409 SUPPLIER_INACTIVE`, `422 SUPPLIER_NOT_LINKED`, sempre com `field=supplier_id`); a Entrada atualiza o preço do vínculo pelo custo unitário, com histórico, na mesma transação e com o insumo travado. `MovementOut.supplier` (`{id, name}` ou `null`).
- Estorno de Entrada que definiu o preço devolve o preço anterior (`price_source = reversal`); a rota de estorno recusa linha de origem `purchasing` com `409 PURCHASE_MOVEMENT_NOT_REVERSIBLE`.
- `public.py`: `PurchaseRequest`, `PostedPurchase`, `ReversedPurchase`, `post_purchase_entry` e `reverse_purchase_entry` (sem `commit`), em `services/purchase_ledger.py`.
### Alterado
- `stage_movement` aceita `reference` (a Entrada do recebimento) e `reverse_movement` foi dividido em `stage_reversal` (mesmo comportamento). O card de estornos conta o estorno de compras por linha (decisão 17).
### Decisões
- A importação de movimentações por planilha segue sem fornecedor (D9). A linha de estorno não leva fornecedor (D2).

## 2026-12-18 — Inventory 53: vínculo insumo × fornecedor, preço e histórico (backend)
**Módulos afetados:** inventory (backend); purchasing (série de Compras, Onda 1).
### Adicionado
- Tabelas `supplier_items` (vínculo e preço atual, por unidade-base) e `supplier_price_history` (histórico só de inserção, pelo par fornecedor × insumo) e `uq_inventory_items_company_id` em `inventory_items` (alvo das FKs compostas que impedem vínculo entre empresas), na migração `5f6c02bbb7de`.
- Rotas do vínculo: `GET`, `POST` em `/suppliers/{id}/items`, `PATCH` e `DELETE` em `/suppliers/{id}/items/{item_id}`, `GET /items/{id}/suppliers` e `GET /suppliers/{id}/item-options` (busca para vincular, até 20, com `is_linked` e `at_supplier_limit`).
- Bloco `items` (`link`, `set_price`, `unlink`, até 100 operações) na gravação única `PATCH /suppliers/{id}`, avaliado contra a situação final do fornecedor, com `field = items.{bloco}.{i}.item_id`.
- `lock_items` (trava em lote por `id`), `apply_price` (único ponto que muda preço) e `supplier_bridge.clear_item_prices`.
### Alterado
- `item_count` do fornecedor passou a contar os vínculos. A troca de unidade base do insumo limpa os preços dos vínculos (`price_source = base_unit_change`, com histórico).
### Decisões
- Ordem de travas insumo → fornecedor → vínculo em toda escrita de preço (evita impasse com a Entrada, Inventory 54).

## 2026-12-18 — Inventory 52: fornecedores e vendedores (backend)
**Módulos afetados:** inventory (backend); purchasing (a spec pertence à série de Compras, Onda 1).
### Adicionado
- Tabelas `suppliers` e `supplier_vendors` (migração `285bc109e4a9`): nome único por empresa pela forma normalizada, FK composta `(company_id, supplier_id)`, índice parcial `uq_supplier_vendors_primary` (um principal por fornecedor) e `CHECK` do telefone (só dígitos, 10 ou 11).
- Rotas `GET/POST /api/v1/inventory/suppliers`, `GET` e `PATCH /suppliers/{supplier_id}` (admin e estoquista; cozinheiro `403`). O `PATCH` é a gravação única do Editar: `expected_updated_at` obrigatório (`409 SUPPLIER_CHANGED`), `name`, `description`, `is_active` e `vendors` como lista completa (com `id` atualiza, sem `id` cria, ausente remove), tudo ou nada.
- Lista com busca por fornecedor ou vendedor (sem acento, nunca por telefone), filtro de situação, vendedor principal e contagens (`item_count` sempre `0` até a Inventory 53).
- Fachada `services/supplier_bridge.py` (vazia) e teste de arquitetura que impede o resto do `inventory` de importar arquivos de fornecedor.
### Decisões
- `suppliers.updated_at` é gravado com `clock_timestamp()` quando algo muda (não `now()`): duas gravações na mesma transação precisam diferir.

## 2026-12-14 — Inventory 51: opção "conta no CMV" nas telas de grupos (frontend)
**Módulos afetados:** inventory (frontend). Sem mudança de API.
### Adicionado
- Lista de grupos: coluna "CMV" (selo "Conta no CMV" / "Fora do CMV"; no celular o selo vai abaixo do nome) e filtro "CMV" (Todos, Conta no CMV, Fora do CMV) guardado na URL (`?cmv=sim|nao`); mudar o filtro volta à página 1.
- Detalhe do grupo: selo ao lado do nome, linha de ajuda sobre o que a opção muda e, para o admin (também no grupo Produção), "Tirar do CMV" (com confirmação) e "Incluir no CMV" (direto). Avisos "{grupo} saiu do CMV." e "{grupo} agora conta no CMV.".
- `useGroupCmv`, `inventoryService.setGroupCmv` (`PATCH /inventory/groups/{id}/cmv`) e `CmvBadge`.
### Alterado
- `groupSchema` exige `counts_in_cmv`; `GroupFilters` ganha `cmv`. O estado vazio da lista passou a "Limpar filtros".

## 2026-12-13 — Inventory 50: opção "conta no CMV" no grupo de insumo (backend)
**Módulos afetados:** inventory (backend), com leituras novas para o stock-count. Migração `457aa0bc89c4`.
### Adicionado
- `inventory_groups.counts_in_cmv` (padrão `true`: todos os grupos, os de hoje e os novos, o Produção incluído, começam marcados).
- `PATCH /api/v1/inventory/groups/{id}/cmv` (admin; corpo `{"counts_in_cmv": bool}` estrito): vale também para o grupo de sistema Produção (renomear e excluir seguem `GROUP_SYSTEM_LOCKED`); o mesmo valor não muda nada nem grava auditoria; a mudança grava auditoria `update` com `{"counts_in_cmv": {"from", "to"}}`.
- `counts_in_cmv` em `GroupOut` e `GroupDetailOut`; filtro `counts_in_cmv` (`true`/`false`) em `GET /groups`.
- `public.py`: `list_cmv_countable_item_ids` (ativos e inativos com saldo dos grupos marcados, na ordem de categoria e nome) e `has_cmv_group`.
### Alterado
- `list_countable_item_ids` do repositório ganha `cmv_only` (padrão `False`, sem mudança de comportamento).
- Teste da Inventory 46 (caso 14) inclui o campo novo no conjunto exato do `GroupOut`.

## 2026-12-13 — Grupos: navegação, "Visualizar" e Visão Geral sem seletor de tipo (frontend)
**Módulos afetados:** inventory (frontend). Sem mudança de API.
### Alterado
- Grupos: "Voltar para Estoque" vai sempre à Visão Geral, também quando a tela foi aberta pelo detalhe de um grupo.
- Menu de ações do grupo ganha "Visualizar" (abre o detalhe, como o clique no nome).
- Visão Geral sem o seletor "Todos / Comprados / Produzidos": `?tipo=` deixa de filtrar, e cards, lista e resumo não enviam `kind`. Saem também "Ver lotes" e a nota de lotes da Visão Geral (os lotes seguem em Produções e no detalhe do insumo), e a tabela perde a mensagem "Nenhum insumo produzido".
- Explicações de exclusão de grupo e de categoria em uso ("Ver insumos") levam à Visão Geral sem o recorte de grupo.
- "Módulo de suprimentos" sai do cabeçalho da Visão Geral, dos Grupos, do detalhe do grupo, do detalhe do insumo e de Movimentações.
### Mantido
- O filtro de grupos segue na barra da tabela da Visão Geral (`?grupo=`, `group_id` na lista e nos cards, selo "Filtrado"). Uma remoção feita antes nesta data foi desfeita a pedido do usuário.
### Removido
- `InventoryKindSelector` e `ITEM_KIND_OPTIONS`, sem uso depois da saída do seletor de tipo. Sem testes novos.

## 2026-12-12 — Inventory 49: grupo no insumo, filtro e importação (frontend)
**Módulos afetados:** inventory (frontend)
### Adicionado
- Filtro de grupos na Visão Geral (múltipla escolha com contagens, `?grupo=` repetido na URL, some em "Produzidos"); os cards seguem o recorte (`group_id` repetido) com o selo "Filtrado" e a borda; a categoria do filtro depende dos grupos, com as opções sob o nome do grupo; coluna "Grupo" (cozinheiro: Nome, Unidade, Grupo e Categoria).
- Cadastro e edição com Grupo obrigatório e Categoria opcional (só as vinculadas ao grupo): um grupo único é escolhido sozinho, trocar o grupo limpa a categoria que não pertence, "Sem categoria" limpa a escolha e sem grupo na empresa o formulário abre bloqueado com o caminho para Grupos; o produzido mostra os dois campos travados. Erros `CATEGORY_NOT_IN_GROUP` e `GROUP_NOT_FOUND` no campo certo, recarregando as opções.
- Histórico com "Grupo: A → B" e "Categoria: X → sem categoria"; detalhe, cozinheiro e aparelho com `group` e `category` nulo.
- Importação com a coluna "Grupo" (obrigatória) e "Categoria" (opcional), prévia com grupo e categoria, textos de erro da API e "Abrir Grupos" para o administrador.
- Stories (`InventoryView` com grupos, `AddItemView`, `ImportItemsView`, `GroupFilterSelect`).
### Removido
- "Criar categoria" e "Reativar categoria" da importação; "Nova categoria" e "Usar categorias sugeridas" do cadastro (`CategoryField`, `useSuggestedCategories`, modo sugestão do `CategoryFormDialog`).

## 2026-12-12 — Inventory 48: telas de grupos de insumos (frontend)
**Módulos afetados:** inventory (frontend)
### Adicionado
- `/estoque/grupos` (lista: busca, contador `N de 10 grupos`, "Sistema" com cadeado, criar, renomear e excluir com explicação do `409`) e `/estoque/grupos/:groupId` (categorias vinculadas: criar e vincular existente, inclusive inativa, renomear, reativar, inativar e tirar do grupo), em rotas aninhadas para o breadcrumb "Início › Estoque › Grupos › Grupo". Grupo de sistema (Produção) só leitura; estoquista e cozinheiro só leem.
- Atalhos "Ver insumos" levam à Visão Geral com `?grupo=` e `?categoria=` (lidos na Inventory 49).
### Alterado
- O botão "Categorias" da Visão Geral virou "Grupos" para os três papéis; o link "Reativar categoria" da importação aponta para Grupos.
### Removido
- A tela `/estoque/categorias` (sem redirecionamento) e seus composables, tabela, menu e filtros; `CategoryFormDialog` e `useSaveCategory` seguem em uso no detalhe do grupo.

## 2026-12-12 — Tech-spec 20 no contrato do estoque: categoria do insumo produzido
**Módulos afetados:** inventory (backend), tech-spec
### Alterado
- `SemiPreparedRequest.category_name` e `set_semi_prepared_category` no `public.py`: o insumo produzido usa e acompanha a categoria da sua sub-receita, no grupo de sistema Produção; a categoria antiga sai do grupo quando nenhum insumo dele a usa. Sai `SEMI_PREPARED_CATEGORY_NAME`.
- Revisão de dados `ca51f522588d`: os produzidos ainda em "Semi-preparados" passam à categoria da ficha; "Semi-preparados" vazia é excluída.

## 2026-12-12 — Inventory 47: grupo obrigatório no insumo e categoria opcional (backend)
**Módulos afetados:** inventory (backend), sales (uma linha, D9)
### Adicionado
- `inventory_items.group_id` obrigatório e `category_id` opcional (migração `e613dfa46e9b`, que antes preenche o grupo dos insumos que ficaram sem ele; o `downgrade` recria a categoria a partir do grupo).
- `group_id` no cadastro (obrigatório) e na edição; a categoria só vale se estiver vinculada ao grupo (`422 CATEGORY_NOT_IN_GROUP`; vínculo lido `FOR SHARE`); `category_id: null` limpa a categoria.
- `group_id` repetido (até 100) em `GET /items` e `GET /items/summary`; os cards seguem o recorte, e `active_categories` conta as categorias ativas vinculadas aos grupos.
- `group` (`id`, `name`, `is_system`) em `ItemOut`, `ItemListOut` e `ItemCookOut`; `category` pode ser `null`.
- O insumo produzido novo vai para o grupo de sistema **Produção**, criado sob demanda (acima do limite de 10), com "Semi-preparados" vinculada; grupo e categoria do produzido ficam travados para edição direta.
### Alterado
- Leituras com junção externa com a categoria: lista, contagem, livro-razão, lotes e etiquetas não perdem o insumo sem categoria; `category_name` e o `category` do contrato público usam o nome do grupo quando falta a categoria. As opções de vendas fazem o mesmo.
- Importação de insumos: coluna "Grupo" obrigatória e "Categoria" opcional, presa ao grupo; a importação não cria nem reativa categoria (sai `category_action`, entra `original_group`).
- A trava do grupo nas escritas da Inventory 46 passa a `FOR NO KEY UPDATE` (corrige um deadlock entre desvincular e cadastrar insumo).
- Scripts de seed criam o grupo "Geral" com as categorias vinculadas.

## 2026-12-12 — Inventory 46: grupos de insumos (backend)
**Módulos afetados:** inventory (backend)
### Adicionado
- Tabelas `inventory_groups` (nome único sem acento e sem maiúsculas, `is_system` com um por empresa) e `inventory_group_categories` (vínculo N:N grupo ↔ categoria, `CASCADE` dos dois lados); `inventory_items.group_id`, ainda nulo; tipo `group` na auditoria.
- Migração `097ca7dd5579` com os dados: um grupo por categoria de insumo comprado; o grupo de sistema **Produção** para os produzidos, que passam à categoria de estoque com o nome da categoria da sub-receita (criada se faltar); um vínculo por par em uso; "Semi-preparados" vazia excluída; "Produção" de insumo comprado vira o grupo "Produção (comprados)". O `downgrade` recusa quando há auditoria de grupo.
- Rotas `GET /groups`, `GET /groups/options`, `GET /groups/{id}` (todos os papéis) e `POST`/`PATCH`/`DELETE /groups`, `POST /groups/{id}/categories` (criar e vincular, ou vincular existente, inclusive inativa) e `DELETE /groups/{id}/categories/{category_id}` (só admin). Limites de 10 grupos (trava por empresa) e 15 categorias por grupo (`FOR UPDATE` no grupo); "Produção" reservado; grupo de sistema travado; auditoria de cada escrita.
### Alterado
- `services/categories.py`: `insert_category` extraído de `create_category` (sem mudança de comportamento das rotas de categoria).
### Decisões
- Caso 53 testado com a troca de categoria de um insumo já no grupo (Revisão 2 da spec): o `INSERT` esperaria a trava do grupo.

## 2026-12-10 — Revisão de nomenclatura: "Comprados" e "Produzidos" ([ADR-002](../adr/ADR-002-NOMENCLATURA-DE-INSUMOS-E-FICHAS.md)) e Inventory 44
**Módulos afetados:** inventory (frontend e backend), production, sales, movements
### Alterado
- O seletor e o filtro de tipo passam de "Insumo bruto" / "Insumo semi-preparado" para **"Comprados"** / **"Produzidos"**; selos e textos "Semi-preparado" viram "Produzido" (estoque, vendas, movimentações, lotes). Identificadores e URLs (`?tipo=bruto`, `?tipo=semi-preparado`) não mudam.
- Tabela de lotes do insumo: coluna "Lote / Fabricação" vira "Lote".
### Adicionado
- Inventory 45 (backend): mensagens de erro com o vocabulário novo ("insumos comprados", "produzidos", "produção"); códigos e contrato não mudam. Vale também para `sales`, `tech-spec` (`recipes`) e `production`.
- Inventory 44 (backend): `GET /inventory/lots?exclude_depleted=true` deixa os lotes de saldo zero fora da página e do total. O padrão da API não muda.

## 2026-12-10 — Merge da `develop` (importação de insumos) na série da contagem
**Módulos afetados:** inventory (backend, frontend e docs), sales (frontend)
### Corrigido
- `is_below_minimum` aceita limite pendente (`None`): com um insumo importado sem mínimo, o resumo do Estoque respondia 500. Insumo com limites pendentes nunca conta como abaixo do mínimo (F12 e Inventory 43).
### Alterado
- Revisão de merge do Alembic `a5ec30c7b330`, sem operações: junta a head da importação (`e41b9ac7026d`) e a da série da contagem (`c8c1681ad041`).
- A spec dos limites pendentes passa a ser a Inventory 43 (o 27 já era das leituras para contagens).
- Visão Geral: o aviso de limites pendentes fica acima da faixa da última contagem. O lembrete de saldo de vendas continua fora (Inventory 32), e o cozinheiro não vê o aviso (não busca o resumo).
- Vendas: a prévia e o resultado seguem sem mínimo, nível nem falta (Sales 20 e 21). Os ajustes da `develop` para mínimo pendente nesses campos saem junto com eles, e `BelowMinimumTable.vue` continua removido.

## 2026-12-11 — Confirmação de nova categoria na importação de insumos

- A prévia exibe os nomes de categorias com inicial maiúscula e reconhece grafias equivalentes em qualquer caixa.
- A ação Criar categoria abre uma confirmação com o nome formatado e atualiza a prévia após o cadastro.

## 2026-12-10 — Conferência antes de confirmar a importação

- A confirmação pede uma nova prévia se o cadastro de categorias mudar o vínculo de um insumo depois da conferência.

## 2026-12-11 — Fator de Correção na importação de insumos

- O modelo, a associação de colunas e a prévia incluem o Fator de Correção. Quando ausente, o cadastro usa 1,00.

## 2026-12-10 — Precisão numérica na importação Excel

- Remove resíduos de ponto flutuante das células numéricas, mantendo a validação de casas decimais e o texto informado na planilha.

## 2026-12-09 — Categorias na importação de insumos

- A prévia reconhece categorias ativas com grafia equivalente, sugere criar ou reativar as demais e pode ser atualizada após o ajuste.
- A prévia mostra o campo e o motivo da validação em português, incluindo nome longo e limites de estoque inválidos.
- Insumos em unidades (un) exigem números inteiros no mínimo, máximo e saldo inicial da planilha.

## 2026-12-03 — Conferência de importação de insumos

- Removido o passo a passo. A prévia usa o rodapé padrão e exibe 20 linhas por página.
- A seleção em lote prioriza insumos com limites pendentes. O cadastro confirmado volta automaticamente para a Visão Geral do Estoque.

## 2026-12-02 — Limites de estoque pendentes na importação (Inventory 43)
**Módulos afetados:** inventory, sales e recipes
### Alterado
- Mínimo e máximo ausentes deixam de bloquear a importação. A prévia mostra as pendências e o Estoque oferece um aviso com acesso à lista filtrada.
- A lista, os indicadores, Vendas e Fichas Técnicas passam a reconhecer o estado de limites pendentes.

## 2026-12-02 — Padronização da importação de insumos
**Módulo afetado:** inventory (frontend)
### Alterado
- Envio de CSV e Excel por seletor ou arraste, com leitura automática, cartão do arquivo e opção de troca no padrão de Vendas.
- Seletores do sistema para associar colunas e prévia paginada com situação por linha, valores de estoque e contador da seleção.

## 2026-12-01 — Importação de insumos CSV e Excel
**Módulos afetados:** inventory, core (leitor tabular), sales (adaptador do leitor)
### Adicionado
- Modelo CSV e rotas de prévia e confirmação para Admin e Estoquista; associação manual de colunas, indicação de linhas inválidas/repetidas e seleção das válidas.
- Confirmação relê e valida arquivo e colunas e grava os insumos selecionados em uma transação; cadastro existente gera auditoria e saldo inicial com custo.
- Nova página em Estoque e instruções em `frontend/src/features/inventory/IMPORTACAO.md`.
### Alterado
- Leitura de CSV/XLSX extraída de vendas para `core/tabular.py`, mantendo o adaptador do módulo de vendas.

## 2026-12-07 — Inventory 42, Revisão 4: a guarda do código digitado também no aparelho

**Módulos afetados:** operational (backend), inventory (docs)

### Alterado
- `GET /operational/inventory/lots/by-code` responde sempre 403 `FORBIDDEN_ROLE` (código digitado é só do admin e o aparelho nunca é admin). `GET /operational/inventory/labels` com `code` responde 403; com `lot_id` e porção (QR) segue 200.

## 2026-12-07 — Inventory 42, Revisão 3: o código digitado é só do admin, no servidor e no aparelho

**Módulos afetados:** inventory (backend e frontend)

### Alterado
- `GET /inventory/labels/by-code` com `code` e `GET /inventory/lots/by-code`: só o admin (decisão 168). Estoquista e cozinheiro recebem 403 `FORBIDDEN_ROLE`, sem dado. O admin recebe o mesmo de antes. A leitura por `lot_id` e porção segue aberta a todos.
- Aparelho: o `DeviceLabelReadingDialog` lê só pela câmera (sai a aba "Digitar código").

### Removido
- `lookup` e `findLot` do `useDeviceLabelReading`, a prop `mode` do `DeviceReadList` e as props `device` e `included` do `LabelCodeLookup` (só o aparelho as usava).

## 2026-12-07 — Operational 13: Insumos no aparelho, perda pela linha e leitura só de baixa

**Módulos afetados:** inventory (frontend), transactions (frontend: rota e tela de Movimentações do aparelho saíram)

### Alterado
- Aparelho: o menu tem **Insumos** (ordem 17) e não tem **Movimentações** (decisão 159). `DeviceItemsView` lista os insumos com nome, unidade e categoria, sem saldo, com busca e filtro de categoria.
- Insumo bruto: "Registrar perda" abre `DeviceLossDialog` (quantidade, causa, justificativa de 10 a 500 caracteres, confirmação e PIN no fim). A perda grava como Perda no livro (decisão 160). Sem corrigir nem cancelar: só o admin estorna. Semi-preparado: "Ver lotes" leva à lista de lotes do aparelho.
- Ler etiqueta do aparelho: cada leitura entra como "Porção baixada" ou "Pote baixado" (decisão 151). Sem devolução, sem sobra e sem quantidade do pote. Etiqueta já usada é recusada. O lote só manda operações `use`.

### Removido
- `features/movements/device/` (Movimentações e perda do aparelho), `MyMovementsTable`, `MyMovementBadge`, `MyMovementActionsMenu`, `DeclaredLossFields`, `useLossItemSearch` e `useDeclaredLosses`. O `App.vue` deixa de montar o `DeviceDeclaredLossHost`.

### Não alterado
- `shared/composables/useDeclaredLoss.ts` segue no código por decisão do usuário (a), sem consumidor de produção.
- Sem migração e sem mudança de API. Verificação no navegador do aparelho: não feita.

## 2026-12-07 — Inventory 42 Leitor só QR; "Digitar código" só para o admin (tela e guarda do código no servidor)
**Módulos afetados:** inventory (frontend e backend), stock-count (backend, só a guarda do `code`)
### Alterado
- `LabelReadingDialog` (app) e `CountLabelReadingDialog` (contagem): a aba "Digitar código" só aparece para o admin (sessão em `features/auth/store.ts`, `hasRole('admin')`). Para os outros papéis não há seletor de modo: a câmera fica direto, e aparece a linha "Não conseguiu ler? Peça ao admin para ler esta etiqueta pelo código." (D3, texto da §11 da spec). Sem campo de código fora do admin.
- Backend, por decisão 168 (opção A, autorizada pelo usuário na sessão): `GET /inventory/labels/by-code` com `code` e `POST /stock-count/executions/{id}/labels` com `code` respondem 403 `FORBIDDEN_ROLE` para o estoquista, antes da checagem de responsável. A leitura pela câmera (`lot_id` e porção) não muda.
### Não alterado
- Aparelho (`features/inventory/device/`, `DeviceLabelReadingDialog`): a aba segue até a Operational 13, por instrução do coordenador.
- `BaseQrScanner` e `qr-decoder.ts`: sem mudança. O texto de câmera negada ou ausente (§11) não foi trocado: o componente escreve o próprio texto, que diz "ou use Digitar código".
### Pendente
- O estoquista ainda digita pelo caminho do lote do app (`GET /inventory/lots/by-code` e leitura por `lot_id`). A guarda pedida não cobre esse caminho; ver a decisão em `docs/inventory/SUMMARY.md`.
- O cozinheiro segue lendo por `code` em `labels/by-code`, como antes; a 168 diz "só o admin".
### Verificação
- Backend: `test_typed_code_is_not_for_stockist` nos dois arquivos (403 do estoquista com `code`, leitura pela câmera ainda 200 para o estoquista, e admin com `code`); suíte completa `TEST_DB=local uv run pytest`: 2769 passando, 0 falhando.
- Frontend: `LabelReadingDialog.test.ts` e `CountLabelReadingDialog.test.ts` (sessão de admin nos testes antigos; casos de estoquista novos): 14 passando nos dois arquivos. Suíte completa do frontend: 2535 testes passando nas linhas do reporter, 0 falhando; o resumo do vitest não saiu (o processo travou na finalização). `npm run lint` e `vue-tsc --noEmit -p tsconfig.app.json` sem erro.
- Navegador não verificado (critérios de navegador não rodados nesta sessão).

## 2026-12-07 — Inventory 41 Estoque do cozinheiro e leitura no app como baixa total (tela)
**Módulos afetados:** inventory (frontend), e os arquivos do aparelho que parseiam o contrato da Inventory 38 (sem mudança de comportamento)
### Adicionado
- Visão do cozinheiro no Estoque: lista com Insumo, Unidade e Categoria (`InventoryItemsTable` com `cook`), sem cartões, nível, aviso de contagem nem ações; detalhe com nome, unidade, categoria e tipo, e "Ver lotes" para o semi-preparado (`ItemDetailView` com `cookMode`).
- `useCookItem` (`GET /inventory/items/{id}` com `ItemCookOut`), `inventoryService.listCookItems`, `getCookItem`; `itemCookSchema`. O descarte do vencido pelo diálogo de leitura usa o `discardLot(lotId, justification)` da Inventory 20 Revisão 3.
- Justificativa do descarte no diálogo de leitura, de 10 a 500 caracteres (decisão 163); fecha a pendência da Inventory 20 Revisão 3 para a leitura da etiqueta.
### Alterado
- Rota `estoque` aberta ao cozinheiro (`roles: admin, stockist, cook`); categorias e troca de unidade continuam restritas.
- `LabelReadingDialog` e `useLabelReading` são leitura de baixa total: sem quantidade, devolução, sobra nem "Desfazer". Mensagens "Porção baixada." e "Pote baixado: o lote acabou.".
- `labelUseSchema` e `labelInfoSchema` seguem o contrato da Inventory 38 (sem os seis campos; com `reversed`, `can_reverse` e `reversal_refusal`).
- Aparelho: só para parsear o contrato novo. O passo de quantidade do pote e a devolução e a sobra do aparelho ficam como estavam (decisão do usuário, opção B; mudança fica para a Operational 13).
### Removido
- "Declarar perda" do menu do insumo e do detalhe (decisão 159).
- `returnLabel` e `labelLeftover` do serviço do app, e os tipos `LabelReturnResult` e `LabelLeftoverResult`.
### Verificação
- Suíte completa do frontend: 342 arquivos e 2531 testes passando, depois da última mudança de código (com o merge da `origin`); `npm run lint` e `vue-tsc` sem erros. Navegador não verificado (fica para a skill `verify`).
## 2026-12-07 — Descarte de lote com justificativa (Inventory 20 Revisão 3)
**Módulos afetados:** inventory (frontend)
### Alterado
- "Descartar lote" do bloco Lotes do insumo pede a justificativa (decisão 163): campo de 10 a 500 caracteres, sem espaços nas pontas, e o botão só habilita com ela. O texto vai no corpo de `POST /inventory/lots/{id}/discard`. Um 422 na justificativa aparece sob o campo.
### Pendente
- A leitura da etiqueta (A14, `useLabelReading`) ainda descarta sem justificativa: a API recusa com 422 até o painel de descarte ganhar o campo.
### Verificação
- `ItemLotsSection.test.ts` (campo, botão, envio e 422) e `service.test.ts` (corpo do descarte); sem migração nem backend.

## 2026-12-06 — Inventory 38 Leitura como baixa total e estorno da leitura
**Módulos afetados:** inventory (backend), operational (lote do aparelho), production e stock_count (só testes)
### Adicionado
- `POST /inventory/label-uses/{id}/reversal` (admin, com senha e motivo): estorna a leitura feita por engano com uma linha `reversal` pelo valor da original, na data da decisão 148; a etiqueta volta a "Guardada" e o saldo volta ao lote, inclusive de lote vencido e de leitura dentro de uma OP. Recusas: `LABEL_USE_ALREADY_REVERSED`, `LABEL_REVERSAL_NOT_ALLOWED`.
- `LabelUseOut.reversed`, `can_reverse` e `reversal_refusal`; `reverse_label_use` no `public.py`.
- `get_label_exits` (`LabelExit`, `LabelExitKind`): a linha que tirou cada etiqueta usada do estoque (leitura, perda do lote, descarte ou contagem), para a Stock-Count 31.
- `CountLotLine.reissue_label`: o pote pesado na contagem fica com a etiqueta aguardando impressão; o estorno da contagem a devolve a "Guardada".
### Alterado
- A leitura é baixa total: a porção sai inteira e o pote sai com o saldo inteiro do lote (`POST /label-uses` sem `quantity` nem `corrects_use_id`). Só admin e estoquista leem pelo app (cozinheiro: `403`).
- O lote do aparelho (`POST /operational/labels/batch`) tem só leituras.
### Removido
- Devolução e sobra etiquetada (`/return`, `/leftover`, `return_label`, `label_leftover`, `LABEL_RETURN_HOURS` e os erros só deles). As linhas e a tabela `stock_label_returns` antigas continuam como histórico.
### Verificação
- 25 casos novos e a suíte completa passando; sem migração.

## 2026-12-06 — Inventory 40 Saída, Perda e Ajuste manuais de volta
**Módulos afetados:** inventory (backend)
### Adicionado
- `POST /inventory/movements` aceita de novo Saída (`production_use`), Perda (`waste`) e Ajuste (`stock_adjustment`) para admin e estoquista, sem `lot_id` e com a data de agora; só a Entrada leva `received_at`. Saída e Perda saem pelo custo médio do momento; o Ajuste positivo leva o preço digitado.
- Semi-preparado: o movimento manual mexe só no "Sem lote"; sem saldo nele, `409 SEMI_LOT_MANUAL_NOT_ALLOWED`, mesmo que os lotes tenham saldo.
- O admin estorna os quatro tipos sem origem; a data do estorno segue a decisão 148.
### Removido
- `MANUAL_MOVEMENT_NOT_ALLOWED` e `purchase_body` (a rota volta a ler o corpo por `create_movement_body`).
### Verificação
- 20 casos novos e a suíte completa passando; sem migração.

## 2026-12-06 — Inventory 39 Perda no livro; o app do cozinheiro só consulta
**Módulos afetados:** inventory (backend e migração), operational (aparelho)
### Adicionado
- `register_declared_loss` grava a linha `waste` agora, pelo custo médio, com causa e justificativa (10 a 500 caracteres), e a perda declarada ligada a ela (`movement_id`); recusa sem mostrar o saldo (`LOSS_EXCEEDS_STOCK`) e recusa semi-preparado (`LOSS_SEMI_BY_LOT`).
- `POST /inventory/lots/{id}/losses` (admin e estoquista): perda das etiquetas escolhidas de um lote porcionado ou do pote inteiro; lote vencido aponta o descarte (`LOT_EXPIRED_USE_DISCARD`); `register_lot_loss` no `public.py`.
- `post_order_loss` e `OrderLoss` no `public.py`: a perda da OP cancelada sai até o saldo e devolve o que faltou.
- Estorno de `waste` pelo admin: a perda pelo lote devolve as etiquetas (`LOSS_REVERSAL_NOT_ALLOWED` quando uma já foi usada de novo); o descarte de vencido não se estorna.
- Migração `d9eac3448fcc`: `stock_declared_losses.movement_id` (único) e `lot_id`.
### Alterado
- `POST /lots/{id}/discard` pede `justification` e vira `notes` da linha; descarte, perda pelo lote e reimpressão de etiquetas passam a admin e estoquista (cozinheiro: `403`). No aparelho, o descarte leva a justificativa junto do PIN.
### Removido
- `POST`, `GET`, `PATCH` e `DELETE /inventory/declared-losses`, `GET /inventory/my-movements`, e no aparelho a correção e o cancelamento da perda e `GET /inventory/kitchen-movements` (respondem `404`).
### Verificação
- 29 casos novos (38 testes) passando; `downgrade -1` não verificado (recusado pelo classificador da sessão).

## 2026-12-04 — Ajustes das perguntas do `shared`
**Módulos afetados:** inventory (frontend), movements (frontend)
### Alterado
- Leitura da etiqueta: "Ler QR Code"/"Digitar código" e "Tirar"/"Devolver" com os ícones dentro do controle (A04), também no aparelho.
- Detalhe do insumo: "contado há…" dentro do cartão "Saldo atual" (I02).
- Menu do cozinheiro: "Movimentações" no lugar de "Minhas movimentações", que saía cortado; o título da página não muda.

## 2026-12-06 — Inventory 37 Data do estorno em ciclo fechado e leituras do livro por ciclo
**Módulos afetados:** inventory (backend)
### Alterado
- Estorno manual (`reverse_movement`): a linha de estorno leva a data da linha original, salvo quando uma contagem validada mediu o insumo depois dela (`last_counted_at`); então leva a data de agora e cai no ciclo aberto (decisão 148). Saldo, custo médio e ordem do livro não mudam. O estorno da contagem não muda.
### Adicionado
- `get_cycle_ledger_totals` (`public.py`): R$ por trecho entre fechamentos, insumo e tipo, com compras e saldo inicial; `entries_until` limita cada insumo ao marcador da validação.
- `get_dated_reversals` (`public.py`): estornos datados depois da linha original, com a data da original.
- Teste de contrato da decisão 149 em `test_architecture.py`: `ledger.append` com data do fato só nos caminhos registrados.
### Pendente
- Divergência da decisão 149 (Inventory 37, Revisão 1): `items.change_base_unit` e `production_output.post_production_output` também datam a linha pelo fato. Aguardando decisão do usuário.

## 2026-12-04 — Correções da verificação ponta a ponta (F12, F7)
**Módulos afetados:** inventory (backend e frontend), operational (aparelho). Relatório: `VERIFICACAO-CONTAGEM-E-ETIQUETA.md` (arquivo removido)
### Corrigido
- **F12:** o insumo com mínimo 0 deixa de contar como "abaixo do mínimo" quando está sem estoque, no card do resumo e no filtro da lista (`valuation.is_below_minimum`). O nível segue "Sem estoque" (Inventory 03, Revisão 5).
- **F7:** "Ler etiqueta" do aparelho abre no último modo usado; pelo código, a grade marca "lida agora" e a escolha se limpa depois de incluir (`LabelCodeLookup` ganha `included`; Operational 10, Revisão 4).

## 2026-12-04 — Stock-Count 22 Fim da reserva e da separação
**Módulos afetados:** inventory (backend, migração e frontend)
### Removido
- Reserva (Inventory 14) e separação (Inventory 18): código, rotas, tabelas `stock_reservations` e `stock_separations` (migração `76c98ea50f7d`) e o estado `separated` das etiquetas (as antigas viram `stored`).
- Do insumo: `reserved_quantity`, `free_quantity`, `reservations`, `separated_quantity`, `unlotted_stored_quantity`. Do lote: `separated_quantity`, `stored_quantity`. O `portionStatusSchema` do frontend recusa `separated`.
### Alterado
- `StockReference` e `StockShortage` em `services/contract.py`.

## 2026-12-04 — Ajustes da verificação no navegador e no Figma (Inventory 32, Revisão 6)
**Módulos afetados:** inventory (frontend), `App.vue` (hosts das pontes; conserta também a Transactions 20 e a Stock-Count 14)
### Corrigido
- Os diálogos abertos pelas pontes ("Ler etiqueta", "Declarar perda" e o painel de movimentação) não abriam no app: os hosts do `App.vue` ganham um `BaseTooltipProvider`.
- A tabela do Estoque cabe em 960 px de novo: "contado há…" quebra em até duas linhas, e o menu ⋮ volta a aparecer sem rolagem.
- "Digitar código": depois de cada leitura, a grade do lote mostra a porção como "usada" e limpa a escolha.
### Alterado
- Faixa da última contagem com o ícone de relógio; "Ler QR Code" / "Digitar código" no tom da marca.

## 2026-12-03 — Inventory 34 Cozinheiro sem Estoque e "Minhas movimentações" (frontend)
**Módulos afetados:** inventory e movements (frontend), auth (guard), nav (menu do cozinheiro)
### Adicionado
- Tela "Minhas movimentações" (`/minhas-movimentacoes`, só o cozinheiro, `order: 30` no menu): o que a pessoa registrou nos últimos 7 dias (`GET /inventory/my-movements`), agrupado por dia ("Hoje, 03/12", "Ontem, 02/12"), com os selos Leitura, Devolução, Sobra, Produção concluída, Perda declarada e Descarte, 50 linhas por página.
- Botões "Declarar perda" e "Ler etiqueta" (pela ponte); menu da linha com "Ver lote" (lotes com a busca), "Devolver" (a leitura pela ponte, com o código do lote e a porção) e, na perda ainda editável, "Corrigir perda" e "Cancelar a declaração".
### Alterado
- O Estoque (`/estoque` e filhas) passa a ser só do admin e do estoquista: sai do menu do cozinheiro e a URL mostra "Acesso negado" (decisão 122).
- `CancelLossDialog` aceita `CancellableLoss` (id, item, quantidade, unidade e data), que a aba de perdas e a tela nova preenchem.
- Guard de rotas (`features/auth/route.ts`): cada rota do caminho com `roles` precisa aceitar o papel; uma filha mais estreita que a mãe continua estreita.

## 2026-12-03 — Inventory 32 Estoque sem reserva e leitura da etiqueta no app (frontend)
**Módulos afetados:** inventory (frontend), shared (ponte), App.vue
### Adicionado
- Diálogo "Ler etiqueta" (`LabelReadingDialog`) atrás da ponte `shared/composables/useLabelReading` e do `LabelReadingHost` no `App.vue`: leitura pelo QR e pelo código do lote com a grade de porções, lote inteiro por quantidade ("Tirar" e "Devolver"), devolução, "Desfazer", sobra etiquetada com "Ver lote", descarte do lote vencido, correção da OP concluída e leitura dentro de uma OP. Cada leitura grava na hora.
- "contado há X dias" abaixo do saldo na Visão Geral e no detalhe, em cinza, âmbar e vermelho; faixa "Última contagem completa há X dias" com "Ver contagens".
- "Declarar perda" no menu da linha e no menu "Ações" do insumo bruto, pela ponte da perda declarada.
- Detalhe do bruto: legendas "média das entradas" e "saldo × custo médio" e o aviso de que o saldo do bruto é o da última contagem mais as entradas.
### Removido
- Reservas do detalhe (`ItemReservations`), a coluna "Separado" do bloco Lotes e o aviso de saldo desatualizado das vendas no Estoque (`useSalesStatus`, `getSalesStatus`); os schemas deixam de ler reserva, livre, separado e vencido.

## 2026-12-03 — Inventory 36 Tipo do insumo nas movimentações (backend)
**Módulos afetados:** inventory
### Adicionado
- `MovementOut.item.kind` (`raw` ou `semi_prepared`) e o filtro `item_kind` em `GET /inventory/movements`, para separar "Consumo da contagem" de "Saída sem leitura" (J03).

## 2026-12-03 — Inventory 35 Leitura das perdas declaradas para a aba de Movimentações (backend)
**Módulos afetados:** inventory (contrato), stock-count (próximo consumidor)
### Adicionado
- `list_declared_loss_rows` no `public.py`: perdas com canceladas opcionais, categoria, busca pelo nome do insumo, filtros por insumo, pessoa, causa e período, `from_device` e o valor estimado pelo custo médio de agora; paginação opcional.
- `list_declared_loss_actors`: quem já declarou, para o filtro de pessoas.
### Alterado
- `can_edit` passa a ser `False` em perda cancelada (só visível na leitura nova; a rota da Inventory 29 continua sem canceladas).

## 2026-12-02 — Separação desativada no app (Operational 09, revisão 2)
**Módulos afetados:** inventory (rotas), operational
### Removido
- As rotas da separação deixam de ser registradas no app (decisão 101 da contagem): `GET /inventory/separations`, `.../summary`, `POST /inventory/separations`, `.../returns` e `.../expired-losses` respondem `404`. Nada foi apagado: router, serviços, schemas, testes e tabelas ficam até a Stock-Count 22, e os testes montam o router só durante a execução (`separation_routes`).

## 2026-12-02 — Inventory 33 Leituras do cozinheiro sem quantidade e movimentações dos cozinheiros (backend)
### Adicionado
- `GET /inventory/my-movements`: o que a pessoa fez nos últimos 7 dias (leituras, devoluções, sobras, produções, descartes e perdas declaradas), com a quantidade da própria ação; `list_kitchen_movements` para o aparelho.
### Alterado
- Cozinheiro (e aparelho): insumos e lotes sem estoque, saldo nem R$; lotes com "7 de 10 porções de 0,5 kg" e lote inteiro sem quantidade. Resumo, histórico do insumo e histórico do lote passam a `403` para ele; o aparelho perde o histórico do lote.

## 2026-12-01 — Inventory 29 Data do recebimento, Movimentações restritas e perda declarada (backend)
### Adicionado
- `received_at` na Entrada, gravado como data do fato, e `effective_at` em `MovementOut`.
- Perda declarada do bruto (`/inventory/declared-losses`): todos declaram; corrige e cancela quem declarou até a contagem seguinte do insumo, depois só o admin; lista para admin (com valor) e estoquista. Só explica: não baixa. Migração `d1f90a52c6b8`.
### Removido
- Saída, Perda e Ajuste manuais (`MANUAL_MOVEMENT_NOT_ALLOWED`) e o estorno deles. O estorno manual é só da Entrada. **O frontend atual ainda mostra essas ações até a Transactions 20.**

## 2026-12-01 — Inventory 31 Contrato da OP: Entrada pelo custo da ficha (backend)
### Adicionado
- `post_production_output`: lote, etiquetas e Entrada pelo último custo médio conhecido da ficha, sem saída e sem saldo exigido; "custo incompleto"; validade herdada das etiquetas ainda lidas na OP; "origem não informada" quando um semi da ficha não teve leitura.
### Alterado
- `GET /inventory/lots/{id}/inputs` mostra cada insumo uma vez, descontadas as devoluções e as sobras.

## 2026-12-01 — Inventory 30 Leitura da etiqueta, devolução e sobra
**Módulos afetados:** inventory
### Adicionado
- `POST /label-uses`, `GET /labels/by-code`, `POST /label-uses/{id}/return`, `POST /label-uses/{id}/leftover` e `GET /lots/{id}/label-uses`, para todos os papéis, sem saldo nem R$ (migração `9b3e6f12c8d4`).
- Contrato para a OP, o aparelho e a Contagem; `label_code` na impressão; `origin_corrected` no lote.
- Em lote porcionado, saldo = soma das etiquetas em estoque, conferido na leitura, na devolução, na sobra e na contagem.
### Decisões
- Código digitável `lote-número`; a etiqueta que gerou sobra fica `replaced`.

## 2026-12-01 — Inventory 28 Livro-razão da contagem
**Módulos afetados:** inventory, transactions (código em `inventory`), production (data das linhas da OP)
### Adicionado
- **Data do fato** (`effective_at`) em toda linha do livro, com índice por empresa; linhas antigas recebem o `created_at` e o estorno, a data da linha estornada (migração `7d20b5c9e6f1`).
- Tipos `count_consumption`, `count_surplus`, `label_use` e `label_return`; origem `stock_count`; `portion_id` na alocação; `last_counted_at` no insumo (lista e detalhe).
- Contrato `post_stock_count`, `reverse_stock_count`, `lock_stock_items` e `get_lines_since`, para o `stock_count`.
### Alterado
- `POST /movements/{id}/reversal` recusa linha de contagem; o card "Saídas" inclui contagem e etiquetas, líquidas.
### Decisões
- Uma linha por parte (insumo, pote ou etiqueta). No estorno com saldo refeito zero, o último custo médio conhecido fica (o fato F27 do acordo não valia nesse caso).

## 2026-12-01 — Sales 20 Sai o contrato de vendas
**Módulos afetados:** inventory, sales
### Removido
- `services/sales_ledger.py` e os dez nomes de vendas do `public.py`: as vendas não baixam mais o estoque. `sale_consumption` e a origem `sales` ficam no livro para o histórico.
### Adicionado
- `round_to_base` no `public.py`.

## 2026-11-25 — Inventory 27 Leituras para contagens
**Módulos afetados:** inventory (backend), stock-count
### Adicionado
- `public.py`: `get_stock_markers` (marcador do livro-razão, `entry_number` da última linha, com o saldo e o custo médio da mesma linha, numa consulta; `(0, 0, None)` sem lançamentos; inativos incluídos), `get_item_packages` (fardos ativas e inativas por nome) e `list_active_item_ids` (ativos, por categoria e nome, com `limit` e filtro de categorias), com os DTOs `StockMarker` e `ItemPackageInfo`. Só leitura, sem trava e sem `commit`. Implementação em `services/count_reads.py`.
### Alterado
- `StockItemInfo` ganha `sku` (no fim do dataclass).

## 2026-11-20 — Barra de filtros e contador no rodapé (UI 15)
**Módulos afetados:** inventory (frontend), components
### Alterado
- Insumos e Categorias: a barra usa o `BaseFilterBar` (busca na largura total quando os filtros não cabem) e o contador saiu dela; o rodapé da tabela mostra "Exibindo 1 a 10 de 124 insumos" (`BaseTableFooter`).

## 2026-11-20 — Ajuda do "Item de revenda" lida com a caixa
**Módulos afetados:** inventory (frontend), components
### Corrigido
- A ajuda do "Item de revenda" passou para a prop `hint` do `BaseCheckbox` e é lida pelos leitores de tela junto com a caixa.

## 2026-11-20 — Inventory 26 Aviso de saldo desatualizado
**Módulos afetados:** inventory (frontend), série do `sales`
### Adicionado
- Visão Geral: relógio ao lado de "Saldo" com o tooltip "Vendas lançadas até 09/11 · há 9 dias" (admin e estoquista) e, só para o admin, o lembrete "Última venda lançada há N dias" com "Lançar vendas".
- Detalhe do insumo: a legenda sob "Saldo atual" (admin e estoquista).
- `inventoryService.getSalesStatus` com schema próprio e a chave `['sales', 'status']`: o cozinheiro e o aparelho não chamam; qualquer falha some em silêncio.
### Alterado
- A grade dos cartões do detalhe alinha pelo topo (a legenda não empurra os outros cartões).

## 2026-11-19 — Inventory 25 Item de revenda no cadastro, no detalhe e na lista
**Módulos afetados:** inventory (frontend), série do `sales`
### Adicionado
- Caixa "Item de revenda" com a ajuda, no cadastro e no detalhe do insumo bruto (oculta para semi-preparado; desabilitada para o cozinheiro); `RESALE_NOT_ALLOWED` aparece embaixo dela.
- Selo "Revenda" (tom `info`) na lista e no título do detalhe.
- Filtro "Revenda e demais / Só revenda / Sem revenda" na Visão Geral, guardado em `?revenda=sim|nao` e enviado como `is_resale`; some e é limpo na visão "Insumo semi-preparado".
- Histórico: "Item de revenda: Não → Sim" e "Sim → Não".
### Alterado
- `is_resale` obrigatório em `itemSchema` e `itemListSchema`; `isResale` nos valores do formulário, enviado no cadastro e, no `PATCH`, só quando muda.
- A faixa de filtros da Visão Geral quebra linha no `xl` com o quinto controle (como Movimentações).
### Decisões
- D4: implementado sem frame novo; o usuário aprova pelas capturas no fim da série (decisão de 2026-11-19). Ver [Inventory 25](../../../specs/inventory/completed/SPEC-25-FRONT-ITEM-RESALE-INVENTORY.md), revisão 1.

## 2026-11-19 — Inventory 24 revisão 5: categoria no `StockItemInfo`
**Módulos afetados:** inventory (contrato), sales (consumidor)
### Adicionado
- `StockItemInfo.category` (nome da categoria), carregado por `get_stock_items` numa consulta a mais por chamada (`get_items_by_ids(with_category=True)`). Pedido pela conferência das vendas (Sales 05); decisão do usuário.

## 2026-11-19 — Inventory 24 Insumo de revenda (`is_resale`)
**Módulos afetados:** inventory (backend), operational (leitura), série do `sales`
### Adicionado
- Coluna `inventory_items.is_resale` (padrão `false`) com o `CHECK resale_only_raw`; migração `2189bbaa3a5c` (validada com `upgrade`, `downgrade -1`, `upgrade` e `alembic check` no banco local).
- `POST /items` e `PATCH /items/{id}` aceitam `is_resale` (auditado; `null` recusado; semi-preparado marcado → `422 RESALE_NOT_ALLOWED`); `ItemOut` e `ItemListOut` trazem o campo; `GET /items` filtra por `is_resale` e por `base_unit`.
- `services/resale.py`: `mark_resale` (bruto ativo, idempotente, auditado, sem `commit`) e `ResaleMark`, exportados no `public.py`. `StockItemInfo` ganha `is_resale` e `min_stock`.
- Testes: `test_item_resale_api.py` (casos 01 a 13 e 20), `test_item_resale_public.py` (15 a 17 e 19), caso 14 em `test_item_models.py`.
### Alterado
- O histórico de criação e de exclusão do insumo guarda `is_resale` (o texto do campo no histórico vem na Inventory 25).

## 2026-11-19 — Inventory 23 Contrato de consumo por venda: prévia e baixa parcial
**Módulos afetados:** inventory (backend), série do `sales`
### Adicionado
- `services/sales_ledger.py`: `preview_sale_consumption` (sem gravar e sem trava) e `post_sale_consumption` (insumos travados um por vez em ordem de id; uma linha `sale_consumption` por insumo com cobertura, origem `sales` e a referência do lançamento). Uma só conta para as duas (`_plan`): cobertura da Saída manual sem reservas (separado e lote vencido intocados), arredondamento único half up, falta com motivo `NO_STOCK` ou `ONLY_EXPIRED`, custo médio do momento, nível depois da baixa. Nunca recusa por falta de saldo; insumo sem cobertura não gera linha.
- `units.round_to_base`; `lots.plan_outgoing_parts` (alocação PVPS sem gravar); `_outgoing_parts` com `lock`.
- `public.py` e `test_architecture`: `SaleShortfallReason`, `SaleConsumptionRequest`, `SaleConsumptionLine`, `SaleConsumption`, `preview_sale_consumption`, `post_sale_consumption`.
- Testes: `test_sale_ledger_public.py` (casos 01 a 16, com a paridade com a Saída manual) e `test_sale_ledger_concurrency.py` (casos 17 a 20, provados falhando sem a trava do insumo).
### Decisões
- A cobertura é arredondada **para baixo** à precisão da base (g e ml inteiros, `un` com 3 casas) antes de comparar com o pedido: um saldo legado fracionário nunca gera uma linha inexata. Sem efeito nos saldos exatos (revisão 1 da spec).

## 2026-11-13 — Inventory 22 Contrato do estoque para o Modo Operacional
**Módulos afetados:** inventory, operational (consumidor), production (lançamentos)
### Adicionado
- `public.py` exporta as leituras do aparelho (lotes, etiquetas, histórico e insumos do lote, separação, insumos e opções de categoria), as gravações (`separate`, `return_separated`, `register_label_prints`, `discard_lot`, `register_expired_loss`) e os schemas que elas usam.
- `device_id` opcional em `discard_lot`, `register_expired_loss`, `post_production_completion` e `post_production_loss`, gravado nas linhas do livro-razão.
- `tests/modules/inventory/test_inventory_device_contract.py`.
### Alterado
- Leituras de lotes, separação, insumos, categorias, reservas e da produção tipam `TenantContext` (CORE-02). Nenhuma regra mudou.
### Decisões
- Separação, devolução e reimpressão não ganham `device_id` (não gravam livro-razão nem auditoria); o rastro do aparelho fica no evento `declared_action` do `operational` (decisão do usuário, 2026-11-13).

## 2026-11-11 — Auditoria de responsividade: forma do custo inicial sem corte
**Módulos afetados:** inventory (frontend)
### Alterado
- Forma do custo inicial do insumo usa `wrap`, então "Preço por ..." e "Valor total" aparecem inteiros no celular. O filtro de tipo passa a usar `wrap` (ISSUE-002), sem o ajuste local de antes.

## 2026-11-11 — Auditoria de responsividade: enhancements de insumos e categorias
**Módulos afetados:** inventory (frontend)
### Alterado
- Tabela de insumos: no celular saem as colunas Código e Categoria; o nome do insumo fica visível ao rolar (ENH-001).
- Tabela de categorias: a coluna "Criada em" some no celular (até 768 px), para as ações ficarem ao alcance (ENH-002).
- Mensagens de sucesso de categorias: passam a flutuar na parte de baixo da tela e não empurram filtros e tabela (ENH-003).
- Aviso de nome semelhante no cadastro de insumo: flutua sobre os campos abaixo, sem deslocá-los (ENH-004). Mensagem de nome idêntico continua embaixo do campo.

## 2026-11-11 — Auditoria de responsividade: filtro de tipo de insumo no celular
**Módulos afetados:** inventory (frontend)
### Alterado
- Filtro "Todos / Insumo bruto / Insumo semi-preparado" (`InventoryKindSelector`): no celular os rótulos quebram em duas linhas em vez de terminar em "To..." ou "Insumo ...". O ajuste fica no componente da feature, sem mudar `BaseSegmentedControl`.

## 2026-11-10 — Inventory 21 Semi-preparados: filtros, custo e detalhe (telas)
**Módulos afetados:** inventory (frontend), série da revisão de estoque, fichas e produções
### Alterado
- Custo unitário com 2 casas na lista e no detalhe; insumo em g ou ml mostra o custo por kg ou L (`displayUnitCost`). O valor guardado e as contas não mudam.
- Filtro de nível antes do de status. Na visão de semi-preparados, a categoria oferece só "Semi-preparados"; trocar o tipo limpa a categoria escolhida.
- Detalhe do semi-preparado sem "Última compra" (fica o custo teórico da ficha).
### Decisões
- As movimentações continuam com o custo por unidade digitada em até 4 casas (fora do pedido da revisão).

## 2026-11-06 — Inventory 20 Lotes no detalhe do insumo e "Ver lotes" (telas)
**Módulos afetados:** inventory (frontend), série da parte 3 do `production`
### Adicionado
- Bloco "Lotes" no detalhe do insumo semi-preparado: "Sem lote" primeiro com "Regularizar", lotes por validade com guardado, separado e situação, "Imprimir" (leva ao lote com `?imprimir=todas`), "Descartar lote" no vencido, "Mostrar esgotados", rodapé com a conta do saldo e "Ver em Lotes e Validade".
- Botão "Ver lotes" e a nota na Visão Geral do Estoque com o seletor em "Semi-preparado"; a lista não muda (V7).
- `item.schema.ts`: `unlotted_quantity`, `expired_quantity`, `separated_quantity`.
### Verificado
- 12 testes novos; suíte do `inventory` com 247 testes verdes; `vue-tsc` e lint limpos; axe sem violações na story "com lotes"; bloco conferido contra o preview.

## 2026-11-05 — Concorrência dos lotes provada e corrigida
**Módulos afetados:** inventory (backend), production (testes)
### Corrigido
- Leituras com trava (`get_lot`, `lots_with_balance`, `active_separations`, `portions_for_update`, `get_conservation_mode`) relêem a linha (`populate_existing`): antes, um lote lido antes da trava voltava com o saldo antigo, e dois "Descartar lote" simultâneos gravavam a segunda Perda (recusada pelo banco com erro 500).
### Adicionado
- `test_lots_races.py`: dois descartes, separação × Saída com lote, duas devoluções e duas perdas por validade do mesmo lote; e conclusão × devolução do mesmo separado na produção. Todos os testes de concorrência da série foram provados falhando com as travas desligadas.

## 2026-11-05 — Inventory 19 Etiquetas, impressões e histórico do lote
**Módulos afetados:** inventory (backend), série da produção parte 3
### Adicionado
- Tabela `stock_lot_label_prints` (migração `f0803b682216`): uma linha por etiqueta pedida, com quem e quando.
- `GET /lots/{id}/labels`: dados de cada etiqueta (rótulo, quantidade, situação da porção, datas do lote, modo e faixa, responsável, quantidade do lote), `printable` com o motivo e o resumo de impressões (`print_count`, última e quem); substituídas por último. Sem o nome da empresa (vem da sessão, decisão 91).
- `POST /lots/{id}/label-prints`: registra a impressão das etiquetas pedidas (todos os papéis) e devolve só elas; lote vencido (`LOT_EXPIRED`), esgotado (`LOT_DEPLETED`) e porção Usada ou Substituída (`PORTION_NOT_PRINTABLE`) não imprimem; a sobra em "Etiqueta pendente" vira Guardada.
- `GET /lots/{id}/movements`: histórico do lote, mais recente primeiro, com o rótulo ("Entrada de produção", "Consumo em OP", "Saída", "Perda", "Ajuste", "Estorno"), a OP de referência e o saldo corrido do lote.
- `GET /lots/{id}/inputs`: origem do lote — insumos consumidos pela OP e, no semi-preparado, de quais lotes (ou "Sem lote") vieram.

## 2026-11-05 — Inventory 18 Separação e devolução
**Módulos afetados:** inventory (backend), transactions (motor), série da produção parte 3
### Adicionado
- Tabela `stock_separations` (migração `67bb664ff881`): quantidade separada e o que resta dela, por lote e porção ou do "Sem lote", com autor; sem lançamento no livro-razão.
- Rotas (todos os papéis): `POST /separations` (porções lidas pelo QR ou escolhidas, quantidade de lote inteiro, quantidade do "Sem lote"), `POST /separations/returns` (intacta → Guardada; em parte → porção Substituída e sobra nova em "Etiqueta pendente", com as datas do lote; usada → Usada; "Sem lote" por quantidade), `POST /separations/expired-losses` (Perda "Validade vencida" do separado vencido), `GET /separations` (um grupo por insumo com a cobertura das reservas, entradas pelo PVPS, "Use primeiro") e `GET /separations/summary`.
- Recusas: `PORTION_NOT_FOUND`, `PORTION_ALREADY_SEPARATED` (com quem e quando em `details`), `PORTION_USED`, `PORTION_REPLACED`, `PORTION_LABEL_PENDING`, `INSUFFICIENT_STORED_STOCK`, `ITEM_NOT_SEMI_PREPARED`, `RETURN_TOTAL_MISMATCH`, `SEPARATED_EXPIRED_NOT_RETURNABLE`, `SEPARATED_NOT_EXPIRED`, `LOT_EXPIRED`, e os novos `PORTIONS_REQUIRED` e `NOTHING_SEPARATED`.
- Contrato: `get_separation_coverage`, `suggest_lots_to_separate`, `SeparationCoverage`, `SeparationSuggestion`, `SeparatedStockInsufficientError`; `use_separated` em `post_production_completion` (consome o separado pelo PVPS; porções Usadas quando o separado do lote zera) e em `post_production_loss` (separado primeiro).
### Alterado
- Saída, Perda e Ajuste negativo manuais só sobre o guardado (`409 SEPARATED_STOCK_LOCKED`); livre da Saída = guardado válido − max(reservas − separado válido, 0); a alocação manual tira só do guardado.
- "Descartar lote" lança guardado e separado juntos e fecha as separações.
- `ItemOut.separated_quantity`, `LotListOut.separated_quantity`, `LotOut.stored_quantity`.

## 2026-11-05 — Inventory 17 Lotes, porções e alocações
**Módulos afetados:** inventory (backend), transactions (motor), série da produção parte 3
### Adicionado
- Tabelas `stock_lots` (saldo gravado, validade, cópia do modo, porcionamento, "Origem sem lote", lote que limitou a validade), `stock_lot_portions` (etiquetas, sem saldo) e `stock_lot_allocations` (somente-inserção por gatilho; `lot_id` nulo = "Sem lote") e a FK de `stock_movements.lot_id` (migração `3ce6e0259042`). Índices da decisão 50; o `downgrade` recusa se houver lote.
- Toda linha de insumo semi-preparado aloca nos lotes logo depois do `ledger.append`, com o insumo travado: Saída tira do "Sem lote" e dos lotes válidos pela validade (empate: produzido antes), nunca do vencido; Perda e Ajuste negativo tiram dos vencidos primeiro; Ajuste positivo e saldo inicial entram no "Sem lote"; estorno devolve aos mesmos lotes (lote esgotado volta a ter saldo; vencido continua vencido).
- `409 EXPIRED_STOCK_ONLY` na Saída quando o vencido está no caminho; saldo livre sem o vencido no `ItemOut`, na Saída e na reserva; `ItemOut.unlotted_quantity` e `expired_quantity` (semi-preparado).
- Rotas `GET /lots` (busca por insumo ou código, situação, categoria, insumo; ordem PVPS), `GET /lots/summary`, `GET /lots/by-code`, `GET /lots/{id}` (porções e rótulos) e `POST /lots/{id}/discard` (Perda "Validade vencida" do saldo do lote vencido, todos os papéis).
- Contrato: `post_production_completion(..., lot=LotRequest)` cria o lote com o código da OP, porções e restante, validade pelo menor prazo e "Origem sem lote"; `PostedLine.allocations`, `ProductionPosting.lot`; leituras `get_lots` e `get_reference_allocations` para a produção.
### Alterado
- Excluir modo de conservação usado por lote → `409 CONSERVATION_MODE_IN_USE`.
- `InventoryContractError` mora em `services/contract.py` (mesmo nome no `public.py`).

## 2026-11-05 — Inventory 16 Modos de conservação
**Módulos afetados:** inventory (backend), série da produção parte 3
### Adicionado
- Tabela `conservation_modes` (migração `f8883c6f2e2f`): nome único por empresa (sem acento e sem maiúsculas), faixa de temperatura, prazo padrão e teto opcional em horas (`CHECK` de 1 hora a 365 dias e prazo padrão ≤ teto), `is_active`. O `CHECK` da auditoria aceita `conservation_mode`.
- Rotas `GET /conservation-modes` (busca, status, paginação, `recipe_count`), `GET /conservation-modes/options` (ativos por nome), `POST /conservation-modes`, `POST /conservation-modes/suggested` (Refrigerado até 4 °C 72 h/teto 5 dias, Congelado −18 °C 30 dias/sem teto, Quente acima de 60 °C 4 h/teto 6 h; só os que faltam, idempotente), `PATCH /conservation-modes/{id}` (parcial; `max_shelf_life: null` tira o teto), `PATCH .../status` e `DELETE`. Escrita só do admin, leitura de todos; prazos saem em dias quando as horas dividem por 24.
- Limite de 10 modos ativos (`CONSERVATION_MODE_LIMIT_REACHED`) no cadastro, na reativação e nas sugeridas; `DEFAULT_SHELF_LIFE_ABOVE_MAX`; `SHELF_LIFE_CEILING_BELOW_RECIPES` com uma entrada por ficha em `details`; `CONSERVATION_MODE_IN_USE` também quando a FK `RESTRICT` de outra tabela barra a exclusão.
- Contrato público: `ConservationModeInfo`, `ShelfLife`, `ShelfLifeOut`, `ShelfLifeUnit`, `get_conservation_modes`, `shelf_life_out`, `to_hours`, `check_shelf_life_hours`, `describe_shelf_life`, `ConservationModeUsage` e `register_usage_check` (vários consumidores; o `inventory` não importa quem usa o modo).
### Decisões
- `register_usage_check` acumula consumidores e a FK vira `409` (decisão 93 A). Além do contrato da spec, o `public.py` exporta `to_hours`, `check_shelf_life_hours` e `describe_shelf_life`, para a ficha falar os prazos como o estoque.

## 2026-10-29 — Inventory 15 Reservado e livre no detalhe do insumo
**Módulos afetados:** inventory (frontend)
### Adicionado
- Bloco "Reservas de produção" no detalhe do insumo (todos os papéis), só quando há reserva: "Reservado: 48 kg · Livre: 2 kg", as OPs que reservam (mais antiga primeiro) com link para a OP e o aviso "O saldo está abaixo do reservado…" quando uma Perda ou um Ajuste deixou o físico abaixo da reserva.
- Schema do insumo com `reserved_quantity`, `free_quantity` e `reservations`.

## 2026-10-29 — Inventory 14 Reservas de saldo e saldo livre
**Módulos afetados:** inventory (backend)
### Adicionado
- Tabela `stock_reservations` (migração `ac82920afc5f`): quantidade na base, `status` (`active` · `released` · `consumed`), `origin`, `reference_id` sem FK e `reference_code`; FK `RESTRICT` para o insumo; índice parcial das ativas por insumo.
- Contrato público para o `production`: `StockOrigin`, `StockReference`, `ReservationLine`, `ReservationRequest`, `FreeStock`, `StockShortage`, `InsufficientFreeStockError`, `reserve_stock` (tudo ou nada, insumos travados em ordem de id), `release_reservations` e `get_free_stock` (lote) em `services/reservations.py`.
- `ItemOut` com `reserved_quantity`, `free_quantity` (para em zero) e `reservations` (ativas, mais antiga primeiro), para todos os papéis.
### Alterado
- Saída manual acima do saldo livre → `409 INSUFFICIENT_FREE_STOCK` ("Saldo livre insuficiente. Livre: 5 kg (45 kg reservados por OP-2026-001)."); Perda, Ajuste, Entrada e estorno não conferem a reserva.
- Insumo com qualquer reserva deixa de ser recém-criado (troca de unidade base e exclusão recusadas).
### Decisões
- O mesmo `reference.id` em dois pedidos da mesma chamada é recusado pelo contrato (Revisão 1 da spec).


## 2026-10-26 — Ajustes do teste manual (Inventory 13)
**Módulos afetados:** inventory (frontend), components
### Alterado
- Seletor de tipo com a opção escolhida no fundo claro da marca e borda `primary` (`BaseSegmentedControl` `tone="brand"`).
- Insumo semi-preparado sem selo: a coluna da categoria mostra "Semi-preparado" como texto, com o ícone, igual às outras categorias.
- Campo "Fator de correção padrão (FC)" no alinhamento dos outros campos, com a dica abaixo.
- Pop-up "Insumo cadastrado" com os botões em linha: "Cadastrar outro" e "Voltar para a lista", como o da ficha técnica.

## 2026-10-23 — Inventory 13 Telas do estoque: tipo do insumo, FC padrão e insumo semi-preparado
**Módulos afetados:** inventory (frontend), movements (frontend), série `tech-spec`
### Adicionado
- Seletor de tipo na Visão Geral (`InventoryKindSelector`: "Todos", "Insumo bruto", "Insumo semi-preparado"), no parâmetro `tipo` da URL; cards (`GET /items/summary?kind=`) e tabela (`GET /items?kind=`) seguem a seleção; fica fora do "Limpar filtros".
- Selo "Semi-preparado" na linha da tabela; estado vazio "Nenhum insumo semi-preparado" com o tipo escolhido.
- Campo "Fator de correção padrão (FC)" no cadastro e na edição (padrão 1,00; de 1,00 a 99,99; 2 casas), enviado como `correction_factor`; histórico "Fator de correção alterado de 1,00 para 1,15".
- `useRecipeByItem` e `inventoryService.getRecipeByItem` (`GET /recipes/recipes/by-item/{id}`; `404` lido como "sem ficha"): linha "Custo teórico da ficha" sob os cards do detalhe (não para o cozinheiro) e o link "Ver ficha técnica".
### Alterado
- Detalhe do insumo semi-preparado: nome desabilitado ("Nome definido pela ficha técnica."), sem o botão "Ações", fardos trocadas pelo texto da spec; o `PATCH` nunca leva `name`. Menu da linha só com "Ver detalhes".
- Exclusão recusada com `ITEM_IN_USE`: a mensagem da API no diálogo e o botão "Inativar". `SEMI_PREPARED_MANAGED_BY_RECIPE` mostra a mensagem e recarrega o insumo.
- Modal "Nova Movimentação": com insumo semi-preparado, o cartão "Entrada" fica desabilitado com a dica e uma Entrada marcada passa para "Saída"; `SEMI_PREPARED_PURCHASE_NOT_ALLOWED` vai para o aviso do topo.
- Schemas do item (lista, detalhe e o do modal) exigem `kind` e `correction_factor`; `inventoryKeys.summary(kind)` e `inventoryKeys.recipeByItem(itemId)`.
### Testes
- Casos 01 a 21 da spec, mais o `ITEM_IN_USE`, o `SEMI_PREPARED_MANAGED_BY_RECIPE` e o estado vazio. Suíte do frontend: 1062 testes verdes; `vue-tsc` e `lint` limpos.
### Decisões
- Revisão 1 da spec: mensagens do FC com 3 casas e vazio, `kind` do modal vindo do detalhe do insumo, estado vazio do tipo semi-preparado. Verificação no navegador fica para a verificação final da série.

## 2026-10-22 — Inventory 12 Contrato público do estoque e regras do insumo semi-preparado
**Módulos afetados:** inventory (backend), série `tech-spec`
### Adicionado
- `inventory/public.py`: unidades e nomes (`BaseUnit`, `ItemKind`, `StockLevel`, `Unit`, `base_unit_of`, `factor_to_base`, `is_compatible`, `to_base`, `to_display`, `clean_name`, `normalize_name`), leitura (`StockItemInfo`, `get_stock_items`, `search_item_ids`) e o insumo da sub-receita (`SemiPreparedRequest`, `InventoryContractError`, `SemiPreparedNameTakenError`, `create_semi_prepared`, `rename_semi_prepared`, `set_semi_prepared_status`). Nenhuma função faz `commit`.
- `services/stock_items.py`, `services/semi_prepared.py`; `repository.get_items_by_ids` e `repository.search_item_ids`.
- Categoria "Semi-preparados" (`SEMI_PREPARED_CATEGORY_NAME`) criada sob demanda, fora do limite de 200, e reativada quando inativa.
- Erros `SEMI_PREPARED_MANAGED_BY_RECIPE`, `SEMI_PREPARED_PURCHASE_NOT_ALLOWED` e `ITEM_IN_USE`.
### Alterado
- Insumo semi-preparado: `PATCH /items/{id}` com nome novo, `PATCH .../status`, `POST .../base-unit-change` e `POST .../packages` respondem `409 SEMI_PREPARED_MANAGED_BY_RECIPE`; Entrada por compra responde `409 SEMI_PREPARED_PURCHASE_NOT_ALLOWED`. Insumo bruto sem mudança.
- `DELETE /items/{id}`: auditoria e exclusão num savepoint; uma FK `RESTRICT` apontando para o insumo vira `409 ITEM_IN_USE`, sem apagar nem auditar.
- `services/categories.py` expõe `audit_category` e `category_snapshot` (antes privados).
### Testes
- Casos 01 a 20 da spec em `test_inventory_public.py`, `test_semi_prepared_rules.py` e `tests/test_architecture.py` (caso 18).
- Suíte do backend (`TEST_DB=local`): 937 testes verdes.

## 2026-10-22 — Inventory 11 Tipo do insumo e fator de correção padrão
**Módulos afetados:** inventory (backend), série `tech-spec`
### Adicionado
- Colunas `inventory_items.kind` (`raw` · `semi_prepared`, padrão `raw`) e `inventory_items.correction_factor` (`Numeric(4,2)`, padrão `1.00`), com os `CHECK` `ck_inventory_items_kind_valid` e `ck_inventory_items_correction_factor_min` (migração `b22cac0d0741`; os insumos existentes ficam `raw` com FC 1,00).
- `ItemKind`, `CORRECTION_FACTOR_PLACES` e `ItemsSummaryQuery` (`extra="forbid"`, só `kind`).
- Filtro `kind` em `GET /items` e `GET /items/summary`.
### Alterado
- `POST /items` aceita `correction_factor` (de 1,00 a 99,99, 2 casas; padrão `1.00`) e recusa `kind`; `PATCH /items/{item_id}` aceita `correction_factor`, não nulo e auditado.
- `ItemOut` e `ItemListOut` trazem `kind` e `correction_factor` para todos os papéis; o FC sai sempre com 2 casas.
- `GET /items/summary` recusa parâmetros que não conhece (`422`); antes os ignorava (Inventory 03, caso 28).
### Testes
- Casos 01 a 15 da spec em `test_items_create.py`, `test_items_update.py`, `test_items_read.py`, `test_items_list.py`, `test_items_summary.py` e `test_item_models.py`.
- Suíte do backend (`TEST_DB=local`): 896 testes verdes (403 do `inventory`).
### Verificado
- Migração no banco local: `upgrade` com um insumo existente (vira `raw`, 1,00) → `downgrade -1` (colunas e `CHECK` removidos) → `upgrade` (insumo de volta a `raw`, 1,00; os dois `CHECK` com o nome certo); `alembic check` sem diferença.

## 2026-10-13 — Inventory 10 Telas do estoque sem regra de valoração (ADR-001)
**Módulos afetados:** inventory (frontend), série `transactions`
### Removido
- Cartões "Método de valoração" do cadastro (`ItemStockSection`, prop `showValuation`) e do detalhe (bloco, diálogo "Trocar a regra de valoração?"), `inventoryService.setValuationMethod`, `useUpdateItem().setValuationMethod`, `valuationMethodSchema`, `ValuationMethod`, `VALUATION_COST_LABELS` e `VALUATION_ADMIN_HINT`.
### Alterado
- Schemas no contrato da Inventory 09: `itemSchema` com `average_cost` e `last_purchase_cost`; `itemListSchema` com `average_cost`. O cadastro não envia `valuation_method`.
- Detalhe: card "Custo médio" fixo, linha "Última compra: R$ 12,00 / kg" (ou "sem compras") sob os cards, só para quem vê custos; a seção virou "Limites de estoque" / "Mínimo e máximo usados no nível de estoque.".
- Visão Geral: legenda do custo sempre "Custo médio" (`AVERAGE_COST_LABEL`).
- Histórico: trocas antigas de regra continuam como "Regra de valoração: Custo médio → Última compra" (`LEGACY_VALUATION_LABELS` em `history.ts`).
### Testes
- Casos 01 a 08 da spec; fixtures de testes e stories com `average_cost`/`last_purchase_cost`. Fora da lista: `AddItemView.test.ts` (caso 39).
- `vue-tsc` e `eslint` sem erros; Vitest com 901 testes, 900 verdes na suíte inteira e o `route.test.ts` do estoque (estouro de 5 s sob carga, já conhecido) verde sozinho.
### Não verificado
- Navegador (cadastro e detalhe como admin e cozinheiro): fica para a verificação final do roteiro (V11), por decisão do usuário.

## 2026-10-13 — Inventory 09 Custo médio móvel como único critério (ADR-001)
**Módulos afetados:** inventory (backend), série `transactions`
### Removido
- Coluna `inventory_items.valuation_method` e o `CHECK` dela (migração `931f7e0fb0e8`; o `downgrade` volta todos para `moving_average`).
- `PATCH /items/{item_id}/valuation-method` (responde o `404` padrão), `set_valuation_method`, `ValuationMethod`, `UpdateValuationMethodRequest` e `valuation.current_cost`.
### Alterado
- `ItemOut`: saem `valuation_method` e `current_cost`; entram `average_cost` e `last_purchase_cost` (por unidade de exibição, 4 casas, `null` para o cozinheiro). `ItemListOut`: `current_cost` vira `average_cost`. `stock_value` e `total_stock_value` sempre por saldo × custo médio.
- `POST /items` aceita e ignora `valuation_method` (`moving_average` ou `last_purchase`) até a Inventory 10 estar em produção; outro valor segue `422`.
- Auditoria de criação e exclusão sem `valuation_method` no snapshot; registros antigos da troca de regra continuam no histórico como foram gravados.
### Testes
- Casos 01 a 08 da spec em `test_items_create.py`, `test_items_read.py`, `test_items_list.py`, `test_items_update.py`, `test_items_history.py` e `test_items_summary.py`; `test_items_base_unit.py` lê `average_cost` e `last_purchase_cost`. O caso 02 usa o custo médio real (R$ 45,8333/kg); o teste antigo gravava um `average_cost_after` fictício.
- Suíte do backend (`TEST_DB=local`): 755 testes verdes.
### Verificado
- Migração no banco do compose: `upgrade` → `downgrade -1` → `upgrade` com dois insumos (um em cada regra): depois do `downgrade`, os dois em `moving_average` e o `CHECK` de volta; depois do `upgrade`, coluna e `CHECK` ausentes; `alembic check` sem diferença.
### Incidente
- Na primeira tentativa, o `upgrade` falhou (nome do `CHECK` com o prefixo duplicado pela convenção; corrigido com `op.f`) e a cadeia de comandos seguiu para o `downgrade -1` a partir da `405ad29d39af`: **os insumos, fardos e lançamentos do banco local do compose foram apagados** (9 insumos e 8 lançamentos de teste; categorias, usuários e auditoria ficaram). O esquema foi refeito com `upgrade`. Aprendizado em [`_shared/learn`](../../_shared/learn/2026-10-13-alembic-chain-hides-failed-upgrade.md).

## 2026-10-08 — Inventory 05 Revisão 3 e Inventory 06 Revisão 3 (cards, filtros e inativos)
**Módulos afetados:** inventory, team (filtros), components (`BaseStatCard`, `BaseSelect`, `BaseInput`)
### Alterado
- Visão Geral: "Abaixo do mínimo" é um card como os outros, não mais um botão; o filtro fica no seletor de nível.
- Visão Geral: o status começa em "Todos os status" (opções "Todos os status", "Ativos", "Inativos").
- Visão Geral e Categorias: sem o selo "Filtro ativo"; os seletores em uso ficam com borda e texto vermelhos.
- Busca com o X do design no lugar do X azul do navegador; limpar aplica na hora.
- Insumo inativo sem cor na lista: linha atenuada, saldo e valor sem destaque, nível em cinza.
### Verificado
- Rodada final das correções do dia (Inventory 05 a 08, Team 04, UI-01/04/05): `vue-tsc` e `eslint` sem erros; Vitest com 898 testes, todos verdes depois de ajustar o texto "Voltar para Estoque" no teste do cadastro. O `route.test.ts` passou de 10 s uma vez com a suíte inteira (compila as páginas sob demanda) e passa sozinho.
- Sem verificação no navegador nesta rodada: o painel do navegador do agente ficou oculto.

## 2026-10-08 — Inventory 08 Revisões 3 a 6 (cards, nível, fardos, campos decimais e botão de voltar)
**Módulos afetados:** inventory, components (`BaseStatCard`)
### Alterado
- Detalhe do insumo: três cards do mesmo componente e da mesma altura (Saldo, custo da regra com "/ kg" como sufixo, Valor em estoque); o selo de Nível vai para o cabeçalho, ao lado do nome.
### Corrigido
- Linha do fardo no detalhe: "contém 1,2 kg = 1.200 g no estoque", sem o "·" e com um espaço entre cada palavra (Revisão 4).
- Estoque mínimo, Estoque máximo e a Quantidade de editar fardo abriam vazios no detalhe (Revisão 5; causa no `BaseDecimalInput`).
- "Voltar para Estoque" em todas as telas do inventory (detalhe e troca de unidade base usavam "Voltar para Visão Geral"); a story da Visão Geral quebrava ao voltar de um filtro por falta da rota do detalhe (Revisão 6).

## 2026-10-08 — Inventory 06 Revisão 2 ("Voltar para Estoque" nas Categorias)
**Módulos afetados:** inventory
### Adicionado
- Categorias de Insumo: botão "Voltar para Estoque" quando a tela foi aberta a partir do módulo Estoque (`history.state.back`); volta para a mesma página, com os filtros. Sem botão quando aberta pelo endereço ou de outro módulo.

## 2026-10-08 — Inventory 07 Revisões 3 a 6 (seções "Dados do Insumo", "Estoque & Valoração" e fardos)
**Módulos afetados:** inventory (cadastro e detalhe), components (`BaseSelect`)
### Alterado
- Rótulo "SKU / código interno (opcional)".
- "+ Nova categoria" dentro da lista do select de categoria (último item, cor da marca), abrindo o mesmo diálogo; o select ocupa a largura toda. Só para o admin; o estado vazio não muda.
- Cartões do Método de valoração (cadastro e detalhe) sem o espaço vazio acima do título (UI-04 Revisão 4).
- Seção "Estoque & Valoração" (Revisão 4): valoração no topo como antes; Estoque inicial, Unidade (estreita) e Custo inicial com a forma do custo ao lado, tudo numa linha a partir de 1024 px; mínimo e máximo embaixo, como antes. A dica do custo some enquanto o Estoque inicial mostra erro, para não repetir a mesma mensagem lado a lado. Sem unidade de medida, Estoque inicial, Custo inicial, a forma do custo, Estoque mínimo e Estoque máximo ficam bloqueados, com a dica "Escolha a unidade de medida para informar o estoque e o custo."
- Níveis de estoque (Revisão 5): o alerta fixo vira o `StockLevelScale`, com os 5 selos e as faixas calculadas do mínimo e do máximo; vale para cadastro, detalhe e troca de unidade base. O selo "Sem estoque" fica vermelho sólido em todas as telas (lista, filtros, detalhe e régua).
- Fardos do cadastro sem numeração: sem o número à esquerda e com o rótulo "Nome do fardo"; os campos ocupam a linha em proporção (3:2:2, prévia 2) em vez de larguras fixas; a ajuda do peso drenado sai da seção (Revisão 6).
### Verificado
- `item-form.test.ts` (23) e `BaseSelect.test.ts` (9).
- No Storybook (cadastro): a lista mostra "Nova categoria" depois de um separador, em `rgb(212, 5, 5)`; Enter nela abre o diálogo "Nova Categoria" com o foco no nome.

## 2026-10-08 — Verificação final do roteiro (V1–V9)
**Módulos afetados:** inventory
### Verificado (stack local no compose, navegador, contas de teste das empresas A, B e C)
- V1: empresa C sem categorias → "Usar categorias sugeridas" cria as 6 (o botão só existe no estado vazio; a idempotência está nos testes da Inventory 01).
- V2: "Milho em conserva", Lata 1,2 kg, 10 latas, R$ 129,00 → 12 kg, R$ 129,00, custo médio R$ 10,75/kg na lista; 12.000 g no livro-razão.
- V3: nome parecido avisa com "Ver insumo"; o idêntico (em minúsculas) bloqueia o salvar.
- V4: "Abaixo do mínimo" mostra Sem estoque, Crítico e Baixo nessa ordem; clicar de novo desfaz.
- V5: exclusão de recém-criado some da lista e fica no log; troca de base g → un com fardo, estoque e custo novos, refletida no detalhe e no histórico.
- V6: estoquista sem "Categorias", sem "+ Nova categoria", com regra somente leitura no detalhe; cadastra escolhendo "Última compra".
- V7: cozinheiro sem R$, sem card de valor, sem "Novo Insumo" e sem ações; detalhe somente leitura; cadastro e troca de base dão "Acesso negado".
- V8: admin da empresa B vê lista vazia e "Insumo não encontrado" (404) pela URL de um insumo da A.
- V9: os sete critérios do `OBJECTIVE.md`, inclusive `UPDATE` e `DELETE` barrados no livro-razão (testado em transação desfeita).

## 2026-10-08 — Inventory 08 Detalhe do insumo
**Módulos afetados:** inventory (frontend)
### Adicionado
- `ItemDetailView` e `BaseUnitChangeView` (rotas `estoque-insumo` e `estoque-insumo-unidade-base`); componentes `ItemSummaryCards`, `ItemActionsButton`, `ItemPackagesList`, `PackageFormDialog`, `ItemHistoryList`, `StockRangeFields`; composables `useItem` (com `useItemCache`), `useItemHistory`, `useUpdateItem`, `useItemLifecycle`, `usePackageActions`, `useBaseUnitChange`; schemas de edição, troca de base e fardo; `history.ts`; nove funções no `service.ts`; stories `Inventory/ItemDetailView` e `Inventory/BaseUnitChangeView`.
- 44 testes novos (os 43 casos e o achado do histórico).
### Alterado
- Visão Geral: nome como link, "Ver detalhes" no menu e coluna de ações para todos; `setItemStatus` devolve o insumo (Revisão 2 da Inventory 05).
- Cadastro: `StockRangeFields`, `readonly`/`currentCategory`/`unitHint` nas seções, "Ver insumo" nos parecidos (Revisão 2 da Inventory 07).
### Corrigido
- Histórico mostrava a quantidade de um fardo antiga na base nova ("Contém 5.000 un"); agora usa a base da época.
### Verificado
- Axe sem violações nas 7 stories, com o menu, a confirmação de exclusão e o diálogo de fardo abertos.
- Ponta a ponta: fluxos V2, V5, V6 e V7 do roteiro (ver a entrada acima).

## 2026-10-08 — Inventory 07 Tela de cadastro de insumo
**Módulos afetados:** inventory (frontend)
### Adicionado
- `AddItemView` em `/estoque/insumos/novo` (rota `estoque-insumo-novo`, admin e estoquista); componentes `ItemDetailsSection`, `CategoryField`, `SimilarItemsNotice`, `ItemStockSection`, `ItemPackagesSection`, `PackageRow`; composables `useItemForm`, `useSimilarItems`, `useCreateItem`; schemas do formulário e do insumo; `createItem` e `findSimilarItems` no `service.ts`; story `Inventory/AddItemView` (vazia, com erros, preenchida, diálogo).
- Botão "Novo Insumo" no cabeçalho e no estado vazio da Visão Geral, e o aviso "{nome} foi cadastrado." na volta.
- 45 testes (45 casos).
### Verificado
- Axe sem violações nos quatro estados da story (no estado com o diálogo, só o diálogo: o resto fica atrás do modal).
- Ponta a ponta com a API local como estoquista: nome idêntico bloqueia o salvar, "Lata" de 1,2 kg mostra "= 1.200 g", 10 latas por R$ 129,00 viram 12 kg a R$ 10,75/kg, diálogo e aviso na lista.
### Decisões
- `useItemForm.ts` como arquivo novo, select do estoque inicial com valores codificados, `showValuation` para a Inventory 08 e rótulo "Remover fardo {número}" (Revisão 1 da spec).

## 2026-10-08 — Inventory 06 Tela de categorias
**Módulos afetados:** inventory (frontend)
### Adicionado
- `CategoriesView`, `CategoriesTable`, `CategoryFilters`, `CategoryActionsMenu`, `CategoryFormDialog`; composables `useCategories`, `useCategoryFilters`, `useSaveCategory`, `useSuggestedCategories`, `useCategoryActions`; seis funções de categoria no `service.ts`; story `Inventory/CategoriesView`.
- Rota filha `estoque-categorias` (`roles: ['admin']`) e o botão "Categorias" na Visão Geral.
- 37 testes (34 casos).
### Verificado
- Axe sem violações (cheia, vazia, diálogo aberto).
- Ponta a ponta com a API local: sugeridas numa empresa nova, nome repetido no campo, exclusão sem insumos (aviso e foco), com insumos (explicação com "Inativar categoria"), estoquista sem botão e com acesso negado, empresa B sem ver nada da A.

## 2026-10-08 — Inventory 05 Tela da Visão Geral do Estoque
**Módulos afetados:** inventory (frontend)
### Adicionado
- `features/inventory/`: schemas, tipos, constantes, utilitários, `service.ts`, cinco composables, cinco componentes, `InventoryView` e a story `Inventory/InventoryView` (admin e cozinheiro).
- 48 testes (44 casos): schemas, utilitários, rota, filtros, ações, componentes e tela.
### Alterado
- `route.ts`: `estoque` vira rota-mãe com `redirect` para `estoque-visao-geral`; a `InventoryView` provisória sai.
### Verificado
- Axe sem violações na story (também com o menu e a confirmação abertos); tabela sem rolagem a 960 px.
- Ponta a ponta com a API local (frontend no compose): admin (cards, filtro pelo card, inativar e reativar), estoquista (valores e ações) e cozinheiro (sem R$ e sem ações).
### Decisões
- Cards por *container query* e ajustes de largura da tabela; aviso com tom de erro na reativação (Revisão 1 da spec).

## 2026-10-08 — Inventory 04 Ciclo de vida do insumo, fardos e histórico
**Módulos afetados:** inventory
### Adicionado
- Rotas de edição, regra de valoração (admin), status, troca de unidade base, exclusão e histórico do insumo; `routers/packages.py` com as quatro rotas de fardo.
- `services/packages.py`, `services/history.py`, `schemas/packages.py`, `schemas/history.py`; `is_newly_created` no `ItemOut`.
- 82 testes (casos 01 a 62): `test_items_update.py`, `test_items_base_unit.py`, `test_items_delete.py`, `test_packages.py`, `test_items_history.py`, `test_items_concurrency.py`; fixtures `created_item`, `committed_company` e `purge_company`.
### Corrigido
- `null` explícito em `sku` e `description` respondia `500` (Inventory 02): restrições só no ramo `str` da união.
### Decisões
- `PackageOut` fica em `schemas/items.py` para evitar import circular (aprovado pelo usuário); demais ajustes na Revisão 1 da spec.
- Prova do caso 63: sem o `FOR UPDATE`, os três testes de concorrência falham; com ele, 5 rodadas estáveis.

## 2026-10-07 — Inventory 03 Lista de insumos e resumo
**Módulos afetados:** inventory
### Adicionado
- `GET /items` (busca, filtros, nível e ordem por gravidade no SQL, paginação) e `GET /items/summary`.
- `ListItemsQuery`, `ItemListOut`, `ItemsSummaryOut`, `STOCK_LEVEL_SEVERITY` e `BELOW_MINIMUM_LEVELS`.
- 37 testes (28 casos): `test_items_list.py` e `test_items_summary.py`; fixtures `add_balance` e `level_scenario`.
### Decisões
- Valor do resumo com ativos e inativos com saldo; contagens só com ativos (D4 da spec, escolha do usuário no planejamento).

## 2026-10-07 — Inventory 02 Insumos, fardos e livro-razão
**Módulos afetados:** inventory, core (`DecimalText`, `main.py`), regras (`api-contract`)
### Adicionado
- Migração `405ad29d39af`: extensão `pg_trgm`, `inventory_items`, `inventory_item_packages`, `stock_movements`, função `stock_movements_guard_delete()` e três triggers do livro-razão.
- `POST /items`, `GET /items/{item_id}` e `GET /items/similar`; `InventoryWriterContext`; `units.py` e `valuation.py`.
- `DecimalText` e `parse_decimal_text` em `core/validators`.
- 101 testes novos (65 casos): `test_decimal.py`, `test_units.py`, `test_valuation.py`, `test_item_models.py`, `test_items_create.py`, `test_items_read.py` e casos 63–65 em `test_categories.py`.
### Alterado
- `schema.py` → `schemas/categories.py` e `router.py` → `routers/categories.py` (`git mv`); `main.py` registra os dois routers.
- Categorias: `item_count` em toda resposta e `409 CATEGORY_IN_USE` na exclusão com insumos (também na corrida, pela FK).
- `api-contract.md`: decimais como string na §3, lista com limite fixo na §4.7, §9 sem pendências.
### Decisões
- Caso 55 com "Muzzarela" em vez de "Mussarela Búfala": os limites calibrados ficam (Revisão 2, aprovada pelo usuário).
- Fardos por nome na resposta (Caixa antes de Lata no caso 28); erros entre campos com o `field` certo; 422 de negócio via `AppError` (Revisão 2).

## 2026-10-07 — Inventory 01 Estrutura do módulo, categorias e log de auditoria
**Módulos afetados:** inventory, core (`main.py`: router e `no-store`), regras (`api-contract`)
### Adicionado
- Módulo `backend/src/modules/inventory/` com as sete rotas de categorias, normalização de nomes e log de auditoria.
- Migração `1a52fb0fd55f`: `inventory_categories`, `inventory_audit_logs`, função `inventory_block_mutation()` e triggers de somente-inserção.
- 60 testes (49 casos da spec): `test_normalization.py`, `test_category_models.py`, `test_categories.py`.
### Alterado
- `api-contract.md` §4: itens 6 (ordenação `sort`) e 7 (lista sem paginação em `/options`); §9 fica só com os decimais.
- `main.py`: `/api/v1/inventory` em `NO_STORE_PREFIXES`.
### Decisões
- `test_models.py` virou `test_category_models.py`: o nome colidia com `tests/modules/auth/test_models.py` no pytest (Revisão 3, aprovada pelo usuário).
- `repository.list_categories` recebe `is_active` em vez do enum `status` do schema (Revisão 3).
