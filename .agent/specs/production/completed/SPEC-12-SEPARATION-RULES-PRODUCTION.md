# Production 12 — Regras da separação: saldo sem lote, código do lote e vencido (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-10) — revisão 1 |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 17, Inventory 18, Production 07, Production 09 (concluídas) |
| Bloqueia     | Production 13 |
| Referência   | [acordo da revisão](../../../docs/production/revisao/ACORDO.md) decisões R16, R17 e R19 · [PDF](../../../docs/production/revisao/ESTOQUE_onlinenotepad.io.pdf) seção "Separação" |

> **Revisão 1 (2026-11-10) — implementação:** (1) **Saldo sem lote (R19):** o `unlotted_quantity` **não mudou de sentido** (continua saldo − lotes, decisão 45, e a conta do bloco "Lotes" do insumo depende dele). Entrou um campo novo no detalhe do insumo, `unlotted_stored_quantity` = sem lote − separado sem lote (nunca abaixo de zero; `null` no insumo bruto), que é o mesmo limite que `separate` já conferia. Sem log de aviso. (2) **Código (R16):** a causa estava na tela (Production 13); `GET /lots/by-code` não mudou. (3) **Vencido (R17):** a recusa já tinha teste (`test_expired_and_depleted_lots`); nada novo. Teste novo: `test_item_out_tells_the_unlotted_still_stored` em `test_separations_api.py`.

## 1. Objetivo

Corrigir as regras de backend que a tela de separação usa: o saldo "sem lote" disponível passa a descontar o que já foi separado (R19), o código de lote digitado é procurado de forma consistente (R16, se a causa estiver aqui) e a separação de lote vencido é coberta por teste (R17).

## 2. Escopo

**Dentro do escopo**
- `unlotted_quantity` do insumo semi-preparado desconta o separado sem lote (R19).
- Investigação e correção da busca por código (`GET /inventory/lots/by-code`), se a causa for a normalização do código (R16).
- Testes de regra para separação de lote vencido (R17): o backend já recusa; a spec cobre com teste.

**Fora do escopo**
- Tela de separação: Production 13.
- Mudança no cálculo de reservas, PVPS ou validade: nada muda.
- Endpoint novo: nenhum.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/services/items.py` (linha ~359) | alterar | `unlotted_quantity = balance − lotted − separated_unlotted` (usa `figures.unlotted`) |
| `backend/src/modules/inventory/services/lots.py` (função `get_lot_by_code_out`, linha ~33 da rota) | alterar, se R16 for aqui | Normalização do código (espaços, caixa, pré-fixo) |
| `backend/src/modules/inventory/services/separations.py` (função `separate`, linha ~155) | conferir | Recusa de lote vencido já existe (`errors.lot_expired`); só teste |
| `backend/tests/modules/inventory/` | alterar/criar | Casos de §10 |

## 4. Contrato da API

Sem rota nova. Mudanças de valor:

| Rota | Campo | Antes | Depois |
|------|-------|-------|--------|
| `GET /inventory/items` e `GET /inventory/items/{id}` | `unlotted_quantity` (semi-preparado) | saldo − lotado | saldo − lotado − separado sem lote |
| `GET /inventory/lots/by-code?code=` | resposta | falha para código correto em alguns casos (a confirmar) | encontra o lote com código normalizado |

Erro de separação de vencido: continua `409` com `lot_expired` (sem mudança de código).

## 5. Schemas

Sem mudança de schema. O campo `unlotted_quantity` continua `str | None` (display).

## 6. Especificação técnica

### 6.1. Saldo sem lote disponível (R19)

Hoje, `services/items.py` calcula o saldo sem lote como `snapshot.balance − figures.lotted`. Esse valor inclui o que já foi separado sem lote, e por isso a busca de "Sem lote" mostra insumos que já estão separados.

Correção:

```python
# English identifiers and comments (AGENT.md §7)
unlotted_available = snapshot.balance - figures.lotted - figures.unlotted
```

- `figures.unlotted` é o separado sem lote, o mesmo valor que `services/lots.py` já desconta na linha ~305.
- Se o resultado for negativo, usa `0` e registra log de nível `warning` (não deve acontecer; é um sinal de inconsistência).
- O campo `unlotted_quantity` deixa de ser o saldo bruto e vira o disponível.

### 6.2. Código do lote (R16) — investigação primeiro

O sintoma: digitar o código correto mostra "não encontrado"; alterar o pré-fixo faz funcionar. Passo obrigatório antes de qualquer correção:

1. Reproduzir com teste: criar lote com código `OP-2026-084-L1` (exemplo fictício) e chamar `GET /inventory/lots/by-code?code=OP-2026-084-L1`.
2. Se a chamada funcionar, a causa está no frontend (campo de pré-fixo). A spec **para** e registra a causa em Production 13, sem alterar o backend.
3. Se a chamada falhar com código correto (ex.: espaço no fim, caixa, prefixo separado), normalizar em `get_lot_by_code_out`: `strip()` e comparação sem caixa. O código gravado não muda.

### 6.3. Vencido (R17)

`services/separations.py` recusa separar lote vencido (`errors.lot_expired`). A spec adiciona os testes de §10 e não altera a regra.

## 7. Decisões desta spec

1. O saldo sem lote disponível desconta o separado sem lote (R19). Motivo: é o que o PDF aponta, e a regra já existe em `lots.py`; só o campo de leitura estava incompleto.
2. A correção de código só entra se o teste de §6.2 falhar no backend (R16). Motivo: o sintoma pode estar no frontend, e corrigir o lugar errado não resolve.
3. Vencido continua sendo recusado no backend; a tela só antecipa a regra (R17). Motivo: a regra de segurança fica no servidor.

## 8. Ajustes em outras specs

- Production 13 consome `unlotted_quantity` disponível e esconde a seção "Sem lote" quando for zero (R19).
- Production 13 registra a causa de R16 se ela estiver no frontend.

## 9. Critérios de aceite

- [ ] Semi-preparado com saldo 10 e separado sem lote 4 (sem lote lotado 0): `unlotted_quantity` = 6.
- [ ] Depois de separar o restante, `unlotted_quantity` = 0.
- [ ] `by-code` encontra o lote com o código correto, inclusive com espaço no fim (se R16 for backend).
- [ ] Separar lote vencido retorna `409` `lot_expired` e nada é gravado.
- [ ] Testes de §10 passam; `uv run pytest` do módulo `inventory` limpo ao fim da rodada.
- [ ] Isolamento: outra empresa não vê nem separa o lote (`company_id`).

## 10. Casos de teste

`tests/modules/inventory/test_items_unlotted_available.py`
1. Saldo 10, lotado 0, separado sem lote 4: `unlotted_quantity == "6"`.
2. Saldo 10, lotado 3, separado sem lote 0: `unlotted_quantity == "7"`.
3. Saldo 10, lotado 8, separado sem lote 5 (inconsistente, −3): `"0"` e log `warning`.

`tests/modules/inventory/test_lots_by_code.py`
4. Código exato encontra o lote.
5. Código com espaço no fim encontra o lote (só se R16 for backend; senão, teste de regressão do frontend registrado em Production 13).
6. Código de outra empresa não encontra o lote (404).

`tests/modules/inventory/test_separate_expired.py`
7. Separar porção de lote vencido: `409` `lot_expired`, sem `StockSeparation` criada.
8. Separar porção de lote válido na mesma chamada não é afetado.

**Testes existentes a revisar:** testes de `unlotted_quantity` em `tests/modules/inventory/` (valores antigos: saldo bruto). Ajustar só os que dependem do campo; registrar cada um na nota de revisão.
