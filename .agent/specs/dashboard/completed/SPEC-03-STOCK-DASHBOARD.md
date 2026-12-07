# Dashboard 03 — Estoque de hoje: `GET /dashboard/stock`

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07) |
| Camada       | Backend (FastAPI) |
| Dependências | Dashboard 01 (módulo e papel); Inventory 43 (`get_stock_position`, `get_level_counts`, `get_expiry_risks`); Stock-Count 33 (`get_closings`) |
| Bloqueia     | Dashboard 09 |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 10 a 12, 44, 45, 49, 50, 107, 111 e 120; mapa dos campos (§3): "Rosca do estoque", "Abaixo do mínimo e zerados", "Riscos de vencimento"; frames D1 (`1913:1251`) e S2 (`1927:1264`) do Figma |

> **Revisão 1 (2026-12-05) — decisão 77 do acordo do dashboard (F12 da `feat/count-and-label`):** `below_minimum.out_of_stock` ("Zerados") conta só os insumos sem estoque **com mínimo** (Inventory 43, Revisão 2; era a 37). Na igualdade com as listas (§6 e caso 14), ele bate com `GET /inventory/items?stock_level=below_minimum_out_of_stock`, não com `?stock_level=out_of_stock`. O caso 7 ganha um zerado com mínimo 0, que fica fora de `out_of_stock` e do `total`.

> **Revisão 2 (2026-12-07) — ADR-003, renumeração e frames (acordo, decisões 91, 107, 111 e 120):** (1) as dependências ganham os números novos: Inventory 37 → **43** e Stock-Count 29 → **33**. (2) "Última contagem completa" é **só o fechamento de ciclo** (decisão 111): sai `get_recent_counts(complete_only=True)` (que a Stock-Count 33 removeu) e entra `get_closings`, o fechamento mais novo `complete` e não estornado, com o dia dele (frame: "última contagem completa em 29/11"). (3) O frame D1 mostra três faixas de vencimento e o selo "2 lotes a vencer"; a fila "Validade a revisar" saiu do painel (decisão 107), então `unlotted_items` sai da resposta (P1). (4) O painel não tem filtro de período (decisão 120): saem os parâmetros ignorados e o caso 13. O que não muda: a rota é a posição de **hoje**, os contadores e a igualdade com as listas.

> **Revisão 3 (2026-12-07) — implementação (B7 do roteiro):** (1) **Fuso:** a spec manda passar `DEFAULT_TIMEZONE` do `stock_count.public`, mas a Stock-Count 33 não o exporta (o contrato novo é só de ciclos); `get_expiry_risks` usa o próprio padrão do `inventory` (`LOCAL_TIMEZONE`, `America/Sao_Paulo`, o mesmo valor), e a rota o chama sem argumento. (2) **Igualdade com a lista (caso 14):** vale a Revisão 1: `out_of_stock` bate com `stock_level=below_minimum_out_of_stock`, e não com `out_of_stock` (o texto da §6 e o caso 14 ainda citam o segundo). (3) O caso 17 (dia local do vencimento) é o caso 17 da Inventory 43, já coberto lá; esta rota só repassa. (4) O arquivo de teste se chama `test_stock.py`, como na spec, e a contagem de consultas tem teto de 20 (caso 18).

---

## 1. Objetivo

A seção "Estoque" do painel mostra a **posição de agora**, não a do período: a rosca por categoria (valor registrado e cobertura de custo), o "Estoque abaixo do mínimo" dividido em zerados e com saldo, e os "Riscos de vencimento". Esta rota junta as três leituras do `inventory` (Inventory 43) com a data do último fechamento completo (decisões 10 e 111) e devolve tudo pronto, sem recalcular regra de negócio.

## 2. Escopo

**Dentro do escopo**
- `GET /dashboard/stock` e os schemas da §5.
- Cada número vem de uma leitura pública já definida; a rota só monta e nomeia.

