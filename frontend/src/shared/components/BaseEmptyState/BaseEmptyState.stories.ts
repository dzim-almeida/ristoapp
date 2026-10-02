import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ArrowLeft, Box } from '@lucide/vue'

import BaseButton from '../BaseButton/BaseButton.vue'
import BaseEmptyState from './BaseEmptyState.vue'

const meta = {
  title: 'Base/BaseEmptyState',
  component: BaseEmptyState,
  parameters: { layout: 'padded' },
  args: { title: 'Nenhum item cadastrado', description: 'Os itens do estoque aparecem aqui depois de cadastrados.' },
} satisfies Meta<typeof BaseEmptyState>

export default meta
type Story = StoryObj<typeof meta>

export const Default: Story = {}
export const WithIcon: Story = { args: { icon: Box } }
export const WithActions: Story = {
  render: (args) => ({
    components: { BaseEmptyState, BaseButton },
    setup: () => ({ args, ArrowLeft, Box }),
    template: `
      <BaseEmptyState v-bind="args" :icon="Box">
        <template #actions>
          <BaseButton variant="secondary" :leading-icon="ArrowLeft">Voltar ao Painel</BaseButton>
        </template>
      </BaseEmptyState>`,
  }),
}
/** The whole page (module under construction): the title is the page h1. */
export const AsPage: Story = {
  args: {
    as: 'h1',
    icon: Box,
    title: 'Estoque em desenvolvimento',
    description: 'Este módulo ainda está sendo construído. Quando estiver pronto, ele aparecerá aqui automaticamente.',
  },
}
