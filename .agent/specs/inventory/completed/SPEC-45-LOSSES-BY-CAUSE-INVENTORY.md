# Inventory 45 — Perdas do ciclo por causa, lidas do livro

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07) |
| Camada       | Backend (FastAPI) |
| Dependências | Merge da `feat/count-and-label` na `feat/dashboard` (decisões 76 e 101). Na CAL: Inventory 39 (perda no livro, `StockDeclaredLoss.movement_id`), Inventory 40 (Perda manual em Movimentações) e Inventory 37 (data do estorno) |
| Bloqueia     | Dashboard 02 (card "Perdas" e perdas por causa) |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 9, 11, 85 e 96, e as decisões desta rodada (2026-12-07): 2 (perda é linha `waste` com custo, sem edição), 3 (perdas antigas "sem valor"), 4 (atalho por `waste`) e 5 (seis categorias); [Stock-Count 33](../../stock-count/completed/SPEC-33-DASHBOARD-CYCLES-CONTRACT-STOCK-COUNT.md) (janela do ciclo) |

> **Revisão 2 (2026-12-07) — reescrita pela perda no livro da CAL (renumeração da decisão 91):** era a Inventory 39 ("Custo gravado na perda declarada e total por causa"), implementada em 2026-12-05 com a coluna `stock_declared_losses.unit_cost` (migração `7ae5f156f43e`), o custo mantido na correção (`update_declared_loss`) e `get_declared_loss_totals` por `occurred_at`. Na CAL de 06/12, a Inventory 39 de lá grava toda perda nova como uma linha `waste` no livro, ao custo médio do momento, ligada à `StockDeclaredLoss` por `movement_id`; não há mais `PATCH` nem `DELETE` de perda, e desfazer é estornar a linha. Com isso saem desta spec a coluna `unit_cost`, a gravação do custo na declaração, a "correção que recalcula com o mesmo custo" da decisão 36 e o total por `occurred_at`. O que fica: o total do painel e a divisão por causa, agora lidos do livro, pela janela do ciclo e nas seis categorias da decisão 5. A Revisão 1 (2026-12-05) descrevia a versão anterior e fica no histórico do git (`git show 398da67:.agent/specs/inventory/completed/SPEC-39-DECLARED-LOSS-COST-INVENTORY.md`). A migração `7ae5f156f43e` é a pergunta P1 (§11).

> **Revisão 3 (2026-12-07) — implementação (B2 do roteiro):** (1) **P1 respondida pela coordenadora com (c):** a coluna `stock_declared_losses.unit_cost` e a migração `7ae5f156f43e` ficam, sem uso (a opção (a) deixou de ser possível: as migrações já estão em `origin/feat/dashboard` e na cadeia da migração de merge `f00c64f10acb`, `AGENT.md` §6.3); nenhuma migração nova e o model segue mapeando a coluna e a `CHECK` dela. A limpeza das colunas `unit_cost` e `closing_day` é pendência do fechamento da série. (2) **P2 (a):** a Perda manual cai em "Outras causas". (3) A gravação de `unit_cost`, `get_declared_loss_totals` e `declared_loss_totals` já tinham saído no merge da CAL (versão da CAL de `declared_losses.py`, `test_declared_losses_api.py` e `test_declared_loss_totals.py` removido); esta spec só criou `get_loss_totals`. (4) O caso 15 (mesmo total do `parts.losses` do ciclo) está em `tests/modules/stock_count/test_public_contract.py`, ao lado dos fechamentos que ele precisa. (5) Um estorno de linha `stock_count` ou `production` leva a categoria da original (origem copiada para o estorno no teste, e lida da original na consulta).

> Os arquivos abaixo foram conferidos em `origin/feat/count-and-label` (`f1a1ef9`, 2026-12-07). Esta spec só se implementa **depois** do merge da CAL na `feat/dashboard`.

---

## 1. Objetivo

