# Transactions 10 — Remodelação das telas de Movimentações no padrão do Figma

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-14) — revisão 1 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | UI-07, Transactions 09 |
| Bloqueia     | — |
| Referência   | Documento de remodelação do usuário (2026-10-14); Figma `Movimentações (Light)` (`317-1186`) e `Entrada de Estoque` / `Saída de Estoque` (`317-585`, `317-2`) ([`LINKS.md`](../../../docs/transactions/figma/LINKS.md)); acordo, decisões 27, 33, 34 (revisada aqui) e 41 |

> **Revisão 1 (2026-10-14) — implementação e validação contra o Figma:** (1) **Atalhos como etiquetas cinza de 24 px** (`h-6 rounded-lg bg-surface-subtle text-2xs`), não `BaseButton size="sm"`: a comparação com o Figma (`317:1112`) mostrou botões brancos de 36 px no lugar das etiquetas pequenas. 24 px é o alvo mínimo do AA. (2) **`BaseStatCard` com `gap-2`** entre o texto e o ícone (ajuste da UI-07): com `gap-4`, "ESTORNOS REALIZADOS" saía cortado; agora os rótulos têm as larguras do Figma (125, 102, 137 e 143 px). (3) O caso 01 compara números (`compareDecimal`): o atalho devolve a quantidade com as casas do campo ("7.000" em kg, "3" em embalagens). (4) A prévia é lida como uma frase: um ponto escondido (`sr-only`) separa "Entrada calculada: +15 kg" de "Novo saldo: 60,5 kg"; os testes das Transactions 06 e 09 passaram a esse texto. (5) O quadro de valor é um só para os três casos (`box` em `MovementCostSection`); no modo "Valor total" da Entrada, o valor à direita é o total digitado. (6) Validação no Storybook pelo Figma MCP: cards em x = 288, 532, 776 e 1.020, com 228 px, como o Figma; modal com o quadro do saldo (84 px; Figma 80), prévia (38; 40), valor (66; 64) e aviso (87; 84); nada passa da largura do painel; Saída com prévia e "R$" vermelhos. Axe sem violações em 5 stories da página e do modal. **Achado fora do escopo:** com o insumo escolhido, o `BaseCombobox` (UI-06) deixa `aria-activedescendant` apontando para uma sugestão que já saiu da tela (axe `aria-valid-attr-value`).

---

## 1. Objetivo

Aplicar o documento de remodelação do usuário nas duas telas de Movimentações.

**Página:**
- cards de resumo no padrão do Figma, com a Entrada em verde;
- sai o cabeçalho explicativo do histórico;
- sai o card "Como realizar um estorno?".

**Modal "Nova Movimentação":**
- cartões de tipo do Figma;
- quadros "inteligentes" (saldo, prévia e valor) e aviso amarelo;
- atalhos de quantidade;
- "Responsável" antes de "Observações".

## 2. Escopo

**Dentro do escopo**
- `MovementsSummaryCards`: tons e ícones do Figma, quatro cards numa linha a 1.280 px.
- `MovementsView`: sem o `BaseSectionHeader` do histórico e sem o `ReversalHelpCard`.
- `MovementTypeCards`: `BaseOptionCardGroup size="compact"`, Entrada `success`.
- `MovementItemSummary`, `MovementQuantityField`, `MovementCostSection`, `MovementDrawer`: organização e quadros do Figma (§9).
- Atalhos de quantidade (revisa a decisão 34, que deixava só o "Tudo").

**Fora do escopo**
- Comparação "vs. ontem" nos cards: continua adiada (decisão 27).
- Botões do rodapé do modal: ficam como estão (decisão do usuário).
- Tamanho dos campos: 44 px e 14 px (UI-07 §12).
- Painel de detalhes e diálogo de estorno: sem frame no Figma; sem mudança.
- Filtros, tabela, selos e paginação: "o restante pode ser mantido" (documento do usuário).

## 3. Inventário do Figma

