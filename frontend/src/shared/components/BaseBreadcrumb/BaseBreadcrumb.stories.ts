import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseBreadcrumb from './BaseBreadcrumb.vue'

const meta = {
  title: 'Base/BaseBreadcrumb',
  component: BaseBreadcrumb,
  parameters: { layout: 'padded' },
  args: { items: [{ label: 'Início', to: '/' }, { label: 'Configurações' }] },
} satisfies Meta<typeof BaseBreadcrumb>

export default meta
type Story = StoryObj<typeof meta>

/** On the dashboard, only "Início" (UI-03 §10.8). */
export const OneLevel: Story = { args: { items: [{ label: 'Início' }] } }
/** As in the Figma header. */
export const TwoLevels: Story = {}
export const ThreeLevels: Story = {
  args: { items: [{ label: 'Início', to: '/' }, { label: 'Estoque', to: '/login' }, { label: 'Item' }] },
}
export const LongName: Story = {
  args: {
    items: [
      { label: 'Início', to: '/' },
      { label: 'Farinha de trigo tipo 00 italiana para massas frescas, pacote de 25 kg' },
    ],
  },
  decorators: [() => ({ template: '<div class="w-80"><story /></div>' })],
}
/** Below 640 px only the current page shows (resize the viewport to see it). */
export const Compact: Story = {
  args: { compact: true, items: [{ label: 'Início', to: '/' }, { label: 'Configurações' }] },
}
