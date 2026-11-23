# UI 16 — Linha expansível no `BaseTable`

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-22) |
| Camada       | Frontend (`shared/components`) |
| Dependências | UI-04 (`BaseTable`), Sales 12 (`groupOf`) |
| Bloqueia     | Sales 19 |
| Referência   | [Mockup v2 do pareamento](https://claude.ai/artifact/U8kdhTeoLaUTTi4xAJP4sE), aprovado em 2026-11-22 ("pode seguir com as recomendações e implementar"): "Escolher" abre a busca numa faixa logo abaixo da linha |

> **Revisão 1 (2026-11-22) — conclusão:** casos 01 e 02 em `BaseTable.test.ts` (o 01 falhou antes do código; o 02 passa sem a prop por definição) e story `ComLinhaExpandida`. Testes de `shared/components` (356) e `vue-tsc` verdes. Revisão `code-review`: sem achados.

---

## 1. Objetivo

Permitir que uma tela abra, logo abaixo de uma linha, uma faixa na largura toda da tabela (ex.: a busca de ficha ou insumo do pareamento), sem criar uma tabela própria.

## 2. Escopo

**Dentro do escopo:** a prop `rowExpanded` e o espaço `expanded` do `BaseTable`, com teste e story.

**Fora do escopo:** animação de abrir e fechar; teclado (a tela que abre a faixa cuida do foco).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/components/BaseTable/BaseTable.vue` | alterar | Prop `rowExpanded`, espaço `expanded` |
| `frontend/src/shared/components/BaseTable/BaseTable.test.ts` | alterar | Casos da §10 |
| `frontend/src/shared/components/BaseTable/BaseTable.stories.ts` | alterar | Story `ComLinhaExpandida` |

## 4. Contrato consumido

Nenhum (componente de apresentação).

## 6. Especificação técnica

```ts
/** A row with a full-width band under it: the `expanded` slot (UI 16, the pairing picker). */
rowExpanded?: (row: Row) => boolean
```

```vue
<tr v-if="rowExpanded?.(row) && $slots.expanded" data-part="expanded" class="border-t border-divider bg-surface-muted">
  <td :colspan="columns.length" class="px-6 py-4"><slot name="expanded" :row="row" /></td>
</tr>
```

Logo depois do `<tr>` da linha, dentro do mesmo `<template v-for>`. Sem `rowExpanded`, nada muda.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Uma função `rowExpanded` em vez de uma lista de chaves | Mesmo padrão de `rowMuted` e `groupOf`; a tela decide pelo próprio estado |
| D2 | A faixa é `<td colspan>`, não `<th>` | É conteúdo da linha (um campo), não título de grupo |

## 8. Ajustes em outras specs

Nenhum. Testes existentes não mudam.

## 9. Critérios de aceite

- [x] Com `rowExpanded` verdadeiro para uma linha e o espaço `expanded`, uma linha na largura toda aparece logo abaixo dela.
- [x] Sem `rowExpanded`, ou sem o espaço, a tabela fica igual.
- [x] Teste, story, `vue-tsc` e lint verdes.

## 10. Casos de teste

**`BaseTable.test.ts`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `rowExpanded` verdadeiro só para a primeira linha, com o espaço `expanded` | `tbody` com linha, faixa (`data-part="expanded"`, `colspan` 3, o conteúdo do espaço com a linha), linha |
| 02 | Sem `rowExpanded` | Nenhuma faixa |
