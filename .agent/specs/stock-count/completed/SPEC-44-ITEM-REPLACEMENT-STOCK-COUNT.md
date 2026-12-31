# Stock-Count 44 — Contagem, CMV e consumo na troca de unidade do insumo (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-23) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Inventory 62](../../inventory/completed/SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md), [Stock-Count 42](./SPEC-42-COST-ADJUSTMENT-CMV-STOCK-COUNT.md) |
| Bloqueia     | [Inventory 63](../../inventory/completed/SPEC-63-UNIT-CHANGE-ROUTES-INVENTORY.md) |
| Referência   | [Acordo da unidade e do custo](../../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md) decisões 33 a 35, 38 e 39 |

> **Revisão 2 (2026-12-25) — remodelagem da contagem (ADR-004):** os grupos de contagem e as rotinas não têm mais rota ([Stock-Count 53](./SPEC-53-ARCHIVE-ROUTINES-REMOVE-COUNT-GROUPS-STOCK-COUNT.md)). A troca continua passando os grupos gravados para o insumo novo, porque eles ficam como histórico. Saíram as travas de vínculo das escritas removidas (`groups.py`, `occurrences.py`); as escritas que ficaram mantêm a trava. Os testes criam o grupo direto no banco e a contagem com nome.

> **Revisão 1 (2026-12-23) — implementação:**
> 1. **Ciclos fechados antes da troca:** a resposta muda no nome, no `item_id` **e na unidade** do insumo (os do novo); nenhum valor em R$ muda. A §9 citava só o nome.
> 2. **"Já medido" (§6.2):** qualquer rodada marcada recusa, mesmo a substituída por recontagem ou a de item excluído depois.
> 3. **Correção de contagem:** recusa se **qualquer** insumo medido nela foi trocado, porque corrigir é estornar e lançar tudo de novo.
> 4. `lineage.py`: `merge_quantities` recebe também os insumos pedidos (cada um fica na sua unidade), e há mais três funções puras, `spread`, `sum_quantities` e `latest`.
> 5. O uso em fichas do relatório é lido pelo insumo mais novo: as fichas só têm ele.
> 6. As consultas da troca ficam em `database/repository/item_replacement.py`, novo; `validation.py` do repository não mudou. A leitura do consumo faz uma consulta a mais (a das ligações).

> **Revisão (2026-12-30):** o esperado das vendas do relatório segue a família do insumo, convertido na unidade do novo ([Stock-Count 60](./SPEC-60-SALES-IN-CMV-REPORT-STOCK-COUNT.md)).

---

## 1. Objetivo

Duas coisas: passar os grupos e a contagem aberta para o insumo novo, e fazer CMV, consumo e relatório tratarem o antigo e o novo como um insumo só. Sem a segunda, um CMV de R$ 250 viraria R$ 150 no ciclo da troca.

## 2. Escopo

**Dentro do escopo**
- Grupos de contagem e item ainda não medido de contagem aberta.
- Recusa da troca nos casos da §6.2.
- CMV do ciclo, consumo por ciclo e relatório da contagem somando os dois insumos.
- Estorno de contagem anterior à troca: recusa.

**Fora do escopo**
- Contagens validadas e fechamentos (ficam com o antigo).
- Tela: os nomes e a unidade vêm da API.

## 3. Arquivos afetados

