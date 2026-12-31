import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { NEW_POSTING_ROUTE_NAME, POSTING_ROUTE_NAME, SALES_HISTORY_ROUTE_NAME, SALES_ROUTE_NAME } from '../constants'
import {
  importResult,
  linkOf,
  MANUAL_OPTIONS,
  manualLine,
  MISSING_VALUE,
  OVERLAP,
  pairingProduct,
  postingDetail,
  preview,
  previewItems,
  PRODUCT_OPTIONS,
  RECIPE_CALABRESA,
  RESALE_ITEM_ID,
  salesStatus,
  VALUE_QUESTION,
} from '../fixtures'
import { salesService } from '../service'
import { usePostingDraftStore } from '../store'
import type { PairingProduct, Preview, PostingRequest } from '../types'
import { computeCounts, computeCoverage } from '../utils'
import NewPostingView from './NewPostingView.vue'

let router: Router
let wrapper: VueWrapper | undefined
let queryClient: QueryClient
const stub = { render: () => null }

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
  window.scrollTo = () => {}
})

/** The products of the sample file, all linked unless told otherwise. */
function linkedProducts(statuses: PairingProduct['status'][] = ['linked', 'linked', 'linked']): PairingProduct[] {
  return importResult().rows.map((row, index) => {
    const product = pairingProduct({
      code: row.code,
      key: row.key,
      name: row.name,
      quantity: row.quantity,
      unit_price: row.unit_price,
      revenue: row.revenue,
      status: statuses[index]!,
    })
    if (statuses[index] === 'linked') product.link = linkOf(product, { recipe: RECIPE_CALABRESA })
    if (statuses[index] === 'ignored') product.link = linkOf(product, { target_kind: 'ignore' })
    return product
  })
}

const resolved = (products: PairingProduct[]) => ({ products, coverage: computeCoverage(products), counts: computeCounts(products) })

function created() {
  const { reversal: _reversal, ...posting } = postingDetail()
  return posting
}

/** The page in a router-view, so that leaving it runs its guard. */
async function mountView(path = '/vendas/novo') {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/vendas', name: SALES_ROUTE_NAME, component: stub },
      { path: '/vendas/historico', name: SALES_HISTORY_ROUTE_NAME, component: stub },
      { path: '/vendas/novo', name: NEW_POSTING_ROUTE_NAME, component: NewPostingView },
      { path: '/vendas/:postingId', name: POSTING_ROUTE_NAME, component: stub },
    ],
  })
  await router.push(path)
  queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(RouterView)) },
    { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient }]] } },
  )
  await flushPromises()
  return wrapper
}

async function chooseFile(name = 'curva_abc_de_vendas_17_11_2026.csv') {
  const input = wrapper!.get('input[type="file"]')
  Object.defineProperty(input.element, 'files', { value: [new File(['codigo;nome;quantidade'], name)], configurable: true })
  await input.trigger('change')
  await flushPromises()
}

/** The period check waits 300 ms and a new review 500 ms after the last change. */
async function settle(ms = 600) {
  await new Promise((resolve) => setTimeout(resolve, ms))
  await flushPromises()
}

const button = (text: string) => wrapper!.findAll('button').find((node) => node.text() === text)!
const hasButton = (text: string) => wrapper!.findAll('button').some((node) => node.text() === text)
const launchButton = () => wrapper!.get('[data-part="posting-bar"] [data-part="end"] button')
const barText = () => wrapper!.get('[data-part="posting-bar"] [data-part="status"]').text()
const resultTitle = () => wrapper!.get('[data-part="result-text"]').element.previousElementSibling!.textContent!
const card = (key: string) => wrapper!.get(`[data-card="${key}"]`).text()
const radio = (text: string) => wrapper!.findAll('[role="radio"]').find((node) => node.text().startsWith(text))!
const dialog = () => document.querySelector<HTMLElement>('[role="alertdialog"]')
const dialogButton = (text: string) =>
  [...document.querySelectorAll<HTMLButtonElement>('[role="alertdialog"] button')].find((node) => node.textContent?.trim() === text)!

