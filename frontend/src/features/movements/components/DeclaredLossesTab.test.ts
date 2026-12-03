import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { ACTOR_ID, LOSSES_SUMMARY, LOSS_ID, declaredLoss } from '../fixtures'
import { declaredLossesService } from '../service'
import type { DeclaredLoss, Paginated } from '../types'
import DeclaredLossesTab from './DeclaredLossesTab.vue'

const COUNT = { id: '0c8a3b1e-6f2d-4e7a-9b3c-5d1e2f3a4b5c', code: 'CT-0041' }
const OTHER_ID = '2c3d4e5f-6a7b-4c8d-9e0f-1a2b3c4d5e6f'

let wrapper: VueWrapper | undefined
let router: Router

const lossesPage = (losses: DeclaredLoss[]): Paginated<DeclaredLoss> => ({
  data: losses,
  meta: { page: 1, page_size: 20, total_items: losses.length, total_pages: losses.length ? 1 : 0 },
})

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function mountTab(role: Role = 'admin', path = '/movimentacoes?aba=perdas', handlers: Record<string, unknown> = {}) {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: ACTOR_ID, name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role },
  })
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/movimentacoes', name: 'movimentacoes', component: { render: () => null } },
      { path: '/contagens/resultado/:executionId', name: 'contagem-resultado', component: { render: () => null } },
    ],
  })
  await router.push(path)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(DeclaredLossesTab, handlers)) },
    {
      attachTo: document.body,
      global: {
        plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]],
      },
    },
  )
  await flushPromises()
  return wrapper
}

const rows = () => wrapper!.findAll('tbody tr')

async function openMenu(row = 0): Promise<string[]> {
  await rows()[row]!.find('button[aria-label^="Ações para a perda"]').trigger('keydown', { key: 'Enter' })
  await flushPromises()
  const menus = document.querySelectorAll<HTMLElement>('[role="menu"][data-state="open"]')
  return [...menus[menus.length - 1]!.querySelectorAll<HTMLElement>('[role="menuitem"]')].map((node) => node.textContent?.trim() ?? '')
}

