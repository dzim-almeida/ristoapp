# Stock-Count 17 — Estorno da contagem

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Backend (FastAPI) |
| Dependências | Stock-Count 16, Inventory 28 (`reverse_stock_count`) |
| Bloqueia     | Stock-Count 18, Stock-Count 20 (frontend) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 114, 129 e 130; [acordo da baixa](../../../docs/stock-count/archive/ACORDO-BAIXA.md) decisões 56 a 58 (mantidas pela 114); casos C24 e C25 |

> **Revisão 3 (2026-12-23) — Troca de unidade ([Stock-Count 44](./SPEC-44-ITEM-REPLACEMENT-STOCK-COUNT.md)):** estornar ou corrigir uma contagem que mediu um insumo trocado depois dela responde `409 COUNT_ITEM_REPLACED`.

> **Revisão 2 (2026-12-03) — migração:** `downgrade -1` da `37914b890e16` verificado no Postgres local da sessão na nuvem, com autorização do usuário: a série desceu do `37914b890e16` (head) até o `6eefddedecbd`, uma migração por vez, subiu de novo até o head e o `alembic check` ficou limpo. Banco vazio, só para a migração; os `downgrade` que recusam com dados não foram exercitados com linhas.

> **Revisão 1 (2026-12-02), na implementação:** (1) o estorno trava os insumos (`lock_stock_items`) **antes** de procurar contagem posterior: uma validação concorrente de outra contagem, sem diferença, não passa despercebida (ela trava os mesmos insumos e, se vier depois, acha o estorno depois do marco e pede recontagem); (2) migração `37914b890e16`.

## 1. Objetivo

O admin estorna uma contagem validada, inteira, com senha e justificativa. O estorno desfaz no livro-razão tudo o que a validação gravou (bruto, "Sem lote", potes e etiquetas), com a data do fato = corte da contagem. A contagem continua Concluída e imutável, ganha a marca "Estornada" e o evento na trilha. O `last_counted_at` dos insumos volta à contagem anterior não estornada.

## 2. Escopo

**Dentro do escopo**
- `POST /stock-count/executions/{id}/reversal` (admin), com senha e motivo.
- Recusas: contagem não concluída, já estornada, contagem posterior do mesmo insumo (57), sobra que ficaria negativa (57, 129), etiqueta devolvida pela contagem que mudou depois (129).
- Marca "Estornada" na execução (lista e detalhe) e evento `reversed` na trilha.
- Contagens estornadas deixam de valer como "última contagem" (janela do aviso de consumo da Stock-Count 16 e `last_counted_at`).

