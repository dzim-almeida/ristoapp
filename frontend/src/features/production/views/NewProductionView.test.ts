import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { ApiError } from '@/shared/api/errors'
import { BaseCombobox, BaseTooltipProvider } from '@/shared/components'

import { CHOSEN_MASSA, CHOSEN_MOLHO, preview, previewItem, PRODUCTION_TEST_ROUTES } from '../fixtures'
import { productionService } from '../service'
import NewProductionView from './NewProductionView.vue'

let wrapper: VueWrapper | undefined
let router: Router

async function mountView() {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Ana Souza', email: 'ana.souza@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'cook' },
  })
  router = createRouter({
    history: createMemoryHistory(),
    routes: PRODUCTION_TEST_ROUTES.map(([path, name]) => ({ path, name, component: { render: () => null } })),
  })
  await router.push('/producao/nova')
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(NewProductionView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

const pause = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))
const confirmButton = () => wrapper!.findAll('button').find((button) => button.text().includes('Confirmar Pedido de Produção'))!

/** Picks recipes as the combobox does, then waits for the preview (400 ms). */
async function choose(...ids: string[]) {
  for (const id of ids) {
    wrapper!.getComponent(BaseCombobox).vm.$emit('update:modelValue', { value: id, label: id })
    await flushPromises()
  }
  await pause(450)
  await flushPromises()
}

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(productionService, 'searchSubRecipes').mockResolvedValue([])
  vi.spyOn(productionService, 'getRecipe').mockImplementation(async (id) => (id === CHOSEN_MASSA.id ? CHOSEN_MASSA : CHOSEN_MOLHO))
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('NewProductionView', () => {
  it('starts empty, without the items card and with confirm off', async () => {
    // Production 05 · case 10
    await mountView()

    expect(wrapper!.get('[data-part="empty"]').text()).toBe('Nenhuma sub-receita selecionada. Use a busca acima para começar.')
    expect(wrapper!.find('[data-part="preview"]').exists()).toBe(false)
    expect(confirmButton().attributes()).toHaveProperty('disabled')
    expect(wrapper!.text()).toContain('Ana Souza')
  })

  it('keeps confirm off with the hint when items are short', async () => {
    // Production 05 · case 11
    vi.spyOn(productionService, 'previewOrders').mockResolvedValue(preview([previewItem('tomate', { status: 'partial' })]))
    await mountView()
    await choose(CHOSEN_MOLHO.id)

    expect(wrapper!.get('[data-part="confirm-hint"]').text()).toBe('Há insumos sem saldo livre suficiente.')
    expect(confirmButton().attributes()).toHaveProperty('disabled')
  })

  it('opens two orders and goes back with their codes', async () => {
    // Production 05 · case 12 (the decimal field writes the volume with its 3 places)
    vi.spyOn(productionService, 'previewOrders').mockResolvedValue(preview([previewItem('tomate')]))
    const open = vi.spyOn(productionService, 'openOrders').mockResolvedValue([
      { id: '0b7a9c1e-2f3d-4a5b-8c6d-7e8f9a0b1c11', code: 'OP-2026-085', recipe: { ...CHOSEN_MOLHO, category_name: 'Bases' } },
      { id: '0b7a9c1e-2f3d-4a5b-8c6d-7e8f9a0b1c12', code: 'OP-2026-086', recipe: { ...CHOSEN_MASSA, category_name: 'Massas' } },
    ])
    await mountView()
    const push = vi.spyOn(router, 'push')
    await choose(CHOSEN_MOLHO.id, CHOSEN_MASSA.id)

    await confirmButton().trigger('click')
    await flushPromises()

    expect(open).toHaveBeenCalledWith([
      { recipe_id: CHOSEN_MOLHO.id, quantity: '3.000' },
      { recipe_id: CHOSEN_MASSA.id, quantity: '1.000' },
    ])
    expect(push).toHaveBeenCalledWith({
      name: 'producao-visao-geral',
      state: { productionNotice: '2 ordens criadas: OP-2026-085 e OP-2026-086.' },
    })
  })

  it('lists the items short of free stock and reloads the preview', async () => {
    // Production 05 · case 13
    const ask = vi.spyOn(productionService, 'previewOrders').mockResolvedValue(preview([previewItem('tomate')]))
    vi.spyOn(productionService, 'openOrders').mockRejectedValue(
      new ApiError(409, 'INSUFFICIENT_FREE_STOCK', 'Saldo livre insuficiente para abrir a produção.', {
        '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c01': 'Tomate Italiano: necessário 60 kg, livre 50 kg.',
      }),
    )
    await mountView()
    await choose(CHOSEN_MOLHO.id)
    const before = ask.mock.calls.length

    await confirmButton().trigger('click')
    await flushPromises()

    expect(wrapper!.text()).toContain('Saldo livre insuficiente para abrir a produção.')
    expect(wrapper!.get('[data-part="shortages"]').text()).toBe('Tomate Italiano: necessário 60 kg, livre 50 kg.')
    expect(ask.mock.calls.length).toBeGreaterThan(before)
  })

  it('puts a refused recipe on its card and keeps confirm off', async () => {
    // Production 05 · case 14
    vi.spyOn(productionService, 'previewOrders').mockResolvedValue(preview([previewItem('tomate')]))
    vi.spyOn(productionService, 'openOrders').mockRejectedValue(
      new ApiError(422, 'RECIPE_INACTIVE', 'Esta ficha técnica está inativa.', {
        'lines.1.recipe_id': 'Esta ficha técnica está inativa.',
      }),
    )
    await mountView()
    await choose(CHOSEN_MOLHO.id, CHOSEN_MASSA.id)

    await confirmButton().trigger('click')
    await flushPromises()

    const cards = wrapper!.findAll('[data-part="recipe-card"]')
    expect(cards[0]!.find('[data-part="recipe-error"]').exists()).toBe(false)
    expect(cards[1]!.get('[data-part="recipe-error"]').text()).toBe('Esta ficha técnica está inativa.')
    expect(confirmButton().attributes()).toHaveProperty('disabled')
  })

  it('clears the selection', async () => {
    // Production 05 · case 15
    vi.spyOn(productionService, 'previewOrders').mockResolvedValue(preview([previewItem('tomate')]))
    await mountView()
    await choose(CHOSEN_MOLHO.id, CHOSEN_MASSA.id)
    expect(wrapper!.findAll('[data-part="recipe-card"]')).toHaveLength(2)

    await wrapper!.get('[data-part="clear"]').trigger('click')

    expect(wrapper!.findAll('[data-part="recipe-card"]')).toHaveLength(0)
    expect(wrapper!.find('[data-part="empty"]').exists()).toBe(true)
  })
})
