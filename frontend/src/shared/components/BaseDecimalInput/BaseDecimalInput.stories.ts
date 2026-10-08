import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import BaseField from '../BaseField/BaseField.vue'
import BaseDecimalInput from './BaseDecimalInput.vue'

const meta = {
  title: 'Base/BaseDecimalInput',
  component: BaseDecimalInput,
  decorators: [() => ({ template: '<div style="width: 320px"><story /></div>' })],
} satisfies Meta<typeof BaseDecimalInput>

export default meta
type Story = StoryObj<typeof meta>

/** Inside a BaseField, as the screens use it; the value under the field is the v-model text. */
function field(label: string, args: Story['args'], initial: string | null = null, error?: string): Story {
  return {
    args,
    render: (storyArgs) => ({
      components: { BaseField, BaseDecimalInput },
      setup: () => ({ storyArgs, value: ref<string | null>(initial), label, error }),
      template: `
        <div class="flex flex-col gap-2">
          <BaseField :label="label" :error="error">
            <BaseDecimalInput v-bind="storyArgs" v-model="value" placeholder="0,00" />
          </BaseField>
          <code class="text-xs text-text-muted">v-model: {{ JSON.stringify(value) }}</code>
        </div>`,
    }),
  }
}

export const Empty = field('Estoque mínimo (kg)', { places: 3, suffix: 'KG' })
export const Filled = field('Estoque mínimo (kg)', { places: 3, suffix: 'KG' }, '45.500')
export const Money = field('Custo inicial', { places: 2, fixed: true, suffix: 'R$' }, '129.00')
export const ShortAlignedEnd = field('Contém', { places: 3, alignEnd: true }, '1.200')
export const Invalid = field('Estoque máximo (kg)', { places: 3, suffix: 'KG' }, '2.000', 'O estoque máximo deve ser maior que o mínimo.')
export const Disabled = field('Estoque mínimo (kg)', { places: 3, suffix: 'KG', disabled: true }, '5.000')
