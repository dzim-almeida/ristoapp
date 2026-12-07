# Inventory 38 — Posição valorizada do estoque numa data

> **Removida pela decisão 81 (2026-12-07).** Não implementar nem reaproveitar. Motivo: pela ADR-003 do `stock-count` o período do painel é o ciclo fechado, e cada ciclo termina num fechamento; o estoque no fim é o `closing_value` (S1) do ciclo, que o contrato de ciclo da contagem já devolve (Stock-Count 33). A posição valorizada num instante qualquer perdeu o uso (o P5 do acordo do dashboard fechou com a decisão 81). Sem número novo no mapa da decisão 91: o 38 é da Inventory 38 da `feat/count-and-label` (`LABEL-READING-TOTAL`), e este arquivo fica só como registro. O código de 05/12 (`1e2f7d84`) sai no merge com a CAL, salvo se outra leitura o usar (decisão 92; P19 do acordo).

> **Revisão 1 (2026-12-07):** substituída. Pela ADR-003 da `feat/count-and-label` (06/12), o estoque no fim do período é o `closing_value` (S1) do ciclo, e o painel não usa posição por instante. Ver acordo do dashboard, decisões 81 e 91. O código de 05/12 fica até a revisão do merge com a CAL (pendência P19).

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-05) — removida do plano em 2026-12-07 (decisão 81) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 37 e a `feat/count-and-label` na `develop` (Inventory 28: `effective_at` em toda linha do livro) |
| Bloqueia     | Dashboard 02 |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 3, 4, 10, 37 e 40; ponto pendente P5; fato F18 |

> **Revisão 1 (2026-12-05) — implementação:** a decisão 76 do acordo vale aqui como na Inventory 37 (código conferido na `feat/dashboard`). Fora da lista: `.agent/rules/backend-architecture.md` §4 (contrato do `inventory`), documentação do contrato.

---

## 1. Objetivo

O card "Estoque no fim do período" mostra quanto valia o estoque no corte final do período, e a comparação mostra quanto valia no corte do período anterior. O `inventory` só sabe dizer o saldo e o valor **de agora**. Esta spec cria a leitura pública do valor do estoque **numa data do passado**, calculada do livro-razão pela data do fato.

## 2. Escopo

**Dentro do escopo**
- Função pública `get_stock_position_at` (§6), só leitura.
- Consulta nova no repositório (`position_at_rows`).

**Fora do escopo**
- Compras recebidas e maiores compras do período: **não precisam de contrato novo**. O `get_period_ledger_totals` (Stock-Count 18) já devolve, por insumo, as linhas do tipo `purchase` com data do fato em `(start, end]`, com o estorno separado e com o próprio sinal. O módulo `dashboard` soma e ordena (Dashboard 02 e 06); nome, unidade e categoria vêm de `get_stock_items`. Isto corrige a §5 do acordo, que previa uma leitura nova aqui.
- Valor por categoria de hoje: Inventory 37.
- Gravar a posição de cada corte (cache): só se a medição mostrar necessidade (D5).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/services/position_reads.py` | alterar | `PositionAt` e `get_stock_position_at` (arquivo criado pela Inventory 37) |
| `backend/src/modules/inventory/database/repository.py` | alterar | `position_at_rows` (§6.2) |
| `backend/src/modules/inventory/public.py` | alterar | Exportar `PositionAt` e `get_stock_position_at` |
| `backend/tests/test_architecture.py` | alterar | Aceitar as duas entradas no contrato do `inventory` |
| `backend/tests/modules/inventory/test_position_reads.py` | alterar | Casos da §10 |

Conferido no código de `origin/feat/count-and-label` (2026-12-03):
- Toda linha do livro tem `effective_at`, e o índice `ix_stock_movements_company_effective` (`company_id`, `effective_at`) existe. `quantity` é assinada na unidade base e `total_value`, `average_cost_after` e `balance_after` ficam na própria linha.
- O estorno copia o `effective_at` da original (Inventory 28/29), então um par original + estorno some do saldo na mesma data.
- `balance_after` é o saldo **na ordem do livro** (`entry_number`), não na ordem da data do fato; por isso a posição numa data **soma `quantity`** e não lê `balance_after` (D1).
- `stock_value(balance, cost)` (`valuation.py`) arredonda a centavos e devolve `0.00` sem custo ou sem saldo positivo.

## 4. Contrato da API

Nenhuma rota. Contrato público do módulo (`public.py`).

## 5. Schemas

```python
@dataclass(frozen=True, slots=True)
class PositionAt:
    at: datetime                # the instant asked, as given
    total_value: Decimal        # R$, 2 places
    items_with_balance: int     # items whose balance at `at` is above zero
    items_without_cost: int     # of those, the ones with no average cost at `at`
