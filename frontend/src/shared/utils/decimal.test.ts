import { describe, expect, it } from 'vitest'

import { addDecimal, compareDecimal, formatDecimal, formatMoney, multiplyDecimal } from './decimal'

describe('formatDecimal', () => {
  it('formats pt-BR without trailing zeros by default', () => {
    // case 26
    expect(formatDecimal('1234567.5')).toBe('1.234.567,5')
    expect(formatDecimal('12.000')).toBe('12')
    expect(formatDecimal('0.500')).toBe('0,5')
    expect(formatDecimal('-1234.5')).toBe('-1.234,5')
  })

  it('pads to minPlaces and rounds half up to maxPlaces', () => {
    // case 27
    expect(formatDecimal('10.7500', { minPlaces: 2, maxPlaces: 2 })).toBe('10,75')
    expect(formatDecimal('0.005', { maxPlaces: 2 })).toBe('0,01')
    expect(formatDecimal('1', { minPlaces: 3 })).toBe('1,000')
  })

  it('drops trailing zeros beyond minPlaces also with options', () => {
    // case 27, revision 1
    expect(formatDecimal('45.8300', { minPlaces: 2, maxPlaces: 4 })).toBe('45,83')
    expect(formatDecimal('0.0108', { minPlaces: 2, maxPlaces: 4 })).toBe('0,0108')
    expect(formatDecimal('10.0000', { minPlaces: 2, maxPlaces: 4 })).toBe('10,00')
  })

  it('shows a dash for null', () => {
    // case 28
    expect(formatDecimal(null)).toBe('—')
    expect(formatMoney(null)).toBe('—')
  })

  it('refuses text that is not fixed-point', () => {
    // case 32
    expect(() => formatDecimal('1e3')).toThrow(Error)
    expect(() => formatDecimal('1,5')).toThrow(Error)
  })
})

describe('formatMoney', () => {
  it('always has two places after R$ and a plain space', () => {
    // case 29
    expect(formatMoney('72480.5')).toBe('R$ 72.480,50')
    expect(formatMoney('0')).toBe('R$ 0,00')
    expect(formatMoney('129.00')).toBe('R$ 129,00')
  })
})

describe('multiplyDecimal', () => {
  it('multiplies exactly and rounds half up', () => {
    // case 30
    expect(multiplyDecimal('10', '1200.0000', 4)).toBe('12000.0000')
    expect(multiplyDecimal('1.2', '1000', 0)).toBe('1200')
    expect(multiplyDecimal('2.333', '1200.5', 4)).toBe('2800.7665')
    expect(multiplyDecimal('0.0005', '1', 3)).toBe('0.001')
  })

  it('keeps 19 digits exact', () => {
    // case 31
    expect(multiplyDecimal('999999.999', '99999999.0000', 4)).toBe('99999998900000.0010')
  })
})

describe('compareDecimal', () => {
  it('compares exactly without Number', () => {
    // revision 2
    expect(compareDecimal('10', '9.999')).toBe(1)
    expect(compareDecimal('0.5', '0.50')).toBe(0)
    expect(compareDecimal('-1', '0')).toBe(-1)
    expect(() => compareDecimal('1,5', '1')).toThrow(Error)
  })
})

describe('addDecimal', () => {
  it('adds and subtracts exactly, rounded half up', () => {
    // Transactions 06 · case 01
    expect(addDecimal('45.5', '15', 3)).toBe('60.500')
    expect(addDecimal('45.5', '-10', 3)).toBe('35.500')
    expect(addDecimal('0.1', '0.2', 1)).toBe('0.3')
    expect(addDecimal('45.5', '-45.5', 3)).toBe('0.000')
    expect(addDecimal('5.5', '-10', 3)).toBe('-4.500')
    expect(() => addDecimal('1,5', '1', 2)).toThrow(Error)
  })
})