beforeEach(() => {
  setActivePinia(createPinia())
  // 18/11/2026 at noon: the operational day is the 18th
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date('2026-11-18T15:00:00Z'))
  vi.spyOn(salesService, 'getStatus').mockResolvedValue(salesStatus())
  vi.spyOn(salesService, 'listClosedDays').mockResolvedValue([])
  vi.spyOn(salesService, 'checkPeriod').mockResolvedValue([])
  vi.spyOn(salesService, 'importFile').mockResolvedValue(importResult())
  vi.spyOn(salesService, 'resolveProducts').mockResolvedValue(resolved(linkedProducts()))
  vi.spyOn(salesService, 'searchProductOptions').mockResolvedValue(PRODUCT_OPTIONS)
  vi.spyOn(salesService, 'previewPosting').mockResolvedValue(preview())
  vi.spyOn(salesService, 'confirmPosting').mockResolvedValue(created())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

const lastBody = () => vi.mocked(salesService.previewPosting).mock.calls.at(-1)![0]

describe('NewPostingView: the routine', () => {
  it('posts with two clicks: the file and "Lançar vendas"', async () => {
    // Sales 37 · case 05
    await mountView()
    expect(wrapper!.get('h1').text()).toBe('Lançar vendas')
    expect(barText()).toBe('Envie o relatório para começar.')
    expect(launchButton().attributes()).toHaveProperty('disabled')

    await chooseFile()
    await settle()

    expect(usePostingDraftStore().period).toEqual({ start: '2026-11-10', end: '2026-11-17' })
    expect(wrapper!.get('[data-part="suggestion"]').text()).toBe('Sugerido: do dia seguinte ao último lançamento até ontem.')
    expect(wrapper!.text()).toContain('3 produtos · R$ 3.716,22')
    expect(barText()).toBe('10/11 a 17/11 · R$ 3.716,22 · tudo ligado')
    expect(card('revenue')).toContain('R$ 3.716,22')
    expect(card('revenue')).toContain('Confira com o total do caixa')
    expect(card('linked')).toContain('100% do faturamento com ficha ou revenda')
    expect(card('pending')).toContain('Tudo ligado')
    expect(card('ignored')).toContain('Nenhum')
    expect(document.activeElement?.id).toBe('review-title')
    expect(salesService.resolveProducts).toHaveBeenCalledTimes(1)
    expect(vi.mocked(salesService.resolveProducts).mock.calls[0]![0].map((row) => row.code)).toEqual(['001577', '000210', '000999'])

    await launchButton().trigger('click')
    await flushPromises()

    expect(salesService.confirmPosting).toHaveBeenCalledTimes(1)
    expect(vi.mocked(salesService.confirmPosting).mock.calls[0]![0]).toEqual(lastBody())
    // Sales 38: the result takes the place of the upload, on the same page
    expect(router.currentRoute.value.name).toBe(NEW_POSTING_ROUTE_NAME)
    expect(resultTitle()).toContain('lançadas')
    expect(document.activeElement?.textContent).toBe(resultTitle())
    expect(wrapper!.find('[data-part="upload"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="posting-bar"]').exists()).toBe(false)
    expect(usePostingDraftStore().imported).toBeNull()
  })

  it('does not ask for a partial review with everything linked', async () => {
    await mountView()
    await chooseFile()
    await settle()

    expect(vi.mocked(salesService.previewPosting).mock.calls.at(-1)![1]).toEqual({ partial: false })
  })
})

describe('NewPostingView: the file', () => {
  const columnsError = () =>
    new ApiError(422, 'IMPORT_COLUMNS_NOT_FOUND', 'Não encontramos a coluna de quantidade.', {}, [
      { field: 'headers', message: 'codigo' },
      { field: 'headers', message: 'nome' },
      { field: 'headers', message: 'qtde_x' },
      { field: 'detected.code_column', message: 'codigo' },
      { field: 'detected.name_column', message: 'nome' },
    ])

  it('opens the column choice on a refused file, filled with what was recognized, and reads it', async () => {
    // Sales 37 · case 06
    const read = vi.mocked(salesService.importFile).mockRejectedValueOnce(columnsError()).mockResolvedValue(importResult())
    await mountView()
    await chooseFile()

    expect(wrapper!.text()).toContain('Diga quais são as colunas')
    expect(wrapper!.get('[data-part="missing-columns"]').text()).toBe('Não reconhecemos a coluna de quantidade deste relatório.')
    expect(document.activeElement?.textContent).toBe('Diga quais são as colunas')
    const selects = wrapper!.findAllComponents({ name: 'BaseSelect' })
    expect(selects.slice(0, 3).map((select) => select.props('modelValue'))).toEqual(['codigo', 'nome', null])
    expect(button('Ler o relatório').attributes()).toHaveProperty('disabled')

    selects[2]!.vm.$emit('update:modelValue', 'qtde_x')
    await flushPromises()
    await button('Ler o relatório').trigger('click')
    await flushPromises()

    expect(read).toHaveBeenLastCalledWith(expect.any(File), { code_column: 'codigo', name_column: 'nome', quantity_column: 'qtde_x' })
    expect(wrapper!.text()).not.toContain('Diga quais são as colunas')
    expect(usePostingDraftStore().imported).not.toBeNull()
  })

  it('says it is not the right report when none of the required columns is recognized', async () => {
    // Sales 37 §8.3
    vi.mocked(salesService.importFile).mockRejectedValue(
      new ApiError(422, 'IMPORT_COLUMNS_NOT_FOUND', 'x', {}, [{ field: 'headers', message: 'a' }]),
    )
    await mountView()
    await chooseFile()

    expect(wrapper!.get('[data-part="missing-columns"]').text()).toBe(
      'Não reconhecemos as colunas de código, nome e quantidade deste relatório. Confira se é o relatório de vendas por produto.',
    )
  })

  it('takes the previous file out when a new one is refused', async () => {
    // Sales 37 · case 08
    const read = vi.mocked(salesService.importFile)
    await mountView()
    await chooseFile()
    await settle()
    expect(usePostingDraftStore().imported).not.toBeNull()

    read.mockRejectedValueOnce(
      new ApiError(422, 'IMPORT_DUPLICATED_CODES', 'O relatório repete códigos de produto.', {}, [{ field: 'code', message: '001577' }]),
    )
    await chooseFile('outro.csv')

    expect(usePostingDraftStore().imported).toBeNull()
    expect(wrapper!.find('[data-part="summary-cards"]').exists()).toBe(false)
    expect(wrapper!.get('[data-part="upload"] [role="alert"]').text()).toContain('001577')
    expect(barText()).toBe('Envie o relatório para começar.')

    read.mockRejectedValueOnce(
      new ApiError(409, 'FILE_ALREADY_POSTED', 'Este arquivo já foi lançado em 15/11/2026 (VD-2026-004).', {}, [
        { field: OVERLAP.posting_id, message: 'VD-2026-004' },
      ]),
    )
    await chooseFile()
    const open = wrapper!.findAll('a').find((link) => link.text() === 'Abrir lançamento')!
    expect(open.attributes('href')).toBe(`/vendas/${OVERLAP.posting_id}`)

    await chooseFile('relatorio.pdf')
    expect(wrapper!.get('[data-part="upload"] [role="alert"]').text()).toContain('Use um arquivo CSV ou Excel (.xlsx)')
  })

  it('keeps the file that was read when a new reading of it fails', async () => {
    // Sales 37 §7.2: only a new file takes the one before with it
    await mountView()
    await chooseFile()
    await button('Ver colunas usadas').trigger('click')
    vi.mocked(salesService.importFile).mockRejectedValue(new ApiError(503, 'SERVICE_UNAVAILABLE', 'x'))

    wrapper!.findAllComponents({ name: 'BaseSelect' })[2]!.vm.$emit('update:modelValue', 'total')
    await flushPromises()

    expect(usePostingDraftStore().imported).not.toBeNull()
    expect(wrapper!.get('[data-part="upload"] [role="alert"]').text()).toContain('Não foi possível ler o arquivo. Tente de novo.')
  })
})

describe('NewPostingView: the value column (Sales 32)', () => {
  const asked = () =>
    importResult({
      columns: { ...importResult().columns, price: 'Valor', total: null, value_confirmed: false },
      value_question: VALUE_QUESTION,
      total_revenue: null,
    })

  it('blocks until the question is answered, then goes on and focuses the revenue', async () => {
    // Sales 37 · case 07; Sales 32 · cases 02 and 04
    const read = vi.mocked(salesService.importFile).mockResolvedValueOnce(asked()).mockResolvedValue(importResult())
    await mountView()
    await chooseFile()
    await settle()

    expect(wrapper!.text()).toContain('A coluna “Valor” é o preço de cada unidade ou o total vendido?')
    expect(barText()).toBe('Responda o que a coluna “Valor” traz.')
    expect(launchButton().attributes()).toHaveProperty('disabled')
    expect(wrapper!.find('[data-part="summary-cards"]').exists()).toBe(false)
    expect(salesService.resolveProducts).not.toHaveBeenCalled()

    await button('É o total').trigger('click')
    await settle()

    expect(read).toHaveBeenLastCalledWith(expect.any(File), {
      code_column: 'codigo',
      name_column: 'nome',
      quantity_column: 'quantidade',
      price_column: '',
      total_column: 'Valor',
      value_confirmed: 'true',
    })
    expect(card('revenue')).toContain('R$ 3.716,22')
    expect(document.activeElement?.getAttribute('data-card')).toBe('revenue')
    expect(barText()).toContain('tudo ligado')
  })

  it('keeps the question when the answer cannot be read, and offers the other columns', async () => {
    // Sales 32 §8.1
    vi.mocked(salesService.importFile).mockResolvedValueOnce(asked()).mockRejectedValue(new Error('rede'))
    await mountView()
    await chooseFile()

    await button('É o total').trigger('click')
    await flushPromises()

    expect(wrapper!.get('[data-part="answer-error"]').text()).toBe('Não foi possível ler o arquivo com essa escolha. Tente de novo.')
    expect(hasButton('Escolher outra coluna')).toBe(true)
  })
})

describe('NewPostingView: the review', () => {
  it('computes again once after a product is linked, and drops a late answer', async () => {
    // Sales 37 · case 09
    const products = linkedProducts(['linked', 'linked', 'pending'])
    vi.mocked(salesService.resolveProducts).mockResolvedValue(resolved(products))
    vi.spyOn(salesService, 'saveLink').mockResolvedValue(linkOf(products[2]!, { recipe: RECIPE_CALABRESA }))
    const answers: ((value: Preview) => void)[] = []
    const call = vi.mocked(salesService.previewPosting).mockImplementation(() => new Promise((resolve) => answers.push(resolve)))
    await mountView()
    await chooseFile()
    await settle()

    expect(call).toHaveBeenCalledTimes(1)
    expect(call.mock.calls[0]![1]).toEqual({ partial: true })
    expect(barText()).toContain('1 produto a ligar')

    await wrapper!.findAll('tbody tr[data-key]').find((row) => row.text().includes('Pizza grande'))!.get('[data-action="ignore"]').trigger('click')
    await flushPromises()
    expect(salesService.saveLink).toHaveBeenCalledTimes(1)
    await settle()
    expect(call).toHaveBeenCalledTimes(2)
    expect(call.mock.calls[1]![1]).toEqual({ partial: false })

    // The first answer arrives late: it does not count
    answers[1]!(preview({ summary: { ...preview().summary, consumption_value: '50.00' } }))
    await flushPromises()
    answers[0]!(preview({ summary: { ...preview().summary, consumption_value: '999.00' } }))
    await flushPromises()
    await radio('Consumo esperado').trigger('click')
    expect(wrapper!.get('[data-part="consumption-total"]').text()).toContain('R$ 50,00')
    // The link changed the row alone: the products are not resolved again (Sales 12 D1)
    expect(salesService.resolveProducts).toHaveBeenCalledTimes(1)
  })

  it('says why the consumption is not there: pending, no period, loading, failure', async () => {
    // Sales 37 · case 10
    vi.mocked(salesService.getStatus).mockResolvedValue(salesStatus({ posted_until: null, days_behind: null }))
    let resolve!: (value: Preview) => void
    const call = vi.mocked(salesService.previewPosting).mockImplementation(() => new Promise((done) => (resolve = done)))
    vi.mocked(salesService.resolveProducts).mockResolvedValue(resolved(linkedProducts(['linked', 'pending', 'pending'])))
    await mountView()
    await chooseFile()
    await radio('Consumo esperado').trigger('click')

    expect(wrapper!.get('[data-part="consumption-notice"]').text()).toBe('Informe o período para ver o consumo esperado.')
    expect(barText()).toBe('Informe o período das vendas.')

    usePostingDraftStore().setPeriod({ start: '2026-11-10', end: '2026-11-17' })
    await settle()
    expect(wrapper!.find('[aria-label="Calculando o consumo esperado"]').exists()).toBe(true)
    expect(launchButton().attributes()).toHaveProperty('disabled')

    resolve(preview({ pending_products: 2 }))
    await flushPromises()
    expect(wrapper!.get('[data-part="pending-consumption"]').text()).toBe('Faltam 2 produtos a ligar: o consumo deles ainda não entra.')
    expect(wrapper!.get('[data-part="consumption-total"]').text()).toBe('R$ 18.432,50 esperados pelas fichas')

    call.mockRejectedValue(new ApiError(503, 'SERVICE_UNAVAILABLE', 'x'))
    usePostingDraftStore().setPeriod({ start: '2026-11-11', end: '2026-11-17' })
    await settle()
    expect(wrapper!.get('[data-part="consumption-failed"]').text()).toContain('Não foi possível calcular o consumo esperado. Nada foi gravado.')
    expect(launchButton().attributes()).toHaveProperty('disabled')
    call.mockResolvedValue(preview())
    await button('Tentar de novo').trigger('click')
    await flushPromises()
    expect(wrapper!.find('[data-part="consumption-failed"]').exists()).toBe(false)
  })

  it('shows on the period what the server refuses of it', async () => {
    // Sales 37 §9
    vi.mocked(salesService.previewPosting).mockRejectedValue(new ApiError(422, 'PERIOD_TOO_LONG', 'O período pode ter no máximo 92 dias.'))
    await mountView()
    await chooseFile()
    await settle()

    expect(wrapper!.get('[data-part="upload"]').text()).toContain('O período pode ter no máximo 92 dias.')
    expect(barText()).toBe('Informe o período das vendas.')
    expect(wrapper!.find('[data-part="consumption-failed"]').exists()).toBe(false)
  })

  it('asks to link everything when an older API refuses a partial review', async () => {
    // Sales 37 · case 10 (§7.2)
    vi.mocked(salesService.resolveProducts).mockResolvedValue(resolved(linkedProducts(['linked', 'pending', 'linked'])))
    vi.mocked(salesService.previewPosting).mockRejectedValue(new ApiError(409, 'PRODUCT_NOT_LINKED', 'x'))
    await mountView()
    await chooseFile()
    await settle()
    await radio('Consumo esperado').trigger('click')

    expect(wrapper!.get('[data-part="consumption-notice"]').text()).toBe('Ligue todos os produtos para ver o consumo esperado.')
    expect(wrapper!.find('[data-part="consumption-failed"]').exists()).toBe(false)
  })

  it('has nothing to post with every product ignored', async () => {
    // Sales 37 · case 11
    vi.mocked(salesService.resolveProducts).mockResolvedValue(resolved(linkedProducts(['ignored', 'ignored', 'ignored'])))
    await mountView()
    await chooseFile()
    await settle()

    expect(barText()).toBe('Todos os produtos estão em Ignorar: não há o que lançar.')
    expect(launchButton().attributes()).toHaveProperty('disabled')
  })

  it('keeps the boxes while only the consumption changes, and unmarks them when the lists change', async () => {
    // Sales 37 · case 14 (decision 217)
    const call = vi.mocked(salesService.previewPosting).mockResolvedValue(
      preview({ overlaps: [OVERLAP], overlaps_total: 1, missing_value: MISSING_VALUE }),
    )
    await mountView()
    await chooseFile()
    await settle()
    const box = (part: string) => wrapper!.get<HTMLInputElement>(`[data-part="${part}"] input[type="checkbox"]`)
    await box('overlap').setValue(true)
    await box('missing-value').setValue(true)

    call.mockResolvedValue(preview({ overlaps: [OVERLAP], overlaps_total: 1, missing_value: MISSING_VALUE, summary: { ...preview().summary, consumption_value: '1.00' } }))
    usePostingDraftStore().setPeriod({ start: '2026-11-11', end: '2026-11-17' })
    await settle()
    expect([box('overlap').element.checked, box('missing-value').element.checked]).toEqual([true, true])
    expect(card('revenue')).toContain('Confira com o total do caixa')

    await launchButton().trigger('click')
    await flushPromises()
    expect(vi.mocked(salesService.confirmPosting).mock.calls[0]![0]).toMatchObject({
      overlap_confirmations: [OVERLAP.posting_id],
      value_confirmed: true,
    })
  })

  it('unmarks both boxes when the postings or the products without value change', async () => {
    // Sales 37 · case 14
    const call = vi.mocked(salesService.previewPosting).mockResolvedValue(
      preview({ overlaps: [OVERLAP], overlaps_total: 1, missing_value: MISSING_VALUE }),
    )
    await mountView()
    await chooseFile()
    await settle()
    const box = (part: string) => wrapper!.get<HTMLInputElement>(`[data-part="${part}"] input[type="checkbox"]`)
    await box('overlap').setValue(true)
    await box('missing-value').setValue(true)
    expect(card('revenue')).toContain('Confira com o total do caixa')

    call.mockResolvedValue(
      preview({ overlaps: [{ ...OVERLAP, posting_id: '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e99' }], overlaps_total: 1, missing_value: { ...MISSING_VALUE, count: 3 } }),
    )
    usePostingDraftStore().setPeriod({ start: '2026-11-11', end: '2026-11-17' })
    await settle()

    expect([box('overlap').element.checked, box('missing-value').element.checked]).toEqual([false, false])
    expect(card('revenue')).toContain('Sem 3 produtos')
  })
})

describe('NewPostingView: posting it', () => {
  async function ready() {
    await mountView()
    await chooseFile()
    await settle()
  }

  it.each([
    [
      new ApiError(409, 'FILE_ALREADY_POSTED', 'Este arquivo já foi lançado em 10/11/2026 (VD-2026-007).', {}, [{ field: postingDetail().id, message: 'VD-2026-007' }]),
      'Este arquivo já foi lançado em 10/11/2026 (VD-2026-007).',
      'Abrir lançamento',
    ],
    [new ApiError(409, 'PRODUCT_NOT_LINKED', 'x'), 'A ligação de um produto mudou. Confira os produtos a ligar.', null],
    [new ApiError(422, 'OVERLAP_INVALID', 'x'), 'Um dos lançamentos repetidos mudou. Confira de novo.', null],
    [new ApiError(404, 'POSTING_NOT_FOUND', 'x'), 'Um dos lançamentos repetidos mudou. Confira de novo.', null],
    [new ApiError(0, 'NETWORK_ERROR', 'x'), 'Não recebemos a resposta. O lançamento pode ter sido gravado: confira em Vendas antes de lançar de novo.', 'Ver Vendas'],
    [new ApiError(503, 'SERVICE_UNAVAILABLE', 'x'), 'Não foi possível lançar. Nada foi gravado. Tente de novo.', null],
  ])('explains %s above the bar, with the focus', async (error, message, action) => {
    // Sales 37 · case 15
    vi.mocked(salesService.confirmPosting).mockRejectedValue(error)
    await ready()

    await launchButton().trigger('click')
    await flushPromises()

    const alert = wrapper!.get('[data-part="launch-error"]')
    expect(alert.text()).toContain(message)
    expect(document.activeElement).toBe(alert.element)
    if (action) expect(alert.text()).toContain(action)
    expect(router.currentRoute.value.name).toBe(NEW_POSTING_ROUTE_NAME)
    expect(wrapper!.find('[data-part="summary-cards"]').exists()).toBe(true)
    // A posted file stays off; a review computed again comes back first
    await settle()
    const off = (error as ApiError).code === 'FILE_ALREADY_POSTED'
    expect('disabled' in launchButton().attributes()).toBe(off)
  })

  it('computes the review again when a repeated posting changed, with the box unmarked', async () => {
    // Sales 29 · case 10; Sales 37 · case 15
    vi.mocked(salesService.previewPosting).mockResolvedValue(preview({ overlaps: [OVERLAP], overlaps_total: 1 }))
    vi.mocked(salesService.confirmPosting).mockRejectedValue(new ApiError(422, 'OVERLAP_INVALID', 'x'))
    await ready()
    const box = () => wrapper!.get<HTMLInputElement>('[data-part="overlap"] input[type="checkbox"]')
    await box().setValue(true)
    const reviews = vi.mocked(salesService.previewPosting).mock.calls.length

    await launchButton().trigger('click')
    await settle()

    expect(vi.mocked(salesService.previewPosting).mock.calls.length).toBeGreaterThan(reviews)
    expect(box().element.checked).toBe(false)
  })

  it('reads the products again when a link changed, and says nothing to post in the bar', async () => {
    // Sales 37 · case 15
    vi.mocked(salesService.confirmPosting).mockRejectedValueOnce(new ApiError(409, 'PRODUCT_NOT_LINKED', 'x'))
    await ready()
    const loads = vi.mocked(salesService.resolveProducts).mock.calls.length
    await launchButton().trigger('click')
    await flushPromises()
    expect(vi.mocked(salesService.resolveProducts).mock.calls.length).toBe(loads + 1)

    vi.mocked(salesService.confirmPosting).mockRejectedValue(new ApiError(422, 'NOTHING_TO_POST', 'Nada para lançar.'))
    await launchButton().trigger('click')
    await flushPromises()
    expect(barText()).toBe('Todos os produtos estão em Ignorar: não há o que lançar.')
    expect(wrapper!.find('[data-part="launch-error"]').exists()).toBe(false)
  })

  it('forgets "nothing to post" once the admin changes something', async () => {
    // Code review of Sales 37: the refusal of one posting must not keep the button off for good
    vi.mocked(salesService.confirmPosting).mockRejectedValue(new ApiError(422, 'NOTHING_TO_POST', 'Nada para lançar.'))
    await ready()
    await launchButton().trigger('click')
    await flushPromises()
    expect(launchButton().attributes()).toHaveProperty('disabled')

    usePostingDraftStore().setPeriod({ start: '2026-11-11', end: '2026-11-17' })
    await settle()

    expect(barText()).toContain('tudo ligado')
    expect(launchButton().attributes()).not.toHaveProperty('disabled')
  })

  it('posts once on a double click and is not left while it sends', async () => {
    // Sales 37 · case 16
    let resolve!: (value: ReturnType<typeof created>) => void
    const call = vi.mocked(salesService.confirmPosting).mockImplementation(() => new Promise((done) => (resolve = done)))
    await ready()

    await launchButton().trigger('click')
    await launchButton().trigger('click')
    await flushPromises()
    expect(call).toHaveBeenCalledTimes(1)
    expect(barText()).toBe('Não feche esta página.')
    expect(launchButton().text()).toContain('Lançando…')

    await router.push({ name: SALES_ROUTE_NAME })
    expect(router.currentRoute.value.name).toBe(NEW_POSTING_ROUTE_NAME)
    const unload = new Event('beforeunload', { cancelable: true })
    window.dispatchEvent(unload)
    expect(unload.defaultPrevented).toBe(true)

    resolve(created())
    await flushPromises()
    expect(resultTitle()).toContain('lançadas')
    await router.push({ name: SALES_ROUTE_NAME })
    expect(router.currentRoute.value.name).toBe(SALES_ROUTE_NAME)
  })

  it('reads the stock and the counts again after posting', async () => {
    // Sales 14 · case 16; Sales 29 · case 18
    await ready()
    const invalidate = vi.spyOn(queryClient, 'invalidateQueries')

    await launchButton().trigger('click')
    await flushPromises()

    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['sales'] })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })
  })
})

