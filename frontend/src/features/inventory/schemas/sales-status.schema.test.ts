import { describe, expect, it } from 'vitest'

import { salesStatusSchema } from './sales-status.schema'

const STATUS = {
  posted_until: '2026-11-09',
  last_confirmed_at: '2026-11-10T09:12:00-03:00',
  rhythm: 'weekly',
  today: '2026-11-18',
  days_behind: 9,
  overdue: true,
}

describe('salesStatusSchema', () => {
  it('takes the status with and without a posting, and refuses negative days', () => {
    // Inventory 26 · case 01
    expect(salesStatusSchema.safeParse(STATUS).success).toBe(true)
    expect(salesStatusSchema.safeParse({ ...STATUS, posted_until: null, last_confirmed_at: null, days_behind: null, overdue: false }).success).toBe(true)
    expect(salesStatusSchema.safeParse({ ...STATUS, days_behind: -1 }).success).toBe(false)
  })
})
