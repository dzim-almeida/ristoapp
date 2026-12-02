import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { http } from '@/shared/api/client'

import { settingsService } from '../service'
import type { AppNotification, Page } from '../types'
import NotificationCenterView from './NotificationCenterView.vue'
import { button, mountSettingsPage, unmountSettingsPage } from './settings-test-utils'

const NOW = new Date(2026, 11, 2, 15, 0)
const at = (day: number, hour: number, minute: number) => new Date(2026, 11, day, hour, minute).toISOString()

const EXPIRING: AppNotification = {
  id: 'a1',
  kind: 'lot_expiring',
  title: 'Lote de molho de tomate próximo ao vencimento',
  detail: 'Lote OP-2026-084',
  due_at: at(3, 8, 40),
  entity: { type: 'lot', id: 'l1' },
  created_at: at(2, 8, 40),
  read_at: null,
}
const CRITICAL: AppNotification = {
  id: 'a2',
  kind: 'stock_critical',
  title: 'Estoque crítico de muçarela',
  detail: 'Saldo de 0,8 kg · Mínimo de 3 kg',
  due_at: null,
  entity: { type: 'item', id: 'i1' },
  created_at: at(2, 7, 55),
  read_at: null,
}
const EXPIRED: AppNotification = {
  id: 'a3',
  kind: 'lot_expired',
  title: 'Lote de massa fresca vencido',
  detail: 'Lote OP-2026-071',
  due_at: at(1, 16, 12),
  entity: { type: 'lot', id: 'l2' },
  created_at: at(1, 16, 12),
  read_at: at(1, 18, 0),
}

const page = (items: AppNotification[]): Page<AppNotification> => ({ items, page: 1, totalPages: items.length ? 1 : 0, totalItems: items.length })
const summary = (total: number, unread: number) => ({ data: { success: true, data: { total, unread, read: total - unread } } })
const items = () => [...document.querySelectorAll('[data-part="notification"]')]

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(NOW)
})

