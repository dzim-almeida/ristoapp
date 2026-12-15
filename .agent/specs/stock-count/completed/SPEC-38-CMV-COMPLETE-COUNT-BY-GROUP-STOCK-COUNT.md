# Stock-Count 38 — Contagem completa dividida pelos grupos de insumo

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-14) |
| Camada       | Backend (FastAPI) + migração |
| Dependências | [Stock-Count 35](./SPEC-35-CMV-COMPLETE-COUNT-STOCK-COUNT.md) (a contagem completa pelos grupos CMV), [Inventory 50](../../inventory/completed/SPEC-50-GROUP-CMV-FLAG-INVENTORY.md) |
| Bloqueia     | Série que remove os grupos de contagem ([acordo dos grupos CMV](../../../docs/stock-count/ACORDO-GRUPOS-CMV.md), Revisão 1, R2) |
| Referência   | Decisão 180 e D2 da [Stock-Count 35](./SPEC-35-CMV-COMPLETE-COUNT-STOCK-COUNT.md); pedido do usuário em 2026-12-14 ("a contagem completa deveria dividir os insumos com base nos grupos"), com a opção **mínima** escolhida por ele. Sem frame |

---

## 1. Objetivo

A contagem completa (`scope="all"` e a rotina "Todos os insumos") passa a ser **dividida pelos grupos de insumo do inventory que contam no CMV**: um cartão por grupo na tela da contagem, com o progresso de cada um, em vez do cartão único "Insumos da contagem". Revisa a D2 da Stock-Count 35, que deixou a lista única porque o grupo congelado da execução só podia apontar para um grupo de contagem.

## 2. Escopo

**Dentro do escopo**
- O grupo congelado da execução (`stock_count_execution_groups`) passa a poder vir de um grupo de insumo (`inventory_group_id`), exatamente um dos dois (`group_id` ou `inventory_group_id`).
- A contagem completa congela um grupo por grupo de insumo que tenha insumo contável, em ordem de nome.
- Leitura pública do inventory com o grupo de cada insumo (`get_item_groups`).
- A prévia da completa lista os grupos.

