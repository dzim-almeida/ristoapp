import { describe, expect, it } from 'vitest'

import { isValidCnpj, normalizeCnpj } from './cnpj'

// Same cases as the backend (Spec 03 §12, cases 23–30): both sides must agree.
describe('cnpj', () => {
  it('normalizes punctuation, spaces and case', () => {
    // case 01
    expect(normalizeCnpj('12.abc.345/01de-35')).toBe('12ABC34501DE35')
    expect(normalizeCnpj(' 11.222.333/0001-81 ')).toBe('11222333000181')
  })

  it.each([
    ['case 02: alphanumeric (RFB example)', '12ABC34501DE35', true],
    ['case 03: numeric', '11222333000181', true],
    ['case 04: wrong check digit', '11222333000182', false],
    ['case 05: repeated digits', '00000000000000', false],
    ['letter in check digits', '12ABC34501DEAB', false],
    ['13 characters', '1122233300018', false],
    ['lowercase (not normalized)', '12abc34501de35', false],
  ])('%s', (_name, value, expected) => {
    expect(isValidCnpj(value)).toBe(expected)
  })
})
