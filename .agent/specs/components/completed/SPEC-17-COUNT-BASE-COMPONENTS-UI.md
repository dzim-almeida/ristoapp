# UI 17 — Componentes base das telas de contagem: `BaseProgress`, `BaseChipGroup` e o botão tracejado

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-25) |
| Camada       | Frontend (`shared/components`) |
| Dependências | UI-02 (`BaseButton`), UI-05 (`BaseSegmentedControl`, referência de seleção) |
| Bloqueia     | Stock-Count 09 e Stock-Count 10 (e a UI do detalhe da rotina, Stock-Count 09) |
| Referência   | [Acordo do `stock-count`](../../../docs/stock-count/ACORDO.md) decisões 19 e 32; Figma, em [`figma/LINKS.md`](../../../docs/stock-count/archive/figma/LINKS.md): "6 · Rotina — Criar" (`1090:2`, chips dos dias e botão "Adicionar grupo"), "8 · Rotina — Detalhes" (`1096:2`) e "15 · Contagem — Progresso" (`1106:2`, barra de progresso); skill `design`; [`REVISOES-DAS-SPECS.md`](../../../docs/stock-count/archive/figma/REVISOES-DAS-SPECS.md) §4 |

**Revisão 1 (2026-11-25, implementação):**

- **Aparência: a spec foi seguida onde o frame diverge** (hierarquia do `AGENT.md` §3: spec ativa acima dos docs; a spec veio depois da aprovação do Figma). Lido pelo Figma MCP: chips `1090:226` com 64 × 36 px, raio 8 px, texto 13 px e o marcado **cheio em `primary` com texto branco**; a spec pede pílula de 40 px, 12 px e o marcado em fundo claro da marca com contorno `primary` (implementado assim, largura mínima de 64 px do frame). Trilho da barra `1106:190`/`1106:216` em `#E2E8F0` (`surface-strong`), 10 px no cartão geral e 8 px no cartão do grupo; a spec pede `bg-surface-subtle` (`#F1F5F9`), `md` de 8 px e `sm` de 4 px (implementado assim). Botão "Adicionar grupo" `1090:302`: fundo branco, raio 8 px e texto `medium` de 14 px; a variante herda o raio de 12 px e o `semibold` do `BaseButton` e o fundo transparente da spec. Rever na verificação visual das telas (Stock-Count 09 e 10) se o design pedir o frame.
- **`aria-valuenow` limitado a 0–`max`**, como o preenchimento (um valor fora da faixa seria lido como "-3"). Casos 02 e 03 conferem.
- **Caso 08 no jsdom:** o `RovingFocusItem` da Reka não move o foco com as setas no jsdom (`docs/components/learn/2026-10-01-reka-radio-arrows-jsdom-and-automation.md`) e Espaço e Enter são a ativação nativa do `<button>`, que o jsdom não converte em clique. O teste confere o foco móvel ligado (o grupo é o único ponto de Tab até um chip receber o foco) e que o chip é um `<button type="button">` que alterna no clique. **No navegador** (Storybook com Playwright): Tab entra no chip marcado, as setas andam, Espaço e Enter alternam.
- **Ordem do valor:** a Reka acrescenta na ordem dos cliques; o componente devolve na ordem das opções (caso 06).
- **Verificação:** `axe` sem violações nas 12 stories (`BaseProgress` ×6, `BaseChipGroup` ×5, `Tracejado`); a 375 px os sete dias quebram em duas linhas sem rolagem horizontal; o hover do tracejado fica com contorno e texto `#DC2626`.

---

## 1. Objetivo

Acrescentar a `frontend/src/shared/components/` os três blocos que o desenho de Contagens usa e que **não existem** (conferido em 2026-11-25: não há barra de progresso, o `BaseSegmentedControl` só aceita uma escolha e o `BaseButton` só tem `primary`, `secondary` e `ghost`):

1. **`BaseProgress`**: barra de progresso acessível ("6 de 15 insumos contados · 40%").
2. **`BaseChipGroup`**: grupo de chips com **seleção múltipla** (dias da semana "DOM SEG TER QUA QUI SEX SÁB").
3. **Variante `dashed` do `BaseButton`**: contorno tracejado neutro, com a cor da marca só ao passar o mouse ("Adicionar grupo").

## 2. Escopo

**Dentro:** os dois componentes novos, a variante nova, testes, stories, exportação pelo barril e a linha no README de `shared/components`.

**Fora:** texto ou regra de negócio das telas (a feature monta rótulo, valor e dias); animação de preenchimento; o menu de três pontos e as abas (já existem: `BaseDropdownMenu` e `BaseSegmentedControl`).

## 3. Arquivos afetados

