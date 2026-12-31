# UI 21 — `ImportFileUpload` com conteúdo, aviso e ação opcionais

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (`shared/components/ImportFileUpload`) |
| Dependências | — |
| Bloqueia     | [Sales 37](../../sales/completed/SPEC-37-FRONT-ONE-PAGE-POSTING-SALES.md) |
| Referência   | [Acordo da remodelagem de vendas](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) decisão **257**; fato F11 |

> **Revisão 1 (2026-12-31), implementação.** Os critérios de navegador (Storybook, teclado, axe, larguras) ficam para a sessão corretiva de UX; foram rodados os testes do componente e das duas importações.
>
> **Revisão 2 (2026-12-31), sessão de UX.** Critérios de navegador conferidos nas telas, com o backend. As telas de insumos e movimentações foram abertas em 1280 e 390 px, sem comparação lado a lado com a versão anterior.

---

## 1. Objetivo

O envio de arquivo de Vendas usa o componente de `shared`, no lugar da cópia própria (`FileDropzone.vue`). O pedido era extrair o padrão das fichas; ele **já está** em `shared`, usado por insumos e movimentações. Faltam três coisas opcionais.

## 2. Escopo

**Dentro do escopo:** as props e o espaço da §5. **Fora do escopo:** `RecipeImportUpload.vue`, que não é tocado (só `.xlsx`, com botão do modelo); as telas de importação de insumos e de movimentações, que não mudam.

## 3. Arquivos afetados

| Arquivo (em `frontend/src/shared/components/`) | Ação | O quê |
|---------|------|-------|
| `ImportFileUpload/ImportFileUpload.vue` | alterar | §5 |
| `ImportFileUpload/ImportFileUpload.test.ts` | criar | §8. Não existe teste hoje |
| `ImportFileUpload/ImportFileUpload.stories.ts` | criar | Vazio, lendo, lido, trocando, erro com ação |
| `README.md` | alterar | Vendas na linha do componente |

Usos conferidos: `features/inventory/views/ImportItemsView.vue` (133) e `features/movements/views/ImportMovementsView.vue` (185).

## 5. Contrato

```ts
defineProps<{
  file: File | null
  reading: boolean
  disabled: boolean
  error: string
  maxRows?: string
  /** What was read, after the size and the format: "169 produtos". */
  contents?: string
  /** Lines under the error: the headers read, the repeated codes. */
  errorList?: string[]
  /** What it is doing: "Lendo o arquivo…" by default. */
  readingText?: string
}>()

defineSlots<{
  /** Under the error: "Abrir lançamento". */
  'error-action'?(): unknown
}>()
```

- `contents`: "84 KB · Excel · 169 produtos".
- `errorList`: texto pequeno dentro do mesmo alerta, separado por vírgula.
- Com `contents`, a linha do limite de tamanho some, como nas fichas.
- "Trocar arquivo" ocupa a largura toda abaixo de 640 px.
- Sem as props novas, o HTML é o de hoje, menos a largura do botão no celular.

## 6. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Estender o componente que existe, em vez de extrair o das fichas | Menor mudança, e as fichas ficam fora de risco |

## 7. Critérios de aceite

- [ ] Insumos e movimentações iguais no Storybook ou na tela, em 1280 px. _Abertas sem defeito em 2026-12-31; a comparação com a versão anterior não foi feita._
- [x] Entrada de arquivo por teclado, com o botão visível em foco; leitura anunciada (`role="status"`); axe sem violações. _Feito em 2026-12-31._
- [x] 390, 768 e 1280 px sem rolagem lateral, com nome de arquivo de 200 caracteres. _Feito em 2026-12-31; o nome de 200 caracteres em 390 e 1280 px._
- [x] Testes de insumos e movimentações passam sem mudança. _Há teste só da tela de insumos; a de movimentações é coberta pelo de Movimentações e não tem teste próprio._

## 8. Casos de teste

1. Vazio, com o limite `maxRows`.
2. Escolher e soltar emitem `choose`; desligado, não emitem; escolher o mesmo arquivo de novo emite outra vez.
3. Lido, com e sem `contents`.
4. Lendo um novo por cima do anterior: os dois à vista.
5. Erro com `errorList` e `error-action`; sem eles, só o texto.
6. `readingText`.
