# UI 12 — Seleção de pessoa: faixa de recentes e grade

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-13) |
| Camada       | Frontend (`shared/components`, Storybook) |
| Dependências | UI-01 |
| Bloqueia     | Production 19 |
| Referência   | [acordo do `operational`](../../../docs/operational/ACORDO.md) decisões 22, 24, 44, 45; Figma "Seleção de Usuário" ([LINKS](../../../docs/operational/figma/LINKS.md)); previews `svg/03`, `svg/04`, `svg/13`, `svg/25`, `svg/27`; série do `operational` ([roteiro](../../operational/ROTEIRO-IMPLEMENTACAO.md)) |

**Revisões:**

- **Rev. 1 (2026-11-13, implementação):**
  - Fonte visual: plano B (Figma MCP sem autorização): `docs/operational/figma/Seleção de Usuário (Light).svg`. Cartões brancos com borda `border` e raio 12 px; o escolhido tem borda `primary` sobre `highlight` e avatar vermelho. Avatar com iniciais (`BaseAvatar`).
  - **Faixa:** em `sm` ou mais, três colunas iguais e "Outros" na largura do conteúdo (nomes não cortados); no celular, duas colunas e "Outros" na largura total. O nome quebra em até duas linhas (`line-clamp-2`).
  - **Grade:** "Voltar" e a busca na mesma linha; busca sem acento e sem diferença de maiúsculas (`searchable`, em `OperatorStrip/types.ts`); `role="listbox"` com setas, Home, End, Enter e Espaço; uma coluna no celular, duas no tablet e três no desktop.
  - **Vazio:** os dois componentes têm o slot `empty`. Tipo `OperatorOption` exportado no barril. Fora da lista: `OperatorStrip/types.ts`, `shared/components/index.test.ts`.
  - Verificação visual no Storybook em 390 × 844, 768 × 1024 e 1440 × 900, sem rolagem horizontal.
- **Rev. 2 (2026-11-17):** o aviso do cozinheiro bloqueado (`hint`, ex.: "bloqueado, 4:32") quebra linha em vez de ser cortado com reticências, na faixa e na grade (num diálogo estreito aparecia "bloquea…").

## 1. Objetivo

Componentes base da escolha de cozinheiro no aparelho: `OperatorStrip` (até três nomes recentes e o botão "Outros"); `OperatorGrid` (lista completa com busca); estado vazio.

## 2. Escopo

**Dentro:**
- `OperatorStrip`: props `options` (`{ id, name, disabled?, hint? }[]`, até 3), `modelValue`, `selectedLabel` (ex.: "selecionado"); emite `update:modelValue` e `more`. Opção desativada mostra o `hint` (ex.: "bloqueado, 4:32").
- `OperatorGrid`: props `options`, `modelValue`; busca local que mantém a ordem recebida; contagem "Mostrando N de M"; emite `update:modelValue` e `back`.
- Estado vazio com título e texto por slot. Histórias no Storybook.

**Fora:** busca da lista na API, ordem LIFO e erros de PIN (Production 19).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/components/OperatorStrip/OperatorStrip.vue` (+ `.stories.ts`, `.test.ts`) | criar | Faixa |
| `frontend/src/shared/components/OperatorGrid/OperatorGrid.vue` (+ `.stories.ts`, `.test.ts`) | criar | Grade |
| `frontend/src/shared/components/index.ts` | alterar | Exportar |

## 6. Especificação técnica

- Nomes são botões com `aria-pressed`; a grade usa `role="listbox"` com opções navegáveis por teclado.
- A ordem é a da prop; o componente nunca reordena.
- Em celular, a faixa quebra em duas linhas e "Outros" vai para a largura total.

## 9. Critérios de aceite

- [x] A faixa marca o escolhido com o rótulo recebido e respeita opções desativadas.
- [x] A grade filtra pela busca sem mudar a ordem e mostra a contagem.
- [x] Estado vazio renderiza o conteúdo do slot.
- [x] Histórias para faixa, grade, opção bloqueada e vazio.
- [x] Verificação visual nos quatro tamanhos de referência.

## 10. Casos de teste

1. Clique em um nome emite o id.
2. Opção desativada não emite.
3. "Outros" emite `more`.
4. A busca "ju" mantém a ordem recebida.
5. Lista vazia mostra o slot.

> **Revisão 2 (2026-11-17):** o aviso do cozinheiro bloqueado (`hint`, ex.: "bloqueado, 4:32") quebra linha em vez de ser cortado com reticências, na faixa e na grade. Na verificação, num diálogo estreito, ele aparecia como "bloquea…".
