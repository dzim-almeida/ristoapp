# Inventory 29 — Data do recebimento, Movimentações restritas e perda declarada

> **Revisão 6 (2026-12-06) — Inventory 40:** Saída, Perda e Ajuste manuais voltam (decisão 164 revê a 102); `MANUAL_MOVEMENT_NOT_ALLOWED` sai e `purchase_body` volta a `create_movement_body`.

> **Revisão 5 (2026-12-06) — Inventory 39:** a perda declarada grava no livro (linha `waste`, causa e justificativa) e só o admin corrige, por estorno (decisões 160 e 106 revista). As rotas `POST`, `GET`, `PATCH` e `DELETE /inventory/declared-losses` saem e respondem `404`; a leitura da aba (`list_declared_loss_rows`) segue, com `can_edit` sempre falso.

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-01) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 28 |
| Bloqueia     | Production 20 (cancelar com perda), Inventory 33, Stock-Count 16, Stock-Count 18, Operational 09, Transactions 20 e Inventory 32 (frontend) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 81, 102, 104 a 107, 114, 130 e 138 |

---

> **Revisão 3 (2026-12-03) — leitura da aba:** a [Inventory 35](./SPEC-35-DECLARED-LOSS-ROWS-INVENTORY.md) acrescenta ao contrato `list_declared_loss_rows` (com canceladas, causa, busca e origem) e `list_declared_loss_actors`, lidas pela aba "Perdas declaradas" da [Stock-Count 27](../../stock-count/completed/SPEC-27-DECLARED-LOSSES-VIEW-STOCK-COUNT.md). A rota `GET /inventory/declared-losses` não muda.

> **Revisão 2 (2026-12-03) — migração:** `downgrade -1` da `d1f90a52c6b8` verificado no Postgres local da sessão na nuvem, com autorização do usuário: a série desceu do `37914b890e16` (head) até o `6eefddedecbd`, uma migração por vez, subiu de novo até o head e o `alembic check` ficou limpo. Banco vazio, só para a migração; os `downgrade` que recusam com dados não foram exercitados com linhas.

> **Revisão 1 (2026-12-01) — implementação:** (1) feita **antes** da Production 20, que depende da perda declarada para cancelar com perda; a ordem recebida punha depois. (2) `DECLARED_LOSS_QUANTITY_INVALID` no lugar de `QUANTITY_NOT_EXACT`. (3) `POST /movements` confere o papel antes do corpo. (4) `test_lots_concurrency.py` foi apagado e os testes das três ações manuais saíram: só exercitavam rotas que não existem mais; a ordem de alocação segue coberta pela OP até a Production 20. (5) Erros que só elas usavam saíram de `errors.py`. Provas por mutação: 16, todas mortas. `downgrade -1` não verificado. O frontend ainda mostra as ações antigas até a Transactions 20.

> **Revisão 4 (2026-12-04) — F13 da verificação ponta a ponta, aprovada pelo usuário:** `GET /inventory/movements` ordena pela data do fato (`effective_at` decrescente) e desempata pela ordem do livro (`entry_number`). Saldo e custo médio seguem a gravação (decisão 130), e o período segue filtrando por lançamento. O caso 03 passa a esperar, na lista, a Entrada de hoje, o saldo inicial de hoje e, por último, a recebida há 30 dias.

> **Revisão 5 (2026-12-05) — Inventory 39 do dashboard (superada pela Revisão 5 da CAL acima e pela Inventory 45):** o valor das perdas passava a ser o custo gravado na declaração ([Inventory 39](./SPEC-45-LOSSES-BY-CAUSE-INVENTORY.md)), no lugar da estimativa pelo custo médio de agora.

## 1. Objetivo

À mão, só entra compra, com a data em que chegou. A perda do bruto passa a ser **declarada**: explica o consumo e não baixa.

## 2. Escopo

**Dentro do escopo**
- `received_at` na Entrada, gravado como data do fato.
- `MANUAL_MOVEMENT_NOT_ALLOWED` para Saída, Perda e Ajuste; estorno manual só da Entrada.
- Perda declarada: declarar, corrigir, cancelar, listar, e o contrato para a OP, o aparelho e o relatório.