O card de perdas do painel e a divisão por causa mostram **o que saiu do estoque como perda no ciclo**, em R$, pelo custo que a própria linha do livro gravou (decisão 2). O número tem de bater com duas outras leituras:

- a parte "perdas" do CMV do mesmo ciclo (`CycleOut.parts.losses`, Stock-Count 30 da CAL), que soma **toda linha `waste`** do ciclo;
- o atalho do card, que abre Movimentações filtrada por `waste` na mesma janela, com os estornos (decisão 4; Inventory 46 e Transactions 22).

As perdas antigas, gravadas antes da Inventory 39 da CAL só como explicação (sem linha no livro e sem custo), aparecem como **"sem valor"**, contadas à parte e fora do total (decisão 3).

## 2. Escopo

**Dentro do escopo**
- Função pública `get_loss_totals` (§6.1), só leitura, com a categoria de cada perda (§6.2).
- Duas consultas no repositório (§6.3).
- Sair o que a versão de 05/12 pôs no `inventory` e que a perda no livro torna sem uso (§6.4).

**Fora do escopo**
- Gravar, estornar ou listar perdas: Inventory 39 e 40 da CAL.
- Rota HTTP nova: o painel lê pela rota própria (Dashboard 02).
- Rótulos e cores das categorias na tela: Dashboard 08.
- A aba "Perdas declaradas" de Movimentações: saiu na CAL (Transactions 21 de lá); o atalho é por `waste` (Transactions 22).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/services/loss_totals.py` | criar | `LossCategory`, `LossCategoryTotal`, `LossTotals`, `classify_loss`, `get_loss_totals` (§5 e §6) |
| `backend/src/modules/inventory/database/repository.py` | alterar | `waste_totals(after, until)` e `unlinked_declared_losses(after, until)` (§6.3); sai `declared_loss_totals` (de 05/12) |
| `backend/src/modules/inventory/services/declared_losses.py` | alterar (merge) | Fica a versão da CAL: saem `get_declared_loss_totals`, `DeclaredLossTotals`, `CauseTotal` e a gravação de `unit_cost` de 05/12 |
| `backend/src/modules/inventory/database/model.py` | alterar | Sai `StockDeclaredLoss.unit_cost` e a `CHECK` dela, **se** a P1 for respondida com (a) |
| `backend/alembic/versions/7ae5f156f43e_inventory_add_declared_loss_unit_cost.py` | remover (P1) | Ver §6.4 e §11 |
| `backend/src/modules/inventory/public.py` | alterar | Entram `LossCategory`, `LossCategoryTotal`, `LossTotals` e `get_loss_totals`; saem `DeclaredLossTotals`, `CauseTotal` e `get_declared_loss_totals` |
| `backend/src/modules/inventory/README.md` | alterar | Linha de `services/loss_totals.py` |
| `backend/tests/test_architecture.py` | alterar | Contrato do `inventory` (caso 18) |
| `backend/tests/modules/inventory/test_loss_totals.py` | criar | Casos 1 a 17 (§10) |
| `backend/tests/modules/inventory/test_declared_loss_totals.py` | remover | Testes de `get_declared_loss_totals` (de 05/12) |
| `backend/tests/modules/inventory/test_declared_losses_api.py` | alterar (merge) | Fica a versão da CAL: os casos 1 a 12 de 05/12 (custo gravado, correção, migração) não têm mais objeto |
| `backend/tests/modules/inventory/test_declared_loss_rows.py` | remover (merge) | A CAL o apagou e esta branch o alterou em 05/12: no merge, o conflito "alterado e apagado" se resolve apagando |

Conferido em `origin/feat/count-and-label` (`f1a1ef9`):
- `StockDeclaredLoss` tem `movement_id` (FK única para `stock_movements`, nula nas antigas) e `lot_id`; não tem custo. As antigas têm os dois nulos (Inventory 39 da CAL §6.1).
- `register_declared_loss` (insumo bruto) e `register_lot_loss` (lote) gravam uma linha `waste` com `reason = CAUSE_LABELS[cause]` (`services/ledger.py`: "Estragou", "Queda ou quebra", "Contaminação", "Erro de preparo", "Outro") e a perda declarada ligada por `movement_id`.
- `post_order_loss` (OP cancelada com perda) grava a linha `waste` com `origin = production` e a referência da OP, e a perda declarada ligada.
- `post_count_discards` (etiquetas não achadas que a validação da contagem descarta) grava uma linha `waste` por etiqueta, com a referência da contagem (`origin = stock_count`) e `reason = "<causa>: <justificativa>"`, sem perda declarada.
- `discard_lot` (descarte de vencido) grava a linha `waste` sem origem, com `reason = EXPIRED_LOSS_REASON` ("Validade vencida"). A própria CAL separa o descarte da perda por esse `reason` (`count_reads.py`, `LabelExitKind`; `movements.py`, estorno recusado).
- A Perda manual de Movimentações (Inventory 40 da CAL) grava `waste` sem origem, com o motivo digitado e sem perda declarada.
- O estorno é uma linha `reversal` com `reversal_of_id`; leva a data da original, salvo quando uma contagem validada mediu o insumo depois dela, e aí é datado agora (`ledger.reversal_effective_at`, decisão 148). Só `waste` sem origem é estornável (`REVERSIBLE_TYPES`), menos o descarte de vencido; a validação estornada desfaz as linhas dela (`origin = stock_count`).
- `CyclePartsOut.losses` é `−Σ total_value` das linhas de tipo efetivo `waste` do segmento, pela data do fato, com o estorno no tipo da original (`stock_count/services/cmv.py`, `_parts_of`; `repository.cycle_ledger_totals`).
- `total_value` é `NUMERIC(14, 2)`, com o sinal da quantidade (negativo na perda).

## 4. Contrato da API

Nenhuma rota. Contrato público do módulo.

## 5. Schemas

```python
class LossCategory(StrEnum):
    """The six loss categories of the dashboard (decision 5 of 2026-12-07), in display order."""

    EXPIRED = "expired"                  # Vencido
    SPOILED = "spoiled"                  # Estragou
    COUNT_DISCARD = "count_discard"      # Descarte da contagem
    DROPPED = "dropped"                  # Queda ou quebra
    CANCELLED_ORDER = "cancelled_order"  # OP cancelada
    OTHER = "other"                      # Outras causas


