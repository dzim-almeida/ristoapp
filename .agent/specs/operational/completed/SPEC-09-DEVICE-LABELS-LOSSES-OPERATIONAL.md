# Operational 09 — Etiquetas, perdas e movimentações no aparelho

> **Revisão 7 (2026-12-07) — [Production 22](../../production/completed/SPEC-22-LABEL-CHECK-LOSS-PRODUCTION.md):** o lote de etiquetas do aparelho perde o `order_id` (nenhuma leitura é feita dentro da OP; decisão 157). Corpo com `order_id` volta `422`, e o evento `label_batch` deixa de levar o `order_id`.

> **Revisão 6 (2026-12-06) — o lote do aparelho fica só com leituras ([Inventory 38](../../inventory/completed/SPEC-38-LABEL-READING-TOTAL-INVENTORY.md)):** saem as operações `return` e `leftover`, a `quantity` e a `corrects_use_id` da leitura; `LabelBatchResultOut` traz só `kind="use"` e a leitura.

> **Revisão 5 (2026-12-06) — Inventory 39:** saem a correção e o cancelamento da perda (`PATCH /inventory/declared-losses/{id}` e `POST .../cancellation`) e as movimentações do aparelho (`GET /inventory/kitchen-movements`). A perda pelo insumo (`POST /inventory/declared-losses`) segue e passa a gravar no livro, com a justificativa no corpo; o descarte do aparelho passa a levar `justification`. `DeviceMovementsQuery` e `DEVICE_MOVEMENTS_WINDOW` ficaram sem uso (limpeza para a Operational 12).

> **Revisão 1 (2026-12-02) — implementação:** (1) Sem router novo: o lote e as perdas ficam em `routers/protected.py`, a etiqueta e as movimentações em `routers/reading.py`; o `main.py` não muda e `routers/labels.py` não existe. (2) O lote roda dentro de um **savepoint** (`begin_nested`): uma recusa desfaz as operações já aplicadas mesmo numa transação maior; o evento e a seleção LIFO ficam na transação da requisição, que termina sem commit. (3) As operações viram os requests do `inventory` por `model_construct`, porque o validador de número como texto recusa o `Decimal` já validado. (4) Fora da lista do §3: o `inventory.public` exporta `MovementQuantity`, `PortionNumber` e `LotPortionOut` (os schemas do lote os usam), com a lista do `tests/test_architecture.py`; `operational/constants.py` ganha `LABEL_BATCH_MAX_OPERATIONS` e `DEVICE_MOVEMENTS_WINDOW`; os testes das gravações declaradas trocam a separação pela reimpressão de etiquetas como veículo (os casos 3 a 5 da Operational 04 saem com a separação), e o da perda de vencidos da Operational 05 sai. (5) O cliente de teste guarda o cookie do aparelho: os casos sem aparelho limpam os cookies, e o de outra empresa lê um lote da empresa B pelo aparelho da A (`404`).

> **Revisão 2 (2026-12-02) — separação desativada no app, a pedido do usuário (sem apagar nada):** o `main.py` deixa de registrar `inventory/routers/separations.py`; as cinco rotas da separação respondem `404` também no app (`test_separations_deactivated.py`). Rotas, serviços, schemas, testes e tabelas ficam até a Stock-Count 22. Os testes da separação montam o router desativado só durante o teste, pelo fixture `separation_routes` (`tests/modules/inventory/conftest.py`), que devolve as rotas do app ao fim; o `separate_for` da produção também o usa. O frontend ainda chama as rotas (`features/production`: `useSeparate`, `service.ts`): a tela da separação passa a receber `404` até as specs de frontend da série a tirarem. Substitui a D4.

> **Revisão 3 (2026-12-03):** a Operational 11 deixa a sobra (`leftover`) apontar para uma leitura anterior do mesmo lote por `use_index`, no lugar de `use_id`.

