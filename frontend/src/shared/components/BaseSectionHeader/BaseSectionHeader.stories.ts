import { Store, User } from '@lucide/vue'
import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseBadge from '../BaseBadge/BaseBadge.vue'
import BaseSectionHeader from './BaseSectionHeader.vue'

const meta = {
  title: 'Base/BaseSectionHeader',
  component: BaseSectionHeader,
  decorators: [() => ({ template: '<div style="width: 520px"><story /></div>' })],
  args: {
    title: 'Dados do responsável',
    description: 'Credenciais para login do administrador principal',
    icon: User,
  },
} satisfies Meta<typeof BaseSectionHeader>

export default meta
type Story = StoryObj<typeof meta>

export const Default: Story = {}
export const WithAside: Story = {
  args: { title: 'Dados da empresa', description: 'Identificação jurídica e comercial da operação', icon: Store },
  render: (args) => ({
    components: { BaseSectionHeader, BaseBadge },
    setup: () => ({ args }),
    template:
      '<BaseSectionHeader v-bind="args"><template #aside><BaseBadge shape="pill">Fiscal</BaseBadge></template></BaseSectionHeader>',
  }),
}
export const WithoutIcon: Story = { args: { icon: undefined, as: 'h3' } }
