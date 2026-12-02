import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { settingsService } from '../service'
import type { NotificationPreferences } from '../types'
import NotificationPreferencesView from './NotificationPreferencesView.vue'
import { mountSettingsPage, unmountSettingsPage } from './settings-test-utils'

const PREFERENCES: NotificationPreferences = [
  { kind: 'stock_critical', enabled: true, mandatory: true },
  { kind: 'lot_expired', enabled: true, mandatory: true },
  { kind: 'stock_low', enabled: true, mandatory: false },
  { kind: 'lot_expiring', enabled: true, mandatory: false },
]

const switches = () => [...document.querySelectorAll<HTMLButtonElement>('[role="switch"]')]
const switchOf = (title: string) => switches().find((item) => item.closest('div')!.textContent!.includes(title))!

afterEach(() => {
  unmountSettingsPage()
  vi.restoreAllMocks()
})

describe('NotificationPreferencesView', () => {
  it('lists the four kinds in order, with the two mandatory ones locked and badged', async () => {
    // Settings 06 case 1
    vi.spyOn(settingsService, 'getNotificationPreferences').mockResolvedValue(PREFERENCES)
    await mountSettingsPage(NotificationPreferencesView)

    const rows = [...document.querySelectorAll('li')].map((row) => row.querySelector('p')!.textContent)
    expect(rows).toEqual(['Lotes próximos ao vencimento', 'Estoque abaixo do mínimo', 'Lotes vencidos', 'Estoque crítico'])
    for (const title of ['Lotes vencidos', 'Estoque crítico']) {
      const locked = switchOf(title)
      expect(locked.getAttribute('aria-checked')).toBe('true')
      expect(locked.getAttribute('aria-disabled')).toBe('true')
      expect(locked.closest('div')!.textContent).toContain('Obrigatório')
    }
    expect(switchOf('Estoque abaixo do mínimo').getAttribute('aria-disabled')).toBeNull()
    expect(document.body.textContent).toContain('Push, e-mail e WhatsApp estão fora do MVP.')
  })

  it('saves a switch at once with only its key', async () => {
    // Settings 06 case 2
    vi.spyOn(settingsService, 'getNotificationPreferences').mockResolvedValue(PREFERENCES)
    const saved = PREFERENCES.map((item) => (item.kind === 'lot_expiring' ? { ...item, enabled: false } : item))
    const update = vi.spyOn(settingsService, 'updateNotificationPreferences').mockResolvedValue(saved)
    await mountSettingsPage(NotificationPreferencesView)

    switchOf('Lotes próximos ao vencimento').click()
    await flushPromises()

    expect(update).toHaveBeenCalledWith({ lot_expiring: false })
    expect(switchOf('Lotes próximos ao vencimento').getAttribute('aria-checked')).toBe('false')
  })

  it('puts the switch back and announces the error when the save fails', async () => {
    // Settings 06 case 2
    vi.spyOn(settingsService, 'getNotificationPreferences').mockResolvedValue(PREFERENCES)
    vi.spyOn(settingsService, 'updateNotificationPreferences').mockRejectedValue(new Error('offline'))
    await mountSettingsPage(NotificationPreferencesView)

    switchOf('Lotes próximos ao vencimento').click()
    await flushPromises()

    expect(switchOf('Lotes próximos ao vencimento').getAttribute('aria-checked')).toBe('true')
    expect(document.querySelector('[role="alert"]')?.textContent).toContain('Não foi possível salvar a preferência. Tente de novo.')
  })

  it('never sends a mandatory kind', async () => {
    vi.spyOn(settingsService, 'getNotificationPreferences').mockResolvedValue(PREFERENCES)
    const update = vi.spyOn(settingsService, 'updateNotificationPreferences')
    await mountSettingsPage(NotificationPreferencesView)

    switchOf('Estoque crítico').click()
    await flushPromises()

    expect(update).not.toHaveBeenCalled()
    expect(switchOf('Estoque crítico').getAttribute('aria-checked')).toBe('true')
  })
})
