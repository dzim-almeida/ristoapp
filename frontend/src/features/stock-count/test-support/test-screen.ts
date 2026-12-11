// Test only (it imports vitest): the stories import test-utils.ts, never this file.
import { vi } from 'vitest'

/**
 * A `matchMedia` for a screen of this width: each `(min-width: Npx)` and `(max-width: Npx)` of the
 * query is checked against it, anything else is false (Stock-Count 13). Undo with vi.unstubAllGlobals().
 */
export function mockScreenWidth(width: number): void {
  const matches = (query: string): boolean => {
    const parts = [...query.matchAll(/\((min|max)-width:\s*([\d.]+)px\)/g)]
    if (parts.length === 0) return false
    return parts.every(([, kind, value]) => (kind === 'min' ? width >= Number(value) : width <= Number(value)))
  }
  vi.stubGlobal('matchMedia', (query: string) => ({
    matches: matches(query),
    media: query,
    onchange: null,
    addEventListener: () => {},
    removeEventListener: () => {},
    addListener: () => {},
    removeListener: () => {},
    dispatchEvent: () => false,
  }))
}
