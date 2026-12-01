import { KeyRound, SlidersHorizontal } from '@lucide/vue'
import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseNavCard from './BaseNavCard.vue'

const meta = {
  title: 'Base/BaseNavCard',
  component: BaseNavCard,
  decorators: [() => ({ template: '<div style="width: 310px"><story /></div>' })],
  args: {
    to: '/',
    title: 'Senha e Segurança',
    description: 'Troque sua senha e veja como recuperar o acesso.',
    icon: KeyRound,
  },
} satisfies Meta<typeof BaseNavCard>

export default meta
type Story = StoryObj<typeof meta>

export const ComStatus: Story = { args: { status: { text: 'Sessão protegida por senha', tone: 'ok' } } }

export const PedeAtencao: Story = {
  args: {
    title: 'Parâmetros Operacionais',
    description: 'Metas de CMV, markup e alertas de validade.',
    icon: SlidersHorizontal,
    status: { text: 'Confirmação pendente', tone: 'attention' },
  },
}

/** Without a status (e.g. while it loads): the line takes no space. */
export const SemStatus: Story = { args: { status: null } }

/** Cards of a row share the height of the tallest (grid). */
export const EmGrade: Story = {
  decorators: [() => ({ template: '<div style="width: 960px"><story /></div>' })],
  render: (args) => ({
    components: { BaseNavCard },
    setup: () => ({ args, SlidersHorizontal }),
    template: `
      <div class="grid grid-cols-3 gap-4">
        <BaseNavCard v-bind="args" :status="{ text: 'Sessão protegida por senha', tone: 'ok' }" />
        <BaseNavCard v-bind="args" title="Aparência" description="Tema claro, escuro ou do sistema." />
        <BaseNavCard
          v-bind="args"
          title="Parâmetros Operacionais"
          description="Metas de CMV, markup e alertas de validade."
          :icon="SlidersHorizontal"
          :status="{ text: 'Confirmação pendente', tone: 'attention' }"
        />
      </div>`,
  }),
}
