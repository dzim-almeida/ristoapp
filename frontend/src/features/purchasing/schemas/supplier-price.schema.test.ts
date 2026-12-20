import { describe, expect, it } from 'vitest'

import { priceFormSchema } from './supplier-price.schema'

function message(price: string | null): string | undefined {
  const result = priceFormSchema.safeParse({ price })
  return result.success ? undefined : result.error.issues[0]?.message
}

describe('priceFormSchema (Purchasing 04 §7.2)', () => {
  it('accepts an empty price and the maximum', () => {
    // case 14
    expect(message(null)).toBeUndefined()
    expect(message('99999.9999')).toBeUndefined()
    expect(message('0.0001')).toBeUndefined()
  })

  it('refuses zero and above the maximum', () => {
    // case 14
    expect(message('0')).toBe('Informe um preço maior que zero.')
    expect(message('0.0000')).toBe('Informe um preço maior que zero.')
    expect(message('100000')).toBe('O preço pode ir até R$ 99.999,9999.')
  })
})
