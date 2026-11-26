import { describe, expect, it } from 'vitest'

import { adHocFormSchema, toSelectionBody } from './ad-hoc-form.schema'

const ID = '4e5f6071-8293-4d0e-9f2a-3b4c5d6e7f80'
const base = { scope: 'all', categoryIds: [], groupIds: [], itemIds: [], responsibleId: null, modality: 'blind', instructions: '' }

const ok = (values: object) => adHocFormSchema.safeParse({ ...base, ...values }).success

describe('adHocFormSchema', () => {
  it('needs a choice in the scopes with a selection, and none in "all"', () => {
    // Stock-Count 09 · case 03
    expect(ok({ scope: 'groups' })).toBe(false)
    expect(ok({ scope: 'groups', groupIds: [ID] })).toBe(true)
    expect(ok({ scope: 'all', groupIds: [ID] })).toBe(false)
    expect(ok({ scope: 'all' })).toBe(true)
    expect(adHocFormSchema.safeParse({ ...base, scope: 'items' }).error?.issues[0]?.message).toBe('Escolha ao menos um insumo.')
  })

  it('sends only the field of the scope', () => {
    expect(toSelectionBody(adHocFormSchema.parse({ ...base, scope: 'categories', categoryIds: [ID] }))).toEqual({ scope: 'categories', category_ids: [ID] })
    expect(toSelectionBody(adHocFormSchema.parse(base))).toEqual({ scope: 'all' })
  })
})
