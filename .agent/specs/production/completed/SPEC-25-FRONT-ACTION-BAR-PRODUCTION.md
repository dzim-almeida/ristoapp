# Production 25 — Barra de ações em Nova produção e Detalhe da ordem

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (`production`) |
| Dependências | UI-18 |
| Bloqueia     | — |
| Referência   | Pedido do usuário (2026-12-19) |

---

## 1. Objetivo

Nova produção e Detalhe da ordem trocam o `<footer>` pela `BaseActionBar`.

## 2. Escopo

**Dentro do escopo**
- `NewProductionView`: Cancelar e "Limpar seleção" à esquerda, a contagem no meio, "Confirmar Pedido de Produção" à direita.
- `OrderDetailView`: "Cancelar produção" (contorno vermelho, como no Figma 480:868) à esquerda e "Concluir produção" à direita, só com a ordem pendente e permissão de escrita.

**Fora do escopo**


## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/production/views/NewProductionView.vue` | alterar | `BaseActionBar` |
| `frontend/src/features/production/views/OrderDetailView.vue` | alterar | `BaseActionBar` |

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A contagem vai no espaço `status` | Texto curto de estado, com `aria-live` |

## 9. Critérios de aceite

- [x] Casos de teste abaixo passando
- [x] `vue-tsc`, lint e a suíte completa do frontend rodados uma vez, no fim
- [ ] Verificação no navegador a 375 px e a 1280 px (skill `verify`): **não feita nesta sessão**

## 10. Casos de teste

01. Os testes de `production` seguem passando.
