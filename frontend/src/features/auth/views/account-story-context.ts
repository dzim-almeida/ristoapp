// Context of the Minha Conta stories: a session and a query client already holding the data,
// so the stories never call the API (Auth 23)
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { provide } from 'vue'

import { accountKeys } from '../constants'
import { useAuthStore } from '../store'
import type { MyAccount, MySession, Role } from '../types'

export const STORY_ACCOUNT: MyAccount = {
  id: '3fa85f64-5717-4562-b3fc-2c963f66afa6',
  name: 'Carlos André Silveira',
  email: 'carlos@ristoapp.com.br',
  phone: '11987654321',
  role: 'admin',
  joined_at: '2023-01-10T12:00:00Z',
  company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', display_name: 'La Piazza' },
  terms: { version: '2026-09', accepted_at: '2026-09-15T17:02:00Z' },
}

const hoursAgo = (hours: number) => new Date(Date.now() - hours * 3_600_000).toISOString()

export const STORY_SESSIONS: MySession[] = [
  { id: '1b4e28ba-2fa1-41d2-883f-0016d3cca427', device_label: 'Chrome · Windows', last_activity_at: hoursAgo(0), expires_at: hoursAgo(-168), is_current: true },
  { id: '2c5f39cb-3ab2-42e3-994a-1127e4ddb538', device_label: 'Chrome · Tablet da cozinha', last_activity_at: hoursAgo(3), expires_at: hoursAgo(-160), is_current: false },
  { id: '3d6a40dc-4bc3-43f4-a55b-2238f5eec649', device_label: 'Safari · Celular', last_activity_at: hoursAgo(26), expires_at: hoursAgo(-140), is_current: false },
]

/** Call in the setup of a story's render. */
export function provideAccountContext(
  { role = 'admin', account = STORY_ACCOUNT, sessions = STORY_SESSIONS }: { role?: Role; account?: MyAccount; sessions?: MySession[] } = {},
): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: account.id, name: account.name, email: account.email },
    company: { id: account.company.id, trade_name: account.company.display_name, role },
  })
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(accountKeys.me(), { ...account, role })
  client.setQueryData(accountKeys.sessions(), sessions)
  provide(VUE_QUERY_CLIENT, client)
}
