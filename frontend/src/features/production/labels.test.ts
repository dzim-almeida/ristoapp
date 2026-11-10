import { describe, expect, it } from 'vitest'

import { lotLabels } from './labels'
import type { LotLabels } from './types'

const LOT_ID = '7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e5f'

const SOURCE: LotLabels = {
  lot_id: LOT_ID,
  code: 'OP-2026-084',
  item_name: 'Molho de Tomate Base',
  unit: 'l',
  produced_at: '2026-11-03T17:32:00Z',
  expires_at: '2026-11-06T17:32:00Z',
  conservation_mode_name: 'Refrigerado',
  temperature_range: 'até 4 °C',
  responsible_name: 'Ana Souza',
  lot_quantity: '9.500',
  labels: [
    {
      portion_id: '11111111-1111-4111-8111-111111111111',
      portion_number: 2,
      label: 'Porção 2 de 4',
      quantity: '2.000',
      status: 'stored',
      printable: true,
      not_printable_reason: null,
      last_printed_at: null,
      last_printed_by_name: null,
      print_count: 0,
    },
    {
      portion_id: '22222222-2222-4222-8222-222222222222',
      portion_number: 5,
      label: 'Restante',
      quantity: '1.500',
      status: 'stored',
      printable: true,
      not_printable_reason: null,
      last_printed_at: null,
      last_printed_by_name: null,
      print_count: 0,
    },
  ],
}

describe('lotLabels', () => {
  it('builds each label of the lot with the lines of the frame 537-2', () => {
    // case 9
    const [first, remainder] = lotLabels(SOURCE, SOURCE.labels, 'Restaurante Bella Massa', 'https://app.ristoapp.com.br')

    expect(first).toMatchObject({
      key: '11111111-1111-4111-8111-111111111111',
      title: 'MOLHO DE TOMATE BASE - 2 L',
      lotLine: 'Lote OP-2026-084',
      portionLine: 'Porção 2 de 4',
      conservationLine: 'Refrigerado (até 4 °C)',
      qrValue: `https://app.ristoapp.com.br/l/${LOT_ID}?p=2&q=2L`,
      footerLines: ['Resp.: Ana Souza · Lote 9,5 L', 'Restaurante Bella Massa'],
    })
    expect(first!.producedLine).toMatch(/^Fabricação: \d{2}\/\d{2}\/\d{2} \d{2}:\d{2}$/)
    expect(first!.expiryLine).toMatch(/^VALIDADE \d{2}\/\d{2}\/\d{2} \d{2}:\d{2}$/)
    // Decimal comma in the title; the QR keeps the quantity readable
    expect(remainder!.title).toBe('MOLHO DE TOMATE BASE - 1,5 L')
    expect(remainder!.qrValue).toBe(`https://app.ristoapp.com.br/l/${LOT_ID}?p=5&q=1.5L`)
  })
})
