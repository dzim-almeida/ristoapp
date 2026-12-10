# Inventory 38 — Leitura da etiqueta como baixa total e estorno da leitura pelo admin

> **Revisão 1 (2026-12-06) — implementação:** (1) Caso 15: a leitura que deixou de ser a última da etiqueta (estornada e lida de novo) recusa com `LABEL_REVERSAL_NOT_ALLOWED` **antes** de `LABEL_USE_ALREADY_REVERSED`; sem essa ordem o caso daria "já estornada". O caso 14 (duas vezes) segue em `LABEL_USE_ALREADY_REVERSED`. (2) O estorno **não** marca `origin_corrected` no lote da OP e a linha de estorno não leva a origem `production`; a leitura estornada some do `remaining` de `get_reference_label_uses` (a OP a trata como devolvida). O resto da leitura dentro da OP fica na Production 22. (3) O arquivo `test_label_return_api.py` saiu e os auxiliares dos testes (`used`, `expire`, `order`, `read_in_order`) foram para `tests/modules/inventory/label_helpers.py`, que também traz `legacy_return` e `legacy_pot_read`: gravam o que a devolução e a leitura parcial gravavam, para os testes da contagem (Stock-Count 28) e da produção partirem do histórico antigo. O caso 36 do `test_label_lookup_api.py` (aviso de validade pela correção) saiu; o `test_the_alerts_of_validity` da produção grava a correção direto na linha. (4) `add_label_return` e os campos `corrects_use_id` e `expiry_alert` do modelo ficam: leitura do histórico antigo (D4, D5). (5) Sem migração. (6) Arquivos formatados com `ruff format`: nenhum, porque todos já falhavam no `--check` antes da edição.

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-06) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 37 (data do estorno), Inventory 39 (perda pelo lote, para `LabelExitKind.LOSS`) |
| Bloqueia     | Stock-Count 31, Production 22, Operational 12, Inventory 41, Inventory 42, Production 23, Operational 13 |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 94, 99, 120, 123 a 125, 139, 148 e 151 a 153, 159 (Revisão 7; revisam a 120 e a exigência de quantidade); [ADR-003](../../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.4 e §5.3; [planejamento do CMV](../../../docs/stock-count/archive/PLANEJAMENTO-CMV.md) §8 (D3) e §15.2; respostas do usuário de 2026-12-06: Q10A (aplicada; alterações no `operational` aprovadas), Q9A (aplicada) |

## 1. Objetivo

A leitura de uma etiqueta passa a ser **baixa total** (151): sem quantidade, sem sobra e sem devolução. Na porção, sai a porção; no **pote** de lote inteiro, sai **o saldo inteiro do lote**, porque a leitura do pote só acontece quando ele acaba (153). A leitura feita por engano é corrigida pelo **admin, com estorno da linha** (152), com a data da Inventory 37 (148). No app, só admin e estoquista leem (159). O contrato da contagem ganha a **nova etiqueta do pote** que a Stock-Count 31 pede na pesagem irregular (153).

## 2. Escopo

**Dentro do escopo**
- `LabelUseRequest` sem `quantity` e sem `corrects_use_id`; `use_label` com baixa total.
- Saem a devolução e a sobra: rotas, serviços, schemas e erros só deles; as operações `return` e `leftover` do lote do aparelho (chamador).
- `POST /inventory/label-uses/{use_id}/reversal` (admin, senha e motivo).
- `LabelUseOut` e `LabelInfoOut` sem os campos de devolução e sobra, com os de estorno.
- `POST /inventory/label-uses` só para admin e estoquista.
- `CountLotLine.reissue_label` em `post_stock_count` (§6.5).

**Fora do escopo**
- Leitura dentro da OP e o parâmetro `reference` de `use_label`: Production 22 (§8).
- Alertas de validade da leitura corrigida (125, 140): ficam sem alerta novo aqui (não há mais correção); a rota e as leituras saem na Production 22.
- Pendências da contagem (etiqueta não lida, usada achada, pote irregular): Stock-Count 31.
- Telas: Inventory 41, Production 23, Operational 13.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/schemas/label_uses.py` | alterar | §5; saem `LabelReturnRequest`, `LabelLeftoverRequest`, `LabelReturnOut`, `LabelLeftoverOut` |
| `backend/src/modules/inventory/services/label_uses.py` | alterar | `use_label` (§6.1); `reverse_label_use` (§6.3); saem `return_label`, `label_leftover`, `_correction`, `_return_refusal`, `_is_late`, `_whole_quantity`, `_return_row`; `build_use_outs` e `get_label` (§6.4) |
| `backend/src/modules/inventory/routers/label_uses.py` | alterar | Saem `/return` e `/leftover`; entra `/reversal`; `POST /label-uses` com `InventoryWriterContext` |
| `backend/src/modules/inventory/services/count_ledger.py` | alterar | `reissue_label` (§6.5) |
| `backend/src/modules/inventory/services/count_reads.py` | alterar | Campo `reissue_label` em `CountLotLine`; `LabelExitKind`, `LabelExit`, `get_label_exits` (§6.6) |
| `backend/src/modules/inventory/database/repository.py` | alterar | `label_exits`, uma consulta |
| `backend/src/modules/inventory/errors.py` | alterar | Entram `LABEL_USE_ALREADY_REVERSED`, `LABEL_REVERSAL_NOT_ALLOWED`; saem os erros só da quantidade, devolução, sobra e correção (`LABEL_QUANTITY_REQUIRED`, `LABEL_QUANTITY_EXCEEDS_LOT`, `LABEL_QUANTITY_NOT_ALLOWED`, `LABEL_QUANTITY_INVALID`, `LABEL_RETURN_EXPIRED`, `LABEL_RETURN_COUNTED`, `LABEL_RETURN_EXCEEDS_USE`, `LABEL_RETURN_NOT_ALLOWED`, `LABEL_LEFTOVER_INVALID`, `LABEL_CORRECTION_INVALID`), conferindo com `grep` que ninguém mais os usa |
| `backend/src/modules/inventory/constants.py` | alterar | Sai `LABEL_RETURN_HOURS` |
| `backend/src/modules/inventory/public.py` | alterar | Saem `return_label`, `label_leftover` e os schemas deles; entram `reverse_label_use`, `LabelExitKind`, `LabelExit`, `get_label_exits` |
| `backend/src/modules/operational/schemas.py`, `services/labels.py`, `routers/protected.py` | alterar (chamador) | O lote do aparelho fica só com leituras: saem `LabelReturnOperation`, a sobra (`use_index`, Operational 11), `quantity` e `corrects_use_id` |
| `backend/tests/modules/inventory/test_label_use_total.py` | criar | §10, casos 01 a 08 |
| `backend/tests/modules/inventory/test_label_use_reversal.py` | criar | §10, casos 09 a 20 |
| `backend/tests/modules/inventory/test_count_reissue_label.py` | criar | §10, casos 21 a 23 |
| `backend/tests/modules/inventory/test_label_exits.py` | criar | §10, casos 24 e 25 |
| `backend/tests/modules/inventory/test_label_use_api.py`, `test_label_use_concurrency.py`, `test_label_lookup_api.py`, `test_lot_labels.py` | alterar | Saem os casos de quantidade no lote inteiro, de correção e os campos de devolução e sobra das saídas |
| `backend/tests/modules/inventory/test_label_return_api.py` | remover | Devolução e sobra (151) |
| `backend/tests/modules/operational/test_operational_labels.py` | alterar | Saem `return`, `leftover` e `use_index` do lote |
| `backend/tests/test_architecture.py` | alterar | Contrato do `inventory` |

**Testes existentes que quebram:** os de quantidade no lote inteiro (decisão 120), de devolução e prazo (123 a 125, 139), de sobra (99), de correção da OP (125) e do lote do aparelho com devolução e sobra (Operational 09 e 11). Conferir com `grep -rn "return\b\|leftover\|corrects_use_id\|\"quantity\"" backend/tests/modules/inventory backend/tests/modules/operational`.

## 4. Contrato da API

Prefixo `/api/v1/inventory`, sem cache.

> **Contrato aprovado (Q9A, 2026-12-06):** as mudanças de contrato desta seção estão aprovadas pelo usuário, como listadas na tabela "Endpoints da série" do índice do `stock-count`.

| Rota | Papéis | Corpo | Resposta | Erros |
|------|--------|-------|----------|-------|
| `POST /label-uses` | admin, estoquista | `LabelUseRequest` | `201` `LabelUseOut` | Os de hoje, menos os de quantidade; `422` com `quantity` ou `corrects_use_id` (`extra="forbid"`); cozinheiro: `403 FORBIDDEN_ROLE` |
| `POST /label-uses/{use_id}/reversal` | admin | `LabelUseReversalRequest` | `201` `LabelUseOut` (com `reversed=true`) | `404 LABEL_USE_NOT_FOUND`; `422 INVALID_PASSWORD` (nunca 401, como o estorno de movimentação); `409 LABEL_USE_ALREADY_REVERSED` ("Esta leitura já foi estornada."); `409 LABEL_REVERSAL_NOT_ALLOWED` ("A etiqueta já voltou ao estoque ou foi usada de novo.") |
| `POST /label-uses/{id}/return` e `/leftover` | — | — | **Removidas** (151) | — |
| `GET /labels/by-code`, `GET /lots/{id}/label-uses` | como hoje | — | Com os campos de §5 | Os de hoje |

O aparelho continua lendo pelo lote (`POST /operational/labels/batch`), agora só com leituras.

## 5. Schemas

```python
class LabelUseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lot_id: uuid.UUID
    portion_number: PortionNumber  # in the QR link and at the end of the label code


class LabelUseReversalRequest(BaseModel):
    """Count decision 152: the admin reverses a reading made by mistake."""

    model_config = ConfigDict(extra="forbid")

    password: str = Field(repr=False)  # as typed, never stripped
    reason: Justification
```

`LabelUseOut`: saem `remaining_quantity`, `can_return`, `needs_password`, `return_refusal` e `can_label_leftover`; ficam `returns` e `returned_quantity` só como histórico das devoluções antigas; entram:

```python
    reversed: bool  # the reading line was reversed (count decision 152)
    can_reverse: bool  # admin only, now
    reversal_refusal: str | None  # error code when an admin cannot reverse it
```

`LabelInfoOut`: sai `needs_quantity`; `uses` passa a ser "leituras desta etiqueta não estornadas, a mais nova primeiro" (o admin estorna dali).

## 6. Especificação técnica

### 6.1. Baixa total (151 e 153)

```python
    if locked.is_whole:
        quantity = locked.lot.balance  # the pot is read only when it is finished (count decision 153)
    else:
        quantity = portion.quantity
    ...
    portion.status = PortionStatus.USED  # always: one reading, the whole label
```

As recusas de hoje continuam (etiqueta usada, trocada, sem impressão confirmada, lote vencido, lote sem saldo). A linha é `label_use` (ou `production_use` com a referência, até a Production 22).

### 6.2. Quem lê no app (159)

`POST /label-uses` passa de `CurrentContext` a `InventoryWriterContext`. O cozinheiro lê só pelo aparelho, com PIN (Operational 12).

### 6.3. Estorno da leitura (152)

`reverse_label_use(session, ctx, use_id, payload)`, só admin:

1. Leitura não encontrada (ou de outra empresa): `LABEL_USE_NOT_FOUND`. Senha antes das travas, como `reverse_movement`.
2. Trava item, lote e porções (ordem da decisão 20).
3. Linha da leitura já estornada: `LABEL_USE_ALREADY_REVERSED`.
4. Leitura com devolução antiga, porção que não está `USED` por esta leitura, ou pote que voltou a ter saldo depois dela: `LABEL_REVERSAL_NOT_ALLOWED`.
5. Grava `reversal` com `reversal_of_id` = a linha da leitura, valor e custo da original (como `reverse_movement`), `average_cost_after` = `replay_average(..., skip=original.id)`, partes de volta ao lote (e à porção), e `effective_at` = `reversal_effective_at` (Inventory 37). Vale também para a leitura feita dentro de uma OP (linha com origem `production`): é o único estorno aceito nela.
6. Porção (ou etiqueta do pote) volta a `STORED`; `check_portioned_lot`. Lote vencido é aceito: a verdade volta ao livro, e o próximo passo é o descarte (D2).

### 6.4. Saídas

`build_use_outs` calcula `reversed` pelo vínculo de estorno da linha (`repository.reversal_links`), `can_reverse` = admin e sem recusa, e `reversal_refusal` com o código da recusa de §6.3.

### 6.5. Nova etiqueta do pote na contagem (153)

`CountLotLine` ganha `reissue_label: bool = False`. Em `post_stock_count`, depois de gravar a diferença do pote, se `reissue_label` e o lote ficou com saldo, a etiqueta do lote inteiro vai para `LABEL_PENDING` (a impressão confirmada a devolve a `STORED`, como hoje). O estorno da contagem refaz a situação pelo saldo (`_settle_whole_label`).

### 6.6. Última saída de uma etiqueta (para a Stock-Count 31)

```python
class LabelExitKind(StrEnum):
    READING = "reading"  # label_use or production_use of a reading: the admin reverses it (152)
    LOSS = "loss"  # a lot loss (Inventory 39): the admin reverses it (160)
    DISCARD = "discard"  # an expired lot discarded: not reversible
    COUNT = "count"  # written off by a validated count


@dataclass(frozen=True, slots=True)
class LabelExit:
    kind: LabelExitKind
    use_id: uuid.UUID | None  # READING only
    movement_id: uuid.UUID  # the line that took it out


async def get_label_exits(
    session: AsyncSession, ctx: TenantContext, portion_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, LabelExit]:
    """The line that took each used label out of the stock, by its last allocation. Labels in stock,
    and ids of other companies, are absent. One query."""
```

A Stock-Count 31 usa para dizer ao validador como corrigir a etiqueta "usada" achada na contagem (155).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Ler o pote baixa o saldo inteiro do lote | 153: a baixa do pote só acontece quando ele acaba; 151: sem quantidade |
| D2 | O estorno da leitura aceita lote vencido | A leitura errada tirou do livro algo que está na geladeira; o descarte vem depois, com justificativa (163) |
| D3 | O estorno é uma linha `reversal` pelo valor da original, não um `label_return` pelo custo do momento | 152 fala em estorno da linha; é o mesmo desenho de `reverse_movement` (Transactions 04) |
| D4 | O histórico das devoluções e sobras antigas fica visível (`returns`), sem ação | As linhas `label_return` continuam no livro |
| D5 | A tabela `stock_label_returns` fica, sem novas gravações | Apagar dados de histórico pede migração e não traz ganho |

## 8. Ajustes em outras specs

- **Inventory 30** (concluída): nota de revisão "leitura sem quantidade, sem devolução e sem sobra; o admin estorna a leitura (Inventory 38; decisões 151 e 152)".
- **Operational 09** e **Operational 11** (concluídas): nota de revisão "o lote do aparelho fica só com leituras (Inventory 38)".
- **Production 22** (esta série): tira a leitura dentro da OP e o parâmetro `reference` de `use_label`.

## 9. Critérios de aceite

- [ ] A leitura da porção baixa a porção; a do pote baixa o saldo inteiro do lote; nenhuma aceita quantidade.
- [ ] Devolução e sobra não existem mais na API do app nem no lote do aparelho.
- [ ] O admin estorna uma leitura feita por engano, com senha e motivo; a etiqueta volta a "Guardada" e o saldo volta.
- [ ] O estorno segue a data da Inventory 37 e recusa leitura já estornada ou etiqueta usada de novo.
- [ ] Cozinheiro recebe `403` ao ler pelo app.
- [ ] `reissue_label` deixa a etiqueta do pote aguardando impressão.
- [ ] Suíte completa e `check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/inventory/test_label_use_total.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Porção de 0,5 kg lida | `label_use` −0,5 kg; porção `USED` |
| 02 | Pote de lote inteiro com 3,2 kg lido | `label_use` −3,2 kg; lote esgotado; etiqueta `USED` |
| 03 | Corpo com `quantity`; com `corrects_use_id` | `422` |
| 04 | Recusas de hoje (usada, trocada, sem impressão, vencida, lote sem saldo) | Mesmos códigos |
| 05 | Estoquista lê | `201` |
| 06 | Cozinheiro lê pelo app | `403 FORBIDDEN_ROLE`, nada gravado |
| 07 | `POST .../return` e `.../leftover` | `404` (rotas removidas) |
| 08 | Lote do aparelho com uma operação `return` ou `leftover` | `422` |

**`tests/modules/inventory/test_label_use_reversal.py`**

| # | Caso | Esperado |
|---|------|----------|
| 09 | Admin estorna a leitura do caso 01 | `reversal` +0,5 kg pelo valor da original; porção `STORED`; `reversed=true` |
| 10 | Estorno da leitura do pote do caso 02 | Lote com 3,2 kg; etiqueta `STORED` |
| 11 | Senha errada | `422 INVALID_PASSWORD`; nada gravado |
| 12 | Motivo com menos de 10 caracteres | `422` |
| 13 | Estoquista; cozinheiro | `403` |
| 14 | Estornar duas vezes, em sequência e em paralelo | `409 LABEL_USE_ALREADY_REVERSED` no segundo; uma linha de estorno só (índice único de `reversal_of_id`) |
| 15 | Porção estornada e lida de novo; estornar a primeira leitura | `409 LABEL_REVERSAL_NOT_ALLOWED` |
| 16 | Leitura antiga com devolução | `409 LABEL_REVERSAL_NOT_ALLOWED` |
| 17 | Leitura anterior a uma contagem validada do insumo (148) | `effective_at` = agora |
| 18 | Leitura feita dentro de uma OP (`production_use` com origem) | Estornada por esta rota; `POST /movements/{id}/reversal` continua recusando |
| 19 | Lote vencido | Estorno aceito; lote volta com saldo e segue vencido |
| 20 | Leitura de outra empresa | `404 LABEL_USE_NOT_FOUND` |

**`tests/modules/inventory/test_count_reissue_label.py`**

| # | Caso | Esperado |
|---|------|----------|
| 21 | `post_stock_count` com pote de 2 kg pesado em 3 kg e `reissue_label=True` | `count_surplus` +1 kg; etiqueta `LABEL_PENDING` |
| 22 | A mesma linha com `reissue_label=False` | Etiqueta `STORED` |
| 23 | Estorno da contagem do caso 21 | Saldo 2 kg; etiqueta `STORED` |

**`tests/modules/inventory/test_label_exits.py`**

| # | Caso | Esperado |
|---|------|----------|
| 24 | Etiquetas que saíram por leitura, perda pelo lote, descarte e contagem; uma guardada | `READING` (com `use_id`), `LOSS`, `DISCARD`, `COUNT`; a guardada ausente |
| 25 | Etiqueta de outra empresa | Ausente |
