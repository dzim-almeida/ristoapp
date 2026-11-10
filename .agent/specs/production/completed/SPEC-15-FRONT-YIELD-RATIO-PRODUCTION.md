# Production 15 — Rendimento em "Foi X% do previsto" (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-10) — revisão 1 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Production 06 e Production 10 (concluídas) |
| Bloqueia     | — |
| Referência   | [acordo da revisão](../../../docs/production/revisao/ACORDO.md) decisão R20 e pendência P6 · [PDF](../../../docs/production/revisao/ESTOQUE_onlinenotepad.io.pdf) seção "Detalhes da produção · 1" |

> **Confirmado (P6, img 15):** a tela atual mostra "Rendido 12 un · Previsto: 12 un · 0,00% do previsto". A frase deve mostrar a **proporção** (rendido ÷ previsto): "Foi 100% do previsto".

> **Revisão 1 (2026-11-10) — implementação:** a proporção sai da variação que a API já manda (100 + `yield_variance_percent`), sem dividir no navegador: `formatYieldShare` em `utils.ts`, com até 2 casas e sem zeros à direita ("Foi 100% do previsto", "Foi 92,5% do previsto"). Mudou só o cartão "Rendido" do detalhe da OP (`OrderYieldCard.vue`); a lista de ordens não tem essa frase (tem só a dica "Rendeu X% abaixo do previsto" no rendimento baixo, mantida). O "Desvio" do diálogo de concluir também ficou como estava.

## 1. Objetivo

Trocar a frase do rendimento de "variação do previsto" para "proporção do previsto". Quando a produção rende exatamente o previsto, a tela diz "Foi 100% do previsto", e não "0,00% do previsto", que o usuário lê como erro (R20).

## 2. Escopo

**Dentro do escopo**
- Frase do cartão de rendimento (`OrderYieldCard.vue`) e da coluna "Rendido" da tabela de produções (`OrdersTable.vue`): "Foi X% do previsto", com X = rendido ÷ previsto × 100.
- Formatação de X: sem casas quando for inteiro; com 1 casa quando não for (ex.: 92,5).

**Fora do escopo**
- Campo `yield_variance_percent` do backend: continua igual.
- Tooltip "Rendeu X% abaixo do previsto" (aparece só com rendimento baixo): continua com a variação, porque fala do desvio e não da proporção.
- Cálculo de custo e de validade: nada muda.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/production/utils.ts` | alterar | Nova função `formatYieldRatio(actual, planned)` (ver §6.1) |
| `frontend/src/features/production/components/OrderYieldCard.vue` | alterar | Frase "Foi X% do previsto" (linha ~30) |
| `frontend/src/features/production/components/OrdersTable.vue` | alterar | Coluna "Rendido" mostra a mesma proporção (linha ~96 mantém o tooltip de variação) |
| `frontend/src/features/production/utils.spec.ts` e componentes `*.test.ts` | alterar/criar | Casos de §10 |

## 4. Contrato consumido

Sem mudança. A proporção sai de `actual_quantity` e `planned_quantity` (strings decimais) que já vêm de `GET /production/orders/{id}` e da lista.

## 5. Schemas

Sem alteração.

## 6. Especificação técnica

### 6.1. `formatYieldRatio` (R20)

```ts
// English identifiers; the text shown is pt-BR (AGENT.md §7)
export function formatYieldRatio(actual: string, planned: string): string | null {
  // planned is never zero (order rule); null protects the screen if it ever is
  const ratio = divide(actual, planned, 3) // exact decimal, from composition.ts
  if (ratio === null) return null
  const percent = multiply(ratio, '100') // exact decimal
  const text = formatDecimal(percent, { minPlaces: 0, maxPlaces: 1 })
  return `Foi ${text}% do previsto`
}
```

- `divide` e `multiply` usam a aritmética decimal do projeto, não `Number`.
- Arredondamento: metade para cima, 1 casa no máximo. "100" aparece como "100"; "92.5" como "92,5".
- Se `formatYieldRatio` retornar `null`, a frase não aparece (cartão sem frase, sem erro).

### 6.2. Cartão de rendimento (R20)

`OrderYieldCard.vue`: a frase usa `formatYieldRatio(order.actual_quantity, order.planned_quantity)`. O estado de concluída continua; o estado de aberta continua mostrando "Rendimento esperado".

### 6.3. Coluna "Rendido" (R20)

A célula mostra a proporção, com o tooltip de variação de hoje apenas quando `low_yield` for verdadeiro (texto do tooltip sem mudança).

## 7. Decisões desta spec

1. A frase mostra proporção (R20, P6). Motivo: é o que o PDF pede e o que o usuário lê.
2. Tooltip de rendimento baixo continua com variação. Motivo: "abaixo do previsto" fala de desvio.
3. Arredondamento de 1 casa, sem zeros à direita (§6.1). Motivo: "100%" é o caso mais comum e não deve virar "100,0%".

## 8. Ajustes em outras specs

- Nenhum.

## 9. Critérios de aceite

- [ ] Rendido igual ao previsto: "Foi 100% do previsto".
- [ ] Rendido 92,5 de previsto 100: "Foi 92,5% do previsto".
- [ ] Rendido 105 de previsto 100: "Foi 105% do previsto".
- [ ] Tooltip de rendimento baixo continua com a variação.
- [ ] Testes de §10 passam; `vue-tsc` e lint limpos ao fim da rodada.
- [ ] Verificação no navegador (skill `verify`): uma OP concluída com rendimento igual e uma com rendimento baixo.

## 10. Casos de teste

`utils.spec.ts`
1. `formatYieldRatio("100", "100")` → "Foi 100% do previsto".
2. `formatYieldRatio("92.5", "100")` → "Foi 92,5% do previsto".
3. `formatYieldRatio("105", "100")` → "Foi 105% do previsto".
4. `formatYieldRatio("1", "3")` → "Foi 33,3% do previsto" (arredondamento).
5. `formatYieldRatio("1", "0")` → `null`.

`OrderYieldCard.test.ts`
6. Concluída com rendido igual ao previsto: frase de 100%.
7. Aberta: "Rendimento esperado", sem frase de proporção.

`OrdersTable.test.ts`
8. Rendimento baixo: tooltip com a variação; a célula mostra a proporção.

**Testes existentes a revisar:** asserts de `formatVariance` em `OrderYieldCard.test.ts` e `OrdersTable.test.ts` ("0,00% do previsto" etc.).
