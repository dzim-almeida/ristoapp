# Tech-spec 32 — Histórico de alterações da ficha (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30); caso 16 (`downgrade`) não executado |
| Camada       | Backend (FastAPI), **com migração** |
| Dependências | Tech-spec 03, 10 e 23; `feat/recipes-import-remodel` na `develop` (`write_recipe` e `single_dish.py`) |
| Bloqueia     | Tech-spec 33 e 38 |
| Referência   | [Acordo da revisão](../../../docs/tech-spec/ACORDO-REVISAO-FICHAS.md) R13, que revisa a decisão 33 do [acordo](../../../docs/tech-spec/ACORDO.md) |

> **Revisão 1 (2026-12-30), ordem do usuário:** implementada sem `feat/recipes-import-remodel` ([roteiro](../ROTEIRO-REVISAO-FICHAS.md) §1, revisão 1). O registro do cadastro e da importação atual está em `stage_recipe`. **Pendente para a integração:** levar esse `history.record` para `write_recipe`; registrar `single_dish` em `apply_single_dish` (caso 10); refazer o caso 9 com a planilha nova; medir a importação de 200 fichas. Caso 16 (`downgrade`): não executado sem a confirmação do usuário.

> **Revisão 2 (2026-12-30), implementação:** (1) `RecipeAuditLog` usa `eager_defaults=False`: sem ler de volta o `created_at`, os registros de um flush vão num `INSERT` só (sem isso, a troca de unidade com 1000 fichas fazia 1000 comandos). (2) O caso 15 executa `UPDATE` e `DELETE`; o gatilho contra `TRUNCATE` é conferido pelo catálogo do banco, sem executar o comando, que a permissão da sessão proíbe. (3) Fora da lista: `tests/modules/recipes/conftest.py` (`purge_recipes` remove o histórico das empresas com `commit` real).

> **Revisão 3 (2026-12-30), [integração](../../../docs/tech-spec/RELATORIO-INTEGRACAO.md) com a importação:** o registro do cadastro está em `write_recipe`, usado pelo formulário e pela importação; o caso 9 usa a planilha nova; `apply_single_dish` registra `single_dish` nos dois modos (caso 10), com o que mudou. Importar 200 fichas: 2,7 s e 2.509 consultas (80 preparos e 120 pratos) e 6,1 s e 4.429 consultas (só preparos), no banco local. É uma consulta a mais por ficha: o registro vai no `flush` de cada uma, não num `INSERT` único como a §6.2 previa.

---

## 1. Objetivo

Registrar quem mudou o quê numa ficha, principalmente preço e composição, e permitir a leitura.

## 2. Escopo

**Dentro do escopo:** tabela somente-inserção, registro em toda escrita de ficha e rota de leitura.

**Fora do escopo:** histórico de categorias e modos de conservação; mudança de custo por compra (não é alteração da ficha); voltar a uma versão; reconstruir o que mudou antes da publicação.

## 3. Arquivos afetados

Caminhos em `backend/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/recipes/database/model.py` | alterar | `RecipeAuditAction`, `RecipeAuditLog` (§5) |
| `src/modules/recipes/database/repository.py` | alterar | `add_audit_log`, `list_recipe_history` |
| `src/modules/recipes/services/history.py` | criar | Retrato, diferença, registro e leitura (§6) |
| `src/modules/recipes/services/recipes.py` | alterar | Registro em `write_recipe`, `update_recipe` e `set_recipe_status` |
| `src/modules/recipes/services/single_dish.py` | alterar | Registro em `apply_single_dish` |
| `src/modules/recipes/services/item_replacement.py` | alterar | Registro em `apply` |
| `src/modules/recipes/schemas/history.py` | criar | §5 |
| `src/modules/recipes/routers/recipes.py` | alterar | Rota |
| `src/modules/recipes/README.md` | alterar | `services/`, `schemas/`, `database/` |
| `alembic/versions/<rev>_recipes_create_audit_logs.py` | criar | §6.4 |
| `tests/modules/recipes/test_recipes_history.py` | criar | §10 |

## 4. Contrato da API

`GET /api/v1/recipes/recipes/{recipe_id}/history` · admin e estoquista (`RecipeWriterContext`) · query `PaginationParams` · `200` `PaginatedResponse[RecipeHistoryEntryOut]`, da mais nova para a mais antiga, `id` como desempate.

`RECIPE_NOT_FOUND` `404` para ficha inexistente, excluída ou de outra empresa. Cozinheiro: `403`, porque as entradas têm valores em R$.

## 5. Schemas

