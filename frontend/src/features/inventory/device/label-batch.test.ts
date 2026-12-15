import { describe, expect, it } from 'vitest'

import { ApiError } from '@/shared/api/errors'

import { LOT_ID, WHOLE_LOT_ID, labelInfo, wholeInfo } from '../label-reading.fixtures'
import { batchSummary, labelCount, refusalIndex, toOperations, type DraftEntry } from './label-batch'

const refused: DraftEntry = { key: 'r', kind: 'refused', title: null, text: 'Lote não encontrado.', label: 'Etiqueta desconhecida' }
const portion: DraftEntry = { key: 'a', kind: 'use', info: labelInfo() }
const whole: DraftEntry = { key: 'b', kind: 'use', info: wholeInfo() }

describe('toOperations', () => {
  it('turns the readings into use operations only, without quantity, and leaves out the refused lines', () => {
    // case 08
    const { operations, keys } = toOperations([refused, portion, whole])

    expect(operations).toEqual([
      { kind: 'use', lot_id: LOT_ID, portion_number: 4 },
      { kind: 'use', lot_id: WHOLE_LOT_ID, portion_number: 1 },
    ])
    expect(keys).toEqual(['a', 'b'])
  })
})

describe('batchSummary', () => {
  it('says what the list does, before and after the PIN', () => {
    expect(batchSummary([portion, whole], 'present')).toBe('2 etiquetas saem do estoque.')
    expect(batchSummary([portion, whole], 'past')).toBe('2 etiquetas saíram do estoque.')
  })

  it('leaves out the refused lines', () => {
    expect(batchSummary([portion], 'present')).toBe('1 etiqueta sai do estoque.')
    expect(batchSummary([refused], 'present')).toBe('')
  })

  it('counts the readings for "Continuar"', () => {
    expect(labelCount([refused, portion, whole])).toBe(2)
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