@dataclass(frozen=True, slots=True)
class LossCategoryTotal:
    category: LossCategory
    value: Decimal              # R$ that left, 2 places, net of the reversals dated in the window; may be negative
    lines: int                  # waste lines of the category dated in the window (reversals not counted)
    without_value_count: int    # old declared losses of the category, with no ledger line (decision 3)


@dataclass(frozen=True, slots=True)
class LossTotals:
    total_value: Decimal        # sum of the categories' value; equals CyclePartsOut.losses of the same window
    without_value_count: int
    by_category: list[LossCategoryTotal]  # categories with lines, a value or an old loss; highest value first, then enum order
```

## 6. Especificação técnica

### 6.1. `get_loss_totals`

```python
async def get_loss_totals(
    session: AsyncSession, ctx: TenantContext, *, after: datetime, until: datetime
) -> LossTotals:
    """The losses dated in (after, until] (dashboard decision 11): the waste lines at the cost they
    recorded, by category, and the old declared losses without a line, apart (decision 3)."""
```

- **Janela** `(after, until]`, pela **data do fato** (`effective_at`) de cada linha, a mesma do ciclo (decisão 11): uma linha no instante do corte pertence ao ciclo que esse corte fecha. Para um ciclo fechado, o painel passa `cycle.start.cut_at` e `cycle.end.cut_at` (Stock-Count 33); para o ciclo em aberto (decisão 96), o `cut_at` do último fechamento e agora.
- **Valor:** para cada linha de tipo efetivo `waste` na janela (a própria linha `waste`, ou um `reversal` cuja original é `waste`), soma `−total_value`. O estorno entra na janela **da sua própria data**, com a categoria da original (§6.2): um estorno datado depois do fechamento cai no ciclo seguinte e diminui aquela categoria lá, como na conta do CMV (decisão 148 do acordo da contagem). Por isso uma categoria pode ter valor negativo num ciclo (D4).
- **Sem valor:** as `StockDeclaredLoss` com `movement_id IS NULL`, `cancelled_at IS NULL` e `occurred_at` em `(after, until]` contam em `without_value_count` da categoria delas e do total, e **não somam valor**.
- `after` e `until` precisam de fuso; sem fuso, `ValueError`. `after >= until` devolve `LossTotals(total_value=Decimal("0.00"), without_value_count=0, by_category=[])` sem consulta.
- Isola por `ctx.company_id`. Não checa papel: quem chama é o `dashboard`, só admin (padrão do contrato). Não commita.

### 6.2. Categoria (decisão 5)

Pura, testável sem banco. Para um estorno, os atributos são os da **original**.

```python
def classify_loss(*, origin: str | None, reason: str | None, cause: LossCause | None, has_reference: bool = False) -> LossCategory:
    """First rule that matches wins."""
    if origin == StockOrigin.STOCK_COUNT:
        return LossCategory.COUNT_DISCARD
    if origin == StockOrigin.PRODUCTION or has_reference:
        return LossCategory.CANCELLED_ORDER
    if reason == EXPIRED_LOSS_REASON:
        return LossCategory.EXPIRED
    if cause == LossCause.SPOILED:
        return LossCategory.SPOILED
    if cause == LossCause.DROPPED:
        return LossCategory.DROPPED
    return LossCategory.OTHER
