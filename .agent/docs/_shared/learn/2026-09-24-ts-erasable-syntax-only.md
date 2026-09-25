# O frontend compila com `erasableSyntaxOnly`: sem *parameter properties* nem `enum`

- **Data:** 2026-09-24
- **Módulo:** _shared
- **Spec relacionada:** SPEC-09 (auth)
- **Tipo:** armadilha

## Contexto
O `ApiError` da Spec 09 (`constructor(readonly status: number, ...)`) passou nos testes do Vitest e quebrou só no `vue-tsc` (TS1294).

## Aprendizado
O `tsconfig.app.json` liga `erasableSyntaxOnly`: é proibida sintaxe TypeScript que gera código (parameter properties, `enum`, `namespace`). O Vitest não faz checagem de tipos, então o erro só aparece no `vue-tsc`/`npm run build`.

## Como aplicar
- Declare os campos da classe explicitamente e atribua no construtor. Para enums, use união de literais ou `z.enum`.
- Rode `npx vue-tsc --noEmit -p tsconfig.app.json` junto com os testes antes de concluir uma spec do frontend.
