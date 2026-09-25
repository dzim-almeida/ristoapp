import { describe, expect, it } from 'vitest'

import { isValidPhone, normalizePhone } from './phone'

// Same cases as the backend (Spec 03 §12, cases 31–36): both sides must agree.
describe('phone', () => {
  it.each([
    ['case 06: country code', '+55 85 98765-4321', '85987654321'],
    ['mobile mask', '(11) 98765-4321', '11987654321'],
    ['landline mask', '(85) 3412-5678', '8534125678'],
  ])('normalizes %s', (_name, raw, expected) => {
    expect(normalizePhone(raw)).toBe(expected)
  })

  it.each([
    ['case 07: landline', '8534125678', true],
    ['mobile', '11987654321', true],
    ['case 08: 9 digits not starting with 9', '11887654321', false],
    ['case 09: area code with zero', '0198765432', false],
    ['no area code', '987654321', false],
    ['landline starting with 1', '8514125678', false],
  ])('%s', (_name, value, expected) => {
    expect(isValidPhone(value)).toBe(expected)
  })
})
