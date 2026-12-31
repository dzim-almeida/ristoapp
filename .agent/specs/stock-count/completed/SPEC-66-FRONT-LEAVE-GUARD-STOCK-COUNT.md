# Stock-Count 66 — Aviso ao sair com edição não salva (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Stock-Count 65](./SPEC-65-FRONT-REVIEW-DRAFT-STOCK-COUNT.md) |
| Bloqueia     | nenhuma |
| Referência   | [Stock-Count 55](./SPEC-55-FRONT-NEW-COUNT-NAME-CARDS-STOCK-COUNT.md) |

## 1. Objetivo

Quem sai da Conferência ou da Nova Contagem com edição não salva é avisado. A medição e o cartão do cozinheiro já avisam e não mudam.

## 6. Especificação técnica

- `shared/composables/useLeaveGuard(isDirty)`: a troca de rota abre a confirmação e fechar a aba usa o aviso do navegador. A saída para o login nunca é segurada. Os dois `useLeaveGuard` de `recipes` e `purchasing` não são migrados.
- Conferência: só enquanto há decisão não salva no rascunho (pendente ou com falha).
- Nova Contagem: nome, seleção (escopo, grupos, insumos) ou responsáveis (da contagem e dos cartões) alterados.
- Passam sem aviso: criar, validar, recontar e cancelar concluídos; o redirecionamento por mudança de situação da contagem; a saída para o login.

## 9. Critérios de aceite

- [x] Sair com edição não salva pergunta antes; "Sair" segue para o destino.
- [x] Sem edição, ou depois de uma ação concluída, não há aviso.

## 10. Casos de teste

`shared/composables/useLeaveGuard.test.ts`, `ReviewView.draft.test.ts`, `NewCountView.test.ts`.
