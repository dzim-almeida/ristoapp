import { describe, expect, it } from 'vitest'

import { compareDecimal } from '@/shared/utils/decimal'

import { BOX, declaredLoss, movement, movementItem } from './fixtures'
import type { MovementLot } from './types'
import {
  earlierExpiring,
  typeBadge,
  applyShortcut,
  createdNotice,
  displayPerInput,
  formatAbsoluteMoney,
  formatSignedQuantity,
  formatUnitCost,
  inputToDisplay,
  isExactInBase,
  lossesNoun,
  lossesSinceText,
  lossPlace,
  lossQuantityText,
  lossSituation,
  monthText,
  savedLossText,
  shortDateTime,
  toLossDraft,
  movementsNoun,
  periodRange,
  priceDeviation,
  reversalsText,
  todayText,
  toUnit,
} from './utils'

const local = (year: number, month: number, day: number) => new Date(year, month - 1, day).toISOString()
const NOW = new Date(2026, 9, 13, 15, 0)

describe('periodRange', () => {
  it('takes today from 00:00 to 00:00 of tomorrow, in the browser time zone', () => {
    // Transactions 05 · case 02
    expect(periodRange('hoje', NOW)).toEqual({ createdFrom: local(2026, 10, 13), createdTo: local(2026, 10, 14) })
  })

  it('takes the last 7 days, the month and a custom period, end exclusive', () => {
    // Transactions 05 · case 03
    expect(periodRange('7-dias', NOW)).toEqual({ createdFrom: local(2026, 10, 7), createdTo: local(2026, 10, 14) })
    expect(periodRange('mes', NOW)).toEqual({ createdFrom: local(2026, 10, 1), createdTo: local(2026, 10, 14) })
    expect(periodRange('personalizado', NOW, { from: '2026-10-01', to: '2026-10-13' })).toEqual({
      createdFrom: local(2026, 10, 1),
      createdTo: local(2026, 10, 14),
    })
  })

  it('gives today as YYYY-MM-DD', () => {
    expect(todayText(NOW)).toBe('2026-10-13')
  })
})

describe('formatting', () => {
  it('shows the sign of the quantity and the absolute value', () => {
    expect(formatSignedQuantity('15.000', 'kg')).toBe('+15 kg')
    expect(formatSignedQuantity('-2.450', 'kg')).toBe('-2,45 kg')
    expect(formatAbsoluteMoney('-924.04')).toBe('R$ 924,04')
    expect(formatAbsoluteMoney(null)).toBe('—')
    expect(formatUnitCost('100.0000', 'kg')).toBe('R$ 100,00 / kg')
    expect(formatUnitCost('0.0899', 'g')).toBe('R$ 0,0899 / g')
  })

  it('agrees the nouns with the count', () => {
    expect(movementsNoun(1)).toBe('movimentação')
    expect(movementsNoun(2)).toBe('movimentações')
    expect(reversalsText(1)).toBe('1 estorno')
    expect(reversalsText(12)).toBe('12 estornos')
  })
})

describe('units and prices of the modal', () => {
  it('converts between units of the same quantity', () => {
    // Transactions 06 · case 02
    expect(toUnit('500', 'g', 'kg')).toBe('0.500')
    expect(toUnit('1.5', 'kg', 'g')).toBe('1500.000')
    expect(toUnit('2', 'l', 'l')).toBe('2.000')
  })

  it('measures how far a price is from the last purchase', () => {
    // Transactions 06 · case 03
    expect(priceDeviation('899', '89.90')).toBe(900)
    expect(priceDeviation('40', '100')).toBe(-60)
    expect(priceDeviation('120', '100')).toBe(20)
  })

  it('writes the notice after an Entrada, with the cut when it was received before it', () => {
    // Transactions 20 · case 03
    const at = (iso: string) => movement({ effective_at: iso })
    const cut = new Date(2026, 10, 29, 23, 0).toISOString()
    expect(createdNotice(at(new Date(2026, 10, 28, 10, 0).toISOString()), cut)).toBe(
      'Entrada registrada. Ela foi recebida antes do corte de 29/11, que já foi validado: a diferença aparece na contagem seguinte.',
    )
    expect(createdNotice(at(cut), cut)).toContain('antes do corte de 29/11')
    expect(createdNotice(at(new Date(2026, 10, 30, 8, 0).toISOString()), cut)).toBe('Entrada registrada.')
    expect(createdNotice(at(cut), null)).toBe('Entrada registrada.')
  })
})

describe('packages of the entry (Transactions 09)', () => {
  const filet = movementItem()

  it('brings a typed quantity to the display unit through a unit or a package', () => {
    // Transactions 09 · case 01
    expect(inputToDisplay('2', { package: BOX }, filet)).toBe('24.000')
    expect(inputToDisplay('500', { unit: 'g' }, filet)).toBe('0.500')
  })

  it('tells how many display units one typed unit or package is worth', () => {
    // Transactions 09 · case 02
    expect(compareDecimal(displayPerInput({ package: BOX }, filet), '12')).toBe(0)
    expect(compareDecimal(displayPerInput({ unit: 'g' }, filet), '0.001')).toBe(0)
  })

  it('accepts whole grams and units with up to three places only', () => {
    // Transactions 09 · case 03
    expect(isExactInBase('999.9999', 'g')).toBe(false)
    expect(isExactInBase('1000.0000', 'g')).toBe(true)
    expect(isExactInBase('5.0010', 'un')).toBe(true)
    expect(isExactInBase('2.5005', 'un')).toBe(false)
  })
})