```python
class RecipeAuditAction(StrEnum):
    CREATE = "create"
    UPDATE = "update"
    DEACTIVATE = "deactivate"
    REACTIVATE = "reactivate"
    SINGLE_DISH = "single_dish"  # Tech-spec 28
    UNIT_CHANGE = "unit_change"  # Tech-spec 23
    DELETE = "delete"  # Tech-spec 33


class RecipeAuditLog(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """Append-only: a trigger refuses UPDATE, DELETE and TRUNCATE. No foreign key to the recipe:
    the record outlives its deletion."""

    __tablename__ = "recipe_audit_logs"
    # Index ix_recipe_audit_logs_recipe (company_id, recipe_id, created_at); CHECK action_valid

    actor_name: Mapped[str]  # String(150), name at the time
    recipe_id: Mapped[uuid.UUID]
    recipe_name: Mapped[str]  # String(120), name at the time
    action: Mapped[str]  # String(20)
    changes: Mapped[dict | None]  # JSONB
    created_at: Mapped[datetime]  # clock_timestamp()


class RecipeHistoryEntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    actor_name: str
    action: RecipeAuditAction
    changes: dict[str, Any] | None
    created_at: datetime
```

## 6. Especificação técnica

### 6.1. Formato de `changes`

Decimais e ids como texto.

| Chave | Valor |
|-------|-------|
| `name`, `category` (nome), `serving_container`, `description`, `portions`, `prep_time_minutes`, `labor_cost`, `additional_costs`, `other_fees`, `losses_cost`, `markup`, `menu_price`, `yield_quantity`, `yield_unit` | `{"from": x, "to": y}` |
| `steps` | `{"from": 3, "to": 4}`, número de passos; presente se algum texto mudou, mesmo com o número igual |
| `shelf_lives` | `{"from": [{"name", "hours"}], "to": [...]}` |
| `items` | `{"added": [linha], "removed": [linha], "changed": [{"name", "from": linha, "to": linha}]}` |

Linha: `{"item_id", "name", "unit", "gross", "net"}`. O nome é o do insumo no momento. Mudar só a ordem das linhas não gera entrada.

### 6.2. Registro

- `snapshot(session, ctx, recipe)` lê o estado antes e depois; `record(session, ctx, recipe, action, before, after)` grava só o que difere, **na mesma transação**, sem `commit`.
- Edição sem diferença não gera entrada, embora a escrita aconteça (Tech-spec 03 D4).
- `create` grava `changes: null`. Vale para o cadastro e para cada ficha da importação, por `write_recipe`; ali é um `session.add` sem `flush` próprio, para a importação de 200 fichas somar um `INSERT` em lote.
- `unit_change`: uma entrada por ficha, com `items.changed` do insumo antigo para o novo.
- Ativar e inativar: `changes: null`.

### 6.3. Leitura

`get_recipe` da empresa e depois a página. Ficha excluída responde `404`: o registro fica no banco para suporte.

### 6.4. Migração

`down_revision`: a head no dia da implementação (`uv run alembic heads`; hoje `f119b0841ec0`, e as outras branches criam mais). Cria tabela, índice, a função `recipes_block_mutation()` e os dois gatilhos (linha para `UPDATE`/`DELETE`; instrução para `TRUNCATE`), como em `1a52fb0fd55f`. Função própria, para o módulo não depender da do estoque. O `downgrade` **recusa** se houver registros (precedente: Inventory 46 D6).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Tabela do `recipes`, não a do `inventory` | A auditoria do estoque é dele; o `recipes` não escreve em tabela de outro módulo |
| D2 | Nome gravado na entrada | O insumo ou a categoria podem mudar de nome ou sumir |
| D3 | Sem cópia de estado inicial das fichas existentes | A primeira entrada delas é a próxima mudança, que já traz o valor anterior |

## 8. Ajustes em outras specs

Nota de revisão nas [Tech-spec 03](./SPEC-03-RECIPE-CRUD-SUB-RECIPE-TECH-SPEC.md) e [23](./SPEC-23-ITEM-REPLACEMENT-TECH-SPEC.md), e na decisão 33 do acordo (já anotada).

## 9. Critérios de aceite

- [x] Toda escrita de ficha que muda algo deixa exatamente uma entrada; a que falha não deixa nenhuma.
- [x] `UPDATE`, `DELETE` e `TRUNCATE` na tabela são recusados pelo banco.
- [x] `alembic upgrade head` do zero e `alembic check` limpos.
- [x] Importar 200 fichas continua dentro do limite medido na Tech-spec 27 (15 s): revisão 3.
- [x] Suíte completa do backend verde.

## 10. Casos de teste

1. Criar: uma entrada `create` com o nome de quem criou.
2. Mudar preço e markup: `from` e `to` com 2 casas.
3. Composição: uma linha a mais, uma a menos e uma alterada, cada uma na sua lista.
4. Trocar só a ordem das linhas: nenhuma entrada.
5. Salvar sem mudar nada: nenhuma entrada.
6. Texto de um passo mudou e o número não: `steps` presente.
7. Validade: nomes e horas antes e depois.
8. Inativar e reativar: duas entradas; repetir o mesmo status, nenhuma.
9. Importação de três fichas: três `create`.
10. Dividir prato por 4: `single_dish` com itens, mão de obra e porções.
11. Troca de unidade do insumo: `unit_change` em cada ficha, inclusive inativa.
12. Edição recusada (`409` de nome): nenhuma entrada.
13. Lista paginada, da mais nova para a mais antiga.
14. Cozinheiro `403`; ficha da empresa B `404`.
15. `UPDATE` e `DELETE` direto no banco: recusados.
16. `downgrade` com registros: recusa; sem registros: desce.