describe('NewPostingView: the result', () => {
  const points = () => wrapper!.findAll('[data-part="points"] > li').map((point) => point.text())

  async function post() {
    await chooseFile()
    await settle()
    await launchButton().trigger('click')
    await flushPromises()
  }

  it('shows the figures of the saved posting, not of the review', async () => {
    // Sales 38 · case 01
    vi.mocked(salesService.previewPosting).mockResolvedValue(preview({ summary: { ...preview().summary, consumption_value: '1.00' } }))
    await mountView()
    await post()

    expect(wrapper!.get('[data-part="result-text"]').text()).toContain('18.432,50 de consumo esperado')
  })

  it('carries what the last review left to solve', async () => {
    // Sales 38 · case 02
    vi.mocked(salesService.importFile).mockResolvedValue(
      importResult({ skipped: [{ line: 7, code: '9', name: 'X', reason: 'INVALID_QUANTITY', value: 'x', ambiguous: false }] }),
    )
    // The fixture has one item without cost
    vi.mocked(salesService.previewPosting).mockResolvedValue(
      preview({ overlaps: [OVERLAP], overlaps_total: 1, missing_value: MISSING_VALUE }),
    )
    await mountView()
    await post()

    expect(points()).toHaveLength(4)
    expect(points().join(' ')).toContain(`O faturamento está sem ${MISSING_VALUE.count}`)
    expect(points().join(' ')).toContain(`no lançamento ${OVERLAP.code}`)
    expect(points().join(' ')).toContain('1 insumo está sem custo')
    expect(points().join(' ')).toContain('1 linha do relatório não foi lida')
  })

  it('leaves out what was confirmed before posting', async () => {
    // Sales 38 · case 02
    vi.mocked(salesService.previewPosting).mockResolvedValue(
      preview({
        items: previewItems().filter((item) => item.unit_cost !== null),
        overlaps: [OVERLAP],
        overlaps_total: 1,
        missing_value: MISSING_VALUE,
      }),
    )
    await mountView()
    await chooseFile()
    await settle()
    for (const part of ['overlap', 'missing-value']) {
      await wrapper!.get(`[data-part="${part}"] input[type="checkbox"]`).setValue(true)
    }
    await launchButton().trigger('click')
    await flushPromises()

    expect(wrapper!.find('[data-part="pending"]').exists()).toBe(false)
  })

  it('goes back to an empty upload with a new suggestion, keeping what was typed in the other mode', async () => {
    // Sales 38 · case 05
    await mountView()
    const draft = usePostingDraftStore()
    draft.addLine(manualLine())
    await chooseFile()
    await settle()
    // The marks read again say the sales now reach the 17th: nothing before today is open
    vi.mocked(salesService.getStatus).mockResolvedValue(salesStatus({ posted_until: '2026-11-15' }))
    await launchButton().trigger('click')
    await flushPromises()

    await button('Lançar outro período').trigger('click')
    await settle()

    expect(wrapper!.find('[data-part="upload"]').exists()).toBe(true)
    expect(document.activeElement?.id).toBe('upload-title')
    expect(barText()).toBe('Envie o relatório para começar.')
    expect(draft.period).toEqual({ start: '2026-11-16', end: '2026-11-17' })
    expect(draft.manualLines).toHaveLength(1)
  })

  it('does not post again when the browser goes back', async () => {
    // Sales 38 · acceptance
    await mountView('/vendas')
    await router.push({ name: NEW_POSTING_ROUTE_NAME })
    await flushPromises()
    await post()

    router.back()
    await flushPromises()
    router.forward()
    await flushPromises()

    expect(salesService.confirmPosting).toHaveBeenCalledTimes(1)
    expect(wrapper!.find('[data-part="result-text"]').exists()).toBe(false)
    expect(barText()).toBe('Envie o relatório para começar.')
  })
})

