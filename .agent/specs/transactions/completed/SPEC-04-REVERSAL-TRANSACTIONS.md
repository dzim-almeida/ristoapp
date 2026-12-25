# Transactions 04 — Estorno de lançamento (`POST /movements/{movement_id}/reversal`)

> **Revisão 8 (2026-12-23), [Transactions 25](./SPEC-25-REVERSAL-COST-COMPENSATION-TRANSACTIONS.md):** quando o custo foi ajustado à mão depois do lançamento estornado, o estorno grava também uma linha `cost_adjustment` com a diferença (`compensates_id` aponta para o estorno). Sem ajuste no meio, nada muda: a diferença aceita na Revisão 1 continua valendo.

> **Revisão 7 (2026-12-06) — Inventory 40:** o estorno volta a valer para os quatro tipos sem origem (Entrada, Saída, Perda e Ajuste); o descarte de vencido não se estorna (Inventory 39 D3).

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-13) |
| Camada       | Backend (FastAPI) |
| Dependências | Transactions 02, Auth 16 |
| Bloqueia     | Transactions 07 |
| Referência   | [acordo](../../../docs/transactions/ACORDO.md) decisões 8 a 14, 19 e 28; [documento do módulo](../../../docs/transactions/README.md) §4 |

> **Revisão 10 (2026-12-23) — Troca de unidade ([Inventory 62](../../inventory/completed/SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md)):** estornar um lançamento de insumo que trocou de unidade responde `409 ITEM_REPLACED`, depois da senha; `is_reversible` já vem falso na lista.

> **Revisão 6 (2026-12-01) — série da contagem e da etiqueta:** a [Inventory 29](../../inventory/completed/SPEC-29-RECEIPT-DECLARED-LOSSES-INVENTORY.md) deixa o estorno manual só para a Entrada.

> **Revisão 5 (2026-12-01) — série da contagem e da etiqueta:** linha de contagem no estorno manual responde `409 COUNT_MOVEMENT_NOT_REVERSIBLE`, e o estorno leva a data do fato da linha estornada (Inventory 28).

> **Revisão 1 (2026-10-13) — diferença entre o livro e o valor do estoque (análise pré-aprovação, decisão do usuário):** registrada a consequência aceita da decisão 13 (revisada): com baixas entre o lançamento estornado e o estorno, a soma dos valores do livro deixa de bater com saldo × custo médio. Sem mudança de comportamento: §1, §6.3, D5 e caso 03 documentam e fixam a diferença.

> **Revisão 2 (2026-10-13) — implementação:** (1) Teste descartável (acordo §5) feito com o próprio caso 25, numa cópia temporária com a trava e a checagem "já estornado" desligadas por `monkeypatch`: o índice único parcial deu `201` + `409 MOVEMENT_ALREADY_REVERSED` e uma só linha de estorno. Por isso o caso 25 com o código real passa também sem a trava: o índice fecha a corrida (D4). (2) Fora da lista: `committed_company` (conftest) passou a devolver `admin_id`, para o caso 25 gravar um hash real no admin. (3) Os casos 21 a 24 (`replay_average`) foram escritos junto com a função, sem ver a falha antes; os casos 01 a 20 falharam primeiro (rota inexistente).

> **Revisão 3 (2026-10-29) — Produção (Transactions 11):** lançamento de ordem de produção não é estornável: `409 PRODUCTION_MOVEMENT_NOT_REVERSIBLE` (depois da senha, antes das outras regras) e `is_reversible = false`.

> **Revisão 4 (2026-11-19) — Vendas (Transactions 18):** `replay_average` aceita um id ou um conjunto de ids; o estorno do lançamento de vendas inteiro é do contrato do `sales` (`reverse_sale_posting`), e a linha solta de venda continua recusada (Transactions 16).

> **Revisão 8 (2026-12-18) — Compras (Inventory 54):** linha de origem `purchasing` responde `409 PURCHASE_MOVEMENT_NOT_REVERSIBLE` na rota; o estorno de uma Entrada que definiu o preço do fornecedor devolve o preço anterior; `reverse_movement` passou a chamar `stage_reversal`.