**Fora do escopo**
- Tela do estorno: Stock-Count 20. "Estornada" e a idade da última contagem completa na Visão Geral (R19): Stock-Count 18.
- Estornar parte da contagem (o acordo só prevê a inteira, 56).
- Desfazer o estorno.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/database/model.py` | alterar | §6.1 |
| `backend/alembic/versions/37914b890e16_stock_count_add_reversal.py` | criar | A partir de `a6c2d9e47b15` |
| `backend/src/modules/stock_count/database/repository.py` | alterar | Contagens posteriores e anteriores do insumo, sem as estornadas (§6.3) |
| `backend/src/modules/stock_count/services/reversal.py` | criar | O estorno (§6.4) |
| `backend/src/modules/stock_count/services/executions.py` | alterar | Campos novos de saída (§5) |
| `backend/src/modules/stock_count/schemas/executions.py`, `results.py` | alterar | §5 |
| `backend/src/modules/stock_count/routers/executions.py`, `errors.py`, `README.md` | alterar | §4 |
| `backend/tests/modules/stock_count/test_reversal_api.py` | criar | §10 |

Conferido no código (2026-12-02):
- `reverse_stock_count(session, ctx, reference, *, reason, previous_counted_at)` trava insumos e lotes, recusa contagem já estornada (`CountReversalConflictError`), contagem posterior com linha no livro (`CountSupersededError.item_ids`), etiqueta devolvida que mudou (`CountReversalLabelError.portion_ids`) e saldo negativo (`CountReversalBalanceError.item_ids`, `lot_ids`); refaz a média sem o conjunto, volta as etiquetas e grava `last_counted_at = previous_counted_at`. Não faz `commit`.
- O `CountSupersededError` só enxerga contagem posterior **com linha**. Uma contagem posterior sem diferença também mediu o insumo depois deste ajuste: o `stock_count` precisa olhar as próprias execuções (D1).
- `last_counted_at` só é gravado pela contagem (`post_stock_count` grava o `marked_at`, se for mais recente).
- Senha: `verify_user_password` do `auth.public`, antes de qualquer trava (Argon2 é lento), como em `inventory.services.movements.reverse_movement`.

## 4. Contrato da API

| Rota | Mudança |
|------|---------|
| `POST /stock-count/executions/{id}/reversal` (admin) | Nova. Corpo §5. `200` com `ExecutionOut` |
| `GET /stock-count/executions` e `GET .../{id}` | Ganham `reversed_at`, `reversed_by_name` (só no detalhe) e `reversal_reason` (só no detalhe) |

**Erros novos** (mensagens para o usuário final):

| Código | Status | Mensagem |
|--------|--------|----------|
| `INVALID_PASSWORD` | `422` | "Senha incorreta." (`field = password`) |
| `COUNT_ALREADY_REVERSED` | `409` | "Esta contagem já foi estornada." |
| `COUNT_SUPERSEDED` | `409` | "Há uma contagem posterior destes insumos. Estorne a posterior antes." (`details`: os insumos) |
| `COUNT_REVERSAL_BALANCE` | `409` | "Desfazer a contagem deixaria o estoque negativo." (`details`: os insumos) |
| `COUNT_REVERSAL_LABELS` | `409` | "Etiquetas devolvidas por esta contagem já foram lidas ou descartadas." (`details`: "Insumo: CÓDIGO-ETIQUETA") |

Contagem que não está Concluída: `409 EXECUTION_STATUS_INVALID` (já existe). Outra empresa: `404`. Estoquista: `403`.

## 5. Schemas

```python
class ReversalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: Annotated[str, StringConstraints(min_length=1, max_length=PASSWORD_MAX_LENGTH)] = Field(repr=False)
    reason: Reason  # 3 a 500 caracteres, sem espaços nas pontas
