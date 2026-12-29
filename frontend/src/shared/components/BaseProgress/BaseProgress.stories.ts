import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseProgress from './BaseProgress.vue'

const meta = {
  title: 'Base/BaseProgress',
  component: BaseProgress,
  args: { value: 6, max: 15, label: 'Progresso da contagem: 6 de 15 insumos' },
  argTypes: {
    tone: { control: 'inline-radio', options: ['brand', 'success', 'amber', 'danger'] },
    size: { control: 'inline-radio', options: ['sm', 'md'] },
  },
  render: (args) => ({
    components: { BaseProgress },
    setup: () => ({ args }),
    template: '<div style="width: 480px"><BaseProgress v-bind="args" /></div>',
  }),
} satisfies Meta<typeof BaseProgress>

export default meta
type Story = StoryObj<typeof meta>

export const Default: Story = {}
export const Small: Story = { args: { value: 4, max: 6, size: 'sm', label: 'Bebidas do Salão: 4 de 6 insumos' } }
export const Success: Story = { args: { value: 15, max: 15, tone: 'success', label: 'Contagem completa' } }
export const Amber: Story = { args: { value: 3, max: 10, tone: 'amber', label: 'Itens movimentados' } }
export const Danger: Story = { args: { value: 2, max: 10, tone: 'danger', label: 'Itens divergentes' } }
export const Empty: Story = { args: { value: 0, max: 0, label: 'Nenhum insumo' } }
