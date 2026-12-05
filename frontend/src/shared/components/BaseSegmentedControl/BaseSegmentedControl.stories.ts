import { Keyboard, ScanLine } from '@lucide/vue'
import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import BaseSegmentedControl from './BaseSegmentedControl.vue'

const OPTIONS = [
  { value: 'total', label: 'Valor total' },
  { value: 'unit', label: 'Preço por kg' },
]

const meta = {
  title: 'Base/BaseSegmentedControl',
  component: BaseSegmentedControl,
  args: { options: OPTIONS, modelValue: 'total', legend: 'Forma do custo inicial' },
} satisfies Meta<typeof BaseSegmentedControl>

export default meta
type Story = StoryObj<typeof meta>

function story(args: Story['args'], width?: string): Story {
  return {
    args,
    render: (storyArgs) => ({
      components: { BaseSegmentedControl },
      setup: () => ({ storyArgs, value: ref(storyArgs.modelValue ?? 'total'), width }),
      template: `
        <div :style="width ? { width } : undefined">
          <BaseSegmentedControl v-bind="storyArgs" v-model="value" />
        </div>`,
    }),
  }
}

export const Default = story({ options: OPTIONS, modelValue: 'total', legend: 'Forma do custo inicial' })
export const SecondChecked = story({ options: OPTIONS, modelValue: 'unit', legend: 'Forma do custo inicial' })
export const Block = story({ options: OPTIONS, modelValue: 'total', legend: 'Forma do custo inicial', block: true }, '360px')

/** With wrap, the three kinds of item fit a phone: each label breaks into lines (audit ISSUE-002). */
export const WrapOnPhone = story(
  {
    options: [
      { value: 'all', label: 'Todos' },
      { value: 'raw', label: 'Insumo bruto' },
      { value: 'semi_prepared', label: 'Insumo semi-preparado' },
    ],
    modelValue: 'all',
    legend: 'Tipo de insumo',
    block: true,
    wrap: true,
  },
  '375px',
)

/** A long package name ends in an ellipsis and shows whole on hover (UI-07 §6.1). */
export const LongLabel = story(
  {
    options: [
      { value: 'unit', label: 'Preço por Caixa de papelão com 24 unidades de 1 kg' },
      { value: 'total', label: 'Valor total das embalagens' },
    ],
    modelValue: 'unit',
    legend: 'Forma do custo',
    block: true,
  },
  '320px',
)

/** An icon before each label, as the label reading (A04). */
export const WithIcons = story({
  options: [
    { value: 'qr', label: 'Ler QR Code', icon: ScanLine },
    { value: 'code', label: 'Digitar código', icon: Keyboard },
  ],
  modelValue: 'qr',
  legend: 'Como ler a etiqueta',
  tone: 'brand',
  block: true,
})
