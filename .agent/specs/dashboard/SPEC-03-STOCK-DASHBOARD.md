# Dashboard 03 — Estoque de hoje: `GET /dashboard/stock`

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (escrita em 2026-12-03) |
| Camada       | Backend (FastAPI) |
| Dependências | Dashboard 01 (módulo e papel); Inventory 37 (`get_stock_position`, `get_level_counts`, `get_expiry_risks`); Stock-Count 29 (`get_recent_counts`) |
| Bloqueia     | Dashboard 09 |
| Referência   | [Acordo do dashboard](../../docs/dashboard/ACORDO.md) decisões 10 a 12, 44, 45, 49 e 50; mapa dos campos (§3): "Rosca do estoque", "Abaixo do mínimo e zerados", "Riscos de vencimento" |

> **Revisão 1 (2026-12-05) — decisão 77 do acordo do dashboard (F12 da `feat/count-and-label`):** `below_minimum.out_of_stock` ("Zerados") conta só os insumos sem estoque **com mínimo** (Inventory 37, Revisão 2). Na igualdade com as listas (§6 e caso 14), ele bate com `GET /inventory/items?stock_level=below_minimum_out_of_stock`, não com `?stock_level=out_of_stock`. O caso 7 ganha um zerado com mínimo 0, que fica fora de `out_of_stock` e do `total`.

---

## 1. Objetivo

A seção "Estoque" do painel mostra a **posição de agora**, não a do período: a rosca por categoria (valor registrado e cobertura de custo), o "Estoque abaixo do mínimo" dividido em zerados e com saldo, e os "Riscos de vencimento". Esta rota junta as três leituras do `inventory` (Inventory 37) com a data da última contagem completa (decisão 10) e devolve tudo pronto, sem recalcular regra de negócio.

## 2. Escopo

**Dentro do escopo**
- `GET /dashboard/stock` e os schemas da §5.
- Cada número vem de uma leitura pública já definida; a rota só monta e nomeia.

**Fora do escopo**
- As leituras em si e os filtros de Estoque e Lotes (Inventory 37); as telas de destino (Inventory 41).
- Cores e avisos (decisão 50): são do frontend. O backend devolve os números e o contador de cada faixa.
- Período e comparação: esta seção ignora o seletor (decisão 2); não há variação.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/dashboard/schemas/stock.py` | criar | Schemas da §5 |
| `backend/src/modules/dashboard/services/stock.py` | criar | `get_stock` (§6) |
| `backend/src/modules/dashboard/routers/stock.py` | criar | `GET /dashboard/stock` |
| `backend/src/modules/dashboard/router.py` | alterar | Incluir o roteador |
| `backend/src/modules/dashboard/README.md` | alterar | Linhas dos arquivos novos |
| `backend/tests/modules/dashboard/test_stock.py` | criar | §10 |

Conferido no código (2026-12-03), nas specs de contrato:
- Inventory 37: `get_stock_position(session, ctx)` → `StockPosition(as_of, total_value, items_with_balance, items_without_cost, categories[])`; `get_level_counts` → `LevelCounts(out_of_stock, below_minimum_with_balance, total)`; `get_expiry_risks(session, ctx, timezone=...)` → `ExpiryRisks(as_of, expired, within_24h, in_2_to_3_days, unlotted_items)`.
- Stock-Count 29: `get_recent_counts(limit=1, complete_only=True)` dá o corte da última contagem completa não estornada (o mesmo valor de `last_complete_count_at`).
- Inventory 37 não filtra por papel: o admin é quem lê aqui (Dashboard 01 D1), e o cozinheiro nunca chega a esta rota.

## 4. Contrato da API

| Rota | Papéis | Resposta |
|------|--------|----------|
| `GET /dashboard/stock` | `admin` | `200` com `SuccessResponse[StockOut]` |

Sem parâmetros: qualquer parâmetro de período mandado pelo frontend é ignorado (decisão 2; o frontend pode mandar a mesma query nas seis rotas). Erros: `403 FORBIDDEN_ROLE`. Nada de erro de período, porque a rota não o lê.

## 5. Schemas

```python
class CategorySlice(BaseModel):
    category_id: uuid.UUID
    name: str
    value: Decimal                  # R$, 2 places: the known part
    share_percent: Decimal | None   # value / total_value x 100, 1 place; None when total_value is zero
    items_with_balance: int
    items_without_cost: int         # balance above zero and no average cost

class StockValueBlock(BaseModel):
    as_of: datetime                 # the instant of the position (UTC)
    total_value: Decimal
    items_with_balance: int
    items_without_cost: int         # the coverage warning (decision 10)
    last_complete_count_at: datetime | None
    categories: list[CategorySlice]     # highest value first; empty when there is no stock

class BelowMinimumBlock(BaseModel):
    total: int                      # the pill "12 insumos"
    out_of_stock: int               # "Zerados"
    below_minimum_with_balance: int # "Com saldo, abaixo do mínimo"

class ExpiryBlock(BaseModel):
    as_of: datetime
    expired: int
    within_24h: int
    in_2_to_3_days: int
    expiring_total: int             # within_24h + in_2_to_3_days: the "a vencer" pill (decision 44)
    unlotted_items: int             # semi-prepared items with balance without a lot (conditional warning)

class StockOut(BaseModel):
    generated_at: datetime
    value: StockValueBlock
    below_minimum: BelowMinimumBlock
    expiry: ExpiryBlock
