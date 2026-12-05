import { describe, expect, it } from 'vitest'

import { ApiError } from '@/shared/api/errors'

import { LOT_ID, WHOLE_LOT_ID, labelInfo, labelUse, wholeInfo } from '../label-reading.fixtures'
import { batchSummary, labelCount, refusalIndex, toOperations, type DraftEntry } from './label-batch'

const USE_ID = '66666666-6666-4666-8666-000000000001'
const OLD_ID = '66666666-6666-4666-8666-000000000002'

const refused: DraftEntry = { key: 'r', kind: 'refused', title: null, text: 'Lote não encontrado.', label: 'Etiqueta desconhecida' }
const portion: DraftEntry = { key: 'a', kind: 'use', info: labelInfo(), quantity: null, leftover: null, correctsUseId: null }
const whole: DraftEntry = { key: 'b', kind: 'use', info: wholeInfo(), quantity: '1.200', leftover: null, correctsUseId: null }
const back: DraftEntry = { key: 'c', kind: 'return', info: labelInfo(), use: labelUse({ id: USE_ID }), quantity: null }
const oldLeftover: DraftEntry = { key: 'd', kind: 'leftover', info: labelInfo(), use: labelUse({ id: OLD_ID }), quantity: '0.200' }

describe('toOperations', () => {
  it('turns readings, returns and leftovers into operations, without the refused lines', () => {
    // case 1
    const { operations, keys } = toOperations([refused, portion, whole, back, oldLeftover])

    expect(operations).toEqual([
      { kind: 'use', lot_id: LOT_ID, portion_number: 4 },
      { kind: 'use', lot_id: WHOLE_LOT_ID, portion_number: 1, quantity: '1.200' },
      { kind: 'return', use_id: USE_ID },
      { kind: 'leftover', use_id: OLD_ID, quantity: '0.200' },
    ])
    expect(keys).toEqual(['a', 'b', 'c', 'd'])
  })

  it('puts the leftover of a reading of the list right after it, with its use_index', () => {
    // case 2
    const withLeftover: DraftEntry = { ...portion, key: 'e', leftover: '0.300', correctsUseId: USE_ID }
    const { operations, keys } = toOperations([refused, whole, withLeftover, back])

    expect(operations[1]).toEqual({ kind: 'use', lot_id: LOT_ID, portion_number: 4, corrects_use_id: USE_ID })
    expect(operations[2]).toEqual({ kind: 'leftover', use_index: 1, quantity: '0.300' })
    expect(keys).toEqual(['b', 'e', 'e', 'c'])
  })
})

describe('batchSummary', () => {
  it('says what the list does, before and after the PIN', () => {
    // case 3
    const withLeftover: DraftEntry = { ...portion, leftover: '0.300' }
    expect(batchSummary([withLeftover, whole, back], 'present')).toBe('2 etiquetas saem do estoque e 1 volta. Sobra de 0,3 kg para etiquetar.')
    expect(batchSummary([withLeftover, whole, back], 'past')).toBe('2 etiquetas saíram do estoque e 1 voltou. A sobra de 0,3 kg voltou ao lote.')
  })

  it('leaves out the empty parts', () => {
    expect(batchSummary([portion], 'present')).toBe('1 etiqueta sai do estoque.')
    expect(batchSummary([back, { ...back, key: 'x' }], 'past')).toBe('2 etiquetas voltaram ao estoque.')
    expect(batchSummary([oldLeftover, { ...oldLeftover, key: 'y' }], 'present')).toBe('2 sobras para etiquetar.')
    expect(batchSummary([refused], 'present')).toBe('')
  })

  it('counts readings and returns for "Continuar"', () => {
    expect(labelCount([refused, portion, whole, back, oldLeftover])).toBe(3)
  })
})

describe('refusalIndex', () => {
  it('reads the operation from details[0].field', () => {
    // case 4
    const at = (field: string | null) => new ApiError(409, 'LABEL_ALREADY_USED', 'Recusado.', {}, [{ field, message: 'Recusado.' }])
    expect(refusalIndex(at('operations.2'))).toBe(2)
    expect(refusalIndex(at('operations.3.use_index'))).toBe(3)
    expect(refusalIndex(new ApiError(409, 'LABEL_ALREADY_USED', 'Recusado.'))).toBeNull()
    expect(refusalIndex(at('quantity'))).toBeNull()
    expect(refusalIndex(at(null))).toBeNull()
  })
})
