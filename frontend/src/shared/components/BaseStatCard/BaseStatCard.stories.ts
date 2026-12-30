import { ArrowDownLeft, Boxes, ChefHat, Shield, Users } from '@lucide/vue'
import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseStatCard from './BaseStatCard.vue'

const meta = {
  title: 'Base/BaseStatCard',
  component: BaseStatCard,
  args: { label: 'Indicador', value: 8, icon: Users },
} satisfies Meta<typeof BaseStatCard>

export default meta
type Story = StoryObj<typeof meta>

/** The tones of the indicators, in a list as the screens build it (Figma 317:1255, UI-07 §6.4). */
export const Tones: Story = {
  render: () => ({
    components: { BaseStatCard },
    setup: () => ({ Users, Shield, Boxes, ChefHat, ArrowDownLeft }),
    template: `
      <ul class="grid w-[1200px] grid-cols-5 gap-4">
        <li><BaseStatCard label="Total de entradas" value="R$ 1.500,00" :icon="ArrowDownLeft" tone="success" /></li>
        <li><BaseStatCard label="Total" :value="8" :icon="Users" tone="neutral" /></li>
        <li><BaseStatCard label="Tom brand" :value="2" :icon="Shield" tone="brand" /></li>
        <li><BaseStatCard label="Tom violet" :value="3" :icon="Boxes" tone="violet" /></li>
        <li><BaseStatCard label="Tom amber" :value="1234" :icon="ChefHat" tone="amber" /></li>
      </ul>`,
  }),
}

export const Loading: Story = { args: { loading: true } }

export const WithSuffix: Story = { args: { label: 'Custo médio', value: 'R$ 89,90', suffix: '/ kg' } }

/** A line under the value, as the sales cards (Sales 10, Figma 640:2). */
export const WithCaption: Story = { args: { label: 'Lançamentos no mês', value: 6, caption: 'Último: 03/11 a 09/11', tone: 'success' } }

/** A caption with its own color and icon, through the slot ("contado há…", I02). */
export const WithCaptionSlot: Story = {
  args: { label: 'Saldo atual', value: '12 kg' },
  render: (args) => ({
    components: { BaseStatCard },
    setup: () => ({ args }),
    template: '<div style="width: 280px"><BaseStatCard v-bind="args"><template #caption><span class="text-amber">contado há 9 dias</span></template></BaseStatCard></div>',
  }),
}

/** Two by two on a phone (below 640 px): no icon, and the texts wrap. From 640 px on it is the card above. */
export const Compact: Story = {
  render: () => ({
    components: { BaseStatCard },
    setup: () => ({ Users, Shield }),
    template: `
      <ul class="grid grid-cols-2 gap-3">
        <li><BaseStatCard label="Já cadastradas" :value="3" caption="Serão ignoradas" :icon="Users" compact /></li>
        <li><BaseStatCard label="Com erro" :value="2" caption="Não entram: corrija no Excel" :icon="Shield" tone="brand" compact /></li>
      </ul>`,
  }),
}
