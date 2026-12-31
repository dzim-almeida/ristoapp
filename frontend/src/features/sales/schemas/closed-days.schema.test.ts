import { describe, expect, it } from 'vitest'

import { closedDaySchema, closedDaysSchema } from './closed-days.schema'

describe('closed days schema', () => {
  it('reads a marked day of the API and refuses another shape', () => {
    // Sales 29 · case 05
    const day = { day: '2026-11-10', created_at: '2026-11-11T09:00:00-03:00', created_by_name: 'Rafael Souza' }

    expect(closedDaysSchema.parse([day])).toEqual([day])
    expect(closedDaySchema.safeParse({ ...day, day: '10/11/2026' }).success).toBe(false)
    expect(closedDaySchema.safeParse({ ...day, created_at: 'ontem' }).success).toBe(false)
  })
})
