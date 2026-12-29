# Purchasing 20 — Compras abertas e listas na troca de unidade do insumo (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-23) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Inventory 62](../../inventory/completed/SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) |
| Bloqueia     | [Inventory 63](../../inventory/completed/SPEC-63-UNIT-CHANGE-ROUTES-INVENTORY.md) |
| Referência   | [Acordo da unidade e do custo](../../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md) decisões 30, 33, 35 e 38 |

> **Revisão 1 (2026-12-23) — implementação:** (1) as compras e as listas são travadas com `FOR NO KEY UPDATE`, o mesmo modo do `get_purchase`, e não `FOR UPDATE` (§6.3). (2) Salvar uma compra que **ainda** cita o insumo antigo, de uma tela aberta antes, responde o código de sempre (`PURCHASE_CHANGED`, ou insumo inativo).

---

## 1. Objetivo

Passar para o insumo novo as linhas de compra ainda não recebidas e as listas de compra, com a quantidade convertida e o valor estimado intacto.

## 2. Escopo

**Dentro do escopo:** linha `pending` de compra em rascunho ou feita; item de lista; trava de vínculos nas escritas do módulo.
**Fora do escopo:** linhas recebidas e canceladas, recebimentos e análise de preços (ficam com o antigo). A Sugestão de Compras não muda aqui: lê o consumo (Stock-Count 44) e a última compra (Inventory 62), que já vêm somados.

## 3. Arquivos afetados

Em `backend/src/modules/purchasing/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `services/item_replacement.py` | criar | O `ReplacementHandler` do módulo |
| `services/purchases.py`, `receipts.py`, `purchase_lists.py` | alterar | `hold_item_references` como **primeira** instrução dos casos de uso da §6.3 |
| `database/repository.py` | alterar | `open_lines_of_item`, `list_items_of_item` |
| `public.py` | alterar | Exporta o handler, para o `main.py` |
| `README.md`; `backend/src/main.py` | alterar | Índice; registro |
| `backend/tests/modules/purchasing/test_item_replacement_purchasing.py` | criar | §10 |

## 4. Contrato da API

Nenhuma rota. Quem está com a compra aberta em outra tela recebe `409 PURCHASE_CHANGED` ao salvar, como em qualquer edição concorrente. O cancelamento ou a correção de recebimento do insumo antigo responde `409 ITEM_REPLACED`: `_translate` deixa o código passar.

## 5. Schemas

Nenhum.

## 6. Especificação técnica

### 6.1. Linha de compra

Para cada linha `pending` do insumo, com a compra em `draft` ou `placed`:

| Coluna | Valor novo |
|--------|-----------|
| `item_id`, `item_name`, `item_sku`, `unit`, `base_unit` | Do insumo novo |
| `quantity_base` | `conversion.quantity(quantity_base)`; se der zero, o menor passo da unidade |
| `input_unit`, `quantity` | Unidade de exibição do novo e a quantidade nela |
| `package_id`, `package_name`, `package_factor` | Nulos: o novo não tem fardos (decisão 30) |
| `reference_price` | `conversion.unit_cost(reference_price)` |
| `estimated_total`, `reference_source`, fornecedor, `position`, `status` | Iguais |

Uma linha "2 caixas" vira "10 kg" ou "50 un": a `quantity_base` já tem o fator do fardo. O `estimated_total` da linha e o da compra não são recalculados.

A compra recebe `updated_at` de agora. Uma compra não repete insumo, e o novo acabou de nascer: não há conflito com `uq_purchase_items_purchase_item`.

### 6.2. Lista de compra

Troca o `item_id` no lugar, mantém a posição e toca o `updated_at` da lista.

### 6.3. Trava de vínculos

Primeira instrução de: `create_purchase`, `update_purchase`, `confirm_purchase`, `receive_delivery`, `cancel_receipt`, `correct_receipt`, `close_purchase`, `create_purchase_list`, `update_purchase_list`. `discard_purchase`, `cancel_purchase` e `delete_purchase_list` não gravam vínculo e ficam de fora: a troca trava as linhas das compras que altera (`FOR UPDATE`, em ordem de id).

`cancel_receipt` e `correct_receipt` conferem a senha antes: a trava vem depois da senha (Argon2 não pode segurar ninguém) e antes de travar a compra.

### 6.4. `plan`

`moved["purchases"]` (compras com linha aberta) e `moved["purchase_lists"]`. `fingerprint`: ids e `updated_at` das compras e listas, em ordem.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Linha com fardo vira quantidade | O fardo é do insumo antigo e o novo começa sem (decisão 30) |
| D2 | Total estimado não muda | É o valor que a pessoa aprovou; a conta refeita poderia mudar um centavo |
| D3 | Quantidade nunca zera | O `CHECK quantity_positive` recusa, e perder a linha seria pior |

## 8. Ajustes em outras specs

Notas de revisão na [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md), [04](./SPEC-04-RECEIPTS-PURCHASING.md) e [10](./SPEC-10-PURCHASE-LISTS-PURCHASING.md): trava de vínculos.

## 9. Critérios de aceite

- [x] Compra feita antes da troca é recebida depois dela no insumo novo, e o saldo entra na unidade nova.
- [x] Nenhuma linha aberta nem lista aponta para o antigo.
- [x] Compras já recebidas aparecem iguais.
- [x] `TEST_DB=local uv run pytest tests/modules/purchasing` verde.

## 10. Casos de teste

| # | Caso | Esperado |
|---|------|----------|
| 1 | Rascunho com 5 kg | 25 un; preço R$ 50/kg → R$ 10/un; total igual |
| 2 | Compra feita com 2 caixas de 5 kg | 50 un, sem fardo; `CHECK unit_or_package` respeitado |
| 3 | Compra com uma linha recebida de outro insumo e esta pendente | Só a pendente muda |
| 4 | Linha recebida e linha cancelada do próprio insumo, em outras compras | Ficam com o antigo |
| 5 | Receber depois da troca | Entrada no novo; preço do fornecedor atualizado |
| 6 | Cancelar e corrigir recebimento anterior à troca | `409 ITEM_REPLACED` |
| 7 | Quantidade que arredonda a zero | Menor passo |
| 8 | Lista com o insumo na 2ª posição | Novo na 2ª posição |
| 9 | Salvar rascunho com o `updated_at` antigo | `409 PURCHASE_CHANGED` |
| 10 | Compra e lista de outra empresa | Não mudam |
| 11 | Cada caso de uso da §6.3 (parametrizado, com registro das consultas) | A trava compartilhada vem antes da primeira leitura de `inventory_items` e da primeira trava de linha |
