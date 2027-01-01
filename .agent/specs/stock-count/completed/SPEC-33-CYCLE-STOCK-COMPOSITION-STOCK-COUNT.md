# Stock-Count 33 — Estoque do ciclo e composição do CMV no contrato do ciclo

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-13); aprovada pelo usuário em 2026-12-13 |
| Camada       | Backend (FastAPI) |
| Dependências | Stock-Count 30 (CMV por ciclo, `CycleOut`), concluída |
| Bloqueia     | Stock-Count 34 (cartão "CMV do ciclo" com os anéis) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 85, 117, 146 e 147; [ADR-003](../../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.2 e §3; [Stock-Count 30](./SPEC-30-CYCLE-CMV-REPORT-STOCK-COUNT.md) §5 e §6; Figma G01i-1 (`2064:1373`) em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md); decisão do usuário de 2026-12-13: **todos os dados do cartão vêm do backend** (resposta à Q1 da Stock-Count 34) |

> **Revisão (2026-12-30):** a composição ganha `sales`, o esperado das vendas, que sai do não explicado ([Stock-Count 60](./SPEC-60-SALES-IN-CMV-REPORT-STOCK-COUNT.md)).

> **Revisão (2026-12-31), Stock-Count 72:** em `composition`, `production` desconta o preparo usado em outro preparo, e `unexplained` o recebe de volta. O total não muda.

## 1. Objetivo

Acrescentar ao ciclo fechado (`CycleOut`) os valores que o cartão "CMV do ciclo" do frame G01i-1 novo mostra e que a API ainda não entrega prontos: (1) **estoque do ciclo** = saldo inicial + compras (R$ 1.007,70 no frame); (2) **CMV sobre o estoque do ciclo**, o percentual da frase "CMV: 77,0% do estoque do ciclo."; (3) **composição do CMV**: Não explicado, Produção, Ajustes, Perdas, Outros e Sobras, com soma igual ao CMV. Assim a tela não calcula valor nenhum: só desenha.

## 2. Escopo

**Dentro:** três campos novos em `CycleOut`: `stock_value`, `stock_cmv_percent` e `composition` (`CycleCompositionOut`, schema novo); cálculo em `services/cmv.py`, numa função pura testável; os campos aparecem em toda resposta que usa `CycleOut`: `GET /stock-count/cmv`, `GET /stock-count/cmv/cycles/{execution_id}` (`CycleDetailOut` herda) e `GET /stock-count/executions/{id}/report` (`cycle`).

**Fora:** `parts` (`CyclePartsOut`) e `CycleItemOut` (não mudam; a composição por insumo não é pedida pela tela); vendas na composição (módulo suspenso, decisão 147, sem regra para o valor; a tela mostra "–" fixo, Stock-Count 34; nenhum campo de vendas novo); qual parte vira fatia e qual fica abaixo do divisor (regra de desenho, 34 Q2-A, pelo sinal dos valores entregues); frontend (schema zod e tela na 34).

## 3. Arquivos afetados

