# Inventory 39 — Custo gravado na perda declarada e total por causa

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-05) |
| Camada       | Backend (FastAPI) com migração |
| Dependências | Inventory 29 e 35 (perda declarada e leitura da aba), na `feat/count-and-label` que entra na `develop` (acordo do dashboard, decisão 38) |
| Bloqueia     | Dashboard 02 |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 3, 9, 32 e 36; fato F11; [Inventory 29](../README.md) revista por esta spec (§8) |

> **Revisão 1 (2026-12-05) — implementação:** (1) decisão 76: a série roda sobre a `feat/dashboard`; a nota da §8 na Inventory 29 entrou agora (Revisão 5 dela) e o F11 do acordo foi atualizado. (2) Migração `7ae5f156f43e` (parte do head `76c98ea50f7d`): `upgrade head` e `alembic check` limpos no Postgres local; **`downgrade -1` não verificado** (precisa da confirmação do usuário). O caso 12 roda o `BACKFILL` da migração no banco de testes; a descida fica fora do teste. (3) `declare_losses` passa a validar todas as linhas antes de gravar a primeira (a leitura única dos custos pede isso); o resultado para quem chama é o mesmo. (4) A soma por causa arredonda cada perda no SQL (`ROUND`, meio para cima em valor positivo, como `round_half_up`). Fora da lista: `.agent/rules/backend-architecture.md` §4 (contrato) e `.agent/docs/dashboard/ACORDO.md` (F11), docs; a Inventory 29 (nota de revisão), pedida pela §8.

> A Inventory 29 e a 35 vivem em `origin/feat/count-and-label` e ainda não estão nesta branch. Os caminhos de código abaixo foram conferidos lá (2026-12-03).

---

## 1. Objetivo

Hoje a lista da aba "Perdas declaradas" mostra o valor de cada perda **pelo custo médio de agora**: se o custo muda, o valor de uma perda antiga muda também. O painel precisa de um número estável para o card e para a divisão por causa. A perda declarada passa a **gravar o custo por unidade no momento da declaração** (decisão 36), e o `inventory` ganha a leitura do total e da divisão por causa num período.

## 2. Escopo

**Dentro do escopo**
- Coluna `unit_cost` na tabela das perdas declaradas, com migração e preenchimento das linhas existentes.
- Gravar o custo nas duas portas de entrada (`register_declared_loss` e `declare_losses`), manter o custo na correção e passar o valor das leituras a ler o custo gravado.
- Função pública `get_declared_loss_totals` (total, divisão por causa e quantas perdas estão sem valor).

**Fora do escopo**
- Rota HTTP nova: a aba continua lendo pelas rotas da Stock-Count 27 e o painel, pelo `dashboard`.
- Mudar a estimativa do relatório de contagem (`losses_value` da Stock-Count 18), que tem custo próprio, no marco da janela.
- Histórico de correções da gaveta H05 (já adiado, Inventory 35).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/database/model.py` | alterar | `StockDeclaredLoss.unit_cost` |
| `backend/alembic/versions/<rev>_inventory_add_declared_loss_unit_cost.py` | criar | Coluna e preenchimento (§6.1). Parte do head da `develop` depois do merge (`uv run alembic heads`) |
| `backend/src/modules/inventory/services/declared_losses.py` | alterar | Gravar o custo, manter na correção, `_estimated` lê o custo gravado, `get_declared_loss_totals` (§6.2 a §6.4) |
| `backend/src/modules/inventory/database/repository.py` | alterar | `declared_loss_totals` (§6.5) |
| `backend/src/modules/inventory/schemas/declared_losses.py` | alterar | Só o comentário de `estimated_value` (o campo e o formato não mudam) |
| `backend/src/modules/inventory/public.py` | alterar | Exportar `DeclaredLossTotals`, `CauseTotal` e `get_declared_loss_totals` |
| `backend/tests/test_architecture.py` | alterar | Aceitar as três entradas no contrato do `inventory` |
| `backend/tests/modules/inventory/test_declared_losses_api.py`, `test_declared_loss_rows.py` | alterar | Casos 1 a 12 (§10) |
| `backend/tests/modules/inventory/test_declared_loss_totals.py` | criar | Casos 13 a 22 (§10) |

Conferido no código (2026-12-03):
- `StockDeclaredLoss` tem `quantity` (base), `input_quantity`, `input_unit`, `cause`, `occurred_at`, `cancelled_at` e **não tem custo** (`model.py`, linha 643).
- `_estimated(loss, cost)` calcula `round_half_up(quantity × cost, MONEY_PLACES)` e `None` sem custo; `_averages` lê o custo médio **de agora** com `get_latest_markers`. É chamado por `_outs` (rota) e por `list_declared_loss_rows` (aba da Stock-Count 27, que soma `open_value`).
- `declare_losses` (Production cancelando com perda) e `register_declared_loss` são as duas únicas portas de criação (`grep add_declared_loss` em `src/`).
- Os testes que declaram **depois** de definir o custo (`test_estimated_value`, `test_who_sees_values`, `test_declared_losses_view_api.py`) continuam verdes; quem muda o custo depois de declarar passa a ver o valor antigo (caso 9).

## 4. Contrato da API

Nenhuma rota nova nem formato novo. As respostas que já trazem `estimated_value` (`GET /inventory/declared-losses` para o admin, e as rotas da aba na Stock-Count 27) passam a devolver o **custo gravado**. Nada que a tela lê muda de nome ou de tipo (`api-contract` §7).

## 5. Schemas

```python
@dataclass(frozen=True, slots=True)
class CauseTotal:
    cause: LossCause
    value: Decimal             # R$, 2 places: only the declarations with a cost
    count: int                 # every valid declaration of the cause
    without_value_count: int   # of those, the ones with no recorded cost

