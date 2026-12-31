// ReviewView: the pendings, the labels not found and the recount marks of the drawer.
import { flushPromises } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'

import { PENDINGS, RESULT_ITEMS, SEMI_ITEM } from '../test-support/fixtures'
import { stockCountService } from '../service'
import {
  CLEAR,
  LABEL,
  RECOUNT,
  SURPLUS,
  buttonIn,
  mountView,
  openPendings,
  pendingCard,
  resolveSurplusAndLabel,
  reveal,
  setupReviewView,
  validateButton,
  wrapper,
} from '../test-support/review-view-harness'

setupReviewView()

describe('ReviewView', () => {
  it('keeps "Validar e baixar" off with a pending and turns it on once all are resolved', async () => {
    // Stock-Count 19 · case 20
    vi.mocked(stockCountService.getPendings).mockResolvedValue(PENDINGS)
    await mountView()
    expect(validateButton().attributes()).toHaveProperty('disabled')
    wrapper!.unmount()

    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...PENDINGS, required: [SURPLUS, LABEL] })
    await mountView()
    expect(validateButton().attributes()).toHaveProperty('disabled')
    await resolveSurplusAndLabel()
    expect(document.querySelector('[data-part="pendings-resolved"]')!.textContent).toBe('2 de 2 resolvidas')
    expect(wrapper!.get('[data-part="pendings-banner"]').text()).toContain('2 pendências resolvidas')
    expect(validateButton().attributes()).not.toHaveProperty('disabled')
  })

  it('shows the items the closing left unmeasured without blocking "Validar e baixar" (Stock-Count 32 §10.2, decision 145)', async () => {
    vi.mocked(stockCountService.getPendings).mockResolvedValue(CLEAR)
    await mountView()
    const without = validateButton().attributes('disabled')
    expect(wrapper!.find('[data-part="closing-missing"]').exists()).toBe(false)
    wrapper!.unmount()

    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...CLEAR, missing_at_closing: [{ id: SEMI_ITEM.item.id, name: 'Molho de tomate' }] })
    await mountView()
    const block = wrapper!.get('[data-part="closing-missing"]')
    expect(block.text()).toContain('Sem medição no fechamento')
    expect(block.text()).toContain('Molho de tomate')
    expect(validateButton().attributes('disabled')).toBe(without)
  })

  it('lists the labels not found with the hint, and keeps "Validar e baixar" off until each one is classified (case 03)', async () => {
    // Stock-Count 32 §16 · case 03; decision 154 and Q4C
    const unread = {
      item: { id: RESULT_ITEMS[4]!.id, name: 'Molho de Tomate Rústico' },
      label: { portion_id: '11111111-2222-4333-8444-555555555555', lot_code: 'L-0250', label: 'Porção 4', label_code: 'L-0250-4' },
      portioning: 'portions' as const,
      quantity: '1.000',
      lot_expired: true,
      suggested: 'discarded' as const,
    }
    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...PENDINGS, required: [], unread_labels: [unread] })
    await mountView()
    expect(validateButton().attributes()).toHaveProperty('disabled')
    await openPendings()
    const card = document.querySelector<HTMLElement>('[data-part="unread-label"]')!
    await reveal(card)
    expect(card.querySelector('[data-part="suggested"]')!.textContent).toContain('Sugerida')
    expect(card.textContent).toContain('Descartada')
    expect(document.querySelector('[data-part="pendings-resolved"]')!.textContent).toBe('0 de 1 resolvidas')
  })

  it('previews the pendings with the label discarded, and lists what is left to classify from the preview (Stock-Count 16, Revisão 12)', async () => {
    // Stock-Count 32 D4; Stock-Count 16, Revisão 12
    const expired = {
      item: { id: RESULT_ITEMS[4]!.id, name: 'Molho de Tomate Rústico' },
      label: { portion_id: '11111111-2222-4333-8444-555555555555', lot_code: 'L-0250', label: 'Porção 4', label_code: 'L-0250-4' },
      portioning: 'portions' as const,
      quantity: '1.000',
      lot_expired: true,
      suggested: 'discarded' as const,
    }
    const fresh = { ...expired, label: { ...expired.label, portion_id: '22222222-3333-4444-8555-666666666666', label_code: 'L-0250-5' }, lot_expired: false, suggested: 'left_without_reading' as const }
    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...PENDINGS, required: [], unread_labels: [expired, fresh] })
    const preview = vi.spyOn(stockCountService, 'previewPendings').mockResolvedValue({ ...PENDINGS, required: [], unread_labels: [fresh], discarded_labels: [expired] })
    await mountView()
    await openPendings()
    const card = document.querySelector<HTMLElement>('[data-part="unread-label"][data-suggested="discarded"]')!
    await reveal(card)
    ;[...card.querySelectorAll<HTMLElement>('[role="radio"]')].find((item) => item.textContent?.includes('Descartada'))!.click()
    await flushPromises()
    const textarea = card.querySelector<HTMLTextAreaElement>('textarea')!
    textarea.value = 'Porção vencida, descartada antes da contagem.'
    textarea.dispatchEvent(new Event('input'))
    await flushPromises()
    buttonIn(card, 'Confirmar')[0]!.click()
    await flushPromises()

    expect(preview).toHaveBeenLastCalledWith(expect.any(String), [expired.label.portion_id])
    const cards = [...document.querySelectorAll<HTMLElement>('[data-part="unread-label"]')]
    expect(cards.map((node) => node.getAttribute('data-suggested'))).toEqual(['left_without_reading', 'discarded'])
    expect(document.querySelector('[data-part="pendings-resolved"]')!.textContent).toBe('1 de 2 resolvidas')
  })

  it('keeps "Validar e baixar" off while the preview of the discards is unanswered or refused (Stock-Count 32, Revisão do pote)', async () => {
    const expired = {
      item: { id: RESULT_ITEMS[4]!.id, name: 'Molho de Tomate Rústico' },
      label: { portion_id: '11111111-2222-4333-8444-555555555555', lot_code: 'L-0250', label: 'Porção 4', label_code: 'L-0250-4' },
      portioning: 'portions' as const,
      quantity: '1.000',
      lot_expired: true,
      suggested: 'discarded' as const,
    }
    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...PENDINGS, required: [], unread_labels: [expired] })
    let refuse!: (error: Error) => void
    const preview = vi.spyOn(stockCountService, 'previewPendings').mockImplementationOnce(() => new Promise((_resolve, reject) => (refuse = reject)))
    await mountView()
    await openPendings()
    const card = document.querySelector<HTMLElement>('[data-part="unread-label"]')!
    await reveal(card)
    ;[...card.querySelectorAll<HTMLElement>('[role="radio"]')].find((item) => item.textContent?.includes('Descartada'))!.click()
    await flushPromises()
    const textarea = card.querySelector<HTMLTextAreaElement>('textarea')!
    textarea.value = 'Porção vencida, descartada antes da contagem.'
    textarea.dispatchEvent(new Event('input'))
    await flushPromises()
    buttonIn(card, 'Confirmar')[0]!.click()
    await flushPromises()
    expect(validateButton().attributes()).toHaveProperty('disabled')

    refuse(new Error('refused'))
    await flushPromises()
    expect(validateButton().attributes()).toHaveProperty('disabled')
    const alert = wrapper!.get('[data-part="preview-error"]')
    expect(alert.text()).toContain('Não foi possível conferir os descartes.')

    preview.mockResolvedValue({ ...PENDINGS, required: [], unread_labels: [], discarded_labels: [expired] })
    await alert.findAll('button').find((node) => node.text() === 'Tentar novamente')!.trigger('click')
    await flushPromises()
    expect(wrapper!.find('[data-part="preview-error"]').exists()).toBe(false)
    expect(validateButton().attributes()).not.toHaveProperty('disabled')
  })

  it('says why it cannot validate when the pendings cannot be read', async () => {
    // Stock-Count 19 §10.2: without the pendings, the validation stays off
    vi.mocked(stockCountService.getPendings).mockRejectedValueOnce(new Error('Network Error')).mockResolvedValue(CLEAR)
    await mountView()
    expect(wrapper!.get('[data-part="pendings-error"]').text()).toContain('Não foi possível carregar as pendências.')
    expect(validateButton().attributes()).toHaveProperty('disabled')
    await wrapper!.get('[data-part="pendings-error"]').findAll('button').find((node) => node.text() === 'Tentar novamente')!.trigger('click')
    await flushPromises()
    expect(wrapper!.find('[data-part="pendings-error"]').exists()).toBe(false)
    expect(validateButton().attributes()).not.toHaveProperty('disabled')
  })

  it('marks a recount pending instead of asking it, and counts it as resolved (pending item 16)', async () => {
    // Stock-Count 19 §9.6: a recount is never resolved on the screen; the mark leaves the pending to the new round
    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...PENDINGS, required: [RECOUNT] })
    await mountView()
    await openPendings()
    buttonIn(pendingCard('recount'), 'Recontagem')[0]!.click()
    await flushPromises()
    expect(pendingCard('recount').querySelector('[data-part="recount-marked"]')!.textContent).toContain('Marcado para recontagem')
    expect(document.querySelector('[role="dialog"]')!.textContent).not.toContain('Rodada 1 → 2')
    buttonIn(pendingCard('recount'), 'Desfazer')[0]!.click()
    await flushPromises()
    expect(pendingCard('recount').querySelector('[data-part="recount-marked"]')).toBeNull()
  })
})