describe('NewPostingView: leaving, modes and addresses', () => {
  it('cancels without asking when there is nothing to lose', async () => {
    // Sales 37 · case 17
    await mountView()
    await button('Cancelar').trigger('click')
    await flushPromises()

    expect(dialog()).toBeNull()
    expect(router.currentRoute.value.name).toBe(SALES_ROUTE_NAME)
  })

  it('asks before losing a file, and the reload asks too', async () => {
    // Sales 37 · case 17
    await mountView()
    const before = new Event('beforeunload', { cancelable: true })
    window.dispatchEvent(before)
    expect(before.defaultPrevented).toBe(false)

    await chooseFile()
    const after = new Event('beforeunload', { cancelable: true })
    window.dispatchEvent(after)
    expect(after.defaultPrevented).toBe(true)

    await button('Cancelar').trigger('click')
    await flushPromises()
    expect(dialog()!.textContent).toContain('Cancelar este lançamento?')
    expect(dialog()!.textContent).toContain('O arquivo e os itens digitados saem da tela. O que você já ligou continua salvo.')
    dialogButton('Continuar lançando').click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(NEW_POSTING_ROUTE_NAME)

    await button('Cancelar').trigger('click')
    await flushPromises()
    dialogButton('Cancelar lançamento').click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(SALES_ROUTE_NAME)
    expect(usePostingDraftStore().imported).toBeNull()
  })

  it('keeps everything when the mode is switched and switched back', async () => {
    // Sales 37 · case 01 (decision 248)
    vi.mocked(salesService.searchProductOptions).mockResolvedValue(MANUAL_OPTIONS)
    await mountView()
    await chooseFile()
    await settle()

    await radio('Registro manual').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query.modo).toBe('manual')
    expect(usePostingDraftStore().imported).not.toBeNull()
    expect(barText()).toBe('Adicione os itens vendidos.')
    usePostingDraftStore().addLine(manualLine())
    await flushPromises()

    await radio('Relatório do caixa').trigger('click')
    await flushPromises()
    expect(wrapper!.text()).toContain('curva_abc_de_vendas_17_11_2026.csv')
    expect(usePostingDraftStore().manualLines).toHaveLength(1)
  })

  it('fills the period from the address and cleans it; a bad one is ignored', async () => {
    // Sales 37 · case 18
    await mountView('/vendas/novo?de=2026-11-03&ate=2026-11-05')

    expect(usePostingDraftStore().period).toEqual({ start: '2026-11-03', end: '2026-11-05' })
    expect(router.currentRoute.value.query).toEqual({})
    wrapper!.unmount()

    setActivePinia(createPinia())
    await mountView('/vendas/novo?modo=manual&de=2026-11-30&ate=2026-12-01')

    // Past today: ignored, and the suggestion fills it
    expect(usePostingDraftStore().period).toEqual({ start: '2026-11-10', end: '2026-11-17' })
    expect(router.currentRoute.value.query).toEqual({ modo: 'manual' })
  })

  it('ignores a day that does not exist in the address', async () => {
    // Sales 37 §5: an invalid period is ignored, also when only the calendar says so
    await mountView('/vendas/novo?de=2026-09-31&ate=2026-10-02')

    expect(usePostingDraftStore().period).toEqual({ start: '2026-11-10', end: '2026-11-17' })
    expect(router.currentRoute.value.query).toEqual({})
  })

  it('says everything is posted when there is nothing to suggest', async () => {
    // Sales 37 §8.2 (decision 251)
    vi.mocked(salesService.getStatus).mockResolvedValue(salesStatus({ posted_until: '2026-11-17' }))
    await mountView()

    expect(usePostingDraftStore().period).toBeNull()
    expect(wrapper!.get('[data-part="suggestion"]').text()).toBe('As vendas já estão lançadas até 17/11. Informe o período destas vendas.')
  })
})

