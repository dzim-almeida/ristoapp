# Inventory 66 — Cor fixa do grupo de insumo (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-27) |
| Camada       | Backend (FastAPI), com migração |
| Dependências | [Inventory 46](./SPEC-46-ITEM-GROUPS-INVENTORY.md) |
| Bloqueia     | "Estoque contado" do Painel (lote 2) |
| Referência   | [Paleta do Painel](../../../docs/dashboard/figma/LINKS.md#paleta) ("Grupos"); [especificação](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §4.1 e §4.7 |

> **Revisão 1 (2026-12-27) — implementação:** migração `e6a3c91d7f52`. `alembic downgrade -1` pela linha de comando **não verificado** (exige confirmação do usuário); a descida é coberta pelo teste automático em banco próprio (caso 13).

> **Revisão (2026-12-31), união com a `develop`:** `get_group_refs` (Inventory 65) também devolve `color_position`. O grupo de sistema citado aqui como "Produção" se chama "Preparos" ([Inventory 70](./SPEC-70-PREPARO-NAMING-INVENTORY.md)).

> **Revisão (2026-12-31), Inventory 72:** `ItemGroupRef` ganhou `counts_in_cmv` e `is_system`.

---

## 1. Objetivo

A cor de um grupo no Painel é dele: não muda com a posição no gráfico, com o período, com o nome nem quando outro grupo é apagado. O backend guarda a **posição** na paleta (1, 2, 3...), nunca o hex.

## 2. Escopo

**Dentro do escopo:** coluna, preenchimento dos grupos atuais, atribuição na criação e leitura em `ItemGroupRef`.
**Fora do escopo:** escolher ou trocar a cor; mostrar a cor nas telas de Grupos (`GroupOut` não muda); tokens de cor (frontend do Painel).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/database/model.py` | alterar | `InventoryGroup.color_position`, unicidade e `CHECK` |
| `backend/alembic/versions/<rev>_inventory_add_group_color_position.py` | criar | Migração (§6.3) |
| `backend/src/modules/inventory/database/repository.py` | alterar | `group_color_positions`; `get_item_group_refs` devolve também a posição |
| `backend/src/modules/inventory/services/groups.py` | alterar | `first_free_color_position` e `create_group` |
| `backend/src/modules/inventory/services/count_reads.py` | alterar | `ItemGroupRef.color_position` e `get_item_groups` |
| `backend/tests/modules/inventory/conftest.py` | alterar | `insert_group` grava a menor posição livre (nula no grupo de sistema) |
| `backend/tests/modules/inventory/test_item_group_models.py` | alterar | `_group` recebe a posição (abaixo) |
| `.agent/rules/backend-architecture.md` | alterar | §4: `ItemGroupRef` com a posição da cor |
| `backend/tests/modules/inventory/test_item_group_colors.py` | criar | §10, casos 1 a 10 |
| `backend/tests/modules/inventory/test_item_group_colors_migration.py` | criar | §10, casos 11 a 13 |

- `public.py` e `tests/test_architecture.py` não mudam: `ItemGroupRef` já é exportado.
- Só `create_group` e `insert_system_group` criam grupo em `src/`. A importação de insumos não cria.
- **Testes que quebram:** em `test_item_group_models.py`, os casos 01, 02 e 04 criam grupo comum sem posição e passam a informá-la. O segundo grupo do caso 01 usa a posição 2, para a recusa continuar sendo a do nome. Os do caso 03 são de sistema e ficam sem posição. Os testes de migração inserem em revisões anteriores e não mudam.

## 4. Contrato da API

Nenhuma rota e nenhum campo de resposta mudam.

## 5. Schemas

```python
# InventoryGroup: place of the color in the palette of the screens, never the color. Null: the system
# group, which has a color of its own (Inventory 66)
color_position: Mapped[int | None] = mapped_column(Integer)
```

- `UniqueConstraint("company_id", "color_position", name="uq_inventory_groups_company_color_position")`.
- `CHECK` com o nome `color_position_valid`: `(is_system AND color_position IS NULL) OR (NOT is_system AND color_position IS NOT NULL AND color_position >= 1)`.

```python
@dataclass(frozen=True, slots=True)
class ItemGroupRef:
    id: uuid.UUID
    name: str
    color_position: int | None  # None only for the system group (Produção); without a default on purpose
```

## 6. Especificação técnica

### 6.1. Criação

`first_free_color_position(used: Collection[int]) -> int`: função pura, o menor inteiro a partir de 1 fora de `used`.

Em `create_group`, depois de `lock_company_groups` e das recusas de nome e limite, lê as posições da empresa e grava a menor livre. A trava já serializa as criações, então duas não recebem a mesma cor. Um grupo apagado ao mesmo tempo só faz a criação escolher uma posição maior. A unicidade é a última defesa.

`insert_system_group` não muda: Produção fica nula. Renomear e marcar "conta no CMV" não mexem na posição. A auditoria continua registrando só o nome.

### 6.2. Mais de 10 grupos

O limite é de 10 grupos por empresa, e Produção conta nele, mas pode ser o 11º. **Empresas antigas podem ter mais:** a migração `097ca7dd5579` criou um grupo por categoria com insumo comprado, sem aplicar o limite (até 200 categorias).

O backend guarda a posição sem teto (11, 12...). Regra para o frontend: a paleta recomeça, `((posição − 1) % 10) + 1`. A cor se repete, e o nome ao lado distingue. Com até 10 posições não há repetição.

### 6.3. Migração

Mensagem: `inventory: add group color position`. Em ordem:

1. `add_column` nula.
2. Grupos comuns, por empresa, na ordem de criação:

```sql
UPDATE inventory_groups g SET color_position = r.position
FROM (SELECT id, row_number() OVER (PARTITION BY company_id ORDER BY created_at, normalized_name, id) AS position
      FROM inventory_groups WHERE NOT is_system) r
WHERE g.id = r.id
```

3. `CHECK` e unicidade.

Os grupos criados pela `097ca7dd5579` têm todos o **mesmo** `created_at` (uma transação só). Entre eles vale o nome, que foi a ordem de inserção.

- O `downgrade` remove as constraints e a coluna. Um `upgrade` seguinte pode dar outra posição se algum grupo foi apagado no meio. `alembic downgrade -1` só com confirmação do usuário, e só em banco local ou de testes.
- `down_revision` = a ponta no momento: a da Sales 23, se ela já entrou.
- Entre a migração e a troca do código no deploy, a versão antiga não consegue criar grupo (`500` pelo `CHECK`). São segundos, numa ação rara do admin.

### 6.4. Grupo apagado que aparece numa contagem antiga

A contagem completa guarda o id e o nome do grupo (`stock_count_execution_groups`, sem chave estrangeira). Só se apaga grupo sem insumo, e a posição dele fica livre para o próximo.

O grupo apagado **não tem mais cor**: as leituras do `inventory` não o devolvem. O Painel mostra o nome guardado em cinza neutro (`#94A3B8`). **Ausente não é o mesmo que nulo:** nulo é Produção, com a cor dela.

### 6.5. Merge do PR 55

O PR 55 (Inventory 65) acrescenta `get_group_refs`, que monta `ItemGroupRef(id=..., name=...)`. No merge:

- `repository.get_group_refs` passa a selecionar `color_position`, e a função do `count_reads.py`, a informá-la. Sem isso, falha com `TypeError` (o campo não tem valor padrão de propósito).
- `test_count_reads.py` compara `ItemGroupRef` por igualdade e precisa da posição.
- `uv run alembic heads` precisa mostrar **uma só** ponta (Sales 23 §6.2). Se mostrar duas, pare e combine com o usuário.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Posição, não hex | A paleta é da tela: trocar um tom não pode exigir migração |
| D2 | Menor posição livre, e não a próxima | Os tons fortes vêm primeiro; quem apaga e recria grupos não chega às cores claras à toa |
| D3 | Produção nula, com `CHECK` | Ela não gasta posição da paleta, e nenhum outro grupo pode ficar sem cor |
| D4 | Sem teto no banco | Empresa antiga pode passar de 10; recusar quebraria a migração |
| D5 | Grupo apagado em cinza | Guardar a cor na contagem pediria outra migração, e a cor pode já ser de outro grupo na mesma tela |

## 8. Ajustes em outras specs

Nota de revisão na [Inventory 46](./SPEC-46-ITEM-GROUPS-INVENTORY.md): o grupo nasce com a posição da cor.

## 9. Critérios de aceite

- [x] Apagar, renomear ou criar grupos não muda a posição dos outros.
- [x] Os grupos atuais recebem 1, 2, 3... na ordem de criação, e Produção fica nula.
- [x] `alembic upgrade head` e `alembic check` limpos; `alembic heads` com uma ponta.
- [x] `TEST_DB=local uv run pytest` verde (3996 testes, no fim do lote).

## 10. Casos de teste

`test_item_group_colors.py`:

| # | Caso | Esperado |
|---|------|----------|
| 1 | `first_free_color_position` com vazio; {1, 2, 3}; {1, 3}; {2} | 1; 4; 2; 1 |
| 2 | Criar três grupos pela API | 1, 2 e 3 |
| 3 | Apagar o 2º e criar outro | O novo recebe 2; os demais iguais |
| 4 | Renomear e mudar "conta no CMV" | Posição igual |
| 5 | Produção criada antes e depois dos comuns | Nula; não gasta posição |
| 6 | Empresas A e B | Cada uma começa em 1 |
| 7 | Duas criações ao mesmo tempo (commits reais) | Posições diferentes |
| 8 | `get_item_groups` com insumo comum, produzido e de outra empresa | Posição; nulo; ausente |
| 9 | `CHECK`: comum sem posição, comum com 0, sistema com posição | `IntegrityError` em `ck_inventory_groups_color_position_valid` |
| 10 | Mesma posição duas vezes na empresa; em duas empresas | Recusa pela unicidade; aceita |

`test_item_group_colors_migration.py` (banco próprio, como `test_item_groups_cmv_migration.py`):

| # | Caso | Esperado |
|---|------|----------|
| 11 | Empresa com 12 grupos comuns e Produção, alguns com o mesmo `created_at` | 1 a 12, por criação e depois por nome; Produção nula |
| 12 | Duas empresas | Numeração separada |
| 13 | `downgrade` | Coluna e constraints saem; grupos e insumos iguais |