describe('DeclaredLossesTab', () => {
  it('shows the admin cards with R$ and the stockist cards without it (case 08)', async () => {
    vi.spyOn(declaredLossesService, 'listLosses').mockResolvedValue(lossesPage([declaredLoss({ estimated_value: '179.80' })]))
    vi.spyOn(declaredLossesService, 'getSummary').mockResolvedValue({ ...LOSSES_SUMMARY, open_value: '412.30' })
    await mountTab('admin')

    const cards = wrapper!.get('[data-part="losses-summary"]').text()
    expect(cards).toContain('Na semana aberta')
    expect(cards).toContain('Valor na semana')
    expect(cards).toContain('R$ 412,30')
    expect(cards).toContain('Estragou')
    expect(wrapper!.text()).toContain('Valor est.')
    expect(wrapper!.get('[data-part="value"]').text()).toBe('R$ 179,80')
    wrapper!.unmount()
    wrapper = undefined

    vi.spyOn(declaredLossesService, 'getSummary').mockResolvedValue(LOSSES_SUMMARY)
    vi.spyOn(declaredLossesService, 'listLosses').mockResolvedValue(lossesPage([declaredLoss()]))
    await mountTab('stockist')

    const stockist = wrapper!.get('[data-part="losses-summary"]').text()
    expect(stockist).toContain('Insumos com perda')
    expect(stockist).not.toContain('R$')
    expect(wrapper!.text()).not.toContain('Valor est.')
    expect(wrapper!.find('[data-part="value"]').exists()).toBe(false)
  })

  it('shows the situation of each loss, the place and the footer (case 09)', async () => {
    vi.spyOn(declaredLossesService, 'getSummary').mockResolvedValue(LOSSES_SUMMARY)
    vi.spyOn(declaredLossesService, 'listLosses').mockResolvedValue(
      lossesPage([
        declaredLoss(),
        declaredLoss({ id: OTHER_ID, situation: 'exceeds', count: COUNT, from_device: true, can_edit: false }),
      ]),
    )
    await mountTab('admin')

    const situations = wrapper!.findAll('[data-part="situation"]').map((node) => node.text())
    expect(situations).toEqual(['Em aberto', 'Maior que a saída · CT-0041 validada'])
    expect(wrapper!.findAll('[data-part="place"]').map((node) => node.text())).toEqual(['App', 'Aparelho'])
    expect(wrapper!.get('[data-part="losses-banner"]').text()).toContain('Ela não tira nada do estoque.')
    expect(wrapper!.get('[data-part="range"]').text()).toBe('Exibindo 1 a 2 de 2 perdas')
  })

  it('offers what each loss allows (case 10)', async () => {
    vi.spyOn(declaredLossesService, 'getSummary').mockResolvedValue(LOSSES_SUMMARY)
    vi.spyOn(declaredLossesService, 'listLosses').mockResolvedValue(
      lossesPage([
        declaredLoss(),
        declaredLoss({ id: OTHER_ID, situation: 'counted', count: COUNT, can_edit: false }),
        declaredLoss({ id: '3d4e5f6a-7b8c-4d9e-8f0a-1b2c3d4e5f60', situation: 'cancelled', can_edit: true }),
      ]),
    )
    await mountTab('admin')

    expect(await openMenu(0)).toEqual(['Ver detalhes', 'Corrigir', 'Cancelar perda'])
    expect(await openMenu(1)).toEqual(['Ver detalhes', 'Ver relatório'])
    // A cancelled loss only shows (§5.3)
    expect(await openMenu(2)).toEqual(['Ver detalhes'])
  })

  it('gives the stockist no report link', async () => {
    vi.spyOn(declaredLossesService, 'getSummary').mockResolvedValue(LOSSES_SUMMARY)
    vi.spyOn(declaredLossesService, 'listLosses').mockResolvedValue(
      lossesPage([declaredLoss({ situation: 'counted', count: COUNT, can_edit: false })]),
    )
    await mountTab('stockist')

    expect(await openMenu(0)).toEqual(['Ver detalhes'])
  })

  it('tells the empty tab, the empty filters and the error apart (case 11)', async () => {
    vi.spyOn(declaredLossesService, 'getSummary').mockResolvedValue(LOSSES_SUMMARY)
    const list = vi.spyOn(declaredLossesService, 'listLosses').mockResolvedValue(lossesPage([]))
    await mountTab('admin')
    expect(wrapper!.text()).toContain('Nenhuma perda declarada.')
    expect(wrapper!.text()).toContain('As perdas declaradas no aparelho e no app aparecem aqui.')
    wrapper!.unmount()
    wrapper = undefined

    await mountTab('admin', '/movimentacoes?aba=perdas&causa=dropped')
    expect(wrapper!.text()).toContain('Nenhuma perda com estes filtros.')
    await wrapper!.findAll('button').find((node) => node.text() === 'Limpar filtros')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ aba: 'perdas' })
    wrapper!.unmount()
    wrapper = undefined

    list.mockRejectedValue(new Error('rede'))
    await mountTab('admin')
    expect(wrapper!.text()).toContain('Não foi possível carregar as perdas declaradas.')
    list.mockResolvedValue(lossesPage([declaredLoss()]))
    await wrapper!.findAll('button').find((node) => node.text() === 'Tentar novamente')!.trigger('click')
    await flushPromises()
    expect(rows()).toHaveLength(1)
  })

  it('asks for the people and the period of the filters', async () => {
    vi.spyOn(declaredLossesService, 'getSummary').mockResolvedValue(LOSSES_SUMMARY)
    const list = vi.spyOn(declaredLossesService, 'listLosses').mockResolvedValue(lossesPage([]))
    await mountTab('admin', `/movimentacoes?aba=perdas&pessoa=${ACTOR_ID}&perda-periodo=tudo`)

    expect(list.mock.calls[0]![0]).toMatchObject({ actorId: ACTOR_ID, occurredFrom: null, occurredTo: null, page: 1 })
  })

  it('cancels after the confirmation and says so (case 15)', async () => {
    vi.spyOn(declaredLossesService, 'getSummary').mockResolvedValue(LOSSES_SUMMARY)
    vi.spyOn(declaredLossesService, 'listLosses').mockResolvedValue(lossesPage([declaredLoss()]))
    const cancel = vi.spyOn(declaredLossesService, 'cancel').mockResolvedValue()
    const invalidate = vi.spyOn(QueryClient.prototype, 'invalidateQueries')
    const notice = vi.fn()
    await mountTab('stockist', '/movimentacoes?aba=perdas', { onNotice: notice })

    await openMenu(0)
    ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((node) => node.textContent?.includes('Cancelar perda'))!.click()
    await flushPromises()
    const dialog = document.querySelector<HTMLElement>('[role="dialog"]')!
    expect(dialog.textContent).toContain('Cancelar esta perda?')
    expect(cancel).not.toHaveBeenCalled()

    ;[...dialog.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Cancelar perda')!.click()
    await flushPromises()

    expect(cancel).toHaveBeenCalledWith(LOSS_ID)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
    expect(notice).toHaveBeenCalledWith('Perda cancelada.')
  })

  it('asks the page to correct a loss from the menu', async () => {
    vi.spyOn(declaredLossesService, 'getSummary').mockResolvedValue(LOSSES_SUMMARY)
    vi.spyOn(declaredLossesService, 'listLosses').mockResolvedValue(lossesPage([declaredLoss()]))
    const edit = vi.fn()
    await mountTab('stockist', '/movimentacoes?aba=perdas', { onEdit: edit })

    await openMenu(0)
    ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((node) => node.textContent?.includes('Corrigir'))!.click()
    await flushPromises()

    expect(edit).toHaveBeenCalledWith(declaredLoss())
  })
})
