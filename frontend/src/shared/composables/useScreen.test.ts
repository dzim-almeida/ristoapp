import { afterEach, describe, expect, it, vi } from 'vitest'
import { effectScope } from 'vue'

import { COMPACT_QUERY, HANDHELD_QUERY, PHONE_QUERY, TABLET_QUERY, useCompact, useHandheld, usePhone, useTablet } from './useScreen'

afterEach(() => vi.unstubAllGlobals())

/** A window of the given width: answers the `min-width` and `max-width` of each query. */
function mockScreenWidth(width: number): void {
  vi.stubGlobal('matchMedia', (query: string) => {
    const min = Number(/min-width: ([\d.]+)px/.exec(query)?.[1] ?? 0)
    const max = Number(/max-width: ([\d.]+)px/.exec(query)?.[1] ?? Infinity)
    return { matches: width >= min && width <= max, addEventListener: () => {}, removeEventListener: () => {} }
  })
}

describe('useScreen', () => {
  it('is the desktop without matchMedia', () => {
    // case 5
    vi.stubGlobal('matchMedia', undefined)

    expect(usePhone().value).toBe(false)
    expect(useTablet().value).toBe(false)
    expect(useCompact().value).toBe(false)
  })

  it('is compact below 768 px, which takes in a phone held sideways', () => {
    // Responsive review 2026-12-14
    const reads = (width: number) => {
      mockScreenWidth(width)
      return { compact: useCompact().value, phone: usePhone().value }
    }

    expect(reads(390)).toEqual({ compact: true, phone: true })
    expect(reads(667)).toEqual({ compact: true, phone: false })
    expect(reads(768)).toEqual({ compact: false, phone: false })
    expect(COMPACT_QUERY).toBe('(max-width: 767.98px)')
  })

  it('tells a phone in the hand by its touch screen, upright or sideways', () => {
    // Stock-Count 70 · case 05: a narrow window of a computer has a fine pointer
    const queries = HANDHELD_QUERY.split(', ')
    expect(queries).toHaveLength(2)
    expect(queries.every((query) => query.startsWith('(pointer: coarse) and '))).toBe(true)
    const matchMedia = vi.fn(() => ({ matches: true, addEventListener: () => {}, removeEventListener: () => {} }))
    vi.stubGlobal('matchMedia', matchMedia)
    const scope = effectScope()
    expect(scope.run(() => useHandheld())!.value).toBe(true)
    expect(matchMedia).toHaveBeenCalledWith(HANDHELD_QUERY)
    scope.stop()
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
