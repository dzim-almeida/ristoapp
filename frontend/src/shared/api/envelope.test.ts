import { describe, expect, it } from 'vitest'
import { z } from 'zod'

import { paginatedEnvelope, successEnvelope } from './envelope'

const item = z.object({ id: z.number() })

describe('successEnvelope', () => {
  it('accepts a success envelope and keeps only the data', () => {
    const parsed = successEnvelope(item).parse({ success: true, data: { id: 1, extra: 'x' } })

    expect(parsed.data).toEqual({ id: 1 })
  })

  it.each([
    { success: false, data: { id: 1 } },
    { data: { id: 1 } },
    { success: true, data: { id: 'x' } },
  ])('rejects %j', (body) => {
    expect(successEnvelope(item).safeParse(body).success).toBe(false)
  })
})

describe('paginatedEnvelope', () => {
  it('accepts a page with its meta', () => {
    const body = {
      success: true,
      data: [{ id: 1 }, { id: 2 }],
      meta: { page: 1, page_size: 20, total_items: 2, total_pages: 1 },
    }

    const parsed = paginatedEnvelope(item).parse(body)

    expect(parsed.data).toHaveLength(2)
    expect(parsed.meta.total_items).toBe(2)
  })

  it('rejects a page without meta', () => {
    expect(paginatedEnvelope(item).safeParse({ success: true, data: [] }).success).toBe(false)
  })
})
