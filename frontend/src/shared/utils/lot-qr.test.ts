import { describe, expect, it } from 'vitest'

import { parseLotQr } from './lot-qr'

const LOT_ID = '7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e5f'

describe('parseLotQr', () => {
  it('reads the lot, the portion and the quantity label when the link has p and q', () => {
    // case 11
    expect(parseLotQr(`https://app.ristoapp.com.br/l/${LOT_ID}?p=2&q=2L`)).toEqual({
      lotId: LOT_ID,
      portionNumber: 2,
      quantityLabel: '2L',
    })
  })

  it('accepts any origin, since the label may come from another address of the app', () => {
    expect(parseLotQr(`http://localhost:5173/l/${LOT_ID.toUpperCase()}?p=1`)?.lotId).toBe(LOT_ID)
  })

  it('returns a null portion when the link has no p', () => {
    // case 12
    expect(parseLotQr(`https://app.ristoapp.com.br/l/${LOT_ID}`)).toEqual({
      lotId: LOT_ID,
      portionNumber: null,
      quantityLabel: null,
    })
  })

  it('ignores a p that is not a positive integer', () => {
    expect(parseLotQr(`https://app.ristoapp.com.br/l/${LOT_ID}?p=abc`)?.portionNumber).toBeNull()
    expect(parseLotQr(`https://app.ristoapp.com.br/l/${LOT_ID}?p=0`)?.portionNumber).toBeNull()
  })

  it.each([
    ['a path without a valid UUID', 'https://app.ristoapp.com.br/l/123'],
    ['another path', `https://app.ristoapp.com.br/producao/${LOT_ID}`],
    ['a nested path', `https://app.ristoapp.com.br/l/${LOT_ID}/extra`],
    ['plain text', 'OP-2026-084'],
    ['an empty text', ''],
  ])('returns null for %s', (_label, text) => {
    // case 13
    expect(parseLotQr(text)).toBeNull()
  })
})