| No frame | Na tela | Motivo |
|----------|---------|--------|
| Cards "Total de entradas" (ícone verde), "Saídas do dia" (cinza), "Perdas / Desperdício" (vermelho), "Estornos realizados" (cinza) | Mesmos tons: `success`, `neutral`, `brand`, `neutral`; rótulos de hoje ("Saídas", sem "do dia") | Documento do usuário; decisão 33 |
| Cabeçalho "Histórico de Auditoria" com selo de contagem | Sai | Documento do usuário, item 2 |
| Cards "Como realizar um estorno?" e "Motivos de perda" | Saem os dois | Documento do usuário, item 3; o segundo já tinha saído (decisão 33) |
| Cartões de tipo com ícone à esquerda e borda forte | `compact` da UI-07; Ajuste continua violeta | Documento do usuário: "a cor para a opção AJUSTE pode ser mantida" |
| Quadro "Saldo em estoque atual: **45.50 kg**" (selo branco) e "Custo médio: **R$ 89,90 / kg**" | Igual, mais "Última compra" na mesma linha do custo médio | Decisão 23; o selo some no fundo cinza hoje |
| "Quantidade da movimentação" com "Unidade selecionada: KG" à direita | Igual; com embalagem, "Unidade selecionada: Caixa 12 kg" | — |
| Quadro "✓ Entrada calculada: **+15.00 kg** · Novo saldo: **60.50 kg**" (verde) e "↙ Saída calculada: **-10.00 kg** · Novo saldo projetado: **35.50 kg**" (vermelho) | Igual, sem zeros à direita, "Novo saldo" nos dois | Decisão 34 revisada (sem zeros) |
| Atalhos "+1.0 +5.0 +10.0 +25.0 Zerar" (Entrada) e "-1.0 -5.0 -10.0 Tudo Zerar" (Saída) | "+1 +5 +10 +25 Zerar" nas entradas; "-1 -5 -10 Tudo Zerar" nas baixas | Documento do usuário; sem zeros à direita |
| Quadro "R$ · Valor Total da Entrada · 15,00 kg × R$ 89,90 · **R$ 1.348,50** · Custo atualizado" | Igual, com a conta sem zeros à direita | — |
| Quadro "R$ · Valor Total da Saída · 10,00 kg × R$ 89,90 · **R$ 899,00** · Baixa no estoque" | Igual, com "Baixa pelo custo médio" | Pergunta 3 da §13 |
| "Responsável" antes de "Observações adicionais"; cartão com avatar e papel | Igual | Documento do usuário |
| Aviso amarelo com ícone | Amarelo (`amber`), com o texto da decisão 34 | Documento do usuário |
| Blocos separados por 20 px, rótulos em caixa alta pequena, sem títulos de seção extras | Saem os títulos "Quantidade" e "Custo"; espaço `gap-5` | Os rótulos repetidos que a análise apontou |

## 4. Estrutura de arquivos

```
frontend/src/features/movements/
├── components/
│   ├── MovementsSummaryCards.vue     # ALTERAR — tons, ícones, quatro numa linha (§9.1)
│   ├── ReversalHelpCard.vue          # REMOVER
│   ├── MovementTypeCards.vue         # ALTERAR — compact (§9.2)
│   ├── MovementItemSummary.vue       # ALTERAR — quadro do Figma (§9.3)
│   ├── MovementQuantityField.vue     # ALTERAR — rótulos, quadro da prévia, atalhos (§9.4)
│   ├── MovementCostSection.vue       # ALTERAR — quadros do valor (§9.5)
│   └── MovementDrawer.vue            # ALTERAR — ordem, espaços, aviso (§9.6)
├── views/MovementsView.vue           # ALTERAR — sem cabeçalho e sem card de ajuda (§9.1)
├── constants.ts                      # ALTERAR — tons dos tipos, atalhos, textos; sai REVERSAL_HELP_*; comentário de UNITS_BY_BASE no lugar
└── utils.ts                          # ALTERAR — applyShortcut (§7)
```

**Testes que mudam:**
- `MovementsSummaryCards.test.ts`: tons e ícones.
- `MovementsView.test.ts`: os casos que procuravam o título do histórico e o card de ajuda passam a conferir que eles não existem.
- `MovementQuantityField.test.ts`, `MovementDrawer.test.ts` e `MovementsView.test.ts`: o texto da prévia, que passa a ter duas partes (§9.4).
- `MovementCostSection.test.ts`: os quadros.
- `MovementTypeCards.test.ts`: o `compact`.

