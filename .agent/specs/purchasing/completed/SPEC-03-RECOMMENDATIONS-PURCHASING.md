# Purchasing 03 — Insumos importantes: saldo projetado, cobertura e fornecedor sugerido

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-18) |
| Camada       | Backend (FastAPI) |
| Dependências | [Stock-Count 39](../../stock-count/completed/SPEC-39-CONSUMPTION-READ-STOCK-COUNT.md) (consumo por ciclo); [Inventory 55](../../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) (`max_stock`, vínculos, última compra); [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (router e `pricing`) |
| Bloqueia     | Spec de frontend da Nova compra (fase 4) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 3, 4, 11 e 19; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) P-02, §8, §12 ("consumo numa leitura agregada") e Q-02; [ADR-002](../../../docs/stock-count/adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md). Sem frame |

> **Revisão 1 (2026-12-18) — Compra e Pedido; sugestão sem quantidade nem valor (design da Onda 2, usuário):**
> **Revisão 2 (2026-12-18):** as fórmulas do §6.2 (consumo diário, saldo projetado e cobertura) vivem em `services/stock_projection.py` (funções puras), criado pela [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) Revisão 2, que as usa na linha do rascunho. `services/recommendations.py` importa de lá; as regras, os arredondamentos e os casos 01 a 14 não mudam.
>
> 1. **Vocabulário:** o que esta spec chamava de "pedido" é a **compra** (`CP-NNNN`; rota `/purchases`, Purchasing 02 Revisão 1). A lista alimenta a tela "Nova compra".
> 2. **A sugestão não traz quantidade nem valor** (usuário: "não temos dados precisos para isso"). Saem `suggested_quantity`, `suggested_unit`, `suggested_package`, `reference_price`, `reference_source` e `estimated_total` da resposta, o arredondamento à embalagem e a leitura de embalagens. A linha entra na compra com a quantidade em branco e o fornecedor sugerido já preenchido.
> 3. **O que continua:** quais insumos entram (cobertura abaixo de 7 dias ou abaixo do mínimo), o consumo, o saldo projetado, a cobertura, o fornecedor sugerido, a ordem e o limite de 50. A tela mostra "Estoque" (`projected_balance`), "Uso médio" (`daily_consumption`), "Acaba em ~N dias" e a data prevista (`generated_at` + `coverage_days`; só texto de tela) e "Abaixo do mínimo" (`reasons`).
> 4. **Regra do máximo:** deixa de ser teto de quantidade. Insumo com `max_stock` e saldo projetado **no máximo ou acima** fica de fora (D4, revisada).

---

## 1. Objetivo

Mostrar no Nova compra os **insumos que precisam ser comprados**, pela **saída** do estoque e não só por estarem baixos (regra do usuário, V2 §8): consumo diário pelos ciclos validados da contagem, **saldo projetado** (o saldo do bruto fica velho entre contagens, ADR-002), **cobertura em dias** e **fornecedor sugerido**, em ordem de menor cobertura (decisão 19). **Sem quantidade nem valor sugeridos** (Revisão 1). Janela de pelo menos 14 dias e cobertura-alvo de 7 dias, fixas.

## 2. Escopo

**Dentro do escopo**
- `GET /api/v1/purchasing/purchases/recommendations`.
- `services/recommendations.py`: o cálculo do §6, puro na parte numérica.
- `RECOMMENDATION_WINDOW_MIN_DAYS = 14`, `RECOMMENDATION_TARGET_DAYS = 7`, `RECOMMENDATIONS_MAX = 50` no `constants.py`.

