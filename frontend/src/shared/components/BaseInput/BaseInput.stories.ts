import { Mail, Phone, Store } from '@lucide/vue'
import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import BaseInput from './BaseInput.vue'

const meta = {
  title: 'Base/BaseInput',
  component: BaseInput,
  decorators: [() => ({ template: '<div style="width: 360px"><story /></div>' })],
} satisfies Meta<typeof BaseInput>

export default meta
type Story = StoryObj<typeof meta>

/**
 * Story with native attributes (placeholder is an attribute, not a prop).
 * Outside a BaseField, the input gets its accessible name from aria-label.
 */
function input(args: Story['args'], placeholder = '', initial = ''): Story {
  return {
    args,
    render: (storyArgs) => ({
      components: { BaseInput },
      setup: () => ({ storyArgs, placeholder, value: ref(initial) }),
      template:
        '<BaseInput v-bind="storyArgs" v-model="value" :placeholder="placeholder" aria-label="Campo de exemplo" />',
    }),
  }
}

export const Default = input({ leadingIcon: Mail }, 'nome@exemplo.com')
export const Filled = input({ leadingIcon: Mail }, '', 'helena@seurestaurante.com')
export const PhoneMask = input(
  { leadingIcon: Phone, type: 'tel', mask: '(##) #####-####' },
  '(11) 98765-4321',
)
export const CnpjMonospace = input({ leadingIcon: Store, monospace: true }, '00.000.000/0001-00')
export const Invalid = input({ leadingIcon: Mail, invalid: true }, 'nome@exemplo.com')
export const Disabled = input({ leadingIcon: Mail, disabled: true }, 'nome@exemplo.com')
