import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import BasePasswordInput from './BasePasswordInput.vue'

const meta = {
  title: 'Base/BasePasswordInput',
  component: BasePasswordInput,
  decorators: [() => ({ template: '<div style="width: 360px"><story /></div>' })],
  render: (args) => ({
    components: { BasePasswordInput },
    setup: () => ({ args, value: ref('senha-de-exemplo') }),
    template:
      '<BasePasswordInput v-bind="args" v-model="value" aria-label="Senha" autocomplete="current-password" />',
  }),
} satisfies Meta<typeof BasePasswordInput>

export default meta
type Story = StoryObj<typeof meta>

export const Default: Story = {}
export const Invalid: Story = { args: { invalid: true } }
export const Disabled: Story = { args: { disabled: true } }