@dataclass(frozen=True, slots=True)
class DeclaredLossTotals:
    total_value: Decimal       # R$, 2 places
    count: int
    without_value_count: int
    by_cause: list[CauseTotal]  # causes with count > 0, highest value first, then the enum order
```

## 6. Especificação técnica

### 6.1. Migração e modelo

- `stock_declared_losses.unit_cost NUMERIC(20, 8) NULL`: custo médio por **unidade base** do insumo no momento da declaração (a mesma precisão de `average_cost_after`). `CHECK (unit_cost IS NULL OR unit_cost >= 0)`.
- **Preenchimento (D3):** cada linha que já existe recebe o custo **do momento em que foi gravada**: o `average_cost_after` da última linha do livro do insumo com `created_at <= created_at` da perda (`ORDER BY entry_number DESC LIMIT 1`). Insumo sem linha até ali, ou sem custo nela, fica `NULL` (sem valor).
- `downgrade`: `DROP COLUMN unit_cost`. Não perde mais do que o próprio custo gravado.

### 6.2. Gravar o custo (decisão 36)

- `register_declared_loss`: depois de travar o insumo (`lock_item`, já feito), lê o custo médio atual com `repository.get_latest_markers` e grava em `unit_cost`. Sem custo, `None`.
- `declare_losses` (cancelar OP com perda): uma única leitura em lote de `get_latest_markers` para todos os insumos das linhas; cada perda grava o custo do seu insumo.
- Declaração **retroativa** (`occurred_at` no passado) grava o custo **do momento em que é declarada**, não o do dia do fato: é o que a decisão 36 diz ("no momento da declaração"), e é o custo que o restaurante conhece.

### 6.3. Corrigir

`update_declared_loss` não toca em `unit_cost`: corrigir quantidade ou unidade recalcula o total com o **mesmo custo**; corrigir a data ou a causa também mantém. Insumo que estava sem custo continua sem valor (o caminho é cancelar e declarar de novo, decisão 36).

### 6.4. Ler

- `_estimated(loss)` passa a ser `round_half_up(loss.quantity * loss.unit_cost, MONEY_PLACES)` ou `None` quando `unit_cost` é `None`. `_averages` e a consulta de custo de agora saem de `_outs` e de `list_declared_loss_rows`: uma consulta a menos por página.
- O campo continua se chamando `estimated_value` (renomear quebraria o contrato). O comentário passa a dizer "no custo gravado na declaração".

### 6.5. `get_declared_loss_totals`

```python
async def get_declared_loss_totals(
    session: AsyncSession, ctx: TenantContext, *, start: datetime, end: datetime
) -> DeclaredLossTotals: ...
```

- Perdas **não canceladas** com `occurred_at` em `[start, end)` (o mesmo intervalo da aba, `occurred_from` inclusivo e `occurred_to` exclusivo, para o card e a lista do atalho baterem, decisão 32).
- `value` de cada perda é `round_half_up(quantity × unit_cost, MONEY_PLACES)`; perda com `unit_cost` `None` conta em `without_value_count` e não soma valor.
- Uma consulta agrupada por causa (`declared_loss_totals`), usando o índice `ix_stock_declared_losses_company_occurred`. A soma em R$ fica por perda, para o arredondamento ser o mesmo da lista.
- `start` e `end` precisam de fuso; sem fuso levanta `ValueError`. `start >= end` devolve zeros.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O custo gravado é o do momento da declaração, mesmo em declaração retroativa | Decisão 36 do acordo; é o custo que quem declarou conhecia |
| D2 | Corrigir não recalcula o custo | Decisão 36: "recalcula o total com o mesmo custo". Custo errado: cancelar e declarar de novo |
| D3 | O preenchimento das linhas antigas usa o custo do momento em que cada perda foi gravada, tirado do livro | Decisão 36, confirmada pelo usuário em 2026-12-05: o custo é o da hora da gravação, também para o que já existe |
| D4 | O nome `estimated_value` fica | Renomear campo publicado quebra o contrato (`api-contract` §7); a diferença é só de origem |
| D5 | O total conta perdas pela data do fato (`occurred_at`) e não pela data da declaração | É o filtro da aba e da decisão 32; uma perda declarada hoje de ontem entra no dia de ontem |
| D6 | Causas sem perda no período ficam fora de `by_cause` | O gráfico por causa mostra só o que aconteceu; o total vem em `total_value` |
| D7 | Descarte de lote de semi-preparado fica fora | Perda declarada é só de insumo bruto (`DECLARED_LOSS_RAW_ONLY`, Inventory 29) e o acordo (decisão 9) já exclui o descarte |

## 8. Ajustes em outras specs

- **Inventory 29**, nota de revisão a aplicar quando a série entrar na `develop`: "o valor das perdas passa a ser o custo gravado na declaração (Inventory 39), no lugar da estimativa pelo custo médio de agora".
- **Stock-Count 27** (aba "Perdas declaradas"): o `open_value` e o `estimated_value` herdam o custo gravado sem mudar de forma. Nenhuma alteração no código dela.
- O acordo do dashboard, fato F11, passa a dizer que a coluna existe depois desta spec.

## 9. Critérios de aceite

- [x] Declarar uma perda grava `unit_cost` com o custo médio do momento; sem custo, grava `NULL`.
- [x] Mudar o custo do insumo depois não muda o valor de uma perda já declarada.
- [x] As perdas que já existiam recebem o custo do momento em que foram gravadas, não o de hoje.
- [x] Corrigir a quantidade ou a unidade recalcula o valor com o mesmo custo.
- [x] Perda criada ao cancelar OP com perda também grava o custo.
- [x] `get_declared_loss_totals` soma só perdas não canceladas do período, separa por causa e conta as sem valor.
- [x] A lista, o `open_value` da aba e o total do card dão o mesmo valor para o mesmo período.
- [x] `alembic upgrade head` e `alembic check` passam no banco local; o `downgrade -1` (só com a sua confirmação) ficou **não verificado**.
- [x] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`test_declared_losses_api.py` e `test_declared_loss_rows.py`** (alterar)

1. Declarar 2 kg de um insumo a R$ 8,00/kg: `estimated_value` do admin é `16.00`.
2. Declarar um insumo sem custo: `estimated_value` é `null`.
3. Mudar o custo do insumo (nova compra) depois de declarar: o valor da perda antiga **não muda**.
4. Corrigir a quantidade de 2 kg para 3 kg: o valor passa a `24.00` com o mesmo custo de R$ 8,00.
5. Corrigir a unidade (kg para g) mantém o custo por unidade base: 500 g valem `4.00`.
6. Corrigir a causa e a data não mexem em `unit_cost`.
7. Insumo sem custo na declaração: depois de entrar uma compra, a perda **continua** sem valor.
8. Declaração retroativa (3 dias atrás) grava o custo de hoje.
9. `list_declared_loss_rows` e a rota entregam o mesmo valor, e não consultam o custo de agora (contagem de statements da página não passa de antes menos uma).
10. `declare_losses` (cancelar OP com perda) grava o custo de cada insumo em uma só leitura de marcadores.
11. O estoquista e o cozinheiro continuam sem `estimated_value`.
12. Migração: uma perda gravada entre duas compras de custos diferentes recebe o custo da primeira; uma gravada antes de qualquer linha com custo fica `NULL`; a descida remove a coluna.

**`test_declared_loss_totals.py`**

13. Duas perdas da mesma causa no período: `value` soma os dois valores, `count` é 2.
14. Perdas de causas diferentes saem em `by_cause` ordenadas por valor decrescente; empate pela ordem do enum.
15. Perda cancelada não entra.
16. Perda sem custo: `without_value_count` sobe, `value` não, e a `CauseTotal` correspondente também conta.
17. Perda em `occurred_at == start` entra; em `occurred_at == end` não.
18. Causa sem perda não aparece em `by_cause`.
19. O `total_value` é igual à soma de `estimated_value` das linhas de `list_declared_loss_rows` com os mesmos filtros de período.
20. Perda de outra empresa não entra.
21. `start >= end` devolve `total_value=0`, `count=0` e `by_cause=[]`; `start` sem fuso levanta `ValueError`.
22. Perda de OP cancelada (com `reference_code`) entra no total e na causa dela.

**`tests/test_architecture.py`** (alterar)

23. O contrato do `inventory` aceita `DeclaredLossTotals`, `CauseTotal` e `get_declared_loss_totals`.
