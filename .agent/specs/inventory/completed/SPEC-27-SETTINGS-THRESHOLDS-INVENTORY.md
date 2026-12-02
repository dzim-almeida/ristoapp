# Inventory 27 — Estoque crítico e "vence em breve" com os parâmetros do restaurante

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Backend (FastAPI) |
| Dependências | Settings 01 (`settings.public.get_parameters`) |
| Bloqueia     | Inventory 28 (geração das notificações) |
| Referência   | [acordo do `settings`](../../../docs/settings/ACORDO.md) decisões 26 e 39; decisões 11 (nível de estoque) e 58 ("vence em breve") do `inventory` |

> **Aprovação (2026-12-01):** escrita e aprovada na série de Configurações com as recomendações do agente (instrução do usuário: parar só em decisão importante).

> **Revisão 1 (2026-12-02) — implementação:** (1) Fora da lista: `lots.current_lot_status(session, company_id, lot)`, para as leituras de um lote só (separação, devolução, perda por validade, descarte, etiquetas); `tests/modules/inventory/test_valuation.py`, `test_ledger.py` e `test_items_list.py` passam o `DEFAULT_CRITICAL_RATIO`. (2) **Regra do backend:** o `rules/backend-architecture.md` §4 dizia que o `inventory` nunca importa outro módulo de negócio; ganhou a exceção do `settings.public` (configuração), conforme o acordo do `settings` §3. Nenhum teste de arquitetura proibia a dependência. (3) **Leituras de parâmetros por requisição:** o `get_stock_items` lê os limites a cada lote de insumos, então o custeio do `recipes` passa a fazer duas leituras (faixas e limites) e a prévia até três. O número é fixo e não cresce com itens ou fichas (D2); os casos de contagem da Tech-spec 17 foram ajustados (revisão lá). (4) O caso 3 usa o cenário de níveis do `inventory` (mínimo 5000 g; Batata 1500 g e Cebola 2500 g): com 30%, a Batata fica crítica e a Cebola baixa. (5) Os testes foram escritos antes do código, mas o red não foi rodado; a mutação "limites de outra empresa" derruba os casos 3 a 5. (6) Sem migração nesta spec.

---

## 1. Objetivo

Trocar duas constantes globais do `inventory` pelos parâmetros vigentes da empresa:
- `CRITICAL_RATIO = 0.5`: o saldo é "crítico" abaixo de 50% do mínimo;
- `EXPIRING_SOON_HOURS = 24`: o lote "vence em breve" nas últimas 24 horas antes da validade.

O "vence em breve" é o único nível de validade e vale para os selos do estoque e para os alertas (decisão 39). Sem parâmetros confirmados, os valores são os de hoje, e nada muda na entrega.

## 2. Escopo

**Dentro do escopo**
- `stock_level`, `lot_status`, `lot_status_filter`, `list_items` (ordenação e filtro por nível) e `count_lots_by_status` recebem os limites como parâmetro.
- Cada caso de uso lê os parâmetros **uma vez** (`InventoryThresholds`) e repassa.
- Remover `CRITICAL_RATIO` e `EXPIRING_SOON_HOURS` do `inventory/constants.py`.

**Fora do escopo**
- Notificações (Inventory 28).
- Frontend: os selos e filtros vêm prontos da API (`stock_level`, `status` do lote), e nada muda na tela.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/thresholds.py` | criar | `InventoryThresholds` e `load_thresholds(session, company_id)` |
| `backend/src/modules/inventory/valuation.py` | alterar | `stock_level(balance, minimum, maximum, critical_ratio)` |
| `backend/src/modules/inventory/services/lots.py` | alterar | `lot_status(lot, now, expiring_soon)`; `list_lots`, contagem, detalhe e linha do lote carregam os limites |
| `backend/src/modules/inventory/database/repository.py` | alterar | `list_items(..., critical_ratio)`, `lot_status_filter(status, now, expiring_soon)`, `list_lots(..., expiring_soon)`, `count_lots_by_status(..., expiring_soon)` |
| `backend/src/modules/inventory/services/items.py` | alterar | Linhas 341, 445, 458 e 480: limites carregados uma vez por caso de uso |
| `backend/src/modules/inventory/services/stock_items.py` | alterar | Linha 64 (leitura para `recipes` e `operational`) |
| `backend/src/modules/inventory/services/sales_ledger.py` | alterar | Linha 174 |
| `backend/src/modules/inventory/services/separations.py` | alterar | Linhas 152, 224, 316 e 403 |
| `backend/src/modules/inventory/services/movements.py` | alterar | Linha 110 |
| `backend/src/modules/inventory/services/labels.py` | alterar | Linhas 71 e 122 |
| `backend/src/modules/inventory/constants.py` | alterar | Remove `CRITICAL_RATIO` e `EXPIRING_SOON_HOURS` |
| `backend/src/modules/inventory/README.md` | alterar | Linha de `thresholds.py`; dependência do `settings` |
| `backend/tests/modules/inventory/` (testes de `stock_level` e `lot_status`) | alterar | Passam os limites padrão |
| `backend/tests/modules/settings/test_parameters_public.py` | alterar | O caso 27 da Settings 01 deixa de importar as constantes removidas |
| `backend/tests/modules/inventory/test_thresholds.py` | criar | Casos 1–8 |
| `.agent/CODEMAP.md` | alterar | `inventory → settings` na tabela de dependências |

O número de linha é o de hoje (2026-12-01), só para localizar o ponto. Ao implementar, conferir com `grep -rn "stock_level(\|lot_status(" src/modules/inventory`.

## 4. Contrato da API

Sem rota nova e sem mudança de formato. Muda só o **resultado** de:
- `stock_level` em `GET /inventory/items`, no detalhe do item, no filtro e na ordenação por nível e no card "abaixo do mínimo";
- `status` dos lotes (`expiring`) nas listas, nas contagens, no detalhe, na separação, nas movimentações e nas etiquetas;

quando a empresa tem parâmetros próprios. As leituras do `operational` e do `sales` que passam por `list_items` e `get_stock_items` também seguem os limites da empresa.

## 5. Schemas

```python
@dataclass(frozen=True)
class InventoryThresholds:
    critical_ratio: Decimal   # critical_stock_percent / 100
    expiring_soon: timedelta  # hours=expiring_soon_hours


