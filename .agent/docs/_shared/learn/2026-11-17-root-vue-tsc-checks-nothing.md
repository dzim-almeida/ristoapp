# `npx vue-tsc --noEmit` na raiz do frontend não checa nada

- **Data:** 2026-11-17
- **Módulo:** _shared
- **Spec relacionada:** Production 19 (erro achado no build do PR #28)
- **Tipo:** ferramentas · frontend

## Contexto
A série do `operational` passou por `npx vue-tsc --noEmit` "limpo" em todas as specs, e o `npm run build` (que roda `vue-tsc -b`) falhou no PR com dois `TS2345` em `CompleteOrderDialog` e `CancelOrderDialog`.

## Aprendizado
O `frontend/tsconfig.json` tem `"files": []` e só referencia `tsconfig.app.json` e `tsconfig.node.json`. Sem `-p` nem `-b`, o `vue-tsc --noEmit` usa esse arquivo e não verifica nenhum arquivo do app: sai com código 0 sempre.

## Como aplicar
- Checagem de tipos: `npx vue-tsc --noEmit -p tsconfig.app.json` (como diz a skill `tdd` §5.2) ou `npm run build` antes de abrir PR.
- Componente com `generic="T"` cujo `T` só aparece em slot ou emit: o template não infere o `T`, que vira `unknown`. Tipar o payload como `unknown` e converter no chamador.
