// Context of the settings stories: a session and a query client already holding the data,
// so the stories never call the API (Settings 05)
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { computed, provide } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { CURRENT_USER, toCurrentUser } from '@/shared/layout/MainLayout/useCurrentUser'
import { NOTIFICATION_SUMMARY_KEY } from '@/shared/layout/MainLayout/useUnreadNotifications'

import { settingsKeys } from '../constants'
import type { AppNotification, Company, HistoryItem, NotificationPreferences, Page, Parameters } from '../types'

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

export const STORY_NOTIFICATION_PREFERENCES: NotificationPreferences = [
  { kind: 'stock_critical', enabled: true, mandatory: true },
  { kind: 'lot_expired', enabled: true, mandatory: true },
  { kind: 'stock_low', enabled: true, mandatory: false },
  { kind: 'lot_expiring', enabled: true, mandatory: false },
]

/** Dates around today, so "amanhã" and "Hoje" read as in the Figma (frame 1434:6977). */
function storyNotifications(): AppNotification[] {
  const today = (days: number, hour: number, minute: number) => {
    const date = new Date()
    date.setDate(date.getDate() + days)
    date.setHours(hour, minute, 0, 0)
    return date.toISOString()
  }
  return [
    {
      id: 'b1d6f4c2-6a51-4f0e-9a4e-2f1e8c7d0a11',
      kind: 'lot_expiring',
      title: 'Lote de molho de tomate próximo ao vencimento',
      detail: 'Lote OP-2026-084',
      due_at: today(1, 8, 40),
      entity: { type: 'lot', id: 'c0b8e7a2-1f3d-4e5a-8b9c-0d1e2f3a4b5c' },
      created_at: today(0, 8, 40),
      read_at: null,
    },
    {
      id: 'b1d6f4c2-6a51-4f0e-9a4e-2f1e8c7d0a12',
      kind: 'stock_critical',
      title: 'Estoque crítico de muçarela',
      detail: 'Saldo de 0,8 kg · Mínimo de 3 kg',
      due_at: null,
      entity: { type: 'item', id: 'c0b8e7a2-1f3d-4e5a-8b9c-0d1e2f3a4b5d' },
      created_at: today(0, 7, 55),
      read_at: null,
    },
    {
      id: 'b1d6f4c2-6a51-4f0e-9a4e-2f1e8c7d0a13',
      kind: 'lot_expired',
      title: 'Lote de massa fresca vencido',
      detail: 'Lote OP-2026-071',
      due_at: today(-1, 16, 12),
      entity: { type: 'lot', id: 'c0b8e7a2-1f3d-4e5a-8b9c-0d1e2f3a4b5e' },
      created_at: today(-1, 16, 12),
      read_at: today(-1, 18, 0),
    },
  ]
}

const asPage = (items: AppNotification[]): Page<AppNotification> => ({ items, page: 1, totalPages: items.length ? 1 : 0, totalItems: items.length })

/** Call in the setup of a story's render. */
export function provideSettingsContext({
  company = STORY_COMPANY,
  parameters = STORY_PARAMETERS,
  device = null as StoryDevice | null,
  notifications = true,
}: { company?: Company; parameters?: Parameters; device?: StoryDevice | null; notifications?: boolean } = {}): void {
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
  // Notifications (Settings 06): the three of the Figma, or none at all
  const items = notifications ? storyNotifications() : []
  const unread = items.filter((item) => item.read_at === null)
  client.setQueryData(settingsKeys.notificationPreferences(), STORY_NOTIFICATION_PREFERENCES)
  client.setQueryData(settingsKeys.notificationList('all', 1), asPage(items))
  client.setQueryData(settingsKeys.notificationList('unread', 1), asPage(unread))
  client.setQueryData(settingsKeys.notificationList('read', 1), asPage(items.filter((item) => item.read_at !== null)))
  client.setQueryData(NOTIFICATION_SUMMARY_KEY, { total: items.length, unread: unread.length, read: items.length - unread.length })
  provide(VUE_QUERY_CLIENT, client)
  // The bell summary is read for the role of the session, as main.ts provides it
  provide(CURRENT_USER, computed(() => toCurrentUser({ name: 'Carlos André', email: 'carlos@ristoapp.com.br' }, 'admin', 'La Piazza')))
}