async def load_thresholds(session: AsyncSession, company_id: uuid.UUID) -> InventoryThresholds:
    params = await settings_public.get_parameters(session, company_id)
    return InventoryThresholds(
        critical_ratio=Decimal(params.critical_stock_percent) / Decimal(100),
        expiring_soon=timedelta(hours=params.expiring_soon_hours),
    )
```

## 6. Especificação técnica

- **Funções puras e consultas recebem os limites; os casos de uso carregam.** Um caso de uso chama `load_thresholds` no máximo uma vez, com o `company_id` do contexto (`SecurityContext` ou `TenantContext`), e repassa a todos os itens ou lotes que processa.
- `lot_status`: `expires_at - now < thresholds.expiring_soon` → `EXPIRING` (mesmo limite exclusivo de hoje).
- `stock_level`: `balance <= minimum * thresholds.critical_ratio` → `CRITICAL` (mesma ordem da decisão 11).
- `list_items` (SQL): o `case` da severidade usa `critical_ratio` como parâmetro ligado (`literal`), sem montar SQL com texto.
- Leituras em lote (`get_stock_items` para o custeio do `recipes`, as leituras do aparelho): uma chamada a `load_thresholds` por requisição.

## 7. Decisões desta spec

- **D1. Limites passados como parâmetro**, sem leitura global, como na Tech-spec 17. Funções puras continuam testáveis sem banco.
- **D2. Uma leitura de parâmetros por caso de uso.** Acrescenta uma consulta por requisição, e não uma por item.
- **D3. "Vence em breve" é o mesmo prazo nos selos e nos alertas** (decisão 39), sem um segundo nível.

## 8. Ajustes em outras specs

- **Inventory 01–04, 16–20 (concluídas):** nota de revisão. O nível crítico e o "vence em breve" vêm do `settings`.
- **Settings 01:** o caso 27 deixa de comparar com as constantes removidas.

## 9. Critérios de aceite

- [ ] Sem `CRITICAL_RATIO` e `EXPIRING_SOON_HOURS` no código; `grep` não acha usos.
- [ ] Empresa sem parâmetros: suíte do `inventory`, do `production`, do `operational` e do `sales` passando sem mudar as expectativas.
- [ ] Empresa com 30% e 48 h: nível e status de lote calculados com esses valores nas listas, filtros, contagens e no detalhe.
- [ ] Uma leitura de parâmetros por requisição nas listas (contagem de consultas).
- [ ] Suíte completa do backend passando (`TEST_DB=local uv run pytest`).

## 10. Casos de teste

**`tests/modules/inventory/test_thresholds.py`**
1. `stock_level` com `critical_ratio` 0,3: mínimo 10 e saldo 4 → `LOW`; saldo 3 → `CRITICAL`.
2. `lot_status` com `expiring_soon` de 48 h: validade em 30 h → `EXPIRING`; em 50 h → `VALID`.
3. `GET /inventory/items?stock_level=critical` de uma empresa com 30% lista só os itens abaixo de 30% do mínimo.
4. A ordenação por nível usa o mesmo limite do filtro (o item no limite fica no mesmo grupo nos dois).
5. `GET /inventory/lots?status=expiring` e a contagem por status usam 48 h na empresa configurada.
6. Isolamento: a empresa A com 48 h e a B sem parâmetros; o mesmo lote em B segue 24 h.
7. Uma lista de 20 itens lê os parâmetros uma vez só.
8. `load_thresholds` sem versão devolve 0,5 e 24 h.