> **Revisão 4 (2026-12-04) — Stock-Count 22:** a Revisão 2 se cumpre: o código, as rotas e as tabelas da separação (`stock_separations`) foram apagados, e as etiquetas `separated` voltaram para `stored`. As rotas da separação seguem `404` no aparelho e agora também no app.

> **Revisão 5 (2026-12-07) — Operational 12:** perda pelo lote com PIN (`POST /inventory/lots/{lot_id}/losses`); toda gravação no livro do aparelho exige PIN (decisão 161 da contagem).

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 29 (perda declarada), Inventory 30 (etiquetas), Inventory 33 (leituras do cozinheiro e movimentações), Production 20 (leitura na OP), Operational 05 |
| Bloqueia     | Operational 10 (frontend do aparelho), Stock-Count 22 (remoção das tabelas da separação) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 96, 101, 105, 122 a 126 e a Revisão 6 (1); revisões R1 a R3 do design |

## 1. Objetivo

No aparelho da cozinha, o cozinheiro lê etiquetas (na OP ou fora dela), devolve leituras e etiqueta sobras numa **lista**, gravada de uma vez com **um nome e um PIN no fim**: tudo ou nada, e a recusa diz qual item da lista falhou. Declara e corrige perdas do bruto com PIN, consulta as movimentações das últimas 12 h de todos os cozinheiros e deixa de ver a separação, que acaba (101).

## 2. Escopo

**Dentro do escopo**
- `POST /operational/labels/batch` (PIN no fim, tudo ou nada) e `GET /operational/inventory/labels` (o que a etiqueta é agora).
- Perda declarada no aparelho, com PIN: registrar, corrigir e cancelar.
- `GET /operational/inventory/kitchen-movements` (12 h, filtro por nome, sem PIN).
- Saem do aparelho as rotas da separação: leitura, resumo, separar, devolver o separado e a perda de vencidos do separado. O descarte do lote vencido continua, com PIN (101).
- `inventory` e `production`: as gravações de etiqueta ganham `commit=False`, para o lote gravar tudo numa transação; as movimentações do cozinheiro aceitam o contexto do aparelho.

