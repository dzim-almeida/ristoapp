# Inventory — Histórico de alterações

> Entradas anteriores a 2026-12-07: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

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

## 2026-12-10 — Revisão de nomenclatura: "Comprados" e "Produzidos" ([ADR-002](./adr/ADR-002-NOMENCLATURA-DE-INSUMOS-E-FICHAS.md)) e Inventory 44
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

