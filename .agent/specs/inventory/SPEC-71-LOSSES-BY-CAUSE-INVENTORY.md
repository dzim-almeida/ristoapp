# Inventory 71 — Perdas por causa (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI), sem migração e sem rota |
| Dependências | [Inventory 39](./completed/SPEC-39-LOSSES-IN-LEDGER-INVENTORY.md), [Inventory 62](./completed/SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) |
| Bloqueia     | [Dashboard 02](../dashboard/SPEC-02-CMV-DASHBOARD.md) |
| Referência   | [Especificação do Painel](../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §4.2; decisão C do lote 2, em aberto ([índice](../dashboard/README.md)) |

---

## 1. Objetivo

Dizer quanto se perdeu em cada intervalo de datas, por insumo e por causa, com o mesmo total que o CMV chama de "Perdas registradas".

## 2. Escopo

**Dentro do escopo:** `get_loss_totals` no `public.py`.
**Fora do escopo:** filtrar grupos que contam no CMV, ordenar e somar o período (Dashboard 02); gravar causa em perdas antigas; mudar as telas de perda.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/services/loss_reads.py` | criar | `LossReason`, `LossTotal`, `get_loss_totals` |
| `backend/src/modules/inventory/database/repository.py` | alterar | `loss_totals` |
| `backend/src/modules/inventory/constants.py` | alterar | `COUNT_DISCARD_EXPIRED_LABEL = "Vencida"` |
| `backend/src/modules/inventory/public.py`, `README.md` | alterar | Exporta os três nomes; índice |
| `backend/tests/test_architecture.py` | alterar | `INVENTORY_PUBLIC_API` |
| `.agent/rules/backend-architecture.md` | alterar | §4, contrato do `inventory` |
| `backend/tests/modules/inventory/test_loss_totals_public.py` | criar | §10 |

## 4. Contrato da API

Nenhuma rota.

## 5. Tipos e função pública

```python
class LossReason(StrEnum):
    SPOILED = "spoiled"  # Estragou
    DROPPED = "dropped"  # Queda ou quebra
    CONTAMINATION = "contamination"  # Contaminação
    PREP_ERROR = "prep_error"  # Erro de preparo
    OTHER = "other"  # Outro
    EXPIRED = "expired"  # Vencida: a lot past its date, or an expired label discarded by a count
    UNKNOWN = "unknown"  # Sem causa informada: a manual loss, with a free text


@dataclass(frozen=True, slots=True)
class LossTotal:
    segment: int  # date of the fact in (breaks[segment - 1], breaks[segment]]; 0 = up to the first break
    item_id: uuid.UUID  # the newest item of the family
    reason: LossReason
    value: Decimal  # R$ lost, positive; negative when a loss was undone in a later segment


async def get_loss_totals(
    session: AsyncSession, ctx: TenantContext, *, breaks: Sequence[datetime]
) -> list[LossTotal]: ...
```

## 6. Especificação técnica

Contam as linhas `waste` e o estorno de uma `waste`, com os mesmos segmentos de `get_cycle_ledger_totals` (`checked_breaks` e `_segment_of`). `value` é o valor da linha com o sinal trocado. O estorno conta no segmento da data **dele**, com a causa da linha **original**.

A causa, sobre a linha original, na primeira regra que servir:

| Ordem | Regra | Causa |
|-------|-------|-------|
| 1 | Existe `stock_declared_losses.movement_id` dela | A causa declarada (perda de insumo, de lote e da OP) |
| 2 | Motivo igual a `EXPIRED_LOSS_REASON` ("Validade vencida", de "Descartar lote") | `expired` |
| 3 | Origem `stock_count` e motivo começando por "‹causa›: " | Pelo nome: os cinco de `CAUSE_LABELS`, e "Vencida" → `expired` |
| 4 | Qualquer outra | `unknown` |

- A regra 3 vem da etiqueta descartada na conferência: ela grava "Queda ou quebra: caiu da bancada" no motivo, sem perda declarada (`post_count_discards`). Sem essa regra, uma causa conhecida apareceria como "Sem causa informada".
- Uma consulta: `stock_movements` com a original e com a perda declarada (uma por linha, `movement_id` único), agrupada por segmento, insumo e causa. Mais a leitura das trocas de unidade, que junta a família no insumo mais novo. Sem trava.
- Perda declarada antiga, sem linha no livro (`movement_id` nulo), não entra: ela não tirou nada do estoque.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `expired` é uma causa à parte na leitura | O sistema já a grava em dois lugares. Se o Painel vai mostrá-la separada é a decisão C, aplicada na Dashboard 02 |
| D2 | Enum próprio, não `LossCause` | `LossCause` é o que a pessoa pode declarar e tem `CHECK` no banco |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [ ] A soma por segmento e insumo é igual à do tipo `waste` em `get_cycle_ledger_totals` (caso 9).
- [ ] Mesmo número de consultas com 3 e com 40 insumos, nenhuma com trava.
- [ ] Casos da §10 e `test_architecture.py` verdes (só estes; a suíte completa roda no fim do lote).

## 10. Casos de teste

`test_loss_totals_public.py`:

| # | Caso | Esperado |
|---|------|----------|
| 1 | Perda antes, na data e depois de cada corte | Início exclusivo, fim inclusivo; depois do último, fora |
| 2 | As cinco causas declaradas, de insumo e de lote | Cada uma na sua |
| 3 | Perda de uma ordem cancelada | A causa da ordem |
| 4 | "Descartar lote" vencido | `expired` |
| 5 | Etiqueta descartada na contagem: "Queda ou quebra" e "Vencida" | `dropped` e `expired` |
| 6 | Perda manual em Movimentações com o texto "Estragou: caiu" | `unknown`: não veio da contagem |
| 7 | Perda estornada com a mesma data; e datada depois de uma contagem | Zero no segmento; positiva num e negativa no outro, com a causa original |
| 8 | Saída, ajuste, sobra e baixa da contagem | Fora |
| 9 | Cenário dos casos 1 a 8 contra `get_cycle_ledger_totals` | Soma igual por segmento e insumo |
| 10 | Insumo que trocou de unidade | Uma linha por causa, pelo id novo |
| 11 | Empresa B | Nada aparece para A |
| 12 | Datas vazias, sem fuso ou fora de ordem | `InventoryContractError` |
| 13 | 3 e 40 insumos | Mesmo número de consultas |