**Fora do escopo**
- Apagar a separação do app (rotas, serviços, schemas, testes e o estado `separated` das etiquetas): apaga arquivos que esta sessão não criou, o que pede confirmação do usuário (`AGENT.md` §6.2). Fica para a Stock-Count 22, junto das tabelas, ou para uma revisão desta spec depois da confirmação.
- Telas: Operational 10.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/services/label_uses.py` | alterar | `return_label` e `label_leftover` com `commit` (padrão `True`) |
| `backend/src/modules/inventory/services/kitchen_movements.py` | alterar | `list_kitchen_movements` com `TenantContext` (§6.4) |
| `backend/src/modules/production/services/label_reading.py` | alterar | `read_label` com `commit` (padrão `True`) |
| `backend/src/modules/operational/routers/labels.py` | criar | §4: lote e leitura da etiqueta |
| `backend/src/modules/operational/routers/protected.py`, `declared.py`, `reading.py` | alterar | Perdas com PIN, movimentações; saem as rotas da separação |
| `backend/src/modules/operational/services/labels.py` | criar | O lote (§6.1 a §6.3) |
| `backend/src/modules/operational/schemas.py`, `errors.py`, `constants.py`, `README.md` | alterar | §5 |
| `backend/src/main.py` | alterar | Registrar o router novo |
| `backend/tests/modules/operational/test_operational_labels.py`, `test_operational_losses_movements.py` | criar | §10 |
| `backend/tests/modules/operational/test_operational_declared_writes.py`, `test_operational_device_read.py`, `test_operational_protected_actions.py` | alterar | Saem os testes das rotas da separação do aparelho |

Conferido no código (2026-12-02):
- `use_label` nunca grava; `register_label_use`, `return_label`, `label_leftover` e `production.read_label` gravam.
- As leituras do aparelho já usam os schemas do cozinheiro, sem saldo nem custo (Inventory 33): nada a mudar para "leituras sem saldo".
- O PIN é conferido numa sessão própria, antes de qualquer trava, e o cozinheiro de novo na transação da gravação (Operational 05).
- `register_declared_loss` aceita `device_id`; `update_declared_loss` e `cancel_declared_loss` conferem o autor (`DECLARED_LOSS_NOT_YOURS`).

## 4. Contrato da API

Todas em `/api/v1/operational`, com o cookie do aparelho; as gravações conferem a origem.

| Rota | Corpo | Resposta |
|------|-------|----------|
| `POST /labels/batch` | `operator_id`, `pin`, `order_id?`, `operations[]` (1 a 50) | `201` com `LabelBatchOut` |
| `GET /inventory/labels?code=` ou `?lot_id=&portion_number=` | — | `200` com `LabelInfoOut` (o do app) |
| `POST /inventory/declared-losses` | o do app + `operator_id`, `pin` | `201` com `DeclaredLossOut` |
| `PATCH /inventory/declared-losses/{id}` | o do app + `operator_id`, `pin` | `200` com `DeclaredLossOut` |
| `POST /inventory/declared-losses/{id}/cancellation` | `operator_id`, `pin` | `204` |
| `GET /inventory/kitchen-movements?actor_name=&page=&page_size=` | — | Paginado de `KitchenMovementOut`, últimas 12 h |

**Saem:** `GET /inventory/separations`, `GET /inventory/separations/summary`, `POST /inventory/separations`, `POST /inventory/separations/returns` e `POST /inventory/separations/expired-losses` (`404` daqui em diante).

**Erros:** os do PIN (Operational 02) e os das etiquetas e perdas do app. No lote, o erro da operação recusada sai com o código, o status e a mensagem dela, e `details` começa com `{"field": "operations.<i>", "message": "<mensagem>"}` (`i` a partir de 0).

## 5. Schemas

```python
class LabelUseOperation(BaseModel):     # extra="forbid"
    kind: Literal["use"]
    lot_id: uuid.UUID
    portion_number: PortionNumber
    quantity: MovementQuantity | None = None   # lote inteiro
    corrects_use_id: uuid.UUID | None = None   # "Ler a etiqueta certa" (125)

class LabelReturnOperation(BaseModel):
    kind: Literal["return"]
    use_id: uuid.UUID
    quantity: MovementQuantity | None = None   # lote inteiro

class LabelLeftoverOperation(BaseModel):
    kind: Literal["leftover"]
    use_id: uuid.UUID
    quantity: MovementQuantity

class LabelBatchRequest(BaseModel):     # + operator_id e pin, separados pelo router
    order_id: uuid.UUID | None = None   # as leituras entram nesta OP (production_use)
    operations: list[Annotated[LabelUseOperation | LabelReturnOperation | LabelLeftoverOperation, Field(discriminator="kind")]]  # 1 a 50

class LabelBatchResultOut(BaseModel):
    kind: Literal["use", "return", "leftover"]
    use: LabelUseOut
    corrected_lot: LotRefOut | None     # devolução de leitura de OP concluída (125)
    portion: LotPortionOut | None       # a etiqueta nova da sobra

class LabelBatchOut(BaseModel):
    results: list[LabelBatchResultOut]  # na ordem das operações
