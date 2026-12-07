import { describe, expect, it } from 'vitest'

import { PURCHASES_EMPTY, PURCHASES_READY, STOCK_EMPTY, STOCK_READY } from '../fixtures'

import { buildAlerts } from './useAlertStrip'

describe('buildAlerts', () => {
  it('lists the five alerts above zero, in the order of decision 73, with the plural right', () => {
    // Dashboard 15 §10, case 1
    const alerts = buildAlerts(STOCK_READY, PURCHASES_READY.pendings)

    expect(alerts.map((alert) => alert.text)).toEqual(['4 insumos zerados', '1 lote vencido', '2 contagens atrasadas', 'Fechamento incompleto'])
  })

  it('nothing pending: no alert, so the strip does not show', () => {
    expect(buildAlerts(STOCK_EMPTY, PURCHASES_EMPTY.pendings)).toEqual([])
  })

  it('one answer only: the alerts of that answer, the other side is missing', () => {
    expect(buildAlerts(STOCK_READY, undefined).map((alert) => alert.key)).toEqual(['out', 'expired'])
    expect(buildAlerts(undefined, PURCHASES_READY.pendings).map((alert) => alert.key)).toEqual(['overdue', 'closing'])
  })

  it('singular and plural of a count of one', () => {
    const one = { ...PURCHASES_READY.pendings, counts_overdue: 1, incomplete_closing: null }
    expect(buildAlerts(undefined, one).map((alert) => alert.text)).toEqual(['1 contagem atrasada'])
  })
})
