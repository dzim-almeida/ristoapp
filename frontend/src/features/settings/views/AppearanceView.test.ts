import { afterEach, describe, expect, it, vi } from 'vitest'

import { settingsService } from '../service'
import AppearanceView from './AppearanceView.vue'
import { mountSettingsPage, unmountSettingsPage } from './settings-test-utils'

afterEach(() => {
  unmountSettingsPage()
  vi.restoreAllMocks()
})

describe('AppearanceView', () => {
  it('has Light selected and Dark and System disabled, "Em breve"', async () => {
    // Settings 05 case 1
    vi.spyOn(settingsService, 'getPreferences').mockResolvedValue({ theme: 'dark' })
    await mountSettingsPage(AppearanceView)

    const options = [...document.querySelectorAll<HTMLElement>('[role="radio"]')]
    expect(options.map((option) => option.textContent?.includes('Light') ? 'light' : option.textContent?.includes('Dark') ? 'dark' : 'system')).toEqual(['light', 'dark', 'system'])
    expect(options[0]!.getAttribute('aria-checked')).toBe('true')
    for (const option of options.slice(1)) {
      expect(option.getAttribute('aria-disabled') ?? option.getAttribute('data-disabled')).not.toBeNull()
      expect(option.textContent).toContain('Em breve')
    }
  })
})
