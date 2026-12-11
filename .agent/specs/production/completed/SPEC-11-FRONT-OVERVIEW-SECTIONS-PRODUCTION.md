# Production 11 — Visão Geral: botões de seção, cabeçalho e tag "Falta separar" (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-10) — revisão 1 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Production 04 e Production 10 (concluídas), UI 10 (cabeçalho) |
| Bloqueia     | — |
| Referência   | [acordo da revisão](../../../docs/production/ACORDO-REVISAO.md) decisões R10 e R11 · [PDF](../../../docs/production/anexos/ESTOQUE_onlinenotepad.io.pdf) seção "Produções · visão geral" |

> **Imagens recebidas (acordo §0):** img 5 mostra os botões atuais da Visão Geral (container cinza com aba branca); img 6 mostra o "modelo de estoque" (filtro "Todos · Insumo bruto · Insumo semi-preparado", com borda e item ativo em vermelho claro). img 7 mostra a tag "Falta separar" quebrando a linha. A comparação lado a lado no navegador continua sendo o primeiro passo.

> **Revisão 1 (2026-11-10) — implementação:** (1) **Botões de seção (imagens 5 e 6):** as seções são links de rota, então o `ProductionTabs.vue` não usa o `BaseSegmentedControl` (um grupo de rádio); repete as classes dele no tom `brand`: moldura com borda e a seção atual em vermelho claro com borda. Vale para as três páginas de Produções. (2) **Cabeçalho:** o que faltava na Visão Geral era a linha "Módulo de produção" com ícone, que Lotes e Validade e Separação já tinham; não mudou nenhum componente base (UI 10 revisão 1). (3) **"Falta separar" (imagem 7):** o selo entrou na mesma linha do selo "Pendente"; só quebra se a coluna não couber. O `OrderItemsTable.vue` não mudou. Testes no `ProductionView.test.ts`.

> **Revisão 2 (2026-12-04) — Production 21:** sai a aba "Separação" e o botão "Separar insumo" do cabeçalho; ficam "Visão Geral" e "Lotes e Validade".

## 1. Objetivo

Alinhar a Visão Geral de Produção ao padrão dos módulos já revisados: botões de seção com o mesmo estilo do Estoque, cabeçalho no padrão dos demais módulos e a tag "Falta separar" na mesma linha do insumo (R10, R11).

## 2. Escopo

**Dentro do escopo**
- Botões de seção (abas) da Visão Geral com o componente e o estilo usados em Estoque.
- Cabeçalho da Visão Geral no padrão de cabeçalho dos módulos (UI 10, §6.3).
- Tag "Falta separar" dentro da linha da tabela, ao lado do nome do insumo ou da ordem, sem quebrar a linha.

**Fora do escopo**
- Mudança nos cards de resumo e nos filtros: não estão no PDF.
- Mudança de rota ou de navegação do menu.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/production/components/ProductionTabs.vue` | alterar | Troca o estilo dos botões de seção pelo mesmo componente de Estoque (ver §6.1) |
| `frontend/src/features/production/views/ProductionView.vue` | alterar | Cabeçalho no padrão de UI 10 |
| `frontend/src/features/production/components/OrdersTable.vue` | alterar | Tag "Falta separar" na mesma linha (linha ~111) |
| `frontend/src/features/production/components/*.test.ts`, `views/ProductionView.test.ts` | alterar | Casos de §10 |

A tag "Falta separar" aparece em `OrdersTable.vue` (linha ~111). O PDF fala em "tabela": confirmar na tela se a tag também está em `OrderItemsTable.vue` (linha ~152); se estiver, a mesma regra vale.

## 4. Contrato consumido

Sem mudança. A tela usa `GET /production/orders` e `GET /production/orders/summary` (Production 03).

## 5. Schemas

Sem alteração.

## 6. Especificação técnica

### 6.1. Botões de seção (R10)

1. Localizar o componente de abas de Estoque (`features/inventory`: `InventoryKindSelector.vue` ou o de seções do item; confirmar com grep por `BaseSegmentedControl` e por "Visão geral").
2. Se Estoque usa `BaseSegmentedControl`, a Visão Geral de Produção usa o mesmo componente com as mesmas props de tamanho e variante. `ProductionTabs.vue` passa a encapsular esse uso e mantém as mesmas rotas.
3. Se Estoque usa outro componente, esse é o escolhido. A escolha entra no CHANGELOG.

### 6.2. Cabeçalho (R10)

A Visão Geral segue o padrão de `BaseSectionHeader` com título, descrição de uma frase e ícone, igual ao cabeçalho de Estoque. A descrição atual da Visão Geral é mantida como texto da descrição. Se a diferença for de estrutura, o ajuste está em UI 10 (§6.3).

### 6.3. Tag "Falta separar" (R11)

Na linha da OP (img 7), a tag é um `BaseBadge` com `shape="pill"` e `size="sm"`, **ao lado do badge de status "Pendente"**, na mesma linha, com `white-space: nowrap`. Hoje ela fica embaixo, junto de "aberta agora", e isso deve sair. Se não couber, a tag encolhe; não vai para a linha de baixo. O texto "Falta separar" não muda.

## 7. Decisões desta spec

1. Mesmo componente de botão de seção do Estoque (R10). Motivo: o PDF pede igualdade.
2. Tag no `BaseBadge` com `nowrap` (R11). Motivo: o PDF pede "in-line".
3. Cabeçalho segue UI 10 (R10). Motivo: consistência entre módulos.

## 8. Ajustes em outras specs

- UI 10 entrega o cabeçalho (se a diferença for estrutural).

## 9. Critérios de aceite

- [ ] Os botões de seção da Visão Geral têm o mesmo componente e estilo dos de Estoque.
- [ ] O cabeçalho da Visão Geral segue o padrão dos demais módulos.
- [ ] A tag "Falta separar" fica na mesma linha do nome, sem quebra, em tela larga; em tela estreita, a linha só quebra se não houver espaço.
- [ ] Testes de §10 passam; `vue-tsc` e lint limpos ao fim da rodada.
- [ ] Verificação no navegador (skill `verify`): Visão Geral com uma ordem "Falta separar" e outra "Separado".

## 10. Casos de teste

`ProductionTabs.test.ts`
1. Os botões usam o componente de Estoque (asserção pelo nome do componente ou pela classe).

`OrdersTable.test.ts`
2. Linha com "Falta separar": a tag está dentro da mesma célula do nome, com `nowrap`.
3. Linha "Separado": sem tag.

`ProductionView.test.ts`
4. O cabeçalho renderiza título, descrição e ícone no padrão.

**Testes existentes a revisar:** `OrdersTable.test.ts` (asserts de estrutura da linha).
