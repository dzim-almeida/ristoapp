import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseRouteTabs from './BaseRouteTabs.vue'

const meta = {
  title: 'Base/BaseRouteTabs',
  component: BaseRouteTabs,
  decorators: [() => ({ template: '<div style="max-width: 960px"><story /></div>' })],
  args: {
    label: 'Páginas de Minha Conta',
    tabs: [
      { label: 'Meu Perfil', to: '/', active: true },
      { label: 'Senha e Segurança', to: '/', active: false },
      { label: 'Sessões Ativas', to: '/', active: false },
      { label: 'Termos e Privacidade', to: '/', active: false },
    ],
  },
} satisfies Meta<typeof BaseRouteTabs>

export default meta
type Story = StoryObj<typeof meta>

export const VariasAbas: Story = {}

/** One tab: nothing is rendered (decision 3). */
export const UmaAba: Story = { args: { tabs: [{ label: 'Aparência', to: '/', active: true }] } }

/** Narrow screen: the bar scrolls sideways. */
export const Estreita: Story = { decorators: [() => ({ template: '<div style="width: 320px"><story /></div>' })] }
