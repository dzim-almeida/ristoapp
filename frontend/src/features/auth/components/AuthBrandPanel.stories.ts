import type { Meta, StoryObj } from '@storybook/vue3-vite'

import AuthBrandPanel from './AuthBrandPanel.vue'

const meta = {
  title: 'Auth/AuthBrandPanel',
  component: AuthBrandPanel,
  parameters: { layout: 'fullscreen' },
  decorators: [() => ({ template: '<div style="width: 640px; height: 1024px"><story /></div>' })],
} satisfies Meta<typeof AuthBrandPanel>

export default meta
type Story = StoryObj<typeof meta>

export const WithoutStats: Story = {}

// Illustrative numbers only: the real panel shows stats after the business confirms them
export const WithStats: Story = {
  args: {
    stats: [
      { value: '+1.200', label: 'Restaurantes ativos' },
      { value: '99.9%', label: 'Sincronização em tempo real' },
    ],
  },
}
