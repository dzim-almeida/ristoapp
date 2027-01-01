# Dashboard 05 — Preço dos insumos e fornecedores (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Dashboard 01](./SPEC-01-FOUNDATION-PERIODS-DASHBOARD.md), [Inventory 67](../../inventory/completed/SPEC-67-PURCHASE-TOTALS-REFERENCE-PRICE-INVENTORY.md) e [72](../../inventory/completed/SPEC-72-DASHBOARD-READS-INVENTORY.md) |
| Bloqueia     | [Dashboard 06](./SPEC-06-FULL-EXAMPLE-DASHBOARD.md) |
| Referência   | [Especificação](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §4.4, §4.5 e §4.7; Inventory 67 §6.4 (regras); Figma telas 1, 3, 4, 7, 8, 9, 11-1 e 14 |

> **Revisão 1 (2026-12-31, implementação):** a regra do escopo saiu de `services/cmv.py` para `services/scope.py`, usada pelas duas rotas. `last_purchase` vale também para o ciclo em aberto sem nenhum ciclo completo antes, mesmo com duas contagens completas. Insumo que antes veio de graça fica fora dos preços: não há percentual sobre zero. Os casos 11 e 12 têm a parte dos períodos em `test_prices.py`, pura; o 21 compara 1 e 16 insumos.

> **Revisão 2 (2026-12-31, lote 4, itens do [`REVISAO-UX-LOTE-4.md`](../../../docs/dashboard/REVISAO-UX-LOTE-4.md)):** item 2: `suppliers.overpaid_items_total`, do bloco, conta cada insumo uma vez, mesmo que mais de um fornecedor tenha cobrado acima do menor preço. O valor, a contagem por fornecedor e o formato não mudam.

---

## 1. Objetivo

Dizer quais insumos mudaram de preço e quanto isso custou, de quem o restaurante mais comprou e onde pagou mais caro pelo mesmo insumo.

## 2. Escopo

**Dentro do escopo:** `GET /dashboard/purchases` (os dois blocos), `GET /dashboard/prices` e `GET /dashboard/suppliers` ("Ver todos").
**Fora do escopo:** pedidos em aberto; preço cadastrado do fornecedor: só conta o que foi pago.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/dashboard/router.py` | alterar | As três rotas |
| `backend/src/modules/dashboard/schemas/purchases.py` | criar | §5 |
| `backend/src/modules/dashboard/services/prices.py`, `suppliers.py` | criar | Contas puras (§6.2 e §6.3) |
| `backend/src/modules/dashboard/services/purchases.py` | criar | Leitura do escopo e montagem |
| `backend/tests/modules/dashboard/test_prices.py`, `test_suppliers_ranking.py`, `test_dashboard_purchases_api.py` | criar | §10 |

## 4. Contrato da API

Todas recebem os parâmetros de período (Dashboard 01 §4.2).

| Rota | Resposta | Filtros |
|------|----------|---------|
| `GET /dashboard/purchases` | `SuccessResponse[PurchasesOut]` | — |
| `GET /dashboard/prices` | `PaginatedResponse[PriceRowOut]` | `search`; `direction` = `up` ou `down`; `sort` = `-difference` (padrão, pelo tamanho), `-change_percent`, `change_percent`, `name` |
| `GET /dashboard/suppliers` | `PaginatedResponse[SupplierRowOut]` | `search`; `sort` = `-purchases_value` (padrão), `-overpaid_value`, `name` |

"Sem fornecedor" fica sempre no fim da lista de fornecedores, em qualquer ordem, e não aparece com busca.

## 5. Schemas

```python
class ComparisonOut(BaseModel):
    """What "Antes" is, for "Comparado com ..."."""

    kind: Literal["previous_period", "last_cycle", "last_purchase", "previous_purchase"]
    cycles: int  # previous_period of cycles; 0 otherwise
    first_month: str | None
    last_month: str | None
    year: int | None
    before_day: date | None  # last_purchase: "a última compra antes de 03/12"


class PriceRowOut(BaseModel):
    item: RefOut
    unit: Unit  # display unit: "por kg"
    previous_price: Decimal  # R$ per unit, 4 places
    price: Decimal
    change_percent: Decimal  # 1 place, signed
    quantity: Decimal  # bought in the period, in the unit, 3 places
    difference: Decimal  # R$, signed: above zero = "a mais"
    previous_date: date | None  # filled when "Antes" is the last purchase and not the previous period


class PricesOut(BaseModel):
    comparison: ComparisonOut
    rows: list[PriceRowOut]  # up to 5
    total_items: int


class OverpaidItemOut(BaseModel):
    item: RefOut
    unit: Unit
    supplier: RefOut
    price: Decimal
    quantity: Decimal
    purchases: int  # "em 3 compras"
    reference_supplier: RefOut
    reference_price: Decimal
    reference_date: date | None  # filled when the other one sold only before the period
    overpaid_value: Decimal


class SupplierRowOut(BaseModel):
    supplier: RefOut | None  # None: "Sem fornecedor"
    purchases_value: Decimal
    percent: Decimal | None
    overpaid_value: Decimal | None  # None: "Sem comparação"
    overpaid_items: list[OverpaidItemOut]  # up to 5, largest first
    overpaid_items_total: int


class OtherSuppliersOut(BaseModel):
    suppliers: int
    purchases_value: Decimal
    percent: Decimal | None


class SuppliersOut(BaseModel):
    total: Decimal
    rows: list[SupplierRowOut]  # up to 5
    others: OtherSuppliersOut | None
    without_supplier: OtherSuppliersOut | None  # suppliers = 0
    overpaid_value: Decimal | None  # None: nothing to compare
    overpaid_items_total: int
    top_overpaid: OverpaidItemOut | None  # the sentence under the ring


class PurchasesOut(BaseModel):
    prices: PricesOut | None  # both None in an empty period
    suppliers: SuppliersOut | None
```

## 6. Especificação técnica

### 6.1. Que compras entram

`get_purchase_totals(breaks=timeline.breaks)`, uma chamada: os segmentos do período e os do anterior saem dela. O escopo dos insumos é o da Dashboard 02 §6.1, lido por `get_closing_items` (sem o livro). Assim, `suppliers.total` = `summary.purchases_value` de `GET /cmv`.

### 6.2. Preço dos insumos

Para cada insumo do período com `priced_quantity` acima de zero:

- **Agora:** soma de `priced_value` ÷ soma de `priced_quantity`, juntando fornecedores e ciclos.
- **Antes:** a mesma conta no período anterior. Sem compra nele, a última compra até o corte que abre o período (`get_supplier_last_purchases`, a mais nova entre os fornecedores), com `previous_date`. Sem nenhuma, o insumo fica fora: é a primeira compra.
- **Diferença:** (agora − antes) × quantidade do período, com os valores exatos; arredonda só no fim. Diferença zero fica fora.
- **Ordem:** a maior diferença primeiro, para mais ou para menos.

| `stage` | `comparison.kind` |
|---------|-------------------|
| `closed` com ciclos no anterior | `previous_period` |
| `closed` sem ciclos no anterior | `last_purchase`, `before_day` = início do período |
| `open` com algum ciclo completo | `last_cycle` |
| `open` sem ciclo completo e `first_count` | `last_purchase` |
| `no_count` | `previous_purchase`: a última compra contra a anterior (`get_recent_purchases`), na quantidade da última |

Preço por unidade de exibição com 4 casas (`factor_to_base`), como no resto do sistema: um insumo em gramas não vira R$ 0,00.

### 6.3. Fornecedores

- **Comprado:** soma de `received_value`. Percentual sobre o total. Maior primeiro, `id` no desempate; fornecedor com zero fica fora.
- **Bloco:** 5 maiores, `others` com a quantidade e a soma, `without_supplier` no fim.
- **Pago acima do menor preço**, por insumo e fornecedor: `max(0, preço médio dele − menor preço médio de outro) × quantidade dele`. Se nenhum outro vendeu no período, vale o menor entre as últimas compras dos outros antes dele, com a data. "Sem fornecedor" não compara nem serve de referência.
- `overpaid_value` nulo quando nenhum insumo do fornecedor tem com quem comparar; `0.00` quando tem e ele foi o mais barato.
- `top_overpaid`: o maior caso. A tela escreve a frase com ele quando há um insumo só, e com `overpaid_items_total` quando há mais.

### 6.4. Listas

As mesmas linhas, sem o corte de 5, filtradas e paginadas em memória. Nomes por `get_stock_items` e `get_supplier_summaries`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Dois blocos numa rota, duas listas em rotas próprias | Os blocos leem as mesmas compras; as listas só carregam quando abertas |
| D2 | O período anterior dos preços vale mesmo incompleto | Compra tem preço certo mesmo quando o ciclo ao lado não fechou. O que não achar cai na última compra |
| D3 | `overpaid_items` na linha do fornecedor, até 5 | A especificação §4.5 pede ao abrir o fornecedor, e a tela não faz conta |
| D4 | Fornecedor com compra negativa (estorno de outro ciclo) aparece, com o sinal | Escondê-lo quebraria a soma do anel |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] Fornecedores + outros + sem fornecedor = `suppliers.total` = "Compras recebidas" de `GET /cmv`, em todos os casos.
- [x] Casos da §10 verdes (só os arquivos desta spec; a suíte completa roda no fim do lote).
- [x] Mesmo número de consultas com 3 e com 40 insumos.

## 10. Casos de teste

`test_prices.py` e `test_suppliers_ranking.py` (puros):

| # | Caso | Esperado |
|---|------|----------|
| 1 | Os três insumos da especificação | 420,00 · 210,00 · 180,50; 8,1% · 10,1% · 30,6% |
| 2 | Preço que caiu | Diferença e percentual negativos; ordem pelo tamanho |
| 3 | Dois ciclos com quantidades diferentes | Soma ÷ soma, não a média das médias |
| 4 | Sem compra no anterior; sem compra nenhuma antes | `previous_date`; fora |
| 5 | Preço igual | Fora |
| 6 | Muçarela a 39 (40 kg) e a 36 (20 kg) | 120,00 num; `0.00` no outro |
| 7 | O outro só vendeu antes do período | Referência com a data |
| 8 | Um fornecedor só; compra sem fornecedor | Nulo; não serve de referência |
| 9 | 5, 6 e 42 fornecedores | Sem `others`; `others` 1; `others` 37 |
| 10 | Três fornecedores com preços diferentes | Cada um contra o menor dos **outros** |

`test_dashboard_purchases_api.py`:

| # | Caso | Esperado |
|---|------|----------|
| 11 | Mês; 3 ciclos; ano | `previous_period` com o que a frase precisa |
| 12 | Em aberto; primeira contagem; sem contagem | `last_cycle`; `last_purchase` com o dia; `previous_purchase` |
| 13 | Mês sem ciclo | Os dois blocos nulos; listas vazias |
| 14 | Compra de Limpeza | Fora dos dois blocos |
| 15 | Compra estornada | Sem preço; o total desconta |
| 16 | Insumo que trocou de unidade entre os períodos | Os dois preços na unidade nova |
| 17 | Compra num ciclo incompleto do meio | Fora |
| 18 | Listas: filtros, ordens e segunda página | Certos; "Sem fornecedor" no fim |
| 19 | Total igual ao de `GET /cmv`, fechado e em aberto | Iguais |
| 20 | Empresa B; papéis | Nada de B; `403` |
| 21 | 3 e 40 insumos | Mesmo número de consultas |