**Fora do escopo**
- Comparar o recebimento com a medição: Stock-Count 16. Alerta da 107 e valores no relatório: Stock-Count 18. Movimentações do cozinheiro: Inventory 33. Aparelho: Operational 09. Telas.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/database/model.py`, `database/repository.py` | alterar | `StockDeclaredLoss` e consultas |
| `backend/alembic/versions/<rev>_inventory_create_declared_losses.py` | criar | A partir de `c8e4713b5a90` |
| `backend/src/modules/inventory/schemas/movements.py`, `services/movements.py`, `routers/movements.py` | alterar | Só a Entrada; `received_at`; `MovementOut.effective_at` |
| `backend/src/modules/inventory/constants.py` | alterar | `REVERSIBLE_TYPES = {"purchase"}`; limites da perda |
| `backend/src/modules/inventory/schemas/declared_losses.py`, `services/declared_losses.py`, `routers/declared_losses.py` | criar | §4 e §6 |
| `backend/src/modules/inventory/errors.py`, `public.py`, `README.md`; `backend/src/main.py` | alterar | Erros, contrato e router |
| `backend/tests/modules/inventory/` | alterar e criar | Remover os testes das três ações; montar o cenário deles direto no livro; §10 |

Conferido no código (2026-12-01): o corpo é discriminado por `movement_type`; `REVERSIBLE_TYPES` tem os quatro tipos; a compra de semi já é recusada (`SEMI_PREPARED_PURCHASE_NOT_ALLOWED`); o estorno copia `effective_at` (Inventory 28); só `movements.py` usa as recusas de separado, vencido e saldo livre. O saldo inicial entra pelo cadastro do insumo e não muda.

## 4. Contrato da API

| Rota | Papéis | Mudança |
|------|--------|---------|
| `POST /inventory/movements` | admin, estoquista | Só `purchase`. Outro tipo: `422 MANUAL_MOVEMENT_NOT_ALLOWED`. Novo `received_at` (com fuso, padrão agora). No futuro: `422 RECEIVED_AT_IN_FUTURE` (campo `received_at`) |
| `POST /inventory/movements/{id}/reversal` | admin | Só Entrada; o resto, inclusive as linhas antigas: `409 MOVEMENT_NOT_REVERSIBLE`, como hoje |
| `GET /inventory/movements` | admin, estoquista | `MovementOut` ganha `effective_at`. O período filtra por lançamento, como hoje (deixou de valer: desde a [Inventory 40](../SPEC-46-MOVEMENTS-BY-FACT-DATE-INVENTORY.md), pela data do fato) |
| `POST /inventory/declared-losses` | todos | `201` |
| `GET /inventory/declared-losses?item_id&actor_id&occurred_from&occurred_to&page` | admin, estoquista | Sem as canceladas; mais nova primeiro. `estimated_value` só para o admin, em schema próprio |
| `PATCH /inventory/declared-losses/{id}` | quem declarou, ou admin | Quantidade, unidade, causa, data e observação |
| `DELETE /inventory/declared-losses/{id}` | quem declarou, ou admin | `204`; cancela, não apaga |

Erros: `422 DECLARED_LOSS_RAW_ONLY` (semi-preparado), `422 DECLARED_LOSS_IN_FUTURE`, `422 UNIT_NOT_ALLOWED`, `422 QUANTITY_NOT_EXACT`, `409 DECLARED_LOSS_CLOSED`, `403 DECLARED_LOSS_NOT_YOURS`, `404 ITEM_NOT_FOUND`, `404 DECLARED_LOSS_NOT_FOUND`.

Textos: "Só a Entrada é lançada à mão. Para corrigir o saldo, faça uma contagem."; "A data do recebimento não pode ser no futuro."; "A perda declarada é só de insumos comprados. Para o semi-preparado, leia a etiqueta."; "A data da perda não pode ser no futuro."; "Este insumo já foi contado depois desta data. Peça a um administrador."; "Só quem declarou pode alterar esta perda."; "Perda declarada não encontrada."

## 5. Schemas

```python
class LossCause(StrEnum): SPOILED, DROPPED, CONTAMINATION, PREP_ERROR, OTHER
# Estragou · Queda ou quebra · Contaminação · Erro de preparo · Outro

class DeclareLossRequest: item_id, quantity, unit, cause, occurred_at | None, notes | None
class UpdateLossRequest:  quantity+unit (juntos), cause, occurred_at, notes  # todos opcionais
class DeclaredLossOut: id, item(id, name, unit), quantity, unit (de exibição), cause, occurred_at, notes,
    actor_id, actor_name, reference | None, created_at, can_edit
