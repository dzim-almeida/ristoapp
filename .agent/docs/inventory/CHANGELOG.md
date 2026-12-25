# Inventory — Histórico de alterações

> Entradas anteriores a 2026-12-12: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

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

