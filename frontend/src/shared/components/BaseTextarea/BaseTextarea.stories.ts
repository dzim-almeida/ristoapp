import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import BaseField from '../BaseField/BaseField.vue'
import BaseTextarea from './BaseTextarea.vue'

const meta = {
  title: 'Base/BaseTextarea',
  component: BaseTextarea,
  decorators: [() => ({ template: '<div style="width: 480px"><story /></div>' })],
} satisfies Meta<typeof BaseTextarea>

export default meta
type Story = StoryObj<typeof meta>

const PLACEHOLDER = 'Detalhes adicionais, marca preferencial ou especificações técnicas...'

function field(args: Story['args'], initial = '', error?: string): Story {
  return {
    args,
    render: (storyArgs) => ({
      components: { BaseField, BaseTextarea },
      setup: () => ({ storyArgs, value: ref(initial), error, PLACEHOLDER }),
      template: `
        <BaseField label="Descrição (opcional)" :error="error">
          <BaseTextarea v-bind="storyArgs" v-model="value" :placeholder="PLACEHOLDER" maxlength="1000" />
        </BaseField>`,
    }),
  }
}

export const Empty = field({})
export const Filled = field({ counter: true }, 'Peso drenado. Manter em local seco e arejado.')
export const Invalid = field({ counter: true }, 'Texto de exemplo', 'Use no máximo 1000 caracteres.')
export const Disabled = field({ disabled: true }, 'Peso drenado.')
