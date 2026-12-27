# Sales 23 — Custo do prato gravado na venda (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-27) |
| Camada       | Backend (FastAPI), com migração |
| Dependências | [Tech-spec 24](../../tech-spec/completed/SPEC-24-DISH-FINANCIALS-CONTRACT-TECH-SPEC.md) |
| Bloqueia     | Pratos vendidos no Painel, quando a comparação com vendas for religada |
| Referência   | [Visão do Painel](../../../docs/dashboard/VISAO-DE-NEGOCIO.md) §5 e decisões 19 e 20; [especificação](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §4.3 |

> **Revisão 1 (2026-12-27) — implementação:** migração `5d2b8e60f1a4`. `alembic downgrade -1` pela linha de comando **não verificado** (exige confirmação do usuário); a descida é coberta pelo teste automático em banco próprio (caso 13).
>
> **Revisão 2 (2026-12-27), [Sales 24](./SPEC-24-ONE-SALE-ONE-PORTION-SALES.md):** o consumo esperado, que ficara fora do escopo (§2), também passou a contar uma porção por venda.

---

## 1. Objetivo

Cada produto vendido passa a guardar, na confirmação, quanto custava e a que preço estava no cardápio. Hoje a venda guarda o custo por insumo, não por prato, e o custo da ficha muda com o tempo. **Só vale daqui para frente**, por isso esta spec e a Tech-spec 24 saem antes das outras.

## 2. Escopo

**Dentro do escopo:** três colunas em `sale_posting_products` e o preenchimento em `confirm_posting`.
**Fora do escopo:** ler esses valores pelo `public.py` (entra quando houver quem leia); preencher lançamentos antigos; mostrar o custo em Vendas; o consumo esperado de prato com mais de uma porção, corrigido na [Sales 24](./SPEC-24-ONE-SALE-ONE-PORTION-SALES.md).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/sales/database/model.py` | alterar | Colunas e `CHECK` em `SalePostingProduct` |
| `backend/alembic/versions/<rev>_sales_add_product_costs.py` | criar | Migração (§6.2) |
| `backend/src/modules/sales/services/confirming.py` | alterar | `_product_rows` recebe os custos; `get_stock_items` sobe para antes de `add_products` |
| `backend/tests/modules/sales/test_sales_product_cost.py` | criar | §10, casos 1 a 11 |
| `backend/tests/modules/sales/test_sales_product_cost_migration.py` | criar | §10, casos 12 e 13 |

Conferido: só `_product_rows` cria `SalePostingProduct` em `src/`. As fábricas de `test_sales_models.py` não informam custo e continuam válidas, porque as colunas aceitam nulo.

## 4. Contrato da API

Nenhuma rota e nenhum campo de resposta mudam: `PostingProductOut` fica como está.

## 5. Schemas

Em `SalePostingProduct`:

```python
# Copies of the confirmation moment (Sales 23). All null on "ignore" and on the postings before this column
unit_cost: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))  # R$ of one unit sold
menu_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))  # recipes only
missing_cost: Mapped[bool | None] = mapped_column(Boolean)  # some cost was unknown and counted as zero
```

`CHECK` com o nome `cost_columns_consistent`:

```sql
(unit_cost IS NULL AND menu_price IS NULL AND missing_cost IS NULL)
OR (unit_cost IS NOT NULL AND unit_cost >= 0 AND missing_cost IS NOT NULL
    AND ((target_kind = 'recipe' AND menu_price IS NOT NULL AND menu_price > 0)
         OR (target_kind = 'resale_item' AND menu_price IS NULL)))