## 5. Contrato consumido

Sem mudança.

## 6. Schemas

Sem mudança no formulário: os atalhos só escrevem na `quantity`.

## 7. Utilitários

```ts
/** "+5" on "2" → "7"; "-1" on "0.5" → "1.5" (an outgoing shortcut adds to the amount taken out). */
export function applyShortcut(quantity: string | null, step: string, places: number): string
```

O sinal do atalho é só o rótulo (entra ou sai). A quantidade digitada é sempre positiva, como na API (decisão 22).

## 8. Rota e navegação

Sem mudança.

## 9. Componentes

### 9.1. Página

**`MovementsSummaryCards`:**

| Card | Ícone | Tom |
|------|-------|-----|
| Total de entradas | `ArrowDownLeft` | `success` |
| Saídas | `ArrowUpRight` | `neutral` |
| Perdas / Desperdício | `TrendingDown` | `brand` |
| Estornos realizados | `RefreshCcw` | `neutral` |

- A grade passa a `@4xl:grid-cols-4` (56 rem, 896 px). A área de conteúdo tem 960 px a 1.280 px, então os quatro cards cabem numa linha, como no Figma. Hoje, o `@5xl` (1.024 px) os quebra em 2 × 2.
- No celular, uma coluna; no meio, duas (`@xl:grid-cols-2`).

**`MovementsView`:**
- Sai o `BaseSectionHeader` "Histórico de movimentações": o cartão começa pelos filtros.
- Sai o `ReversalHelpCard`. O arquivo é removido, e os textos `REVERSAL_HELP_*` saem de `constants.ts`.
- O título continua acessível: o cartão ganha `aria-label="Histórico de movimentações"`, porque a tabela já tem o mesmo nome.

### 9.2. `MovementTypeCards`

`BaseOptionCardGroup size="compact" :columns="2"`. Tons: Entrada `success`, Saída `brand`, Perda `brand`, Ajuste `violet` (`KIND_CARDS`).

### 9.3. `MovementItemSummary` (Figma `317:1057`)

- **Moldura:** `rounded-xl border border-border/90 bg-surface-muted p-3.5`.
- **Linha 1:** "Saldo em estoque atual:" (`text-xs text-text-body`) e, à direita, o selo branco (`rounded-lg border border-border/80 bg-surface px-2 py-0.5 text-xs font-bold text-text`) com "45,5 kg".
- **Divisória:** `border-t border-border/60`.
- **Linha 2:** "Custo médio: **R$ 89,90 / kg** · Última compra: **R$ 89,90 / kg**" (`text-2xs text-text-body`, valores `font-semibold text-text`). Sem compras: "Última compra: **sem compras**".
- **Carregando:** `BaseSkeleton`, como hoje.

### 9.4. `MovementQuantityField`

**Rótulos:**
- O rótulo do campo passa a ser "Quantidade da movimentação"; com embalagem, "Quantidade de embalagens".
- À direita do rótulo, "Unidade selecionada:" com um selo (`bg-surface-subtle text-2xs font-semibold uppercase`) mostrando "KG", ou o nome da embalagem cortado com reticências.
- Sai o título de seção "Quantidade" do `MovementDrawer`.

**Quadro da prévia** (`data-part="preview"`, `aria-live="polite"`; Figma `317:1104` e `317:506`), `rounded-xl border px-3 py-2.5 text-xs`, com duas partes:

| Situação | Cores | Ícone | Esquerda | Direita |
|----------|-------|-------|----------|---------|
| Entrada e Ajuste para acrescentar | `bg-success-soft/70 border-success-border/60 text-success-text` | `Check` | "Entrada calculada: **+15 kg**" ("Ajuste calculado") | "Novo saldo: **60,5 kg**" |
| Saída, Perda e Ajuste para retirar | `bg-danger-soft border-danger-border/60 text-danger-text` | `ArrowDownLeft` | "Saída calculada: **-10 kg**" ("Perda calculada", "Ajuste calculado") | "Novo saldo: **35,5 kg**" |
| Saldo insuficiente | Vermelho, como acima | `CircleAlert` | "Saldo insuficiente: disponível 45,5 kg" | — |

