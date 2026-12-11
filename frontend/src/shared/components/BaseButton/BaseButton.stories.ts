import { ArrowRight, Plus } from '@lucide/vue'
import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseButton from './BaseButton.vue'

const meta = {
  title: 'Base/BaseButton',
  component: BaseButton,
  args: { variant: 'primary', size: 'md' },
  argTypes: {
    variant: { control: 'inline-radio', options: ['primary', 'secondary', 'ghost', 'dashed'] },
    size: { control: 'inline-radio', options: ['sm', 'md', 'lg'] },
  },
  render: (args) => ({
    components: { BaseButton },
    setup: () => ({ args }),
    template: '<BaseButton v-bind="args">Entrar no sistema</BaseButton>',
  }),
} satisfies Meta<typeof BaseButton>

export default meta
type Story = StoryObj<typeof meta>

export const Primary: Story = { args: { size: 'lg', trailingIcon: ArrowRight } }
export const Secondary: Story = { args: { variant: 'secondary' } }
export const Ghost: Story = { args: { variant: 'ghost', leadingIcon: Plus } }
/** Dashed outline for "add" actions ("Adicionar grupo"), the brand color only on hover (UI 17). */
export const Tracejado: Story = {
  args: { variant: 'dashed', leadingIcon: Plus, block: true },
  decorators: [() => ({ template: '<div style="width: 480px"><story /></div>' })],
}
export const Loading: Story = { args: { size: 'lg', loading: true, trailingIcon: ArrowRight } }
export const LoadingWithoutIcon: Story = { args: { loading: true } }
export const Disabled: Story = { args: { disabled: true } }
export const Block: Story = {
  args: { block: true, size: 'lg', trailingIcon: ArrowRight },
  decorators: [() => ({ template: '<div style="width: 360px"><story /></div>' })],
}
