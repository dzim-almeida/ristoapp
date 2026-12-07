import { describe, expect, it } from 'vitest'

import { dashboardRoutes } from './route'

describe('dashboard route', () => {
  it('is admin only (NAV-03) and loads its view on demand', () => {
    // Dashboard 07 §12, case 19
    const [route] = dashboardRoutes

    expect(route.meta?.roles).toEqual(['admin'])
    expect(typeof route.component).toBe('function')
  })
})