**Fora do escopo**
- As leituras em si e os filtros de Estoque e Lotes (Inventory 43); as telas de destino (Inventory 47).
- Cores e avisos (decisão 50): são do frontend. O backend devolve os números e o contador de cada faixa.
- Ciclo e comparação: esta seção é a posição de hoje (decisões 2 e 120); não há variação nem parâmetro.
- A fila de semi-preparado com saldo sem lote ("Validade a revisar"): saiu do painel (decisão 107).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/dashboard/schemas/stock.py` | criar | Schemas da §5 |
| `backend/src/modules/dashboard/services/stock.py` | criar | `get_stock` (§6) |
| `backend/src/modules/dashboard/routers/stock.py` | criar | `GET /dashboard/stock` |
| `backend/src/modules/dashboard/router.py` | alterar | Incluir o roteador |
| `backend/src/modules/dashboard/README.md` | alterar | Linhas dos arquivos novos |
| `backend/tests/modules/dashboard/test_stock.py` | criar | §10 |

Conferido (2026-12-07), nas specs de contrato:
- Inventory 43: `get_stock_position(session, ctx)` → `StockPosition(as_of, total_value, items_with_balance, items_without_cost, categories[])`; `get_level_counts` → `LevelCounts(out_of_stock, below_minimum_with_balance, total)`; `get_expiry_risks(session, ctx, timezone=...)` → `ExpiryRisks(as_of, expired, within_24h, in_2_to_3_days, unlotted_items)`.
- Stock-Count 33: `get_closings(limit)` devolve os fechamentos validados, o mais novo primeiro, com `complete`, `reversed`, `cut_at` e `day`.
- Inventory 43 não filtra por papel: o admin é quem lê aqui (Dashboard 01 D1), e o cozinheiro nunca chega a esta rota.

## 4. Contrato da API

| Rota | Papéis | Resposta |
|------|--------|----------|
| `GET /dashboard/stock` | `admin` | `200` com `SuccessResponse[StockOut]` |

Sem parâmetros. Erros: `403 FORBIDDEN_ROLE`. A rota não lê ciclo, então não tem erro de ciclo.

## 5. Schemas

```python
class CategorySlice(BaseModel):
    category_id: uuid.UUID
    name: str
    value: Decimal                  # R$, 2 places: the known part
    share_percent: Decimal | None   # value / total_value x 100, 1 place; None when total_value is zero
    items_with_balance: int
    items_without_cost: int         # balance above zero and no average cost

class LastCompleteCount(BaseModel):  # the newest closing that is complete and not reversed (decision 111)
    execution_id: uuid.UUID
    code: str
    cut_at: datetime
    day: date                       # operational day of the cut: "última contagem completa em 29/11"

class StockValueBlock(BaseModel):
    as_of: datetime                 # the instant of the position (UTC)
    total_value: Decimal
    items_with_balance: int
    items_without_cost: int         # the coverage warning (decision 10)
    last_complete_count: LastCompleteCount | None   # None without a complete closing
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
    expiring_total: int             # within_24h + in_2_to_3_days: the "2 lotes a vencer" pill (decision 44)

class StockOut(BaseModel):
    generated_at: datetime
    value: StockValueBlock
    below_minimum: BelowMinimumBlock
    expiry: ExpiryBlock
