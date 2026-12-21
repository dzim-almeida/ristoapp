import { describe, expect, it } from 'vitest'

import { purchaseListDetail, purchaseListItem, purchaseListRow } from '../purchase.fixtures'
import { purchaseListDetailSchema, purchaseListItemSchema, purchaseListRowSchema } from './purchase-list.schema'

describe('purchaseListRowSchema (Purchasing 14 §7.1)', () => {
  it('accepts an inactive list with no dates, no last purchase and no suppliers', () => {
    // case 8
    const row = purchaseListRow({ status: 'inactive', next_dates: [], last_purchase: null, supplier_names: [], suppliers_count: 0 })

    expect(purchaseListRowSchema.safeParse(row).success).toBe(true)
  })

  it('refuses three upcoming dates and a draft as the last purchase', () => {
    // case 8
    const threeDates = purchaseListRow({ next_dates: ['2026-12-21', '2026-12-23', '2026-12-26'] })
    const draft = { ...purchaseListRow(), last_purchase: { ...purchaseListRow().last_purchase!, status: 'draft' } }

    expect(purchaseListRowSchema.safeParse(threeDates).success).toBe(false)
    expect(purchaseListRowSchema.safeParse(draft).success).toBe(false)
  })

  it('refuses a frequency that does not exist and a weekday out of 1 to 7', () => {
    // case 10
    expect(purchaseListRowSchema.safeParse({ ...purchaseListRow(), frequency: 'custom' }).success).toBe(false)
    expect(purchaseListRowSchema.safeParse(purchaseListRow({ weekdays: [0] })).success).toBe(false)
    expect(purchaseListRowSchema.safeParse(purchaseListRow({ weekdays: [8] })).success).toBe(false)
  })

  it('needs the fields of the Revision 2 (last purchase and suppliers)', () => {
    const { last_purchase: _a, ...withoutLast } = purchaseListRow()
    const { suppliers_count: _b, ...withoutCount } = purchaseListRow()

    expect(purchaseListRowSchema.safeParse(withoutLast).success).toBe(false)
    expect(purchaseListRowSchema.safeParse(withoutCount).success).toBe(false)
  })
})

describe('purchaseListItemSchema', () => {
  it('accepts an item with no supplier, no last purchase and no problem', () => {
    // case 9
    const row = purchaseListItem({ supplier: null, supplier_source: null, last_purchase: null, reference_price: null, reference_source: null })

    expect(purchaseListItemSchema.safeParse(row).success).toBe(true)
  })

  it('accepts the two problems of the Revision 1 and refuses the one that left', () => {
    // case 9
    expect(purchaseListItemSchema.safeParse(purchaseListItem({ problem: 'item_inactive' })).success).toBe(true)
    expect(purchaseListItemSchema.safeParse(purchaseListItem({ problem: 'supplier_unavailable' })).success).toBe(true)
    expect(purchaseListItemSchema.safeParse({ ...purchaseListItem(), problem: 'package_unavailable' }).success).toBe(false)
  })
})

describe('purchaseListDetailSchema', () => {
  it('accepts a time zone and a start date as YYYY-MM-DD', () => {
    // case 11
    expect(purchaseListDetailSchema.safeParse(purchaseListDetail()).success).toBe(true)
  })

  it('refuses a start date with a time', () => {
    // case 11
    expect(purchaseListDetailSchema.safeParse({ ...purchaseListDetail(), starts_on: '2026-12-14T00:00:00Z' }).success).toBe(false)
  })

  it('accepts a monthly list with a month day and no weekdays', () => {
    const monthly = purchaseListDetail({ frequency: 'monthly', weekdays: null, month_day: 5 })

    expect(purchaseListDetailSchema.safeParse(monthly).success).toBe(true)
  })
})
