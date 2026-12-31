import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { DRAFT_LOST_NOTICE } from '../composables/usePostingDraftGuard'
import { NEW_POSTING_ROUTE_NAME, PAIRING_ROUTE_NAME, POSTING_ROUTE_NAME, REVIEW_ROUTE_NAME, SALES_ROUTE_NAME } from '../constants'
import { importResult, manualLine, MISSING_VALUE, OVERLAP, postingDetail, preview, previewItems, RESALE_ITEM_ID } from '../fixtures'
import { salesService } from '../service'
import { usePostingDraftStore } from '../store'
import ReviewView from './ReviewView.vue'

let router: Router
let wrapper: VueWrapper | undefined
let queryClient: QueryClient
const stub = { render: () => null }
const PERIOD = { start: '2026-11-08', end: '2026-11-17' }

function fileDraft() {
  const draft = usePostingDraftStore()
  draft.setImport(importResult(), new File(['x'], 'curva.csv'))
  draft.setPeriod(PERIOD)
  return draft
}

async function mountView() {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/vendas', name: SALES_ROUTE_NAME, component: stub },
      { path: '/vendas/novo', name: NEW_POSTING_ROUTE_NAME, component: stub },
      { path: '/vendas/novo/pareamento', name: PAIRING_ROUTE_NAME, component: stub },
      { path: '/vendas/novo/conferencia', name: REVIEW_ROUTE_NAME, component: ReviewView },
      { path: '/vendas/:postingId', name: POSTING_ROUTE_NAME, component: stub },
    ],
  })
  await router.push('/vendas/novo/pareamento')
  await router.push('/vendas/novo/conferencia')
  queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(ReviewView)) },
    { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient }]] } },
  )
  await flushPromises()
  return wrapper
}