describe('quantity shortcuts (Transactions 10)', () => {
  it('adds the shortcut to the typed quantity, in its places', () => {
    // Transactions 10 · case 01 (compared as numbers: the places follow the field)
    expect(compareDecimal(applyShortcut(null, '5', 3), '5')).toBe(0)
    expect(applyShortcut('2', '1', 0)).toBe('3')
    expect(compareDecimal(applyShortcut('0.5', '1', 3), '1.5')).toBe(0)
  })
})

describe('lots in the Saída (Transactions 14)', () => {
  const lot = (code: string, expiresAt: string, fields: Partial<MovementLot> = {}): MovementLot => ({
    id: `7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e${code.slice(-2)}`,
    code,
    item: { id: '5a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d', name: 'Molho de Tomate Base' },
    expires_at: expiresAt,
    status: 'valid',
    balance: '5.000',
    separated_quantity: '0.000',
    conservation_mode: { name: 'Refrigerado', temperature_range: 'até 4 °C' },
    ...fields,
  })
  const EARLY = lot('OP-2026-079', '2026-11-04T23:00:00Z', { status: 'expiring' })
  const CHOSEN = lot('OP-2026-084', '2026-11-06T17:32:00Z')

  it('finds a stored valid lot that expires before the chosen one (case 6)', () => {
    expect(earlierExpiring(CHOSEN, [EARLY, CHOSEN])?.code).toBe('OP-2026-079')
    expect(earlierExpiring(EARLY, [EARLY, CHOSEN])).toBeNull()
  })

  it('ignores expired, depleted and fully separated lots', () => {
    expect(earlierExpiring(CHOSEN, [{ ...EARLY, status: 'expired' }, CHOSEN])).toBeNull()
    expect(earlierExpiring(CHOSEN, [{ ...EARLY, balance: '2.000', separated_quantity: '2.000' }, CHOSEN])).toBeNull()
  })

  it('labels the Saída of an order "Consumo em produção" and the old manual one "Saída" (J03)', () => {
    expect(typeBadge('production_use', 'production').label).toBe('Consumo em produção')
    expect(typeBadge('production_use', null).label).toBe('Saída')
    expect(typeBadge('waste', 'production').label).toBe('Descarte')
    expect(typeBadge('waste', null).label).toBe('Perda')
  })

  it('reads "Consumo de vendas" for a sale line and "Estorno" for its reversal', () => {
    // Transactions 17 · case 05, labels of Transactions 20
    expect(typeBadge('sale_consumption', 'sales').label).toBe('Consumo de vendas')
    expect(typeBadge('reversal', 'sales').label).toBe('Estorno')
  })
})

describe('declared losses (Transactions 20)', () => {
  it('words the situation of each loss with its tone (case 09)', () => {
    const count = { id: '0c8a3b1e-6f2d-4e7a-9b3c-5d1e2f3a4b5c', code: 'CT-0041' }
    expect(lossSituation(declaredLoss())).toEqual({ label: 'Em aberto', tone: 'info' })
    expect(lossSituation(declaredLoss({ situation: 'counted', count }))).toEqual({
      label: 'Na contagem · CT-0041 validada',
      tone: 'success',
    })
    expect(lossSituation(declaredLoss({ situation: 'exceeds', count }))).toEqual({
      label: 'Maior que a saída · CT-0041 validada',
      tone: 'amber',
    })
    expect(lossSituation(declaredLoss({ situation: 'cancelled' }))).toEqual({ label: 'Cancelada', tone: 'neutral' })
  })

  it('writes the quantity, the place, the nouns and the dates of the tab', () => {
    expect(lossQuantityText(declaredLoss({ quantity: '0.500', unit: 'kg' }))).toBe('0,5 kg')
    expect(lossPlace(declaredLoss({ from_device: true }))).toBe('Aparelho')
    expect(lossPlace(declaredLoss({ from_device: false }))).toBe('App')
    expect(lossesNoun(1)).toBe('perda')
    expect(lossesNoun(3)).toBe('perdas')
    expect(lossesSinceText({ since: new Date(2026, 10, 29, 23, 0).toISOString() })).toBe('desde o corte de 29/11')
    expect(lossesSinceText({ since: null })).toBe('desde sempre')
    expect(monthText('2026-11')).toBe('em novembro')
    expect(shortDateTime(new Date(2026, 11, 3, 14, 20).toISOString())).toBe('03/12 às 14:20')
    expect(savedLossText({ ...declaredLoss({ quantity: '2.000' }), item: { id: 'x', name: 'Tomate', unit: 'kg' } })).toBe(
      '2 kg de Tomate',
    )
  })

  it('hands the dialog the count code only once a count explained the loss', () => {
    const count = { id: '0c8a3b1e-6f2d-4e7a-9b3c-5d1e2f3a4b5c', code: 'CT-0041' }
    expect(toLossDraft(declaredLoss()).countCode).toBeNull()
    expect(toLossDraft(declaredLoss({ situation: 'counted', count })).countCode).toBe('CT-0041')
    expect(toLossDraft(declaredLoss({ situation: 'exceeds', count })).countCode).toBe('CT-0041')
    expect(toLossDraft(declaredLoss())).toMatchObject({ quantity: '2.000', unit: 'kg', cause: 'spoiled', actorName: 'Rafael Souza' })
  })
})