```

## 6. Especificação técnica

### 6.1. `get_stock_position_at`

```python
async def get_stock_position_at(session: AsyncSession, ctx: TenantContext, *, at: datetime) -> PositionAt: ...
```

- `at` precisa ter fuso (`tzinfo`); sem fuso levanta `ValueError` (erro de programação).
- Para cada insumo da empresa, de qualquer tipo, ativo ou inativo:
  - **saldo** = soma de `quantity` das linhas com `effective_at <= at`;
  - **custo** = `average_cost_after` da última linha com `effective_at <= at`, na ordem (`effective_at`, `entry_number`) decrescente.
- Saldo menor ou igual a zero não entra. O valor do insumo é `stock_value(saldo, custo)`; `total_value` é a soma deles, em R$ com 2 casas.
- Insumo com saldo positivo e custo `None` vale `0.00` e conta em `items_without_cost`.
- `at` no futuro não é erro: devolve a posição com todas as linhas já gravadas.

### 6.2. Repositório

`position_at_rows(session, *, company_id, at)` devolve `(item_id, balance, average_cost)` dos insumos com saldo positivo em `at`, em **uma consulta**: um agregado `SUM(quantity)` por insumo com `effective_at <= at`, junto de `DISTINCT ON (item_id)` ordenado por `effective_at DESC, entry_number DESC` para o custo. A conta do valor fica no serviço, para o arredondamento ser o de `stock_value`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O saldo numa data soma `quantity` pela data do fato, não lê `balance_after` | `balance_after` segue a ordem de gravação; uma compra lançada hoje com recebimento em 20/11 pertence ao saldo de 25/11 |
| D2 | O custo é o da última linha pela data do fato | É o custo médio que valia naquela data. O livro calcula a média na ordem de gravação, então uma linha de data antiga gravada depois pode diferir em centavos do custo da época: aceito, a tela mostra o valor como "estimado" só nos períodos que o selo já marca (decisão 40) |
| D3 | Linha gravada depois do corte, mas com data do fato até o corte, entra na posição | A posição é "como sabemos hoje"; é o mesmo critério do CMV, que também usa a data do fato (decisão 130 da contagem) |
| D4 | Entram insumos ativos, inativos e semi-preparados | Mesma base do total de hoje (Inventory 37 D1): o valor de hoje e o do corte são comparáveis |
| D5 | Sem cache nem tabela de posições gravadas | Uma consulta com o índice `company_id + effective_at` basta para o tamanho de hoje; medir depois do uso real e só então gravar o corte |

## 8. Ajustes em outras specs

- Acordo do dashboard, §5: a Inventory 38 passa a conter só a posição numa data, e as compras do período saem do `get_period_ledger_totals` (acordo atualizado junto desta spec).

## 9. Critérios de aceite

- [x] `get_stock_position_at` com `at` agora devolve o mesmo `total_value` de `get_stock_position` (Inventory 37).
- [x] Numa data anterior a uma compra, a compra não entra; numa data posterior, entra.
- [x] Compra com recebimento retroativo entra na posição das datas depois do recebimento, mesmo gravada depois.
- [x] Par original + estorno com a mesma data do fato não deixa saldo nem valor.
- [x] Insumo com saldo e sem custo na data vale `0.00` e conta em `items_without_cost`.
- [x] Nada de outra empresa entra.
- [x] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/inventory/test_position_reads.py`**

1. `at` = agora: `total_value` é igual ao de `get_stock_position` e ao `total_stock_value` do resumo.
2. Compra de R$ 100 em 20/11 (`effective_at`): a posição de 19/11 não tem a compra; a de 20/11 e a de 25/11 têm.
3. Duas compras do mesmo insumo com custos diferentes: o custo da posição de uma data entre elas é o médio da primeira; depois da segunda, o da segunda linha.
4. Compra gravada hoje com `received_at` de 20/11: entra na posição de 25/11 (D1, D3).
5. Saída (leitura de etiqueta) em 22/11: a posição de 21/11 tem o saldo cheio e a de 22/11 em diante tem o saldo reduzido.
6. Compra e estorno com a mesma data do fato: a posição de qualquer data depois deles é igual à de antes.
7. Insumo com saldo zero na data não conta em `items_with_balance`.
8. Insumo com saldo e sem custo na data: `items_without_cost` sobe e o valor dele é `0.00`.
9. Insumo inativo e semi-preparado com saldo entram (D4).
10. Saldo que ficaria negativo por linhas de datas fora de ordem não entra nem reduz o total.
11. `at` sem fuso levanta `ValueError`.
12. `at` no futuro devolve a posição atual (sem erro).
13. Empresa B com saldo não aparece na posição da empresa A.
14. Uma consulta SQL só, independentemente do número de insumos (contagem de statements).

**`tests/test_architecture.py`** (alterar)

15. O contrato do `inventory` aceita `PositionAt` e `get_stock_position_at`.