afterEach(() => {
  unmountSettingsPage()
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('NotificationCenterView', () => {
  it('shows the counts of the summary on the filters and keeps the filter in the URL', async () => {
    // Settings 06 case 3
    vi.spyOn(http, 'get').mockResolvedValue(summary(3, 2))
    const list = vi.spyOn(settingsService, 'listNotifications').mockResolvedValue(page([EXPIRING, CRITICAL, EXPIRED]))
    const { router } = await mountSettingsPage(NotificationCenterView, { path: '/notificacoes' })

    const radios = [...document.querySelectorAll('[role="radio"]')].map((radio) => radio.textContent?.trim())
    expect(radios).toEqual(['Todas · 3', 'Não lidas · 2', 'Lidas · 1'])
    expect(list).toHaveBeenCalledWith('all', 1)

    document.querySelectorAll<HTMLButtonElement>('[role="radio"]')[1]!.click()
    await flushPromises()

    expect(router.currentRoute.value.fullPath).toBe('/notificacoes?filtro=nao-lidas')
    expect(list).toHaveBeenLastCalledWith('unread', 1)
  })

  it('opens on the filter of the URL', async () => {
    vi.spyOn(http, 'get').mockResolvedValue(summary(3, 2))
    const list = vi.spyOn(settingsService, 'listNotifications').mockResolvedValue(page([EXPIRED]))
    await mountSettingsPage(NotificationCenterView, { path: '/notificacoes?filtro=lidas' })

    expect(list).toHaveBeenCalledWith('read', 1)
    expect(document.querySelector('[role="radio"][aria-checked="true"]')?.textContent).toContain('Lidas')
  })

  it('writes each item with its badge, the date and the read state', async () => {
    // Settings 06 case 4 and §4.2
    vi.spyOn(http, 'get').mockResolvedValue(summary(3, 2))
    vi.spyOn(settingsService, 'listNotifications').mockResolvedValue(page([EXPIRING, CRITICAL, EXPIRED]))
    await mountSettingsPage(NotificationCenterView, { path: '/notificacoes' })

    const [expiring, critical, expired] = items()
    expect(expiring!.textContent).toContain('Lote OP-2026-084 · Vence amanhã às 08:40')
    expect(expiring!.textContent).toContain('Vence em breve')
    expect(expiring!.textContent).toContain('Não lida')
    expect(expiring!.textContent).toContain('Marcar como lida')
    expect(critical!.textContent).toContain('Saldo de 0,8 kg · Mínimo de 3 kg · Hoje, 07:55')
    expect(critical!.textContent).toContain('Crítico')
    expect(expired!.textContent).toContain('Lote OP-2026-071 · Venceu ontem às 16:12')
    expect(expired!.textContent).toContain('Vencido')
    expect(expired!.textContent).toContain('Lida')
    expect(expired!.textContent).not.toContain('Marcar como lida')
    expect(document.body.textContent).toContain('Notificações lidas e não lidas ficam disponíveis por 90 dias.')
  })

  it('marks one as read and reads the list and the summary again', async () => {
    // Settings 06 case 5
    const get = vi.spyOn(http, 'get').mockResolvedValue(summary(3, 2))
    const list = vi.spyOn(settingsService, 'listNotifications').mockResolvedValue(page([EXPIRING, CRITICAL, EXPIRED]))
    const mark = vi.spyOn(settingsService, 'markNotificationRead').mockResolvedValue({ ...EXPIRING, read_at: at(2, 15, 0) })
    await mountSettingsPage(NotificationCenterView, { path: '/notificacoes' })
    const lists = list.mock.calls.length
    const summaries = get.mock.calls.length

    button('Marcar como lida')!.click()
    await flushPromises()

    expect(mark).toHaveBeenCalledWith('a1')
    expect(list.mock.calls.length).toBeGreaterThan(lists)
    expect(get.mock.calls.length).toBeGreaterThan(summaries)
  })

  it('marks all as read, and disables the button without unread notifications', async () => {
    // Settings 06 case 6
    vi.spyOn(http, 'get').mockResolvedValue(summary(3, 2))
    vi.spyOn(settingsService, 'listNotifications').mockResolvedValue(page([EXPIRING, CRITICAL, EXPIRED]))
    const markAll = vi.spyOn(settingsService, 'markAllNotificationsRead').mockResolvedValue(2)
    await mountSettingsPage(NotificationCenterView, { path: '/notificacoes' })

    button('Marcar todas como lidas')!.click()
    await flushPromises()
    expect(markAll).toHaveBeenCalledOnce()
    unmountSettingsPage()

    vi.spyOn(http, 'get').mockResolvedValue(summary(1, 0))
    await mountSettingsPage(NotificationCenterView, { path: '/notificacoes' })
    expect(button('Marcar todas como lidas')!.disabled || button('Marcar todas como lidas')!.getAttribute('aria-disabled') === 'true').toBe(true)
  })

  it('says "Você está em dia" without unread notifications', async () => {
    // Settings 06 case 7
    vi.spyOn(http, 'get').mockResolvedValue(summary(1, 0))
    vi.spyOn(settingsService, 'listNotifications').mockResolvedValue(page([]))
    await mountSettingsPage(NotificationCenterView, { path: '/notificacoes?filtro=nao-lidas' })

    expect(document.querySelector('h2')?.textContent).toBe('Você está em dia')
    expect(document.body.textContent).toContain('Nenhuma notificação não lida.')
  })

  it('says there is nothing yet on "Todas", and offers to try again when the list fails', async () => {
    vi.spyOn(http, 'get').mockResolvedValue(summary(0, 0))
    vi.spyOn(settingsService, 'listNotifications').mockResolvedValueOnce(page([]))
    await mountSettingsPage(NotificationCenterView, { path: '/notificacoes' })
    expect(document.querySelector('h2')?.textContent).toBe('Nenhuma notificação por aqui')
    unmountSettingsPage()

    vi.spyOn(settingsService, 'listNotifications').mockRejectedValue(new Error('offline'))
    await mountSettingsPage(NotificationCenterView, { path: '/notificacoes' })
    expect(document.querySelector('[role="alert"]')).not.toBeNull()
    expect(button('Tentar de novo')).toBeDefined()
  })

  it('goes back to the last page left when its page empties', async () => {
    vi.spyOn(http, 'get').mockResolvedValue(summary(1, 0))
    vi.spyOn(settingsService, 'listNotifications').mockResolvedValue({ items: [], page: 2, totalPages: 0, totalItems: 0 })
    const { router } = await mountSettingsPage(NotificationCenterView, { path: '/notificacoes?filtro=nao-lidas&pagina=2' })

    expect(router.currentRoute.value.fullPath).toBe('/notificacoes?filtro=nao-lidas')
  })
})
