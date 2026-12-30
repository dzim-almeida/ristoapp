# Inventory 70 — "Preparo" no backend: grupo de sistema e mensagens (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30) |
| Camada       | Backend (FastAPI), **com migração de dados** |
| Dependências | `feat/recipes-import-remodel` e `feat/dashboard` na `develop`; Inventory 46 e 47, Tech-spec 20 |
| Bloqueia     | [Tech-spec 35](../../tech-spec/completed/SPEC-35-FRONT-NAMING-TECH-SPEC.md): as duas saem no mesmo PR |
| Referência   | [ADR-005](../../../docs/inventory/adr/ADR-005-NOMENCLATURA-PREPARO.md) |

> **Revisão 1 (2026-12-30), implementação:** (1) Feita sem esperar as outras branches (roteiro §1, revisão 1). Migração `d953578246e2`, sobre `6b805a432c9b`. (2) Os casos 1 a 7 rodam as instruções da migração (`UPGRADE_STEPS` e `DOWNGRADE_STEPS`) sobre linhas semeadas na transação do teste, desfeita no fim, no lugar de um banco próprio: a revisão só altera dados, e assim nenhum `alembic downgrade` é executado. O comando `alembic downgrade` em si **não foi verificado**. (3) Fora da lista: `tests/modules/production/test_orders_create.py` (caso 11).

---

## 1. Objetivo

Trocar "Produção" por "Preparos" no grupo de sistema de **todas** as empresas e alinhar as mensagens do backend, de uma vez.

## 2. Escopo

**Dentro do escopo:** nome gravado do grupo, nomes reservados e as mensagens da §6.3 (estoque, fichas e produção).

**Fora do escopo:** mensagens e textos da importação de fichas ([Tech-spec 34](../../tech-spec/completed/SPEC-34-IMPORT-WORKBOOK-NAMING-TECH-SPEC.md)); telas (Tech-spec 35); identificadores e códigos de erro; categoria "Semi-preparados"; nomes copiados em contagens e o motivo "Produção: {ficha}" dos lançamentos.

## 3. Arquivos afetados

