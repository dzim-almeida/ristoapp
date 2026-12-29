# Stock-Count 42 — Ajuste de custo fora do CMV do ciclo (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-22) |
| Camada       | Backend (FastAPI) |
| Dependências | [Inventory 60](../../inventory/completed/SPEC-60-COST-ADJUSTMENT-INVENTORY.md) |
| Bloqueia     | Stock-Count 43 |
| Referência   | [Acordo da unidade e do custo](../../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md) decisões 3 e 9; [ADR-004](../../../docs/inventory/adr/ADR-004-TROCA-DE-UNIDADE-E-CUSTO-MANUAL.md) §2 (2) |

> **Revisão 1 (2026-12-22) — implementação:** os casos 4 e 5 ficaram num teste só (o mesmo ciclo traz um insumo com CMV e outro só com o ajuste). O caso 3 usa valores próximos aos da §1 (saldo inicial R$ 4.060, ajuste −R$ 510, saldo final R$ 2.850, CMV R$ 700), porque o ciclo da API soma também o segundo insumo; a conta fecha do mesmo jeito. Fora do escopo, nada mudou; arquivos só os da §3.

---

## 1. Objetivo

O lançamento `cost_adjustment` (Inventory 60) muda o valor do estoque sem tirar nada dele. No CMV do ciclo, ele hoje cairia em "outros" e mudaria o CMV. Esta spec dá ao ajuste uma parcela própria, fora do CMV:

**saldo inicial + entradas + ajuste de custo − saldo final = CMV**

Exemplo: 100 kg a R$ 40 (R$ 4.000) no fechamento 1; ajuste para R$ 35 (−R$ 500); 20 kg saem pela contagem (−R$ 700); fechamento 2 com 80 kg (R$ 2.800). CMV = 4.000 + 0 − 500 − 2.800 = R$ 700, igual à soma das parcelas.

## 2. Escopo

**Dentro do escopo**
- Parcela `cost_adjustments` no ciclo, no total e em cada insumo, fora de `parts` e da composição.
- `stock_value` do ciclo passa a somar o ajuste, para o percentual e os anéis fecharem.
- O "consumo real" do relatório e da leitura do `purchasing` (`consumption.py`) deixa o ajuste de fora.

**Fora do escopo**
- Telas: Stock-Count 43.

## 3. Arquivos afetados

Em `backend/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/stock_count/services/cmv.py` | alterar | `ItemCycle.cost_adjustments`; `build_cycles`; `Cycle.cost_adjustments_value`; `_cycle_outs`; `get_cycle` |
| `src/modules/stock_count/schemas/cmv.py` | alterar | `cost_adjustments_value` em `CycleOut` e `CycleItemOut` |
| `src/modules/stock_count/services/consumption.py` | alterar | `consumed_quantity` e `consumed_value` sem o ajuste |
| `tests/modules/stock_count/test_cmv_cost_adjustment.py` | criar | Casos da §10 |

## 4. Contrato da API

`GET /api/v1/stock-count/cmv` e `GET /api/v1/stock-count/cmv/cycles/{execution_id}`, sem rota nova:

- `CycleOut.cost_adjustments_value`: soma em R$ (com sinal) dos ajustes de custo do ciclo. Negativo quando o custo baixou.
- `CycleOut.stock_value` = `opening_value + entries_value + cost_adjustments_value`.
- `CycleItemOut.cost_adjustments_value`, e `cmv` = `opening_value + entries_value + cost_adjustments_value − closing_value`.
- `parts`, `composition` e `total` não mudam de forma: o ajuste não entra em nenhuma parcela.

O relatório da contagem (`cycle` do `GET .../report`) usa o mesmo `CycleOut`.

## 5. Schemas

```python
class CycleOut(BaseModel):
    ...
    cost_adjustments_value: Decimal  # cost_adjustment lines (Inventory 60): out of the CMV, signed
    stock_value: Decimal  # opening_value + entries_value + cost_adjustments_value
```

`CycleItemOut` ganha o mesmo campo.

## 6. Especificação técnica

### 6.1. `build_cycles`

- `_COST_ADJUSTMENTS = frozenset({MovementType.COST_ADJUSTMENT})`.
- Por insumo: `cost_adjustments = soma dos valores das linhas do segmento com esse tipo`; as parcelas (`_parts_of`) ignoram `_ENTRIES` e o ajuste.
- `ItemCycle.cmv = opening + entries + cost_adjustments − closing`. Como `closing = opening + soma de todas as linhas`, o CMV continua igual à soma das parcelas.
- O campo novo tem padrão zero: quem monta `ItemCycle` sem ele (testes de propriedade) segue igual.

### 6.2. `_cycle_outs` e `get_cycle`

`stock_value = opening_value + entries_value + cost_adjustments_value`. No detalhe, um insumo com só o ajuste no ciclo também aparece.

### 6.3. `consumption.py`

`consumed_quantity` e `consumed_value` deixam de fora `ENTRY_TYPES` e `cost_adjustment`. A quantidade já era zero; o valor deixa de contar o ajuste como consumo.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Campo novo, não uma parcela de `parts` | `parts` é "o que saiu do estoque" (decisão 85 da contagem); o ajuste não saiu |
| D2 | O ajuste entra no `stock_value` | Sem ele, o percentual do CMV e os anéis da tela deixam de fechar com o saldo final |
| D3 | Ajuste de custo não marca o ciclo como "revisado" | O CMV do insumo não muda; `_changed_revisions` compara o CMV |

## 8. Ajustes em outras specs

Nota de revisão na [Stock-Count 30](./SPEC-30-CYCLE-CMV-REPORT-STOCK-COUNT.md) (conta do ciclo), ao concluir.

## 9. Critérios de aceite

- [x] Um ajuste no ciclo não muda o CMV nem as parcelas, e aparece em `cost_adjustments_value`.
- [x] `opening + entries + cost_adjustments − closing = total`, no ciclo e em cada insumo.
- [x] O "consumo real" do relatório não conta o ajuste.
- [x] Suíte completa do backend verde.

## 10. Casos de teste

`test_cmv_cost_adjustment.py`

| # | Caso | Esperado |
|---|------|----------|
| 1 | `build_cycles` com um ajuste no segmento | `cost_adjustments` com o valor; CMV = soma das parcelas; `others` zero |
| 2 | Ajuste antes do primeiro fechamento | Entra no saldo inicial, não na parcela |
| 3 | `GET /cmv` com o exemplo da §1 | `total` 700, `cost_adjustments_value` −500, `stock_value` 3.500, `closing_value` 2.800 |
| 4 | Detalhe do ciclo | O insumo fecha a conta com o ajuste |
| 5 | Insumo com só o ajuste no ciclo | Aparece no detalhe, com CMV zero |
| 6 | `consumed_value` e `consumed_quantity` com um ajuste | Sem o ajuste |
