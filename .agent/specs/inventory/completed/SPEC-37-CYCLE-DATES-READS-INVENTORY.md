# Inventory 37 — Data do estorno em ciclo fechado e leituras do livro por ciclo

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-06) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 28 (data do fato, `last_counted_at`), Stock-Count 23 (padrão de `get_daily_ledger_totals`) |
| Bloqueia     | Stock-Count 29, Stock-Count 30, Inventory 38, Inventory 39, Inventory 40 |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 130, 145, 148 e 149; [ADR-003](../../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.2 (8), §3 e §5.3; [planejamento do CMV](../../../docs/stock-count/archive/PLANEJAMENTO-CMV.md) §3, §4 e §9 (T4, T12) |

## 1. Objetivo

Duas peças do livro que o CMV por ciclos precisa:

1. **Estorno em ciclo já validado entra com a data de hoje** quando uma contagem validada mediu o insumo depois da linha estornada (148). Assim o número de um ciclo fechado não muda por baixo do relatório, e a correção cai no ciclo aberto.
2. **Leituras do livro por ciclo**, para o `stock_count` calcular, por insumo, o saldo valorado em cada fechamento, as entradas e o CMV (`S0 + C − S1`), e saber quais estornos datados hoje tocam um ciclo fechado ("revisado em").

## 2. Escopo

**Dentro do escopo**
- Regra da data do estorno (148) no estorno manual (`reverse_movement`), num helper do `ledger` que as Inventory 38 e 39 reaproveitam.
- `get_cycle_ledger_totals`: totais em R$ por trecho entre fechamentos, insumo e tipo, com compras e saldo inicial (§6.2).
- `get_dated_reversals`: estornos datados depois da linha original, com a data da original (§6.3).
- Teste de contrato da 149: só a Entrada (recebimento), a contagem (corte) e o estorno escolhem a data do fato.

**Fora do escopo**
- Novos tipos estornáveis (perda, ajuste, saída e leitura): Inventory 38, 39 e 40.
- Estorno da contagem (Stock-Count 17): continua com a data do corte, porque ele é recusado quando há contagem posterior (`COUNT_SUPERSEDED`, decisão 57 da baixa). Ver D2.
- O cálculo dos ciclos: Stock-Count 30.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/services/ledger.py` | alterar | `reversal_effective_at` (§6.1) |
| `backend/src/modules/inventory/services/movements.py` | alterar | `reverse_movement` usa a regra (hoje passa `effective_at=original.effective_at`, linha 347) |
| `backend/src/modules/inventory/services/count_reads.py` | alterar | `CycleLedgerTotal`, `get_cycle_ledger_totals`, `DatedReversal`, `get_dated_reversals` (§6.2, §6.3) |
| `backend/src/modules/inventory/database/repository.py` | alterar | `cycle_ledger_totals` e `dated_reversals`, uma consulta cada |
| `backend/src/modules/inventory/public.py` | alterar | Exporta os dois tipos e as duas leituras |
| `backend/tests/modules/inventory/test_reversal_dates.py` | criar | §10, casos 01 a 06 |
| `backend/tests/modules/inventory/test_cycle_ledger_totals.py` | criar | §10, casos 07 a 12 e 16 |
| `backend/tests/modules/inventory/test_dated_reversals.py` | criar | §10, casos 13 a 15 |
| `backend/tests/test_architecture.py` | alterar | Contrato do `inventory` com as leituras novas |

**Testes existentes conferidos:** `test_effective_at.py::test_a_reversal_takes_the_date_of_its_line` e `test_purchase_received_at.py::test_the_reversal_of_a_dated_purchase` não têm contagem validada, então seguem passando sem mudança.

## 4. Contrato da API

Nenhuma rota nova. `POST /inventory/movements/{movement_id}/reversal` mantém corpo, papéis e erros (Transactions 04). Muda só o `effective_at` da linha de estorno devolvida em `MovementOut` (§6.1).

## 5. Schemas

Tipos do contrato público (dataclasses congeladas, como os do `count_reads.py`):

```python
@dataclass(frozen=True, slots=True)
class CycleLedgerTotal:
    """The lines of one item and type inside one segment between closings, summed in R$ (signed).
    A reversal carries the type of its original. Purchases and initial balances are here."""

    segment: int  # lines with the date of the fact in (breaks[segment - 1], breaks[segment]]
    item_id: uuid.UUID
    movement_type: MovementType
    value: Decimal


@dataclass(frozen=True, slots=True)
class DatedReversal:
    """A reversal dated after its original line (count decision 148)."""

    reversal_id: uuid.UUID
    item_id: uuid.UUID
    movement_type: MovementType  # the type of the original
    original_effective_at: datetime
    effective_at: datetime  # when the reversal was written
    value: Decimal  # R$ of the reversal, signed
    reason: str | None
    actor_name: str
```

## 6. Especificação técnica

### 6.1. Data do estorno (148)

```python
def reversal_effective_at(item: InventoryItem, original: StockMovement, now: datetime) -> datetime:
    """Count decision 148: a reversal takes the date of its line, unless a validated count measured
    the item after that line; then it is dated now and falls in the open cycle."""
    if item.last_counted_at is not None and original.effective_at < item.last_counted_at:
        return now
    return original.effective_at
```

`reverse_movement` chama o helper com o item já travado (`lock_item`) e passa o resultado a `ledger.append`. O saldo e o custo médio continuam seguindo a ordem de gravação (decisão 130): só a data do fato muda.

### 6.2. Totais por ciclo

```python
async def get_cycle_ledger_totals(
    session: AsyncSession,
    ctx: TenantContext,
    *,
    breaks: Sequence[datetime],
    item_ids: Collection[uuid.UUID] | None = None,
    entries_until: Mapping[uuid.UUID, int] | None = None,
) -> list[CycleLedgerTotal]:
    """Every line of the company up to the last break, by segment, item and type. A line at a break
    belongs to the segment the break closes. entries_until: for each item given, only the lines with
    entry_number up to it (the ledger as a validation saw it, Q2A); other items as they are. One query."""
```

- `breaks`: os cortes dos fechamentos, em ordem crescente, com fuso. Vazio, fora de ordem ou sem fuso: `InventoryContractError`.
- O trecho 0 vai do início do livro até `breaks[0]`: é o saldo valorado no primeiro fechamento. O saldo no fechamento `k` é a soma dos trechos `0..k`.
- Linhas depois do último `break` ficam de fora. Estorno com o tipo da original e o próprio sinal, como `ledger_totals`. Compras, saldo inicial e os estornos deles vêm com o tipo deles: o `stock_count` separa as entradas.
- Sem `item_ids`: todos os insumos da empresa.
- `entries_until` (resposta Q2A, 2026-12-06): o `stock_count` passa, por insumo, o `ledger_marker_end` da rodada que o mediu no fechamento (o `entry_number` da última linha do insumo na validação). Assim ele calcula o total do insumo no ciclo como a validação viu e compara com o de agora (Stock-Count 30 §6.3).

### 6.3. Estornos datados depois da original

```python
async def get_dated_reversals(
    session: AsyncSession, ctx: TenantContext, *, original_after: datetime, original_until: datetime
) -> list[DatedReversal]:
    """Reversals whose original has its date of the fact in (original_after, original_until] and
    that were dated later than it (count decision 148). One query, by original date."""
```

### 6.4. Só três caminhos escolhem a data do fato (149)

Teste de contrato que varre `inventory/services/` e falha se `ledger.append(..., effective_at=...)` aparecer fora de `movements.create_purchase` (recebimento), `count_ledger` (corte e estorno da contagem), `movements.reverse_movement` e o helper de §6.1. Perda, ajuste, saída, leitura, descarte e produção ficam com a data de agora.

> **Revisão 1 (2026-12-06):** a conferência do §6.4 com o código achou seis chamadas de `ledger.append(..., effective_at=...)`, não três. Além de `create_purchase`, `reverse_movement`, `post_stock_count` e `reverse_stock_count`, datam a linha pelo fato `items.change_base_unit` (estorno do saldo inicial na troca de unidade) e `production_output.post_production_output` (data do lote, `lot.produced_at`), com testes existentes que o confirmam (`test_a_base_unit_change_takes_the_date_of_the_balance`, `test_an_order_is_one_instant`). O teste de contrato de `test_architecture.py` registra as seis, com essas duas marcadas como divergência. Manter ou mudar essas duas é decisão do usuário; nenhum código de produção foi alterado por isso. Também: o caso 01 tem marco antes da linha (nenhuma contagem depois dela); o caso 03 tem marco no instante da linha (a regra é estrita, `<`); o caso 06 simula a validação com a trava do insumo e o marco gravado num commit real.

> **Revisão 2 (2026-12-06):** o usuário aprovou a opção (a) para a divergência da Revisão 1: as seis chamadas de `ledger.append(..., effective_at=...)` ficam como estão no código, sem mudança de produção. Entram as duas exceções, `items.change_base_unit` (estorno do saldo inicial na troca de unidade) e `production_output.post_production_output` (data do lote, `lot.produced_at`). A decisão 149 do acordo passa a ter essas exceções (Revisão 10 do acordo). O teste de contrato de `tests/test_architecture.py` ainda marca as duas como divergência: aceitá-las no teste é alteração de código e fica para uma sessão de código. Nenhum arquivo `.py` foi alterado nesta revisão.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A regra compara a data da linha original com `last_counted_at` (marco da última contagem validada) | É o que o insumo já guarda, atualizado na validação (Inventory 28 D10). A data de gravação da original não serve: uma Entrada com recebimento antigo seria tratada como nova |
| D2 | O estorno da contagem (`reverse_stock_count`) não muda | Ele já é recusado quando há contagem posterior do insumo; nesse caso a regra daria sempre a data do corte |
| D3 | A leitura por ciclo devolve só R$, sem quantidade | A troca de unidade base mistura unidades nas quantidades; o relatório de ciclo é em R$ (146) |
| D4 | O estorno de Entrada também segue a 148 | A mesma regra para todo estorno; o ciclo fechado fica como foi validado, e o "revisado em" avisa (Stock-Count 30) |

## 8. Ajustes em outras specs

- **Transactions 04** (concluída): nota de revisão "a data do fato do estorno passa a seguir a decisão 148 (Inventory 37)".

## 9. Critérios de aceite

- [ ] Estorno de linha anterior ao marco da última contagem validada do insumo sai com a data de agora; os demais, com a data da original.
- [ ] Saldo, custo médio e ordem do livro iguais aos de antes da regra.
- [ ] `get_cycle_ledger_totals` devolve os trechos certos, com compras e saldo inicial e o estorno no tipo da original; com `entries_until`, só as linhas até o marcador de cada insumo dado.
- [ ] `get_dated_reversals` lista só os estornos datados depois da original, no intervalo pedido.
- [ ] Nada de outra empresa entra nas leituras.
- [ ] Teste de contrato da 149 verde; suíte completa do backend e `check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/inventory/test_reversal_dates.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Entrada sem contagem depois; estorno | `effective_at` do estorno = o da Entrada |
| 02 | Entrada recebida no dia 3, contagem validada com marco no dia 8, estorno no dia 10 | `effective_at` = agora; saldo e `average_cost_after` iguais aos do caso 01 com os mesmos números |
| 03 | Contagem validada com marco antes da linha | Data da original |
| 04 | Insumo nunca contado (`last_counted_at` nulo) | Data da original |
| 05 | Estorno da contagem inteira (Stock-Count 17) | Continua com a data do corte (regressão) |
| 06 | Corrida: validação de contagem do insumo e estorno da Entrada, em paralelo | O que gravar por último vê o efeito do outro (o item travado serializa); a data segue o estado final |

**`tests/modules/inventory/test_cycle_ledger_totals.py`**

| # | Caso | Esperado |
|---|------|----------|
| 07 | Linhas antes, no e depois de dois `breaks` | Trechos 0, 0, 1; linha no segundo `break` no trecho 1; depois do último, fora |
| 08 | Compra, saldo inicial, perda e o estorno da perda | Compra e saldo inicial com os tipos deles; estorno como `waste` com sinal positivo |
| 09 | `item_ids` com um insumo | Só ele |
| 10 | Linhas de outra empresa | Fora |
| 11 | `breaks` vazio, fora de ordem ou sem fuso | `InventoryContractError` |
| 12 | Exemplo do planejamento §12.1 (carne, custo fixo) | Soma dos trechos até cada fechamento = 4.000, 5.200 e 4.400; trecho 1 sem compras = −2.400 |
| 16 | `entries_until` com o `entry_number` de antes de uma perda gravada depois, para um insumo; outro insumo sem limite | O primeiro sem a perda; o segundo com todas as linhas |

**`tests/modules/inventory/test_dated_reversals.py`**

| # | Caso | Esperado |
|---|------|----------|
| 13 | Estorno datado hoje com a original no intervalo | Listado, com a data da original e a do estorno |
| 14 | Estorno com a data da original; original fora do intervalo | Fora |
| 15 | Outra empresa | Fora |

**`tests/test_architecture.py`**: o contrato público do `inventory` lista `get_cycle_ledger_totals`, `get_dated_reversals`, `CycleLedgerTotal` e `DatedReversal`; o teste de §6.4 fica aqui.
