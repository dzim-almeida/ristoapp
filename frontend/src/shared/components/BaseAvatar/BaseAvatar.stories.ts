import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseAvatar from './BaseAvatar.vue'

const meta = {
  title: 'Base/BaseAvatar',
  component: BaseAvatar,
  args: { name: 'Carlos André' },
  argTypes: {
    size: { control: 'inline-radio', options: ['sm', 'md'] },
    tone: { control: 'inline-radio', options: ['neutral', 'brand'] },
  },
} satisfies Meta<typeof BaseAvatar>

export default meta
type Story = StoryObj<typeof meta>

export const Initials: Story = {}
export const WithoutName: Story = { args: { name: undefined } }
/** User card of the sidebar (Figma): 40 px, white ring, over the sidebar background. */
export const SidebarCard: Story = {
  args: { ring: true },
  decorators: [() => ({ template: '<div class="rounded-2xl bg-sidebar p-4"><story /></div>' })],
}
/** Header avatar (Figma): 32 px, red, red-100 ring, user icon. */
export const Header: Story = { args: { name: undefined, size: 'sm', tone: 'brand', ring: true } }
export const Sizes: Story = {
  render: () => ({
    components: { BaseAvatar },
    template: `
      <div class="flex items-center gap-4">
        <BaseAvatar name="Maria da Silva" size="sm" />
        <BaseAvatar name="Maria da Silva" />
        <BaseAvatar name="Ágata Luz" tone="brand" />
      </div>`,
  }),
}