Em `backend/src/modules/stock_count/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `services/item_replacement.py` | criar | O `ReplacementHandler` do módulo |
| `services/lineage.py` | criar | Junção pura por família de insumos (§6.4) |
| `services/cmv.py`, `consumption.py`, `report.py`, `write_off.py` | alterar | §6.5 a 6.7 |
| `services/reversal.py`, `errors.py` | alterar | `COUNT_ITEM_REPLACED` (§4) |
| `services/groups.py`, `services/executions/{occurrences,ad_hoc,life_cycle}.py`, `measurements.py`, `count_labels.py`, `recount.py`, `validation.py`, `closings.py`, `reversal.py` | alterar | `hold_item_references` como primeira instrução das escritas (§6.3) |
| `database/repository/report.py`, `validation.py` | alterar | Leituras com a família (`consumption_windows`, `previous_rounds`, `previous_marked_at`) |
| `public.py`, `README.md`; `backend/src/main.py` | alterar | Exporta e registra o handler |
| `backend/tests/modules/stock_count/test_item_replacement_count.py`, `test_item_replacement_cmv.py` | criar | §10 |

## 4. Contrato da API

- Estorno (`POST /executions/{id}/reversal`) ou correção de contagem que mediu insumo já substituído: `409 COUNT_ITEM_REPLACED`: "Esta contagem não pode mais ser estornada: {insumos} teve a unidade trocada depois dela. Corrija com um ajuste no insumo novo."
- Bloqueios da troca (vão para a prévia da Inventory 63):

| Código | Mensagem |
|--------|----------|
| `ITEM_IN_OPEN_COUNT` | "Este insumo já foi medido na contagem {CT-0042}. Valide ou cancele a contagem antes de trocar a unidade." |
| `ITEM_MISSING_IN_CLOSING` | "Este insumo ficou sem medição no fechamento {CT-0042}. Faça a contagem atrasada antes de trocar a unidade." |

## 5. Schemas

Nenhum campo novo no CMV nem no relatório.

## 6. Especificação técnica

### 6.1. O que passa para o novo

- **`stock_count_group_items`:** troca o `item_id`, mantém a posição, toca o `updated_at` do grupo.
- **`stock_count_items`** com situação `pending` ou `excluded` em execução não encerrada (`WORKING_STATUSES`; `OPEN_STATUSES` não inclui o rascunho): troca `item_id` e as cópias (nome, SKU, `unit`, `base_unit`), soma 1 à `version`. A rodada aberta recebe `reference_balance`, `reference_average_cost` e `ledger_marker_start` do novo.
- Posição, categoria e grupo congelado não mudam. Quem está com a tela aberta recebe o conflito de versão de sempre.

### 6.2. Quando a troca é recusada

- **Já medido:** item `counted`, ou com rodada marcada (`marked_at` preenchido), em execução não encerrada. O número contado está na unidade antiga.
- **Sem medição no último fechamento:** linha de `stock_count_closing_items` com `measured_by_execution_id` nulo num fechamento que ainda aceita contagem atrasada (`_check_closing_allows_late`). A contagem atrasada gravaria no insumo travado.

Contagem atrasada aberta com o insumo pendente cai no segundo caso.

### 6.3. Trava de vínculos

Primeira instrução de toda escrita que lê ou grava item: criar e editar grupo; iniciar ocorrência; criar, editar, iniciar e cancelar avulsa; salvar medição e etiqueta; excluir e devolver item; pedir recontagem; validar; corrigir; estornar; criar contagem atrasada. Rotina só aponta para grupo: fica de fora.

### 6.4. `services/lineage.py`

```python
def merge_cycle_totals(rows: Sequence[CycleLedgerTotal], lineage: ItemLineage) -> list[CycleLedgerTotal]:
    """Every row under the newest item of its family, without the unit_change lines (they sum zero)."""

def merge_scope(scope: Mapping[UUID, set[UUID]], lineage: ItemLineage) -> dict[UUID, set[UUID]]: ...

def merge_quantities(totals, lineage) -> dict[UUID, list[LedgerTotal]]:
    """Quantities of an older item in the base unit of the newest one, by the exact ratio."""
