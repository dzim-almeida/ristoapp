import { ShieldCheck, Store, User } from '@lucide/vue'
import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseIconTile from './BaseIconTile.vue'

const meta = {
  title: 'Base/BaseIconTile',
  component: BaseIconTile,
  args: { icon: User },
  argTypes: {
    tone: { control: 'inline-radio', options: ['brand', 'neutral'] },
    size: { control: 'inline-radio', options: ['sm', 'md'] },
  },
} satisfies Meta<typeof BaseIconTile>

export default meta
type Story = StoryObj<typeof meta>

export const Brand: Story = {}
export const BrandSmall: Story = { args: { icon: Store, size: 'sm' } }
export const Neutral: Story = { args: { icon: ShieldCheck, tone: 'neutral' } }