```

## 6. Especificação técnica

`get_stock(session, ctx)` chama, em sequência na mesma sessão: `get_stock_position`, `get_level_counts`, `get_expiry_risks` (passando `DEFAULT_TIMEZONE` do `stock_count.public`, a mesma fonte do dia operacional) e `get_closings(limit=CLOSINGS_LOOKUP)`, com `CLOSINGS_LOOKUP = 50` em `constants.py` (o teto do contrato). `last_complete_count` é o primeiro fechamento da lista com `complete` verdadeiro e `reversed` falso, ou `None`.

- `share_percent` é calculado aqui (`value / total_value × 100`, meio para cima, 1 casa), porque a rosca e a legenda precisam do mesmo número; `None` com `total_value == 0`. A soma das fatias pode não dar 100,0 por arredondamento; o frontend não ajusta.
- `categories` mantém a ordem do contrato (valor decrescente, nome, id) e **não** corta: a rosca decide agrupar o resto (design). Categoria sem saldo positivo não vem.
- `expiring_total = within_24h + in_2_to_3_days`.
- Cada número abre **exatamente** a mesma população (decisão 11 do acordo): `out_of_stock` é o total do filtro `stock_level=out_of_stock` do Estoque, `below_minimum_with_balance` o de `below_minimum_with_balance`, `expired`, `within_24h` e `in_2_to_3_days` os de `status=expired`, `expiring` e `in_2_to_3_days` de Lotes, e `items_without_cost` o de `without_cost=true`. O teste 14 fixa essa igualdade.
- Todas as leituras isolam por `ctx.company_id`; não há escrita nem commit.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A rota não tem ciclo nem período | Decisões 2 e 120: estoque e alertas mostram a posição atual, com data própria (`as_of`) |
| D2 | `share_percent` vem pronto | A mesma conta serve a rosca, a legenda e o tooltip; fica uma regra de arredondamento só |
| D3 | A última contagem completa é o último fechamento completo e não estornado | Decisões 10 e 111: contagem completa que não fecha ciclo, como a parcial ou a de um insumo só, não conta. Vem de `get_closings`, sem montar a Visão Geral |
| D4 | Os dois blocos de alerta carregam o total pronto (`total`, `expiring_total`) | Os selos "12 insumos" e "a vencer" somam as partes (decisões 44 e 45); a soma vive no backend para não divergir do filtro |
| D6 | `unlotted_items` sai da resposta | A fila "Validade a revisar" saiu do painel (decisão 107) e o frame D1 não desenha o aviso; a leitura continua no contrato do inventário |
| D5 | O valor da rosca inclui insumo inativo com saldo | Decisão 10 ("valor registrado atual"): saldo parado vale dinheiro; é o `get_stock_position` da Inventory 43 (D1 dela) |

## 8. Ajustes em outras specs

- **Dashboard 09:** o rodapé do bloco lê `last_complete_count.day`; o atalho de vencimento é "Vencidos e a vencer" (decisão 107). **Constants:** `CLOSINGS_LOOKUP` entra em `constants.py` (a Dashboard 01 só tem as constantes de ciclo).

## 9. Critérios de aceite

- [x] A rota devolve rosca, abaixo do mínimo e riscos de vencimento numa resposta.
- [x] `value.total_value` é igual ao `total_stock_value` do resumo do Estoque (sem filtro de tipo) e a soma das fatias é igual a ele.
- [x] `below_minimum.total` é igual a `out_of_stock + below_minimum_with_balance` e ao `below_minimum` do resumo do Estoque.
- [x] Cada contador é igual ao total da lista de destino com o filtro correspondente (Estoque e Lotes).
- [x] A faixa "2 a 3 dias" e "Em 24 horas" não se sobrepõem e `expiring_total` é a soma.
- [x] `last_complete_count` é o último fechamento completo e não estornado, e não muda com contagem parcial.
- [x] Nada de outra empresa entra; estoquista e cozinheiro recebem `403 FORBIDDEN_ROLE`.
- [x] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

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
11. `categories` não é cortado: com oito categorias com saldo, as oito vêm (a rosca agrupa o resto no frontend).
12. `last_complete_count` é o fechamento completo mais novo; fechamento incompleto, estornado e contagem parcial não contam; sem fechamento completo, `None`. Um fechamento completo mais antigo vale quando o mais novo é incompleto.
13. O corpo não traz `unlotted_items` nem qualquer campo de ciclo.
14. Igualdade com as listas (Estoque e Lotes, Inventory 47 e Production 25): `out_of_stock` igual ao total de `GET /inventory/items?stock_level=out_of_stock`, `below_minimum_with_balance` ao de `...=below_minimum_with_balance`, `expired`, `within_24h` e `in_2_to_3_days` aos totais de `GET /inventory/lots?status=expired|expiring|in_2_to_3_days`, e `items_without_cost` ao de `GET /inventory/items?without_cost=true`.
15. Empresa B com estoque, lotes e contagens não aparece em nenhum bloco.
16. Sem nenhum insumo: tudo zero, listas vazias e `200`.
17. O fuso: lote que vence às 22:00 locais de `hoje + 2` entra em "2 a 3 dias" e o que vence às 00:00 locais de `hoje + 3` não (a regra de dia local, Inventory 43).
18. Um número limitado de consultas (posição, níveis, riscos e duas de fechamentos), sem laço por categoria.

## 11. Perguntas

| # | Pergunta | Recomendação |
|---|----------|--------------|
| P1 | O aviso de semi-preparado com saldo sem lote (`unlotted_items`) volta a algum lugar do painel? O frame D1 não o desenha e a decisão 107 tirou a fila "Validade a revisar" | **Fora do painel**, como na decisão 107. Se voltar, é um campo a mais em `ExpiryBlock` |

> **Perguntas decididas em 2026-12-07:** o usuário aceitou as recomendações da tabela acima; elas valem como decisões 125 a 136 do acordo (§O).
