import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router, type RouteRecordRaw } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { POSTING_ROUTE_NAME, SALES_ROUTE_NAME, SHORTFALLS_ROUTE_NAME, STOCK_ITEM_ROUTE_NAME } from '../constants'
import { postingDetail } from '../fixtures'
import { salesService } from '../service'
import PostingDetailView from './PostingDetailView.vue'

let router: Router
let wrapper: VueWrapper | undefined
const stub = { render: () => null }

async function mountView({ state = {}, shortfalls = true } = {}) {
  const routes: RouteRecordRaw[] = [
    { path: '/vendas', name: SALES_ROUTE_NAME, component: stub },
    { path: '/vendas/:postingId', name: POSTING_ROUTE_NAME, component: PostingDetailView },
    { path: '/estoque/insumos/:itemId', name: STOCK_ITEM_ROUTE_NAME, component: stub },
  ]
  if (shortfalls) routes.push({ path: '/vendas/divergencias', name: SHORTFALLS_ROUTE_NAME, component: stub })
  router = createRouter({ history: createMemoryHistory(), routes })
  await router.push({ name: POSTING_ROUTE_NAME, params: { postingId: postingDetail().id }, state })
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(PostingDetailView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
  return wrapper
}

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(salesService, 'getPosting').mockResolvedValue(postingDetail())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

/** Opens the "Ações" menu of the header and returns its items (user review 2026-11-20). */
async function openActions() {
  await wrapper!.get('[data-part="actions"]').trigger('keydown', { key: 'Enter' })
  await new Promise((resolve) => setTimeout(resolve, 0))
  return [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')]
}
const action = async (label: string) => (await openActions()).find((node) => node.textContent?.includes(label))!

describe('PostingDetailView', () => {
  it('shows a confirmed posting with its header, actions, cards and tables', async () => {
    // Sales 14 · case 21
    await mountView()

    expect(salesService.getPosting).toHaveBeenCalledWith(postingDetail().id)
    expect(wrapper!.get('h1').text()).toBe('Lançamento VD-2026-007')
    expect(wrapper!.get('[data-part="status"]').text()).toBe('Confirmado')
    expect(wrapper!.get('[data-part="subtitle"]').text()).toMatch(/^Vendas de 03\/11 a 09\/11\/2026 · enviado em \d{2}\/11\/2026 às \d{2}:\d{2} por Carlos André$/)
    // The actions in one "Ações" menu, as the item detail of the stock (user review 2026-11-20)
    expect(wrapper!.get('[data-part="actions"]').text()).toBe('Ações')
    // The shortfalls left the menu for a notice above the cards (user review 2026-11-23)
    expect((await openActions()).map((node) => node.textContent?.trim())).toEqual(['Estornar lançamento'])
    expect(wrapper!.get('[data-part="shortfalls-notice"]').text()).toContain('3 insumos com divergência neste lançamento')
    await wrapper!.get('[data-part="actions"]').trigger('keydown', { key: 'Escape' })
    const cards = wrapper!.get('[data-part="result-cards"]').text()
    expect(cards).toContain('R$ 18.432,50')
    expect(cards).toContain('7 insumos baixados')
    expect(cards).toContain('92%')
    expect(cards).toContain('3 insumos')
    expect(cards).toContain('Pendentes de resolver')
    expect(cards).toContain('5 insumos')
    expect(cards).toContain('Depois desta baixa')
    const below = wrapper!.get('section[aria-labelledby="below-minimum-title"]')
    expect(below.findAll('tbody tr')).toHaveLength(5)
    expect(below.text()).toContain('Sem estoque')
    expect(below.text()).toContain('Crítico')
    expect(below.find('a[aria-label="Ver no estoque: Frango (peito)"]').exists()).toBe(true)
    expect(wrapper!.get('section[aria-labelledby="posting-items-title"]').findAll('tbody tr')).toHaveLength(6)

    await wrapper!.get('[data-part="shortfalls-action"]').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(SHORTFALLS_ROUTE_NAME)
  })

  it('says the posting was confirmed when coming from the review, and shows a reversal without actions', async () => {
    // Sales 14 · case 22
    await mountView({ state: { confirmed: 'VD-2026-007' } })
    expect(wrapper!.get('[data-part="confirmed"]').text()).toBe('Lançamento VD-2026-007 confirmado.')
    expect(router.options.history.state.confirmed).toBeNull()
    wrapper!.unmount()

    vi.mocked(salesService.getPosting).mockResolvedValue(
      postingDetail({
        status: 'reversed',
        reversal: { reversed_at: new Date(2026, 10, 16, 10, 2).toISOString(), reversed_by_name: 'Marcos Silva', reason: 'Arquivo do dia errado' },
      }),
    )
    await mountView()
    expect(wrapper!.get('[data-part="status"]').text()).toBe('Estornado')
    expect(wrapper!.get('[data-part="reversed"]').text()).toBe('Estornado em 16/11/2026 às 10:02 por Marcos Silva. Justificativa: Arquivo do dia errado.')
    expect(wrapper!.find('[data-part="actions"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="confirmed"]').exists()).toBe(false)
  })

  it('does not repeat the final period of a justification', async () => {
    // Found in the e2e check (V10): "...ponta a ponta.." on the reversal notice
    vi.mocked(salesService.getPosting).mockResolvedValue(
      postingDetail({
        status: 'reversed',
        reversal: { reversed_at: new Date(2026, 10, 16, 10, 2).toISOString(), reversed_by_name: 'Marcos Silva', reason: 'Arquivo do dia errado.' },
      }),
    )
    await mountView()
    expect(wrapper!.get('[data-part="reversed"]').text()).toBe('Estornado em 16/11/2026 às 10:02 por Marcos Silva. Justificativa: Arquivo do dia errado.')
  })

  it('names the section by a title that exists, also while loading and on an error', async () => {
    // Code review of Sales 14: aria-labelledby pointed to a title not drawn yet
    vi.mocked(salesService.getPosting).mockReturnValue(new Promise(() => {}))
    await mountView()
    const loading = wrapper!.get('section')
    expect(loading.attributes('aria-labelledby')).toBeUndefined()
    expect(loading.attributes('aria-label')).toBe('Lançamento')
    wrapper!.unmount()

    vi.mocked(salesService.getPosting).mockResolvedValue(postingDetail())
    await mountView()
    const loaded = wrapper!.get('section')
    expect(document.getElementById(loaded.attributes('aria-labelledby')!)?.textContent).toBe('Lançamento VD-2026-007')
  })

  it('tells a missing posting apart from a network error', async () => {
    // Sales 14 · case 23
    vi.mocked(salesService.getPosting).mockRejectedValue(new ApiError(404, 'POSTING_NOT_FOUND', 'Lançamento não encontrado.'))
    await mountView()
    expect(wrapper!.get('[data-part="posting-error"]').text()).toContain('Lançamento não encontrado.')
    expect(wrapper!.get('[data-part="posting-error"]').text()).toContain('Voltar para Vendas')
    wrapper!.unmount()

    vi.mocked(salesService.getPosting).mockRejectedValue(new ApiError(503, 'SERVICE_UNAVAILABLE', 'Fora do ar'))
    await mountView()
    expect(wrapper!.get('[data-part="posting-error"]').text()).toContain('Não foi possível carregar o lançamento.')
    vi.mocked(salesService.getPosting).mockResolvedValue(postingDetail())
    await wrapper!.findAll('button').find((node) => node.text() === 'Tentar novamente')!.trigger('click')
    await flushPromises()
    expect(wrapper!.get('h1').text()).toBe('Lançamento VD-2026-007')
  })

  describe('reversal (Sales 15)', () => {
    const dialog = () => document.querySelector('[role="dialog"]')!
    async function fill(password = 'segredo') {
      const reason = dialog().querySelector<HTMLTextAreaElement>('textarea')!
      reason.value = 'Arquivo do período errado: o caixa gerou outro relatório.'
      reason.dispatchEvent(new Event('input'))
      const field = dialog().querySelector<HTMLInputElement>('input[type="password"]')!
      field.value = password
      field.dispatchEvent(new Event('input'))
      await flushPromises()
    }
    const confirm = async () => {
      dialog().querySelector<HTMLButtonElement>('[data-part="confirm-reversal"]')!.click()
      await flushPromises()
    }

    it('opens the dialog with the summary', async () => {
      // Sales 15 · case 18
      await mountView()
      ;(await action('Estornar lançamento')).click()
      await flushPromises()
      expect(dialog().querySelector('[data-part="summary"]')!.textContent).toBe('7 insumos · 3 divergências pendentes')
      expect(dialog().textContent).toContain('R$ 18.432,50')
    })

    it('reverses the posting, reloads the stock and shows it reversed without actions', async () => {
      // Sales 15 · case 19
      const reversed = postingDetail({
        status: 'reversed',
        reversal: { reversed_at: new Date(2026, 10, 16, 10, 2).toISOString(), reversed_by_name: 'Carlos André', reason: 'Arquivo do período errado' },
      })
      vi.spyOn(salesService, 'reversePosting').mockResolvedValue(reversed)
      await mountView()
      vi.mocked(salesService.getPosting).mockResolvedValue(reversed)
      ;(await action('Estornar lançamento')).click()
      await flushPromises()
      await fill()
      await confirm()

      expect(salesService.reversePosting).toHaveBeenCalledWith(postingDetail().id, { reason: 'Arquivo do período errado: o caixa gerou outro relatório.', password: 'segredo' })
      expect(wrapper!.get('[data-part="status"]').text()).toBe('Estornado')
      expect(wrapper!.find('[data-part="actions"]').exists()).toBe(false)
      expect(wrapper!.find('[data-part="actions"]').exists()).toBe(false)
      expect(wrapper!.get('[data-part="notice"]').text()).toBe('Lançamento VD-2026-007 estornado.')
    })

    it('keeps the session on a wrong password', async () => {
      // Sales 15 · case 20
      vi.spyOn(salesService, 'reversePosting').mockRejectedValue(new ApiError(422, 'INVALID_PASSWORD', 'Senha incorreta.', { password: 'Senha incorreta.' }))
      await mountView()
      ;(await action('Estornar lançamento')).click()
      await flushPromises()
      await fill('errada')
      await confirm()

      expect(dialog().textContent).toContain('Senha incorreta.')
      expect(router.currentRoute.value.name).toBe(POSTING_ROUTE_NAME)
    })

    it('closes and reloads when the posting was already reversed', async () => {
      // Sales 15 · case 21
      vi.spyOn(salesService, 'reversePosting').mockRejectedValue(new ApiError(409, 'POSTING_ALREADY_REVERSED', 'Este lançamento já foi estornado.'))
      await mountView()
      ;(await action('Estornar lançamento')).click()
      await flushPromises()
      await fill()
      await confirm()

      expect(document.querySelector('[role="dialog"]')).toBeNull()
      expect(wrapper!.get('[data-part="notice"]').text()).toBe('Este lançamento já foi estornado.')
      expect(salesService.getPosting).toHaveBeenCalledTimes(2)
    })
  })
})
