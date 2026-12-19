import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest'

import { option, TINS_REF } from '../purchase.fixtures'
import { purchaseService } from '../service'
import PurchaseItemSearchField from './PurchaseItemSearchField.vue'

let wrapper: VueWrapper | undefined

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

async function mountField(props: Record<string, unknown> = {}) {
  wrapper = mount(PurchaseItemSearchField, {
    props,
    attachTo: document.body,
    global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
  })
  await flushPromises()
}

async function type(term: string): Promise<void> {
  vi.useFakeTimers()
  await wrapper!.get('input').setValue(term)
  await vi.advanceTimersByTimeAsync(350)
  vi.useRealTimers()
  await flushPromises()
}

const optionNodes = () => [...document.querySelectorAll<HTMLElement>('[role="option"]')]

describe('PurchaseItemSearchField (Purchasing 06 §9.5)', () => {
  it('does not search with one character and searches with two', async () => {
    // case 41
    const search = vi.spyOn(purchaseService, 'listPurchaseItemOptions').mockResolvedValue([])
    await mountField()

    await type('m')
    expect(search).not.toHaveBeenCalled()

    await type('mi')
    expect(search).toHaveBeenCalledWith('mi')
  })

  it('shows an item already in the purchase disabled with "Já na compra"', async () => {
    // case 42
    vi.spyOn(purchaseService, 'listPurchaseItemOptions').mockResolvedValue([option()])
    await mountField({ existingKeys: [TINS_REF.id] })

    await type('milho')

    expect(optionNodes()[0]!.getAttribute('aria-disabled')).toBe('true')
    expect(optionNodes()[0]!.textContent).toContain('Já na compra')
  })

  it('explains that semi-prepared items do not enter purchases when nothing is found', async () => {
    // case 43
    vi.spyOn(purchaseService, 'listPurchaseItemOptions').mockResolvedValue([])
    await mountField()

    await type('xyz')

    expect(document.body.textContent).toContain('Nenhum insumo encontrado. Semi-preparados não entram em compras.')
  })

  it('emits the chosen option', async () => {
    vi.spyOn(purchaseService, 'listPurchaseItemOptions').mockResolvedValue([option()])
    await mountField()
    await type('milho')

    optionNodes()[0]!.click()
    await flushPromises()

    expect(wrapper!.emitted('select')?.[0]?.[0]).toMatchObject({ item: { id: TINS_REF.id } })
  })
})
