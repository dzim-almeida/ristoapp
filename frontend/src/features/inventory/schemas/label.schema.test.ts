import { describe, expect, it } from 'vitest'

import { labelInfo, lotByCode, wholeInfo } from '../label-reading.fixtures'
import { labelInfoSchema, lotByCodeSchema } from './label.schema'

describe('label schemas (Inventory 32 · cases 13 and 14)', () => {
  it('reads a portion and a whole lot, and refuses portion zero', () => {
    // Case 13
    expect(labelInfoSchema.parse(labelInfo()).quantity).toBe('0.500')
    expect(labelInfoSchema.parse(wholeInfo()).quantity).toBeNull()
    expect(labelInfoSchema.safeParse(labelInfo({ portion_number: 0 })).success).toBe(false)
  })

  it("reads the admin's and the cook's lot by code", () => {
    // Case 14
    const admin = { ...lotByCode(), item: { ...lotByCode().item, average_cost: '8.0000' }, balance: '1.500' }
    expect(lotByCodeSchema.parse(admin).portions).toHaveLength(4)
    const cook = lotByCode({
      portioning: 'whole',
      portions: [{ number: 1, kind: 'whole', label: 'Lote inteiro', quantity: null, status: 'stored' }],
    })
    expect(lotByCodeSchema.parse(cook).portions[0]?.quantity).toBeNull()
  })

  it('refuses a separated portion', () => {
    // Stock-Count 22 · case 8
    expect(labelInfoSchema.safeParse(labelInfo({ status: 'separated' } as never)).success).toBe(false)
    expect(labelInfoSchema.safeParse(labelInfo({ status: 'stored' })).success).toBe(true)
  })
})
