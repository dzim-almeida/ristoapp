# Stock-Count 31 — Etiqueta não lida, pote irregular e etiqueta usada achada na validação

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07) |
| Camada       | Backend (FastAPI) + migração |
| Dependências | Inventory 38 (`reissue_label`, `get_label_exits`), Stock-Count 29 |
| Bloqueia     | Stock-Count 32 |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 49, 50, 110 a 113, 120, 152 a 155 (Revisão 7; revisam a 111 e a 112); [ADR-003](../../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.4 e §5.3; [planejamento do CMV](../../../docs/stock-count/archive/PLANEJAMENTO-CMV.md) §8 (D3), §8.1, §15.2 e §15.4; respostas do usuário de 2026-12-06: Q4C (provisória), Q5A e Q8A (aplicadas), Q9A (aplicada); [Revisão 8 do acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md#revisão-8--conferência-validação-e-estorno-da-leitura-2026-12-06) D1 a D5 (2026-12-06; Revisão 1) |

> **Revisão 1 (2026-12-06) — Revisão 8 do acordo (D1 a D5), antes da implementação:**
> 1. **Textos (D1, D2).** "Etiqueta não lida" vira **"etiqueta não encontrada"** e "sobra" vira **"diferença"** nas mensagens de tela e nos docs. Os nomes internos de §5 e §6 (`unread_labels`, `UnreadLabelOut`, `UnreadLabelIn`, `LabelOutcome.MISSING`) ficam; o título da spec fica, para não mudar o arquivo.
> 2. **Classificação (D4; revisa a 154, o §1 item 1, o §6.1, o §6.5 e a D1 a D3 desta spec).** A etiqueta não encontrada é **"Descartada"** (qualquer lote, vencido ou no prazo; linha `waste`; motivo da lista unificada: Estragou, Queda ou quebra, Contaminação, Erro de preparo, Outro e Vencida; justificativa de 10 caracteres ou mais; **sem PIN**) ou **"Saída sem leitura"** (`count_consumption`, como hoje). Sai a "perda por validade": a validade só sugere (lote vencido → "Descartada" com o motivo Vencida). A classificação continua **obrigatória antes de validar** (Q4C, bloqueia), e a baixa automática como `MISSING` continua fora.
> 3. **Estorno da leitura (D5; revisa o §2 "Fora do escopo", o §6.4 e o caso 20).** O admin registra o estorno da leitura de uma etiqueta usada achada num modal com senha, na conferência; nada é gravado nesse momento. O estorno e a conferência da senha saem **na validação**, na mesma transação da baixa. Se a página recarregar antes de validar, o registro se perde (risco aceito pelo usuário). A correção da perda pelo lote (Inventory 39) não foi revista pela D5 e continua fora da validação.
> 4. **Contrato da API: pendente de aprovação do usuário (como a Q9A).** A proposta põe em `ValidateRequest` `discards` (`portion_id`, `cause`, `reason`), `read_reversals` (`portion_id`) e `password`. A Q9A aprovou o contrato anterior desta spec (`unread_labels` com `expired_loss` ou `left_without_reading`), que a D4 muda. Até a aprovação, §4 e §5 marcam o que muda e não trocam os campos.
> 5. **Pendentes de decisão do usuário, ligados ao contrato:** (a) como o corpo informa a "Saída sem leitura": a Q4C pede classificação explícita para cada etiqueta, e a proposta só lista as descartadas; (b) nome do valor de `LabelOutcome` que troca o `EXPIRED` (§6.7) e onde ficam a causa e a justificativa da descartada na etiqueta da contagem; (c) nome do campo do relatório que troca `SemiReportOut.expired` (§6.6); (d) qual spec implementa no backend a "Manter o estoque atual" da D3 (a pendência de diferença é da Stock-Count 16, concluída, e nenhuma spec do backlog a assume; esta spec só muda a sobra do semi, §6.3).
> 6. **Divergência registrada (código de outro módulo):** a linha `waste` da "Descartada" sai pela validação da contagem, mas `post_stock_count` (`inventory/services/count_ledger.py:337`) só grava `count_consumption` e `count_surplus`. Gravar `waste` com a referência da contagem, para o estorno da contagem (Stock-Count 17) desfazê-la, muda o contrato público do `inventory`, fora de "Arquivos afetados". Pendente de decisão do usuário antes da implementação (`AGENT.md` §7, "Escopo").
> 7. **Conflito registrado, sem decisão:** o F04n (grupo 3 da rodada 5, resposta 3A) tira "Devolver pela contagem" para todas as etiquetas usadas achadas, e a decisão 155 (Q5A), a D4 desta spec e os casos 22 e 23 a mantêm para a etiqueta que saiu por contagem ou descarte.

> **Revisão 2 (2026-12-07) — decisões do usuário aplicadas na implementação (as quatro propostas aprovadas; fecham os itens 4, 5 e 6 da Revisão 1):**
> 1. **Corpo da validação.** `ValidateRequest` ganha `unread_labels: [{portion_id}]` = "Saída sem leitura" (`count_consumption`); `discards` (já existente, Stock-Count 16 Revisão 7) continua sendo a "Descartada" (`waste`). Etiqueta ou pote não encontrado que não está em nenhuma das duas listas dá `409 VALIDATION_PENDINGS` com `("unread_label", "<insumo>: <código>")`. **Sai o campo `classification`**: `UnreadClassification`, `UnreadLabelIn.classification` e o `EXPIRED_LOSS` do §5 não existem. Uma etiqueta nas duas listas, ou repetida, dá `422 VALIDATION_ERROR`; id fora da lista dá `422 PENDING_ITEM_INVALID` (campo `unread_labels`, ou `discards`).
> 2. **Migração menor que a do §6.7.** Só `label_reissued` (`BOOLEAN NOT NULL DEFAULT false`) e `EventType.POT_ACCEPTED`, com os `CHECK`s `event_type_valid` e `outcome_consistent` ajustados (o motivo agora vale também para `pot`). **Sem `LabelOutcome.EXPIRED`**: a "Descartada" fica sem `outcome` na linha da etiqueta (Stock-Count 16, Revisão 7) e a "Saída sem leitura" continua gravando `outcome = 'missing'`. A migração é `c7e41a9b5d08`; o `downgrade` recusa (`RuntimeError`, em inglês) se houver evento `pot_accepted`, motivo de pote ou etiqueta reemitida.
> 3. **Relatório.** `SemiReportOut.discarded` (a soma das linhas `waste` da janela) já existe desde a Stock-Count 30; nada a fazer aqui. O `expired` do §6.6 nunca existiu no código.
> 4. **Devolução (decisão 174).** `return` só vale para etiqueta cuja última saída foi contagem ou descarte; para leitura ou perda dá `422 FOUND_LABEL_REVERSAL_REQUIRED` (campo `found_labels`; a palavra "leitura" ou "perda" vem da saída). `PendingOut` ganha `exit` e `use_id`. Os casos 19 a 23 seguem isso.
>
> **Esclarecimentos do que ficou diferente do texto original:**
> - **Pote não encontrado nunca é "Descartada".** O `post_count_discards` do `inventory` só aceita porção de lote porcionado; um `discards` com o pote dá `422 PENDING_ITEM_INVALID`. O pote só sai por `unread_labels`, e a dica `suggested` do pote é sempre `left_without_reading`. `UnreadLabelOut.suggested` vale `"discarded"` ou `"left_without_reading"` (não `expired_loss`).
> - **Caso 20a (estorno da leitura fora da validação).** A pendência `used_label_found` some, mas o estorno é uma linha `reversal` depois do marco: o item vai para recontagem (`reason = "reversal"`), como já descreve a Stock-Count 16, Revisão 8. O texto "validar sem ela" do caso e do §6.4 vale depois da recontagem. O mesmo vale para a perda estornada pela Inventory 39 (caso 21).
> - **Caso 20** é coberto pelos `test_d5_*` de `test_write_off_api.py` (Stock-Count 16, Revisão 8), sem teste repetido.
> - **Caso 26.** O teste repete a validação em sequência (T15); a prova da validação simultânea é o `test_two_simultaneous_validations` da Stock-Count 16 (caso 54): o lock é da execução, antes do plano, qualquer que seja o item.
> - **Caso 16** ganhou um irmão (`test_the_surplus_of_a_pot_is_not_a_surplus_above_the_tolerance`): o "Sem lote" dentro da tolerância e o pote dentro dos 5% não geram pendência de sobra; sem a regra do §6.3 o teste falha.
> - `PendingOut.quantity` da `surplus_above_tolerance` é agora só o "Sem lote" (§6.3).
> - **Verificação da migração (2026-12-07).** `upgrade head` e `alembic check` ok; `downgrade -1` (autorizado pelo usuário) e `upgrade head` de volta no banco local, sem erro; a recusa do `downgrade` com um evento `pot_accepted` também foi provada. Suíte completa do backend (`TEST_DB=local`): 2740 passando, 0 falhando.
> - **"Manter o estoque atual" e o pote aceito.** O item mantido não grava os potes (Stock-Count 16, Revisão 5), então a nova etiqueta não é pedida: `label_reissued` fica `false` e a etiqueta continua `STORED`, mesmo com `reissue_label = true` no corpo (achado da revisão da própria spec; caso novo `test_keeping_the_current_stock_does_not_reissue_the_label`).

> **Revisão 3 (2026-12-07) — `label_pending` no evento do pote aceito (decisão do usuário; contrato aditivo, sem migração):** `GET /executions/{id}/events` devolve, nos `details` de cada evento `pot_accepted`, o campo novo `label_pending` (booleano): `true` enquanto a etiqueta nova do lote continua `label_pending` no `inventory` (esperando a impressão), `false` depois da impressão (`POST /inventory/lots/{id}/label-prints`), quando não foi pedida nova etiqueta e quando a contagem é estornada. O valor é lido da etiqueta do lote **a cada leitura da trilha**, porque o evento é gravado uma vez, na validação, e a impressão vem depois: o `details` guardado no banco não muda. A etiqueta é achada pela etiqueta da contagem (`outcome = 'pot'`, mesmo insumo, lote e texto da etiqueta do evento) e lida por `resolve_label` do `public.py` do `inventory`. Os campos que já existiam seguem iguais. Cobre o aviso "Imprima a nova etiqueta do lote {código}" da Stock-Count 32 §10.4; a tela do aviso fica para outra sessão.
>
> **Revisão 4 (2026-12-07) — teste de "tudo ou nada" do descarte (D4):** `test_d4_a_discard_that_fails_writes_nothing` (`test_write_off_api.py`) grava de verdade a linha `waste` e a "Saída sem leitura" (`post_stock_count` e `post_count_discards`) e faz o descarte falhar logo depois (`409 COUNT_BALANCE_NEGATIVE`). Prova que não fica movimentação, mudança de etiqueta, `outcome`, `written_quantity` do item, evento `validated` nem `validated_at`, que a contagem segue em `awaiting_validation` e que a mesma validação passa depois. O teste falha sem o savepoint (`begin_nested`) da validação, então a prova vale. O rollback já era completo: **nenhuma mudança de código de produção** neste item.

## 1. Objetivo

Três mudanças na conferência e na validação do semi-preparado:

1. **Etiqueta não encontrada** (porção, ou pote que não apareceu) **não é mais baixada sozinha como `MISSING`** (154). Vira uma pendência que **bloqueia até o validador classificar cada uma** como **"Descartada"** (linha `waste`, motivo da lista unificada e justificativa de 10 caracteres ou mais, sem PIN) ou **"Saída sem leitura"** (resposta Q4C, **provisória**, que revisa a 154; classificações da D4 da Revisão 8 do acordo, Revisão 1 desta spec). A tela mostra a classificação sugerida pela validade como dica, sem escolher pelo validador. Na validação a etiqueta sai do livro com a classificação escolhida (planejamento §15.4). A troca para a sugestão aplicada sozinha (Q4A) está prevista numa spec própria, depois desta série.
2. **Pote pesado acima do saldo** com mais de 5% de diferença é **pesagem irregular** (153): pendência que o admin resolve aceitando o peso, com **nova etiqueta** sugerida e opção de imprimir, ou pedindo recontagem.
3. **Etiqueta "usada" achada na contagem** continua pendência, e a correção é o **estorno** (155): se ela saiu por leitura, o admin registra o estorno na conferência e ele é lançado **na validação** (D5 da Revisão 8; contrato pendente de aprovação); se saiu por perda pelo lote, o admin estorna a linha fora da validação (Inventory 39) e a pendência some; "devolver pela contagem" só vale quando não há linha a estornar (saída por contagem ou descarte; conflito com o F04n registrado na Revisão 1, item 7).

## 2. Escopo

**Dentro do escopo**
- Plano da baixa (`write_off.plan`): etiquetas não lidas (com classificação obrigatória), potes irregulares e a última saída das etiquetas achadas.
- `GET .../pendings` e `POST .../validate` com os campos de §5.
- `LabelOutcome.EXPIRED` e a coluna `label_reissued`; evento `pot_accepted` na trilha.
- Tolerância da sobra (49 e 50) no semi só para o "Sem lote"; os potes seguem a 153.
- Relatório: `SemiReportOut.expired`.

**Fora do escopo**
- Estornar a perda pelo lote: rota da Inventory 39, usada pelo admin fora da validação. O estorno da **leitura** registrado na conferência entra no escopo e sai na validação (D5; Revisão 1, item 3); a rota da Inventory 38 continua para o estorno fora da contagem.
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

> **Mudança de contrato pendente de aprovação do usuário (como a Q9A; Revisão 1):** `POST /executions/{id}/validate` ganharia `discards` (`portion_id`, `cause`, `reason`), `read_reversals` (`portion_id`) e `password` (D4 e D5 da Revisão 8). Com ela, a senha errada na validação responderia `422 INVALID_PASSWORD`, como o estorno de hoje, e nada seria gravado. Ficam pendentes de decisão: como a "Saída sem leitura" é informada no corpo, e o que acontece com `unread_labels` (Revisão 1, item 5). Não aprovada: a tabela acima e o §5 valem até a resposta do usuário.

**Erros novos**

| Código | Status | Mensagem (tela) | Quando |
|--------|--------|-----------------|--------|
| `FOUND_LABEL_REVERSAL_REQUIRED` | 422 | "Esta etiqueta saiu por leitura (ou: por perda). Estorne a linha em vez de devolver pela contagem." (o servidor escolhe a palavra pela saída) | `found_labels` com `action = "return"` para etiqueta cuja última saída é leitura ou perda pelo lote |
| `PENDING_ITEM_INVALID` (existente) | 422 | Como hoje | `unread_labels` ou `irregular_pots` com etiqueta que não é da lista desta contagem |
| `VALIDATION_PENDINGS` (existente) | 409 | Como hoje | Pote irregular sem resolução, ou etiqueta não lida sem classificação no corpo (somam às demais pendências obrigatórias) |

## 5. Schemas

```python
class UnreadClassification(StrEnum):
    # Revision 1 (D4): "Perda por validade" becomes "Descartada" (any lot, `waste` line, cause and reason).
    # The value and the body that carries cause and reason wait for the contract approval.
    EXPIRED_LOSS = "expired_loss"  # "Descartada" (was "Perda por validade")
    LEFT_WITHOUT_READING = "left_without_reading"  # "Saída sem leitura"


class UnreadLabelOut(BaseModel):
    """A label in stock at the marker, not read in the count and still in stock now (count decision 154)."""

    item: RefOut  # the count item
    label: PendingLabelOut
    portioning: Literal["portions", "whole"]
    quantity: Decimal  # display unit: the portion, or what is left of the pot
    lot_expired: bool
    suggested: UnreadClassification  # a hint only, never applied (Q4C): expired lot → discarded, cause "Vencida"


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

### 6.1. Etiqueta e pote não encontrados (154; D4 da Revisão 8)

Em `_semi`, a porção esperada, não lida e ainda em estoque, e o pote esperado e não lido, viram `UnreadLabel(row, quantity, lot_expired)` no plano, no lugar da `LabelPlan(MISSING)` automática e do `POT` com o saldo do lote. Continuam fazendo parte da diferença que a validação grava: porção por `missing_portions`, pote por `lots` com `−saldo do lote agora`. Na "Descartada", a mesma quantidade sai como linha `waste` no lugar de `count_consumption` (Revisão 1, itens 2 e 6; divergência pendente).

### 6.2. Pote irregular (153)

Para o pote lido e pesado: `delta = weight − pot_reference`. Com `delta > pot_reference × POT_TOLERANCE_PERCENT / 100`, o pote vira `pot_irregular` (pendência obrigatória). Até 5% acima, a sobra do pote entra sem pendência. Abaixo do saldo, é consumo, como hoje.

### 6.3. Sobra do semi (49 e 50)

`surplus_above_tolerance` do semi passa a olhar só o "Sem lote" (`plan.quantity`); a diferença dos potes segue §6.2 e as etiquetas não entram (porção nunca sobra). O bruto não muda.

### 6.4. Etiqueta usada achada (155)

`_found_status` passa a ler também `get_label_exits` (Inventory 38 §6.6) e guarda `exit` e `use_id` na `FoundLabel`. Se o admin estornar a perda pelo lote antes de validar (Inventory 39), a etiqueta volta a `STORED` e a pendência some (o plano já relê o estado na validação).

**Estorno da leitura (D5; Revisão 1, item 3; contrato pendente de aprovação):** a etiqueta com `exit = reading` cuja `portion_id` vem em `read_reversals` tem a pendência resolvida. A validação confere a `password` uma vez e estorna cada leitura com `reverse_label_use` (Inventory 38 §6.3) na mesma transação da baixa, sem `commit` próprio; qualquer recusa do estorno não grava nada. Pendente de decisão, com o contrato: se o plano da baixa é feito depois dos estornos (a etiqueta já `STORED`) e o que a etiqueta da contagem grava como `outcome` nesse caso.

### 6.5. Validar

1. Valida os ids de `unread_labels` e `irregular_pots` contra o plano (`PENDING_ITEM_INVALID`).
2. Pote irregular sem resolução e sem recontagem pedida, e etiqueta não encontrada sem classificação no corpo (Q4C): entram em `VALIDATION_PENDINGS` com o nome do insumo e o código da etiqueta (`("pot_irregular", ...)` e `("unread_label", ...)`); nada é gravado. "Descartada" com justificativa de menos de 10 caracteres ou sem motivo da lista: `422 VALIDATION_ERROR` (D4). Nenhuma classificação pede PIN.
3. `found_labels` com `return` e `exit` em `reading` ou `loss`: `FOUND_LABEL_REVERSAL_REQUIRED`.
4. Linha da contagem: as não encontradas saem com a classificação do corpo ("Saída sem leitura" → `count_consumption`; "Descartada" → `waste`, divergência pendente); o pote irregular aceito entra com `CountLotLine(..., reissue_label=...)`.
5. Grava em `stock_count_labels`: não encontrada → `outcome = 'missing'` (saída sem leitura) ou o valor da "Descartada" (pendente; hoje `'expired'`, §6.7), com `outcome_quantity`, o motivo e a justificativa; pote aceito → `outcome = 'pot'`, `outcome_reason` = o motivo, `label_reissued`; evento `pot_accepted` com etiqueta, peso, saldo e se pediu nova etiqueta.

### 6.6. Relatório

`SemiReportOut.expired` = soma de `outcome_quantity` das etiquetas `expired` desta contagem para o insumo; `without_reading` passa a ser o resto da baixa da contagem. Com a D4, `expired` passa a somar as **descartadas** (qualquer lote); o nome do campo fica pendente com o contrato (Revisão 1, item 5).

### 6.7. Model e migração

- `LabelOutcome.EXPIRED = "expired"`; `CHECK outcome_valid` refeito com o valor novo.
- `outcome_consistent` passa a: `(outcome IS NULL) = (outcome_quantity IS NULL)` e `(outcome <> 'found_justified' OR outcome_reason IS NOT NULL)` e `(outcome_reason IS NULL OR outcome IN ('found_justified', 'pot'))`.
- Coluna `label_reissued BOOLEAN NOT NULL DEFAULT false`.
- `EventType.POT_ACCEPTED = "pot_accepted"`; `CHECK event_type_valid` refeito.
- `downgrade`: volta os `CHECK`s e tira a coluna; recusa se houver linha com `expired` ou `pot_accepted` (mensagem em inglês, para quem roda a migração).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A validação espera o validador classificar cada etiqueta não encontrada ("Descartada" ou "Saída sem leitura"); depois, ela sai do livro com a classificação escolhida | Resposta Q4C do usuário (2026-12-06), **provisória**, que revisa a 154 (registrada no acordo e na ADR-003 §2.4, item 13); classificações da D4 da Revisão 8. A migração para a sugestão aplicada sozinha (Q4A) fica para uma spec própria |
| D2 | Sugestão, só como dica: lote vencido → "Descartada" com o motivo Vencida; senão, "Saída sem leitura" | D4 da Revisão 8: a validade só sugere, e a "Descartada" vale para qualquer lote; com a Q4C, a dica ajuda e não decide |
| ~~D3~~ | ~~As duas classificações gravam `count_consumption`~~ **Revista pela D4 da Revisão 8:** a "Descartada" grava linha `waste`, com motivo e justificativa; a "Saída sem leitura" continua `count_consumption`. Como a `waste` sai com a referência da contagem é divergência pendente (Revisão 1, item 6) | O estorno da contagem (Stock-Count 17) precisa continuar desfazendo tudo por referência |
| D4 | "Devolver pela contagem" fica só para a etiqueta que saiu por contagem ou descarte | Resposta Q5A do usuário (2026-12-06), registrada na 155: leitura e perda se corrigem pelo estorno |
| D5 | Tolerância de 5% do saldo do pote, só para cima | 153 (P5A) |
| D6 | Nova etiqueta sugerida (`reissue_label=True`) e opcional | 153 e D3 do planejamento: "sugere, com opção de imprimir" |
| D7 | Etiqueta com QR danificado na contagem: o estoquista não digita o código; o admin resolve | Consequência da resposta Q8A (2026-12-06; Inventory 42 D3). Antes do envio, o admin assume a contagem e lê pelo código; se ninguém leu, a etiqueta chega aqui como não lida e o admin a classifica (Q4C). Nada muda no servidor: a leitura digitada e a pela câmera chegam iguais |

## 8. Ajustes em outras specs

- **Stock-Count 16** (concluída): nota de revisão "etiqueta não lida classificada pelo validador, pote irregular e devolução só sem linha a estornar (Stock-Count 31; decisões 153 a 155)".
- **Stock-Count 15** (concluída): nota de revisão "o pote não lido deixa de sair sozinho (154)".
- **Stock-Count 16** (concluída): a Revisão 4 dela (2026-12-06) já registra a D1 a D7 da Revisão 8; ao concluir esta spec, a nota acima cita também a "Descartada", o estorno da leitura na validação e o contrato aprovado.
- **Inventory 38** (backlog), se o contrato da Revisão 1 for aprovado: `reverse_label_use` chamado pela validação da contagem, na transação dela, sem `commit` e com a senha conferida pela validação. Não aplicado aqui; depende da aprovação.

## 9. Critérios de aceite

- [x] Etiqueta e pote não encontrados aparecem em `unread_labels` com a sugestão como dica; validar sem classificar todos é recusado; com a classificação, grava a baixa com ela.
- [x] "Descartada" grava linha `waste` com motivo da lista unificada e justificativa de 10 caracteres ou mais, sem PIN; "Saída sem leitura" grava `count_consumption`.
- [x] Pote acima do saldo em mais de 5% é pendência obrigatória; aceito, grava a sobra e, se pedido, deixa a etiqueta aguardando impressão.
- [x] Sobra do semi olha só o "Sem lote".
- [x] Etiqueta usada achada informa a última saída; "devolver" é recusado para leitura e perda; perda estornada antes, a pendência some.
- [x] O estorno da leitura registrado na conferência sai na validação, com a senha conferida ali, tudo ou nada.
- [x] Relatório separa as descartadas da saída sem leitura (`discarded` e `without_reading`, já separados desde a Stock-Count 30).
- [x] Migração sobe e desce (`downgrade -1` com confirmação do usuário); nada de outra empresa entra; suíte completa e `check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/stock_count/test_unread_labels.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Porção guardada no marco, não lida, em estoque; lote dentro da validade | `unread_labels` com `suggested = left_without_reading` |
| 02 | O mesmo com lote vencido | `suggested` = "Descartada" (hoje `expired_loss`; valor pendente) |
| 03 | Validar sem `unread_labels`, ou classificando só uma de duas | `409 VALIDATION_PENDINGS` com a etiqueta sem classificação; nada gravado (Q4C) |
| 04 | Validar classificando as duas, uma diferente da sugestão | `outcome` da escolha; "Saída sem leitura" grava `count_consumption` e "Descartada" grava `waste` com motivo e justificativa (Revisão 1; pendente de decisão) |
| 04a | "Descartada" de lote no prazo; com justificativa de 9 caracteres; sem motivo; sem PIN no corpo | Aceita; `422 VALIDATION_ERROR`; `422 VALIDATION_ERROR`; aceita (D4: sem PIN) |
| 05 | Pote esperado e não lido, com 2 kg no lote | `unread_labels` com `portioning = whole` e 2 kg; validado com a classificação, sai o saldo do lote |
| 06 | Porção não lida que foi lida depois do marco, antes da validação | Fora da lista (já saiu) |
| 07 | `unread_labels` com etiqueta que não está na lista | `422 PENDING_ITEM_INVALID` |
| 08 | Etiqueta devolvida por alguém e não achada (128, histórico) | Continua em `returns_not_found` do relatório |
| 09 | Relatório com uma descartada e uma `missing` | Descartadas (hoje `expired`) e `without_reading` separados |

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
| 20 | Admin registra o estorno da leitura (`read_reversals`) e valida com a senha certa; com a senha errada | `reversal` da leitura e baixa na mesma transação; `422 INVALID_PASSWORD` e nada gravado (D5; **pendente de aprovação do contrato**) |
| 20a | Admin estorna a leitura pela rota da Inventory 38 antes de validar | A pendência some; validar sem ela |
| 21 | Etiqueta que saiu por perda pelo lote | `exit = loss`; `return` recusado |
| 22 | Etiqueta baixada por contagem anterior | `exit = count`; `return` grava `count_surplus` como hoje |
| 23 | Etiqueta descartada | `exit = discard`; `return` aceito |
| 24 | `justify` em qualquer saída | Nada gravado no livro, como hoje |
| 25 | `unread_labels` ou `irregular_pots` com etiqueta de outra empresa | `422 PENDING_ITEM_INVALID`; nada gravado |
| 26 | Duas validações da mesma contagem em paralelo, com pote irregular aceito | Uma grava; a outra devolve a contagem concluída (T15 da Stock-Count 16), sem gravar duas vezes |
