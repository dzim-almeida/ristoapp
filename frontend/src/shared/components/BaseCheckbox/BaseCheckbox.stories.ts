import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import BaseLink from '../BaseLink/BaseLink.vue'
import BaseCheckbox from './BaseCheckbox.vue'

const meta = {
  title: 'Base/BaseCheckbox',
  component: BaseCheckbox,
  render: (args) => ({
    components: { BaseCheckbox },
    setup: () => ({ args, checked: ref(false) }),
    template: '<BaseCheckbox v-bind="args" v-model="checked">Lembrar de mim neste dispositivo</BaseCheckbox>',
  }),
} satisfies Meta<typeof BaseCheckbox>

export default meta
type Story = StoryObj<typeof meta>

export const Default: Story = {}
export const Checked: Story = {
  render: (args) => ({
    components: { BaseCheckbox },
    setup: () => ({ args, checked: ref(true) }),
    template: '<BaseCheckbox v-bind="args" v-model="checked">Lembrar de mim neste dispositivo</BaseCheckbox>',
  }),
}
export const WithLinks: Story = {
  args: { error: 'Aceite os termos para concluir o cadastro.' },
  render: (args) => ({
    components: { BaseCheckbox, BaseLink },
    setup: () => ({ args, checked: ref(false) }),
    template: `
      <BaseCheckbox v-bind="args" v-model="checked">
        Eu aceito expressamente os <BaseLink href="#termos" variant="inline">Termos de uso</BaseLink>
        e a <BaseLink href="#privacidade" variant="inline">Política de privacidade</BaseLink> do RistoApp.
      </BaseCheckbox>`,
  }),
}
export const Disabled: Story = { args: { disabled: true } }
