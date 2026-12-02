import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { computed, provide } from 'vue'
import { useRouter } from 'vue-router'

import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'
import { CURRENT_USER, toCurrentUser } from '@/shared/layout/MainLayout/useCurrentUser'

import { settingsKeys } from '../constants'
import SettingsHomeView from './SettingsHomeView.vue'
import { STORY_COMPANY, STORY_PARAMETERS } from './settings-story-context'

// The pages the cards open, with their roles: the Storybook router does not have them
const PAGES: [string, Role[]?][] = [
  ['meu-perfil'], ['senha-seguranca'], ['sessoes-ativas'], ['termos-privacidade'], ['meu-pin', ['cook']],
  ['aparencia'], ['preferencias-notificacao', ['admin', 'stockist']], ['impressora-dispositivo'],
  ['dados-empresa', ['admin']], ['parametros-operacionais', ['admin']], ['equipe', ['admin']], ['dispositivos', ['admin']],
]

const meta = {
  title: 'Settings/SettingsHomeView',
  parameters: { layout: 'padded', a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
  args: { role: 'admin' },
  render: (args) => ({
    components: { SettingsHomeView, BaseTooltipProvider },
    setup() {
      const router = useRouter()
      for (const [name, roles] of PAGES) {
        if (!router.hasRoute(name)) router.addRoute({ path: `/configuracoes/${name}`, name, component: { render: () => null }, meta: { roles } })
      }
      const user = toCurrentUser({ name: 'Carlos André Silveira', email: 'carlos@ristoapp.com.br' }, args.role, 'La Piazza')
      provide(CURRENT_USER, computed(() => user))
      const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
      client.setQueryData(settingsKeys.home('account'), {
        name: 'Carlos André Silveira',
        email: 'carlos@ristoapp.com.br',
        role: args.role,
        company: { display_name: 'La Piazza' },
        terms: { version: '2026-09', accepted_at: '2026-09-15T17:00:00Z' },
      })
      client.setQueryData(settingsKeys.home('sessions'), [{ id: 'a' }, { id: 'b' }, { id: 'c' }])
      client.setQueryData(settingsKeys.notificationPreferences(), [
        { kind: 'stock_critical', enabled: true, mandatory: true },
        { kind: 'lot_expired', enabled: true, mandatory: true },
        { kind: 'stock_low', enabled: true, mandatory: false },
        { kind: 'lot_expiring', enabled: true, mandatory: false },
      ])
      client.setQueryData(settingsKeys.company(), STORY_COMPANY)
      client.setQueryData(settingsKeys.parameters(), STORY_PARAMETERS)
      client.setQueryData(settingsKeys.home('team'), { total: 6 })
      client.setQueryData(settingsKeys.home('devices'), [{ status: 'active' }, { status: 'active' }, { status: 'pending' }])
      provide(VUE_QUERY_CLIENT, client)
    },
    template: '<BaseTooltipProvider><div style="max-width: 960px"><SettingsHomeView /></div></BaseTooltipProvider>',
  }),
} satisfies Meta<{ role: Role }>

export default meta
type Story = StoryObj<typeof meta>

export const Administrador: Story = {}
export const Estoquista: Story = { args: { role: 'stockist' } }
export const Cozinheiro: Story = { args: { role: 'cook' } }
