# Inventory 67 — Compras por insumo e fornecedor e preço de referência (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-27) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Inventory 54](./SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md), [Inventory 55](./SPEC-55-PURCHASING-READS-INVENTORY.md), [Inventory 62](./SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) |
| Bloqueia     | "Preço dos insumos" e "Fornecedores" do Painel (lote 2) |
| Referência   | [Especificação do Painel](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §3.2, §4.4 e §4.5; [visão](../../../docs/dashboard/VISAO-DE-NEGOCIO.md) §3.1 |

> **Revisão (2026-12-31), Inventory 72:** `PurchaseTotal` ganhou `purchases`, o número de entradas nunca estornadas da linha.

---

## 1. Objetivo

Duas leituras do livro: (a) quanto entrou de cada insumo, por fornecedor, em cada intervalo de datas; (b) a última compra de cada par insumo e fornecedor antes de um momento, para comparar preços quando não houve compra no período.

## 2. Escopo

**Dentro do escopo:** as duas funções no `public.py`.
**Fora do escopo:** calcular variação, "pago acima do menor preço", rankings e percentuais, que são do Painel (regras na §6.4); filtrar grupos que contam no CMV (quem chama filtra pelo insumo); nomes de fornecedor (`get_supplier_summaries` já existe).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/services/purchase_reads.py` | alterar | DTOs, `get_purchase_totals` e `get_supplier_last_purchases` |
| `backend/src/modules/inventory/services/count_reads.py` | alterar | `_checked_breaks` vira `checked_breaks`, usada pelos dois arquivos |
| `backend/src/modules/inventory/database/repository.py` | alterar | `purchase_totals` e `supplier_last_purchases`; o `case` do segmento de `cycle_ledger_totals` vira `_segment_of(breaks)`, usado pelas duas consultas |
| `backend/src/modules/inventory/public.py`, `README.md` | alterar | Exporta 4 nomes; índice |
| `backend/tests/test_architecture.py` | alterar | `INVENTORY_PUBLIC_API` com `PurchaseTotal`, `SupplierLastPurchase`, `get_purchase_totals` e `get_supplier_last_purchases` |
| `.agent/rules/backend-architecture.md` | alterar | §4, contrato do `inventory` |
| `backend/tests/modules/inventory/test_purchase_totals_public.py` | criar | §10 |

`get_last_purchases` (Compras) não muda: ela segue a ordem do livro, não a data do fato, e não recebe data.

## 4. Contrato da API

Nenhuma rota.

## 5. Schemas

```python
@dataclass(frozen=True, slots=True)
class PurchaseTotal:
    """The Entradas of an item from one supplier inside one segment between breaks."""

    segment: int  # date of the fact in (breaks[segment - 1], breaks[segment]]; 0 = up to the first break
    item_id: uuid.UUID  # the newest item of the family
    supplier_id: uuid.UUID | None  # None: without a supplier
    received_value: Decimal  # R$, reversals dated in the segment included; may be negative
    priced_value: Decimal  # R$ of the Entradas never reversed
    priced_quantity: Decimal  # their quantity, in the base unit of item_id


@dataclass(frozen=True, slots=True)
class SupplierLastPurchase:
    item_id: uuid.UUID  # the newest item of the family
    supplier_id: uuid.UUID | None
    unit_cost: Decimal  # R$ per base unit of item_id, 8 places
    quantity_base: Decimal
    received_at: datetime  # date of the fact
    entry_number: int  # breaks a tie of dates
```

## 6. Especificação técnica

### 6.1. `get_purchase_totals(session, ctx, *, breaks) -> list[PurchaseTotal]`

Mesma semântica de `get_cycle_ledger_totals`: datas crescentes, com fuso; início exclusivo e fim inclusivo; linha depois da última data fica fora. Um período pode pular um ciclo incompleto no meio, e o Painel precisa também do período anterior: uma chamada com todas as datas atende os dois.

Linhas que contam: `purchase` e o estorno de uma `purchase`, de qualquer origem (manual ou Compras). Saldo inicial, ajuste de custo e troca de unidade não são compra.

| Campo | Entrada nunca estornada | Entrada estornada, em qualquer data | Estorno |
|-------|-------------------------|-------------------------------------|---------|
| `received_value` | soma | soma | subtrai, no segmento da data **do estorno** |
| `priced_value` e `priced_quantity` | somam | fora | fora |

- O estorno não tem `supplier_id` (`CHECK supplier_only_on_purchase`). O fornecedor vem da **linha original**.
- O estorno leva a data da Entrada, ou a de hoje quando uma contagem já mediu o insumo depois dela. Neste caso ele cai em outro ciclo, e `received_value` pode ficar negativo.
- Uma consulta: `stock_movements`, com a original (`reversal_of_id`) e o estorno dela (único por linha, então o `join` não duplica), agrupada por segmento, insumo e fornecedor.

### 6.2. `get_supplier_last_purchases(session, ctx, item_ids, *, until) -> list[SupplierLastPurchase]`

- Para cada insumo pedido, uma linha por fornecedor, mais uma para "sem fornecedor", se houver.
- Entradas nunca estornadas com `effective_at <= until`. `until` é o começo do período, que é exclusivo: a compra feita nesse instante é do período anterior.
- "Última" pela data do fato; no empate, a maior `entry_number`.
- `until` sem fuso → `InventoryContractError`. Sem ids → lista vazia, sem consulta. Id de outra empresa ou desconhecido fica ausente.
- Uma consulta (`DISTINCT ON (item_id, supplier_id)`), além da leitura das trocas de unidade.

### 6.3. Insumo que trocou de unidade

As duas funções leem `get_item_lineage` (uma consulta) e juntam a família no **insumo mais novo**:

- Valores em R$ só somam.
- Quantidade antiga: soma por insumo e converte **uma vez**, com `conversion.quantity_above_zero`, como em `get_last_purchases`. `priced_quantity` zero continua zero.
- Custo antigo: `conversion.unit_cost`.
- Em `get_supplier_last_purchases`, os ids pedidos viram a família inteira, e vale a compra mais recente dela com cada fornecedor.

### 6.4. Regras para o lote 2

O módulo `dashboard` aplica; ficam aqui porque explicam os campos.

1. **Compras recebidas** = soma de `received_value`. É igual à soma de `get_cycle_ledger_totals` do tipo `purchase`, por segmento e insumo (caso 9). O anel de fornecedores usa o mesmo campo, com os mesmos ciclos e os mesmos insumos que o CMV usou.
2. **Atenção:** o campo `entries` do CMV (`stock_count/services/cmv.py`) soma compra **e saldo inicial**. Quando um insumo é cadastrado com saldo no meio de um ciclo, estoque inicial + compras − estoque final só fecha com uma parcela "Saldo inicial".
3. **Preço médio** = soma de `priced_value` ÷ soma de `priced_quantity` do período. Soma os segmentos antes de dividir; nunca faz a média das médias.
4. **Pago acima do menor preço**, por insumo e fornecedor: `max(0, preço médio dele − menor preço médio de outro fornecedor no período) × priced_quantity dele`. Se nenhum outro vendeu no período, vale a menor entre as últimas compras dos outros antes dele, com a data. Sem outro fornecedor: "sem comparação". "Sem fornecedor" não compara nem serve de referência.
5. Exemplo da especificação §10: muçarela a R$ 39,00/kg, contra R$ 36,00/kg da Distribuidora Norte, em 40 kg → R$ 120,00.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Dois valores por linha, recebido e com preço | Um precisa bater com o CMV; o outro não pode ter preço de compra desfeita |
| D2 | Datas em `breaks`, e não uma janela só | Cobre período com ciclo pulado e período anterior numa consulta |
| D3 | Última compra pela data do fato | A pergunta é "quanto custava antes do período". A ordem do livro traria uma nota antiga lançada depois |
| D4 | Compra estornada nunca dá preço, mesmo estornada depois do período | Ela foi desfeita: o preço era um erro ou não valeu |
| D5 | Sem índice novo | `ix_stock_movements_company_effective` e `ix_stock_movements_item_entry` já atendem |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] Compras por fornecedor somam o mesmo que o tipo `purchase` do CMV, com estorno no mesmo ciclo e em ciclo seguinte.
- [x] Número fixo de consultas, sem trava, com 3 e com 40 insumos.
- [x] `tests/test_architecture.py` verde com a lista nova.
- [x] `TEST_DB=local uv run pytest` verde (3996 testes, no fim do lote).

## 10. Casos de teste

`test_purchase_totals_public.py`:

| # | Caso | Esperado |
|---|------|----------|
| 1 | Entradas antes, exatamente na data e depois de cada data de corte | Início exclusivo, fim inclusivo; depois da última, fora |
| 2 | Mesmo insumo de dois fornecedores e sem fornecedor | Três linhas |
| 3 | Entrada estornada com a mesma data | `received_value` 0; `priced_*` 0 |
| 4 | Entrada no segmento 1, estorno datado no 2 | +valor no 1 e −valor no 2, com o fornecedor original; `priced_*` 0 nos dois |
| 5 | Saldo inicial, ajuste de custo, perda e troca de unidade | Fora |
| 6 | Entrada de Compras (`post_purchase_entry`) e manual | As duas contam |
| 7 | 10 kg = 50 un: 4 kg antes da troca, 10 un depois, mesmo fornecedor | Uma linha do insumo novo, com 30 un e os valores somados |
| 8 | Mesmas datas na empresa B | Nada de B aparece para A |
| 9 | Cenário dos casos 1 a 7, contra `get_cycle_ledger_totals` | Soma igual por segmento e insumo, com a família trocada junta nos dois lados |
| 10 | Datas vazias, sem fuso ou fora de ordem | `InventoryContractError` |
| 11 | Última compra: duas do mesmo fornecedor, a mais velha lançada depois | Vale a data do fato |
| 12 | Mesma data nas duas | Vale a maior `entry_number` |
| 13 | Compra na data de `until` e um segundo depois | A primeira entra; a outra, não |
| 14 | Última estornada depois de `until` | Vale a anterior |
| 15 | Última compra na unidade antiga | Custo e quantidade na nova; pedir pelo id antigo devolve o novo |
| 16 | Insumo de outra empresa, nunca comprado; lista vazia | Ausentes; vazia sem consulta |
| 17 | 3 e 40 insumos, nas duas funções | Mesmo número de consultas, nenhuma com `FOR UPDATE` ou `FOR SHARE` |
