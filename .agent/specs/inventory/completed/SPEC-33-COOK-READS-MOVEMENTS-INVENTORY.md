# Inventory 33 — Leituras do cozinheiro sem quantidade e movimentações dos cozinheiros

> **Revisão 2 (2026-12-06) — Inventory 39:** "Minhas movimentações" (`GET /inventory/my-movements`) e as movimentações do aparelho (`GET /operational/inventory/kitchen-movements`) saem (decisão 159); o cozinheiro só consulta no app e recebe `403` em descarte, perda pelo lote e reimpressão.

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 29, Inventory 30, Production 20 |
| Bloqueia     | Operational 09, Inventory 34 (frontend) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 122 e 126 (F33, F34) |

---

> **Revisão 1 (2026-12-02) — implementação:** (1) `ItemCookOut` leva também `is_resale` (o aparelho filtra vendas por ele) e `correction_factor` (a Inventory 11 o deixou para todos; não é estoque). (2) O aparelho perde a rota do histórico do lote; os insumos e lotes dele respondem com os schemas do cozinheiro. (3) A separação, que sai na Operational 09, segue respondendo com o lote completo. (4) Linhas que empatam na data (uma transação só) saem na ordem do livro; os testes conferem a ordem à parte. Provas por mutação: 12; as 2 que sobreviveram (perda cancelada e Perda manual antiga) ganharam casos e morreram.

> **Nota (2026-12-02) — Operational 09:** `list_kitchen_movements` aceita um `TenantContext`; sem usuário (o aparelho), `can_edit` vale para a perda ainda não coberta por contagem, e a correção confere o autor pelo PIN.

## 1. Objetivo

O cozinheiro deixa de ver quantidade em estoque, salvo as porções dos semi-preparados, e ganha as próprias movimentações.

## 2. Escopo

**Dentro do escopo**
- Insumos e lotes com schema próprio para o cozinheiro (o servidor não envia o campo).
- `GET /inventory/my-movements` e o contrato das movimentações da cozinha para o aparelho.

**Fora do escopo**
- Rota do aparelho para as movimentações (12 h, filtro por nome): Operational 09. Telas: Inventory 34.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/schemas/{items,lots}.py`, `schemas/kitchen_movements.py` | alterar e criar | §5 |
| `backend/src/modules/inventory/services/{items,lots}.py`, `services/kitchen_movements.py` | alterar e criar | §6 |
| `backend/src/modules/inventory/routers/{items,lots}.py`, `routers/kitchen_movements.py`, `database/repository.py`, `public.py`, `README.md`; `backend/src/main.py` | alterar e criar | §4 |
| `backend/src/modules/operational/routers/{reading,protected}.py` | alterar | Respostas com os schemas do cozinheiro |
| `backend/tests/modules/inventory/`, `backend/tests/modules/operational/` | criar e alterar | §10 |

Conferido no código (2026-12-02): itens e lotes aceitam todos os papéis e só escondem R$ (F33); o aparelho usa os mesmos schemas; a leitura, a devolução, a sobra, a conclusão da OP e o descarte escrevem linha no livro com o autor; a perda declarada tem tabela própria.

## 4. Contrato da API

| Rota | Cozinheiro (e aparelho) |
|------|-------------------------|
| `GET /inventory/items`, `GET /inventory/items/{id}` | `ItemCookOut`: id, nome, unidade, tipo, categoria, ativo, revenda e FC |
| `GET /inventory/items/summary`, `GET /inventory/items/{id}/history`, `GET /inventory/lots/{id}/movements` | `403 FORBIDDEN_ROLE` |
| `GET /inventory/lots`, `GET /inventory/lots/{id}`, `GET /inventory/lots/by-code`, `POST /inventory/lots/{id}/discard` | `LotCookListOut` e `LotCookOut`: código, validade, situação, modo, "7 de 10 porções de 0,5 kg" (`labels_in_stock`, `portion_count`, `portion_quantity`); lote inteiro sem nenhuma quantidade |
| `GET /inventory/my-movements?page&page_size` (nova, todos os papéis) | As ações da própria pessoa nos últimos 7 dias, mais nova primeiro |

Admin e estoquista: sem mudança.

## 5. Schemas

```python
class ItemCookOut: id, name, unit, kind, category: CategoryRefOut, is_active
class LotCookListOut: id, code, item, produced_at, expires_at, status, conservation_mode, portioning,
    label_count, labels_in_stock, portion_count | None, portion_quantity | None, limited_by_shorter_expiry, created_by_name
class LotPortionCookOut: id, number, kind, label, quantity | None (None no lote inteiro), status
class LotCookOut(LotCookListOut): reference_id, origin_unlotted, origin_corrected, limited_by, portions
class KitchenMovementOut:
    id, kind ("label_use" | "label_return" | "label_leftover" | "production" | "declared_loss" | "discard"),
    occurred_at, actor_name, item (id, name, unit), quantity (exibição, positiva), lot_code | None,
    label | None ("Porção 3 de 10"), reference_code | None, use_id | None (abre a leitura para devolver),
    loss_id | None, cause | None, can_edit | None (perda: 106)
```

## 6. Especificação técnica

- **Papel:** `ctx.role == "cook"`, como a CORE-02 (o aparelho lê como cozinheiro).
- **Movimentações:** linhas do livro `label_use`, `production_use` com leitura, `label_return` (devolução ou sobra, pela tabela de devoluções), `production_output` e a Perda "Validade vencida" de um lote; e as perdas declaradas não canceladas. Filtro por autor (`created_by`) ou por nome; janela `since`. Duas consultas paginadas por data, juntas na memória: no máximo `offset + page_size` de cada.
- **Contrato** para o aparelho: `list_kitchen_movements(session, ctx, *, since, actor_id=None, actor_name=None, params)`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O histórico do lote e do insumo ficam fechados para o cozinheiro | Trazem saldo depois de cada linha |
| D2 | Os insumos do lote seguem abertos | São o que a OP usou, não o estoque |
| D3 | A quantidade de uma movimentação é a da própria ação | 126 |
| D4 | O provisório de 7 dias fica em constante | P23 |

## 8. Ajustes em outras specs

- Inventory 03, 17, 19 e 22 e Operational 03 (concluídas): notas.

## 9. Critérios de aceite

- [x] Nenhuma resposta ao cozinheiro traz saldo, estoque, nível, R$ ou quantidade de lote inteiro.
- [x] Suíte completa e `check_harness.py` verdes.

## 10. Casos de teste

| # | Caso | Esperado |
|---|------|----------|
| 01 | Cozinheiro: lista e detalhe do insumo; resumo e histórico | Campos de §5, sem chave proibida; `403` |
| 02 | Cozinheiro: lote porcionado com 3 lidas; lote inteiro | "7 de 10 de 0,5"; sem quantidade |
| 03 | Cozinheiro: histórico do lote; insumos do lote | `403`; 200 |
| 04 | Admin e estoquista | Iguais a antes |
| 05 | Aparelho: insumos, lotes e descarte | Schemas do cozinheiro |
| 06 | Minhas movimentações: leitura, devolução por outro, sobra, leitura em OP, conclusão, perda declarada, descarte, de 8 dias atrás, de outra pessoa, de outra empresa | Só as dele, nos 7 dias, com o tipo e a quantidade da ação |
| 07 | Página e ordem; consultas fixas | Mais nova primeiro |
| 08 | Contrato: por nome e janela | Como §6 |
