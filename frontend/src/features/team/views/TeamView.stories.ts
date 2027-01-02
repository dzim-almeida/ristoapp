import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { teamKeys } from '../constants'
import type { Paginated, TeamMember } from '../types'
import TeamView from './TeamView.vue'

const ME = '3fa85f64-5717-4562-b3fc-2c963f66afa6'

// Sample data shaped like the Figma list (225:2), with the three statuses and a long name
const MEMBERS: TeamMember[] = [
  { id: '00000000-0000-4000-8000-000000000001', user_id: ME, name: 'Carlos André Silveira', email: 'carlos@ristoapp.com', phone: '11987654321', role: 'admin', status: 'active', joined_at: '2023-01-10T12:00:00Z', is_owner: true },
  { id: '00000000-0000-4000-8000-000000000002', user_id: '10000000-0000-4000-8000-000000000002', name: 'Beatriz Helena Lima', email: 'beatriz.lima@ristoapp.com', phone: null, role: 'admin', status: 'active', joined_at: '2024-06-15T12:00:00Z', is_owner: false },
  { id: '00000000-0000-4000-8000-000000000003', user_id: '10000000-0000-4000-8000-000000000003', name: 'Marcos Silva', email: 'marcos.silva@ristoapp.com', phone: null, role: 'stockist', status: 'active', joined_at: '2024-08-20T12:00:00Z', is_owner: false },
  { id: '00000000-0000-4000-8000-000000000004', user_id: '10000000-0000-4000-8000-000000000004', name: 'Mariana Costa', email: 'mariana.c@ristoapp.com', phone: null, role: 'cook', status: 'active', joined_at: '2024-11-05T12:00:00Z', is_owner: false },
  { id: '00000000-0000-4000-8000-000000000005', user_id: '10000000-0000-4000-8000-000000000005', name: 'Fernanda Santos', email: 'fernanda.santos@exemplo.com', phone: null, role: 'cook', status: 'pending', joined_at: '2025-01-12T12:00:00Z', is_owner: false },
  { id: '00000000-0000-4000-8000-000000000006', user_id: '10000000-0000-4000-8000-000000000006', name: 'Gabriel Toledo de Albuquerque Cavalcanti', email: 'gabriel.t@ristoapp.com', phone: null, role: 'stockist', status: 'inactive', joined_at: '2024-02-14T12:00:00Z', is_owner: false },
]

/** A query client already holding the data: the story never calls the API. */
function filledClient(members: TeamMember[]): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  const page: Paginated<TeamMember> = {
    data: members,
    meta: { page: 1, page_size: 20, total_items: members.length, total_pages: 1 },
  }
  client.setQueryData(teamKeys.members({ search: '', role: null, status: null, page: 1 }), page)
  client.setQueryData(teamKeys.summary, { total: 5, admin: 2, stockist: 1, cook: 2 })
  return client
}

/** The table compares the rows with the signed-in user ("Você"). */
function withSession(): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: ME, name: 'Carlos André', email: 'carlos@ristoapp.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin', is_owner: true },
  })
}

const meta = {
  title: 'Team/TeamView',
  component: TeamView,
  parameters: {
    layout: 'padded',
    // Menus and dialogs are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof TeamView>

export default meta
type Story = StoryObj<typeof meta>

function screen(members: TeamMember[]): Story {
  return {
    decorators: [
      () => {
        withSession()
        return {
          components: { BaseTooltipProvider },
          setup: () => {
            // "Adicionar Membro" links to the registration: the Storybook router needs the route
            const router = useRouter()
            if (!router.hasRoute('equipe-novo')) {
              router.addRoute({ path: '/configuracoes/equipe/novo', name: 'equipe-novo', component: { render: () => null } })
            }
            return {}
          },
          provide: { [VUE_QUERY_CLIENT]: filledClient(members) },
          template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

export const Default = screen(MEMBERS)
export const OnlyTheAdmin = screen(MEMBERS.slice(0, 1))
