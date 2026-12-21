# Purchasing 03 — Insumos importantes: saldo projetado, cobertura e fornecedor sugerido

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-18) |
| Camada       | Backend (FastAPI) |
| Dependências | [Stock-Count 39](../../stock-count/completed/SPEC-39-CONSUMPTION-READ-STOCK-COUNT.md) (consumo por ciclo); [Inventory 55](../../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) (`max_stock`, vínculos, última compra); [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (router e `pricing`) |
| Bloqueia     | Frontend da Nova compra |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 3, 4, 11 e 19; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) P-02, §8, §12, Q-02; [ADR-002](../../../docs/stock-count/adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md). Sem frame |

> **Revisão 1 (2026-12-18) — Compra e Pedido; sugestão sem quantidade nem valor:** o "pedido" desta spec é a **compra** (`CP-NNNN`; rota `/purchases`). **A sugestão não traz quantidade nem valor** ("não temos dados precisos"): saem `suggested_quantity`, `suggested_unit`, `suggested_package`, `reference_price`, `reference_source`, `estimated_total`, o arredondamento à fardo e a leitura de fardos; a linha entra na compra com quantidade em branco e fornecedor sugerido preenchido. Continuam: quais insumos entram (cobertura < 7 dias ou abaixo do mínimo), consumo, saldo projetado, cobertura, fornecedor sugerido, ordem e limite de 50. A tela mostra "Estoque" (`projected_balance`), "Uso médio" (`daily_consumption`), "Acaba em ~N dias" (`generated_at` + `coverage_days`; só texto de tela) e "Abaixo do mínimo" (`reasons`). **Regra do máximo:** deixa de ser teto de quantidade; insumo com `max_stock` e saldo projetado **no máximo ou acima** fica de fora (D4).
>
> **Revisão 2 (2026-12-18):** as fórmulas do §6.2 vivem em `services/stock_projection.py` (funções puras, criado pela [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) Revisão 2); `services/recommendations.py` importa de lá; regras, arredondamentos e casos 01 a 14 não mudam.

## 1. Objetivo

Mostrar na Nova compra os **insumos que precisam ser comprados**, pela **saída** do estoque e não só por estarem baixos (V2 §8): consumo diário pelos ciclos validados da contagem, **saldo projetado** (o bruto fica velho entre contagens, ADR-002), **cobertura em dias** e **fornecedor sugerido**, por menor cobertura (decisão 19). **Sem quantidade nem valor sugeridos.** Janela de pelo menos 14 dias e cobertura-alvo de 7 dias, fixas.

## 2. Escopo

**Dentro:** `GET /api/v1/purchasing/purchases/recommendations`; `services/recommendations.py` (puro na parte numérica); `RECOMMENDATION_WINDOW_MIN_DAYS = 14`, `RECOMMENDATION_TARGET_DAYS = 7`, `RECOMMENDATIONS_MAX = 50` no `constants.py`.

**Fora:** incluir na compra (a tela usa o `PATCH` da Purchasing 02); tela de configuração de janela e dias-alvo (acordo §7); semi-preparado e insumo inativo (decisão 19).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/purchasing/services/recommendations.py` | criar | §6 |
| `backend/src/modules/purchasing/schemas/recommendations.py` | criar | §5 |
| `backend/src/modules/purchasing/routers/purchases.py` | alterar | `GET /purchases/recommendations`, antes de `/{purchase_id}` |
| `backend/src/modules/purchasing/constants.py` | alterar | As três constantes do §2 |
| `backend/src/modules/purchasing/README.md` | alterar | `services/recommendations.py`; dependência do `stock_count` |
| `backend/tests/modules/purchasing/test_recommendations_rules.py` | criar | Casos 01 a 14 (funções puras) |
| `backend/tests/modules/purchasing/test_recommendations_api.py` | criar | Casos 15 a 26 |

O `purchasing` lê `stock_count.public.get_item_consumption` e `inventory.public` (`get_stock_items`, `get_item_supplier_links`, `get_last_purchases`, `to_display`); nenhum dos dois importa o `purchasing`. `StockItemInfo` traz `balance`, `min_stock`, `max_stock` (unidade-base), `kind`, `is_active`, `unit`, `base_unit`, `name`, `sku`, `category`.

## 4. Contrato da API

`GET /api/v1/purchasing/purchases/recommendations`: `PurchasingContext` (cozinheiro `403 FORBIDDEN_ROLE`); sem parâmetros; `200 SuccessResponse[RecommendationsOut]`. Lista com **limite fixo** de 50 (`api-contract.md` §4.7), por menor cobertura; `total` = quantos entrariam sem o limite. **Sem erro de "sem base"**: `NO_CONSUMPTION_BASE` do acordo vira o estado `consumption_base = "none"` (D7).

Exemplo (fictício: corte há 3 dias, 1,4 kg/dia, saldo 6 kg → projetado 1,8 kg, cobertura 1,3 dia):

```json
{"success": true, "data": {"generated_at": "2026-12-18T13:05:00Z", "window_min_days": 14, "target_days": 7,
 "consumption_base": "ready", "total": 2, "items": [{
  "item": {"id": "3c2a…", "name": "Muçarela", "sku": "LAT-01", "unit": "kg", "base_unit": "g"},
  "category": "Laticínios", "balance": "6.000", "projected_balance": "1.800", "daily_consumption": "1.400",
  "coverage_days": "1.3", "min_stock": "3.000", "max_stock": "15.000", "reasons": ["coverage", "below_min"],
  "suggested_supplier": {"id": "6f1c…", "name": "Distribuidora Alvorada"}, "suggested_supplier_source": "last_purchase",
  "window": {"start": "2026-12-01T12:37:00Z", "end": "2026-12-15T13:05:00Z", "days": "14.0194", "cycles": 2, "last_count_code": "CT-0042"}}]}}