**Fora do escopo**
- Remover os grupos de contagem, e a contagem parcial por grupos de insumo: série seguinte (R2).
- Telas: o frontend já desenha um cartão por grupo congelado (e a lista única só quando não há grupos); **nenhuma mudança de código no frontend**.
- Contagens e rotinas já criadas: ficam como estão (lista única); só as novas se dividem.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/database/model/executions.py` | alterar | `group_id` anulável, `inventory_group_id`, CHECK `one_source` (§6.1) |
| `backend/alembic/versions/da9b1aaa41cd_stock_count_divide_complete_count.py` | criar | Migração (§6.4) |
| `backend/src/modules/inventory/database/repository.py`, `services/count_reads.py`, `public.py` | alterar | `get_item_group_refs`, `get_item_groups`, `ItemGroupRef` (§6.2) |
| `backend/src/modules/stock_count/services/composition.py` | alterar | `FrozenGroup.inventory_group_id`, `_by_item_group` (§6.3) |
| `backend/src/modules/stock_count/services/executions/writing.py`, `ad_hoc.py` | alterar | Grava o grupo de insumo; a prévia usa `group_id or inventory_group_id` |
| `backend/tests/test_architecture.py` | alterar | Contrato público do inventory |
| `backend/tests/modules/stock_count/test_cmv_complete_count_groups_api.py` | criar | Casos 01 a 08 |
| `backend/tests/modules/stock_count/test_cmv_groups_migration.py` | criar | Casos 09 e 10 |
| `backend/tests/modules/stock_count/test_all_items_routines_api.py` | alterar | O caso 02 da Stock-Count 25 esperava `groups == []` |

## 4. Contrato da API

Sem rota ou campo novo. Muda o **valor** de `groups` na execução de uma contagem completa (antes `[]`, agora um item por grupo de insumo, com `id` do grupo congelado) e em `POST /executions/preview` com `scope="all"` (`groups` com `id` do grupo de insumo, `name` e `item_count`).

## 5. Schemas

Sem mudança.

## 6. Especificação técnica

### 6.1. Model
`StockCountExecutionGroup`: `group_id` anulável; `inventory_group_id` (UUID, **sem FK**: o grupo congelado é um retrato e sobrevive ao grupo de insumo, que pode ser excluído quando fica sem insumos); `UNIQUE (execution_id, inventory_group_id)`; `CHECK ((group_id IS NULL) <> (inventory_group_id IS NULL))`.

### 6.2. Inventory (`public.py`)
`get_item_groups(session, ctx, item_ids) -> dict[item_id, ItemGroupRef(id, name)]`: só leitura; insumo de outra empresa ou desconhecido fica de fora.

### 6.3. `composition.py`
`_of_all` devolve os insumos como antes (ordem de categoria e nome) e `groups = _by_item_group(...)`: um `FrozenGroup(group_id=None, inventory_group_id=…)` por grupo com insumos, ordenado por nome (sem acento de caixa) e id; cada grupo guarda os seus insumos na ordem da contagem. Um insumo está em um só grupo, então nada se repete. Grupo marcado sem insumo contável não vira cartão.

### 6.4. Migração (`stock_count: divide complete count`)
- `upgrade()`: coluna nova, `group_id` anulável, índice, unique e o CHECK. Todas as linhas de hoje vêm de um grupo de contagem.
- `downgrade()`: apaga os grupos congelados sem grupo de contagem (os vínculos saem em cascata); os insumos e as contagens ficam, e a contagem volta à lista única. Depois restaura `NOT NULL` e remove a coluna.
- Head anterior: `457aa0bc89c4`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Opção mínima: a execução aponta também para o grupo de insumo, sem tocar nas rotinas nem na contagem "por grupos" | Escolhida pelo usuário em 2026-12-14; a remoção dos grupos de contagem é a série seguinte |
| D2 | Sem FK para `inventory_groups` | O grupo de insumo é excluído quando fica sem insumos; a FK travaria isso (ou apagaria o histórico) |
| D3 | A ordem dos itens (`position`) segue categoria e nome, e os grupos vão por nome | Não muda a ordem de hoje nem a numeração dos itens; o cartão só agrupa |
| D4 | Contagem parcial (itens, categorias, grupos de contagem) não muda | Só a completa é "pelos grupos que contam no CMV" |

## 8. Ajustes em outras specs

- [Stock-Count 35](./SPEC-35-CMV-COMPLETE-COUNT-STOCK-COUNT.md): a D2 deixa de valer (revisão).
- [Stock-Count 25](./SPEC-25-ALL-ITEMS-ROUTINE-STOCK-COUNT.md): a rotina "Todos os insumos" também se divide (revisão).

## 9. Critérios de aceite

- [x] Contagem completa avulsa e da rotina com um cartão por grupo de insumo que conta no CMV (casos 01 a 05).
- [x] Itens do cartão e prévia (casos 02 e 03); parcial intacta (caso 06); isolamento (caso 07); CHECK (caso 08).
- [x] Migração sobe e desce (casos 09 e 10) e `alembic check` limpo.
- [x] Suíte do backend verde.

## 10. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `test_cmv_complete_count_groups_api.py` | Completa com Secos (2), Bebidas (1) e Limpeza desmarcado | Cartões Bebidas (1) e Secos (2), por nome; grupo de insumo gravado, sem grupo de contagem |
| 02 | idem | Itens de um cartão (`group_id` na lista) | Os do grupo |
| 03 | idem | Prévia `scope="all"` | `groups` com nome e total; `item_count` 3 |
| 04 | idem | Ocorrência de rotina `all_items` | Mesmos cartões |
| 05 | idem | Grupo de sistema Produção; grupo marcado só com inativo sem saldo | Produção é cartão; o vazio não |
| 06 | idem | Contagem parcial por insumos | `groups == []` |
| 07 | idem | Empresa B com grupo próprio | Cartões separados por empresa |
| 08 | idem | Linha com os dois ou nenhum dos dois grupos | `IntegrityError` `one_source` |
| 09 | `test_cmv_groups_migration.py` | `upgrade` com grupo de contagem congelado | Linha mantida; grupo de insumo aceito; os dois ou nenhum recusado |
| 10 | idem | `downgrade` com grupo de insumo congelado | Só o grupo de contagem fica; itens e vínculos dele intactos |