```

`ExecutionListOut` ganha `reversed_at: datetime | None`. `ExecutionOut` ganha `reversed_by_name: str | None` e `reversal_reason: str | None`.

## 6. Especificação técnica

### 6.1. Model e migração

`stock_count_executions`: `reversed_at` (nula), `reversed_by` (FK `users`, `RESTRICT`, nula), `reversed_by_name` (150, nula), `reversal_reason` (500, nula). `CHECK reversal_consistent`: as quatro nulas juntas, e preenchidas só com `status = 'completed'`. `EventType.REVERSED = "reversed"` e o `CHECK event_type_valid` refeito. O downgrade desfaz na ordem inversa e falha se houver evento `reversed` (o `CHECK` antigo o recusaria): é o esperado num banco local.

### 6.2. Ordem do estorno

1. Execução da empresa (`404`), travada.
2. Não `completed` → `EXECUTION_STATUS_INVALID`; já estornada → `COUNT_ALREADY_REVERSED`.
3. Senha (`verify_user_password`) → `INVALID_PASSWORD`, com log de aviso sem a senha. Antes das travas dos insumos.
4. Contagem posterior (D1) → `COUNT_SUPERSEDED`.
5. `reverse_stock_count(reference=(stock_count, execution.id, CT-NNNN), reason=f"Estorno da contagem CT-NNNN: {reason}", previous_counted_at)`, com as exceções mapeadas para os erros da §4 (`CountReversalConflictError` → `COUNT_ALREADY_REVERSED`).
6. Grava `reversed_*`, evento `reversed` (`details = {lines, items}`), `commit` e log.

### 6.3. Leituras do repository

- `later_counts(company_id, execution_id, stock_item_ids, marked_at)`: insumos desta contagem que outra execução Concluída e **não estornada** mediu depois (rodada viva com `marked_at` maior que o desta contagem para o mesmo insumo, item `counted`).
- `previous_marked_at` (Stock-Count 16) passa a ignorar as execuções estornadas. Serve ao estorno (`previous_counted_at`: o insumo sem contagem anterior volta a `None`) e à janela do aviso de consumo.

### 6.4. O que o estorno grava

Uma linha `reversal` por linha da contagem, pelo `inventory` (Inventory 28): bruto e "Sem lote" com a diferença oposta; etiqueta baixada volta a `stored`; devolvida volta a `used`; pote desfaz a diferença no lote. Data do fato = a da linha original (o corte). A contagem sem linhas só move o `last_counted_at`. Nada muda nas linhas da contagem (`stock_count_items`, rodadas, etiquetas): o que ela gravou fica como histórico (D2).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Contagem posterior = outra execução Concluída e não estornada que mediu o insumo depois do marco desta, **com ou sem linha** | Uma contagem posterior sem diferença confirmou o saldo que inclui este ajuste; desfazê-lo a deixaria errada sem aviso |
| D2 | O estorno não apaga `written_*` nem `outcome*` | A trilha mostra o que foi gravado e depois estornado; o relatório (Stock-Count 18) ignora as estornadas |
| D3 | Já estornada responde `409`, não a mesma execução | Pede senha; repetir em silêncio esconderia um clique duplo que o admin deveria ver |
| D4 | Senha conferida antes da contagem posterior e das travas | Argon2 é lento; sem senha certa, nada do estoque é lido |
| D5 | O motivo vai para as linhas do livro como "Estorno da contagem CT-NNNN: motivo", cortado em 500 | Movimentações mostra o porquê sem abrir a contagem |

## 8. Ajustes em outras specs

- Stock-Count 16 (concluída): nota sobre `previous_marked_at` sem as estornadas.

## 9. Critérios de aceite

- [x] Estornar desfaz no livro tudo o que a validação gravou, com a data do corte, e o saldo volta ao de antes da validação.
- [x] Etiqueta baixada volta a Guardada; devolvida volta a Usada; saldo do lote = soma das etiquetas.
- [x] Contagem posterior, etiqueta devolvida e lida de novo, sobra que ficaria negativa e senha errada não gravam nada.
- [x] `last_counted_at` volta à contagem anterior não estornada.
- [x] Migração, suíte completa e `check_harness.py` verdes.

## 10. Casos de teste

**`test_reversal_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Bruto 10 kg contado 7 kg, validado, estornado | `reversal` +3 kg, R$ +60,00, `effective_at` = corte; saldo 10 kg; `reversed_*`; evento |
| 02 | Contagem sem diferença | Nenhuma linha; `last_counted_at` volta |
| 03 | `last_counted_at` com contagem anterior; e anterior estornada | Volta ao marco da anterior; à de antes dela |
| 04 | **C24:** semi com uma porção baixada e outra devolvida | Baixada `stored`, devolvida `used`; saldo = etiquetas |
| 05 | **C25:** porção devolvida pela contagem e lida de novo | `409 COUNT_REVERSAL_LABELS` com o código; nada gravado |
| 06 | Pote pesado acima e lido até o fim depois | `409 COUNT_REVERSAL_BALANCE` |
| 07 | Contagem posterior do insumo, com linha; sem linha | `409 COUNT_SUPERSEDED` com o nome, nos dois |
| 08 | Posterior estornada antes | Estorna |
| 09 | Senha errada; motivo curto | `422 INVALID_PASSWORD`; `422 VALIDATION_ERROR`; nada gravado |
| 10 | Não concluída; já estornada | `409 EXECUTION_STATUS_INVALID`; `409 COUNT_ALREADY_REVERSED` |
| 11 | Estoquista; outra empresa | `403`; `404` |
| 12 | Lista e detalhe | `reversed_at` na lista; `reversed_by_name` e `reversal_reason` no detalhe |
| 13 | Janela do aviso de consumo depois do estorno da anterior | Começa na contagem de antes |
| 14 | Contagem em andamento com o insumo, estorno no meio | A validação dela pede recontagem (`reversal`) |
