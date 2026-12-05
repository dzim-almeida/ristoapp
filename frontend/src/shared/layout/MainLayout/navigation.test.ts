import { describe, expect, it } from 'vitest'

import { homeRouteNameFor } from './navigation'

describe('homeRouteNameFor', () => {
  it.each([
    ['admin', 'painel'],
    ['stockist', 'estoque'],
    ['cook', 'producao'],
    [null, 'painel'],
    ['manager', 'painel'],
  ])('gives the %s the home %s', (role, expected) => {
    // NAV-03 · case 12
    expect(homeRouteNameFor(role)).toBe(expected)
  })
})
