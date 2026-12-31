import { describe, expect, it } from 'vitest'

import { manualRevenueSchema } from './manual.schema'

const messageOf = (value: string | null) => manualRevenueSchema.safeParse(value).error?.issues[0]?.message ?? null

describe('manualRevenueSchema', () => {
  it('takes a blank value or one above zero, up to the limit of the API', () => {
    // Sales 29 · case 04
    for (const value of [null, '', '0.01', '999999999999.99']) expect(messageOf(value)).toBeNull()
    for (const value of ['0.00', '0', '-1.00']) expect(messageOf(value)).toBe('Informe um valor maior que zero ou deixe em branco.')
    expect(messageOf('1000000000000.00')).toBe('Valor acima do permitido.')
  })
})
