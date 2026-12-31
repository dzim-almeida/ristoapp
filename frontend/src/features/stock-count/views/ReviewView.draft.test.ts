import { flushPromises } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'

import { stockCountService } from '../service'
import { PENDINGS } from '../test-support/fixtures'
import { button, buttonIn, CLEAR, mountView, openPendings, pendingCard, reveal, router, SENT, setupReviewView, SURPLUS, validateButton, wrapper } from '../test-support/review-view-harness'

const indicator = () => wrapper!.find('[data-part="review-draft"]')
const draft = {
  surpluses: [{ item_id: SURPLUS.item.id, kind: 'kept' as const }],
  labels: [],
  pots: [],
  recounts: [],
}

describe('ReviewView · the draft of the decisions (Stock-Count 65)', () => {
  setupReviewView()

  it('brings the decisions back and keeps only the ones that are still pendings', async () => {
    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...PENDINGS, warnings: [] })
    vi.mocked(stockCountService.getReviewDraft).mockResolvedValue({
      version: 2,
      draft: { ...draft, surpluses: [...draft.surpluses, { item_id: 'gone', kind: 'kept' }] },
      updated_at: '2026-11-24T12:30:00Z',
      updated_by_name: 'Marina Alves',
    })
    await mountView()
    await openPendings()

    expect(document.querySelector('[data-part="pending"][data-kind="surplus_above_tolerance"]')!.textContent).toContain('Desfazer')
    expect(indicator().text()).toContain('Salvo às')
    await vi.waitFor(() => expect(stockCountService.saveReviewDraft).toHaveBeenCalled(), { timeout: 3000 })
    expect(vi.mocked(stockCountService.saveReviewDraft).mock.lastCall![1]).toEqual({ version: 2, draft })
  })

  it('saves what still waits when the screen is left', async () => {
    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...PENDINGS, warnings: [] })
    await mountView()
    await openPendings()
    const surplus = pendingCard('surplus_above_tolerance')
    await reveal(surplus)
    ;[...surplus.querySelectorAll<HTMLElement>('[role="radio"]')].find((node) => node.textContent?.includes('Manter o estoque atual'))!.click()
    await flushPromises()
    buttonIn(surplus, 'Confirmar')[0]?.click()
    await flushPromises()
    expect(stockCountService.saveReviewDraft).not.toHaveBeenCalled()
    await router.push('/contagem')
    await flushPromises()
    // Stock-Count 66: the decision is not saved yet, so leaving asks
    expect(router.currentRoute.value.params.executionId).toBe(SENT.id)
    expect(document.querySelector('[role="alertdialog"]')!.textContent).toContain('Há decisões que ainda não foram salvas')
    ;[...document.querySelectorAll<HTMLButtonElement>('[role="alertdialog"] button')].find((node) => node.textContent?.trim() === 'Sair')!.click()
    await flushPromises()

    expect(router.currentRoute.value.path).toBe('/contagem')
    expect(stockCountService.saveReviewDraft).toHaveBeenCalledExactlyOnceWith(SENT.id, { version: 0, draft })
  })

  it('leaves without asking when there is nothing to save', async () => {
    await mountView()
    await router.push('/contagem')
    await flushPromises()

    expect(router.currentRoute.value.path).toBe('/contagem')
  })

  it('tells a failed save, retries it, and never holds the validation', async () => {
    vi.mocked(stockCountService.getReviewDraft).mockRejectedValue(new Error('offline'))
    vi.mocked(stockCountService.getPendings).mockResolvedValue(CLEAR)
    await mountView()

    expect(indicator().text()).toContain('Não salvo')
    expect(validateButton().attributes('disabled')).toBeUndefined()
    vi.mocked(stockCountService.getReviewDraft).mockResolvedValue({ version: 0, draft: { ...draft, surpluses: [] }, updated_at: null, updated_by_name: null })
    await button('Tentar novamente')!.trigger('click')
    await flushPromises()

    expect(indicator().text()).not.toContain('Não salvo')
  })
})
