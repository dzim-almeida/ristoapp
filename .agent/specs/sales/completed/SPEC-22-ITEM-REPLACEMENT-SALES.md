# Sales 22 — Revenda ligada ao caixa na troca de unidade do insumo (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-23) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Inventory 62](../../inventory/completed/SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) |
| Bloqueia     | [Inventory 63](../../inventory/completed/SPEC-63-UNIT-CHANGE-ROUTES-INVENTORY.md) |
| Referência   | [Acordo da unidade e do custo](../../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md) decisões 34 e 38 |

> **Revisão 1 (2026-12-23) — implementação:** a ligação tentada **durante** a troca (caso 6) é recusada com `422 LINK_TARGET_INVALID`, e não `ITEM_REPLACED`: quando a trava solta, o insumo antigo já está inativo e deixa de ser um alvo válido.

---

## 1. Objetivo

Um insumo de revenda ligado a um produto do caixa é vendido em unidades. Trocar a unidade dele quebraria a ligação, então a troca é recusada e diz o que fazer.

## 2. Escopo

**Dentro do escopo:** a recusa; trava de vínculos ao gravar ligação e ao confirmar lançamento de vendas.
**Fora do escopo:** desfazer a ligação sozinho; lançamentos antigos (ficam com o insumo antigo).

## 3. Arquivos afetados

Em `backend/src/modules/sales/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `services/item_replacement.py` | criar | O `ReplacementHandler` do módulo |
| `services/links.py`, `options.py`, `confirming.py` | alterar | `hold_item_references` como primeira instrução das escritas com insumo |
| `public.py` | alterar | Exporta o handler |
| `README.md`; `backend/src/main.py` | alterar | Índice; registro |
| `backend/tests/modules/sales/test_item_replacement_sales.py` | criar | §10 |

## 4. Contrato da API

Bloqueio na prévia da troca, `ITEM_LINKED_TO_REGISTER`: "Este insumo é vendido no caixa como {produto}. Desfaça essa ligação em Vendas antes de trocar a unidade." Com mais de um produto, os nomes vêm separados por vírgula, até 3, e "e mais N".

## 5. Schemas

Nenhum.

## 6. Especificação técnica

- **`plan`:** procura em `sale_product_links` as ligações `resale_item` do insumo. Achou → bloqueio. `fingerprint` com os ids.
- **`apply`:** nada a gravar. Se achar ligação, lança `InventoryContractError`: só aconteceria sem a trava.
- **Trava** em `save_link`, `delete_link`, `accept_suggestions`, `undo_links`, `mark_item_as_resale` e `confirm_posting`. `ignore_products` não aponta para insumo.
- Insumo marcado como revenda, sem ligação: a troca segue, e o novo só mantém a marca se for em `un` (Inventory 62 §6.4).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Recusar, não desfazer a ligação | Desfazer sem avisar faria a próxima importação de vendas parar no produto sem ligação |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] Insumo ligado ao caixa não troca de unidade; sem a ligação, troca.
- [x] Lançamentos antigos mostram o mesmo nome guardado e a mesma quantidade de antes.
- [x] `TEST_DB=local uv run pytest tests/modules/sales` verde.

## 10. Casos de teste

| # | Caso | Esperado |
|---|------|----------|
| 1 | Insumo ligado a um produto; a cinco produtos | Bloqueio com o nome; com 3 nomes "e mais 2" |
| 2 | Revenda sem ligação, `un` → kg | Permite; novo sem a marca |
| 3 | Lançamento de vendas antigo do insumo | Igual depois da troca |
| 4 | Ligação de outra empresa | Não bloqueia |
| 5 | Cada escrita da §6 | Trava compartilhada antes de tudo |
| 6 | Criar a ligação durante a troca (commits reais) | Ou a ligação sai primeiro e a troca é recusada, ou a ligação é recusada: nunca aponta para o antigo |
