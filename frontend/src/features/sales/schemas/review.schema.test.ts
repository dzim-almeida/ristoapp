import { describe, expect, it } from 'vitest'

import { importResult, MISSING_VALUE, pairingProduct, postingDetail, preview, previewItem, RESALE_SUGGESTION, VALUE_QUESTION } from '../fixtures'
import { importResultSchema } from './import.schema'
import { pairingProductSchema } from './pairing.schema'
import { postingDetailSchema, postingSchema, previewSchema } from './review.schema'

describe('review schemas', () => {
  it('take the PreviewOut and PostingOut of Sales 20, and refuse a missing field', () => {
    // Sales 14 · case 01; Sales 21 · case 1
    expect(previewSchema.safeParse(preview()).success).toBe(true)
    expect(previewSchema.parse(preview({ items: [previewItem({ unit_cost: null })] })).items[0]!.unit_cost).toBeNull()
    const { reversal: _reversal, ...created } = postingDetail()
    expect(postingSchema.safeParse(created).success).toBe(true)
    expect(postingDetailSchema.safeParse(postingDetail()).success).toBe(true)
    expect(
      postingDetailSchema.safeParse(
        postingDetail({ status: 'reversed', reversal: { reversed_at: '2026-11-16T10:02:00-03:00', reversed_by_name: 'Marcos Silva', reason: 'Arquivo errado' } }),
      ).success,
    ).toBe(true)

    const { summary: _summary, ...withoutSummary } = preview()
    expect(previewSchema.safeParse(withoutSummary).success).toBe(false)
    const { products: _products, ...withoutProducts } = postingDetail()
    expect(postingDetailSchema.safeParse(withoutProducts).success).toBe(false)
  })

  it('leave out the balance, minimum and shortfall fields Sales 20 no longer sends', () => {
    // Sales 21 · case 1
    const item = previewSchema.parse(preview({ items: [{ ...previewItem(), shortfall: '1.000', balance_after: '0.000' } as never] })).items[0]!
    expect(Object.keys(item).sort()).toEqual(['category', 'item_id', 'kind', 'name', 'requested', 'total_value', 'unit', 'unit_cost'])
    const parsed = postingDetailSchema.parse({ ...postingDetail(), below_minimum: [], shortfalls_pending: 0 })
    expect(parsed).not.toHaveProperty('below_minimum')
    expect(parsed).not.toHaveProperty('shortfalls_pending')
  })
})

describe('the fields of the revenue (Sales 32 §6)', () => {
  it('read the answers of the API before Sales 30 and 31', () => {
    // Sales 32 · case 12
    const { missing_value: _missing, ...oldPreview } = preview()
    expect(previewSchema.parse(oldPreview).missing_value).toEqual({ count: 0, accepted: 0, products: [] })

    const {
      missing_value_products: _count,
      value_pending: _pending,
      value_confirmed_at: _at,
      value_confirmed_by_name: _by,
      ...oldDetail
    } = postingDetail()
    expect(postingDetailSchema.parse(oldDetail)).toMatchObject({
      missing_value_products: 0,
      value_pending: false,
      value_confirmed_at: null,
      value_confirmed_by_name: null,
    })

    const { value_question: _question, columns, rows, ...oldImport } = importResult()
    const { value_confirmed: _confirmed, ...oldColumns } = columns
    const oldRows = rows.map(({ unread_value: _unread, ...row }) => row)
    const parsed = importResultSchema.parse({ ...oldImport, columns: oldColumns, rows: oldRows, skipped: [{ line: 2, code: '1', name: 'A', reason: 'INVALID_QUANTITY' }] })
    // An old API never asks, and its skipped rows carry no text of the quantity
    expect(parsed.value_question).toBeNull()
    expect(parsed.columns.value_confirmed).toBe(true)
    expect(parsed.rows[0]!.unread_value).toBeNull()
    expect(parsed.skipped[0]).toMatchObject({ ambiguous: false })
    expect(parsed.skipped[0]!.value).toBeUndefined()
  })

  it('take the question, the missing products and a suggestion of resale', () => {
    // Sales 32 · case 12 (D4)
    expect(importResultSchema.parse(importResult({ value_question: VALUE_QUESTION })).value_question).toEqual(VALUE_QUESTION)
    expect(previewSchema.parse(preview({ missing_value: MISSING_VALUE })).missing_value).toEqual(MISSING_VALUE)
    const suggested = pairingProductSchema.parse(pairingProduct({ status: 'suggested', suggestion: RESALE_SUGGESTION }))
    expect(suggested.suggestion).toMatchObject({ kind: 'resale_item', item: { name: 'Coca-Cola lata 350 ml' } })
    const { item: _item, ...old } = RESALE_SUGGESTION
    expect(pairingProductSchema.parse(pairingProduct({ suggestion: { ...old, kind: 'ignore' } as never })).suggestion!.item).toBeNull()
  })
})
