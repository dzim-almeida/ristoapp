import { afterEach, describe, expect, it, vi } from 'vitest'
import { effectScope } from 'vue'

import { PHONE_QUERY, TABLET_QUERY, usePhone, useTablet } from './useScreen'

afterEach(() => vi.unstubAllGlobals())

describe('useScreen', () => {
  it('is the desktop without matchMedia', () => {
    // case 5
    vi.stubGlobal('matchMedia', undefined)

    expect(usePhone().value).toBe(false)
    expect(useTablet().value).toBe(false)
  })

  it('reads the query at creation and follows its change', () => {
    // case 6
    let listener: ((event: { matches: boolean }) => void) | null = null
    const removeEventListener = vi.fn()
    const matchMedia = vi.fn((query: string) => ({
      matches: query === PHONE_QUERY,
      addEventListener: (_: string, callback: (event: { matches: boolean }) => void) => {
        if (query === PHONE_QUERY) listener = callback
      },
      removeEventListener,
    }))
    vi.stubGlobal('matchMedia', matchMedia)

    const scope = effectScope()
    const phone = scope.run(() => usePhone())!
    const tablet = scope.run(() => useTablet())!

    expect(matchMedia).toHaveBeenCalledWith(PHONE_QUERY)
    expect(matchMedia).toHaveBeenCalledWith(TABLET_QUERY)
    expect(phone.value).toBe(true)
    expect(tablet.value).toBe(false)
    listener!({ matches: false })
    expect(phone.value).toBe(false)
    scope.stop()
    expect(removeEventListener).toHaveBeenCalledTimes(2)
  })
})
