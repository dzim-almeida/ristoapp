import type { Meta, StoryObj } from '@storybook/vue3-vite'

import { BaseTooltipProvider } from '@/shared/components'

import NotificationPreferencesView from './NotificationPreferencesView.vue'
import { provideSettingsContext } from './settings-story-context'

/** Configurações › Notificações (Settings 06 §4.1); compare with the Figma frame 1433:3443. */
const meta = {
  title: 'Settings/NotificationPreferencesView',
  parameters: { layout: 'padded' },
  render: () => ({
    components: { NotificationPreferencesView, BaseTooltipProvider },
    setup() {
      provideSettingsContext()
    },
    template: '<BaseTooltipProvider><div style="max-width: 960px"><NotificationPreferencesView /></div></BaseTooltipProvider>',
  }),
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

/** The two optional kinds on, the two mandatory ones locked. */
export const Administrador: Story = {}