- Com embalagem: "Entrada calculada: **+2 Caixa 12 kg (24 kg)**".
- Sem quantidade, o quadro não aparece.
- O texto lido pelo leitor de tela é a frase inteira: "Entrada calculada: +15 kg. Novo saldo: 60,5 kg".

**Atalhos** (Figma `317:1112` e `317:516`): uma linha "Atalhos:" (`text-2xs text-text-muted`) com botões pequenos (`BaseButton variant="secondary" size="sm"`):
- nas entradas e no Ajuste para acrescentar: "+1", "+5", "+10", "+25" e "Zerar";
- nas baixas: "-1", "-5", "-10", "Tudo" e "Zerar".

Comportamento:
- Cada número **soma** à quantidade digitada, na unidade ou embalagem escolhida (`applyShortcut`): com 2 caixas, "+1" dá 3 caixas.
- "Zerar" limpa o campo.
- "Tudo" é o de hoje.
- Desabilitados sem insumo.
- O nome acessível de cada botão diz o que ele faz: "Somar 5 kg", "Somar 1 Caixa 12 kg", "Zerar a quantidade".

### 9.5. `MovementCostSection` (Figma `317:1142` e `317:529`)

- **Quadro do valor**, nos três casos: `rounded-xl border border-border/80 bg-surface-muted p-3.5`.
  - À esquerda, um quadro "R$" de 28 px (`rounded-lg`, `bg-success-soft text-success-text` na Entrada e no Ajuste para acrescentar; `bg-danger-soft text-danger-text` nas baixas).
  - Ao lado, o título ("Valor total da entrada", "Valor total da saída", "Valor total da perda", "Valor do ajuste"), em `text-xs font-semibold`, com a conta embaixo (`text-2xs`: "15 kg × R$ 89,90").
  - À direita, o valor (`text-sm font-bold`) e a legenda (`text-2xs`): "Custo atualizado" (`text-success-text`) nas entradas, "Baixa pelo custo médio" (`text-danger-text`) nas baixas.
- **Modo "Valor total" da Entrada:** no lugar da conta, "Preço por kg · R$ 100,00" (ou "Preço por Caixa 12 kg · R$ 1.080,00"). À direita, o total digitado.
- **Rótulo:** sai o título de seção "Custo" do `MovementDrawer`. O rótulo "Custo de aquisição" e o alternador ficam (Transactions 06 D3 e 09).

### 9.6. `MovementDrawer`

**Ordem dos blocos:**
1. Tipo
2. Insumo e quadro do saldo
3. Direção (só no Ajuste)
4. Tipo de embalagem / unidade
5. Quantidade, prévia e atalhos
6. Custo
7. Motivo
8. **Responsável**
9. **Observações adicionais**
10. Aviso

**Espaços:** `gap-5` entre os blocos (20 px, como o Figma).

**Responsável** (Figma `317:1158`): `rounded-xl border border-border bg-surface-muted p-3` com `BaseAvatar size="sm"`, o nome (`text-xs font-semibold text-text`) e o papel (`text-2xs text-text-muted`).

**Aviso** (Figma `317:1172`): `rounded-xl border border-amber-border/70 bg-amber-soft p-4 text-2xs leading-relaxed text-amber`, com o ícone `Clock` (16 px) e o texto de hoje (decisão 34). O `BaseAlert` não tem tom amarelo, então o aviso é montado na própria feature.

## 10. Ações e erros

Sem mudança.

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Atalhos **somam** à quantidade | Quem recebe 3 caixas a mais clica "+1" três vezes; substituir apagaria o que foi digitado |
| D2 | O sinal do atalho é só rótulo; a quantidade continua positiva | Mesmo contrato da API (decisão 22) |
| D3 | "Novo saldo" nos dois tipos (o Figma alterna com "Novo saldo projetado") | Um texto só para a mesma informação |
| D4 | Aviso amarelo montado na feature, sem tom novo no `BaseAlert` | Uso único; promover para o `BaseAlert` na segunda tela que precisar |
| D5 | "Última compra" na mesma linha do custo médio | O Figma não tem a última compra; a linha a mais deixaria o quadro mais alto que o do Figma |
| D6 | A decisão 34 passa a ter os atalhos | Pedido do usuário no documento de remodelação |

