import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router, type RouteRecordRaw } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { NEW_POSTING_ROUTE_NAME, PAIRING_ROUTE_NAME, POSTING_ROUTE_NAME, SALES_ROUTE_NAME } from '../constants'
import { importResult, OVERLAP, salesStatus } from '../fixtures'
import { salesService } from '../service'
import { usePostingDraftStore } from '../store'
import NewPostingView from './NewPostingView.vue'

let router: Router
let wrapper: VueWrapper | undefined

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

const stub = { render: () => null }

async function mountView({ pairing = false, posting = false } = {}) {
  const routes: RouteRecordRaw[] = [
    { path: '/vendas', name: SALES_ROUTE_NAME, component: stub },
    { path: '/vendas/novo', name: NEW_POSTING_ROUTE_NAME, component: stub },
  ]
  if (pairing) routes.push({ path: '/vendas/novo/pareamento', name: PAIRING_ROUTE_NAME, component: stub })
  if (posting) routes.push({ path: '/vendas/:postingId', name: POSTING_ROUTE_NAME, component: stub })
  router = createRouter({ history: createMemoryHistory(), routes })
  await router.push('/vendas/novo')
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
    expect(wrapper!.get('[data-part="duration"]').text()).toBe('8 dias')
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
    expect(wrapper!.get('[data-part="overlap"]').text()).toContain('O sistema só avisa: você decide.')
    expect(wrapper!.get('[data-part="reversed-notice"]').text()).toBe('Este arquivo já foi lançado em 15/11 e estornado em 16/11 (VD-2026-004).')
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
})