```

## 6. Especificação técnica

### 6.1. Ordem do lote

1. PIN (sessão própria, Operational 02). Errado: nada é gravado.
2. O cozinheiro de novo, na transação, com o evento `protected_action` (`action = "label_batch"`, contagem por tipo e `order_id`).
3. Cada operação, na ordem, sem commit: `use` pela leitura do app (`use_label`) ou, com `order_id`, pela leitura na OP (`production.read_label`); `return` por `return_label`; `leftover` por `label_leftover`.
4. Uma recusa interrompe: a requisição termina sem commit e nada fica (tudo ou nada). Tudo certo: um commit.

### 6.2. Regras que valem como no app

Prazo de 12 h da devolução (depois, só o admin, que não usa o aparelho: `LABEL_RETURN_EXPIRED`), lote vencido, sobra só da última leitura, quantidade só no lote inteiro. Ler de novo a mesma etiqueta na lista é a recusa do app (já usada). "Remover" um item da lista é do frontend: nada foi gravado.

### 6.3. Recusa

`label_batch_refused(index, error)`: o mesmo status, código e mensagem, com `{"field": "operations.<index>", "message": <mensagem>}` antes dos `details` originais.

### 6.4. Movimentações no aparelho

`list_kitchen_movements` aceita um `TenantContext`: sem usuário (o aparelho), `can_edit` vale para a perda ainda não coberta por contagem; a correção confere o autor pelo PIN (`DECLARED_LOSS_NOT_YOURS`). Janela de 12 h (`DEVICE_MOVEMENTS_HOURS`), filtro `actor_name`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Um lote só tem uma OP (`order_id` no lote, não por operação) | O diálogo do aparelho é aberto numa OP ou fora dela |
| D2 | Até 50 operações por lote | Limita a transação e as travas |
| D3 | Cancelar perda no aparelho é `POST .../cancellation` | `DELETE` com corpo (o PIN) não é padrão do contrato |
| D4 | A separação sai do aparelho e é desativada no app (Revisão 2), sem apagar arquivos | O usuário pediu para desativar e não apagar nada por ora; a Stock-Count 22 remove o código e as tabelas |

## 8. Ajustes em outras specs

- Inventory 30 (concluída): nota sobre `commit` em `return_label` e `label_leftover`.
- Inventory 33 (concluída): nota sobre o contexto do aparelho nas movimentações.
- Production 20 (concluída): nota sobre `commit` em `read_label`.

## 9. Critérios de aceite

- [x] O lote grava leituras, devoluções e sobras com um PIN, tudo ou nada, e a recusa aponta a operação.
- [x] Perda declarada no aparelho com PIN: registrar, corrigir (só o autor) e cancelar.
- [x] Movimentações das últimas 12 h, com filtro por nome, sem PIN.
- [x] As rotas da separação saem do aparelho.
- [x] Suíte completa e `check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/operational/test_operational_labels.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Lote com leitura de porção, leitura de lote inteiro e devolução de leitura antiga | `201`, três resultados em ordem; livro e etiquetas gravados com o `device_id` e o nome do cozinheiro |
| 02 | Lote com `order_id` | As leituras são `production_use` da OP |
| 03 | Sobra etiquetada no lote | Etiqueta nova pendente de impressão |
| 04 | Segunda operação recusada (etiqueta já usada) | Erro dela, `details[0].field = "operations.1"`; a primeira não ficou |
| 05 | PIN errado | `403 INVALID_PIN`; nada gravado |
| 06 | Devolução depois de 12 h | `LABEL_RETURN_EXPIRED` em `operations.0` |
| 07 | Corpo vazio, 51 operações, tipo desconhecido | `422` |
| 08 | `GET /inventory/labels` por código e por QR | `LabelInfoOut` sem quantidade do lote inteiro; outra empresa `404` |
| 09 | Sem cookie do aparelho | `401` |

**`tests/modules/operational/test_operational_losses_movements.py`**

| # | Caso | Esperado |
|---|------|----------|
| 10 | Registrar perda com PIN | `201`, autor = cozinheiro do PIN, `device_id` gravado |
| 11 | Corrigir a própria perda; a de outro | `200`; `403 DECLARED_LOSS_NOT_YOURS` |
| 12 | Cancelar com PIN | `204`; a perda some da lista |
| 13 | Perda com PIN errado | `403 INVALID_PIN`, nada gravado |
| 14 | Movimentações: 12 h, todos os cozinheiros, filtro por nome | Só as das últimas 12 h; `actor_name` filtra |
| 15 | Rotas da separação no aparelho | `404` ou `405` |
