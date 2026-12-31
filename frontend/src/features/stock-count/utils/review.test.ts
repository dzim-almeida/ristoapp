// Tests of utils/review.ts.
import { describe, expect, it } from 'vitest'

import type { ExecutionEvent } from '@/features/stock-count/types'

import { NOW, PENDINGS } from '@/features/stock-count/test-support/fixtures'
import {
  adjustmentTone,
  cutText,
  enteredExpected,
  expectedWithEntry,
  formatSigned,
  labelTotals,
  labelsText,
  pendingReason,
  pendingReprintLots,
  pendingTitle,
  purchaseText,
  warningText,
} from './review'

describe('formatSigned and adjustmentTone', () => {
  it('writes the sign of every value, never a red value without it', () => {
    // Stock-Count 11 · case 02
    expect(formatSigned('-7.000', 'quantity', 'un')).toBe('\u22127 un')
    expect(formatSigned('3.000', 'quantity', 'un')).toBe('+3 un')
    expect(formatSigned('0.000', 'quantity', 'un')).toBe('igual')
    expect(formatSigned('2.300', 'quantity', 'l')).toBe('+2,3 L')
    expect(formatSigned('-14.58', 'percent')).toBe('\u221214,58%')
    expect(formatSigned('-87.50', 'money')).toBe('\u2212R$ 87,50')
    expect(formatSigned('38', 'money')).toBe('+R$ 38,00')
    expect(formatSigned('0.00', 'money')).toBe('R$ 0,00')
  })

  it('reads shortage red, surplus green and zero neutral', () => {
    // Stock-Count 11 · case 03
    expect(adjustmentTone('-7.000')).toBe('danger')
    expect(adjustmentTone('3.000')).toBe('success')
    expect(adjustmentTone('0.000')).toBe('neutral')
    expect(adjustmentTone(null)).toBe('neutral')
  })
})

describe('labels in the count (Stock-Count 19)', () => {
  it('sums the labels and the pots of the count and of each group', () => {
    // Stock-Count 19 · case 17
    const a = { id: 'a', name: 'A' }
    const b = { id: 'b', name: 'B' }
    const { total, byGroup } = labelTotals([
      { labels_read: 3, pots_weighed: 1, groups: [a] },
      { labels_read: 2, pots_weighed: 0, groups: [a, b] },
      { labels_read: 0, pots_weighed: 0, groups: [] },
    ])
    expect(total).toEqual({ labels: 5, pots: 1 })
    expect(byGroup.get('a')).toEqual({ labels: 5, pots: 1 })
    expect(byGroup.get('b')).toEqual({ labels: 2, pots: 0 })
    expect(labelsText({ labels: 0, pots: 0 })).toBe('sem etiquetas')
    expect(labelsText({ labels: 28, pots: 0 })).toBe('28 etiquetas lidas')
    expect(labelsText({ labels: 1, pots: 0 })).toBe('1 etiqueta lida')
    expect(labelsText({ labels: 13, pots: 3 })).toBe('13 etiquetas · 3 potes')
  })

  it('says the cut: now on the first submission, the one written on a new one', () => {
    // Stock-Count 19 · case 11
    expect(cutText(null, NOW)).toBe('ao finalizar, hoje (24/11/2026)')
    expect(cutText('2026-11-23T17:10:00Z', NOW)).toBe('23/11/2026 às 14:10')
  })
})

describe('pendings and warnings (Stock-Count 19)', () => {
  it('says the reason of each pending and the title of a label', () => {
    // Stock-Count 19 · case 12
    const [recount, surplus, label] = PENDINGS.required
    expect(pendingReason(recount!, 'un')).toBe('o estoque mudou depois que você contou (outra contagem gravou este insumo)')
    expect(pendingReason({ ...recount!, reason: 'no_marker' }, 'un')).toBe('a medição é de antes da série: meça de novo')
    expect(pendingReason(surplus!, 'un')).toBe('sobra acima da tolerância de 2,25 un')
    expect(pendingTitle(label!)).toBe('Porção 3 de Molho de Pimenta Artesanal')
  })

  it('says the four warnings, and whether a purchase enters the expected', () => {
    // Stock-Count 19 · case 15
    const texts = PENDINGS.warnings.map((warning) => warningText(warning, PENDINGS.cut_at, 'un'))
    expect(texts.map((text) => text.title)).toEqual([
      'Consumo real abaixo do estimado: Suco Integral de Laranja 1 L',
      'OP-0112 aberta no corte',
      'OP-0113 concluída durante a medição',
      'Entrada lançada depois da contagem: Refrigerante Cola Lata 350 ml',
    ])
    expect(texts[0]!.text).toBe('Saíram 2 un e as OPs estimam 6 un. Falta lançar uma compra?')
    expect(texts[3]!.text).toBe('Refrigerante Cola Lata 350 ml, 10 un, recebida antes: entra no esperado.')
    const after = { ...PENDINGS.warnings[3]!, received_at: '2026-11-24T15:00:00Z' }
    expect(enteredExpected(after, PENDINGS.cut_at)).toBe(false)
    expect(purchaseText(after, PENDINGS.cut_at, 'un')).toContain('recebida depois: fica para a semana seguinte.')
    // The API sends the balance at the marker (Stock-Count 51 §6.2): the entry is not in it
    expect(expectedWithEntry('6.000', 2)).toBe('6 + entrada 2')
  })
})

describe('the new label of a pot accepted above its balance (Stock-Count 32 Revisão 14)', () => {
  const EVENT_ID = '9c9c9c9c-9c9c-4c9c-8c9c-9c9c9c9c9c9c'
  const pot = (lotCode: string, details: Record<string, unknown>): ExecutionEvent => ({
    id: EVENT_ID,
    event_type: 'pot_accepted',
    item: null,
    actor_name: 'Carlos André',
    reason: 'Peso acima do saldo.',
    details: { lot_code: lotCode, label: 'Pote 1', ...details },
    created_at: '2026-11-24T13:02:00Z',
  })
  const other = (eventType: string): ExecutionEvent => ({ ...pot('LT-0001', {}), event_type: eventType, reason: null, details: null })

  it('lists the lot of a pot whose new label waits for its print, once per lot', () => {
    const events = [
      pot('LT-0412', { reissue_label: true, label_pending: true }),
      pot('LT-0412', { reissue_label: true, label_pending: true }),
      pot('LT-0413', { reissue_label: true, label_pending: false }),
      pot('LT-0414', { reissue_label: false, label_pending: true }),
      pot('LT-0415', { reissue_label: true }),
      other('validated'),
    ]
    expect(pendingReprintLots(events)).toEqual(['LT-0412'])
  })

  it('reads nothing from the other events, even with the same fields', () => {
    expect(pendingReprintLots([other('validated'), { ...other('reversed'), details: { reissue_label: true, label_pending: true, lot_code: 'LT-0500' } }])).toEqual([])
  })
})
