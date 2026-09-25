import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseSpinner from './BaseSpinner.vue'

const meta = {
  title: 'Base/BaseSpinner',
  component: BaseSpinner,
  argTypes: { size: { control: 'inline-radio', options: ['sm', 'md', 'lg'] } },
} satisfies Meta<typeof BaseSpinner>

export default meta
type Story = StoryObj<typeof meta>

export const Small: Story = { args: { size: 'sm' } }
export const Medium: Story = { args: { size: 'md' } }
export const Large: Story = { args: { size: 'lg', label: 'Carregando sessão' } }
