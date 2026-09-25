import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BrandLogo from './BrandLogo.vue'

const meta = {
  title: 'Base/BrandLogo',
  component: BrandLogo,
  argTypes: {
    variant: { control: 'inline-radio', options: ['default', 'on-dark'] },
    size: { control: 'inline-radio', options: ['sm', 'md', 'lg'] },
  },
} satisfies Meta<typeof BrandLogo>

export default meta
type Story = StoryObj<typeof meta>

export const Default: Story = {}
export const Large: Story = { args: { size: 'lg' } }
export const OnDark: Story = {
  args: { variant: 'on-dark' },
  decorators: [() => ({ template: '<div class="rounded-xl bg-slate-950 p-6"><story /></div>' })],
}
