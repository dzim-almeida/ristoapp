import { describe, expect, it } from 'vitest'

import { correctionFormSchema, toCorrectionBody } from './correction-form.schema'

const ITEM = '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e5f'
const valid = { name: '  Correção — bebidas  ', itemIds: [ITEM], responsibleId: null, modality: 'blind' as const, instructions: '' }

describe('correction form', () => {
  it('needs an item and refuses instructions over 1000 characters', () => {
    // Stock-Count 12 · case 07
    expect(correctionFormSchema.safeParse({ ...valid, itemIds: [] }).success).toBe(false)
    expect(correctionFormSchema.safeParse({ ...valid, instructions: 'a'.repeat(1001) }).success).toBe(false)
    expect(correctionFormSchema.safeParse(valid).success).toBe(true)
    // Stock-Count 55 · case 33: the name is required
    expect(correctionFormSchema.safeParse({ ...valid, name: '   ' }).success).toBe(false)
  })

  it('builds a draft without the default responsible', () => {
    expect(toCorrectionBody(correctionFormSchema.parse(valid))).toEqual({ name: 'Correção — bebidas', item_ids: [ITEM], modality: 'blind', instructions: null, start: false })
  })
})
