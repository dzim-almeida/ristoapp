import { describe, expect, it } from 'vitest'

import { manualLine } from '../fixtures'
import { manualLinesSchema, manualQuantitySchema } from './manual.schema'

const message = (value: string | null) => {
  const result = manualQuantitySchema.safeParse(value)
  return result.success ? null : result.error.issues[0]?.message
}

describe('manualQuantitySchema', () => {
  it('takes a fractional quantity and refuses the rest with its message', () => {
    // Sales 13 · case 01
    expect(message('6,5')).toBeNull()
    expect(message('6.500')).toBeNull()
    expect(message('0')).toBe('A quantidade deve ser maior que zero.')
    expect(message('-1')).toBe('A quantidade deve ser maior que zero.')
    expect(message('1,2345')).toBe('Use no máximo 3 casas decimais.')
    expect(message('1000000')).toBe('Quantidade acima do permitido.')
    expect(message('')).toBe('Informe a quantidade.')
    expect(message(null)).toBe('Informe a quantidade.')
  })
})

describe('manualLinesSchema', () => {
  it('takes 1 to 200 lines without a repeated destination', () => {
    // Sales 13 · case 01
    const lines = (count: number) => Array.from({ length: count }, (_, index) => manualLine({ id: `id-${index}` }))
    expect(manualLinesSchema.safeParse(lines(200)).success).toBe(true)
    expect(manualLinesSchema.safeParse(lines(201)).success).toBe(false)
    expect(manualLinesSchema.safeParse([]).success).toBe(false)
    expect(manualLinesSchema.safeParse([manualLine(), manualLine()]).success).toBe(false)
    expect(manualLinesSchema.safeParse([manualLine({ quantity: null })]).success).toBe(false)
  })
})