Conferidos no código em 2026-12-13.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/schemas/cmv.py` | alterar | `CycleCompositionOut` (novo) e três campos em `CycleOut` (§5) |
| `backend/src/modules/stock_count/services/cmv.py` | alterar | `Parts.unexplained`, `stock_cmv_percent()`, `_composition_out()` e os campos no `CycleOut` de `_cycle_outs` (§6) |
| `backend/tests/modules/stock_count/test_cmv_cycles_api.py` | alterar | casos 1 a 5 (§10) |
| `backend/tests/modules/stock_count/test_report_cycle.py` | alterar | caso 6 |
| `backend/tests/modules/stock_count/test_cycles_properties.py` | alterar | caso 7 (propriedade da composição) |
| `backend/tests/modules/stock_count/test_cycle_stock_percent.py` | criar | casos 8 a 11 (unitários de `stock_cmv_percent`; nome único em `tests/`) |
| `backend/src/modules/stock_count/README.md` | sem mudança | nenhum arquivo novo no primeiro nível |

`CycleOut` é importado só em `schemas/report.py` (campo `cycle`) e `services/cmv.py`; `CycleDetailOut(CycleOut)` é montado com `CycleDetailOut(**out.model_dump(), items=...)` (`get_cycle`) e herda os campos; `Parts` é usado em `services/cmv.py` e `test_cycles_properties.py`. **Testes existentes que a mudança quebra:** nenhum (o único `set(row) == {...}` é o de `incomplete`, `test_cmv_cycles_api.py`, que não muda; `test_the_report_of_a_closing_has_its_cycle` compara o ciclo do relatório com o de `GET /cmv`, e os dois ganham os mesmos campos).

## 4. Contrato da API

Mudança **aditiva**, aprovada em 2026-12-13 ("todos os dados devem vir do backend"). Rotas, papéis (só admin), status e erros não mudam. Exemplo do ciclo do frame (valores fictícios; os demais campos de `CycleOut` seguem): `total "775.70"`, `opening_value "927.70"`, `entries_value "80.00"`, `closing_value "232.00"`, `stock_value "1007.70"`, `stock_cmv_percent "77.0"`, `composition` = `{unexplained "678.70", production "81.80", adjustments "12.00", losses "3.20", others "0.00", surpluses "0.00"}`, `parts` = `{raw_counted "755.50", semi_produced "76.80", semi_out "81.80", losses "3.20", surpluses "0.00", adjustments "12.00", others "0.00"}`.

## 5. Schemas

`backend/src/modules/stock_count/schemas/cmv.py`:

- `CycleCompositionOut` (o CMV de um ciclo fechado como o cartão do relatório o mostra; unexplained + production + adjustments + losses + others − surpluses = total): `unexplained` (raw_counted − semi_produced: bruto que saiu e não virou semi), `production` (`semi_out`: o semi que saiu, lido e sem leitura), `adjustments` (`stock_adjustment`, Inventory 40), `losses` (toda linha `waste`), `others` (`production_use` à mão, `sale_consumption` do histórico), `surpluses` (sobras da contagem: reduzem o CMV).
- `CycleOut` ganha, depois de `closing_value` e antes de `partial_counts`: `stock_value` (`opening_value + entries_value`: o estoque do ciclo), `stock_cmv_percent` (`total / stock_value × 100`, uma casa, `ROUND_HALF_UP`; `None` quando `stock_value <= 0`) e `composition` (`CycleCompositionOut`).

## 6. Especificação técnica

### 6.1. `Parts.unexplained`

Propriedade: `raw_counted − semi_produced`. Bruto que saiu do estoque e não virou semi (decisão 85); com vendas desligadas (147) inclui também o uso direto em pratos (COMO-FUNCIONA); nunca chamado de furto (decisão 117).

### 6.2. `stock_cmv_percent(total, stock_value)`

Função pura do módulo (pública no pacote, usada pelos testes unitários): o CMV sobre o estoque do ciclo (saldo inicial + compras), nunca sobre o saldo inicial só. `stock_value <= 0` → `None`; senão `(total / stock_value × HUNDRED).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)`. Uma casa, como a frase do frame ("77,0%"), e a meia para cima, como o `cmv_percent` (CHANGELOG 2026-12-10). CMV negativo (sobra maior que o consumo) devolve percentual negativo; CMV maior que o estoque do ciclo não acontece (a identidade dá `closing ≥ 0`), mas não é limitado aqui; a tela decide se desenha (34 D5). Não depende de `SALES_COMPARISON_ENABLED` (não usa vendas).

### 6.3. `_composition_out(parts)`

Monta `CycleCompositionOut(unexplained=parts.unexplained, production=parts.semi_out, adjustments=parts.adjustments, losses=parts.losses, others=parts.others, surpluses=parts.surpluses)`.

### 6.4. `_cycle_outs`

No `CycleOut(...)`: `stock_value=cycle.opening_value + cycle.entries_value` (calculado uma vez numa variável local antes), `stock_cmv_percent=stock_cmv_percent(cycle.total, <stock_value>)` e `composition=_composition_out(cycle.parts)`. Nenhuma consulta nova: tudo sai do `Cycle` já montado.

### 6.5. Isolamento e papéis

Sem mudança: os valores saem do mesmo `Cycle`, montado com `ctx.company_id` (30). As rotas seguem só do admin.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Composição num objeto novo (`composition`), com os nomes da tela, e `parts` intacto | `parts` segue a decisão 85 e é usado pelo detalhe do ciclo; a composição é a leitura da tela, com identidade própria |
| D2 | `production` = `semi_out` | Termo do usuário na tela ("Produção" é o semi que saiu) |
| D3 | `unexplained` = `raw_counted − semi_produced`, sem limite em zero | Mantém a identidade com o `total`; valor negativo fica visível e a tela o trata (34, Q2-A) |
| D4 | Percentual com uma casa e `ROUND_HALF_UP`; `None` sem estoque do ciclo | Igual à frase do frame e ao arredondamento do módulo; divisão por zero não tem percentual |
| D5 | Sem campo de vendas na composição | Decisão 147; sem regra decidida para o valor, criar o campo seria inventar |

## 8. Ajustes em outras specs

Stock-Count 30 (concluída): nota de revisão ao concluir esta spec: "`CycleOut` ganhou `stock_value`, `stock_cmv_percent` e `composition` (33), aditivos".

## 9. Critérios de aceite

- [x] `GET /stock-count/cmv`, `GET /stock-count/cmv/cycles/{id}` e o `cycle` do relatório trazem `stock_value`, `stock_cmv_percent` e `composition` em todo ciclo fechado (casos 1, 5 e 6).
- [x] `stock_value` = saldo inicial + compras, e `stock_cmv_percent` = CMV ÷ estoque do ciclo × 100, com uma casa e meia para cima (casos 1, 2, 8 e 9).
- [x] `composition`: `unexplained` = bruto contado − semi produzido, `production` = semi que saiu, e a soma (com as sobras subtraídas) é igual ao `total` em qualquer ciclo (casos 3, 4 e 7).
- [x] Sem estoque do ciclo, `stock_cmv_percent` é `null` (caso 10). O flag de vendas não esconde o percentual (caso 11).
- [x] Isolamento por empresa e papel inalterados (caso 5).
- [x] `TEST_DB=local uv run pytest` passa inteiro; `uv run alembic check` sem operação (nenhuma migração).

## 10. Casos de teste

### 10.1. `tests/modules/stock_count/test_cmv_cycles_api.py`

1. Planejamento §12.1 (carne): o primeiro ciclo traz `stock_value` "7600.00" (4.000 + 3.600) e `stock_cmv_percent` "31.6" (2.400 ÷ 7.600). `composition.unexplained` = `parts.raw_counted − parts.semi_produced`, `composition.losses` "200.00" e a soma da composição é igual ao `total`.
2. Custo médio (ADR-003 §3): com a parcial, `stock_value` "130.00" e `stock_cmv_percent` "65.4" (85 ÷ 130); sem a parcial, "70.0" (91 ÷ 130).
3. Semi-preparado (`test_semi_prepared_cycle_has_no_estimate`): `composition.production` "300.00", igual a `parts.semi_out`, e `unexplained` = `raw_counted − 300.00`.
4. Detalhe do ciclo com sobra (cebola, `test_the_detail_of_a_cycle`): `composition.surpluses` igual a `parts.surpluses` do ciclo, e a soma fecha com o `total`.
5. Isolamento (`test_only_the_admin_and_only_the_company`): estoquista, cozinheiro e admin de outra empresa continuam recusados como hoje; o admin da empresa B não vê os ciclos da A.

### 10.2. `tests/modules/stock_count/test_report_cycle.py`

6. `test_the_report_of_a_closing_has_its_cycle`: o `cycle` do relatório continua igual ao de `GET /cmv`, agora com `stock_value`, `stock_cmv_percent` e `composition` (`"composition" in data["cycle"]`).

### 10.3. `tests/modules/stock_count/test_cycles_properties.py`

7. Propriedade (`hypothesis`, sobre as cenas de `scenes()`): em todo ciclo, `parts.unexplained + parts.semi_out + parts.adjustments + parts.losses + parts.others − parts.surpluses == cycle.total`.

### 10.4. `tests/modules/stock_count/test_cycle_stock_percent.py`

8. `stock_cmv_percent(Decimal("775.70"), Decimal("1007.70")) == Decimal("77.0")`.
9. Meia para cima: `(1, 16)` → `Decimal("6.3")` (6,25); `(1, 3)` → `Decimal("33.3")`.
10. `stock_value` igual a zero ou negativo → `None`.
11. CMV negativo: `(Decimal("-30"), Decimal("100"))` → `Decimal("-30.0")`. Com `SALES_COMPARISON_ENABLED` desligado (padrão), o campo `stock_cmv_percent` continua preenchido na API (checado no caso 1).
