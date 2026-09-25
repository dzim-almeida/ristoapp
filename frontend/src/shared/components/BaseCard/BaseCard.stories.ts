import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseCard from './BaseCard.vue'

const meta = {
  title: 'Base/BaseCard',
  component: BaseCard,
  decorators: [() => ({ template: '<div style="width: 420px"><story /></div>' })],
  render: (args) => ({
    components: { BaseCard },
    setup: () => ({ args }),
    template: `
      <BaseCard v-bind="args">
        <template #header>
          <h2 class="text-base font-bold">Título do cartão</h2>
          <p class="text-sm text-text-muted">Texto de apoio do cabeçalho.</p>
        </template>
        <p class="text-sm text-text-body">Conteúdo do cartão.</p>
        <template #footer><p class="text-sm text-text-muted">Rodapé opcional.</p></template>
      </BaseCard>`,
  }),
} satisfies Meta<typeof BaseCard>

export default meta
type Story = StoryObj<typeof meta>

export const Medium: Story = {}
export const Large: Story = { args: { size: 'lg' } }
