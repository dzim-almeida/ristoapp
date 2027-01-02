import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { ApiError } from '@/shared/api/errors'
import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { CHEESE, NEW_CHEESE, unitChangePreview, unitChangeRecipe } from '../components/unit-change.fixtures'
import { UNIT_CHANGE_DEBOUNCE_MS } from '../constants'
import { inventoryService } from '../service'
import UnitChangeView from './UnitChangeView.vue'

const PIZZA = unitChangeRecipe()
const TOKEN = 'a'.repeat(64)

let wrapper: VueWrapper
let router: Router
let client: QueryClient
const getItem = vi.spyOn(inventoryService, 'getItem')
const ask = vi.spyOn(inventoryService, 'previewUnitChange')
const change = vi.spyOn(inventoryService, 'changeUnit')

const page = () => wrapper.text()
const button = (label: string) => wrapper.findAll('button').find((candidate) => candidate.text() === label)!

async function mountView() {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin', is_owner: false },
  })
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/estoque', name: 'estoque-visao-geral', component: { render: () => null } },
      { path: '/estoque/insumos/:itemId', name: 'estoque-insumo', component: { render: () => null } },
      { path: '/estoque/insumos/:itemId/trocar-unidade', name: 'estoque-insumo-trocar-unidade', component: { render: () => null } },
    ],
  })
  await router.push(`/estoque/insumos/${CHEESE.id}/trocar-unidade`)
  client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(UnitChangeView, { itemId: CHEESE.id })) },
    { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: client }]] } },
  )
  await flushPromises()
}

async function typeIn(selector: string, text: string) {
  const input = wrapper.get<HTMLInputElement>(selector)
  await input.trigger('focus')
  input.element.value = text
  await input.trigger('input')
  await flushPromises()
}
const settle = async () => {
  await vi.advanceTimersByTimeAsync(UNIT_CHANGE_DEBOUNCE_MS)
  await flushPromises()
}

async function fill(quantity = '50') {
  wrapper.findComponent(BaseSelect).vm.$emit('update:modelValue', 'un')
  await flushPromises()
  await typeIn('input[name="quantity"]', quantity)
  await settle()
}
async function toReview() {
  await mountView()
  await fill()
  await wrapper.get('form').trigger('submit')
  await flushPromises()
}
async function confirm(password = 'segredo') {
  if (password) await wrapper.get('input[name="password"]').setValue(password)
  await wrapper.get('form').trigger('submit')
  await flushPromises()
}

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
  vi.spyOn(window, 'scrollTo').mockImplementation(() => undefined)
  setActivePinia(createPinia())
  getItem.mockReset().mockResolvedValue(CHEESE)
  ask.mockReset().mockResolvedValue(unitChangePreview())
  change.mockReset().mockResolvedValue({ old_item_id: CHEESE.id, item: NEW_CHEESE })
})
afterEach(() => {
  wrapper.unmount()
  document.body.innerHTML = ''
  vi.useRealTimers()
})