```

| Caminho de gravação (CAL) | `origin` | `reason` | `cause` (perda ligada) | Categoria |
|---------------------------|----------|----------|------------------------|-----------|
| Descarte de etiqueta na validação da contagem (`post_count_discards`) | `stock_count` | "<causa>: <justificativa>" | — | Descarte da contagem |
| OP cancelada com perda (`post_order_loss`) | `production` | rótulo da causa | a da OP | OP cancelada |
| Descartar lote vencido (`discard_lot`) | — | "Validade vencida" | — | Vencido |
| Perda pelo insumo ou pelo lote (`register_declared_loss`, `register_lot_loss`) | — | rótulo da causa | `spoiled` · `dropped` · `contamination` · `prep_error` · `other` | Estragou · Queda ou quebra · Outras causas (as três últimas) |
| Perda manual de Movimentações (Inventory 40 da CAL) | — | o que a pessoa digitou | — | Outras causas (salvo o texto exato "Validade vencida", D3) |
| Perda antiga, sem linha (só `without_value_count`) | — | — | a da perda | pela causa; com `reference_id` (OP cancelada antiga), OP cancelada |

### 6.3. Repositório

- `waste_totals(session, *, company_id, after, until)` → linhas `(origin, is_expired, cause, value, lines)`: uma consulta em `stock_movements` com `LEFT JOIN` na original (`reversal_of_id`) e `LEFT JOIN` em `stock_declared_losses` pelo `movement_id` da linha que é `waste` (a própria ou a original). Tipo efetivo `coalesce(original.movement_type, movement_type) = 'waste'`; `origin`, `reason` e a perda vêm da original quando há; `effective_at > after AND effective_at <= until`; agrupa por `origin`, `reason = EXPIRED_LOSS_REASON` e `cause`; `value = −sum(total_value)`, `lines = count(*) FILTER (WHERE reversal_of_id IS NULL)`. Usa o índice `ix_stock_movements_company_effective`.
- `unlinked_declared_losses(session, *, company_id, after, until)` → `(cause, has_reference, count)`: as perdas sem `movement_id`, não canceladas, com `occurred_at` na janela. Usa `ix_stock_declared_losses_company_occurred`.
- O serviço classifica cada linha agrupada com `classify_loss` e soma por categoria. Duas consultas no total.

### 6.4. O que sai da versão de 05/12

- `get_declared_loss_totals`, `DeclaredLossTotals`, `CauseTotal` e `repository.declared_loss_totals`: substituídos por `get_loss_totals` (o total por `occurred_at` não bate com o livro nem com o CMV do ciclo).
- A gravação de `unit_cost` em `register_declared_loss` e `declare_losses`, e a leitura dele em `_estimated`: na CAL o valor da perda é o da linha `waste`, e `declare_losses` sai (Production 22 da CAL).
- A coluna `stock_declared_losses.unit_cost` e a migração `7ae5f156f43e`: sem leitor depois desta spec (a perda antiga fica "sem valor" pela decisão 3, não pelo custo preenchido). A remoção depende da P1.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O total é lido das linhas `waste` do livro, não das perdas declaradas | Decisão 2: a perda é a linha, com o custo dela. É também o que o CMV do ciclo soma como "perdas" e o que o atalho de Movimentações lista (decisão 4): três números iguais |
| D2 | A janela é `(after, until]` pela data do fato, com o estorno na própria data | Decisão 11 e a conta do ciclo da CAL (`cycle_ledger_totals`); a data da declaração não importa mais, porque a perda nova é sempre gravada agora (decisão 149 do acordo da contagem) |
| D3 | A categoria sai de `origin`, do `reason` do descarte e da causa da perda ligada, nessa ordem | São os únicos sinais que a CAL grava; a ordem resolve a OP cancelada (que também tem causa) e o descarte da contagem (que não tem perda ligada). Uma Perda manual com o texto exato "Validade vencida" cai em Vencido, como a CAL já a trata no estorno (Inventory 40 da CAL, Revisão 1, item 6) |
| D4 | Categoria com valor negativo aparece como veio | É o estorno de uma perda de um ciclo anterior; esconder deixaria o total diferente do CMV. A tela decide como mostrar (Dashboard 08) |
| D5 | Contaminação, erro de preparo, "outro" e a Perda manual ficam em "Outras causas" | A decisão 5 fixa seis categorias; essas são as que sobram |
| D6 | As perdas antigas contam pela `occurred_at` delas | Não têm linha no livro; é a única data que guardam |

## 8. Ajustes em outras specs

- **Inventory 29 da CAL**: a nota de revisão que a versão de 05/12 aplicou ("o valor das perdas passa a ser o custo gravado na declaração (Inventory 39)") deixa de valer: na CAL a perda tem a linha `waste`. Revisar a nota no merge.
- **Dashboard 02**: lê `get_loss_totals` no lugar de `get_declared_loss_totals`; o card "Perdas" e as perdas por causa usam as seis categorias.
- **Transactions 22**: o atalho do card abre Movimentações por `waste` na mesma janela.
- **Acordo do dashboard**, F11 e decisão 36: a coluna `unit_cost` sai (P1); o custo é o da linha `waste`.

## 9. Critérios de aceite

- [x] Para um ciclo fechado, `get_loss_totals(after=start.cut_at, until=end.cut_at).total_value` é igual a `CycleOut.parts.losses` do mesmo ciclo.
- [x] O mesmo total é a soma de `−total_value` das linhas de `GET /inventory/movements?movement_type=waste&include_reversals=true` na mesma janela (com a borda da Inventory 46).
- [x] Cada caminho de gravação da tabela da §6.2 cai na sua categoria.
- [x] O estorno diminui a categoria da original, no ciclo da data dele.
- [x] Perdas antigas sem linha contam em `without_value_count` e não somam valor.
- [x] Nada de outra empresa entra.
- [x] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes; com a P1 em (a), `alembic heads` com uma cabeça só e `alembic check` limpo.

## 10. Casos de teste

**`tests/modules/inventory/test_loss_totals.py`**

1. `classify_loss`: um caso por linha da tabela da §6.2, e a ordem das regras (OP cancelada com causa `spoiled` é OP cancelada; descarte da contagem com `reason` "Validade vencida" é Descarte da contagem).
2. Perda pelo insumo de 2 kg a R$ 8,00/kg (causa `spoiled`): Estragou com `value` 16,00 e `lines` 1.
3. Perda pelo lote com causa `dropped`: Queda ou quebra.
4. Perdas com `contamination`, `prep_error` e `other`: as três em Outras causas, somadas.
5. Descarte de lote vencido: Vencido.
6. OP cancelada com perda: OP cancelada, com o valor das linhas gravadas (sem o que faltou de saldo).
7. Validação de contagem que descarta etiquetas não achadas: Descarte da contagem; estornar a contagem na mesma janela zera a categoria.
8. Perda manual de Movimentações: Outras causas.
9. Estorno, na mesma janela, de uma perda `spoiled`: Estragou volta a 0,00 e `lines` continua 1.
10. Perda `spoiled` no ciclo 1, estornada depois de uma contagem medir o insumo (estorno datado agora, no ciclo 2): o ciclo 1 não muda; o ciclo 2 tem Estragou com `value` negativo.
11. Linha com `effective_at == after` não entra; com `effective_at == until`, entra.
12. Perda antiga (sem `movement_id`) com `occurred_at` na janela: `without_value_count` 1 na categoria da causa e no total, e `value` não muda; cancelada, não conta.
13. Perda antiga de OP cancelada (`reference_id` preenchido): `without_value_count` em OP cancelada.
14. `by_category` só traz categorias com algo, ordenadas por valor decrescente e, no empate, pela ordem do enum.
15. Ciclo fechado: `total_value` igual a `parts.losses` do `get_recent_cycles` (Stock-Count 33) para o mesmo ciclo, com perdas de todos os caminhos e um estorno.
16. `after >= until` devolve zeros sem consulta; `after` sem fuso levanta `ValueError`.
17. Empresa B com perdas não entra; duas consultas no total (contagem de statements).

**`tests/test_architecture.py`** (alterar)

18. O contrato do `inventory` exporta `LossCategory`, `LossCategoryTotal`, `LossTotals` e `get_loss_totals`, e não exporta mais `DeclaredLossTotals`, `CauseTotal` nem `get_declared_loss_totals`.

## 11. Perguntas em aberto

| # | Pergunta | Opções | Recomendação |
|---|----------|--------|--------------|
| P1 | A migração `7ae5f156f43e` (coluna `unit_cost`, de 05/12) desce de `76c98ea50f7d`, o mesmo pai da `92cabb983d32` da CAL (fechamento de ciclos); e a `7bc732d4d19a` (dia que a contagem fecha, da Stock-Count 31 invalidada) desce dela. No merge, o Alembic fica com duas cabeças. Nenhuma das duas está na `develop` nem na `main`, mas as duas já rodaram em bancos locais | (a) **remover as duas migrações** antes do merge (nada lê `unit_cost` nem `closing_day` depois das specs novas) e, nos bancos locais que as aplicaram, rodar o `downgrade` delas antes de trocar de branch; (b) manter as duas e criar uma migração de merge que, em seguida, apaga as duas colunas; (c) manter a coluna `unit_cost` sem uso e só mergear as cabeças | **(a)**: deixa o histórico igual ao da CAL e não cria coluna morta. Pede a sua confirmação, porque apaga migrações já aplicadas em banco local (AGENT.md §6.3) e o `downgrade` apaga os dados da coluna |
| P2 | Perda manual de Movimentações (motivo digitado, sem causa) cai em "Outras causas" | (a) sim; (b) classificar pelo texto digitado | **(a)**: o texto é livre; adivinhar a causa pelo texto erraria em silêncio |
