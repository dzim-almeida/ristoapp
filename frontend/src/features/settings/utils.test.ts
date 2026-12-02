import { describe, expect, it } from 'vitest'

import { formatHistoryValue, formatNotificationCreated, formatNotificationDue, formatPrintTest, historyFieldLabel } from './utils'

describe('settings utils', () => {
  it.each([
    ['cmv_alert_above', '35.00', '35,00%'],
    ['default_markup', '2.80', '2,80'],
    ['critical_stock_percent', '50', '50% do mínimo'],
    ['expiring_soon_hours', '24', '24 h'],
    ['address.zip_code', '63500000', '63500-000'],
    ['phone', '8534125678', '(85) 3412-5678'],
    ['trade_name', null, '—'],
    ['address.city', 'Iguatu', 'Iguatu'],
  ])('formats %s = %s as "%s"', (field, value, text) => {
    // Settings 05 §4.5
    expect(formatHistoryValue(field, value)).toBe(text)
  })

  it('names the fields in Portuguese', () => {
    expect(historyFieldLabel('default_markup')).toBe('Markup padrão')
    expect(historyFieldLabel('address.city')).toBe('Cidade')
  })

  it('writes the last test print relative to today', () => {
    const now = new Date(2026, 11, 2, 15, 0)
    expect(formatPrintTest(new Date(2026, 11, 2, 9, 5).toISOString(), now)).toBe('hoje, 09:05')
    expect(formatPrintTest(new Date(2026, 10, 28, 7, 0).toISOString(), now)).toBe('28/11, 07:00')
  })

  it('writes when a lot expires, from due_at in the browser time zone (Settings 06 case 4)', () => {
    const now = new Date(2026, 11, 2, 15, 0)
    const at = (day: number, hour: number, minute: number) => new Date(2026, 11, day, hour, minute).toISOString()
    expect(formatNotificationDue(at(3, 8, 40), now)).toBe('Vence amanhã às 08:40')
    expect(formatNotificationDue(at(2, 18, 0), now)).toBe('Vence hoje às 18:00')
    expect(formatNotificationDue(at(1, 16, 12), now)).toBe('Venceu ontem às 16:12')
    expect(formatNotificationDue(at(2, 9, 0), now)).toBe('Venceu hoje às 09:00')
    expect(formatNotificationDue(at(5, 9, 0), now)).toBe('Vence em 05/12 às 09:00')
  })

  it('writes when a notification was created', () => {
    const now = new Date(2026, 11, 2, 15, 0)
    expect(formatNotificationCreated(new Date(2026, 11, 2, 7, 55).toISOString(), now)).toBe('Hoje, 07:55')
    expect(formatNotificationCreated(new Date(2026, 11, 1, 16, 12).toISOString(), now)).toBe('Ontem, 16:12')
    expect(formatNotificationCreated(new Date(2026, 10, 28, 7, 0).toISOString(), now)).toBe('28/11, 07:00')
  })
})
