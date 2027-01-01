# Inventory — Histórico de alterações

> Entradas anteriores a 2026-12-27: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-31 — Inventory 72: grupo no CMV, número de compras e compra anterior (backend)
**Módulos afetados:** inventory (backend). Sem rota, sem migração.
### Adicionado
- `ItemGroupRef.counts_in_cmv` e `is_system`; `PurchaseTotal.purchases`; `get_recent_purchases`, as duas últimas compras de cada insumo. Tudo para o Painel.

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

