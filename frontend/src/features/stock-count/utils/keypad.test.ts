import { describe, expect, it } from 'vitest'

import { BOX_12, executionItem, PENDING_ITEM } from '../test-support/fixtures'
import { adjustTyped, formatTyped, fromQuantity, inexactMessage, partText, pressKey, quickStep, toQuantity, type KeypadKey } from './keypad'

const type = (keys: string, options = {}) => [...keys].reduce((text, key) => pressKey(text, (key === '<' ? 'backspace' : key) as KeypadKey, options), '')

describe('keypad', () => {
  it('types digits and one comma, up to 8 digits and 3 places, with no leading zeros', () => {
    // Stock-Count 70 · case 01
    expect(type('12,5')).toBe('12,5')
    expect(type('0')).toBe('0')
    expect(type('007')).toBe('7')
    expect(type(',5')).toBe('0,5')
    expect(type('1,2,3')).toBe('1,23')
    expect(type('1,23456')).toBe('1,234')
    expect(type('123456789')).toBe('12345678')
    expect(type('12<')).toBe('1')
    expect(type('1<<')).toBe('')
    // Grams and milliliters are whole
    expect(type('1,5', { decimals: false })).toBe('15')
  })

  it('replaces the saved value with the first digit, and erases from it', () => {
    // Stock-Count 70 · case 01
    expect(pressKey('48', '5', { replace: true })).toBe('5')
    expect(pressKey('48', ',', { replace: true })).toBe('0,')
    expect(pressKey('48', 'backspace', { replace: true })).toBe('4')
  })

  it('goes from the typed text to the decimal of the API and back', () => {
    // Stock-Count 70 · case 02
    expect(['', '5', '5,', '0,25'].map(toQuantity)).toEqual([null, '5', '5', '0.25'])
    expect([null, '3.000', '0.500', '1200.250'].map(fromQuantity)).toEqual(['', '3', '0,5', '1200,25'])
    expect(['', '1234,5', '0,', '12345678'].map(formatTyped)).toEqual(['', '1.234,5', '0,', '12.345.678'])
  })

  it('adjusts by the step of the unit and never goes below zero', () => {
    // Stock-Count 70 · case 03
    expect((['un', 'kg', 'l', 'g', 'ml'] as const).map((unit) => quickStep({ unit, packageId: null }))).toEqual(['1', '0.1', '0.1', '50', '50'])
    expect(quickStep({ unit: null, packageId: BOX_12.id })).toBe('1')
    expect(adjustTyped('', '1', 1)).toBe('1')
    expect(adjustTyped('2,5', '0.1', 1)).toBe('2,6')
    expect(adjustTyped('0,05', '0.1', -1)).toBe('0')
    expect(adjustTyped('99999999', '1', 1)).toBe('99999999')
  })

  it('refuses a fraction of a gram, typed or from a package', () => {
    // Stock-Count 70 · case 01
    const flour = PENDING_ITEM.item
    expect(inexactMessage({ quantity: '0.5', unit: 'g', packageId: null }, flour)).toBe('Use gramas ou mililitros inteiros.')
    expect(inexactMessage({ quantity: '0.125', unit: 'kg', packageId: null }, flour)).toBeNull()
    expect(inexactMessage({ quantity: '0.5', unit: null, packageId: flour.packages[0]!.id }, flour)).toBeNull()
    expect(inexactMessage({ quantity: '0.5', unit: 'un', packageId: null }, executionItem().item)).toBeNull()
  })

  it('says a part in words, with the name of a package that is not active any more', () => {
    // Stock-Count 70 · case 08
    const item = executionItem()
    expect(partText({ quantity: '3.000', unit: null, packageId: BOX_12.id }, item)).toBe('3 × Caixa')
    expect(partText({ quantity: '1250', unit: 'g', packageId: null }, item)).toBe('1.250 g')
    expect(partText({ quantity: '3', unit: null, packageId: BOX_12.id }, { ...item, item: { ...item.item, packages: [] } })).toBe('3 × Caixa')
  })
})