class DeclaredLossAdminOut(DeclaredLossOut): estimated_value | None   # custo médio de agora
```

## 6. Especificação técnica

### 6.1. Tabela `stock_declared_losses`

Insumo (`RESTRICT`), quantidade em base (> 0), quantidade e unidade digitadas, causa, `occurred_at`, observação, autor (id e nome), dispositivo, referência (id e código, juntos), cancelada (hora, id e nome, juntos), `created_at`, `updated_at`. Índices: `(company_id, occurred_at)` e `(company_id, item_id, occurred_at)`.

### 6.2. Regra da 106

Janela **fechada** = `item.last_counted_at` existe e a data da perda é igual ou anterior a ele. Declarar, corrigir (data antiga **e** nova) ou cancelar numa janela fechada: só admin. Aberta: quem declarou, ou admin (D1). O insumo é travado antes de conferir: uma validação em andamento espera ou é vista.

### 6.3. Contrato (`public.py`)

```python
async def declare_losses(session, ctx, reference, lines: Sequence[LossLine], *, cause, occurred_at, notes, device_id) -> int
    """Cancelling an order with a loss (decision 92). Never commits; the closed window does not refuse it (D2)."""
async def get_declared_losses(session, ctx, windows: Mapping[uuid.UUID, LossWindow]) -> dict[uuid.UUID, list[DeclaredLossInfo]]
    """After `start` (None = ever) and up to `end`, by item, cancelled ones out."""
register_declared_loss, update_declared_loss, cancel_declared_loss   # com device_id (Operational 09)
```

### 6.4. Movimentações

Sai do serviço tudo o que tratava Saída, Perda e Ajuste: ordem de alocação, lote escolhido, separado, vencido e saldo livre. `lots.allocate` e `plan_reversal` continuam enquanto a OP antiga existir (Production 20).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O admin corrige também na janela aberta | A 106 dá o "depois" só ao admin; recusar antes obrigaria a esperar a contagem |
| D2 | O cancelamento da OP declara mesmo com o insumo contado no meio | A ordem fecha agora; a data é a do cancelamento, sempre depois da contagem |
| D3 | Cancelar marca, não apaga | A perda é de uma pessoa; some das listas e das somas |
| D4 | Linhas antigas (Saída, Perda, Ajuste) não se estornam mais | A 102 deixa só a Entrada; estorná-las mudaria o bruto fora da contagem |

## 8. Ajustes em outras specs

- Transactions 02, 04, 13, 14 e 19, Inventory 14, 18 e 24 (concluídas): notas. Rever `AGENT.md` §1 no fim da série.

## 9. Critérios de aceite

- [x] Nenhuma rota do app grava Saída, Perda ou Ajuste.
- [x] Perda declarada não muda saldo, custo nem livro.
- [x] Migração, suíte completa e `check_harness.py` verdes.

## 10. Casos de teste

| # | Caso | Esperado |
|---|------|----------|
| 01 | Entrada com recebimento ontem; sem; futura; sem fuso | `effective_at`; agora; `RECEIVED_AT_IN_FUTURE`; `VALIDATION_ERROR` |
| 02 | C10: recebida antes de um instante e lançada depois | `get_lines_since` traz a data do recebimento |
| 03 | Saldo, média e ordem com recebimento antigo | Pela ordem de gravação |
| 04 | Estorno da Entrada | Data da Entrada |
| 05 | Saída, Perda, Ajuste (bruto e semi), com qualquer corpo | `MANUAL_MOVEMENT_NOT_ALLOWED`, nada gravado |
| 06 | Estorno de linha antiga de cada tipo; `is_reversible` | `MOVEMENT_NOT_REVERSIBLE`; falso |
| 07 | Declarar por cada papel; inativo; semi; unidade errada; 0,5 g; zero | 201; aceito; erros |
| 08 | Livro, saldo e custo depois de declarar | Iguais |
| 09 | Data: padrão, ontem, futura | Como §4 |
| 10 | Corrigir e cancelar: quem declarou, outro, admin | 200/204; `NOT_YOURS`; 200 |
| 11 | Depois da contagem (perda antes e no instante dela): quem declarou, admin, perda posterior | `CLOSED`; 200; 200 |
| 12 | Mudar a data para dentro e para fora da janela fechada; declarar dentro dela | `CLOSED` para quem não é admin |
| 13 | Lista: filtros, período, página, ordem, canceladas, consultas fixas | Como §4 |
| 14 | Papéis da lista: admin com valor, estoquista sem o campo, cozinheiro 403 | Como §4 |
| 15 | Empresa B: ver, corrigir, declarar insumo da A | `404` |
| 16 | `declare_losses` e `get_declared_losses` (janelas, canceladas, outra empresa, sem `commit`) | Como §6.3 |
| 17 | Corrigir durante a validação da contagem (concorrência) | Espera e recusa |
