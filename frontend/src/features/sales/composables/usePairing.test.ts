import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { ApiError } from '@/shared/api/errors'

import { importResult, linkOf, pairingProduct, RECIPE_CALABRESA, RESALE_SUGGESTION } from '../fixtures'
import { salesService } from '../service'
import { usePostingDraftStore } from '../store'
import type { PairingLink, PairingProduct } from '../types'
import { computeCounts, computeCoverage, productRows } from '../utils'
import { usePairing } from './usePairing'

function setup() {
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/', component: { render: () => null } }] })
  let pairing!: ReturnType<typeof usePairing>
  mount(
    defineComponent({
      setup: () => {
        pairing = usePairing()
        return () => null
      },
    }),
    { global: { plugins: [router] } },
  )
  return pairing
}

beforeEach(() => setActivePinia(createPinia()))
afterEach(() => vi.restoreAllMocks())

describe('usePairing', () => {
  it('keeps each row busy until its own save ends', async () => {
    // Code review of Sales 12: one busy key freed the first row when the second save ended
    const first = pairingProduct({ code: '1', key: '1', name: 'PIZZA G' })
    const second = pairingProduct({ code: '2', key: '2', name: 'PIZZA M' })
    const draft = usePostingDraftStore()
    draft.setImport(importResult(), new File(['x'], 'curva.csv'))
    draft.setPairing([first, second])
    const answers: Record<string, (link: PairingLink) => void> = {}
    vi.spyOn(salesService, 'saveLink').mockImplementation(
      (body) => new Promise((resolve) => (answers[body.code] = resolve)),
    )
    const pairing = setup()
    const target = { target_kind: 'recipe' as const, recipe_id: RECIPE_CALABRESA.id }

    const savingFirst = pairing.link(first, target)
    const savingSecond = pairing.link(second, target)
    expect(pairing.busyKeys.value).toEqual(['1', '2'])

    answers['2']!(linkOf(second, { recipe: RECIPE_CALABRESA }))
    await savingSecond
    await flushPromises()
    expect(pairing.busyKeys.value).toEqual(['1'])

    answers['1']!(linkOf(first, { recipe: RECIPE_CALABRESA }))
    await savingFirst
    expect(pairing.busyKeys.value).toEqual([])
  })

  it('ignores many products in one call and takes the pairing that comes back', async () => {
    // Sales 17 · case 01
    const [pizza, soda] = draftWith()
    const ignoredBoth = [pizza, soda].map((product) => ({ ...product, status: 'ignored' as const, link: linkOf(product, { target_kind: 'ignore' }) }))
    const call = vi.spyOn(salesService, 'ignoreProducts').mockResolvedValue({ applied: 2, result: resolved(ignoredBoth) })
    const pairing = setup()

    expect(await pairing.ignoreMany([pizza, soda])).toBe(true)

    expect(call).toHaveBeenCalledWith(productRows(usePostingDraftStore().imported), ['001577', '000210'])
    expect(usePostingDraftStore().pairing!.map((product) => product.status)).toEqual(['ignored', 'ignored'])
    expect(pairing.ignoring.value).toBe(false)
  })

  it('changes nothing when the batch fails', async () => {
    // Sales 17 · case 02
    const [pizza, soda] = draftWith()
    vi.spyOn(salesService, 'ignoreProducts').mockRejectedValue(new ApiError(500, 'INTERNAL_ERROR', 'Erro interno.'))
    const pairing = setup()

    expect(await pairing.ignoreMany([pizza, soda])).toBe(false)

    expect(pairing.ignoreError.value).toBe('Nenhum produto foi ignorado. Erro interno.')
    expect(usePostingDraftStore().pairing!.map((product) => product.status)).toEqual(['pending', 'pending'])
  })

  it('undoes many links in one call and takes the pairing that comes back', async () => {
    // Sales 19 · case 01
    const [pizza, soda] = draftWith({ status: 'ignored' })
    const pending = [pizza, soda].map((product) => ({ ...product, status: 'suggested' as const, link: null, suggestion: SUGGESTION }))
    const call = vi.spyOn(salesService, 'undoLinks').mockResolvedValue({ applied: 2, result: resolved(pending) })
    const pairing = setup()

    expect(await pairing.undoMany([pizza, soda])).toBe(true)

    expect(call).toHaveBeenCalledWith(productRows(usePostingDraftStore().imported), ['001577', '000210'])
    expect(usePostingDraftStore().pairing!.map((product) => product.status)).toEqual(['suggested', 'suggested'])
    expect(pairing.undoing.value).toBe(false)
  })

  it('changes nothing when the undo batch fails', async () => {
    // Sales 19 · case 02
    const [pizza, soda] = draftWith({ status: 'ignored' })
    vi.spyOn(salesService, 'undoLinks').mockRejectedValue(new ApiError(500, 'INTERNAL_ERROR', 'Erro interno.'))
    const pairing = setup()

    expect(await pairing.undoMany([pizza, soda])).toBe(false)

    expect(pairing.undoError.value).toBe('Nenhuma ligação foi desfeita. Erro interno.')
    expect(usePostingDraftStore().pairing!.map((product) => product.status)).toEqual(['ignored', 'ignored'])
  })

  it('brings the suggestion back after undoing a link that came without it', async () => {
    // Sales 17 · case 03: the server sends linked rows without a suggestion
    const [pizza] = draftWith({ status: 'linked', suggestion: null })
    const linked = { ...pizza, link: linkOf(pizza, { recipe: RECIPE_CALABRESA }) }
    usePostingDraftStore().updateProduct(linked)
    vi.spyOn(salesService, 'deleteLink').mockResolvedValue()
    const suggested = { ...pizza, status: 'suggested' as const, link: null, suggestion: SUGGESTION }
    const resolve = vi.spyOn(salesService, 'resolveProducts').mockResolvedValue(resolved([suggested]))
    const pairing = setup()

    await pairing.unlink(linked)

    expect(resolve).toHaveBeenCalledWith([productRows(usePostingDraftStore().imported)[0]])
    expect(usePostingDraftStore().pairing![0]).toMatchObject({ status: 'suggested', suggestion: SUGGESTION, link: null })
  })

  it('goes back to pending when the suggestion cannot be read again', async () => {
    // Sales 17 · case 04
    const [pizza] = draftWith({ status: 'linked', suggestion: null })
    const linked = { ...pizza, link: linkOf(pizza, { recipe: RECIPE_CALABRESA }) }
    usePostingDraftStore().updateProduct(linked)
    vi.spyOn(salesService, 'deleteLink').mockResolvedValue()
    vi.spyOn(salesService, 'resolveProducts').mockRejectedValue(new Error('network'))
    const pairing = setup()

    await pairing.unlink(linked)

    expect(usePostingDraftStore().pairing![0]).toMatchObject({ status: 'pending', link: null })
    expect(pairing.rowErrors.value).toEqual({})
  })
})

