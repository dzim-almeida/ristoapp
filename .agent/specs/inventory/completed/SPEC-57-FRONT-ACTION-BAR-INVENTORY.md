# Inventory 57 — Barra de ações em Novo insumo e Detalhe do insumo

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (`inventory`) |
| Dependências | UI-18 |
| Bloqueia     | — |
| Referência   | Pedido do usuário (2026-12-19): footer flutuante de compras em todas as telas com botões no fim; Estoque sem Importar e Trocar unidade |

---

## 1. Objetivo

Novo insumo e Detalhe do insumo trocam o `<footer>` dentro do cartão pela `BaseActionBar`, fora do cartão e dentro do formulário.

## 2. Escopo

**Dentro do escopo**
- `AddItemView`: Cancelar à esquerda, Salvar Insumo à direita.
- `ItemDetailView`: Descartar alterações e Salvar alterações à direita, só com permissão de editar.

**Fora do escopo**
- `ImportItemsView` e `BaseUnitChangeView`: ficam com o `<footer>` de hoje, por decisão do usuário.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/inventory/views/AddItemView.vue` | alterar | `BaseActionBar` depois do `BaseCard` |
| `frontend/src/features/inventory/views/ItemDetailView.vue` | alterar | Idem, com `v-if="canEdit"` |

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Botões em `size="sm"` | O padrão das barras de Compras |
| D2 | A barra sai do cartão | O `sticky` precisa do bloco que cresce com o formulário; dentro do cartão ela ficaria presa a ele |

## 9. Critérios de aceite

- [x] Casos de teste abaixo passando
- [x] `vue-tsc`, lint e a suíte completa do frontend rodados uma vez, no fim
- [ ] Verificação no navegador a 375 px e a 1280 px (skill `verify`): **não feita nesta sessão**

## 10. Casos de teste

01. Os testes de `AddItemView` e `ItemDetailView` seguem passando (63).