## 12. Ajustes em outras specs

- **Acordo:** decisão 34 (revisada em 2026-10-14) — atalhos "+1/+5/+10/+25/Zerar" e "-1/-5/-10/Tudo/Zerar"; §7 tira os atalhos numéricos do "fora do escopo".
- **Acordo:** decisão 33 (revisada em 2026-10-14) — saem o cabeçalho do histórico e o card "Como realizar um estorno?".
- **Transactions 05:** nota de revisão (§9.1, §9.2 e §9.6).
- **Transactions 06:** nota de revisão (§9.1 a §9.5).

## 13. Respostas do usuário (2026-10-14)

1. Atalhos **somam** à quantidade digitada (D1).
2. Card "Estornos realizados" em **cinza** (`neutral`), como o Figma.
3. Legenda do quadro das baixas: **"Baixa pelo custo médio"**.

## 14. Critérios de aceite

- [x] Página sem o cabeçalho do histórico e sem o card de ajuda; quatro cards numa linha a 1.280 px, com a Entrada em verde.
- [x] Modal com a ordem, os quadros, os atalhos e o aviso da §9, conferido no Storybook contra o Figma pelo Figma MCP (skill `design` §3) nos frames de Entrada e Saída.
- [x] Atalhos somam na unidade ou embalagem escolhida; "Zerar" limpa; "Tudo" continua igual.
- [x] Axe sem violações nas stories da página e do modal.
- [x] `vue-tsc --noEmit`, `npm run lint` e a suíte do frontend verdes.
- [x] Conferido no navegador com a API (skill `verify`): uma Entrada por embalagem com atalho e uma Saída. **Feito em 2026-10-14** (fluxos 1 a 5 no `CHANGELOG.md` do módulo).

## 15. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `utils.test.ts` | `applyShortcut(null, '5', 3)`, `('2', '1', 0)`, `('0.5', '1', 3)` | `"5"`, `"3"`, `"1.5"` |
| 02 | `MovementsSummaryCards.test.ts` | Os quatro cards | Tons `success`, `neutral`, `brand`, `neutral`; grade `@4xl:grid-cols-4` |
| 03 | `views/MovementsView.test.ts` | Página | Sem "Histórico de movimentações" como título, sem "Como realizar um estorno?"; cartão com `aria-label` |
| 04 | `MovementTypeCards.test.ts` | Grupo | `size="compact"`; Entrada `success` |
| 05 | `MovementItemSummary.test.ts` (novo) | Filé com saldo e custos; sem compras | Selo "45,5 kg"; "Custo médio: R$ 89,90 / kg · Última compra: R$ 89,90 / kg"; "Última compra: sem compras" |
| 06 | `MovementQuantityField.test.ts` | Entrada de 15 kg; Saída de 10 kg; Saída de 50 kg | Quadros "Entrada calculada: +15 kg" / "Novo saldo: 60,5 kg" (verde); "Saída calculada: -10 kg" / "Novo saldo: 35,5 kg" (vermelho); "Saldo insuficiente: disponível 45,5 kg" |
| 07 | `MovementQuantityField.test.ts` | "+5" com 2 kg; "+1" com 2 caixas; "Zerar"; atalhos de uma Saída | 7 kg; 3 caixas; campo vazio; "-1", "-5", "-10", "Tudo", "Zerar" |
| 08 | `MovementQuantityField.test.ts` | "Unidade selecionada" com kg e com caixa | Selo "KG"; selo "Caixa 12 kg" |
| 09 | `MovementCostSection.test.ts` | Entrada de 15 kg a R$ 89,90; Saída de 10 kg | Quadro "Valor total da entrada", "15 kg × R$ 89,90", "R$ 1.348,50", "Custo atualizado"; "Valor total da saída", "R$ 899,00", "Baixa pelo custo médio" |
| 10 | `MovementDrawer.test.ts` | Ordem dos blocos | "Responsável" antes de "Observações adicionais"; sem os títulos "Quantidade" e "Custo"; aviso com a classe `bg-amber-soft` |
