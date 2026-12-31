# Tech-spec 24 — Custo, preço e CMV % dos pratos no contrato público (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-27) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | Nenhuma |
| Bloqueia     | [Sales 23](../../sales/completed/SPEC-23-DISH-COST-ON-SALE-SALES.md); bloco "Pratos" do Painel (lote 2) |
| Referência   | [Visão do Painel](../../../docs/dashboard/VISAO-DE-NEGOCIO.md) decisões 15, 19 e 20; [especificação](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §4.3; acordo das fichas, decisões 2, 17, 18 e 21 |

> **Revisão 2 (2026-12-31), [Tech-spec 31](./SPEC-31-INCOMPLETE-COST-LIST-DATA-TECH-SPEC.md):** com insumo sem custo, `cmv_percent` e `health` vêm nulos, como na lista de fichas (R1 da revisão). Custo e preço continuam.

> **Revisão 1 (2026-12-27), [Sales 24](../../sales/completed/SPEC-24-ONE-SALE-ONE-PORTION-SALES.md):** o consumo esperado das vendas foi corrigido e agora também conta uma porção por venda (§2 e §6.3).

---

## 1. Objetivo

Outros módulos passam a ler, pelo `recipes/public.py`, quanto custa um prato, o preço dele no cardápio, o CMV % e o selo, com os **mesmos números da tela da ficha**.

## 2. Escopo

**Dentro do escopo:** uma leitura, por ids (qualquer situação) ou de todos os pratos ativos.
**Fora do escopo:** gravar o custo na venda (Sales 23); a rota e o gráfico do Painel (lote 2); o consumo esperado das vendas de prato com mais de uma porção, corrigido na Sales 24 (§6.3).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/recipes/services/dish_financials.py` | criar | `DishFinancials` e `get_dish_financials` |
| `backend/src/modules/recipes/public.py` | alterar | Exporta os dois e o enum `Health` (de `costing.py`, puro, não é model) |
| `backend/src/modules/recipes/README.md` | alterar | `dish_financials` em `services/` |
| `backend/tests/test_architecture.py` | alterar | `RECIPES_PUBLIC_API` com `DishFinancials`, `Health` e `get_dish_financials` |
| `.agent/rules/backend-architecture.md` | alterar | §4, contrato do `recipes` |
| `backend/tests/modules/recipes/test_recipes_dish_financials.py` | criar | §10 |

Nada muda em `costing.py`, `services/costing.py` nem no repository: `compute_costs`, `load_recipes` e `active_final_dish_ids` já existem.

## 4. Contrato da API

Nenhuma rota.

## 5. Schemas

```python
@dataclass(frozen=True, slots=True)
class DishFinancials:
    """A final dish as its recipe screen shows it now, for one unit sold."""

    recipe_id: uuid.UUID
    code: str  # "REC-001"
    name: str
    is_active: bool
    unit_cost: Decimal  # ingredients of one portion, 2 places
    menu_price: Decimal  # one portion, 2 places, always above zero
    cmv_percent: Decimal  # unit_cost / menu_price x 100, 1 place
    health: Health
    missing_cost: bool  # some ingredient without average cost counted as zero
```

## 6. Especificação técnica

### 6.1. `get_dish_financials`

```python
async def get_dish_financials(
    session: AsyncSession, ctx: TenantContext, recipe_ids: Collection[uuid.UUID] | None = None
) -> dict[uuid.UUID, DishFinancials]:
```

- `None`: todos os pratos finais ativos (`active_final_dish_ids`). Coleção: só os ids pedidos, ativos ou não.
- **Coleção vazia devolve `{}` sem consultar o banco.** Não pode cair no caso "todos".
- Os números vêm prontos de `compute_costs(...)[id].financials` (`FinalDishFinancials`): `unit_cost = cost_per_portion`; `menu_price`, `cmv_percent` e `health` como estão. Nenhuma conta nova.
- Ficam ausentes: id de outra empresa, id desconhecido e id de sub-receita.
- Só leitura, sem trava nem `commit`. O número de consultas não cresce com a quantidade de pratos.
- Devolve R$ para qualquer papel, como `get_theoretical_costs`: esconder do cozinheiro é de quem mostra.

### 6.2. Qual custo é o "custo do prato"

O custo dos **insumos por porção** (`cost_per_portion`), sem mão de obra, gastos nem taxas. É o valor da coluna de custo da lista de fichas e o que o CMV % divide pelo preço (decisão 18).

### 6.3. Prato com mais de uma porção

O rendimento do prato é 1 un (pratos antigos podem guardar outro, que não entra em nenhum custo), mas `portions` pode ser maior que 1: a importação grava o "rendimento" da planilha ali, e pratos antigos podem ter o valor. A tela do prato não mostra mais o campo.

O preço do cardápio é o de **uma porção** (o lucro da ficha é preço menos custo por porção). Quem vende 1 vende uma porção, então o custo de 1 vendido é `cost_per_portion`.

Quando esta spec foi escrita, o `sales` calculava o consumo esperado pela receita **inteira** para cada unidade vendida: num prato de 4 porções, esperava 4 vezes mais insumo. O usuário decidiu em 2026-12-27 que uma venda é uma porção, e a [Sales 24](../../sales/completed/SPEC-24-ONE-SALE-ONE-PORTION-SALES.md) corrigiu a conta.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Custo por porção | Única escolha que repete a ficha e fecha com o preço. O custo da receita inteira daria um CMV % 4 vezes maior num prato de 4 porções |
| D2 | Uma função com `recipe_ids` opcional | A venda pede por ids; o Painel, todos os ativos. O resultado é o mesmo |
| D3 | Sub-receita fica ausente, sem erro | Mesma regra de id desconhecido nas leituras do módulo |
| D4 | Exportar `Health`, sem copiar o enum | Está em `costing.py`, fora dos models |

## 8. Ajustes em outras specs

Nenhum. **Para o lote 2:** todo prato final tem preço maior que zero no banco (`type_fields_consistent` e `menu_price_positive`), então "prato sem preço próprio" (especificação §4.3) não existe na ficha. Só `missing_cost` tira um prato do gráfico.

## 9. Critérios de aceite

- [x] Custo, preço, CMV % e selo iguais aos de `GET /recipes/recipes` para os mesmos pratos (caso 2).
- [x] Número de consultas igual com 1 e com 20 pratos (caso 9).
- [x] `tests/test_architecture.py` verde com a lista nova.
- [x] `TEST_DB=local uv run pytest` verde (3996 testes, no fim do lote).

## 10. Casos de teste

`test_recipes_dish_financials.py`:

| # | Caso | Esperado |
|---|------|----------|
| 1 | Pizza da fixture `reference`, por id | Custo 8,47; preço 42,00; CMV 20,2; `profitable`; sem falta de custo |
| 2 | Três pratos, comparados com `GET /recipes/recipes` do admin | Os mesmos valores, campo a campo |
| 3 | 4 porções, insumos de 30,92, preço 42,00 | Custo 7,73 e CMV 18,4, não 30,92 |
| 4 | Insumo sem custo médio, direto e dentro de sub-receita | `missing_cost` verdadeiro; o custo soma os demais |
| 5 | Sem ids: prato ativo, prato inativo e sub-receita | Só o ativo |
| 6 | Por id: prato inativo | Presente, com `is_active` falso |
| 7 | Id de sub-receita, desconhecido e de outra empresa | Ausentes; sem ids, nenhum prato da outra empresa |
| 8 | Coleção vazia, com pratos ativos cadastrados | `{}` e nenhuma consulta |
| 9 | 1 e 20 pratos | Mesmo número de consultas, nenhuma com trava |
