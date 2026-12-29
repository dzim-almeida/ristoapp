# Figma: recortar uma cópia de frame com `resize` move os filhos pelas constraints

- **Data:** 2026-12-18
- **Módulo:** _shared
- **Spec relacionada:** —
- **Tipo:** armadilha

## Contexto
Na sessão de design de Fornecedores, a sidebar foi copiada (`clone`) de um frame antigo e o bloco do logo foi encurtado com `resize` para caber no layout novo.

## Aprendizado
`resize` num frame sem auto-layout aplica as constraints dos filhos: o ícone do logo (constraint de escala/centro) desceu e o logotipo ficou quebrado. Voltar ao tamanho original não garante a posição de antes.

## Como aplicar
Antes de recortar uma cópia, ponha `constraints = { horizontal: 'MIN', vertical: 'MIN' }` em todos os descendentes (`findAll`) e use `clipsContent = true`; ou use `resizeWithoutConstraints`. Confira com `node.screenshot()` logo depois.
