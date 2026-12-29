import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { deliveryLinesSchema, deliveryWhenSchema, NO_LINE_CAME_MESSAGE } from './delivery-form.schema'

const id = (n: number) => `cccccccc-cccc-4ccc-8ccc-ccccccccccc${n}`
const line = (n: number, fields: Record<string, unknown> = {}) => ({ purchaseItemId: id(n), missed: false, quantity: '8', totalValue: '100.00', ...fields })
const kg = { whole: false, noun: 'kg' }
const un = { whole: true, noun: 'un' }

function issues(schema: ReturnType<typeof deliveryLinesSchema>, lines: unknown[]) {
  const result = schema.safeParse(lines)
  if (result.success) return {}
  return Object.fromEntries(result.error.issues.map((issue) => [issue.path.join('.'), issue.message]))
}

describe('delivery form (Purchasing 08 §7.2)', () => {
  it('asks for the paid value of a line that came, blank or zero', () => {
    // case 13
    const schema = deliveryLinesSchema([kg, kg])
    expect(issues(schema, [line(1, { totalValue: '' }), line(2)])['0.totalValue']).toBe('Informe o valor total pago.')
    expect(issues(schema, [line(1, { totalValue: '0' }), line(2)])['0.totalValue']).toBe('Informe o valor total pago.')
  })

  it('asks for the quantity and wants whole numbers in un', () => {
    // case 14
    const schema = deliveryLinesSchema([kg, un])
    expect(issues(schema, [line(1, { quantity: '0' }), line(2)])['0.quantity']).toBe('Informe a quantidade recebida.')
    expect(issues(schema, [line(1), line(2, { quantity: '1.5' })])['1.quantity']).toBe('Use um número inteiro de un.')
    expect(issues(schema, [line(1, { quantity: '1.5' }), line(2, { quantity: '3' })])).toEqual({})
  })

  it('lets a "Não veio" line pass without a value', () => {
    // case 15
    expect(issues(deliveryLinesSchema([kg, kg]), [line(1, { missed: true, quantity: '', totalValue: '' }), line(2)])).toEqual({})
  })

  it('wants at least one line that came', () => {
    // case 16
    expect(issues(deliveryLinesSchema([kg]), [line(1, { missed: true })])['']).toBe(NO_LINE_CAME_MESSAGE)
  })

  describe('date and time', () => {
    beforeEach(() => vi.useFakeTimers({ now: new Date(2026, 11, 18, 15, 0) }))
    afterEach(() => vi.useRealTimers())

    const first = (date: string, time: string) => {
      const result = deliveryWhenSchema.safeParse({ date, time })
      return result.success ? null : result.error.issues[0]!.message
    }

    it('refuses an invalid day and a moment in the future', () => {
      // case 17
      expect(first('31/02/2026', '10:00')).toBe('Informe a data e a hora do recebimento.')
      expect(first('18/12/2026', '10:7')).toBe('Informe a data e a hora do recebimento.')
      expect(first('18/12/2026', '15:01')).toBe('A data do recebimento não pode ser no futuro.')
      expect(first('18/12/2026', '14:59')).toBeNull()
    })
  })
})
