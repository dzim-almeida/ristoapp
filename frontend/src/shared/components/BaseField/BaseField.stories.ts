import { Mail } from '@lucide/vue'
import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import BaseInput from '../BaseInput/BaseInput.vue'
import BaseLink from '../BaseLink/BaseLink.vue'
import BasePasswordInput from '../BasePasswordInput/BasePasswordInput.vue'
import BaseField from './BaseField.vue'

const meta = {
  title: 'Base/BaseField',
  component: BaseField,
  args: { label: 'E-mail' },
  decorators: [() => ({ template: '<div style="width: 360px"><story /></div>' })],
  render: (args) => ({
    components: { BaseField, BaseInput },
    setup: () => ({ args, value: ref(''), Mail }),
    template:
      '<BaseField v-bind="args"><BaseInput v-model="value" type="email" :leading-icon="Mail" placeholder="nome@exemplo.com" autocomplete="email" /></BaseField>',
  }),
} satisfies Meta<typeof BaseField>

export default meta
type Story = StoryObj<typeof meta>

export const Default: Story = {}
export const WithHint: Story = { args: { label: 'Senha de acesso', hint: 'Mínimo de 8 caracteres' } }
export const WithError: Story = { args: { error: 'Informe um e-mail válido.' } }
export const Required: Story = { args: { required: true } }
export const WithAction: Story = {
  args: { label: 'Senha' },
  render: (args) => ({
    components: { BaseField, BaseLink, BasePasswordInput },
    setup: () => ({ args, value: ref('') }),
    template: `
      <BaseField v-bind="args">
        <template #action><BaseLink to="/esqueci-senha" size="sm">Esqueci minha senha</BaseLink></template>
        <BasePasswordInput v-model="value" autocomplete="current-password" placeholder="••••••••" />
      </BaseField>`,
  }),
}
