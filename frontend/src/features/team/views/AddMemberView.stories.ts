import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { teamKeys } from '../constants'
import AddMemberView from './AddMemberView.vue'

/** "Voltar para Equipe" and "Cancelar" go to the list: the Storybook router needs the route. */
function useTeamRoute(): void {
  const router = useRouter()
  if (!router.hasRoute('equipe')) {
    router.addRoute({ path: '/configuracoes/equipe', name: 'equipe', component: { render: () => null } })
  }
}

const meta = {
  title: 'Team/AddMemberView',
  component: AddMemberView,
  parameters: {
    layout: 'padded',
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
  decorators: [
    () => {
      const pinia = createPinia()
      setActivePinia(pinia)
      useAuthStore(pinia).setSession({
        access_token: 'story',
        token_type: 'bearer',
        user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos@ristoapp.com' },
        company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin', is_owner: true },
      })
      // The e-mail typed in the story is answered from the cache: the story never calls the API
      const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
      client.setQueryData(teamKeys.emailCheck('fernanda.santos@exemplo.com'), 'available')
      client.setQueryData(teamKeys.emailCheck('marcos.silva@ristoapp.com'), 'already_member')
      return {
        components: { BaseTooltipProvider },
        setup: () => {
          useTeamRoute()
          return {}
        },
        provide: { [VUE_QUERY_CLIENT]: client },
        template: '<BaseTooltipProvider><div class="bg-app-background p-8"><story /></div></BaseTooltipProvider>',
      }
    },
  ],
} satisfies Meta<typeof AddMemberView>

export default meta
type Story = StoryObj<typeof meta>

/** Type "fernanda.santos@exemplo.com" (eligible) or "marcos.silva@ristoapp.com" (already in the team). */
export const Default: Story = {}