**Fora do escopo**
- Incluir na compra: a tela manda a linha no `PATCH /purchases/{purchase_id}` da [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (P-02, "inclusão fácil"); nada novo no backend.
- Tela de configuração de janela e dias-alvo (acordo §7).
- Semi-preparado (não recebe compra) e insumo inativo: ficam de fora (decisão 19).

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

Conferido no código (2026-12-18):
- O `purchasing` lê `stock_count.public.get_item_consumption` (Stock-Count 39) e `inventory.public` (`get_stock_items`, `get_item_supplier_links`, `get_last_purchases`, `to_display`). Nenhum dos dois importa o `purchasing` (decisão 4): sem ciclo.
- `StockItemInfo` traz `balance`, `min_stock` e (Inventory 55) `max_stock` na unidade-base, `kind`, `is_active`, `unit`, `base_unit`, `name`, `sku` e `category`.
- Nenhum teste existente quebra (rota e arquivos novos).

## 4. Contrato da API

### `GET /api/v1/purchasing/purchases/recommendations`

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
        "suggested_supplier": { "id": "6f1c…", "name": "Distribuidora Alvorada" },
        "suggested_supplier_source": "last_purchase",
        "window": { "start": "2026-12-01T12:37:00Z", "end": "2026-12-15T13:05:00Z", "days": "14.0194", "cycles": 2, "last_count_code": "CT-0042" }
      }
    ]
  }
}
```

Exemplo fictício: corte há 3 dias, consumo de 1,4 kg/dia, saldo 6 kg → projetado 1,8 kg, cobertura 1,3 dia.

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
    suggested_supplier: SupplierRefOut | None  # Purchasing 02 §6.3: pre-fills the supplier of the line the screen adds
    suggested_supplier_source: SuggestionSource | None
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
4. Só para os 50: `get_item_supplier_links` e `get_last_purchases` → fornecedor sugerido (`pricing.suggest_supplier`, Purchasing 02 §6.3).

Total: as 2 consultas da contagem, as 2 do `get_stock_items`, 1 de vínculos e até 2 de última compra, para 1 ou 500 insumos (caso 22). Nada é travado nem gravado.

### 6.2. Regras por insumo (funções puras, em unidade-base, `Decimal`)

Com `now` lido uma vez, `c = ItemConsumption`, `s = StockItemInfo`:

| Grandeza | Fórmula | Arredondamento |
|----------|---------|----------------|
| Consumo diário `d` | `c.consumed / c.days` | sem arredondar no cálculo; saída 3 casas na unidade de exibição |
| Dias desde o corte `e` | `(now - c.window_end)` em dias | idem |
| Saldo projetado `p` | `max(0, s.balance - d × e)` | idem |
| Cobertura `k` | `p / d` | saída 1 casa (`ROUND_HALF_UP`) |

1. **Sem consumo** (`d <= 0`, inclui sobra líquida): fica de fora, mesmo abaixo do mínimo (regra do usuário, V2 §8).
2. **Entra** quando `k < 7` (`coverage`) **ou** `p < min_stock` (`below_min`); `reasons` lista as duas quando valem.
3. Entrou, mas `s.max_stock` existe e `p >= s.max_stock` (o saldo projetado já está no máximo): fica de fora (D4).
4. Conversões para a unidade de exibição pelo `to_display` do `inventory`; quantidades em 3 casas, `ROUND_HALF_UP`.

### 6.3. Base de consumo

`consumption_base = "none"` quando nenhum insumo **bruto e ativo** tem ciclo (empresa nova, contagens ainda não validadas duas vezes); `"ready"` caso contrário, mesmo que `items` venha vazio (todos com cobertura boa).

### 6.4. Ordem e limite

Por `coverage_days` sem arredondar (crescente), depois nome normalizado, depois `item.id`. `total` antes do corte; `items` com os 50 primeiros.

### 6.5. Fusos

Todos os cálculos de tempo em instantes UTC (`now`, `window_end`); nenhuma data local. O fuso da empresa e o da sessão do banco não mudam o resultado (caso 25).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Rota fica em `/purchases/recommendations` | Acordo §4 (esboço); a lista existe para o Nova compra |
| D2 | ~~Alvo = maior entre 7 dias e o mínimo~~ **(removida na Revisão 1)** | Sem quantidade sugerida não há alvo a calcular |
| D3 | Sem consumo fica de fora mesmo abaixo do mínimo | Regra do usuário (V2 §8): "não recomendar insumo só por estar baixo" |
| D4 | Entra, mas o saldo projetado já está no máximo → fica de fora | **(Revisão 1)** Sugerir um insumo que já está cheio é ruído; o máximo só exclui, não limita quantidade |
| D5 | ~~Passo = menor embalagem ativa~~ **(removida na Revisão 1)** | A tela não mostra quantidade sugerida; a pessoa digita a quantidade (e a embalagem) na linha da compra |
| D6 | Limite de 50, com `total` | Lista sem paginação precisa de limite de negócio (`api-contract.md` §4.7); 50 cabe na seção "Insumos importantes" e cobre o urgente (menor cobertura primeiro) |
| D7 | `NO_CONSUMPTION_BASE` vira estado da resposta, não erro HTTP | Uma leitura sem base não é falha; a tela mostra o aviso e segue com a busca manual (acordo §4 era esboço: "as specs fecham") |
| D8 | Janela 14, dias-alvo 7, fixos em constantes | Decisão 19 e Q-02; sem tela de configuração (acordo §7) |
| D9 | Fornecedor só para os 50 mostrados | Evita ler vínculos e compras de insumos que não aparecem (V2 §12) |

> **Revisão 3 (2026-12-18) — implementação:** (1) `evaluate` (regras puras) e `display_numbers` (as casas de saída) ficam em `services/recommendations.py`, para os casos 11 a 13 testarem a exibição sem banco; o `stock_projection.days_since` passou a nunca devolver dias negativos (caso 14), o que vale também para a linha do rascunho da Purchasing 02. (2) Fora do §3, arquivos de apoio: `constants.py` e o registro da rota no `routers/purchases.py` (previstos), `tests/modules/purchasing/conftest.py` (fixtures `count_world`, `count_queries`). (3) `NO_CONSUMPTION_BASE` registrado como estado no Acordo §4 (D7).

## 8. Ajustes em outras specs e docs (ao concluir)

- [Acordo](../../../docs/purchasing/ACORDO.md) §4: `NO_CONSUMPTION_BASE` registrado como estado (D7), por nota de revisão.
- `docs/purchasing/SUMMARY.md` e `CHANGELOG.md`; [índice](../README.md) com a rota.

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