Caminhos em `backend/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `alembic/versions/<rev>_inventory_rename_system_group.py` | criar | §6.1 |
| `src/modules/inventory/constants.py` | alterar | `PRODUCTION_GROUP_NAME = "Preparos"`; `RESERVED_GROUP_NAMES` |
| `src/modules/inventory/services/groups.py` | alterar | `_is_reserved`; docstrings |
| `src/modules/inventory/errors.py` | alterar | §6.3 |
| `src/modules/inventory/services/semi_prepared.py`, `services/count_reads.py`, `database/model.py` | alterar | Só docstrings e comentários que citam o nome |
| `src/modules/recipes/errors.py`, `src/modules/production/errors.py` | alterar | §6.3 |
| `src/modules/recipes/database/model.py` | alterar | Comentário do enum |
| `tests/modules/inventory/test_system_group_rename_migration.py` | criar | §10, casos 1 a 7 |
| `tests/modules/inventory/test_item_groups.py` | alterar | `RESERVED` (linha 20), nome do grupo e casos 8 e 9 |

**Testes existentes que mudam de texto esperado:** `test_inventory_public.py`, `test_items_group_fields.py`, `test_item_groups_cmv.py`, `test_item_group_models.py`, `test_count_validation_reads.py` (`inventory`); `test_cmv_complete_count_groups_api.py` (`stock_count`); `test_recipe_category_groups*.py` e `test_recipe_tree.py` (`recipes`); o de `RECIPE_NOT_SUB_RECIPE` (`production`). Trocar só onde o nome vem do código. **Não mudam** os testes de migração antigos (`test_item_groups_migration.py`, `test_item_group_required_migration.py`, `test_item_groups_cmv_migration.py`, `test_recipe_category_groups_migration.py`): provam revisões que gravam "Produção".

## 4. Contrato da API

Rotas, campos e códigos iguais. Muda o `name` do grupo com `is_system` e o texto de mensagens.

## 6. Especificação técnica

### 6.1. Migração

`down_revision`: a head no dia (`uv run alembic heads`). Só dados, com literais, idempotente.

**Subida**, por empresa:

1. Grupo comum (`NOT is_system`) com `normalized_name = 'preparos'`: vira "{nome} (comprados)" / `preparos (comprados)`. Se esse nome já existe, "{nome} (comprados 2)", "(comprados 3)"... até achar um livre. Vale também para empresa sem grupo de sistema: o nome passa a ser reservado, e o grupo de sistema dela ainda vai nascer.
2. Grupo com `is_system`: `name = 'Preparos'`, `normalized_name = 'preparos'`.
3. `updated_at = now()` nos dois.

A ordem importa: a constraint `(company_id, normalized_name)` recusaria o inverso.

**Descida:** o grupo de sistema volta a "Produção" / `producao`. O grupo comum renomeado fica como está.

**Consulta para rodar antes, em produção, pelo usuário** (só leitura):

```sql
SELECT company_id, name FROM inventory_groups WHERE NOT is_system AND normalized_name LIKE 'preparos%';
```

Lista as empresas que verão um grupo próprio mudar de nome, para avisá-las.

### 6.2. Nomes reservados

```python
PRODUCTION_GROUP_NAME = "Preparos"  # system group of the produced items (ADR-005)
RESERVED_GROUP_NAMES = (PRODUCTION_GROUP_NAME, "Produção")  # the old name stays reserved
```

`_is_reserved` compara com os dois, normalizados. "Produção" continua reservado para o nome antigo não reaparecer com outro sentido. "Preparo", no singular, é livre.

`production_group` acha o grupo por `is_system`: o código antigo, rodando por alguns segundos depois da migração, continua certo.

### 6.3. Mensagens

| Onde | Hoje | Passa a |
|------|------|---------|
| `inventory/errors.py`, `group_name_already_exists(reserved=True)` | O nome Produção é reservado para o grupo dos insumos produzidos. | Os nomes Preparos e Produção são reservados pelo sistema. Escolha outro. |
| `inventory/errors.py`, `group_system_locked` | O grupo Produção é mantido… | O grupo Preparos é mantido… (pela constante) |
| `inventory/errors.py`, `SEMI_PREPARED_MANAGED_BY_RECIPE` | Este insumo é de uma produção. Altere-o pela ficha técnica. | Este insumo vem de um preparo. Altere-o pela ficha técnica. |
| `recipes/errors.py`, `_GROUP_LABEL` | Produção | Preparos |
| `recipes/errors.py`, `max_depth_exceeded` | …limite de 5 níveis de produções. | …limite de 5 níveis de preparos. |
| `recipes/errors.py`, `theoretical_cost_required` | Os ingredientes ainda não têm custo… | Os insumos ainda não têm custo… |
| `production/errors.py`, `recipe_not_sub_recipe` | Só processos abrem ordem de produção. | Só preparos abrem ordem de produção. |

"Insumos produzidos", "Produzido com lote…", "Lançamentos de ordens de produção…" e "Entrada de produção" ficam (ADR-005 §2.2).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Uma spec do `inventory` muda as mensagens de `recipes` e `production` | Precedente: Inventory 45. Separar permitiria textos diferentes em produção |
| D2 | "(comprados)" no grupo comum | A mesma regra da Inventory 46 D2 |
| D3 | A constante mantém o nome `PRODUCTION_GROUP_NAME` | Identificador não muda (ADR-005 §3) |
| D4 | Sem linha de auditoria na migração | A auditoria pede uma pessoa, e aqui não há |

## 8. Ajustes em outras specs

Notas de revisão nas [Inventory 46](./SPEC-46-ITEM-GROUPS-INVENTORY.md) e 47 e na [Tech-spec 20](../../tech-spec/completed/SPEC-20-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md), e nas decisões 10 e 14 do [acordo dos grupos](../../../docs/inventory/ACORDO-GRUPOS.md).

## 9. Critérios de aceite

- [x] Depois da subida, nenhum grupo de sistema se chama "Produção", e toda empresa tem no máximo um grupo `preparos`.
- [x] Empresa nova, criada depois, recebe "Preparos" no primeiro preparo.
- [x] Rodar a subida duas vezes (desce e sobe) não gera nome repetido nem erro.
- [x] Os vínculos de categoria, os insumos e "Conta no CMV" do grupo não mudam.
- [x] `alembic check` limpo; suíte completa do backend verde.

## 10. Casos de teste

**Migração** (Postgres local, banco próprio, como `test_recipe_category_groups_migration.py`)

1. Empresa com grupo de sistema "Produção": vira "Preparos"; id, insumos e vínculos iguais.
2. Empresa com grupo de sistema e um grupo comum "PREPAROS": o comum vira "PREPAROS (comprados)".
3. Também já existe "Preparos (comprados)": o comum vira "Preparos (comprados 2)".
4. Empresa sem grupo de sistema e com grupo comum "Preparos": renomeado; o primeiro preparo cria o de sistema sem conflito.
5. Empresa com "Produção (comprados)", criado pela Inventory 46: não muda.
6. Duas empresas: cada uma tratada em separado.
7. Descida: "Produção" volta ao grupo de sistema.

**Regras e mensagens**

8. Criar e renomear grupo para "preparos", "Produção" e "PRODUCAO": `409` com o texto novo. "Preparo": aceito.
9. Renomear ou excluir o grupo de sistema: a mensagem diz "Preparos".
10. Ficha de preparo com categoria fora do grupo: a mensagem diz "grupo Preparos".
11. Abrir ordem com prato: "Só preparos abrem ordem de produção."
