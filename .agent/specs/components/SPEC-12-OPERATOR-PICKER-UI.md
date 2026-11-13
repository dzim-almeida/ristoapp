# UI 12 — Seleção de pessoa: faixa de recentes e grade

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Frontend (`shared/components`, Storybook) |
| Dependências | UI-01 |
| Bloqueia     | Production 19 |
| Referência   | [acordo do `operational`](../../docs/operational/ACORDO.md) decisões 22, 24, 44, 45; Figma "Seleção de Usuário" ([LINKS](../../docs/operational/figma/LINKS.md)); previews `svg/03`, `svg/04`, `svg/13`, `svg/25`, `svg/27`; série do `operational` ([roteiro](../operational/ROTEIRO-IMPLEMENTACAO.md)) |

## 1. Objetivo

Criar os componentes base da escolha de cozinheiro no aparelho:
- `OperatorStrip`: até três nomes recentes e o botão "Outros";
- `OperatorGrid`: lista completa com busca;
- estado vazio.

## 2. Escopo

**Dentro do escopo**
- `OperatorStrip`: props `options` (`{ id, name, disabled?, hint? }[]`, até 3), `modelValue`, `selectedLabel` (ex.: "selecionado"); emite `update:modelValue` e `more`. Opção desativada mostra o `hint` (ex.: "bloqueado, 4:32").
- `OperatorGrid`: props `options`, `modelValue`; busca local que mantém a ordem recebida; contagem "Mostrando N de M"; emite `update:modelValue` e `back`.
- Estado vazio com título e texto por slot.
- Histórias no Storybook.

**Fora do escopo**
- Busca da lista na API, ordem LIFO e erros de PIN: Production 19.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/components/OperatorStrip/OperatorStrip.vue` (+ `.stories.ts`, `.test.ts`) | criar | Faixa |
| `frontend/src/shared/components/OperatorGrid/OperatorGrid.vue` (+ `.stories.ts`, `.test.ts`) | criar | Grade |
| `frontend/src/shared/components/index.ts` | alterar | Exportar |

## 6. Especificação técnica

- Nomes são botões com `aria-pressed`. A grade usa `role="listbox"` com opções navegáveis por teclado.
- A ordem é a da prop. O componente nunca reordena.
- Layout: em celular, a faixa quebra em duas linhas e "Outros" vai para a largura total.

## 9. Critérios de aceite

- [ ] A faixa marca o escolhido com o rótulo recebido e respeita opções desativadas.
- [ ] A grade filtra pela busca sem mudar a ordem e mostra a contagem.
- [ ] Estado vazio renderiza o conteúdo do slot.
- [ ] Histórias para faixa, grade, opção bloqueada e vazio.
- [ ] Verificação visual nos quatro tamanhos de referência.

## 10. Casos de teste

1. Clique em um nome emite o id.
2. Opção desativada não emite.
3. "Outros" emite `more`.
4. A busca "ju" mantém a ordem recebida.
5. Lista vazia mostra o slot.
