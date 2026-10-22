# Spec UI-08 — Grupo de opções em rádio (`BaseRadioGroup`)

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Frontend (Vue 3 + TypeScript + Tailwind 4) |
| Dependências | UI-01 (tokens, `BaseField`), UI-02 (`reka-ui`) |
| Bloqueia     | Tech-spec 07 |
| Referência   | [Acordo do `tech-spec`](../../docs/tech-spec/ACORDO.md) decisão 6 e §1.3 V13; Figma `Cadastro de Sub-produto - Com Dados Financeiros` (`401-2189`), campo "TIPO DE RECEITA" (`401:2309`) ([`LINKS.md`](../../docs/tech-spec/figma/LINKS.md)) |

---

## 1. Objetivo

Criar o primitivo de **botões de rádio em linha** que o seletor "Tipo de receita" do cadastro de ficha usa: duas opções lado a lado ("Prato Final" · "Sub-receita"), círculo de 14–16 px com o ponto vermelho no selecionado e o texto ao lado. Nenhum `Base*` atual faz isso: o `BaseSegmentedControl` é um alternador em pílula e o `BaseOptionCardGroup` é um grupo de cartões.

## 2. Escopo

**Dentro do escopo:** `BaseRadioGroup` com `v-model`, legenda, opções desabilitáveis, estado inválido, teclado e story.

**Fora do escopo:** rádio solto fora de grupo; layout vertical (nenhuma tela pede).

## 3. Inventário do Figma

| Elemento (`401:2311`) | Medida | Token / componente |
|-----------------------|--------|--------------------|
| Círculo não selecionado | 14 px, borda cinza | `border-border-strong`, `bg-surface` |
| Círculo selecionado | 16 px, fundo vermelho com ponto branco | `bg-primary`, ponto `bg-surface` |
| Texto da opção | Inter 12/16; selecionado em negrito e escuro, não selecionado em cinza | `text-xs`; `font-semibold text-text` · `text-text-muted` |
| Espaço entre o círculo e o texto | 7–8 px | `gap-2` |
| Espaço entre as opções | ~19 px | `gap-5` |

As medidas finas são conferidas pelo Figma MCP na implementação (skill `design` §1.2).

## 4. Estrutura de arquivos

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/components/BaseRadioGroup/BaseRadioGroup.vue` | criar | §6 |
| `frontend/src/shared/components/BaseRadioGroup/BaseRadioGroup.test.ts`, `BaseRadioGroup.stories.ts` | criar | §10 |
| `frontend/src/shared/components/index.ts` | alterar | Exporta `BaseRadioGroup` e o tipo `RadioOption` |
| `frontend/src/shared/components/index.test.ts` | alterar | `requiredProps` do componente novo |

## 5. Contrato consumido

Nenhum (primitivo sem API).

## 6. Componente

```ts
export interface RadioOption {
  value: string
  label: string
  disabled?: boolean
}

const model = defineModel<string | null>({ required: true })
const { options, legend, invalid = false, disabled = false } = defineProps<{
  options: RadioOption[]
  /** Visible group label, as the form labels (uppercase 10 px is the BaseField label style). */
  legend: string
  invalid?: boolean
  disabled?: boolean
}>()
```

- Montado sobre `RadioGroupRoot` / `RadioGroupItem` / `RadioGroupIndicator` do `reka-ui` (UI-02): papel `radiogroup`, setas movem a seleção, `Tab` entra e sai do grupo, foco visível no padrão da UI-01 §8.
- `legend` vira o rótulo acessível do grupo (`aria-labelledby`), com o mesmo estilo do rótulo do `BaseField`.
- `invalid` pinta o círculo com a borda de erro e liga `aria-invalid`; a mensagem fica com quem usa (dentro de um `BaseField`).
- `disabled` no grupo ou na opção: atenuado, sem interação, `cursor-not-allowed` (skill `design` §2.1).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Componente novo em vez de adaptar o `BaseSegmentedControl` | O Figma desenha rádios clássicos; mudar o alternador mexeria em todas as telas que o usam |
| D2 | Só horizontal | É o único uso; vertical entra quando uma tela pedir |

## 8. Ajustes em outras specs

`specs/components/README.md`: linha da UI-08 no mapa.

## 9. Critérios de aceite

- [ ] `v-model`, setas, `Tab`, desabilitado e inválido conforme a §6.
- [ ] Story com os estados (padrão, selecionado, opção desabilitada, inválido, grupo desabilitado) sem violações do axe.
- [ ] `vue-tsc`, `lint` e os casos da §10 verdes.

## 10. Casos de teste (`BaseRadioGroup.test.ts`)

| # | Caso | Esperado |
|---|------|----------|
| 01 | Duas opções, `modelValue` `final_dish` | Primeira marcada (`aria-checked="true"`), segunda não |
| 02 | Clique na segunda | `update:modelValue` com o valor dela |
| 03 | Seta para a direita com foco na primeira | Seleciona a segunda |
| 04 | Opção desabilitada | Não seleciona por clique nem por seta |
| 05 | `disabled` no grupo | Nenhuma opção interage |
| 06 | `invalid` | `aria-invalid="true"` no grupo e a borda de erro |
| 07 | `legend` | Grupo com nome acessível igual à legenda |