describe('NewPostingView: manual entry', () => {
  beforeEach(() => vi.mocked(salesService.searchProductOptions).mockResolvedValue(MANUAL_OPTIONS))

  it('shows three cards, no coverage, the optional revenue and the missing quantities', async () => {
    // Sales 37 · case 12
    await mountView('/vendas/novo?modo=manual')
    await settle()
    const draft = usePostingDraftStore()

    expect(wrapper!.text()).toContain('Faturamento do período (opcional)')
    expect(wrapper!.text()).toContain('O total do caixa nos dias informados. Sem ele, o lançamento fica sem faturamento.')

    draft.addLine(manualLine({ quantity: '6.500' }))
    draft.addLine(manualLine({ kind: 'resale_item', id: 'i1', name: 'Coca-Cola Zero 1 L', quantity: null }))
    await settle()
    expect(barText()).toBe('10/11 a 17/11 · 1 item sem quantidade')
    expect(wrapper!.findAll('[data-card]')).toHaveLength(3)
    expect(wrapper!.text()).not.toContain('com ficha ou revenda')
    expect(card('lines')).toContain('1 sem quantidade')
    draft.setQuantity(draft.manualLines[1]!.key, null)
    await flushPromises()
    expect(barText()).toBe('10/11 a 17/11 · 2 itens sem quantidade')
    expect(salesService.previewPosting).not.toHaveBeenCalled()

    draft.setQuantity(draft.manualLines[0]!.key, '1.000')
    draft.setQuantity(draft.manualLines[1]!.key, '2.000')
    await settle()
    expect(barText()).toBe('10/11 a 17/11 · sem faturamento · 2 itens')
    expect(card('lines')).toContain('Todos com quantidade')
    expect(launchButton().attributes()).not.toHaveProperty('disabled')
    expect(wrapper!.get('[data-part="no-value"]').text()).toContain('Este lançamento não tem faturamento.')

    draft.setManualRevenue('2800.00')
    await settle()
    expect(barText()).toBe('10/11 a 17/11 · R$ 2.800,00 · 2 itens')
    expect(card('revenue')).toContain('R$ 2.800,00')
    expect((lastBody() as PostingRequest & { revenue?: string }).revenue).toBe('2800.00')

    draft.setManualRevenue('0.00')
    await flushPromises()
    expect(wrapper!.text()).toContain('Informe um valor maior que zero ou deixe em branco.')
    expect(launchButton().attributes()).toHaveProperty('disabled')
  })

  it('marks the resale lines in the consumption', async () => {
    // Sales 14 · case 20
    vi.mocked(salesService.previewPosting).mockResolvedValue(preview({ items: [previewItems()[5]!, previewItems()[6]!] }))
    await mountView('/vendas/novo?modo=manual')
    const draft = usePostingDraftStore()
    draft.addLine(manualLine())
    draft.addLine(manualLine({ kind: 'resale_item', id: RESALE_ITEM_ID, name: 'Chopp claro 350 ml', subtitle: 'Bebidas' }))
    for (const line of draft.manualLines) draft.setQuantity(line.key, '1.000')
    await settle()

    await radio('Consumo esperado').trigger('click')

    expect(vi.mocked(salesService.previewPosting).mock.calls.at(-1)![0]).toMatchObject({ source: 'manual' })
    expect(wrapper!.findAll('[data-part="subtitle"]').map((node) => node.text())).toEqual(['Secos · comprado', 'Bebidas · revenda'])
  })
})