```

## 6. Especificação técnica

`get_stock(session, ctx)` chama, em sequência na mesma sessão: `get_stock_position`, `get_level_counts`, `get_expiry_risks` (passando `DEFAULT_TIMEZONE` do `stock_count.public`, a mesma fonte do dia operacional) e `get_recent_counts(limit=1, complete_only=True)`.

- `share_percent` é calculado aqui (`value / total_value × 100`, meio para cima, 1 casa), porque a rosca e a legenda precisam do mesmo número; `None` com `total_value == 0`. A soma das fatias pode não dar 100,0 por arredondamento; o frontend não ajusta.
- `categories` mantém a ordem do contrato (valor decrescente, nome, id) e **não** corta: a rosca decide agrupar o resto (design). Categoria sem saldo positivo não vem.
- `expiring_total = within_24h + in_2_to_3_days`.
- Cada número abre **exatamente** a mesma população (decisão 11 do acordo): `out_of_stock` é o total do filtro `stock_level=out_of_stock` do Estoque, `below_minimum_with_balance` o de `below_minimum_with_balance`, `expired`, `within_24h` e `in_2_to_3_days` os de `status=expired`, `expiring` e `in_2_to_3_days` de Lotes, e `items_without_cost` o de `without_cost=true`. O teste 14 fixa essa igualdade.
- Todas as leituras isolam por `ctx.company_id`; não há escrita nem commit.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A rota ignora o período | Decisão 2: estoque e alertas mostram a posição atual, com data própria (`as_of`) |
| D2 | `share_percent` vem pronto | A mesma conta serve a rosca, a legenda e o tooltip; fica uma regra de arredondamento só |
| D3 | `last_complete_count_at` vem do contrato de contagens | Decisão 10 pede a data da última contagem completa; `get_recent_counts` já a dá sem montar a Visão Geral |
| D4 | Os dois blocos de alerta carregam o total pronto (`total`, `expiring_total`) | Os selos "12 insumos" e "a vencer" somam as partes (decisões 44 e 45); a soma vive no backend para não divergir do filtro |
| D5 | O valor da rosca inclui insumo inativo com saldo | Decisão 10 ("valor registrado atual"): saldo parado vale dinheiro; é o `get_stock_position` da Inventory 37 (D1 dela) |

## 8. Ajustes em outras specs

- Nenhuma nota de revisão em spec concluída.

## 9. Critérios de aceite

- [ ] A rota devolve rosca, abaixo do mínimo e riscos de vencimento numa resposta.
- [ ] `value.total_value` é igual ao `total_stock_value` do resumo do Estoque (sem filtro de tipo) e a soma das fatias é igual a ele.
- [ ] `below_minimum.total` é igual a `out_of_stock + below_minimum_with_balance` e ao `below_minimum` do resumo do Estoque.
- [ ] Cada contador é igual ao total da lista de destino com o filtro correspondente (Estoque e Lotes).
- [ ] A faixa "2 a 3 dias" e "Em 24 horas" não se sobrepõem e `expiring_total` é a soma.
- [ ] Nada de outra empresa entra; estoquista e cozinheiro recebem `403 FORBIDDEN_ROLE`.
- [ ] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/dashboard/test_stock.py`**

1. Admin: `200` com `value`, `below_minimum` e `expiry`; estoquista e cozinheiro `403 FORBIDDEN_ROLE`; sem token `401`; `Cache-Control: no-store`.
2. Duas categorias com saldo: `categories` em ordem de valor decrescente, com `share_percent` de uma casa.
3. `share_percent` é `None` com estoque zerado; a lista de `categories` fica vazia.
4. Insumo com saldo e sem custo: entra em `items_without_cost` (total e na categoria) e vale zero.
5. Insumo inativo com saldo entra na rosca; insumo sem saldo, não.
6. `total_value` é igual ao `total_stock_value` de `GET /inventory/items/summary`, e a soma das fatias é igual a `total_value`.
7. `below_minimum`: zerados e com saldo separados; `total` é a soma e é igual ao `below_minimum` do resumo.
8. Insumo inativo fica fora dos contadores de abaixo do mínimo.
9. `expiry`: lote vencido, lote em 23 h, lote em 25 h com data local dentro de `hoje + 2` e lote em 4 dias caem nas faixas certas e o último não conta.
10. `expiring_total == within_24h + in_2_to_3_days`; lote esgotado não conta.
11. `unlotted_items` conta semi-preparado com saldo maior que a soma dos lotes.
12. `last_complete_count_at` é o corte da última contagem completa; contagem parcial e estornada não contam; sem contagem, `None`.
13. Parâmetros de período mandados pelo frontend (`mode`, `anchor`) não mudam a resposta nem dão erro.
14. Igualdade com as listas: `out_of_stock` igual ao total de `GET /inventory/items?stock_level=out_of_stock`, `below_minimum_with_balance` ao de `...=below_minimum_with_balance`, `expired`, `within_24h` e `in_2_to_3_days` aos totais de `GET /inventory/lots?status=expired|expiring|in_2_to_3_days`, e `items_without_cost` ao de `GET /inventory/items?without_cost=true`.
15. Empresa B com estoque, lotes e contagens não aparece em nenhum bloco.
16. Sem nenhum insumo: tudo zero, listas vazias e `200`.
17. O fuso: lote que vence às 22:00 locais de `hoje + 2` entra em "2 a 3 dias" e o que vence às 00:00 locais de `hoje + 3` não (a regra de dia local, Inventory 37).
18. Um número limitado de consultas (posição, níveis, riscos e uma de contagens), sem laço por categoria.