const button = (text: string) => wrapper!.findAll('button').find((node) => node.text() === text)!

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(salesService, 'previewPosting').mockResolvedValue(preview())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('ReviewView', () => {
  it('goes back to the upload without a draft', async () => {
    // Sales 14 · case 13
    await mountView()
    expect(router.currentRoute.value.name).toBe(NEW_POSTING_ROUTE_NAME)
    expect(router.options.history.state.salesNotice).toBe(DRAFT_LOST_NOTICE)
    expect(salesService.previewPosting).not.toHaveBeenCalled()
  })

  it('computes the review once and shows the cards, the table and the footer note', async () => {
    // Sales 14 · case 14; Sales 21 · case 17
    fileDraft()
    await mountView()

    expect(salesService.previewPosting).toHaveBeenCalledTimes(1)
    expect(vi.mocked(salesService.previewPosting).mock.calls[0]![0]).toMatchObject({ source: 'file', period_start: '2026-11-08' })
    const cards = wrapper!.get('[data-part="review-cards"]').text()
    expect(cards).toContain('10 dias')
    expect(cards).toContain('08/11 a 17/11/2026')
    expect(cards).toContain('92%')
    expect(cards).toContain('88% das unidades')
    expect(cards).toContain('R$ 18.432,50')
    expect(cards).toContain('Consumo esperado')
    expect(cards).toContain('8 insumos')
    expect(cards).not.toContain('Fichas inativas')
    expect(wrapper!.text()).toContain('Confira o consumo esperado pelas fichas antes de confirmar. Confirmar não muda o estoque.')
    expect(wrapper!.text()).toContain('Etapa 3 de 4')
    expect(wrapper!.findAll('tbody tr')).toHaveLength(8)
    expect(wrapper!.get('[data-part="confirm-note"]').text()).toBe('Confirmar grava o consumo esperado. Nada muda no estoque.')
    expect(wrapper!.text()).not.toMatch(/divergência|Saldo/)
  })

  it('warns about the overlap, the reversed file and the inactive recipes', async () => {
    // Sales 14 · case 15
    vi.mocked(salesService.previewPosting).mockResolvedValue(
      preview({
        overlaps: [{ ...OVERLAP, period_start: '2026-11-03', period_end: '2026-11-09' }],
        reversed_postings: [
          { posting_id: postingDetail().id, code: 'VD-2026-005', confirmed_at: new Date(2026, 10, 15, 12).toISOString(), reversed_at: new Date(2026, 10, 16, 12).toISOString() },
        ],
        warnings: [
          { code: 'RECIPE_INACTIVE', name: 'Pizza Quatro Queijos G' },
          { code: 'RECIPE_INACTIVE', name: 'Executivo de Tilápia' },
        ],
      }),
    )
    fileDraft()
    await mountView()

    expect(wrapper!.get('[data-part="overlap"]').text()).toContain('08/11 e 09/11 já estão no lançamento')
    // What a repeated period does to the count, and the box that declares it (Sales 29)
    expect(wrapper!.get('[data-part="overlap"]').text()).toContain('só aparecem depois que você confirmar')
    expect(wrapper!.get('[data-part="reversed"]').text()).toBe('Este arquivo já foi lançado em 15/11 e cancelado em 16/11.')
    expect(wrapper!.get('[data-part="inactive"]').text()).toContain(
      '2 pratos usam ficha inativa e contam mesmo assim (Pizza Quatro Queijos G e Executivo de Tilápia).',
    )
    expect(wrapper!.get('[data-part="review-cards"]').text()).toContain('contam mesmo assim')
  })

  it('confirms once even with two clicks, reads the stock again and replaces the review by the result', async () => {
    // Sales 14 · case 16
    const { reversal: _reversal, ...created } = postingDetail()
    let resolve!: (value: typeof created) => void
    vi.spyOn(salesService, 'confirmPosting').mockReturnValue(new Promise((done) => (resolve = done)))
    const draft = fileDraft()
    await mountView()
    const invalidate = vi.spyOn(queryClient, 'invalidateQueries')

    const confirm = button('Confirmar lançamento')
    await confirm.trigger('click')
    await confirm.trigger('click')
    resolve(created)
    await flushPromises()

    expect(salesService.confirmPosting).toHaveBeenCalledTimes(1)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['sales'] })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
    expect(draft.imported).toBeNull()
    expect(router.currentRoute.value.name).toBe(POSTING_ROUTE_NAME)
    expect(router.currentRoute.value.params.postingId).toBe(created.id)
    expect(router.options.history.state.confirmed).toBe('VD-2026-007')
    // replace: going back does not reopen the review
    router.back()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(PAIRING_ROUTE_NAME)
  })

  it.each([
    ['without the box', false],
    ['with the box marked', true],
  ])('confirms %s, sending value_confirmed only when marked', async (_name, marked) => {
    // Sales 32 · case 08
    vi.mocked(salesService.previewPosting).mockResolvedValue(preview({ missing_value: MISSING_VALUE }))
    const { reversal: _reversal, ...created } = postingDetail()
    const confirm = vi.spyOn(salesService, 'confirmPosting').mockResolvedValue(created)
    fileDraft()
    await mountView()
    expect(wrapper!.text()).toContain('2 produtos estão sem valor de venda')
    expect(wrapper!.get('[data-part="review-cards"]').text()).toContain('A confirmar: 2 produtos sem valor')

    if (marked) await wrapper!.get('[data-part="missing-value"] input[type="checkbox"]').setValue(true)
    await button('Confirmar lançamento').trigger('click')
    await flushPromises()

    const body = confirm.mock.calls[0]![0]
    if (marked) expect(body).toHaveProperty('value_confirmed', true)
    else expect(body).not.toHaveProperty('value_confirmed')
  })

  it('shows no notice when nothing is missing, even with products accepted before', async () => {
    // Sales 32 §8.3
    vi.mocked(salesService.previewPosting).mockResolvedValue(preview({ missing_value: { count: 0, accepted: 3, products: [] } }))
    fileDraft()
    await mountView()

    expect(wrapper!.find('[data-part="missing-value"]').exists()).toBe(false)
  })

  it('stops on a file already posted by another tab', async () => {
    // Sales 14 · case 17
    vi.spyOn(salesService, 'confirmPosting').mockRejectedValue(
      new ApiError(409, 'FILE_ALREADY_POSTED', 'Este arquivo já foi lançado em 10/11/2026 (VD-2026-007).', {}, [{ field: postingDetail().id, message: 'VD-2026-007' }]),
    )
    fileDraft()
    await mountView()

    await button('Confirmar lançamento').trigger('click')
    await flushPromises()

    expect(wrapper!.get('[data-part="confirm-error"]').text()).toContain('Este arquivo já foi lançado em 10/11/2026 (VD-2026-007).')
    expect(wrapper!.get('[data-part="confirm-error"]').text()).toContain('Abrir lançamento')
    expect(button('Confirmar lançamento').attributes()).toHaveProperty('disabled')
  })

  it.each([
    [new ApiError(409, 'PRODUCT_NOT_LINKED', 'Há produtos sem vínculo. Volte ao pareamento.'), 'Há produtos sem vínculo. Volte ao pareamento.', 'Voltar para o pareamento'],
    [new ApiError(422, 'NOTHING_TO_POST', 'Nada para lançar: todos os produtos estão em Ignorar.'), 'Nada para lançar: todos os produtos estão em Ignorar.', 'Voltar'],
    [new ApiError(422, 'PERIOD_TOO_LONG', 'O período pode ter no máximo 92 dias.'), 'O período pode ter no máximo 92 dias.', 'Voltar para o envio'],
  ])('explains %s with its way back', async (error, message, back) => {
    // Sales 14 · case 18
    vi.mocked(salesService.previewPosting).mockRejectedValue(error)
    fileDraft()
    await mountView()

    const state = wrapper!.get('[data-part="preview-error"]')
    expect(state.text()).toContain(message)
    expect(state.findAll('button').map((node) => node.text())).toContain(back)
    expect(button('Confirmar lançamento').attributes()).toHaveProperty('disabled')
  })

  it('keeps the review after a network error on the confirmation', async () => {
    // Sales 14 · case 19
    vi.spyOn(salesService, 'confirmPosting').mockRejectedValueOnce(new ApiError(503, 'SERVICE_UNAVAILABLE', 'Fora do ar'))
    fileDraft()
    await mountView()

    await button('Confirmar lançamento').trigger('click')
    await flushPromises()

    expect(wrapper!.get('[data-part="confirm-error"]').text()).toContain('Não foi possível confirmar o lançamento. Nada foi baixado.')
    expect(wrapper!.find('[data-part="review-cards"]').exists()).toBe(true)
    expect(router.currentRoute.value.name).toBe(REVIEW_ROUTE_NAME)
    expect(button('Tentar novamente').exists()).toBe(true)
  })

  it('opens on all the items for a manual entry, the resale lines marked as resale', async () => {
    // Sales 14 · case 20
    vi.mocked(salesService.previewPosting).mockResolvedValue(preview({ items: [previewItems()[5]!, previewItems()[6]!] }))
    const draft = usePostingDraftStore()
    draft.setSource('manual')
    draft.addLine(manualLine())
    draft.addLine(manualLine({ kind: 'resale_item', id: RESALE_ITEM_ID, name: 'Chopp claro 350 ml', subtitle: 'Bebidas' }))
    draft.setPeriod(PERIOD)
    await mountView()

    expect(vi.mocked(salesService.previewPosting).mock.calls[0]![0]).toMatchObject({ source: 'manual' })
    expect(wrapper!.text()).toContain('Etapa 2 de 3')
    expect(wrapper!.text()).toContain('Voltar para o registro')
    expect(wrapper!.findAll('tbody tr')).toHaveLength(2)
    expect(wrapper!.findAll('[data-part="subtitle"]').map((node) => node.text())).toEqual(['Secos · comprado', 'Bebidas · revenda'])
  })

  it('asks for the period instead of a blank page', async () => {
    // Code review of Sales 14: a draft without a period computed nothing and showed nothing
    const draft = usePostingDraftStore()
    draft.setSource('manual')
    draft.addLine(manualLine())
    await mountView()

    expect(salesService.previewPosting).not.toHaveBeenCalled()
    const state = wrapper!.get('[data-part="missing-period"]')
    expect(state.text()).toContain('Informe o período das vendas antes da conferência.')
    await state.findAll('button').find((node) => node.text() === 'Voltar para o registro')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(NEW_POSTING_ROUTE_NAME)
    expect(router.currentRoute.value.query.modo).toBe('manual')
  })

  const overlaps = [
    { ...OVERLAP },
    { ...OVERLAP, posting_id: '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e08', code: 'VD-2026-008' },
  ]

  it.each([
    [false, []],
    [true, overlaps.map((overlap) => overlap.posting_id)],
  ])('declares the listed postings only when the box is marked (%s)', async (marked, ids) => {
    // Sales 29 · case 09 (decision 217, D2)
    vi.mocked(salesService.previewPosting).mockResolvedValue(preview({ overlaps, overlaps_total: 2 }))
    const { reversal: _reversal, pending_overlaps: _pending, pending_overlaps_total: _count, ...created } = postingDetail()
    const confirm = vi.spyOn(salesService, 'confirmPosting').mockResolvedValue(created)
    fileDraft()
    await mountView()

    if (marked) await wrapper!.get('[data-part="overlap"] input[type="checkbox"]').setValue(true)
    await button('Confirmar lançamento').trigger('click')
    await flushPromises()

    expect(confirm.mock.calls[0]![0].overlap_confirmations ?? []).toEqual(ids)
  })

  it('computes the review again when a repeated posting changed, with the box unmarked', async () => {
    // Sales 29 · case 10
    vi.mocked(salesService.previewPosting).mockResolvedValue(preview({ overlaps, overlaps_total: 2 }))
    vi.spyOn(salesService, 'confirmPosting').mockRejectedValue(new ApiError(404, 'POSTING_NOT_FOUND', 'Lançamento não encontrado.'))
    fileDraft()
    await mountView()

    await wrapper!.get('[data-part="overlap"] input[type="checkbox"]').setValue(true)
    await button('Confirmar lançamento').trigger('click')
    await flushPromises()

    const error = wrapper!.get('[data-part="confirm-error"]')
    expect(error.text()).toContain('Um dos lançamentos repetidos mudou. Calcule a conferência de novo.')
    await button('Calcular de novo').trigger('click')
    await flushPromises()

    expect(salesService.previewPosting).toHaveBeenCalledTimes(2)
    expect(wrapper!.find('[data-part="confirm-error"]').exists()).toBe(false)
    expect(wrapper!.get<HTMLInputElement>('[data-part="overlap"] input[type="checkbox"]').element.checked).toBe(false)
  })

  it('reads the counts again after confirming', async () => {
    // Sales 29 · case 18: a new sale changes the CMV %
    const { reversal: _reversal, pending_overlaps: _pending, pending_overlaps_total: _count, ...created } = postingDetail()
    vi.spyOn(salesService, 'confirmPosting').mockResolvedValue(created)
    fileDraft()
    await mountView()
    const invalidate = vi.spyOn(queryClient, 'invalidateQueries')

    await button('Confirmar lançamento').trigger('click')
    await flushPromises()

    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['sales'] })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })
  })
})
