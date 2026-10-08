import { Boxes, ChefHat, Shield, Users } from '@lucide/vue'
import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseStatCard from './BaseStatCard.vue'

const meta = {
  title: 'Base/BaseStatCard',
  component: BaseStatCard,
  args: { label: 'Indicador', value: 8, icon: Users },
} satisfies Meta<typeof BaseStatCard>

export default meta
type Story = StoryObj<typeof meta>

/** The four tones of the Figma indicators (225:114), in a list as the screens build it. */
export const Tones: Story = {
  render: () => ({
    components: { BaseStatCard },
    setup: () => ({ Users, Shield, Boxes, ChefHat }),
    template: `
      <ul class="grid w-[960px] grid-cols-4 gap-4">
        <li><BaseStatCard label="Total" :value="8" :icon="Users" tone="neutral" /></li>
        <li><BaseStatCard label="Tom brand" :value="2" :icon="Shield" tone="brand" /></li>
        <li><BaseStatCard label="Tom violet" :value="3" :icon="Boxes" tone="violet" /></li>
        <li><BaseStatCard label="Tom amber" :value="1234" :icon="ChefHat" tone="amber" /></li>
      </ul>`,
  }),
}

export const Loading: Story = { args: { loading: true } }

/** Toggle variant (UI-05): the "Abaixo do mínimo" card that filters the list. */
export const Interactive: Story = {
  args: { label: 'Abaixo do mínimo', value: 12, tone: 'amber', interactive: true, pressed: false },
}
export const InteractivePressed: Story = {
  args: { label: 'Abaixo do mínimo', value: 12, tone: 'amber', interactive: true, pressed: true },
}
export const InteractiveLoading: Story = {
  args: { label: 'Abaixo do mínimo', value: 12, tone: 'amber', interactive: true, loading: true },
}