```

Funções puras. Empresa sem troca: a ligação vem vazia e as funções devolvem a entrada.

### 6.5. CMV do ciclo

- `_build` aplica `merge_cycle_totals` e `merge_scope` antes de `build_cycles`. `build_cycles` não muda.
- **Ciclo já fechado:** o escopo tinha o antigo e o livro dele não muda, então o valor é o mesmo. Só o nome mostrado passa a ser o atual.
- **Ciclo da troca:** abertura do antigo + compras dos dois − fechamento do novo.
- `unit_change` entra em `_NOT_PARTS` e em `_NOT_CONSUMED`, como segunda defesa.
- **Revisões do ciclo (`_changed_revisions`):** o marcador vale para a família inteira, porque `entry_number` é uma sequência única do banco. A leitura "como a validação viu" pede todos os insumos da família com o mesmo limite. Linha `unit_change` nunca é "a última mudança".

### 6.6. Consumo (Sugestão de Compras)

`consumption_windows` agrupa pelo insumo mais novo da família, e o livro da janela soma a família em unidades do novo. A resposta vem com a chave do novo. Resultado: a sugestão continua funcionando no dia seguinte à troca, sem esperar duas contagens novas.

### 6.7. Relatório e avisos da validação

- `previous_rounds` e `previous_marked_at` procuram a contagem anterior na família: a primeira contagem do novo tem a última do antigo como início da janela.
- Livro (`get_item_ledger_totals`) e estimativa das ordens (`get_item_estimates`) são lidos para a família e somados na unidade do novo.
- Relatório de contagem **anterior** à troca continua igual: a janela dele termina antes, e a unidade é a cópia gravada.
- `reversal.reverse` usa a mesma busca para devolver o `last_counted_at` do novo ao da última contagem do antigo.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Somar na leitura, não regravar fechamentos | O fechamento é histórico |
| D2 | Somar pelo insumo mais novo | É o que a pessoa vê no estoque |
| D3 | Item medido recusa em vez de converter | O número foi contado em kg; converter mudaria o que a pessoa assinou |

## 8. Ajustes em outras specs

Notas de revisão na [Stock-Count 17](./SPEC-17-REVERSE-STOCK-COUNT.md) (recusa nova), [29](./SPEC-29-CLOSING-CYCLES-STOCK-COUNT.md) (família no ciclo) e [39](./SPEC-39-CONSUMPTION-READ-STOCK-COUNT.md) (família no consumo).

## 9. Critérios de aceite

- [x] CMV do ciclo com e sem a troca é o mesmo, ao centavo.
- [x] Todos os ciclos fechados antes da troca devolvem os mesmos números de antes, comparando a resposta inteira da rota, menos o nome do insumo.
- [x] A Sugestão de Compras do insumo novo aparece logo depois da troca.
- [x] `TEST_DB=local uv run pytest tests/modules/stock_count` verde.

## 10. Casos de teste

`test_item_replacement_count.py`

| # | Caso | Esperado |
|---|------|----------|
| 1 | Grupo com o insumo na 3ª posição | Novo na 3ª posição |
| 2 | Contagem em rascunho e em andamento, item pendente | Item do novo em `un`; medir e validar funciona |
| 3 | Contagem completa em andamento, item pendente | Continua cobrindo o CMV e fecha o ciclo |
| 4 | Item excluído em contagem aberta | Passa para o novo |
| 5 | Item contado; item com rodada marcada | `ITEM_IN_OPEN_COUNT` |
| 6 | Sem medição no último fechamento; e num fechamento que já não aceita atrasada | `ITEM_MISSING_IN_CLOSING`; permitido |
| 7 | Estornar e corrigir contagem anterior à troca | `409 COUNT_ITEM_REPLACED`; nada gravado |
| 8 | Contar o novo e estornar essa contagem | Volta o saldo e o `last_counted_at` do antigo |
| 9 | Grupo e contagem de outra empresa | Não mudam |
| 10 | Cada escrita da §6.3 | Trava compartilhada antes de tudo |

`test_item_replacement_cmv.py`

| # | Caso | Esperado |
|---|------|----------|
| 11 | Ciclo com a troca no meio (R$ 500 de abertura, R$ 250 de fechamento) | CMV R$ 250 (sem a junção: R$ 150) |
| 12 | Ciclos fechados antes | Resposta idêntica, salvo o nome |
| 13 | Compra antes e depois da troca no mesmo ciclo | As duas em `entries_value` |
| 14 | Duas trocas no mesmo ciclo | CMV igual ao sem troca |
| 15 | Compra com data de um ciclo fechado, lançada no novo | Entra como revisão do ciclo, igual a hoje |
| 16 | Ciclo com a troca e sem mudança depois da validação | Nenhuma revisão |
| 17 | Compensação de estorno (Transactions 25) e troca no mesmo ciclo | CMV igual; "Ajuste de custo" com os dois |
| 18 | Consumo: duas contagens do antigo; uma do antigo e uma do novo | Consumo em `un` com a chave do novo |
| 19 | Relatório da primeira contagem do novo | Janela desde a última do antigo; compras, perdas e ordens dos dois somadas |
| 20 | 300 livros aleatórios, com e sem troca numa posição qualquer (sem saída fracionada) | CMV de todos os ciclos igual, ao centavo |
