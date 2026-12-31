import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router, type RouteRecordRaw } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { NEW_POSTING_ROUTE_NAME, PAIRING_ROUTE_NAME, POSTING_ROUTE_NAME, REVIEW_ROUTE_NAME, SALES_ROUTE_NAME } from '../constants'
import { importResult, MANUAL_OPTIONS, manualLine, OVERLAP, salesStatus, VALUE_QUESTION } from '../fixtures'
import { salesService } from '../service'
import { usePostingDraftStore } from '../store'
import NewPostingView from './NewPostingView.vue'

let router: Router
let wrapper: VueWrapper | undefined

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

const stub = { render: () => null }

async function mountView({ pairing = false, posting = false, review = false, path = '/vendas/novo' } = {}) {
  const routes: RouteRecordRaw[] = [
    { path: '/vendas', name: SALES_ROUTE_NAME, component: stub },
    { path: '/vendas/novo', name: NEW_POSTING_ROUTE_NAME, component: stub },
  ]
  if (pairing) routes.push({ path: '/vendas/novo/pareamento', name: PAIRING_ROUTE_NAME, component: stub })
  if (posting) routes.push({ path: '/vendas/:postingId', name: POSTING_ROUTE_NAME, component: stub })
  if (review) routes.push({ path: '/vendas/novo/conferencia', name: REVIEW_ROUTE_NAME, component: stub })
  router = createRouter({ history: createMemoryHistory(), routes })
  await router.push(path)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(NewPostingView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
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

/** The period check waits 300 ms after the last change. */
async function settle() {
  await new Promise((resolve) => setTimeout(resolve, 350))
  await flushPromises()
}

const button = (text: string) => wrapper!.findAll('button').find((node) => node.text() === text)!

beforeEach(() => {
  setActivePinia(createPinia())
  // The browser's day of the frame (644:2): 18/11/2026
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date(2026, 10, 18, 12, 0))
  vi.spyOn(salesService, 'getStatus').mockResolvedValue(salesStatus())
  vi.spyOn(salesService, 'checkPeriod').mockResolvedValue([])
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('NewPostingView', () => {
  it('reads the file, suggests the period and goes to the pairing', async () => {
    // Sales 11 · case 14
    const read = vi.spyOn(salesService, 'importFile').mockResolvedValue(importResult())
    await mountView({ pairing: true })

    expect(wrapper!.get('h1').text()).toBe('Novo Lançamento')
    expect(wrapper!.get('[data-part="step-count"]').text()).toBe('Etapa 1 de 4')
    expect(wrapper!.get('[data-part="suggestion"]').text()).toBe('Sugerido a partir do último lançamento: de 10/11 até ontem.')
    // The duration is a field like the period, only it cannot be typed into (user review 2026-11-20)
    const duration = wrapper!.get<HTMLInputElement>('[data-part="duration"] input')
    expect(duration.element.value).toBe('8 dias')
    expect(duration.attributes('readonly')).toBeDefined()
    expect(wrapper!.get('[data-part="duration"] label').text()).toBe('Duração')
    expect(button('Continuar para o pareamento').attributes('disabled')).toBeDefined()

    await chooseFile()
    await settle()

    expect(read).toHaveBeenCalledWith(expect.any(File))
    const draft = usePostingDraftStore()
    expect(draft.imported?.rows).toHaveLength(3)
    expect(draft.period).toEqual({ start: '2026-11-10', end: '2026-11-17' })
    expect(salesService.checkPeriod).toHaveBeenLastCalledWith({ start: '2026-11-10', end: '2026-11-17' })
    expect(wrapper!.get('[data-part="products-read"]').text()).toBe('3 produtos lidos')
    expect(wrapper!.get('[data-part="file-meta"]').text()).toBe('14 KB · CSV · 3 produtos lidos')

    await button('Continuar para o pareamento').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(PAIRING_ROUTE_NAME)
  })

  it('stays when the pairing route does not exist yet', async () => {
    // Sales 11 · case 14
    vi.spyOn(salesService, 'importFile').mockResolvedValue(importResult())
    await mountView()
    await chooseFile()
    await settle()

    await button('Continuar para o pareamento').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(NEW_POSTING_ROUTE_NAME)
  })

  it('reads the file again with the chosen columns, keeping the period', async () => {
    // Sales 11 · case 13 (view)
    const read = vi.spyOn(salesService, 'importFile').mockResolvedValue(importResult())
    await mountView()
    await chooseFile()

    const quantity = wrapper!.findAllComponents({ name: 'BaseSelect' })[2]!
    quantity.vm.$emit('update:modelValue', 'total')
    await flushPromises()

    expect(read).toHaveBeenLastCalledWith(expect.any(File), {
      code_column: 'codigo',
      name_column: 'nome',
      quantity_column: 'total',
      price_column: 'valor',
      total_column: 'total',
    })
    expect(usePostingDraftStore().period).toEqual({ start: '2026-11-10', end: '2026-11-17' })
  })

  it('explains the refused files with their lists and keeps "Continuar" off', async () => {
    // Sales 11 · case 15
    const read = vi.spyOn(salesService, 'importFile')
    await mountView({ posting: true })

    read.mockRejectedValueOnce(
      new ApiError(422, 'IMPORT_COLUMNS_NOT_FOUND', 'Não encontramos as colunas de código e quantidade. Gere o relatório agrupado por Produto/Serviço.', {}, [
        { field: 'headers', message: 'Produto' },
        { field: 'headers', message: 'Vendas' },
      ]),
    )
    await chooseFile()
    expect(wrapper!.get('[data-part="file-error"]').text()).toContain('Não encontramos as colunas de código e quantidade.')
    expect(wrapper!.get('[data-part="error-list"]').text()).toBe('Produto, Vendas')

    read.mockRejectedValueOnce(
      new ApiError(422, 'IMPORT_DUPLICATED_CODES', 'O relatório repete códigos de produto. Gere o relatório agrupado por Produto/Serviço.', {}, [
        { field: 'code', message: '001577' },
      ]),
    )
    await chooseFile()
    expect(wrapper!.get('[data-part="error-list"]').text()).toBe('001577')

    read.mockRejectedValueOnce(
      new ApiError(409, 'FILE_ALREADY_POSTED', 'Este arquivo já foi lançado em 15/11/2026 (VD-2026-004).', {}, [
        { field: OVERLAP.posting_id, message: 'VD-2026-004' },
      ]),
    )
    await chooseFile()
    expect(wrapper!.get('[data-part="file-error"]').text()).toContain('Este arquivo já foi lançado em 15/11/2026 (VD-2026-004).')
    const open = wrapper!.findAll('a').find((link) => link.text() === 'Abrir lançamento')!
    expect(open.attributes('href')).toBe(`/vendas/${OVERLAP.posting_id}`)
    expect(button('Continuar para o pareamento').attributes('disabled')).toBeDefined()

    read.mockRejectedValueOnce(new Error('rede'))
    await chooseFile()
    expect(wrapper!.get('[data-part="file-error"]').text()).toContain('Não foi possível ler o arquivo. Tente de novo.')
  })

  it('offers no "Abrir lançamento" without the posting route', async () => {
    // Sales 11 · case 15
    vi.spyOn(salesService, 'importFile').mockRejectedValue(
      new ApiError(409, 'FILE_ALREADY_POSTED', 'Este arquivo já foi lançado em 15/11/2026 (VD-2026-004).', {}, [
        { field: OVERLAP.posting_id, message: 'VD-2026-004' },
      ]),
    )
    await mountView()
    await chooseFile()

    expect(wrapper!.findAll('a').some((link) => link.text() === 'Abrir lançamento')).toBe(false)
  })

  it('warns about an overlapping period and about a reversed posting of the file', async () => {
    // Sales 11 · case 16
    vi.mocked(salesService.checkPeriod).mockResolvedValue([OVERLAP])
    vi.spyOn(salesService, 'importFile').mockResolvedValue(
      importResult({
        reversed_postings: [
          { posting_id: OVERLAP.posting_id, code: 'VD-2026-004', confirmed_at: '2026-11-15T13:00:00Z', reversed_at: '2026-11-16T13:00:00Z' },
        ],
      }),
    )
    await mountView()
    await chooseFile()
    usePostingDraftStore().setPeriod({ start: '2026-11-08', end: '2026-11-17' })
    await settle()

    expect(wrapper!.get('[data-part="overlap"]').text()).toContain(
      '08/11 e 09/11 já estão no lançamento VD-2026-007 (03/11 a 09/11/2026).',
    )
    // Only the posted days: no explanation under them (user review 2026-11-22)
    expect(wrapper!.get('[data-part="overlap"]').text()).not.toContain('O sistema só avisa')
    // Sales 21 · case 20
    expect(wrapper!.get('[data-part="reversed-notice"]').text()).toBe('Este arquivo já foi lançado em 15/11 e cancelado em 16/11 (VD-2026-004).')
    expect(button('Continuar para o pareamento').attributes('disabled')).toBeUndefined()
  })

  it('shows a period error on the field', async () => {
    await mountView()
    usePostingDraftStore().setPeriod({ start: '2026-11-10', end: '2026-11-25' })
    await flushPromises()

    expect(wrapper!.text()).toContain('O fim do período não pode passar de amanhã.')
  })

  it('empties the draft on "Limpar" and goes back on "Cancelar"', async () => {
    // Sales 11 · case 17
    vi.spyOn(salesService, 'importFile').mockResolvedValue(importResult())
    await mountView()
    await chooseFile()

    await button('Limpar').trigger('click')
    expect(usePostingDraftStore().imported).toBeNull()
    // The suggested period comes back: only the upload is gone
    expect(usePostingDraftStore().period).toEqual({ start: '2026-11-10', end: '2026-11-17' })
    expect(wrapper!.text()).toContain('Arraste o arquivo aqui ou escolha no computador')

    await chooseFile()
    await button('Cancelar').trigger('click')
    await flushPromises()
    expect(usePostingDraftStore().imported).toBeNull()
    expect(usePostingDraftStore().period).toBeNull()
    expect(router.currentRoute.value.name).toBe(SALES_ROUTE_NAME)
  })

  it('tells that a reload lost the upload', async () => {
    // Sales 11 §9.9: the guard of the next steps brings this notice
    await mountView()
    // The guard comes from another step: a different route
    await router.push({ name: SALES_ROUTE_NAME })
    await router.replace({ name: NEW_POSTING_ROUTE_NAME, state: { salesNotice: 'Os dados do envio se perderam ao recarregar a página. Envie o arquivo de novo.' } })
    wrapper!.unmount()
    wrapper = mount(
      { render: () => h(BaseTooltipProvider, () => h(NewPostingView)) },
      { global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )
    await flushPromises()

    expect(wrapper.get('[data-part="draft-lost"]').text()).toBe('Os dados do envio se perderam ao recarregar a página. Envie o arquivo de novo.')
    expect(wrapper.get('[data-part="reload-warning"]').text()).toBe('Os dados do envio ficam só nesta página. Se você recarregar, envie o arquivo de novo.')
  })

  describe('the value column and the revenue (Sales 32)', () => {
    const asked = () =>
      importResult({
        columns: { ...importResult().columns, price: 'Valor', total: null, value_confirmed: false },
        value_question: VALUE_QUESTION,
        total_revenue: null,
      })
    const COLUMNS = { code_column: 'codigo', name_column: 'nome', quantity_column: 'quantidade', value_confirmed: 'true' }

    it('keeps "Continuar" off while the question is open', async () => {
      // Sales 32 · case 04
      vi.spyOn(salesService, 'importFile').mockResolvedValue(asked())
      await mountView({ pairing: true })
      await chooseFile()
      await settle()

      expect(wrapper!.text()).toContain('A coluna “Valor” é o preço de cada unidade ou o total vendido?')
      expect(wrapper!.text()).toContain('Responda o que a coluna “Valor” traz para continuar.')
      expect(button('Continuar para o pareamento').attributes('disabled')).toBeDefined()
      expect(wrapper!.find('[data-part="revenue-read"]').exists()).toBe(false)
    })

    it.each([
      ['É por unidade', { price_column: 'Valor', total_column: '' }],
      ['É o total', { price_column: '', total_column: 'Valor' }],
    ])('reads the file again with "%s", keeping the period, and focuses the revenue', async (label, values) => {
      // Sales 32 · case 02
      const read = vi.spyOn(salesService, 'importFile').mockResolvedValueOnce(asked()).mockResolvedValue(importResult())
      await mountView({ pairing: true })
      await chooseFile()
      await settle()

      await button(label).trigger('click')
      await flushPromises()

      expect(read).toHaveBeenLastCalledWith(expect.any(File), { ...COLUMNS, ...values })
      expect(usePostingDraftStore().period).toEqual({ start: '2026-11-10', end: '2026-11-17' })
      const revenue = wrapper!.get('[data-part="revenue-read"]')
      expect(revenue.text()).toBe('Faturamento lido: R$ 3.716,22. Confira com o total do caixa.')
      expect(document.activeElement).toBe(revenue.element)
      expect(button('Continuar para o pareamento').attributes('disabled')).toBeUndefined()
    })

    it('keeps the question when the answer cannot be read', async () => {
      // Sales 32 §8.1
      vi.spyOn(salesService, 'importFile').mockResolvedValueOnce(asked()).mockRejectedValue(new Error('rede'))
      await mountView()
      await chooseFile()

      await button('É o total').trigger('click')
      await flushPromises()

      expect(wrapper!.get('[data-part="answer-error"]').text()).toBe('Não foi possível ler o arquivo com essa escolha. Tente de novo.')
      expect(button('É o total').attributes('disabled')).toBeUndefined()
      expect(wrapper!.find('[data-part="file-error"]').exists()).toBe(false)
    })

    it('shows the revenue read, or that the file has no values', async () => {
      // Sales 32 · case 04
      const read = vi.spyOn(salesService, 'importFile').mockResolvedValueOnce(importResult())
      await mountView()
      await chooseFile()
      expect(wrapper!.get('[data-part="revenue-read"]').text()).toBe('Faturamento lido: R$ 3.716,22. Confira com o total do caixa.')

      read.mockResolvedValueOnce(importResult({ total_revenue: null }))
      await chooseFile()
      expect(wrapper!.get('[data-part="revenue-read"]').text()).toBe('O arquivo não tem valores de venda.')
      expect(wrapper!.find('[data-part="unread-values"]').exists()).toBe(false)
    })

    it.each([1, 12])('lists %i values that were not read', async (count) => {
      // Sales 32 · case 05
      const [sample] = importResult().rows
      const rows = Array.from({ length: count }, (_, index) => ({ ...sample!, line: index + 2, name: `PIZZA ${index + 1}`, unread_value: '1.200' }))
      vi.spyOn(salesService, 'importFile').mockResolvedValue(importResult({ rows }))
      await mountView()
      await chooseFile()

      const notice = () => wrapper!.get('[data-part="unread-values"]')
      expect(notice().text()).toContain(count === 1 ? '1 valor não foi lido' : '12 valores não foram lidos')
      expect(notice().findAll('li')[0]!.text()).toBe('PIZZA 1: “1.200”')
      expect(notice().findAll('li')).toHaveLength(Math.min(count, 10))
      if (count > 10) {
        await notice().findAll('button').find((node) => node.text() === 'Ver todos (12)')!.trigger('click')
        expect(notice().findAll('li')).toHaveLength(12)
      }
    })
  })

  describe('manual entry (Sales 13)', () => {
    beforeEach(() => {
      vi.spyOn(salesService, 'searchProductOptions').mockResolvedValue(MANUAL_OPTIONS)
    })

    const stepNames = () => wrapper!.findAll('nav[aria-label="Etapas do lançamento"] li').map((li) => li.text())

    it('switches to "Registrar manualmente" keeping the period and clearing the upload', async () => {
      // Sales 13 · case 12
      vi.spyOn(salesService, 'importFile').mockResolvedValue(importResult())
      await mountView()
      await chooseFile()
      const draft = usePostingDraftStore()
      const period = draft.period
      expect(period).not.toBeNull()

      await wrapper!.findAll('[role="radio"]').find((node) => node.text() === 'Registrar manualmente')!.trigger('click')
      await flushPromises()

      expect(router.currentRoute.value.query.modo).toBe('manual')
      expect(stepNames()).toEqual(['Registro', 'Conferência', 'Confirmação'])
      expect(wrapper!.get('[data-part="step-count"]').text()).toBe('Etapa 1 de 3')
      expect(wrapper!.text()).toContain('Pesquise os pratos e itens de revenda vendidos e informe a quantidade de cada um.')
      expect(wrapper!.text()).toContain('Informe o período que as quantidades cobrem.')
      expect(draft.period).toEqual(period)
      expect(draft.imported).toBeNull()
      expect(wrapper!.find('input[type="file"]').exists()).toBe(false)
      expect(button('Continuar para a conferência').attributes()).toHaveProperty('disabled')
    })

    it('continues only with every quantity filled and a valid period, then goes to the review', async () => {
      // Sales 13 · case 13
      await mountView({ review: true, path: '/vendas/novo?modo=manual' })
      await settle()
      const draft = usePostingDraftStore()
      draft.addLine(manualLine({ quantity: '6.500' }))
      draft.addLine(manualLine({ kind: 'resale_item', id: 'i1', name: 'Coca-Cola Zero 1 L', quantity: null }))
      await flushPromises()

      expect(wrapper!.get('[data-part="manual-counter"]').text()).toBe('Informe a quantidade de 1 item(ns).')
      expect(button('Continuar para a conferência').attributes()).toHaveProperty('disabled')

      draft.setQuantity('resale_item:i1', '10.000')
      await flushPromises()
      expect(wrapper!.get('[data-part="manual-counter"]').text()).toBe('2 itens com quantidade')
      expect(button('Continuar para a conferência').attributes()).not.toHaveProperty('disabled')

      await button('Continuar para a conferência').trigger('click')
      await flushPromises()
      expect(router.currentRoute.value.name).toBe(REVIEW_ROUTE_NAME)
    })

    it('"Cancelar" empties the manual lines and goes back', async () => {
      await mountView({ path: '/vendas/novo?modo=manual' })
      const draft = usePostingDraftStore()
      draft.addLine(manualLine())
      await button('Cancelar').trigger('click')
      await flushPromises()
      expect(draft.manualLines).toEqual([])
      expect(router.currentRoute.value.name).toBe(SALES_ROUTE_NAME)
    })
  })

  it('asks for the total only in the manual entry, and blocks an invalid one', async () => {
    // Sales 29 · case 07
    await mountView({ review: true })
    expect(wrapper!.find('[data-part="revenue"]').exists()).toBe(false)
    wrapper!.unmount()

    const draft = usePostingDraftStore()
    draft.setSource('manual')
    draft.addLine(manualLine())
    draft.setPeriod({ start: '2026-11-10', end: '2026-11-17' })
    await mountView({ review: true, path: '/vendas/novo?modo=manual' })

    const field = wrapper!.get('[data-part="revenue"]')
    expect(field.text()).toContain('Valor total vendido (opcional)')
    expect(field.text()).toContain(
      'O total do caixa no período informado. Sem ele, o CMV % das contagens desses dias não aparece. O consumo esperado continua valendo.',
    )
    expect(button('Continuar para a conferência').attributes()).not.toHaveProperty('disabled')

    draft.setManualRevenue('0.00')
    await flushPromises()
    expect(field.text()).toContain('Informe um valor maior que zero ou deixe em branco.')
    expect(button('Continuar para a conferência').attributes()).toHaveProperty('disabled')

    draft.setManualRevenue('2800.00')
    await flushPromises()
    expect(field.text()).not.toContain('Informe um valor')
    expect(button('Continuar para a conferência').attributes()).not.toHaveProperty('disabled')
  })
})
