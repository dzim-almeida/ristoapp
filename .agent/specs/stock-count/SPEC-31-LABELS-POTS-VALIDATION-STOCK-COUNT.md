# Stock-Count 31 — Etiqueta não lida, pote irregular e etiqueta usada achada na validação

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI) + migração |
| Dependências | Inventory 38 (`reissue_label`, `get_label_exits`), Stock-Count 29 |
| Bloqueia     | Stock-Count 32 |
| Referência   | [Acordo](../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 49, 50, 110 a 113, 120, 152 a 155 (Revisão 7; revisam a 111 e a 112); [ADR-003](../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.4 e §5.3; [planejamento do CMV](../../docs/stock-count/PLANEJAMENTO-CMV.md) §8 (D3), §8.1, §15.2 e §15.4; respostas do usuário de 2026-12-06: Q4C (provisória), Q5A e Q8A (aplicadas), Q9A (aplicada) |

## 1. Objetivo

Três mudanças na conferência e na validação do semi-preparado:

1. **Etiqueta não lida** (porção, ou pote que não apareceu) **não é mais baixada sozinha como `MISSING`** (154). Vira uma pendência que **bloqueia até o validador classificar cada uma** como **perda por validade** ou **saída sem leitura** (resposta Q4C, **provisória**, que revisa a 154). A tela mostra a classificação sugerida como dica, sem escolher pelo validador. Na validação a etiqueta sai do livro com a classificação escolhida (planejamento §15.4). A troca para a sugestão aplicada sozinha (Q4A) está prevista numa spec própria, depois desta série.
2. **Pote pesado acima do saldo** com mais de 5% de diferença é **pesagem irregular** (153): pendência que o admin resolve aceitando o peso, com **nova etiqueta** sugerida e opção de imprimir, ou pedindo recontagem.
3. **Etiqueta "usada" achada na contagem** continua pendência, e a correção é o **estorno** (155): se ela saiu por leitura ou por perda pelo lote, o admin estorna a linha (Inventory 38 e 39) e a pendência some; "devolver pela contagem" só vale quando não há linha a estornar (saída por contagem ou descarte).

## 2. Escopo

**Dentro do escopo**
- Plano da baixa (`write_off.plan`): etiquetas não lidas (com classificação obrigatória), potes irregulares e a última saída das etiquetas achadas.
- `GET .../pendings` e `POST .../validate` com os campos de §5.
- `LabelOutcome.EXPIRED` e a coluna `label_reissued`; evento `pot_accepted` na trilha.
- Tolerância da sobra (49 e 50) no semi só para o "Sem lote"; os potes seguem a 153.
- Relatório: `SemiReportOut.expired`.

**Fora do escopo**
- Estornar a leitura ou a perda: rotas da Inventory 38 e 39, usadas pelo admin fora da validação.
- Telas: Stock-Count 32.
- Insumo sem medição no fechamento: Stock-Count 29.
- Sugestão aplicada sem o validador escolher (Q4A): spec própria, prevista no índice, depois desta série.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/services/write_off.py` | alterar | §6.1 a §6.4 (hoje a baixa automática está nas linhas 186 a 196) |
| `backend/src/modules/stock_count/services/validation.py` | alterar | §6.5 |
| `backend/src/modules/stock_count/services/report.py` | alterar | `expired` no bloco do semi (§6.6) |
| `backend/src/modules/stock_count/schemas/results.py` | alterar | §5 |
| `backend/src/modules/stock_count/schemas/report.py` | alterar | `SemiReportOut.expired` |
| `backend/src/modules/stock_count/database/model.py` | alterar | `LabelOutcome.EXPIRED`, `EventType.POT_ACCEPTED`, `label_reissued`, `CHECK`s (§6.7) |
| `backend/alembic/versions/<rev>_stock_count_unread_labels_pots.py` | criar | Migração nova (§6.7) |
| `backend/src/modules/stock_count/constants.py` | alterar | `POT_TOLERANCE_PERCENT = 5` |
| `backend/src/modules/stock_count/errors.py` | alterar | Erros de §4 |
| `backend/tests/modules/stock_count/test_unread_labels.py` | criar | §10, casos 01 a 09 |
| `backend/tests/modules/stock_count/test_irregular_pots.py` | criar | §10, casos 10 a 17 |
| `backend/tests/modules/stock_count/test_found_labels_reversal.py` | criar | §10, casos 18 a 26 |
| `backend/tests/modules/stock_count/test_write_off_api.py`, `test_pendings_api.py` | alterar | A etiqueta não lida deixa de sair como `MISSING` sem classificação; a sobra do semi passa a olhar só o "Sem lote" |

**Testes existentes que quebram:** os que esperam a etiqueta não lida como `missing` sem passar pela classificação (o resultado no livro é o mesmo, a saída muda), os de sobra acima da tolerância no semi com pote, e os de "devolver" uma etiqueta que saiu por leitura. Conferir com `grep -rn "missing\|surplus_above_tolerance\|found_labels" backend/tests/modules/stock_count`.

## 4. Contrato da API

Prefixo `/api/v1/stock-count`, só admin, como hoje.

| Rota | O que muda |
|------|------------|
| `GET /executions/{id}/pendings` | `unread_labels` (bloqueia até classificar, Q4C); `required` ganha o tipo `pot_irregular`; `used_label_found` traz `exit` e `use_id` (§5) |
| `POST /executions/{id}/validate` | Corpo com `unread_labels` (uma classificação para cada etiqueta não lida) e `irregular_pots`; `found_labels` com `return` só para saída por contagem ou descarte (Q5A) |

> **Contrato aprovado (Q9A, 2026-12-06):** as mudanças de contrato desta seção estão aprovadas pelo usuário, como listadas na tabela "Endpoints da série" do índice do `stock-count`.

**Erros novos**

| Código | Status | Mensagem (tela) | Quando |
|--------|--------|-----------------|--------|
| `FOUND_LABEL_REVERSAL_REQUIRED` | 422 | "Esta etiqueta saiu por leitura (ou: por perda). Estorne a linha em vez de devolver pela contagem." (o servidor escolhe a palavra pela saída) | `found_labels` com `action = "return"` para etiqueta cuja última saída é leitura ou perda pelo lote |
| `PENDING_ITEM_INVALID` (existente) | 422 | Como hoje | `unread_labels` ou `irregular_pots` com etiqueta que não é da lista desta contagem |
| `VALIDATION_PENDINGS` (existente) | 409 | Como hoje | Pote irregular sem resolução, ou etiqueta não lida sem classificação no corpo (somam às demais pendências obrigatórias) |

## 5. Schemas

```python
class UnreadClassification(StrEnum):
    EXPIRED_LOSS = "expired_loss"  # "Perda por validade"
    LEFT_WITHOUT_READING = "left_without_reading"  # "Saída sem leitura"


class UnreadLabelOut(BaseModel):
    """A label in stock at the marker, not read in the count and still in stock now (count decision 154)."""

    item: RefOut  # the count item
    label: PendingLabelOut
    portioning: Literal["portions", "whole"]
    quantity: Decimal  # display unit: the portion, or what is left of the pot
    lot_expired: bool
    suggested: UnreadClassification  # a hint only, never applied (Q4C): expired lot → expired_loss


class UnreadLabelIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    portion_id: uuid.UUID
    classification: UnreadClassification


class IrregularPotIn(BaseModel):
    """Count decision 153: accept the weight above the balance; a new label is suggested."""

    model_config = ConfigDict(extra="forbid")

    portion_id: uuid.UUID
    reason: Reason
    reissue_label: bool = True
```

- `PendingOut.kind` ganha `"pot_irregular"`, com `label`, `quantity` (o peso acima do saldo) e `tolerance` (5% do saldo do pote).
- `PendingOut` ganha `exit: Literal["reading", "loss", "discard", "count"] | None` e `use_id: uuid.UUID | None`, preenchidos em `used_label_found`.
- `PendingsOut` ganha `unread_labels: list[UnreadLabelOut]`.
- `ValidateRequest` ganha `unread_labels: list[UnreadLabelIn] = []` (até `FOUND_LABELS_MAX`) e `irregular_pots: list[IrregularPotIn] = []` (até `EXECUTION_ITEMS_MAX`).

## 6. Especificação técnica

### 6.1. Etiqueta e pote não lidos (154)

Em `_semi`, a porção esperada, não lida e ainda em estoque, e o pote esperado e não lido, viram `UnreadLabel(row, quantity, lot_expired)` no plano, no lugar da `LabelPlan(MISSING)` automática e do `POT` com o saldo do lote. Continuam fazendo parte da diferença que a validação grava: porção por `missing_portions`, pote por `lots` com `−saldo do lote agora`.

### 6.2. Pote irregular (153)

Para o pote lido e pesado: `delta = weight − pot_reference`. Com `delta > pot_reference × POT_TOLERANCE_PERCENT / 100`, o pote vira `pot_irregular` (pendência obrigatória). Até 5% acima, a sobra do pote entra sem pendência. Abaixo do saldo, é consumo, como hoje.

### 6.3. Sobra do semi (49 e 50)

`surplus_above_tolerance` do semi passa a olhar só o "Sem lote" (`plan.quantity`); a diferença dos potes segue §6.2 e as etiquetas não entram (porção nunca sobra). O bruto não muda.

### 6.4. Etiqueta usada achada (155)

`_found_status` passa a ler também `get_label_exits` (Inventory 38 §6.6) e guarda `exit` e `use_id` na `FoundLabel`. Se o admin estornar a leitura ou a perda antes de validar, a etiqueta volta a `STORED` e a pendência some (o plano já relê o estado na validação).

### 6.5. Validar

1. Valida os ids de `unread_labels` e `irregular_pots` contra o plano (`PENDING_ITEM_INVALID`).
2. Pote irregular sem resolução e sem recontagem pedida, e etiqueta não lida sem classificação no corpo (Q4C): entram em `VALIDATION_PENDINGS` com o nome do insumo e o código da etiqueta (`("pot_irregular", ...)` e `("unread_label", ...)`); nada é gravado.
3. `found_labels` com `return` e `exit` em `reading` ou `loss`: `FOUND_LABEL_REVERSAL_REQUIRED`.
4. Linha da contagem: as não lidas saem com a classificação do corpo; o pote irregular aceito entra com `CountLotLine(..., reissue_label=...)`.
5. Grava em `stock_count_labels`: não lida → `outcome = 'missing'` (saída sem leitura) ou `'expired'` (perda por validade), com `outcome_quantity`; pote aceito → `outcome = 'pot'`, `outcome_reason` = o motivo, `label_reissued`; evento `pot_accepted` com etiqueta, peso, saldo e se pediu nova etiqueta.

### 6.6. Relatório

`SemiReportOut.expired` = soma de `outcome_quantity` das etiquetas `expired` desta contagem para o insumo; `without_reading` passa a ser o resto da baixa da contagem.

### 6.7. Model e migração

- `LabelOutcome.EXPIRED = "expired"`; `CHECK outcome_valid` refeito com o valor novo.
- `outcome_consistent` passa a: `(outcome IS NULL) = (outcome_quantity IS NULL)` e `(outcome <> 'found_justified' OR outcome_reason IS NOT NULL)` e `(outcome_reason IS NULL OR outcome IN ('found_justified', 'pot'))`.
- Coluna `label_reissued BOOLEAN NOT NULL DEFAULT false`.
- `EventType.POT_ACCEPTED = "pot_accepted"`; `CHECK event_type_valid` refeito.
- `downgrade`: volta os `CHECK`s e tira a coluna; recusa se houver linha com `expired` ou `pot_accepted` (mensagem em inglês, para quem roda a migração).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A validação espera o validador classificar cada etiqueta não lida; depois, ela sai do livro com a classificação escolhida | Resposta Q4C do usuário (2026-12-06), **provisória**, que revisa a 154 (registrada no acordo e na ADR-003 §2.4, item 13). A migração para a sugestão aplicada sozinha (Q4A) fica para uma spec própria |
| D2 | Sugestão, só como dica: lote vencido → perda por validade; senão, saída sem leitura | A 154 liga a perda por validade ao vencimento (planejamento §8.1); com a Q4C, a dica ajuda e não decide |
| D3 | As duas classificações gravam `count_consumption`; a diferença fica na etiqueta da contagem | O estorno da contagem (Stock-Count 17) desfaz tudo por referência; o CMV não muda com a classificação, só a explicação |
| D4 | "Devolver pela contagem" fica só para a etiqueta que saiu por contagem ou descarte | Resposta Q5A do usuário (2026-12-06), registrada na 155: leitura e perda se corrigem pelo estorno |
| D5 | Tolerância de 5% do saldo do pote, só para cima | 153 (P5A) |
| D6 | Nova etiqueta sugerida (`reissue_label=True`) e opcional | 153 e D3 do planejamento: "sugere, com opção de imprimir" |
| D7 | Etiqueta com QR danificado na contagem: o estoquista não digita o código; o admin resolve | Consequência da resposta Q8A (2026-12-06; Inventory 42 D3). Antes do envio, o admin assume a contagem e lê pelo código; se ninguém leu, a etiqueta chega aqui como não lida e o admin a classifica (Q4C). Nada muda no servidor: a leitura digitada e a pela câmera chegam iguais |

## 8. Ajustes em outras specs

- **Stock-Count 16** (concluída): nota de revisão "etiqueta não lida classificada pelo validador, pote irregular e devolução só sem linha a estornar (Stock-Count 31; decisões 153 a 155)".
- **Stock-Count 15** (concluída): nota de revisão "o pote não lido deixa de sair sozinho (154)".

## 9. Critérios de aceite

- [ ] Etiqueta e pote não lidos aparecem em `unread_labels` com a sugestão como dica; validar sem classificar todos é recusado; com a classificação, grava a baixa com ela.
- [ ] Pote acima do saldo em mais de 5% é pendência obrigatória; aceito, grava a sobra e, se pedido, deixa a etiqueta aguardando impressão.
- [ ] Sobra do semi olha só o "Sem lote".
- [ ] Etiqueta usada achada informa a última saída; "devolver" é recusado para leitura e perda; estornada antes, a pendência some.
- [ ] Relatório separa a perda por validade da saída sem leitura.
- [ ] Migração sobe e desce (`downgrade -1` com confirmação do usuário); nada de outra empresa entra; suíte completa e `check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/stock_count/test_unread_labels.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Porção guardada no marco, não lida, em estoque; lote dentro da validade | `unread_labels` com `suggested = left_without_reading` |
| 02 | O mesmo com lote vencido | `suggested = expired_loss` |
| 03 | Validar sem `unread_labels`, ou classificando só uma de duas | `409 VALIDATION_PENDINGS` com a etiqueta sem classificação; nada gravado (Q4C) |
| 04 | Validar classificando as duas, uma diferente da sugestão | `outcome` da escolha (`missing` ou `expired`); linha do livro igual nas duas classificações |
| 05 | Pote esperado e não lido, com 2 kg no lote | `unread_labels` com `portioning = whole` e 2 kg; validado com a classificação, sai o saldo do lote |
| 06 | Porção não lida que foi lida depois do marco, antes da validação | Fora da lista (já saiu) |
| 07 | `unread_labels` com etiqueta que não está na lista | `422 PENDING_ITEM_INVALID` |
| 08 | Etiqueta devolvida por alguém e não achada (128, histórico) | Continua em `returns_not_found` do relatório |
| 09 | Relatório com uma `expired` e uma `missing` | `expired` e `without_reading` separados |

**`tests/modules/stock_count/test_irregular_pots.py`**

| # | Caso | Esperado |
|---|------|----------|
| 10 | Pote com saldo 2 kg pesado em 2,1 kg (5%) | Sem pendência; sobra de 0,1 kg gravada |
| 11 | Pesado em 2,2 kg | `pot_irregular` com `quantity` 0,2 kg e `tolerance` 0,1 kg |
| 12 | Validar sem resolver o caso 11 | `409 VALIDATION_PENDINGS` |
| 13 | Resolver com `reissue_label=true` | Sobra gravada; etiqueta `LABEL_PENDING`; `label_reissued`; evento `pot_accepted` |
| 14 | Resolver com `reissue_label=false` | Etiqueta `STORED` |
| 15 | Recontagem pedida do insumo | O pote sai da lista até a nova medição |
| 16 | Semi com "Sem lote" 10 g acima da tolerância e pote dentro dos 5% | Só `surplus_above_tolerance` do "Sem lote" |
| 17 | Pote pesado abaixo do saldo | Consumo, sem pendência |

**`tests/modules/stock_count/test_found_labels_reversal.py`**

| # | Caso | Esperado |
|---|------|----------|
| 18 | Etiqueta lida e achada na contagem | `used_label_found` com `exit = reading` e `use_id` |
| 19 | Validar com `return` nela | `422 FOUND_LABEL_REVERSAL_REQUIRED` |
| 20 | Admin estorna a leitura antes de validar | A pendência some; validar sem ela |
| 21 | Etiqueta que saiu por perda pelo lote | `exit = loss`; `return` recusado |
| 22 | Etiqueta baixada por contagem anterior | `exit = count`; `return` grava `count_surplus` como hoje |
| 23 | Etiqueta descartada | `exit = discard`; `return` aceito |
| 24 | `justify` em qualquer saída | Nada gravado no livro, como hoje |
| 25 | `unread_labels` ou `irregular_pots` com etiqueta de outra empresa | `422 PENDING_ITEM_INVALID`; nada gravado |
| 26 | Duas validações da mesma contagem em paralelo, com pote irregular aceito | Uma grava; a outra devolve a contagem concluída (T15 da Stock-Count 16), sem gravar duas vezes |
