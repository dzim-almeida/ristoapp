import { ShieldCheck, Store, User } from '@lucide/vue'
import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseIconTile from './BaseIconTile.vue'

const meta = {
  title: 'Base/BaseIconTile',
  component: BaseIconTile,
  args: { icon: User },
  argTypes: {
    tone: { control: 'inline-radio', options: ['brand', 'neutral', 'violet', 'amber', 'success', 'info'] },
    look: { control: 'inline-radio', options: ['outline', 'soft', 'solid'] },
    size: { control: 'inline-radio', options: ['sm', 'md'] },
  },
} satisfies Meta<typeof BaseIconTile>

export default meta
type Story = StoryObj<typeof meta>

export const Brand: Story = {}
export const BrandSmall: Story = { args: { icon: Store, size: 'sm' } }
export const Neutral: Story = { args: { icon: ShieldCheck, tone: 'neutral' } }
// UI-04: tones of the team indicators and role options
export const Violet: Story = { args: { icon: ShieldCheck, tone: 'violet' } }
export const Amber: Story = { args: { icon: Store, tone: 'amber' } }

/** The three looks in the six tones (UI-07 §6.3, UI 22): outline is today's tile. */
export const Looks: Story = {
  render: () => ({
    components: { BaseIconTile },
    setup: () => ({
      Store,
      looks: ['outline', 'soft', 'solid'] as const,
      tones: ['brand', 'neutral', 'violet', 'amber', 'success', 'info'] as const,
    }),
    template: `
      <div class="flex flex-col gap-3">
        <div v-for="look in looks" :key="look" class="flex gap-3">
          <BaseIconTile v-for="tone in tones" :key="tone" :icon="Store" :tone="tone" :look="look" size="sm" />
        </div>
      </div>`,
  }),
}