const SUGGESTION = { kind: 'recipe' as const, recipe: RECIPE_CALABRESA, item: null, similarity: '0.920', confidence: 'high' as const, reason: 'SIMILAR_NAME' as const }

function resolved(products: PairingProduct[]) {
  return { products, coverage: computeCoverage(products), counts: computeCounts(products) }
}

/** The draft with the two first rows of the upload as pairing products. */
function draftWith(overrides: Partial<PairingProduct> = {}): PairingProduct[] {
  const draft = usePostingDraftStore()
  draft.setImport(importResult(), new File(['x'], 'curva.csv'))
  const products = draft.imported!.rows.slice(0, 2).map((row) =>
    pairingProduct({ code: row.code, key: row.key, name: row.name, quantity: row.quantity, unit_price: row.unit_price, revenue: row.revenue, ...overrides }),
  )
  draft.setPairing(products)
  return products
}


describe('usePairing · resale suggestions', () => {
  it('accepts a resale suggestion as a resale item', async () => {
    // Sales 32 · case 13
    const product = pairingProduct({ status: 'suggested', suggestion: RESALE_SUGGESTION })
    const draft = usePostingDraftStore()
    draft.setImport(importResult(), new File(['x'], 'curva.csv'))
    draft.setPairing([product])
    const save = vi.spyOn(salesService, 'saveLink').mockResolvedValue(linkOf(product, { target_kind: 'resale_item', item: RESALE_SUGGESTION.item }))

    await setup().accept(product)

    expect(save).toHaveBeenCalledWith({
      code: product.code,
      name: product.name,
      target_kind: 'resale_item',
      item_id: RESALE_SUGGESTION.item!.id,
    })
    expect(draft.pairing![0]!.status).toBe('linked')
  })
})
