// Context of the settings stories: a session and a query client already holding the data,
// so the stories never call the API (Settings 05)
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { provide } from 'vue'

import { useAuthStore } from '@/features/auth/store'

import { settingsKeys } from '../constants'
import type { Company, HistoryItem, Page, Parameters } from '../types'

export interface StoryDevice {
  id: string
  name: string
  status: 'active' | 'pending' | 'revoked'
}

export const STORY_COMPANY: Company = {
  corporate_name: 'La Piazza Restaurante Ltda.',
  trade_name: 'La Piazza',
  display_name: 'La Piazza',
  cnpj: '12345678000190',
  phone: '8835812525',
  address: { zip_code: '63500000', street: 'Rua Floriano Peixoto', number: '120', complement: null, district: 'Centro', city: 'Iguatu', state: 'CE' },
}

export const STORY_PARAMETERS: Parameters = {
  confirmed: false,
  effective_from: null,
  cmv_profitable_below: '28.00',
  cmv_alert_above: '35.00',
  margin_critical_below: '20.00',
  margin_target_above: '40.00',
  default_markup: '2.80',
  critical_stock_percent: 50,
  expiring_soon_hours: 24,
}

export const STORY_HISTORY: Page<HistoryItem> = {
  items: [
    {
      id: '1b4e28ba-2fa1-41d2-883f-0016d3cca427',
      changed_at: '2026-12-02T17:30:00Z',
      changed_by_name: 'Carlos André',
      reason: 'Reajuste de fornecedores em dezembro',
      changes: [
        { field: 'cmv_alert_above', previous: '35.00', new: '33.50' },
        { field: 'default_markup', previous: '2.80', new: '3.00' },
      ],
    },
    { id: '2c5f39cb-3ab2-42e3-994a-1127e4ddb538', changed_at: '2026-11-20T12:00:00Z', changed_by_name: 'Carlos André', reason: null, changes: [] },
  ],
  page: 1,
  totalPages: 1,
  totalItems: 2,
}

/** Call in the setup of a story's render. */
export function provideSettingsContext({
  company = STORY_COMPANY,
  parameters = STORY_PARAMETERS,
  device = null as StoryDevice | null,
}: { company?: Company; parameters?: Parameters; device?: StoryDevice | null } = {}): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'La Piazza', role: 'admin' },
  })
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(settingsKeys.preferences(), { theme: 'light' })
  client.setQueryData(settingsKeys.company(), company)
  client.setQueryData(settingsKeys.parameters(), parameters)
  client.setQueryData(settingsKeys.history('parameters', 1), STORY_HISTORY)
  client.setQueryData(settingsKeys.history('company', 1), { ...STORY_HISTORY, items: [] })
  // A paired device comes from the cache; without one, the story's request fails: not paired
  if (device) client.setQueryData(settingsKeys.device(), device)
  provide(VUE_QUERY_CLIENT, client)
}