```

## 5. Schemas (`schemas/recommendations.py`)

- `ConsumptionBase`: `ready` (ao menos um insumo bruto e ativo com base de consumo) | `none` (nenhum contado em duas contagens validadas: "sem base" na tela).
- `RecommendationReason`: `coverage` (cobertura projetada < dias-alvo) | `below_min` (saldo projetado < mínimo).
- `RecommendationWindowOut`: `start`, `end` (último corte do insumo), `days` (4 casas), `cycles`, `last_count_code` ("CT-0042").
- `RecommendationOut`: `item: ItemRefOut`; `category`; `balance` (unidade de exibição, 3 casas, saldo bruto do livro); `projected_balance` (3); `daily_consumption` (3, por dia); `coverage_days` (1); `min_stock | None` (3); `max_stock | None`; `reasons: list[RecommendationReason]` (nesta ordem); `suggested_supplier: SupplierRefOut | None` (Purchasing 02 §6.3); `suggested_supplier_source: SuggestionSource | None`; `window`.
- `RecommendationsOut`: `generated_at`, `window_min_days` (14), `target_days` (7), `consumption_base`, `total` (antes do limite), `items` (≤ 50, menor cobertura primeiro).

## 6. Especificação técnica

### 6.1. Leitura (número fixo de consultas)

(1) `get_item_consumption(session, ctx, min_window_days=14)` (Stock-Count 39): todos os insumos com ciclo, numa leitura agregada (V2 §12). (2) `get_stock_items` desses ids → só **bruto e ativo**. (3) Cálculo do §6.2; os que entram são ordenados (§6.4) e cortados em 50. (4) Só para os 50: `get_item_supplier_links` e `get_last_purchases` → `pricing.suggest_supplier`. Total: 2 consultas da contagem, 2 do `get_stock_items`, 1 de vínculos e até 2 de última compra, para 1 ou 500 insumos (caso 22). Nada é travado nem gravado.

### 6.2. Regras por insumo (funções puras, unidade-base, `Decimal`)

Com `now` lido uma vez, `c = ItemConsumption`, `s = StockItemInfo`: consumo diário `d = c.consumed / c.days`; dias desde o corte `e = (now - c.window_end)` em dias; saldo projetado `p = max(0, s.balance - d × e)`; cobertura `k = p / d` (sem arredondar no cálculo; saída em 3 casas, cobertura em 1, `ROUND_HALF_UP`, na unidade de exibição via `to_display`).
1. **Sem consumo** (`d <= 0`, inclui sobra líquida): fora, mesmo abaixo do mínimo (V2 §8).
2. **Entra** quando `k < 7` (`coverage`) **ou** `p < min_stock` (`below_min`); `reasons` lista as duas quando valem.
3. Entrou, mas `s.max_stock` existe e `p >= s.max_stock`: fora (D4).

### 6.3. Base de consumo, 6.4. Ordem e limite, 6.5. Fusos

- **6.3 Base de consumo:** `consumption_base = "none"` quando nenhum insumo **bruto e ativo** tem ciclo; `"ready"` caso contrário, mesmo com `items` vazio.
- **6.4 Ordem e limite:** `coverage_days` sem arredondar (crescente), nome normalizado, `item.id`. `total` antes do corte; `items` com os 50 primeiros.
- **6.5 Fusos:** cálculos de tempo em instantes UTC; fuso da empresa e da sessão do banco não mudam o resultado (caso 25).

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Rota em `/purchases/recommendations` (acordo §4); a lista existe para a Nova compra |
| D2 | ~~Alvo = maior entre 7 dias e o mínimo~~ **(removida na Revisão 1)**: sem quantidade sugerida não há alvo |
| D3 | Sem consumo fica de fora mesmo abaixo do mínimo (V2 §8) |
| D4 | Entra, mas o saldo projetado já está no máximo → fora (Revisão 1; o máximo só exclui, não limita quantidade) |
| D5 | ~~Passo = menor fardo ativa~~ **(removida na Revisão 1)** |
| D6 | Limite de 50, com `total` (`api-contract.md` §4.7) |
| D7 | `NO_CONSUMPTION_BASE` vira estado da resposta, não erro HTTP |
| D8 | Janela 14 e dias-alvo 7 fixos em constantes (decisão 19, Q-02; acordo §7) |
| D9 | Fornecedor só para os 50 mostrados (V2 §12) |

> **Revisão 3 (2026-12-18) — implementação:** (1) `evaluate` (regras puras) e `display_numbers` ficam em `services/recommendations.py` (casos 11 a 13 testam a exibição sem banco); `stock_projection.days_since` nunca devolve dias negativos (caso 14), o que vale também para a linha do rascunho da Purchasing 02. (2) Apoio fora do §3: `constants.py`, registro da rota no `routers/purchases.py` e `tests/modules/purchasing/conftest.py` (`count_world`, `count_queries`). (3) `NO_CONSUMPTION_BASE` registrado como estado no Acordo §4 (D7).

## 8. Ajustes em outras specs e docs (ao concluir)

[Acordo](../../../docs/purchasing/ACORDO.md) §4 (`NO_CONSUMPTION_BASE` como estado, nota de revisão); `SUMMARY.md`, `CHANGELOG.md`; [índice](../README.md).

## 9. Critérios de aceite

- [x] Regras do §6.2 nos casos 01 a 14 (funções puras, sem banco).
- [x] Rota com papéis, isolamento, ordem, limite e base (casos 15 a 24).
- [x] Fuso sem efeito e número fixo de consultas (casos 22 e 25).
- [x] Suíte completa do backend verde.

## 10. Casos de teste

### `test_recommendations_rules.py` (funções puras; insumo em g, exibição em kg)

| # | Caso | Esperado |
|---|------|----------|
| 01 | Consumo 14 kg em 14 dias, corte há 2 dias, saldo 6 kg | `d=1 kg/dia`, `p=4 kg`, `k=4.0`, entra por `coverage` |
| 02 | Mesmo do 01 com saldo 9 kg | `p=7 kg`, `k=7.0`: **não** entra (estritamente menor) |
| 03 | `p=0` (saldo menor que o consumo projetado) | `p=0`, `k=0.0`, entra |
| 04 | Consumo 0 e saldo abaixo do mínimo | Fora (sem consumo) |
| 05 | Consumo negativo (sobra líquida) | Fora |
| 06 | Cobertura 10 dias, `p` abaixo do mínimo | Entra só por `below_min` |
| 07 | Cobertura 3 dias e abaixo do mínimo | `reasons=["coverage","below_min"]` |
| 08 | Máximo 10 kg e `p = 10 kg` (e `p = 12 kg`) com cobertura < 7 | Fora (D4) |
| 09 | Máximo 10 kg e `p = 4 kg`, cobertura < 7 | Entra: o máximo não limita nada |
| 10 | Insumo sem máximo, cobertura < 7 | Entra |
| 11 | Exibição em g, `p = 2.301,5 g` | `projected_balance="2301.500"` |
| 12 | Unidade `un` | `daily_consumption` e `projected_balance` em `un`, 3 casas |
| 13 | Arredondamento da saída: `d = 0,0333…` kg/dia | `daily_consumption="0.033"`, `coverage_days` com 1 casa `HALF_UP` |
| 14 | Corte no futuro próximo por relógio do banco adiantado (`e < 0`) | `e` tratado como 0 (projetado não cresce) |

### `test_recommendations_api.py`

| # | Caso | Esperado |
|---|------|----------|
| 15 | Empresa sem contagem validada | `200`, `consumption_base="none"`, `items=[]`, `total=0` |
| 16 | Insumos com base e cobertura boa | `consumption_base="ready"`, `items=[]` |
| 17 | Três insumos que entram, coberturas 4, 0 e 2 | Ordem 0, 2, 4 |
| 18 | Semi-preparado com consumo baixo; insumo inativo com consumo | Fora |
| 19 | Insumo contado uma vez só | Fora (sem base) |
| 20 | 60 insumos que entram | `items` com 50, `total=60` |
| 21 | Fornecedor sugerido pela última compra; sem compra, pelo menor preço | `suggested_supplier_source` `last_purchase`; `lowest_price` |
| 22 | 3 e 60 insumos com base | Mesmo número de consultas |
| 23 | Insumos e contagens da empresa B | Fora |
| 24 | Cozinheiro | `403 FORBIDDEN_ROLE` |
| 25 | Contagens perto da meia-noite local com a sessão do banco em `America/Sao_Paulo` | Mesmo resultado que em UTC |
| 26 | Contagem do meio estornada; contagem parcial que contou o insumo | Janela pela regra da Stock-Count 39 (`window.cycles` e `days` certos) |
