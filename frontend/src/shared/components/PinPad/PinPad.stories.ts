import type { Meta, StoryObj } from '@storybook/vue3-vite'

import PinPad from './PinPad.vue'

const meta = {
  title: 'Base/PinPad',
  component: PinPad,
  decorators: [() => ({ template: '<div style="width: min(420px, calc(100vw - 32px))"><story /></div>' })],
} satisfies Meta<typeof PinPad>

export default meta
type Story = StoryObj<typeof meta>

export const Default: Story = {}
export const Disabled: Story = { args: { disabled: true } }
