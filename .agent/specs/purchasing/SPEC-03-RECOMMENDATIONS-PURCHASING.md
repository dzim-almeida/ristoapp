# Purchasing 03 — Insumos importantes: saldo projetado, cobertura e quantidade sugerida

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (aprovada em 2026-12-18) |
| Camada       | Backend (FastAPI) |
| Dependências | [Stock-Count 39](../stock-count/SPEC-39-CONSUMPTION-READ-STOCK-COUNT.md) (consumo por ciclo); [Inventory 55](../inventory/SPEC-55-PURCHASING-READS-INVENTORY.md) (`max_stock`, vínculos, última compra); [Purchasing 02](./SPEC-02-ORDERS-DRAFTS-PURCHASING.md) (router e `pricing`) |
| Bloqueia     | Spec de frontend do Novo pedido (fase 4) |
| Referência   | [Acordo](../../docs/purchasing/ACORDO.md) decisões 3, 4, 11 e 19; [V2](../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) P-02, §8, §12 ("consumo numa leitura agregada") e Q-02; [ADR-002](../../docs/stock-count/adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md). Sem frame |

---

## 1. Objetivo

Mostrar no Novo pedido os **insumos que precisam ser comprados**, pela **saída** do estoque e não só por estarem baixos (regra do usuário, V2 §8): consumo diário pelos ciclos validados da contagem, **saldo projetado** (o saldo do bruto fica velho entre contagens, ADR-002), **cobertura em dias**, **quantidade sugerida** arredondada à embalagem e **fornecedor sugerido**, em ordem de menor cobertura (decisão 19). Janela de pelo menos 14 dias e dias-alvo 7, fixos.

## 2. Escopo

**Dentro do escopo**
- `GET /api/v1/purchasing/orders/recommendations`.
- `services/recommendations.py`: o cálculo do §6, puro na parte numérica.
- `RECOMMENDATION_WINDOW_MIN_DAYS = 14`, `RECOMMENDATION_TARGET_DAYS = 7`, `RECOMMENDATIONS_MAX = 50` no `constants.py`.

**Fora do escopo**
- Incluir no pedido: a tela manda a linha no `PATCH /orders/{order_id}` da [Purchasing 02](./SPEC-02-ORDERS-DRAFTS-PURCHASING.md) (P-02, "inclusão fácil"); nada novo no backend.
- Tela de configuração de janela e dias-alvo (acordo §7).
- Semi-preparado (não recebe compra) e insumo inativo: ficam de fora (decisão 19).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/purchasing/services/recommendations.py` | criar | §6 |
| `backend/src/modules/purchasing/schemas/recommendations.py` | criar | §5 |
| `backend/src/modules/purchasing/routers/orders.py` | alterar | `GET /orders/recommendations`, antes de `/{order_id}` |
| `backend/src/modules/purchasing/constants.py` | alterar | As três constantes do §2 |
| `backend/src/modules/purchasing/README.md` | alterar | `services/recommendations.py`; dependência do `stock_count` |
| `backend/tests/modules/purchasing/test_recommendations_rules.py` | criar | Casos 01 a 20 (funções puras) |
| `backend/tests/modules/purchasing/test_recommendations_api.py` | criar | Casos 21 a 32 |

Conferido no código (2026-12-18):
- O `purchasing` lê `stock_count.public.get_item_consumption` (Stock-Count 39) e `inventory.public` (`get_stock_items`, `get_item_packages`, `get_item_supplier_links`, `get_last_purchases`, `to_display`, `factor_to_base`). Nenhum dos dois importa o `purchasing` (decisão 4): sem ciclo.
- `StockItemInfo` traz `balance`, `min_stock` e (Inventory 55) `max_stock` na unidade-base, `kind`, `is_active`, `unit`, `base_unit`, `name`, `sku` e `category`.
- `ItemPackageInfo.factor` é unidade-base por embalagem, 4 casas; `is_active` separa as que valem.
- Nenhum teste existente quebra (rota e arquivos novos).

## 4. Contrato da API

### `GET /api/v1/purchasing/orders/recommendations`

`PurchasingContext` (admin e estoquista; cozinheiro `403 FORBIDDEN_ROLE`). Sem parâmetros. `200 SuccessResponse[RecommendationsOut]`.

- Lista com **limite fixo** de 50 (`api-contract.md` §4.7), por menor cobertura; `total` diz quantos entrariam sem o limite.
- **Sem erro de "sem base"**: o acordo §4 previa `NO_CONSUMPTION_BASE`; aqui ele vira o estado `consumption_base = "none"` da resposta (D7). Uma leitura sem resultado não é falha (T-03).

```json
{
  "success": true,
  "data": {
    "generated_at": "2026-12-18T13:05:00Z",
    "window_min_days": 14,
    "target_days": 7,
    "consumption_base": "ready",
    "total": 2,
    "items": [
      {
        "item": { "id": "3c2a…", "name": "Muçarela", "sku": "LAT-01", "unit": "kg", "base_unit": "g" },
        "category": "Laticínios",
        "balance": "6.000",
        "projected_balance": "1.800",
        "daily_consumption": "1.400",
        "coverage_days": "1.3",
        "min_stock": "3.000",
        "max_stock": "15.000",
        "reasons": ["coverage", "below_min"],
        "suggested_quantity": "8.000",
        "suggested_unit": "kg",
        "suggested_package": null,
        "suggested_supplier": { "id": "6f1c…", "name": "Distribuidora Alvorada" },
        "suggested_supplier_source": "last_purchase",
        "reference_price": "38.9000",
        "reference_source": "supplier",
        "estimated_total": "311.20",
        "window": { "start": "2026-12-01T12:37:00Z", "end": "2026-12-15T13:05:00Z", "days": "14.0194", "cycles": 2, "last_count_code": "CT-0042" }
      }
    ]
  }
}
```

Exemplo fictício: corte há 3 dias, consumo de 1,4 kg/dia, alvo `max(9,8; 3) = 9,8 kg`, `q₀ = 8 kg` (o máximo deixaria 13,2 kg).

## 5. Schemas (`schemas/recommendations.py`)

```python
class ConsumptionBase(StrEnum):
    READY = "ready"  # at least one raw active item has a consumption base
    NONE = "none"  # no raw active item was counted in two validated counts yet: "sem base" on the screen


