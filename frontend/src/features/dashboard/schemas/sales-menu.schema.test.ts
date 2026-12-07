import { describe, expect, it } from 'vitest'

import { SALES_MENU_NEVER_SOLD, SALES_MENU_NO_SALES, SALES_MENU_READY } from '../fixtures'

import { salesMenuSchema } from './sales-menu.schema'

describe('salesMenuSchema', () => {
  it('accepts the ready answer, the one with no sale in the cycle and the one of who never sold', () => {
    // Dashboard 10 §9, case 1
    for (const data of [SALES_MENU_READY, SALES_MENU_NO_SALES, SALES_MENU_NEVER_SOLD]) {
      expect(salesMenuSchema.parse(data)).toEqual(data)
    }
  })

  it('refuses a health the menu does not know', () => {
    const bad = { ...SALES_MENU_READY, menu_costs: { ...SALES_MENU_READY.menu_costs, dishes: [{ ...SALES_MENU_READY.menu_costs.dishes[0], health: 'ok' }] } }

    expect(() => salesMenuSchema.parse(bad)).toThrow()
  })
})
