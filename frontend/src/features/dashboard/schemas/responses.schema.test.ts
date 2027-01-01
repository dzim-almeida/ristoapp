import { describe, expect, it } from 'vitest'

import {
  EMPTY_CMV,
  EMPTY_PERIODS,
  EMPTY_PURCHASES,
  MEAT_ITEMS,
  NOVEMBER_CHART,
  NOVEMBER_CHART_WITHOUT_SALES,
  NOVEMBER_CMV,
  NOVEMBER_CMV_WITHOUT_SALES,
  NOVEMBER_PERIODS,
  NOVEMBER_PURCHASES,
  OPEN_CMV,
  OPEN_PERIODS,
} from '../test-support/fixtures'
import { cmvSchema } from './cmv.schema'
import { dishChartSchema, dishRowSchema } from './dishes.schema'
import { itemRowSchema } from './items.schema'
import { periodsSchema } from './periods.schema'
import { purchasesSchema } from './purchases.schema'

const without = (value: object, key: string) => Object.fromEntries(Object.entries(value).filter(([name]) => name !== key))

describe('schemas of the answers', () => {
  // Dashboard 07 · case 01
  it.each([
    ['periods', periodsSchema, NOVEMBER_PERIODS, 'counts'],
    ['cmv', cmvSchema, NOVEMBER_CMV, 'summary'],
    ['items', itemRowSchema, MEAT_ITEMS.data[0]!, 'cmv'],
    ['dishes/chart', dishChartSchema, NOVEMBER_CHART, 'cycles_with_sales'],
    ['purchases', purchasesSchema, NOVEMBER_PURCHASES, 'suppliers'],
  ])('takes November of %s and refuses it without a required field', (_, schema, answer, field) => {
    expect(schema.parse(answer)).toEqual(answer)
    expect(schema.safeParse(without(answer, field)).success).toBe(false)
  })

  it('takes the month without sales, the open cycle and a period without cycles', () => {
    // case 02
    expect(cmvSchema.parse(NOVEMBER_CMV_WITHOUT_SALES).path!.sales).toBeNull()
    expect(dishChartSchema.safeParse(NOVEMBER_CHART_WITHOUT_SALES).success).toBe(true)
    for (const answer of [OPEN_CMV, EMPTY_CMV]) expect(cmvSchema.parse(answer)).toEqual(answer)
    for (const answer of [OPEN_PERIODS, EMPTY_PERIODS]) expect(periodsSchema.parse(answer)).toEqual(answer)
    expect(purchasesSchema.parse(EMPTY_PURCHASES)).toEqual(EMPTY_PURCHASES)
  })

  it('takes a reason, a cause and an issue it does not know', () => {
    // case 02
    const sales = { ...NOVEMBER_CMV.sales!, reasons: ['something_new'] }
    const losses = { total: '10.00', causes: [{ cause: 'something_new', value: '10.00' }] }

    expect(cmvSchema.parse({ ...NOVEMBER_CMV, sales, losses })).toMatchObject({ sales, losses })
    expect(dishRowSchema.parse({ ...NOVEMBER_CHART.dishes[0], issue: 'something_new' }).issue).toBe('something_new')
  })

  it('refuses money as a number and a day of another format', () => {
    expect(cmvSchema.safeParse({ ...NOVEMBER_CMV, summary: { ...NOVEMBER_CMV.summary, cmv: 43100 } }).success).toBe(false)
    expect(periodsSchema.safeParse({ ...NOVEMBER_PERIODS, open_since: '03/12/2026' }).success).toBe(false)
  })
})
