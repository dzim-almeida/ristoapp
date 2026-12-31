# Stock-Count 65 — A conferência salva sozinha (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Stock-Count 64](./SPEC-64-REVIEW-DRAFT-STOCK-COUNT.md) |
| Bloqueia     | Stock-Count 66 |
| Referência   | [Stock-Count 32](./SPEC-32-FRONT-CLOSING-CYCLES-STOCK-COUNT.md) |

## 1. Objetivo

As decisões da Conferência (sobras, etiquetas, potes, marcas de recontagem) são salvas sozinhas e voltam ao abrir.

## 6. Especificação técnica

- `useReviewState`: `snapshot()` devolve o corpo do rascunho, `restore(draft)` substitui as decisões.
- `useReviewDraft`: lê o rascunho ao entrar em conferência; 800 ms depois da última mudança faz PUT com a versão lida; uma gravação por vez.
- Depois de restaurar, `prune` e `pruneRecounts` rodam de novo: o que não é mais pendência sai.
- Indicador do cabeçalho (`SaveIndicator`): "Salvando…", "Salvo às HH:mm", "Não salvo" (falha), com "Tentar novamente".
- Conflito (`REVIEW_DRAFT_VERSION_CONFLICT`): carrega o rascunho do servidor por cima e avisa "As decisões desta conferência foram alteradas em outra tela. A versão mais recente foi carregada."
- Falha ao salvar ou ao ler não bloqueia "Validar e baixar".
- Recontagem: salva o que está pendente antes de pedir. Exclusão: o servidor não muda a versão. Sair da tela grava o que ficou na espera.
- A senha do diálogo de validação não faz parte do estado.

## 9. Critérios de aceite

- [x] Recarregar a tela traz as decisões de volta (em teste; não verificado no navegador).
- [x] Mudança salva depois da espera; o indicador acompanha.
- [x] Conflito recarrega e avisa; falha não trava a validação.
- [x] Nada de senha no corpo.

## 10. Casos de teste

`useReviewState.test.ts`, `useReviewDraft.test.ts`, `ReviewView.draft.test.ts`, `service/index.test.ts`.
