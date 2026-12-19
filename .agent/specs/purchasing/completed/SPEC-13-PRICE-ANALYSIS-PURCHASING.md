# Purchasing 13 — Análise de preços da compra concluída

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Backend (FastAPI) |
| Dependências | [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (preço de referência congelado na linha); [Purchasing 04](./SPEC-04-RECEIPTS-PURCHASING.md) (recebimentos, correção, Concluir compra) |
| Bloqueia     | Spec de frontend da Análise de preços (fase 4) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 9, 10, 11, 16, 17, 21 e 22; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) A-01 a A-03, T-02, Q-03, Q-07; texto original em `anexos/RistoApp_Compras_Analise_de_Precos.md` (o acordo e as specs vencem). **Design aprovado (2026-12-19):** frame "Compra 07 · Análise de preços (compra Concluída)" em [`LINKS.md`](../../../docs/purchasing/figma/LINKS.md); mudanças em [`REVISOES-ONDA-3.md`](../../../docs/purchasing/figma/REVISOES-ONDA-3.md) |

> **Aprovada pelo usuário em 2026-12-19**, com as recomendações A de Q1 a Q4 e as decisões leves da Onda 3. **Q4 A** (impacto em R$ sobre o quê) (impacto do preço sobre a quantidade **recebida**, e o resumo com o estimado da compra, o pago e as duas diferenças). Ver o índice, [perguntas da Onda 3](../README.md#perguntas-da-onda-3).

> **Revisão 1 (2026-12-19) — texto do "resto da diferença" (design da Onda 3, usuário):** o desenho aprovado mostra a Análise como alternador "Entregas · Análise de preços" no topo da compra Concluída, com Estimado, Pago e Diferença, uma **barra** estimado × pago e um **texto explicativo** (decisão 7 do [`LINKS.md`](../../../docs/purchasing/figma/LINKS.md)): "Os preços subiram R$ 2,70 (+1,3%) nos 5 insumos comparados." e, abaixo, de onde vem **o resto da diferença** ("O resto da diferença (R$ X) não é preço: …": insumo sem referência e o que não veio). O texto do preço usa `price_impact`, `price_impact_percent` e `compared_count` **sem mudança**. O texto do resto **não** saía da resposta (a divergência da tabela do `LINKS.md` dizia "já na resposta", e não estava): faltava o estimado dos insumos que não vieram, o pago dos sem referência e o efeito da quantidade. Acrescenta, **sem mudar nenhum campo existente**:
> 1. `PriceAnalysisTotalsOut` (compra e Pedidos): `quantity_effect`, `without_reference_paid` e `not_received_estimated`, com a identidade **`difference = price_impact + quantity_effect + without_reference_paid − not_received_estimated`** (§6.3).
> 2. `PriceAnalysisLineOut.estimated_total`: o total estimado **congelado** da linha na compra (`None` sem referência), também para a linha cancelada ("Não veio", "fora dos totais").
> 3. Texto de tela do `PURCHASE_NOT_COMPLETED` e os textos "Os preços subiram/baixaram" ficam para a spec de frontend; "Sem referência", "Valor corrigido", "Não veio" e "fora dos totais" já têm campo (`reference_price` nulo, `corrected`, `status="cancelled"`).

---

## 1. Objetivo

Na compra **Concluída** (A-01, decisão 21), comparar por insumo o **preço de referência** da compra (o que se esperava pagar, congelado no "Feito", decisão 10) com o **preço pago** no recebimento vigente: **diferença por unidade** e **impacto em R$**, com o percentual só informativo (A-02). O **resumo** compara o estimado com o pago e mostra a diferença (A-03). É uma tela de consulta: não grava nada nem mexe no estoque.

## 2. Escopo

**Dentro do escopo**
- `GET /purchases/{purchase_id}/price-analysis`.
- Regras de cálculo e arredondamento (§6.2), resumo da compra e por Pedido (§6.3).

**Fora do escopo**
- Análise de compra Feita (ainda recebendo) ou Cancelada: não existe (A-01; D1).
- Histórico de preço do insumo entre compras, gráficos, faixa de gravidade pelo percentual: fora (V2 A-02: "percentual só informativo"; texto original §10).
- Estoque, mínimo e custo médio do insumo na análise (texto original §11): fora; a análise compara só o que a compra guardou (T-02).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/purchasing/routers/purchases.py` | alterar | `GET /purchases/{purchase_id}/price-analysis` |
| `backend/src/modules/purchasing/schemas/price_analysis.py` | criar | §5 |
| `backend/src/modules/purchasing/services/price_analysis.py` | criar | Leitura e cálculo (§6) |
| `backend/src/modules/purchasing/errors.py` | alterar | `purchase_not_completed` |
| `backend/src/modules/purchasing/README.md` | alterar | `schemas/price_analysis.py`, `services/price_analysis.py` |
| `backend/tests/modules/purchasing/test_price_analysis.py` | criar | Casos 01 a 31 |

Conferido no código (2026-12-19):
- `purchase_items.reference_price` (R$ por unidade-base, 8 casas), `reference_source` e `estimated_total` são refeitos e **congelados no "Feito"** (Purchasing 02 §6.5, `services/purchases.confirm_purchase`); `purchases.estimated_total` é a soma congelada. Linha sem referência: os três `NULL` (`ck_purchase_items_reference`).
- `purchase_receipts`: `total_value` (2 casas, o pago), `unit_cost` (R$ por unidade-base, 8 casas, da Entrada), `quantity_base`, `supplier_id` (`NULL` quando recebido sem fornecedor), `replaces_receipt_id` (correção), `status` (`active`/`reversed`); um ativo por linha (`uq_purchase_receipts_active_item`). `repository.get_receipts` lê todos da compra numa consulta.
- Numa compra Concluída toda linha é `received` (com recebimento ativo) ou `cancelled` (estornada ou pendente cancelada pelo Concluir compra, Purchasing 04 §6.3a); nenhuma `pending`.
- `pricing.display_price` converte R$ por base para R$ por unidade de exibição (4 casas, `ROUND_HALF_UP`); `inventory.public.factor_to_base` e `to_display` já são usados pelo `purchase_reads`.

## 4. Contrato da API

### 4.1. `GET /purchases/{purchase_id}/price-analysis`

`PurchasingContext` (admin e estoquista; cozinheiro `403 FORBIDDEN_ROLE`). `200 SuccessResponse[PriceAnalysisOut]`.

| Código | Status | Quando |
|--------|--------|--------|
| `PURCHASE_NOT_FOUND` | `404` | Inexistente ou de outra empresa |
| `PURCHASE_NOT_COMPLETED` (novo) | `409` | Rascunho, Feita ou Cancelada (inclusive a cancelada depois de concluída) |

Mensagem (texto de tela, aguarda o design): "A análise de preços fica disponível quando a compra é concluída."

## 5. Schemas (`schemas/price_analysis.py`)

```python
class AnalysisLineStatus(StrEnum):
    RECEIVED = "received"  # has an active receipt: compared (or without a reference)
    CANCELLED = "cancelled"  # reversed or never came: out of the totals (decision 16, Q-07)


class PriceAnalysisLineOut(BaseModel):
    purchase_item_id: uuid.UUID
    position: int
    item: ItemRefOut  # copy of the purchase (T-02)
    supplier: SupplierRefOut | None  # the line's supplier (the Pedido); None = "Sem fornecedor"
    status: AnalysisLineStatus
    cancel_reason: str | None
    ordered_quantity_display: Decimal  # 3 places, display unit of the item
    received_quantity_display: Decimal | None  # of the active receipt; None when cancelled
    received_at: datetime | None  # date of the delivery of the active receipt
    received_without_supplier: bool  # the line had a supplier and the receipt went without one (Q4 B of Onda 2)
    corrected: bool  # the active receipt replaced another (decision 17): the value is the corrected one
    reference_price: Decimal | None  # R$ per display unit, 4 places: frozen on "Feito"
    reference_source: ReferenceSource | None  # "supplier" | "last_purchase"
    paid_unit_price: Decimal | None  # R$ per display unit, 4 places, of the active receipt
    unit_difference: Decimal | None  # paid - reference, per display unit, 4 places; > 0 paid more
    unit_difference_percent: Decimal | None  # 1 place, informative only (A-02)
    estimated_total: Decimal | None  # Revisão 1: the line's frozen estimate at "Feito" (ordered quantity x reference); None without reference; kept on a cancelled line
    estimated_for_received: Decimal | None  # reference x received quantity, R$ 2 places
    paid_total: Decimal | None  # R$ 2 places
    price_impact: Decimal | None  # paid_total - estimated_for_received, R$ 2 places; > 0 cost more


class PriceAnalysisTotalsOut(BaseModel):
    estimated_total: Decimal  # R$ 2 places: the frozen total of the purchase (every line with a reference)
    paid_total: Decimal  # R$ 2 places: sum of the active receipts
    difference: Decimal  # paid_total - estimated_total (price, quantity and lines that did not come)
    compared_estimated: Decimal  # sum of estimated_for_received of the compared lines
    compared_paid: Decimal  # sum of paid_total of the compared lines
    price_impact: Decimal  # compared_paid - compared_estimated: the effect of the price alone
    price_impact_percent: Decimal | None  # 1 place, informative; None when compared_estimated is 0
    # Revisão 1: what is left of `difference` once the price is taken out ("o resto da diferença", not price)
    quantity_effect: Decimal  # compared_estimated - sum of the frozen estimated_total of the compared lines: bought more or less than ordered
    without_reference_paid: Decimal  # sum of paid_total of the received lines without a reference
    not_received_estimated: Decimal  # sum of the frozen estimated_total of the cancelled lines ("Não veio", estornadas)


class PriceAnalysisOrderOut(PriceAnalysisTotalsOut):
    """The same totals for one Pedido (the lines of one supplier, "Sem fornecedor" last)."""

    supplier: SupplierRefOut | None


class PriceAnalysisOut(BaseModel):
    purchase_id: uuid.UUID
    code: str  # "CP-0042"
    name: str
    placed_at: datetime
    completed_at: datetime
    totals: PriceAnalysisTotalsOut
    items_count: int
    compared_count: int  # received with a reference
    without_reference_count: int  # received without a reference price: shown, not compared
    cancelled_count: int
    corrected_count: int
    orders: list[PriceAnalysisOrderOut]
    items: list[PriceAnalysisLineOut]  # by position
```

`ItemRefOut`, `SupplierRefOut` e `ReferenceSource` vêm de `schemas/purchases.py` e do model (mesmo módulo).

## 6. Especificação técnica

### 6.1. Leitura (`price_analysis.get_price_analysis`)

Compra (`404`) → status diferente de `completed` → `409 PURCHASE_NOT_COMPLETED` → linhas → recebimentos (`get_receipts`; só os `active` entram na conta, os `reversed` só dizem se houve correção). **Três consultas**, fixas para 1 ou 100 linhas; nenhuma leitura do `inventory` (a análise usa só as cópias da compra, T-02). Nada é gravado nem travado.

### 6.2. Por linha

Com `ref` = `line.reference_price` (por base), `r` = recebimento ativo, `f = factor_to_base(line.unit)`:

| Situação | Como fica |
|----------|-----------|
| `cancelled` (sem recebimento ativo) | `status="cancelled"`, `cancel_reason`; campos de recebimento e comparação `None`; `estimated_total` (congelado) **mantido**. Fora de todos os totais, menos o `estimated_total` congelado da compra (Q-07) e `not_received_estimated` |
| `received`, sem referência (`ref` nulo) | Recebido e pago aparecem; `reference_price`, `unit_difference`, `unit_difference_percent`, `estimated_for_received` e `price_impact` `None`. Conta em `paid_total`, não em `compared_*` |
| `received` com referência | Comparado: as fórmulas abaixo |

Fórmulas (valores na base, sem arredondar no meio; arredondamento `ROUND_HALF_UP`):
- `received_quantity_display = to_display(r.quantity_base, unit)`; `ordered_quantity_display = to_display(line.quantity_base, unit)` (a embalagem ou a unidade do recebimento pode diferir da compra: a comparação é sempre na unidade-base, Q-03).
- `reference_price = display_price(ref)`; `paid_unit_price = display_price(r.unit_cost)`.
- `unit_difference = ((r.unit_cost - ref) × f)` em 4 casas.
- `unit_difference_percent = ((r.unit_cost - ref) / ref × 100)` em 1 casa; `None` se `ref = 0`.
- `estimated_for_received = round(ref × r.quantity_base, 2)`; `paid_total = r.total_value`; `price_impact = paid_total - estimated_for_received`.
- `corrected = r.replaces_receipt_id is not None`; `received_without_supplier = line.supplier_id is not None and r.supplier_id is None`.

Exemplo (caso 02): referência R$ 32,90/kg, pedido 2 kg, recebido 2 kg por R$ 70,00 → pago R$ 35,0000/kg, diferença R$ 2,1000/kg, 6,4%, estimado para o recebido R$ 65,80, impacto R$ 4,20.

### 6.3. Totais

- **Compra:** `estimated_total = purchase.estimated_total` (congelado; todas as linhas com referência, inclusive as que não vieram); `paid_total` = soma de `paid_total` das linhas `received`; `difference = paid_total - estimated_total`; `compared_estimated` e `compared_paid` = somas sobre as linhas comparadas; `price_impact = compared_paid - compared_estimated`; `price_impact_percent = price_impact / compared_estimated × 100` (1 casa; `None` com `compared_estimated = 0`).
- **Por Pedido** (`orders`): as mesmas somas sobre as linhas de cada fornecedor da linha (`supplier_id`; `None` = "Sem fornecedor"), com `estimated_total` = soma dos `estimated_total` não nulos das linhas do grupo (como `SupplierOrderOut`, Purchasing 02 §6.7a). Ordem: nome normalizado do fornecedor, "Sem fornecedor" por último (como os Pedidos).
- **O resto da diferença (Revisão 1):** `quantity_effect = compared_estimated − Σ estimated_total (frozen) das linhas comparadas`; `without_reference_paid = Σ paid_total das linhas recebidas sem referência`; `not_received_estimated = Σ estimated_total (frozen) das linhas canceladas`. Vale, na compra e em cada Pedido, em 2 casas e sem resto de arredondamento (todas as parcelas são somas de valores de 2 casas):

  ```
  difference = price_impact + quantity_effect + without_reference_paid − not_received_estimated
  ```

  Com isso a tela escreve, sem recalcular, "O resto da diferença (R$ X) não é preço", com `X = difference − price_impact`, e o que o compõe: o insumo sem referência (`without_reference_paid`), o que não veio (`not_received_estimated`) e, quando não é zero, a quantidade a mais ou a menos (`quantity_effect`).
- Somas em 2 casas; nenhuma soma de valores já arredondados para exibição por unidade.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Só compra Concluída; a cancelada depois de concluída também não tem análise | A-01 e decisão 21; a compra cancelada não tem recebimento ativo (decisão 18), então não haveria o que comparar |
| D2 | Referência = o preço congelado na linha no "Feito" | Decisão 10 e T-02 ("como estava na compra"); é o "preço de referência no pedido" da A-02 |
| D3 | Pago = o recebimento **ativo** (o valor corrigido, se houve correção); estornado fica fora | Decisões 16 e 17, Q-07: a análise lê o valor vigente |
| D4 | Impacto do preço sobre a quantidade **recebida**; o resumo mostra também o estimado da compra, o pago e a diferença total | **Q4 A (aprovada em 2026-12-19).** Comparar preço com a quantidade que chegou separa o efeito do preço do efeito da quantidade e do que não veio (Q-03, E-04) |
| D5 | Linha sem referência aparece, mas fica fora da comparação | Sem preço esperado não há diferença; mostrar "Sem referência" é melhor que inventar R$ 0,00 (texto original §10: "não apresentar ausência de preço como R$ 0,00") |
| D6 | Comparação na unidade-base, exibida na unidade de exibição do insumo | O recebimento pode vir em outra embalagem (Purchasing 04 D1); a unidade de exibição é a da compra (cópia) |
| D7 | Percentual só informativo, sem faixa de gravidade | A-02 |
| D8 | Totais também por Pedido | O Pedido (decisão 22) é como a tela da compra agrupa; a análise da tela segue o mesmo agrupamento sem outra consulta |
| D9 | Só as cópias da compra, sem ler o `inventory` | T-02; três consultas fixas |
| D10 | O resto da diferença sai em três parcelas e uma identidade, não num número só | **Revisão 1 (design da Onda 3).** O texto do desenho nomeia o insumo sem referência e o que não veio; a parcela da quantidade fecha a conta quando a entrega veio a mais ou a menos. Sem as parcelas, a tela teria de refazer a conta com as linhas (e as canceladas não traziam o estimado) |

## 8. Ajustes em outras specs e docs (ao concluir)

- `docs/purchasing/ACORDO.md` §4: `/orders/{id}/price-analysis` virou `GET /purchases/{purchase_id}/price-analysis` (nota, ao concluir).
- `docs/purchasing/SUMMARY.md`, `CHANGELOG.md`; [índice](../README.md).

## 9. Critérios de aceite

- [x] Só a compra Concluída tem análise (casos 01, 20, 21).
- [x] Por insumo: referência congelada × pago vigente, diferença por unidade, percentual e impacto, com os arredondamentos do §6.2 (casos 02 a 12).
- [x] Cancelados, sem referência, corrigidos e recebidos sem fornecedor tratados como no §6.2 (casos 13 a 17).
- [x] Totais da compra e por Pedido (casos 18, 19) e a identidade do resto da diferença (casos 26 a 31).
- [x] Cozinheiro `403`; outra empresa `404`; três consultas fixas (casos 22 a 24); nada gravado (caso 25).
- [x] Suíte completa do backend verde.

## 10. Casos de teste

### `test_price_analysis.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | Compra Concluída com 2 insumos recebidos | `200`; `items` por posição; `code`, `placed_at`, `completed_at` |
| 02 | Referência R$ 32,90/kg, pedido 2 kg, recebido 2 kg por R$ 70,00 | `paid_unit_price="35.0000"`, `unit_difference="2.1000"`, `unit_difference_percent="6.4"`, `estimated_for_received="65.80"`, `price_impact="4.20"` |
| 03 | Pago abaixo da referência (R$ 60,00 por 2 kg a R$ 32,90) | `unit_difference="-2.9000"`, `price_impact="-5.80"` (redução) |
| 04 | Pago igual à referência | Diferença e impacto `0` |
| 05 | Recebido 1,5 kg de 2 kg por R$ 52,50 | `estimated_for_received="49.35"`, `price_impact="3.15"`; `ordered_quantity_display="2.000"`, `received_quantity_display="1.500"` |
| 06 | Recebido 2,5 kg de 2 kg | Impacto sobre 2,5 kg |
| 07 | Pedido em kg, recebido em 2 caixas de 5 kg por R$ 300,00 | Pago R$ 30,0000/kg; comparado na base |
| 08 | Insumo com unidade de exibição `g` | Preços por g, 4 casas |
| 09 | Insumo em `un`, pedido em caixa de 12 | Preços por un |
| 10 | Arredondamento: 0,1 kg a R$ 10,05/kg (R$ 1,005) | `estimated_for_received="1.01"` (`ROUND_HALF_UP`) |
| 11 | Referência da última compra (`reference_source="last_purchase"`) | Comparada do mesmo jeito; `reference_source` na linha |
| 12 | Referência mudou no fornecedor depois do "Feito" | A análise usa a congelada |
| 13 | Linha com recebimento estornado (cancelada) | `status="cancelled"`, `cancel_reason`; fora de `paid_total` e `compared_*`; dentro do `estimated_total` |
| 14 | Linha pendente cancelada pelo Concluir compra | Igual ao 13 |
| 15 | Linha recebida sem referência | Aparece com o pago; comparação `None`; `without_reference_count=1`; dentro de `paid_total`, fora de `compared_*` |
| 16 | Recebimento corrigido de R$ 70,00 para R$ 64,00 | Usa R$ 64,00; `corrected=true`; `corrected_count=1` |
| 17 | Linha com fornecedor recebida sem fornecedor | `received_without_supplier=true`; `supplier` continua o da linha |
| 18 | Totais com 1 comparada, 1 sem referência e 1 cancelada | `estimated_total` congelado; `paid_total` = 2 recebidas; `difference`, `compared_*`, `price_impact` e `price_impact_percent` conferidos |
| 19 | `orders` com dois fornecedores e "Sem fornecedor" | Três grupos, "Sem fornecedor" por último; somas por grupo |
| 20 | Compra em rascunho, Feita (com e sem recebimento) e Cancelada | `409 PURCHASE_NOT_COMPLETED` |
| 21 | Compra concluída e depois cancelada (todos os recebimentos estornados) | `409 PURCHASE_NOT_COMPLETED` |
| 22 | Cozinheiro | `403 FORBIDDEN_ROLE` |
| 23 | Compra da empresa B | `404 PURCHASE_NOT_FOUND` |
| 24 | Compra com 1 e 100 linhas | Três consultas |
| 25 | Duas leituras seguidas | Mesmo resultado; nada gravado (`updated_at` da compra igual) |
| 26 | Compra concluída sem nada recebido (tudo cancelado) | Totais pagos e comparados `"0.00"`; `price_impact_percent=null`; `not_received_estimated` = o estimado congelado; `difference` = −`not_received_estimated` |
| 27 | Revisão 1: insumo cancelado com referência (2 kg a R$ 32,90) | `estimated_total="65.80"` na linha; `not_received_estimated="65.80"`; a linha segue fora de `paid_total` e `compared_*` |
| 28 | Revisão 1: recebido 1,5 kg de 2 kg por R$ 52,50 (caso 05) | `quantity_effect="-16.45"` (49,35 − 65,80); `price_impact="3.15"`; `difference="-13.30"` |
| 29 | Revisão 1: recebida sem referência por R$ 20,00 | `without_reference_paid="20.00"`; `estimated_total=null` na linha; fora de `quantity_effect` |
| 30 | Revisão 1: compra com 1 comparada com quantidade diferente, 1 sem referência e 1 cancelada (caso 18) | A identidade do §6.3 vale **exata** na compra e em cada Pedido |
| 31 | Revisão 1: tudo recebido na quantidade pedida, sem cancelada nem sem referência | `quantity_effect="0.00"`, `without_reference_paid="0.00"`, `not_received_estimated="0.00"`; `difference = price_impact` |

> **Revisão 2 (2026-12-19) — notas da implementação (sem mudar contrato):**
> 1. Os casos são montados direto no banco (`build` em `test_price_analysis.py`), para controlar a referência congelada, a quantidade e o valor de cada recebimento; o caso 20 (rascunho) fica num teste à parte porque o rascunho não tem as colunas de "Feito".
> 2. Todo valor em R$ dos totais sai com 2 casas, inclusive as somas vazias (`"0.00"`).
> 3. O caso 24 confere que as consultas às tabelas de compra são exatamente três (compra, linhas, recebimentos) e que o total de consultas não cresce de 1 para 100 linhas.