> **Revisão 9 (2026-12-22) — Ajuste de custo (Inventory 60):** `replay_average` trata a linha `cost_adjustment` antes do ramo de entrada com custo: ela fixa a média no custo ajustado e o que veio antes deixa de pesar. Estornar uma compra anterior ao ajuste mantém o custo ajustado; estornar uma posterior volta a ele. Sem saldo, a média é a do ajuste quando ele veio depois da última entrada com custo (acordo da unidade e do custo, decisão 7). A linha de ajuste não se estorna (`MOVEMENT_NOT_REVERSIBLE`).

---

## 1. Objetivo

Corrigir um lançamento errado sem apagar nada: o admin confirma com a própria senha e uma justificativa, e o servidor grava um lançamento novo, de sinal contrário, que aponta para o original. O custo médio depois do estorno é o que seria **se o lançamento estornado nunca tivesse existido** (decisão 13). As baixas gravadas entre o original e o estorno não são recalculadas; nesse caso a soma dos valores do livro deixa de bater com o valor do estoque (limitação aceita, D5).

## 2. Escopo

**Dentro:** rota de estorno, só admin, com `password` e `reason`; regras da decisão 11 (o que pode, uma vez, por inteiro) e da 12 (sem prazo, insumo inativo bloqueia, saldo nunca negativo); recálculo do custo médio por repetição do livro (§6.3); teste de concorrência real.