describe('NewPostingView: the products (moved from the pairing screen)', () => {
  const pendingRows = () => linkedProducts(['linked', 'pending', 'pending'])
  const rowOf = (name: string) => wrapper!.findAll('tbody tr[data-key]').find((row) => row.text().includes(name))!
  const situations = () =>
    wrapper!
      .findAllComponents({ name: 'BaseSelect' })
      .find((select) => select.props('label') === 'Situação')!
      .props('options')
      .map((option: { label: string }) => option.label)

  async function open(products = pendingRows()) {
    vi.mocked(salesService.resolveProducts).mockResolvedValue(resolved(products))
    await mountView()
    await chooseFile()
    await settle()
    return products
  }

  async function check(row: ReturnType<typeof rowOf>) {
    const box = row.get('input[type="checkbox"]')
    ;(box.element as HTMLInputElement).checked = true
    await box.trigger('change')
    await flushPromises()
  }

  it('shows the refused destination under its row', async () => {
    // Sales 12 · case 14
    vi.spyOn(salesService, 'saveLink').mockRejectedValue(new ApiError(422, 'LINK_TARGET_INVALID', 'Escolha um insumo comprado ativo.'))
    await open()

    await rowOf('Refrigerante').get('[data-action="ignore"]').trigger('click')
    await flushPromises()

    expect(rowOf('Refrigerante').get('[data-part="row-error"]').text()).toBe('Escolha um insumo comprado ativo.')
    expect(situations()).toContain('A ligar (2)')
  })

  it('brings the suggestion back when a link the server sent without it is undone', async () => {
    // Sales 12 · case 15; Sales 17 · case 15
    const products = linkedProducts(['linked', 'linked', 'linked'])
    const suggested = {
      ...products[0]!,
      link: null,
      status: 'suggested' as const,
      suggestion: { kind: 'ignore' as const, recipe: null, item: null, similarity: null, confidence: 'high' as const, reason: 'PLACEHOLDER_NAME' as const },
    }
    vi.spyOn(salesService, 'deleteLink').mockResolvedValue()
    await open(products)
    vi.mocked(salesService.resolveProducts).mockResolvedValue(resolved([suggested]))

    await rowOf('Pizza Margherita').get('[data-action="unlink"]').trigger('click')
    await settle()

    expect(salesService.deleteLink).toHaveBeenCalledWith(products[0]!.link!.id)
    expect(rowOf('Pizza Margherita').get('[data-part="suggestion"]').text()).toContain('Ignorar o produto')
  })

  it('applies every high-confidence suggestion at once', async () => {
    const products = pendingRows()
    products[1] = {
      ...products[1]!,
      status: 'suggested',
      suggestion: { kind: 'ignore', recipe: null, item: null, similarity: null, confidence: 'high', reason: 'PLACEHOLDER_NAME' },
    }
    vi.spyOn(salesService, 'acceptSuggestions').mockResolvedValue({ applied: 1, result: resolved(linkedProducts(['linked', 'ignored', 'pending'])) })
    await open(products)

    await button('Aceitar todas as sugestões (1)').trigger('click')
    await flushPromises()

    expect(situations()).toEqual(['Todas as situações', 'A ligar (1)', 'Ligados (1)', 'Ignorados (1)'])
    expect(hasButton('Aceitar todas as sugestões (1)')).toBe(false)
  })

  it('offers to try again when the products cannot be read', async () => {
    vi.mocked(salesService.resolveProducts).mockRejectedValueOnce(new Error('rede')).mockResolvedValue(resolved(linkedProducts()))
    await mountView()
    await chooseFile()
    await settle()

    expect(wrapper!.get('[data-part="pairing-error"]').text()).toContain('Não foi possível carregar os produtos.')
    await button('Tentar de novo').trigger('click')
    await settle()
    expect(wrapper!.find('[data-part="pairing-error"]').exists()).toBe(false)
    expect(barText()).toContain('tudo ligado')
  })

  it('ignores the selected ones after the confirmation, in one call', async () => {
    // Sales 17 · case 13
    const call = vi
      .spyOn(salesService, 'ignoreProducts')
      .mockResolvedValue({ applied: 2, result: resolved(linkedProducts(['linked', 'ignored', 'ignored'])) })
    await open()

    await check(rowOf('Refrigerante'))
    await check(rowOf('Pizza grande'))
    await button('Ignorar selecionados').trigger('click')
    await flushPromises()
    expect(dialog()!.textContent).toContain('Ignorar 2 produtos?')
    dialogButton('Ignorar selecionados').click()
    await flushPromises()

    expect(call).toHaveBeenCalledTimes(1)
    expect(call.mock.calls[0]![1].sort()).toEqual(['000210', '000999'])
    expect(situations()).toContain('Ignorados (2)')
    expect(dialog()).toBeNull()
  })

  it('keeps everything on a failed batch', async () => {
    // Sales 17 · case 14; Sales 19 · case 10
    vi.spyOn(salesService, 'ignoreProducts').mockRejectedValue(new ApiError(500, 'INTERNAL_ERROR', 'Tente de novo.'))
    await open()

    await button('Ignorar restantes (2)').trigger('click')
    await flushPromises()
    dialogButton('Ignorar restantes').click()
    await flushPromises()

    expect(wrapper!.text()).toContain('Nenhum produto foi ignorado. Tente de novo.')
    expect(situations()).toContain('A ligar (2)')
  })

  it('undoes the selected links after the confirmation', async () => {
    // Sales 19 · case 09
    const call = vi.spyOn(salesService, 'undoLinks').mockResolvedValue({ applied: 1, result: resolved(linkedProducts(['pending', 'pending', 'pending'])) })
    await open()
    wrapper!.findAllComponents({ name: 'BaseSelect' }).find((select) => select.props('label') === 'Situação')!.vm.$emit('update:modelValue', 'linked')
    await flushPromises()

    await check(rowOf('Pizza Margherita'))
    await button('Desfazer selecionados').trigger('click')
    await flushPromises()
    expect(dialog()!.textContent).toContain('Desfazer 1 ligação?')
    dialogButton('Desfazer selecionados').click()
    await flushPromises()

    expect(call.mock.calls[0]![1]).toEqual(['001577'])
    expect(situations()).toContain('Ligados (0)')
  })

  it('goes to the review once the products arrive, however long they take', async () => {
    let answer!: (value: ReturnType<typeof resolved>) => void
    vi.mocked(salesService.resolveProducts).mockReturnValue(new Promise((resolve) => (answer = resolve)))
    await mountView()
    await chooseFile()
    expect(document.activeElement?.id).not.toBe('review-title')

    answer(resolved(linkedProducts()))
    await flushPromises()
    expect(document.activeElement?.id).toBe('review-title')
  })

  it('says in the bar how many products are ignored, when nothing is left to link', async () => {
    vi.mocked(salesService.resolveProducts).mockResolvedValue(resolved(linkedProducts(['linked', 'ignored', 'ignored'])))
    await mountView()
    await chooseFile()
    await settle()

    expect(barText()).toBe('10/11 a 17/11 · R$ 3.716,22 · nada a ligar · 2 ignorados')
    expect(card('pending')).toContain('Nada a ligar')
  })

  it('gives the focus to the refusal of the file', async () => {
    vi.mocked(salesService.importFile).mockRejectedValue(new ApiError(422, 'IMPORT_EMPTY', 'O arquivo não tem nenhuma venda para lançar.'))
    await mountView()
    await chooseFile()

    expect(document.activeElement).toBe(wrapper!.get('[data-part="upload"] [role="alert"]').element)
  })

  it('gives the focus to the status filter after a batch', async () => {
    vi.mocked(salesService.resolveProducts).mockResolvedValue(
      resolved([pairingProduct({ status: 'suggested', suggestion: { kind: 'recipe', recipe: RECIPE_CALABRESA, item: null, confidence: 'high', reason: 'SAME_NAME' } as PairingProduct['suggestion'] })]),
    )
    vi.spyOn(salesService, 'acceptSuggestions').mockResolvedValue({ applied: 1, result: resolved(linkedProducts()) })
    await mountView()
    await chooseFile()
    const accept = button('Aceitar todas as sugestões (1)')
    ;(accept.element as HTMLElement).focus()
    await accept.trigger('click')
    await settle(700)

    expect(document.activeElement).toBe(wrapper!.get('[data-part="status-filter"] button').element)
  })

  it('shows neither figures nor notices in a manual entry without items', async () => {
    await mountView('/vendas/novo?modo=manual')
    await settle()

    expect(wrapper!.find('[data-part="summary-cards"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="no-value"]').exists()).toBe(false)
    expect(wrapper!.get('#review-title').text()).toBe('2. Informe o que foi vendido')
    expect(wrapper!.text()).not.toContain('O que você liga fica salvo')
  })
})
