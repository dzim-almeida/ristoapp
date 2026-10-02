import { ShieldCheck, Store, User } from '@lucide/vue'
import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseIconTile from './BaseIconTile.vue'

const meta = {
  title: 'Base/BaseIconTile',
  component: BaseIconTile,
  args: { icon: User },
  argTypes: {
    tone: { control: 'inline-radio', options: ['brand', 'neutral', 'violet', 'amber'] },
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