Em `frontend/src/shared/components/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `BaseProgress/BaseProgress.vue` | criar | A barra (§6.1) |
| `BaseProgress/BaseProgress.test.ts` | criar | Casos 01 a 05 |
| `BaseProgress/BaseProgress.stories.ts` | criar | Stories (caso 14) |
| `BaseChipGroup/BaseChipGroup.vue` | criar | O grupo de chips (§6.2) |
| `BaseChipGroup/BaseChipGroup.test.ts` | criar | Casos 06 a 11 |
| `BaseChipGroup/BaseChipGroup.stories.ts` | criar | Stories (caso 14) |
| `BaseButton/BaseButton.vue` | alterar | Variante `dashed` (§6.3) |
| `BaseButton/BaseButton.test.ts` | alterar | Casos 12 e 13 |
| `BaseButton/BaseButton.stories.ts` | alterar | Story `Tracejado` |
| `index.ts` | alterar | Exporta `BaseProgress` e `BaseChipGroup` e seus tipos |
| `index.test.ts` | alterar | O barril confere os novos nomes |
| `README.md` | alterar | Linhas dos componentes novos (`AGENT.md` §5) |

Conferido no código (2026-11-25): `BaseButton.vue:5` define `ButtonVariant = 'primary' | 'secondary' | 'ghost'` e o mapa `variants` (`:26-30`); a variante nova entra nos dois lugares. `BaseSegmentedControl.vue` usa `RadioGroupRoot` (escolha única, "sempre preenchida", UI-05 R3), que não serve a vários dias; o `reka-ui` tem `ToggleGroupRoot` com `type="multiple"`, que o `BaseChipGroup` usa (sem dependência nova). Nenhum componente de `shared/components` tem `role="progressbar"`. Os tokens (`bg-primary`, `border-border`, `text-text-muted`, `bg-surface-muted`...) estão em `style.css`. Padrão de componente compartilhado: pasta própria com `.vue`, teste e story, exportado pelo barril.

## 4. Contrato consumido

Nenhuma chamada à API; tudo por props.

## 5. Schemas e tipos

`ProgressTone = 'brand' | 'success' | 'amber' | 'danger'`; `ChipOption { value: string; label: string }`; `ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'dashed'`.

## 6. Especificação técnica

### 6.1. `BaseProgress`

Props: `value: number`; `max?: number` (padrão 100); `label: string` (**obrigatório**, nome acessível, ex.: "Progresso da contagem: 6 de 15 insumos"); `tone?: ProgressTone` (padrão `brand`); `size?: 'sm' | 'md'` (padrão `md`: 8 px; `sm`: 4 px). Renderiza `div role="progressbar"` com `aria-valuemin="0"`, `aria-valuemax`, `aria-valuenow` e `aria-label`; o preenchimento tem largura `value / max` **limitada a 0 e 100 %** (e o `aria-valuenow` a 0–`max`, Rev. 1); `max <= 0` desenha a barra vazia. Trilho `bg-surface-subtle`, preenchimento na cor do `tone`, cantos totalmente arredondados. Sem animação (a transição de largura só vale com `motion-safe:`). O texto "40%" é da feature.

### 6.2. `BaseChipGroup`

Props: `options: ChipOption[]`; `legend?: string` (nome acessível do grupo); `disabled?: boolean`; `invalid?: boolean` (contorno vermelho, para o erro "Escolha ao menos um dia da semana."); `v-model: string[]` (valores marcados, na ordem das opções). Base: `ToggleGroupRoot type="multiple"` com `ToggleGroupItem` por opção: setas movem o foco, Espaço e Enter alternam. Cada chip é um botão em pílula de 40 px, texto em caixa alta de 12 px; marcado: fundo claro da marca com contorno `primary`; desmarcado: `border-border` e `bg-surface`; foco visível com o anel padrão. Em 375 px as opções **quebram em duas linhas** (`flex-wrap`), nunca rolam. Aceita zero marcados (a regra "ao menos um" é do formulário).

### 6.3. `BaseButton` variante `dashed`

`variants.dashed`: `border border-dashed border-border-strong bg-transparent text-text-body hover:border-primary hover:bg-primary-soft hover:text-primary` (tokens existentes; o nome exato de cada classe segue o `style.css`). Tamanhos, `leadingIcon`, `block`, `loading` e `disabled` como nas outras variantes; `disabled` apaga o contorno tracejado (`opacity` do desabilitado).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `BaseChipGroup` é componente novo, não opção `multiple` do `BaseSegmentedControl` | O segmentado é escolha única sempre preenchida (UI-05 R3); "múltiplo" mudaria o contrato dele e dos 13 usos atuais |
| D2 | `label` do `BaseProgress` é obrigatório | Barra sem nome acessível é lida como "indicador de progresso" sem dizer de quê (axe `aria-progressbar-name`) |
| D3 | O `dashed` é variante do `BaseButton`, não botão novo | Mesmos tamanhos, ícone e estados |
| D4 | O texto da porcentagem fica fora do `BaseProgress` | Cada tela escreve de um jeito ("40%", "4 de 6 insumos") |

## 8. Ajustes em outras specs e regras

`index.test.ts` confere o barril por lista de nomes e ganha os dois novos (nenhum outro quebra: a variante é aditiva). `docs/components/SUMMARY.md`: três linhas ao concluir; `AGENT.md` §1 (linha de `components`) cita UI 17 ao concluir.

## 9. Critérios de aceite

- [x] `BaseProgress` mostra a barra proporcional, limitada a 0–100 %, com `role="progressbar"` e `aria-valuenow`.
- [x] `BaseChipGroup` permite marcar vários chips, pelo mouse e pelo teclado, e mostra o estado inválido.
- [x] `BaseButton variant="dashed"` tem contorno tracejado neutro e a cor da marca só no hover.
- [x] Barril, README e stories atualizados; `axe` sem violações nas stories.
- [x] `vue-tsc`, lint e `npm run test` inteiros verdes; verificação visual (skill `design`) contra os frames `1090:2` e `1106:2` em 1440 e 390 px.

## 10. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `BaseProgress.test.ts` | `value=6`, `max=15` | `aria-valuenow=6`, `aria-valuemax=15`, preenchimento a 40 % |
| 02 | `BaseProgress.test.ts` | `value` negativo e `value` maior que `max` | Preenchimento a 0 % e a 100 % |
| 03 | `BaseProgress.test.ts` | `max=0` | Barra vazia, sem divisão por zero |
| 04 | `BaseProgress.test.ts` | `label` | É o `aria-label` do `progressbar` |
| 05 | `BaseProgress.test.ts` | `tone` `success`, `amber`, `danger` e `size` `sm` | Classes de cor e de altura certas |
| 06 | `BaseChipGroup.test.ts` | Clicar em "SEG" e "QUA" | `update:modelValue` com `['mon', 'wed']` na ordem das opções |
| 07 | `BaseChipGroup.test.ts` | Clicar de novo em um marcado | Sai do valor |
| 08 | `BaseChipGroup.test.ts` | Teclado: seta e Espaço | O foco anda e o chip alterna |
| 09 | `BaseChipGroup.test.ts` | `disabled` | Nenhum chip alterna |
| 10 | `BaseChipGroup.test.ts` | `invalid` | Contorno vermelho e `aria-invalid` |
| 11 | `BaseChipGroup.test.ts` | `legend` | Nome acessível do grupo |
| 12 | `BaseButton.test.ts` | `variant="dashed"` | Tem as classes `border-dashed` e do hover da marca |
| 13 | `BaseButton.test.ts` | `dashed` com `leadingIcon`, `disabled` e `loading` | Ícone, bloqueio e `BaseSpinner` como nas outras variantes |
| 14 | stories | `BaseProgress`, `BaseChipGroup` e `Tracejado` | `axe` sem violações |

> **Revisão 1 (2026-11-25), na implementação:**
> - **Aparência: a spec foi seguida onde o frame diverge** (hierarquia do `AGENT.md` §3: spec ativa acima dos docs; a spec foi escrita depois da aprovação do Figma). Lido pelo Figma MCP: chips `1090:226` com 64 × 36 px, raio de 8 px, texto de 13 px e o marcado **cheio em `primary` com texto branco**; a spec pede pílula de 40 px, 12 px e o marcado em fundo claro da marca com contorno `primary` (implementado assim, largura mínima de 64 px do frame). Trilho da barra `1106:190`/`1106:216` em `#E2E8F0` (`surface-strong`) com 10 px no cartão geral e 8 px no cartão do grupo; a spec pede `bg-surface-subtle` (`#F1F5F9`), `md` de 8 px e `sm` de 4 px (implementado assim). Botão "Adicionar grupo" `1090:302`: fundo branco, raio de 8 px e texto `medium` de 14 px; a variante herda o raio de 12 px e o `semibold` do `BaseButton` e o fundo transparente da spec. Rever na verificação visual das telas (Stock-Count 09 e 10) se o design pedir o frame.
> - **`aria-valuenow` limitado a 0–`max`**, como o preenchimento (achado da revisão: um valor fora da faixa seria lido como "-3"). Casos 02 e 03 conferem.
> - **Caso 08 no jsdom:** o `RovingFocusItem` da Reka não move o foco com as setas no jsdom (aprendizado `docs/components/learn/2026-10-01-reka-radio-arrows-jsdom-and-automation.md`) e Espaço e Enter são a ativação nativa do `<button>`, que o jsdom não converte em clique. O teste confere o foco móvel ligado (o grupo é o único ponto de Tab até um chip receber o foco) e que o chip é um `<button type="button">` que alterna no clique. **No navegador** (Storybook com Playwright): Tab entra no chip marcado, as setas andam, Espaço e Enter alternam.
> - **Ordem do valor:** a Reka acrescenta na ordem dos cliques; o componente devolve na ordem das opções (caso 06).
> - **Verificação:** `axe` sem violações nas 12 stories (`BaseProgress` ×6, `BaseChipGroup` ×5, `Tracejado`); a 375 px os sete dias quebram em duas linhas sem rolagem horizontal; o hover do tracejado fica com contorno e texto `#DC2626`.