**Fora:** limite de tentativas de senha (decisão 10), prazo (12), estorno parcial, estorno de estorno e de saldo inicial (11), recálculo das saídas já gravadas (13): acordo §7. Tela: Transactions 07.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/schemas/movements.py` | alterar | `ReversalRequest` (§5) |
| `backend/src/modules/inventory/services/movements.py` | alterar | `reverse_movement` (§6.2) |
| `backend/src/modules/inventory/valuation.py` | alterar | `replay_average` (§6.3), função pura |
| `backend/src/modules/inventory/database/repository.py` | alterar | `get_movement`, `is_reversed`, `ledger_for_replay` |
| `backend/src/modules/inventory/errors.py` | alterar | `movement_not_found`, `movement_not_reversible`, `movement_already_reversed`, `invalid_password` (§4.3) |
| `backend/src/modules/inventory/constants.py` | alterar | `REVERSAL_REASON_MIN_LENGTH = 10`, `REVERSIBLE_TYPES` |
| `backend/src/modules/inventory/routers/movements.py` | alterar | Rota `POST /movements/{movement_id}/reversal` (depois das rotas fixas) |
| `backend/tests/modules/inventory/conftest.py` | alterar | Fixture `admin_password` (admin da empresa A com hash real) |
| `backend/tests/modules/inventory/test_movements_reversal.py` | criar | Casos 01 a 20 |
| `backend/tests/modules/inventory/test_valuation.py` | alterar | Casos 21 a 24 (`replay_average`) |
| `backend/tests/modules/inventory/test_movements_reversal_concurrency.py` | criar | Caso 25 |

Conferido: `AdminContext` está no `public.py` do `auth`; `verify_user_password` entra pela Auth 16; o índice único parcial em `reversal_of_id` vem da Transactions 01; `_COST_ENTRIES` e a consulta da última compra já ignoram entradas estornadas. O admin dos fixtures atuais tem `password_hash="hash"` (inválido para o Argon2): por isso o fixture novo. Nenhum teste existente quebra.

## 4. Contrato da API

`POST /api/v1/inventory/movements/{movement_id}/reversal` · só admin (`AdminContext`; estoquista e cozinheiro: `403 FORBIDDEN_ROLE`).

### 4.1. Corpo

`{"password": "••••••••", "reason": "Preço digitado errado: era R$ 89,90 o kg, não R$ 899,00."}`

| Campo | Regra |
|-------|-------|
| `password` | Texto de 1 a 128 caracteres (sem tirar espaços: é a senha) |
| `reason` | De 10 a 500 caracteres depois de remover os espaços das pontas (decisão 14) |

### 4.2. Resposta `201`

`SuccessResponse[MovementOut]` (Transactions 02 §5.2) do **lançamento de estorno**: `movement_type` `reversal`, quantidade e valor com sinal contrário ao original, `reversal_of` com id e código do original, `reason` com a justificativa, `is_reversible` `false`.

### 4.3. Erros

| Status | Código | `field` | Quando | Mensagem |
|--------|--------|---------|--------|----------|
| `404` | `MOVEMENT_NOT_FOUND` | — | Lançamento inexistente ou de outra empresa | "Lançamento não encontrado." |
| `422` | `INVALID_PASSWORD` | `password` | Senha não confere (Auth 16) | "Senha incorreta." |
| `409` | `MOVEMENT_NOT_REVERSIBLE` | — | Original é saldo inicial ou estorno | "Este lançamento não pode ser estornado." |
| `409` | `MOVEMENT_ALREADY_REVERSED` | — | Já existe estorno para ele (inclusive corrida perdida no índice único) | "Este lançamento já foi estornado." |
| `409` | `ITEM_INACTIVE` | — | Insumo inativo | (existente) |
| `409` | `INSUFFICIENT_STOCK` | — | O estorno deixaria o saldo negativo | "Saldo insuficiente. Disponível: 2 kg." (Transactions 02 §6.5), sem `field` |
| `422` | `VALIDATION_ERROR` | do campo | Corpo inválido | Do schema |
| `403` | `FORBIDDEN_ROLE` | — | Não admin | (existente) |

**Senha errada nunca é `401`:** o frontend trata `401` como sessão expirada (decisão 28). Ordem: `404` → senha → regras do lançamento (com o insumo travado) → saldo.

## 5. Schemas

`ReversalRequest` (`extra="forbid"`): `password` (`str`, `min_length=1`, `max_length=PASSWORD_MAX_LENGTH` de `src.core.validators.password`, `Field(repr=False)` para a senha não aparecer em `repr` nem em logs de depuração) e `reason` (`ReversalReason`: `strip_text`, `min_length=REVERSAL_REASON_MIN_LENGTH`, `max_length=MOVEMENT_REASON_MAX_LENGTH`).

## 6. Especificação técnica

### 6.1. Regras

| Regra | Implementação |
|-------|---------------|
| Só tipos do motor | `REVERSIBLE_TYPES = {purchase, production_use, waste, stock_adjustment}` |
| Uma vez | `repository.is_reversed(original.id)` com o insumo travado; o índice único fecha a corrida (`IntegrityError` → `MOVEMENT_ALREADY_REVERSED`) |
| Por inteiro | O estorno copia o original com sinal oposto: `input_quantity`, `input_unit`, `package_id`, `applied_factor`, `quantity`, `total_value`; mesmo `unit_cost` |
| Sem prazo | Nenhuma checagem de data |
| Insumo inativo | `409 ITEM_INACTIVE` |
| Saldo | `latest.balance_after - original.quantity >= 0`, senão `409 INSUFFICIENT_STOCK` |

### 6.2. `reverse_movement`

`reverse_movement(session, ctx, movement_id, payload) -> MovementOut`, nesta ordem:

1. `repository.get_movement` (empresa do contexto); ausente → `movement_not_found`.
2. **Antes da trava** (Argon2 é lento e não deve segurar o insumo): `verify_user_password(session, user_id, company_id, password)`; falha → log `inventory_reversal_password_rejected` (`company_id`, `movement_id`, `actor_id`; sem a senha) e `invalid_password`.
3. `lock_item`; tipo fora de `REVERSIBLE_TYPES` → `movement_not_reversible`; `is_reversed` → `movement_already_reversed`; insumo inativo → `item_inactive`.
4. `latest_line`; se `balance_after - original.quantity < 0` → `insufficient_stock(to_display(balance_after, unit), unit, field=None)`.
5. `ledger_for_replay` e monta o `StockMovement` `reversal` (`reversal_of_id`, campos copiados com sinal oposto conforme §6.1, `unit_cost` igual, `average_cost_after = replay_average(lines, skip=original.id)`, `reason`).
6. `ledger.append` dentro de `session.begin_nested()`; `IntegrityError` com `constraint_name == "uq_stock_movements_reversal_of_id"` → `movement_already_reversed`, outro erro sobe.
7. `commit`, log `inventory_movement_reversed` (empresa, insumo, original, estorno, ator) e `get_movement_out`.

`errors.insufficient_stock` ganha o parâmetro `field` (padrão `"quantity"`, Transactions 02); aqui vai `None`. O rehash transparente da senha (Auth 16) entra no mesmo `commit`; senha errada não grava nada.

### 6.3. `valuation.replay_average` (decisão 13)

`ReplayLine` (dataclass frozen): `id`, `movement_type`, `quantity` (base, com sinal), `total_value | None`, `reversal_of_id | None`, `is_reversed`. `replay_average(lines, *, skip) -> Decimal | None`: percorre as linhas em ordem de `entry_number`, pulando `skip`, as já estornadas (`is_reversed`) e as de tipo `reversal` (um par original + estorno vale como nenhum dos dois); para cada linha com `quantity > 0` e `total_value` não nulo, `average = moving_average_after(balance, average, quantity, total_value)`; soma `quantity` ao saldo; devolve `average` se o saldo final for > 0, senão `None`.

- Entradas com custo: `initial_balance`, `purchase` e `stock_adjustment` positivo. Baixas só mudam o saldo.
- Se na repetição o saldo passar por zero ou ficar negativo (estoque da entrada pulada já consumido), a próxima entrada redefine o custo (`moving_average_after` com saldo ≤ 0). O saldo final real nunca é negativo (§6.1).
- Saldo final zero: `None`, como o estorno do saldo inicial na troca de unidade base.
- **Diferença aceita (D5).** A repetição corrige o custo médio, mas as baixas intermediárias mantêm o custo gravado na época. Depois do estorno, Σ `total_value` do insumo − saldo × custo médio = Σ (quantidade de cada baixa intermediária × (custo gravado − custo recalculado)). No caso 03: R$ 1.185,42 − R$ 3.191,45 = −R$ 2.006,03. Nenhuma linha guarda essa diferença; é calculável pelo livro e fica para o futuro relatório de CMV (acordo §7).
- `repository.ledger_for_replay` lê `id`, `movement_type`, `quantity`, `total_value`, `reversal_of_id` e `is_reversed` (existe linha com `reversal_of_id` = `id`) de todas as linhas do insumo, por `entry_number`. Custo O(n) no número de linhas do insumo, só no estorno.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Senha conferida antes da trava do insumo | O Argon2 é lento; segurar o insumo atrasaria outros lançamentos |
| D2 | Recálculo repete o livro inteiro do insumo, pulando estornados e estornos | Corrige também quando houve outros estornos antes; usar só a linha anterior ao original levaria custos já corrigidos de volta ao errado |
| D3 | `INSUFFICIENT_STOCK` sem `field` no estorno | O diálogo de estorno não tem campo de quantidade; a mensagem vai no alerta |
| D4 | Corrida no índice único vira `MOVEMENT_ALREADY_REVERSED` | Mesmo resultado que o usuário veria sem corrida |
| D5 | Sem conciliação do livro com o valor do estoque depois do estorno (revisão 1) | Decisão do usuário (acordo, decisão 13 revisada): a diferença é calculável a qualquer momento pelo livro; gravá-la exigiria coluna e regra de cards sem uso até existir o relatório de CMV. O caso 03 fixa o valor |

## 8. Ajustes em outras specs

- Transactions 02: `errors.insufficient_stock` aceita `field` (padrão `"quantity"`); nota de revisão se a 02 já estiver concluída.

## 9. Critérios de aceite

- [x] Estorno grava a linha `reversal` conforme a §6.1, com justificativa, `actor_name` do admin e custo médio da §6.3.
- [x] O exemplo do erro de digitação (caso 03) volta o custo médio a R$ 89,90/kg.
- [x] Senha errada: `422 INVALID_PASSWORD`, nada gravado, log `inventory_reversal_password_rejected` sem a senha.
- [x] Concorrência real: dois estornos simultâneos do mesmo lançamento resultam em um `201` e um `409 MOVEMENT_ALREADY_REVERSED` (caso 25).
- [x] Casos da §10 e a suíte completa do backend verdes.

## 10. Casos de teste

Fixture `admin_password`: admin da empresa A criado com `password_hash=await hash_password("Senha@2026")` e o header dele. Insumo base: "Filé mignon" com 45.500 g a R$ 0,0899/g.

**`test_movements_reversal.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Estorno de uma Saída de 10 kg | `201`; `movement_type` `reversal`, `quantity` `10.000`, `total_value` `899.00`, `reversal_of` com o código da Saída, `reason` gravada; saldo volta a 45,5 kg |
| 02 | Estorno de uma Entrada de 15 kg a R$ 100,00/kg | Saldo 45,5 kg; `average_cost` volta a `89.9000`; `last_purchase_cost` volta a `89.9000` |
| 03 | Entrada de 15 kg a R$ 899,00/kg (`average_cost` `290.5033`), Saída de 10 kg (`total_value` `-2905.03`), estorno da Entrada | `201`; saldo 35,5 kg; `average_cost` `89.9000`; Σ `total_value` do insumo `1185.42` e `stock_value` `3191.45` (diferença aceita, D5) |
| 04 | Estorno de uma Perda | Saldo restaurado; card de Perdas líquido (Transactions 03) |
| 05 | Estorno de Ajuste `increase` | Saldo e custo médio como antes do Ajuste |
| 06 | Estorno de Ajuste `decrease` | Saldo restaurado; custo médio inalterado |
| 07 | Segundo estorno do mesmo lançamento | `409 MOVEMENT_ALREADY_REVERSED` |
| 08 | Estorno de um estorno | `409 MOVEMENT_NOT_REVERSIBLE` |
| 09 | Estorno de saldo inicial | `409 MOVEMENT_NOT_REVERSIBLE` |
| 10 | Senha errada | `422 INVALID_PASSWORD`, `field` `password`; nenhuma linha nova; `caplog` sem a senha |
| 11 | `reason` com 9 caracteres, só espaços, e com 501 | `422 VALIDATION_ERROR` |
| 12 | `password` vazio e com 129 caracteres | `422 VALIDATION_ERROR` |
| 13 | Entrada de 10 kg, Saída de 50 kg (saldo 5,5 kg), estorno da Entrada | `409 INSUFFICIENT_STOCK` com "Disponível: 5,5 kg." |
| 14 | Insumo inativado depois do lançamento | `409 ITEM_INACTIVE` |
| 15 | Estoquista e cozinheiro | `403 FORBIDDEN_ROLE` |
| 16 | Lançamento da empresa B com o admin da A; id inexistente | `404 MOVEMENT_NOT_FOUND` nos dois |
| 17 | Admin desativado com token ainda válido, senha certa | `422 INVALID_PASSWORD` (Auth 16 D2) |
| 18 | Depois do estorno, o original no histórico (Transactions 03) | `reversed_by` com o estorno, `is_reversible` `false` |
| 19 | Estorno de uma Entrada antiga, com Entradas e Saídas depois | Custo médio igual ao de um livro montado sem essa Entrada (comparado com `replay_average` sobre as mesmas linhas) |
| 20 | Estorno de lançamento de 2025 (data antiga) | `201` (sem prazo) |

