# Acordo — Troca de unidade e ajuste do custo médio

_Última atualização: 2026-12-22 · Status: ajuste de custo aprovado para implementar (decisões 3 a 10; ordens 1 a 3 da §4); troca de unidade em espera (decisões 11 a 16 a confirmar)_

Decisão de arquitetura: [ADR-004](./adr/ADR-004-TROCA-DE-UNIDADE-E-CUSTO-MANUAL.md).

## 1. Contexto

### 1.1. Pedido do usuário (2026-12-22)

1. Trocar a unidade de medida, indicando quanto o estoque tem na nova unidade.
2. Mudar o custo médio do produto de forma manual.
3. Todas as alterações direto na `develop` (vale para esta série, no lugar da branch própria do `AGENT.md` §7).

### 1.2. Fatos do sistema

| Fato | Fonte |
|------|-------|
| A troca de unidade-base existe, mas recusa insumo com movimentação | `backend/src/modules/inventory/services/items.py` (`change_base_unit`) |
| kg ↔ g e L ↔ ml já são livres, na edição do insumo | acordo do `inventory`, decisão 9 |
| O livro-razão recusa `UPDATE` e exige quantidade diferente de zero | `inventory/database/model.py` (`StockMovement`) |
| O CMV do ciclo soma toda linha que não é compra nem saldo inicial: um tipo novo cairia em "outros" | `stock_count/services/cmv.py` (`_ENTRIES`, `_parts_of`) |
| Linha gravada depois do marcador de uma contagem aberta força recontagem do insumo comprado | `stock_count/services/write_off.py` (`_recount_reason`) |
| Fichas, OPs, contagens e compras gravam quantidade na unidade-base | `recipe_items.gross_base`, `production_order_items.required_base`, `stock_count` e `purchase_items.quantity_base` |
| Já existe registro de função de outro módulo no `main.py`, sem import inverso | `inventory/services/conservation_modes.py` (`register_usage_check`) |

## 2. Decisões

### Fechadas pelo usuário

1. **Fichas técnicas são convertidas sozinhas**, pela proporção do estoque, com prévia do antes e do depois.
2. **Documentos em andamento também são convertidos** (OP pendente, contagem aberta, compra não recebida).
3. **O ajuste de custo fica fora do CMV**, em linha própria "Ajuste de custo".
4. **Ajuste de custo: admin e estoquista**, com motivo obrigatório.

### Ajuste de custo (aprovado pelo usuário em 2026-12-22)

5. O usuário informa o **novo custo por unidade de exibição** (R$/kg) e o motivo (3 a 200 caracteres). O valor do estoque passa a ser saldo × custo novo.
6. **Dali em diante** o custo médio segue a conta normal: a próxima compra pondera a partir do custo ajustado. Saídas já lançadas não mudam.
7. **Sem saldo também pode**: serve para dar custo às fichas. Nesse caso a próxima compra define o custo sozinha, como hoje.
8. **Insumo produzido e insumo inativo são recusados.** O custo do produzido vem da produção.
9. **Não tem estorno.** Errou: faz outro ajuste. Os dois ficam no histórico de movimentações.
10. Ajustar o custo **não** força recontagem numa contagem aberta.

### Troca de unidade (em espera, a confirmar)

11. Vale para insumo comprado e ativo, com ou sem movimentação. **Com saldo**, o usuário informa a quantidade na unidade nova (10 kg = 50 un, logo 1 un = 200 g). **Sem saldo**, informa a equivalência (1 un = 200 g).
12. **O valor do estoque não muda**; o custo por unidade é recalculado (R$ 50/kg vira R$ 10/un).
13. **Fardos, mínimo, máximo e preços de fornecedor** são convertidos pela mesma proporção. Hoje os fardos saem e os preços são apagados.
14. Se uma quantidade de ficha arredondar para zero (menos de 0,001 da unidade nova), a troca é recusada e lista as fichas.
15. **Lançamento anterior à troca não pode mais ser estornado** (ADR-004 §4).
16. A tabela `inventory_unit_changes` guarda cada troca (de, para, proporção e posição no livro). Dela saem a unidade da época no histórico e a conversão dos consumos antigos na Sugestão de Compras.

## 3. Endpoints

| Método | Rota | Papel | Spec |
|--------|------|-------|------|
| `POST` | `/api/v1/inventory/items/{item_id}/cost-adjustment` | admin, estoquista | Inventory 60 |
| `POST` | `/api/v1/inventory/items/{item_id}/base-unit-change/preview` | admin, estoquista | Inventory 62 |
| `POST` | `/api/v1/inventory/items/{item_id}/base-unit-change` (corpo novo) | admin, estoquista | Inventory 62 |

## 4. Mapeamento das specs

| Ordem | Spec | Camada | Conteúdo | Depende de |
|-------|------|--------|----------|------------|
| 1 | [Inventory 60](../../specs/inventory/completed/SPEC-60-COST-ADJUSTMENT-INVENTORY.md) | Backend | Lançamento e rota do ajuste de custo | — |
| 2 | Stock-Count 42 | Backend | Parcela "Ajuste de custo" no CMV do ciclo | 1 |
| 3 | Inventory 61, Transactions 24, Stock-Count 43 | Frontend | Diálogo no detalhe do insumo, tipo novo no histórico, linha no cartão do CMV | 1, 2 |
| 4 | Inventory 62 | Backend | Troca de unidade, prévia, `inventory_unit_changes` e registro dos conversores | 1 |
| 5 | Tech-spec 23, Production 26, Purchasing 20, Stock-Count 44 | Backend | Conversor de cada módulo | 4 |
| 6 | Inventory 63 | Frontend | Tela de troca com a prévia | 4, 5 |

**Publicação:** a `develop` só vai para a `main` com as ordens 1 a 3 completas, ou com a série inteira. Só a ordem 1 publicada poria o ajuste no CMV como "outros", e a tela de movimentações recusaria o tipo desconhecido.

## 5. Pontos pendentes

- Vendas antigas guardam o consumo (`requested`) na unidade da época, sem dizer qual. Fechar na Inventory 62 como mostrá-las depois de uma troca.

- Leituras que hoje usam a unidade atual do cadastro para dados antigos, a tratar na série da troca: insumos de OPs concluídas (`production/services/reading.py`), última compra (`last_purchase_cost` e `get_last_purchases`) e relatório de contagem cuja janela atravessa uma troca (`stock_count/services/report.py`).

## 6. Fora do escopo

- Ajuste de custo em lote ou por importação.
- Troca de unidade de insumo produzido (a unidade vem da ficha).
