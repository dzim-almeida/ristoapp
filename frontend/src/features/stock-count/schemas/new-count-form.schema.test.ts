import { describe, expect, it } from 'vitest'

import { countNameSchema, newCountFormSchema, toCardsBody, toSelectionBody } from './new-count-form.schema'

const A = '4e5f6071-8293-4d0e-9f2a-3b4c5d6e7f80'
const B = '5f607182-93a4-4e1f-8a3b-4c5d6e7f8091'
const ADMIN = '3d4e5f60-7182-4c9d-8e1f-2a3b4c5d6e7f'
const COOK = '9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d'
const base = { name: 'Câmara fria', scope: 'all', itemGroupIds: [], itemIds: [], responsibleId: null, cardResponsibles: {}, modality: 'blind', instructions: '' }

const ok = (values: object) => newCountFormSchema.safeParse({ ...base, ...values }).success

describe('newCountFormSchema', () => {
  it('needs a choice in the scopes with a selection, and none in "all"', () => {
    // Stock-Count 09 · case 03, in item groups since Stock-Count 55
    expect(ok({ scope: 'item_groups' })).toBe(false)
    expect(ok({ scope: 'item_groups', itemGroupIds: [A] })).toBe(true)
    expect(ok({ scope: 'all', itemGroupIds: [A] })).toBe(false)
    expect(ok({ scope: 'all' })).toBe(true)
    expect(newCountFormSchema.safeParse({ ...base, scope: 'items' }).error?.issues[0]?.message).toBe('Escolha ao menos um insumo.')
    expect(newCountFormSchema.safeParse({ ...base, scope: 'item_groups' }).error?.issues[0]?.message).toBe('Escolha ao menos um grupo de insumo.')
  })

  it('accepts a name of 1 to 80 characters, trimmed', () => {
    // Stock-Count 55 · case 15
    expect(countNameSchema.safeParse('').success).toBe(false)
    expect(countNameSchema.safeParse('   ').success).toBe(false)
    expect(countNameSchema.safeParse('a'.repeat(80)).success).toBe(true)
    expect(countNameSchema.safeParse('a'.repeat(81)).success).toBe(false)
    expect(newCountFormSchema.safeParse({ ...base, name: '' }).error?.issues[0]?.message).toBe('Dê um nome à contagem.')
    expect(newCountFormSchema.parse({ ...base, name: '  Câmara fria  ' }).name).toBe('Câmara fria')
  })

  it('sends only the field of the scope', () => {
    // Stock-Count 55 · case 16
    expect(toSelectionBody(newCountFormSchema.parse(base))).toEqual({ scope: 'all' })
    expect(toSelectionBody(newCountFormSchema.parse({ ...base, scope: 'item_groups', itemGroupIds: [A, B] }))).toEqual({ scope: 'item_groups', item_group_ids: [A, B] })
    expect(toSelectionBody(newCountFormSchema.parse({ ...base, scope: 'items', itemIds: [A] }))).toEqual({ scope: 'items', item_ids: [A] })
  })
})

describe('toCardsBody', () => {
  it('sends nothing when no card was changed', () => {
    // Stock-Count 55 · case 17
    expect(toCardsBody({ cardResponsibles: {} }, [A, B], ADMIN)).toBeUndefined()
  })

  it('keeps only the cards that differ from the count responsible', () => {
    // Stock-Count 55 · case 18
    expect(toCardsBody({ cardResponsibles: { [A]: ADMIN, [B]: COOK } }, [A, B], ADMIN)).toEqual([{ item_group_id: B, responsible_id: COOK }])
  })

  it('leaves out a choice for a card that is not in the preview any more', () => {
    // Stock-Count 55 · case 19
    expect(toCardsBody({ cardResponsibles: { [A]: COOK, [B]: COOK } }, [B], ADMIN)).toEqual([{ item_group_id: B, responsible_id: COOK }])
    expect(toCardsBody({ cardResponsibles: { [A]: COOK } }, [], ADMIN)).toBeUndefined()
  })
})