**`test_valuation.py`** (`replay_average`, sem banco)

| # | Caso | Esperado |
|---|------|----------|
| 21 | Saldo inicial e Entrada; pular a Entrada | Custo do saldo inicial |
| 22 | Linhas com um par já estornado (Entrada + estorno) | O par não pesa no resultado |
| 23 | Pular uma Entrada cujo estoque foi consumido (saldo passa por negativo na repetição) e Entrada posterior | Custo redefinido pela Entrada posterior |
| 24 | Pular a única entrada com custo, saldo final zero | `None` |

**`test_movements_reversal_concurrency.py`** (`committed_company`, admin com hash real)

| # | Caso | Esperado |
|---|------|----------|
| 25 | Dois estornos do mesmo lançamento disparados juntos | Um `201` e um `409 MOVEMENT_ALREADY_REVERSED`; uma única linha de estorno no banco. **Teste descartável antes de implementar** (acordo §5): o índice único parcial barra o segundo insert numa corrida sem trava |

> **Revisão 1 (2026-12-06):** a data do fato do estorno passa a seguir a decisão 148 (Inventory 37): o estorno leva a data da linha original, salvo quando uma contagem validada mediu o insumo depois dela; então leva a data de agora e cai no ciclo aberto. Saldo, custo médio e ordem do livro não mudam.
