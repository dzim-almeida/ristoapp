import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { useLabelPrint, type PrintableLabel } from './useLabelPrint'

function label(key: string): PrintableLabel {
  return {
    key,
    title: `MOLHO - ${key}`,
    lotLine: 'Lote OP-2026-084',
    producedLine: 'Fabricação: 03/11/26 14:32',
    expiryLine: 'VALIDADE 06/11/26 14:32',
    qrValue: `https://app.ristoapp.com.br/l/7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e5f?p=${key}`,
    footerLines: ['Restaurante Bella Massa'],
  }
}

describe('useLabelPrint', () => {
  let print: ReturnType<typeof vi.fn>
  let pagesWhenPrinted: number

  beforeEach(() => {
    pagesWhenPrinted = -1
    print = vi.fn(() => {
      pagesWhenPrinted = document.querySelectorAll('.label-print-page').length
    })
    vi.stubGlobal('print', print)
  })
  afterEach(() => {
    window.dispatchEvent(new Event('afterprint'))
    vi.unstubAllGlobals()
  })

  it('renders one page per label and prints once', async () => {
    // case 7
    const { print: printLabels } = useLabelPrint()
    void printLabels([label('1'), label('2'), label('3')])
    await flushPromises()
    expect(print).toHaveBeenCalledTimes(1)
    expect(pagesWhenPrinted).toBe(3)
    expect(document.querySelector('style[data-label-print]')?.textContent).toContain('size: 60mm 40mm')
  })

  it('removes the print container after afterprint', async () => {
    // case 8
    const { print: printLabels } = useLabelPrint()
    const done = printLabels([label('1')])
    await flushPromises()
    expect(document.querySelector('.label-print-root')).not.toBeNull()
    window.dispatchEvent(new Event('afterprint'))
    await done
    expect(document.querySelector('.label-print-root')).toBeNull()
    expect(document.querySelector('style[data-label-print]')).toBeNull()
    expect(document.body.classList.contains('is-printing-labels')).toBe(false)
  })

  it('is printing until the print dialog closes', async () => {
    // case 9
    const { print: printLabels, printing } = useLabelPrint()
    expect(printing.value).toBe(false)
    const done = printLabels([label('1')])
    expect(printing.value).toBe(true)
    await flushPromises()
    expect(document.body.classList.contains('is-printing-labels')).toBe(true)
    window.dispatchEvent(new Event('afterprint'))
    await done
    expect(printing.value).toBe(false)
  })

  it('does not print an empty list', async () => {
    // case 10
    const { print: printLabels } = useLabelPrint()
    await printLabels([])
    expect(print).not.toHaveBeenCalled()
    expect(document.querySelector('.label-print-root')).toBeNull()
  })
})
