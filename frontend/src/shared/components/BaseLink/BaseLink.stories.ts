import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseLink from './BaseLink.vue'

const meta = {
  title: 'Base/BaseLink',
  component: BaseLink,
  args: { to: '/cadastro' },
  render: (args) => ({
    components: { BaseLink },
    setup: () => ({ args }),
    template: '<BaseLink v-bind="args">Cadastre seu restaurante</BaseLink>',
  }),
} satisfies Meta<typeof BaseLink>

export default meta
type Story = StoryObj<typeof meta>

export const Primary: Story = {}
export const Small: Story = { args: { size: 'sm' } }
export const Muted: Story = {
  args: { href: 'https://suporte.exemplo.com', to: undefined, variant: 'muted', size: 'sm' },
  render: (args) => ({
    components: { BaseLink },
    setup: () => ({ args }),
    template: '<BaseLink v-bind="args">Fale com o suporte</BaseLink>',
  }),
}
export const InlineInText: Story = {
  render: () => ({
    components: { BaseLink },
    template:
      '<p class="text-sm text-text-body">Leia os <BaseLink href="#termos" variant="inline">Termos de uso</BaseLink> antes de continuar.</p>',
  }),
}