class RecommendationReason(StrEnum):
    COVERAGE = "coverage"  # projected coverage under the target days
    BELOW_MIN = "below_min"  # projected balance under the minimum stock


class RecommendationWindowOut(BaseModel):
    start: datetime
    end: datetime  # the last cut of the item
    days: Decimal  # 4 places
    cycles: int
    last_count_code: str  # "CT-0042"


class SuggestedPackageOut(BaseModel):
    id: uuid.UUID
    name: str
    factor: Decimal  # base units per package, 4 places
    count: int  # packages to buy


class RecommendationOut(BaseModel):
    item: ItemRefOut  # Purchasing 02
    category: str
    balance: Decimal  # display unit, 3 places: the raw balance of the ledger
    projected_balance: Decimal  # display unit, 3 places
    daily_consumption: Decimal  # display unit per day, 3 places
    coverage_days: Decimal  # 1 place
    min_stock: Decimal | None  # display unit, 3 places
    max_stock: Decimal | None
    reasons: list[RecommendationReason]  # why it entered, in this order
    suggested_quantity: Decimal  # display unit, 3 places (the packages times the factor, when there is one)
    suggested_unit: Unit  # the display unit of the item
    suggested_package: SuggestedPackageOut | None
    suggested_supplier: SupplierRefOut | None  # Purchasing 02 §6.3
    suggested_supplier_source: SuggestionSource | None
    reference_price: Decimal | None  # R$ per display unit, 4 places
    reference_source: ReferenceSource | None
    estimated_total: Decimal | None  # R$, 2 places
    window: RecommendationWindowOut


class RecommendationsOut(BaseModel):
    generated_at: datetime
    window_min_days: int  # 14
    target_days: int  # 7
    consumption_base: ConsumptionBase
    total: int  # items that enter, before the limit
    items: list[RecommendationOut]  # at most 50, lowest coverage first
