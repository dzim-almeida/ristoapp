import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { RouterLink } from 'vue-router'

import { ApiError } from '@/shared/api/errors'

import { ALL_ITEMS, EMPTY_PERIODS, NOVEMBER_PERIODS, OPEN_PERIODS } from '../../test-support/fixtures'
import { mockService, openList } from '../../test-support/test-list'
import DishesListView from '../../views/DishesListView.vue'
import ItemsListView from '../../views/ItemsListView.vue'
import PricesListView from '../../views/PricesListView.vue'
import SuppliersListView from '../../views/SuppliersListView.vue'

let service: ReturnType<typeof mockService>
beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'], now: new Date('2026-12-10T12:00:00-03:00') })
  service = mockService()
})
afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
})

const NONE = { data: [], meta: { page: 1, page_size: 20, total_items: 0, total_pages: 0 } }
const PATH = '/painel/insumos?periodo=mes&mes=2026-11'

describe('ListPage', () => {
  it.each([
    ['Grupos e insumos', ItemsListView, 'Quanto saiu do estoque no período', '186 insumos'],
    ['Pratos', DishesListView, 'O custo de cada prato e quanto ele pesa no preço', '84 pratos'],
    ['Preço dos insumos', PricesListView, 'Comparado com outubro', '24 insumos'],
    ['Fornecedores', SuppliersListView, 'Compras recebidas por fornecedor', '9 fornecedores'],
  ])('has the same frame in %s', async (title, view, description, total) => {
    const { wrapper, texts } = await openList(view, PATH)

    expect(wrapper.get('h1').text()).toBe(title)
    expect(wrapper.get('header').text()).toContain(description)
    expect(wrapper.get('header').text()).toContain('Novembro · 2 ciclos')
    expect(texts('[data-part="range"]')[0]).toContain(total)
    expect(wrapper.getComponent(RouterLink).props('to')).toMatchObject({ name: 'painel-visao-geral', query: { periodo: 'mes', mes: '2026-11' } })
  })

  it('goes back to the block it came from, with the period on screen', async () => {
    const { router, button } = await openList(PricesListView, { name: 'painel-precos', query: { periodo: 'mes', mes: '2026-11' } })
    const push = vi.spyOn(router, 'push')

    await button('Voltar para o Painel')!.trigger('click')

    expect(push).toHaveBeenCalledWith({ name: 'painel-visao-geral', query: { periodo: 'mes', mes: '2026-11' }, state: { block: 'painel-precos' } })
  })

  it('puts two filters side by side on a phone, and one alone over the whole width', async () => {
    const fields = async (view: typeof PricesListView) => (await openList(view, PATH)).wrapper.get('[data-part="fields"]').classes()

    expect(await fields(PricesListView)).toContain('min-[380px]:grid-cols-[minmax(0,auto)_minmax(0,auto)]')
    expect((await fields(SuppliersListView)).join(' ')).not.toContain('grid-cols')
  })

  it('shows eight rows of skeleton while the first page loads', async () => {
    // case 12
    service.getItems.mockReturnValue(new Promise(() => {}))
    const { wrapper } = await openList(ItemsListView, PATH)

    expect(wrapper.findAll('tbody tr')).toHaveLength(8)
    expect(wrapper.get('table').attributes('aria-busy')).toBe('true')
    expect(wrapper.find('[data-part="range"]').exists()).toBe(false)
  })

  it('keeps the rows while another page loads, but not while another period does', async () => {
    const { rows, router, wrapper } = await openList(ItemsListView, PATH)
    service.getItems.mockReturnValue(new Promise(() => {}))

    await router.replace(`${PATH}&pagina=2`)
    await flushPromises()
    expect(rows()).toHaveLength(ALL_ITEMS.data.length)
    expect(wrapper.get('table').attributes('aria-busy')).toBe('true')

    await router.replace('/painel/insumos?periodo=ultimo-ciclo')
    await flushPromises()
    expect(rows()).toHaveLength(0)
  })

  it('offers to clear the filters when nothing is found', async () => {
    service.getItems.mockResolvedValue(NONE)
    const { wrapper, router, button } = await openList(ItemsListView, `${PATH}&busca=xyz`)
    expect(wrapper.text()).toContain('Nenhum insumo encontrado.')

    await button('Limpar filtros')!.trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ periodo: 'mes', mes: '2026-11' })
    expect((wrapper.get('input[type="search"]').element as HTMLInputElement).value).toBe('')
  })

  it('says when the period has nothing, without offering to clear', async () => {
    service.getPrices.mockResolvedValue(NONE)
    const { wrapper, button } = await openList(PricesListView, PATH)

    expect(wrapper.text()).toContain('Nenhuma diferença de preço para mostrar. Só entram insumos comprados antes e agora, por preços diferentes.')
    expect(button('Limpar filtros')).toBeUndefined()
  })

  it('goes to the last page when the one asked does not exist', async () => {
    // case 03
    service.getItems.mockResolvedValue({ data: [], meta: { page: 9, page_size: 20, total_items: 45, total_pages: 3 } })
    const { router } = await openList(ItemsListView, `${PATH}&pagina=9`)

    expect(router.currentRoute.value.query).toMatchObject({ pagina: '3' })
  })

  it('asks again only the list that failed', async () => {
    service.getItems.mockRejectedValueOnce(new Error('down'))
    const { wrapper, button, rows } = await openList(ItemsListView, PATH)
    expect(wrapper.get('[role="alert"]').text()).toContain('Verifique sua conexão e tente novamente.')
    expect(wrapper.text()).toContain('Novembro · 2 ciclos')

    await button('Tentar novamente')!.trigger('click')
    await flushPromises()

    expect(rows()).toHaveLength(ALL_ITEMS.data.length)
    expect(service.getPeriods).toHaveBeenCalledTimes(1)
  })

  it('opens the default period in place of one the API refuses', async () => {
    service.getItems.mockRejectedValueOnce(new ApiError(404, 'PERIOD_COUNT_NOT_FOUND', 'x'))
    const { router } = await openList(ItemsListView, `${PATH}&busca=file`)

    expect(router.currentRoute.value.query).toEqual({ busca: 'file' })
  })

  it('offers the last cycle when the period has none', async () => {
    service.getPeriods.mockResolvedValue({ ...EMPTY_PERIODS, last_cycle: NOVEMBER_PERIODS.last_cycle })
    const { wrapper, router, button } = await openList(SuppliersListView, '/painel/fornecedores?periodo=mes&mes=2026-09')
    expect(wrapper.text()).toContain('Nenhum ciclo completo em setembro.')
    expect(wrapper.find('table').exists()).toBe(false)

    await button('Ver último ciclo')!.trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ periodo: 'ultimo-ciclo' })
  })

  it('has items only after a cycle closes, and the other lists before it', async () => {
    service.getPeriods.mockResolvedValue(OPEN_PERIODS)

    const items = await openList(ItemsListView, '/painel/insumos')
    expect(items.wrapper.text()).toContain('Este ciclo ainda não fechou.')
    expect(items.wrapper.find('table').exists()).toBe(false)
    expect((await openList(SuppliersListView, '/painel/fornecedores')).rows()).not.toHaveLength(0)
  })
})
