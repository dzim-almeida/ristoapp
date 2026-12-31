import { describe, expect, it } from 'vitest'

import { ITEM_TYPE_LABELS } from '../constants'
import { REPORT_USE_LABELS, salesGapText } from './report'

// Tech-spec 35 · case 5
describe('names of the count report', () => {
  it('calls the use and the origin of an item by the names of the kitchen', () => {
    expect(REPORT_USE_LABELS.sub_recipe_only).toBe('Só em preparos')
    expect(ITEM_TYPE_LABELS).toEqual({ raw: 'Comprado', resale: 'Revenda', semi_prepared: 'Produzido' })
  })
})

describe('the sales gaps of the comparison by day of sales (Stock-Count 61)', () => {
  it('has the text of the three new gaps', () => {
    expect(['sales_day_unconfirmed', 'unconfirmed_overlap', 'no_previous_count'].map(salesGapText)).toEqual([
      'dia de vendas não confirmado',
      'período de vendas repetido',
      'primeira contagem do insumo',
    ])
  })
})