```

## 6. Especificação técnica

### 6.1. Confirmação

Depois de `add_posting` e antes de `add_products`, na mesma transação:

1. `infos = await get_stock_items(...)` com os insumos do plano, a mesma leitura que hoje vem depois. Já inclui os itens de revenda.
2. `dishes = await get_dish_financials(session, ctx, {ids das fichas dos produtos})`. Ficha inativa também vem: a venda dela é aceita com aviso.

| Destino do produto | `unit_cost` | `menu_price` | `missing_cost` |
|--------------------|-------------|--------------|----------------|
| Ficha | `dishes[recipe_id].unit_cost` | `dishes[recipe_id].menu_price` | `dishes[recipe_id].missing_cost` |
| Revenda | `infos[item_id].average_cost`, ou 0 sem custo médio | nulo | verdadeiro só sem custo médio |
| Ignorar | nulo | nulo | nulo |

- O item de revenda é sempre em `un` (`build_plan` recusa outra unidade): o custo por unidade-base já é o de uma unidade.
- `consumption_value` e `sale_posting_lines` não mudam. A soma `quantity × unit_cost` **não** precisa bater com eles: o esperado por insumo usa o custo médio do preparo em estoque, e a ficha usa o custo teórico da sub-receita.
- A conferência não mostra nem calcula o custo. O cancelamento não apaga as colunas.

### 6.2. Migração

- Mensagem: `sales: add product costs`. Três `add_column` nulas e o `CHECK`. Nenhum dado preenchido.
- O `downgrade` remove o `CHECK` e as colunas e **perde os custos gravados**, que não podem ser recalculados. `alembic downgrade -1` só com confirmação do usuário, e só em banco local ou de testes.
- `down_revision` = a ponta no momento (hoje `9c1e5a7f3b28`).
- **PR 55:** ele também tem migrações, e a ponta dele é `3ae8ca4c588e`. Depois do merge, `uv run alembic heads` precisa mostrar **uma só** ponta; o git não acusa conflito. Se mostrar duas, pare e combine com o usuário. Recomendação: revisão de merge vazia, como a `3ae8ca4c588e`; nunca editar migração já aplicada fora do banco local.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Custo de uma porção, da Tech-spec 24 | É o custo que fecha com o preço do cardápio |
| D2 | Antigos ficam nulos, sem preenchimento | O custo de hoje não é o do dia da venda. O Painel usa o atual e escreve "estimado" |
| D3 | `missing_cost` nulo = "não gravado"; verdadeiro = "gravado, mas incompleto" | Os dois casos têm avisos diferentes na tela |
| D4 | Revenda sem custo médio grava 0 com `missing_cost` | Mesma regra das fichas (decisão 21 das fichas) |
| D5 | Revenda sem `menu_price` | O sistema não tem preço de cardápio para insumo. O preço do arquivo do caixa já está em `unit_price` |
| D6 | `unit_cost` com 8 casas | É a precisão do custo médio; arredondar antes de multiplicar por centenas de unidades somaria erro |

## 8. Ajustes em outras specs

Nota de revisão na [Sales 06](./SPEC-06-CONFIRM-POSTING-SALES.md): a confirmação grava também o custo e o preço do cardápio de cada produto.

## 9. Critérios de aceite

- [x] Mudar o preço de um insumo, a ficha ou o cardápio depois da confirmação não muda o que a venda guardou.
- [x] Respostas de `POST /postings` e `GET /postings/{id}` iguais às de antes.
- [x] `alembic upgrade head` e `alembic check` limpos; `alembic heads` com uma ponta.
- [ ] `TEST_DB=local uv run pytest` verde. Pendente: roda uma vez, no fim do lote.

## 10. Casos de teste

`test_sales_product_cost.py`:

| # | Caso | Esperado |
|---|------|----------|
| 1 | Confirmar um prato, por arquivo e por registro manual | Custo, preço e `missing_cost` iguais aos de `get_dish_financials` |
| 2 | Prato de 4 porções | Custo de uma porção |
| 3 | Prato com insumo sem custo | Custo parcial; `missing_cost` verdadeiro |
| 4 | Revenda com custo médio de 3,45678912 | O mesmo valor, 8 casas; `menu_price` nulo |
| 5 | Revenda sem custo médio | 0 e `missing_cost` verdadeiro |
| 6 | Produto "Ignorar" | As três nulas |
| 7 | Compra mais cara e preço novo no cardápio depois da confirmação | Linha igual |
| 8 | Ficha inativa | Custo gravado |
| 9 | Resposta da confirmação e do detalhe | Mesmas chaves de `products` de hoje |
| 10 | `CHECK`: custo sem `missing_cost`; ficha sem preço; revenda com preço; "Ignorar" com custo | `IntegrityError` em `ck_sale_posting_products_cost_columns_consistent` |
| 11 | Empresas A e B com prato de mesmo nome e custos diferentes, cada uma com sua venda | Cada linha com o custo da própria empresa |

`test_sales_product_cost_migration.py` (banco próprio, como `test_item_groups_cmv_migration.py`):

| # | Caso | Esperado |
|---|------|----------|
| 12 | `upgrade` com lançamentos de ficha, revenda e "Ignorar" | Colunas nulas; o resto igual |
| 13 | `downgrade` | Colunas e `CHECK` saem; lançamentos ficam |
