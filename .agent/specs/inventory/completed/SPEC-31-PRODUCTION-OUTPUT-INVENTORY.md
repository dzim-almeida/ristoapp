# Inventory 31 — Contrato da OP: Entrada pelo custo da ficha

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-01) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 30 |
| Bloqueia     | Production 20 |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 84, 88, 91 e 101 |

---

> **Revisão 2 (2026-12-07) — [Production 22](../../production/completed/SPEC-22-LABEL-CHECK-LOSS-PRODUCTION.md):** `post_production_output` deixa de ler as leituras da OP e de travar os insumos lidos: só o insumo de saída é travado, e o lote nasce com a validade do modo (decisão 156), sem a marca "origem não informada". `CreatedLot` fica com `id`, `code` e `expires_at`.

> **Revisão 1 (2026-12-01) — implementação:** a trava era das leituras; a prova por mutação mostrou um **impasse** com a devolução (o lote novo aponta para o lote lido, que a devolução segura). Passou a ser dos insumos, na ordem de sempre. Provas por mutação: 12, todas mortas. Sem migração.

## 1. Objetivo

Dar à OP um contrato em que concluir só **cria o lote, as etiquetas e a Entrada**, pelo custo da ficha, sem reservar, sem baixar e sem exigir saldo.

## 2. Escopo

**Dentro do escopo**
- `post_production_output`: Entrada pelo custo da ficha, custo incompleto, validade herdada das etiquetas lidas na OP e "origem não informada".
- O detalhe do lote mostra o que a OP leu, **descontadas as devoluções**.

**Fora do escopo (quem tira)**
- Trocar a OP para este contrato e apagar `reserve_stock`, `release_reservations`, `post_production_completion` e `post_production_loss`: Production 20, o único consumidor.
- Apagar a separação (rotas, escrita e o estado das etiquetas): Operational 09, porque o aparelho ainda a usa. As tabelas: Stock-Count 22.
- Saída, Perda e Ajuste manuais, que ainda olham reserva e separação: Inventory 29.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/services/production_output.py` | criar | §6.1 |
| `backend/src/modules/inventory/services/labels.py` | alterar | `list_lot_inputs` líquido (§6.2) |
| `backend/src/modules/inventory/database/repository.py` | alterar | `lot_input_lines` com as devoluções |
| `backend/src/modules/inventory/public.py`, `README.md` | alterar | Contrato |
| `backend/tests/modules/inventory/test_production_output_public.py` | criar | §10 |
| `backend/tests/test_architecture.py` | alterar | Contrato |

Conferido no código (2026-12-01): o custo médio fica na última linha mesmo com saldo zero (F27), salvo estorno que refaz a média; `create_lot` herda a menor validade de `consumed`; `lot_input_lines` lê só `production_use`, sem as devoluções da Inventory 30; `ledger.append` aceita `effective_at`.

## 4. Contrato da API

Nenhuma rota nova. `GET /inventory/lots/{id}/inputs`: cada insumo aparece uma vez, com a quantidade líquida; o que foi todo devolvido some. Nas OPs novas, só as etiquetas lidas (o bruto fica no detalhe da OP).

## 5. Schemas

Sem mudança.

## 6. Especificação técnica

### 6.1. `post_production_output`

```python
async def post_production_output(session, ctx: SecurityContext, reference: StockReference, *,
    output_item_id: uuid.UUID, output_quantity: Decimal, estimate: Sequence[EstimateLine],
    lot: LotRequest, reason: str | None, device_id: uuid.UUID | None = None) -> ProductionOutput:
    """The lot, its labels and the Entrada of a completed order (decisions 84, 88 and 90). Never commits."""

EstimateLine(item_id, quantity)                                # base unit, as copied at the opening
EstimatedLine(item_id, quantity, unit_cost | None, total_value)
ProductionOutput(lines, total_value, output_unit_cost, missing_cost, lot: CreatedLot)
```

1. Trava, por id, o insumo produzido e os insumos das etiquetas lidas na OP, como a devolução trava. Os brutos não são travados: nada sai.
2. Custo de cada linha = quantidade × último custo médio conhecido, em centavos (metade para cima), **com ou sem saldo**. Sem nenhum custo: zero, e `missing_cost`.
3. Lote com a menor validade entre o modo e os lotes **ainda** lidos (leitura menos devoluções).
4. `origin_unlotted` (já existe; passa a querer dizer "origem não informada") = algum semi-preparado da estimativa sem leitura que reste.
5. Uma linha `production_output`, com a data do fato em `lot.produced_at`.

Recusas (`InventoryContractError`): insumo desconhecido ou de outra empresa, produzido que não é semi-preparado ou está na estimativa, quantidades não positivas ou não exatas, motivo longo.

### 6.2. `list_lot_inputs`

Soma, por insumo e por lote, as linhas `production_use` e `label_return` da referência; some o que der zero. Ordem: primeira linha do insumo. Lotes: "Sem lote", depois validade e código, como hoje.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A remoção de reserva e separação vai junto de quem as usa | Cada commit fica verde; nada é entregue no meio da série |
| D2 | Os insumos lidos na OP são travados antes do lote | Uma devolução simultânea ou entra na conta, ou encontra o lote e marca "origem corrigida" (125) |
| D3 | Ler do semi **qualquer** quantidade tira a marca daquele semi | A 91 fala em "sem leitura"; conferir a quantidade é do relatório (116) |

## 8. Ajustes em outras specs

- Inventory 19 (concluída): nota sobre `inputs` líquido. Inventory 17 e 18 (concluídas): nota de que a Production 20 troca o contrato.

## 9. Critérios de aceite

- [x] Concluir sem saldo nenhum grava o lote e a Entrada, e nenhuma linha de saída.
- [x] O saldo do lote é a soma das etiquetas.
- [x] Suíte completa e `check_harness.py` verdes.

## 10. Casos de teste

| # | Caso | Esperado |
|---|------|----------|
| 01 | Molho: tomate e cebola com custo, rendimento menor | Uma linha só; total, custo por unidade e média do produzido |
| 02 | Insumo sem saldo e com custo; insumo sem nenhum custo | Último custo; zero e `missing_cost` |
| 03 | Semi usado, com custo próprio | Entra no custo |
| 04 | Centavos por linha | Arredondados para cima na metade |
| 05 | Etiquetas lidas na OP: duas, uma devolvida | Validade da que ficou; `limited_by` certo |
| 06 | Semi sem leitura; lido; lido e devolvido; pote devolvido em parte | Marca; sem marca; marca; sem marca |
| 07 | Porcionado com "Restante" | Saldo = etiquetas; data do fato = `produced_at`; dispositivo gravado |
| 08 | Recusas de §6.1, insumo de outra empresa incluído | Nada gravado |
| 09 | Sem `commit`: desfazer a transação | Nada gravado |
| 10 | `inputs` do lote: lidas, devolvida, sobra etiquetada; OP antiga | Líquido; igual a hoje |
| 11 | Devolução simultânea à conclusão (concorrência) | Ou fora da validade, ou `origin_corrected`; nunca nenhuma das duas |
