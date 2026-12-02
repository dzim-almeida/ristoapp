import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { useRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import NotificationCenterView from './NotificationCenterView.vue'
import { provideSettingsContext } from './settings-story-context'

const empty = { render: () => null }

/** Central de Notificações (Settings 06 §4.2); compare with the Figma frames 1434:6977 and 1434:4193. */
const meta = {
  title: 'Settings/NotificationCenterView',
  parameters: { layout: 'padded' },
  args: { notifications: true },
  render: (args) => ({
    components: { NotificationCenterView, BaseTooltipProvider },
    setup() {
      // The button "Preferências de notificação" links to its named route
      const router = useRouter()
      if (!router.hasRoute('preferencias-notificacao')) {
        router.addRoute({ path: '/configuracoes/notificacoes', name: 'preferencias-notificacao', component: empty })
      }
      provideSettingsContext({ notifications: args.notifications })
    },
    template: '<BaseTooltipProvider><div style="max-width: 1040px"><NotificationCenterView /></div></BaseTooltipProvider>',
  }),
} satisfies Meta<{ notifications: boolean }>

export default meta
type Story = StoryObj<typeof meta>

/** Two unread (lot expiring, critical stock) and one read (expired lot). */
export const ComNotificacoes: Story = {}

/** Nothing yet: "Nenhuma notificação por aqui", "Marcar todas como lidas" disabled. */
export const Vazia: Story = { args: { notifications: false } }
