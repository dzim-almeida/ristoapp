import { afterEach, describe, expect, it, vi } from 'vitest'
import { effectScope } from 'vue'

import { useTouchInput } from './useTouchInput'

function mockMedia(matches: boolean) {
  const listeners = new Set<(event: MediaQueryListEvent) => void>()
  const media = {
    matches,
    addEventListener: vi.fn((_: string, listener: (event: MediaQueryListEvent) => void) => listeners.add(listener)),
    removeEventListener: vi.fn((_: string, listener: (event: MediaQueryListEvent) => void) => listeners.delete(listener)),
  }
  vi.stubGlobal('matchMedia', vi.fn(() => media))
  return {
    media,
    change(next: boolean) {
      listeners.forEach((listener) => listener({ matches: next } as MediaQueryListEvent))
    },
  }
}

describe('useTouchInput', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('reads the pointer media', () => {
    mockMedia(true)
    const scope = effectScope()
    const touch = scope.run(() => useTouchInput())!
    expect(touch.value).toBe(true)
    expect(window.matchMedia).toHaveBeenCalledWith('(pointer: coarse)')
    scope.stop()
  })

  it('turns true when the media changes, and stops listening with its scope', () => {
    // UI 11 · case 5
    const { media, change } = mockMedia(false)
    const scope = effectScope()
    const touch = scope.run(() => useTouchInput())!
    expect(touch.value).toBe(false)

    change(true)
    expect(touch.value).toBe(true)

    scope.stop()
    expect(media.removeEventListener).toHaveBeenCalled()
  })

  it('is false without matchMedia', () => {
    vi.stubGlobal('matchMedia', undefined)
    const scope = effectScope()
    expect(scope.run(() => useTouchInput())!.value).toBe(false)
    scope.stop()
  })
})
