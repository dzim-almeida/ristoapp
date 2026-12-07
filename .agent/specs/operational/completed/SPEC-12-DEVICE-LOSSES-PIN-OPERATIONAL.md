# Operational 12 — Perda pelo lote no aparelho e "sem PIN não grava no livro"

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 38, Inventory 39, Production 22 |
| Bloqueia     | Operational 13, Production 23 |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 96 (ajustada), 159 a 163 (Revisão 7); [ADR-003](../../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.6 e §6; [acordo do `operational`](../../../docs/operational/ACORDO.md) decisões 9, 12, 14 e 41; resposta do usuário de 2026-12-06: Q9A (aplicada) |

## 1. Objetivo

Fechar o aparelho para a série: tudo o que o cozinheiro **grava no livro** passa por uma rota do aparelho **com PIN** (159, 161), e nada grava sem ele. Esta spec acrescenta a **perda pelo lote** no aparelho (162) e fixa, num teste por rota, que o operador sem PIN não grava nada no livro. As rotas que mudaram por causa das Inventory 38 e 39 e da Production 22 (lote só com leituras, descarte com justificativa, perda pelo insumo no livro, conclusão com check, fim da correção da perda e das movimentações) já foram ajustadas nelas; aqui ficam os testes de ponta a ponta do aparelho.

## 2. Escopo

**Dentro do escopo**
- `POST /operational/inventory/lots/{lot_id}/losses` com operador e PIN, chamando `inventory.register_lot_loss`.
- Teste de contrato: cada rota do aparelho que grava no livro exige PIN; as rotas sem PIN (abrir OP com cozinheiro declarado, confirmar impressão) não gravam no livro.
- A leitura do aparelho para a tela "Insumos" é a que já existe (`GET /operational/inventory/items`, `ItemCookOut`, filtro `kind`).

**Fora do escopo**
- Telas: Operational 13 (Insumos e menu) e Production 23 (lotes, OP).
- PIN: o cozinheiro cria o próprio, como hoje (`PUT /me/pin`, 161). Sem mudança.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/operational/routers/protected.py` | alterar | `POST /inventory/lots/{lot_id}/losses` (§6.1) |
| `backend/src/modules/operational/README.md` | alterar | Linha de `routers/` (perda pelo lote) |
| `backend/tests/modules/operational/test_device_lot_loss.py` | criar | §10, casos 01 a 06 |
| `backend/tests/modules/operational/test_device_ledger_needs_pin.py` | criar | §10, casos 07 a 10 |

## 4. Contrato da API

Prefixo `/api/v1/operational`, cookie do aparelho e `verify_origin`, como as demais gravações.

> **Contrato aprovado (Q9A, 2026-12-06):** as mudanças de contrato desta seção estão aprovadas pelo usuário, como listadas na tabela "Endpoints da série" do índice do `stock-count`.

| Rota | Corpo | Resposta | Erros |
|------|-------|----------|-------|
| `POST /inventory/lots/{lot_id}/losses` | `operator_id`, `pin` e os campos de `LotLossRequest` (Inventory 39) | `200` `AnyLotOut` (para o cozinheiro, `LotCookOut`) | Os do PIN (`PIN_NOT_SET`, `INVALID_PIN`, bloqueios); os da Inventory 39 (`LOT_NOT_FOUND`, `LOT_DEPLETED`, `LOT_EXPIRED_USE_DISCARD`, `LOT_LOSS_PORTIONS_INVALID`) |

**Rotas do aparelho que gravam no livro**, todas com PIN (depois das Inventory 38 e 39 e da Production 22):

| Rota | Grava |
|------|-------|
| `POST /labels/batch` | `label_use` |
| `POST /inventory/declared-losses` | `waste` (perda pelo insumo) |
| `POST /inventory/lots/{lot_id}/losses` | `waste` (perda pelo lote) |
| `POST /inventory/lots/{lot_id}/discard` | `waste` (vencido) |
| `POST /production/orders/{order_id}/completion` | `production_output` |
| `POST /production/orders/{order_id}/cancellation` | `waste` (com perda) |

## 5. Schemas

Nenhum novo: o corpo é `ProtectedOperator` + `inventory.LotLossRequest`, separados por `_protected_body`, e a resposta é `AnyLotOut`, que para o cozinheiro do aparelho é o `LotCookOut` (sem saldo em kg do lote inteiro, 122), como no descarte.

## 6. Especificação técnica

### 6.1. Perda pelo lote

```python
@router.post("/inventory/lots/{lot_id}/losses", response_model=SuccessResponse[inventory.AnyLotOut])
async def register_lot_loss(
    lot_id: uuid.UUID,
    device: DeviceContext,
    body: Annotated[tuple[ProtectedOperator, Any], Depends(_protected_body(inventory.LotLossRequest))],
    counter_session: CounterSession,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[inventory.AnyLotOut]:
    """Count decision 162: the labels lost, or the whole pot, with the cook's PIN. The inventory
    commits, as in discard_lot; the cook gets LotCookOut."""
    operator, payload = body
    author = await _confirm(session, counter_session, device, operator, "lot_loss", lot_id=lot_id)
    return SuccessResponse(
        data=await inventory.register_lot_loss(session, author.security, lot_id, payload, device_id=author.device_id)
    )
```

O evento do aparelho (`_confirm`) guarda o tipo da ação e o lote, sem a justificativa (texto digitado fica fora do log e dos detalhes, como hoje).

### 6.2. Sem PIN não grava (161)

Teste de contrato que percorre as rotas da tabela de §4 com um cozinheiro sem PIN: todas `PIN_NOT_SET`, e `stock_movements` sem linha nova. As rotas declaradas (`POST /production/orders`, `POST /inventory/lots/{id}/label-prints`) gravam sem PIN e não tocam o livro.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A perda pelo lote no aparelho devolve `AnyLotOut`, como o descarte | Para o cozinheiro sai o `LotCookOut`, sem o saldo do lote inteiro (122); mesma forma da rota de descarte |
| D2 | Um teste de contrato fixa "PIN em toda gravação no livro" | 161 e 159; uma rota nova que esquecer o PIN quebra o teste |

## 8. Ajustes em outras specs

- **Operational 05** e **Operational 09** (concluídas): nota de revisão "perda pelo lote com PIN (Operational 12); toda gravação no livro do aparelho exige PIN (161)".

## 9. Critérios de aceite

- [x] O cozinheiro registra a perda pelo lote no aparelho com o PIN dele; a linha leva o `device_id`.
- [x] Sem PIN, nenhuma rota do aparelho grava no livro.
- [x] As rotas declaradas continuam sem PIN e sem tocar o livro.
- [x] Suíte completa e `check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/operational/test_device_lot_loss.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Perda das porções 2 e 5, com PIN | `200`; `waste` com `device_id`; porções `USED`; resposta sem saldo do lote inteiro |
| 02 | Pote inteiro | `waste` do saldo inteiro |
| 03 | PIN errado | `INVALID_PIN`; contador sobe; nada gravado |
| 04 | Lote vencido | `409 LOT_EXPIRED_USE_DISCARD` |
| 05 | Justificativa curta | `422` com o campo |
| 06 | Lote de outra empresa | `404 LOT_NOT_FOUND` |

**`tests/modules/operational/test_device_ledger_needs_pin.py`**

| # | Caso | Esperado |
|---|------|----------|
| 07 | Cozinheiro sem PIN em cada rota de §4 | `PIN_NOT_SET`; `stock_movements` sem linha nova |
| 08 | Cozinheiro com PIN em cada rota de §4 (corpos válidos) | Uma linha nova por rota, com `device_id` |
| 09 | Abrir OP e confirmar impressão sem PIN | Gravados; `stock_movements` sem linha nova |
| 10 | `GET /inventory/kitchen-movements` e as rotas de correção e cancelamento de perda | `404` (removidas na Inventory 39) |
