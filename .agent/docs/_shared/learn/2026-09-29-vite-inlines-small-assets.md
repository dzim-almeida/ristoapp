# Asset com menos de 4 KB vira `data:` no Vite: testes não podem procurar o nome do arquivo

- **Data:** 2026-09-29
- **Módulo:** _shared
- **Spec relacionada:** UI-01 revisão 6 (caso 28)
- **Tipo:** armadilha

## Contexto
O teste do `BrandLogo variant="mark"` conferia `src` contendo `logo-mark.svg`. Passou a falhar depois que o SVG caiu de 10 KB para 2,5 KB (metadados removidos).

## Aprendizado
O `build.assetsInlineLimit` padrão do Vite é 4 KB, e vale também no Vitest: um `import x from './a.svg'` menor que isso devolve `data:image/svg+xml,...`, sem o nome do arquivo. Arquivos maiores devolvem o caminho (`/src/.../a.svg`).

## Como aplicar
Nos testes, compare o `src` com a URL importada do próprio asset (`import url from '@/shared/assets/...'` e `toBe(url)`), nunca com `toContain('<nome>.svg')`.
