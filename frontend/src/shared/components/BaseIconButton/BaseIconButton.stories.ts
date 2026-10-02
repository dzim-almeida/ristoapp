import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { Bell, Menu } from '@lucide/vue'

import BaseAvatar from '../BaseAvatar/BaseAvatar.vue'
import BaseTooltipProvider from '../BaseTooltip/BaseTooltipProvider.vue'
import BaseIconButton from './BaseIconButton.vue'

const meta = {
  title: 'Base/BaseIconButton',
  component: BaseIconButton,
  // The tooltip needs a provider above it; the MainLayout gives one (UI-03 §10.4)
  decorators: [
    () => ({ components: { BaseTooltipProvider }, template: '<BaseTooltipProvider><story /></BaseTooltipProvider>' }),
  ],
  args: { label: 'Abrir menu', icon: Menu },
} satisfies Meta<typeof BaseIconButton>

export default meta
type Story = StoryObj<typeof meta>

export const Default: Story = {}
/** The bell of the header (UI-03 D8): focusable, with tooltip, does nothing. */
export const Disabled: Story = { args: { label: 'Notificações (em breve)', icon: Bell, disabled: true } }
export const Circle: Story = { args: { shape: 'circle' } }
/** Header avatar as the trigger of the user menu. */
export const WithAvatar: Story = {
  render: () => ({
    components: { BaseAvatar, BaseIconButton },
    template: `
      <BaseIconButton shape="circle" label="Menu do usuário: Carlos André" :tooltip="false">
        <BaseAvatar size="sm" tone="brand" ring />
      </BaseIconButton>`,
  }),
}