describe('UnitChangeView', () => {
  it('goes forward only with a valid preview, and back with what was typed', async () => {
    // case 11
    await mountView()
    expect(wrapper.get('h1').text()).toBe('Trocar unidade de medida')
    expect(page()).toContain('Queijo · hoje em kg')
    expect(page()).toContain('não dá para desfazer')
    expect(button('Conferir fichas').attributes()).toHaveProperty('disabled')
    await fill()
    await wrapper.get('form').trigger('submit')
    await flushPromises()
    expect(wrapper.get('h1').text()).toBe('Confira antes de trocar')

    await typeIn(`[data-recipe="${PIZZA.recipe_id}"]`, '2')
    await button('Voltar').trigger('click')
    await flushPromises()
    expect(wrapper.get<HTMLInputElement>('input[name="quantity"]').element.value).toBe('50')
    await button('Conferir fichas').trigger('submit')
    await flushPromises()
    expect(wrapper.get<HTMLInputElement>(`[data-recipe="${PIZZA.recipe_id}"]`).element.value).toBe('2')
    expect(ask).toHaveBeenCalledTimes(1)
  })

  it('has no recipe to check when none uses the item, and stays when something blocks', async () => {
    ask.mockResolvedValueOnce(unitChangePreview({ recipes: [] }))
    await mountView()
    await fill()
    expect(button('Conferir troca').exists()).toBe(true)
    ask.mockResolvedValueOnce(unitChangePreview({ review_token: null, blocks: [{ code: 'X', message: 'Contagem aberta.' }] }))
    await typeIn('input[name="quantity"]', '60')
    await settle()
    expect(page()).toContain('Contagem aberta.')
    expect(button('Conferir fichas').attributes()).toHaveProperty('disabled')
  })

  it('changes the unit and opens the new item with the notice', async () => {
    // cases 9 and 14
    const invalidate = vi.spyOn(QueryClient.prototype, 'invalidateQueries')
    await toReview()
    await typeIn(`[data-recipe="${PIZZA.recipe_id}"]`, '2')
    await confirm()
    expect(change.mock.calls).toEqual([
      [CHEESE.id, { unit: 'un', new_quantity: '50.000', review_token: TOKEN, recipes: [{ recipe_id: PIZZA.recipe_id, quantity: '2.000' }], password: 'segredo' }],
    ])
    expect(router.currentRoute.value.params.itemId).toBe(NEW_CHEESE.id)
    expect(router.options.history.state.inventoryNotice).toBe('Unidade de Queijo trocada para un.')
    const touched = invalidate.mock.calls.map(([filters]) => (filters as { queryKey: string[] }).queryKey.join())
    expect(touched).toEqual(expect.arrayContaining(['inventory', 'recipes', 'purchasing', 'production', 'stock-count']))
  })

  it('sends one request on a double click', async () => {
    // case 13
    await toReview()
    await wrapper.get('input[name="password"]').setValue('segredo')
    void wrapper.get('form').trigger('submit')
    void wrapper.get('form').trigger('submit')
    await flushPromises()
    expect(change).toHaveBeenCalledTimes(1)
  })

  it('keeps everything but a wrong password', async () => {
    // case 12
    await toReview()
    await typeIn(`[data-recipe="${PIZZA.recipe_id}"]`, '2')
    change.mockRejectedValueOnce(new ApiError(422, 'INVALID_PASSWORD', 'Senha incorreta.', { password: 'Senha incorreta.' }))
    await confirm()
    expect(wrapper.get('[data-field="password"]').text()).toContain('Senha incorreta.')
    expect(document.activeElement?.getAttribute('name')).toBe('password')
    expect(wrapper.get<HTMLInputElement>('input[name="password"]').element.value).toBe('')
    expect(wrapper.get<HTMLInputElement>(`[data-recipe="${PIZZA.recipe_id}"]`).element.value).toBe('2')
  })

  it('shows a new preview when something else changed, with the quantities of the recipes that still exist', async () => {
    // case 12
    const gone = unitChangeRecipe({ recipe_id: '22222222-2222-4222-8222-222222222222', name: 'Massa' })
    ask.mockResolvedValueOnce(unitChangePreview({ recipes: [PIZZA, gone] }))
    await toReview()
    await typeIn(`[data-recipe="${PIZZA.recipe_id}"]`, '2')
    await typeIn(`[data-recipe="${gone.recipe_id}"]`, '3')
    change.mockRejectedValueOnce(new ApiError(409, 'UNIT_CHANGE_REVIEW_STALE', 'Algo mudou.'))
    ask.mockResolvedValueOnce(unitChangePreview({ review_token: 'b'.repeat(64) }))
    await confirm()
    expect(wrapper.get('[data-part="alert"]').text()).toBe('Algo mudou.')
    expect(wrapper.get('h1').text()).toBe('Confira antes de trocar')
    await confirm('')
    expect(change.mock.calls[1]![1]).toMatchObject({ review_token: 'b'.repeat(64), recipes: [{ recipe_id: PIZZA.recipe_id, quantity: '2.000' }] })
  })

  it('asks for the equivalence again when the stock changed meanwhile', async () => {
    // case 12, revision 1: "10 kg are 50 un" says nothing about 8 kg
    await toReview()
    change.mockRejectedValueOnce(new ApiError(409, 'UNIT_CHANGE_REVIEW_STALE', 'Algo mudou.'))
    getItem.mockResolvedValue({ ...CHEESE, stock: '8.000' })
    ask.mockResolvedValueOnce(unitChangePreview({ item: { ...unitChangePreview().item, stock: '8.000' } }))
    await confirm()
    expect(wrapper.get('h1').text()).toBe('Trocar unidade de medida')
    expect(page()).toContain('Algo mudou.')
    expect(page()).toContain('8 kg de Queijo equivalem a quantas unidades?')
  })

  it('asks the other question when the stock ran out', async () => {
    // case 12
    await toReview()
    change.mockRejectedValueOnce(new ApiError(422, 'UNIT_CHANGE_QUANTITY_MISMATCH', 'O saldo deste insumo mudou.', { new_quantity: 'O saldo deste insumo mudou.' }))
    getItem.mockResolvedValue({ ...CHEESE, stock: '0.000' })
    await confirm()
    expect(page()).toContain('O saldo deste insumo mudou.')
    expect(page()).toContain('1 un de Queijo equivale a quanto?')
    expect(wrapper.get<HTMLInputElement>('input[name="quantity"]').element.value).toBe('')
  })

  it('goes back to the first screen with what blocks the change', async () => {
    // case 12
    await toReview()
    change.mockRejectedValueOnce(new ApiError(409, 'UNIT_CHANGE_BLOCKED', 'Resolva as pendências.'))
    ask.mockResolvedValueOnce(unitChangePreview({ review_token: null, blocks: [{ code: 'ITEM_IN_OPEN_COUNT', message: 'Contagem CT-0001 aberta.' }] }))
    await confirm()
    expect(wrapper.get('h1').text()).toBe('Trocar unidade de medida')
    expect(wrapper.get('[data-part="blocks"]').text()).toBe('Contagem CT-0001 aberta.')
  })

  it('leads to the recipe whose quantity became zero', async () => {
    // case 12
    await toReview()
    change.mockRejectedValueOnce(new ApiError(409, 'UNIT_CHANGE_ZERO_QUANTITY', 'A quantidade ficou zerada em: Pizza.'))
    await confirm()
    expect(page()).toContain('A quantidade ficou zerada em: Pizza.')
    expect(document.activeElement?.getAttribute('aria-label')).toBe('Nova quantidade em Pizza')
  })

  it('leads to the new item when someone else already changed it', async () => {
    // case 12
    await toReview()
    change.mockRejectedValueOnce(new ApiError(409, 'ITEM_REPLACED', 'Este insumo foi substituído.', { replaced_by_id: NEW_CHEESE.id }))
    getItem.mockResolvedValue({ ...CHEESE, is_active: false, replaced_by: { id: NEW_CHEESE.id, name: 'Queijo', unit: 'un' } })
    await confirm()
    expect(wrapper.get('[data-part="replaced"]').text()).toContain('Este insumo foi substituído por Queijo (un)')
    expect(wrapper.find('form').exists()).toBe(false)
    await button('Abrir insumo novo').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.params.itemId).toBe(NEW_CHEESE.id)
  })

  it('tries again with the same token when the system is busy or the network fails', async () => {
    // case 12
    await toReview()
    change.mockRejectedValueOnce(new ApiError(409, 'UNIT_CHANGE_BUSY', 'O sistema está gravando.'))
    await confirm()
    expect(wrapper.get('[data-part="alert"]').text()).toBe('O sistema está gravando.')
    change.mockRejectedValueOnce(new ApiError(0, 'NETWORK_ERROR', 'Sem conexão.'))
    await confirm('')
    expect(wrapper.get('[data-part="alert"]').text()).toBe('Sem conexão.')
    await confirm('')
    expect(change.mock.calls.map(([, body]) => body.review_token)).toEqual([TOKEN, TOKEN, TOKEN])
    expect(ask).toHaveBeenCalledTimes(1)
    expect(router.currentRoute.value.name).toBe('estoque-insumo')
  })
})