```

## 6. Especificação técnica

### 6.1. Leitura (número fixo de consultas)

1. `get_item_consumption(session, ctx, min_window_days=14)` (Stock-Count 39): todos os insumos da empresa com ciclo, numa leitura agregada (V2 §12).
2. `get_stock_items` desses ids → fica só **bruto e ativo** (semi-preparado e inativo fora, decisão 19).
3. Cálculo do §6.2 para cada um; os que entram são ordenados (§6.4) e cortados em 50.
4. Só para os 50: `get_item_packages`, `get_item_supplier_links`, `get_last_purchases` → embalagem, fornecedor e preço (`pricing`, Purchasing 02 §6.3).

Total: as 2 consultas da contagem, as 2 do `get_stock_items`, 2 de embalagens, 1 de vínculos e até 2 de última compra, para 1 ou 500 insumos (caso 28). Nada é travado nem gravado.

### 6.2. Regras por insumo (funções puras, em unidade-base, `Decimal`)

Com `now` lido uma vez, `c = ItemConsumption`, `s = StockItemInfo`:

| Grandeza | Fórmula | Arredondamento |
|----------|---------|----------------|
| Consumo diário `d` | `c.consumed / c.days` | sem arredondar no cálculo; saída 3 casas na unidade de exibição |
| Dias desde o corte `e` | `(now - c.window_end)` em dias | idem |
| Saldo projetado `p` | `max(0, s.balance - d × e)` | idem |
| Cobertura `k` | `p / d` | saída 1 casa (`ROUND_HALF_UP`) |
| Alvo `t` | `max(d × 7, s.min_stock or 0)` | — |
| Bruta `q₀` | `t - p`; com máximo, `min(q₀, s.max_stock - p)` | — |

1. **Sem consumo** (`d <= 0`, inclui sobra líquida): fica de fora, mesmo abaixo do mínimo (regra do usuário, V2 §8).
2. **Entra** quando `k < 7` (`coverage`) **ou** `p < min_stock` (`below_min`); `reasons` lista as duas quando valem.
3. Entrou, mas `q₀ <= 0` (o máximo não deixa comprar nada): fica de fora (D4).
4. **Arredondamento** (decisão 19, "arredondada para a embalagem"): passo = fator da **menor embalagem ativa** do insumo; sem embalagem ativa, 1 unidade de exibição (`factor_to_base(unit)`: 1 kg, 1 l, 1 un; 1 g ou 1 ml quando a exibição é g ou ml). `q = ceil(q₀ / passo) × passo`. O arredondamento vem **depois** do teto do máximo e pode passar dele em menos de um passo (D5).
5. `suggested_package = {id, name, factor, count = q / passo}` quando o passo é uma embalagem; senão `null`.
6. Preço de referência e `estimated_total = round(q × reference_price, 2)` pelo `pricing` com o fornecedor sugerido.
7. Conversões para a unidade de exibição pelo `to_display` do `inventory`; quantidade em 3 casas, `ROUND_HALF_UP`.

### 6.3. Base de consumo

`consumption_base = "none"` quando nenhum insumo **bruto e ativo** tem ciclo (empresa nova, contagens ainda não validadas duas vezes); `"ready"` caso contrário, mesmo que `items` venha vazio (todos com cobertura boa).

### 6.4. Ordem e limite

Por `coverage_days` sem arredondar (crescente), depois nome normalizado, depois `item.id`. `total` antes do corte; `items` com os 50 primeiros.

### 6.5. Fusos

Todos os cálculos de tempo em instantes UTC (`now`, `window_end`); nenhuma data local. O fuso da empresa e o da sessão do banco não mudam o resultado (caso 31).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Rota fica em `/orders/recommendations` | Acordo §4 (esboço); a lista existe para o Novo pedido |
| D2 | Alvo = maior entre 7 dias de consumo e o mínimo | O insumo que entra só pelo mínimo (`below_min`) precisa de quantidade que o leve ao mínimo; com só `d × 7` a sugestão seria zero |
| D3 | Sem consumo fica de fora mesmo abaixo do mínimo | Regra do usuário (V2 §8): "não recomendar insumo só por estar baixo" |
| D4 | Entra, mas o máximo zera a compra → fica de fora | Sugerir 0 é ruído; o saldo projetado já está no máximo |
| D5 | Passo = menor embalagem ativa; arredonda para cima depois do teto | "Arredondada para a embalagem" (decisão 19) sem escolher por conta própria a embalagem grande; a embalagem não se divide, então passar do máximo em menos de uma é aceito |
| D6 | Limite de 50, com `total` | Lista sem paginação precisa de limite de negócio (`api-contract.md` §4.7); 50 cabe na seção "Insumos importantes" e cobre o urgente (menor cobertura primeiro) |
| D7 | `NO_CONSUMPTION_BASE` vira estado da resposta, não erro HTTP | Uma leitura sem base não é falha; a tela mostra o aviso e segue com a busca manual (acordo §4 era esboço: "as specs fecham") |
| D8 | Janela 14, dias-alvo 7, fixos em constantes | Decisão 19 e Q-02; sem tela de configuração (acordo §7) |
| D9 | Fornecedor e preço só para os 50 mostrados | Evita ler vínculos e compras de insumos que não aparecem (V2 §12) |

## 8. Ajustes em outras specs e docs (ao concluir)

- [Acordo](../../docs/purchasing/ACORDO.md) §4: `NO_CONSUMPTION_BASE` registrado como estado (D7), por nota de revisão.
- `docs/purchasing/SUMMARY.md` e `CHANGELOG.md`; [índice](./README.md) com a rota.

## 9. Critérios de aceite

- [ ] Regras do §6.2 nos casos 01 a 20 (funções puras, sem banco).
- [ ] Rota com papéis, isolamento, ordem, limite e base (casos 21 a 30).
- [ ] Fuso sem efeito e número fixo de consultas (casos 28 e 31).
- [ ] Suíte completa do backend verde.

## 10. Casos de teste

### `test_recommendations_rules.py` (funções puras; insumo em g, exibição em kg)

| # | Caso | Esperado |
|---|------|----------|
| 01 | Consumo 14 kg em 14 dias, corte há 2 dias, saldo 6 kg | `d=1 kg/dia`, `p=4 kg`, `k=4.0`, entra por `coverage` |
| 02 | Mesmo do 01 com saldo 9 kg | `p=7 kg`, `k=7.0`: **não** entra (estritamente menor) |
| 03 | `p=0` (saldo menor que o consumo projetado) | `p=0`, `k=0.0`, entra |
| 04 | Consumo 0 e saldo abaixo do mínimo | Fora (sem consumo) |
| 05 | Consumo negativo (sobra líquida) | Fora |
| 06 | Cobertura 10 dias, `p` abaixo do mínimo | Entra por `below_min`; `q₀ = min − p` |
| 07 | Cobertura 3 dias e abaixo do mínimo | `reasons=["coverage","below_min"]`; alvo = maior dos dois |
| 08 | `q₀ = 7 − 4 = 3 kg`, sem embalagem, exibição kg | `suggested_quantity="3.000"`, sem pacote |
| 09 | `q₀ = 2,3 kg`, sem embalagem | `3.000` (passo de 1 kg) |
| 10 | Exibição em g, `q₀ = 2.301,5 g` | `2302.000` g |
| 11 | Embalagens ativas de 5 kg e 1 kg, `q₀ = 2,3 kg` | Passo 1 kg: 3 embalagens de 1 kg, `suggested_quantity="3.000"` |
| 12 | Só embalagem de 5 kg ativa (a de 1 kg inativa), `q₀ = 2,3 kg` | 1 embalagem de 5 kg, `5.000` |
| 13 | Máximo 10 kg, `p = 4 kg`, alvo 12 kg | `q₀ = 6 kg` (teto) |
| 14 | Máximo 10 kg, `p = 4 kg`, embalagem de 4 kg, `q₀ = 6 kg` | 2 embalagens (8 kg): passa do máximo em menos de uma (D5) |
| 15 | `p` já no máximo e cobertura < 7 | Fora (D4) |
| 16 | Embalagem de fator fracionário (0,75 kg), `q₀ = 2 kg` | 3 embalagens, `2.250` |
| 17 | Arredondamento da saída: `d = 0,0333…` kg/dia | `daily_consumption="0.033"`, `coverage_days` com 1 casa `HALF_UP` |
| 18 | Unidade `un` com embalagem de 12 | Passo 12 un |
| 19 | `estimated_total` de 3 kg a R$ 38,90/kg | `"116.70"` |
| 20 | Corte no futuro próximo por relógio do banco adiantado (`e < 0`) | `e` tratado como 0 (projetado não cresce) |

### `test_recommendations_api.py`

| # | Caso | Esperado |
|---|------|----------|
| 21 | Empresa sem contagem validada | `200`, `consumption_base="none"`, `items=[]`, `total=0` |
| 22 | Insumos com base e cobertura boa | `consumption_base="ready"`, `items=[]` |
| 23 | Três insumos que entram, coberturas 4, 0 e 2 | Ordem 0, 2, 4 |
| 24 | Semi-preparado com consumo baixo; insumo inativo com consumo | Fora |
| 25 | Insumo contado uma vez só | Fora (sem base) |
| 26 | 60 insumos que entram | `items` com 50, `total=60` |
| 27 | Fornecedor sugerido pela última compra; sem compra, pelo menor preço | `suggested_supplier_source` `last_purchase`; `lowest_price` |
| 28 | 3 e 60 insumos com base | Mesmo número de consultas |
| 29 | Insumos e contagens da empresa B | Fora |
| 30 | Cozinheiro | `403 FORBIDDEN_ROLE` |
| 31 | Contagens perto da meia-noite local com a sessão do banco em `America/Sao_Paulo` | Mesmo resultado que em UTC |
| 32 | Contagem do meio estornada; contagem parcial que contou o insumo | Janela pela regra da Stock-Count 39 (`window.cycles` e `days` certos) |
