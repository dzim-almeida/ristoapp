import type { Meta, StoryObj } from '@storybook/vue3-vite'

import PasswordStrengthMeter from './PasswordStrengthMeter.vue'

const meta = {
  title: 'Auth/PasswordStrengthMeter',
  component: PasswordStrengthMeter,
  decorators: [() => ({ template: '<div style="width: 606px"><story /></div>' })],
} satisfies Meta<typeof PasswordStrengthMeter>

export default meta
type Story = StoryObj<typeof meta>

export const Empty: Story = { args: { password: '' } }
export const Weak: Story = { args: { password: 'senha123' } }
export const Fair: Story = { args: { password: 'mesaazul42' } }
export const Strong: Story = { args: { password: 'Mesaazul42' } }
export const VeryStrong: Story = { args: { password: 'prato de sopa quente no inverno' } }
export const WithPersonalData: Story = {
  args: { password: 'Carlos-2026-!', context: ['Carlos'] },
}
