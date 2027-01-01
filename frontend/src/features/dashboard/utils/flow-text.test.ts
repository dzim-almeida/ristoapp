import { describe, expect, it } from 'vitest'

import { NOVEMBER_CMV } from '../test-support/fixtures'
import { flowNote, flowText as writtenFlow } from './flow-text'

const flowText = (...args: Parameters<typeof writtenFlow>) => writtenFlow(...args).replaceAll('\u00a0', ' ')

const { rows, total } = NOVEMBER_CMV.groups!
const MEAT = rows[0]!
const PREPARATIONS = rows.at(-1)!

describe('flowText', () => {
  it('writes what came in and what is left', () => {
    // case 01
    expect(flowText(MEAT, 'regular')).toBe('Estoque inicial R$ 7.700 + compras R$ 19.400 · estoque final R$ 7.400')
  })

  it.each([
    [{ cost_adjustments_value: '300.00' }, '+ ajuste de custo R$ 300'],
    [{ cost_adjustments_value: '-300.00' }, '− ajuste de custo R$ 300'],
    [{ initial_balance_value: '500.00' }, '+ saldo inicial R$ 500'],
    [{ outside_change_value: '200.00' }, '+ mudança em ciclos fora dos dados R$ 200'],
    [
      { cost_adjustments_value: '300.00', initial_balance_value: '500.00', outside_change_value: '-200.00' },
      '+ ajuste de custo R$ 300 + saldo inicial R$ 500 − mudança em ciclos fora dos dados R$ 200',
    ],
  ])('adds only what is not zero (%o)', (changes, text) => {
    expect(flowText({ ...MEAT, ...changes }, 'regular')).toBe(`Estoque inicial R$ 7.700 + compras R$ 19.400 ${text} · estoque final R$ 7.400`)
  })

  it('writes the preparations by what was made and what left', () => {
    // case 02
    expect(flowText(PREPARATIONS, 'preparations')).toBe('Estoque inicial R$ 1.300 + produzido R$ 9.100 − saiu R$ 9.300 · estoque final R$ 1.100')
  })

  it('never breaks a line inside an amount', () => {
    expect(writtenFlow(MEAT, 'regular')).not.toContain('R$ ')
    expect(writtenFlow(MEAT, 'regular')).toContain('R$\u00a07.700')
    // Nor does a line start with the dot
    expect(writtenFlow(MEAT, 'regular')).toContain('\u00a0· estoque final')
  })

  it('writes the total as the sum it is', () => {
    expect(flowText(total, 'total')).toBe('Estoque inicial R$ 20.200 + compras R$ 43.400 − estoque final R$ 20.500')
  })
})

describe('flowNote', () => {
  it('writes only what the columns of a table do not say', () => {
    // Dashboard 15 §6
    const note = (...args: Parameters<typeof flowNote>) => flowNote(...args)?.replaceAll('\u00a0', ' ') ?? null

    expect(note(MEAT, 'regular')).toBeNull()
    expect(note({ ...MEAT, cost_adjustments_value: '300.00', outside_change_value: '-200.00' }, 'regular')).toBe(
      '+ ajuste de custo R$ 300 − mudança em ciclos fora dos dados R$ 200',
    )
    expect(note(PREPARATIONS, 'preparations')).toBe('Produzido R$ 9.100 · saiu R$ 9.300')
  })
})
