import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { ApiError } from '@/shared/api/errors'
import { BaseCombobox, BaseSegmentedControl, BaseSelect, BaseTooltipProvider } from '@/shared/components'

import {
  CHOSEN_MOLHO,
  labelUse,
  LOT_ID,
  LOT_LABELS,
  orderDetail,
  orderItem,
  PENDING,
  preview,
  previewItem,
  PRODUCTION_TEST_ROUTES,
} from '../fixtures'
import { productionService } from '../service'
import type { Order, OrderItem } from '../types'
import NewProductionView from './NewProductionView.vue'
import OrderDetailView from './OrderDetailView.vue'

// Production 10: the completion with shelf life, the labels, the order and Nova Produção (no
// separation since Production 21: the readings of the order limit the expiry)

const REFRIGERADO = { conservation_mode_id: '0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d41', name: 'Refrigerado', temperature_range: 'até 4 °C', shelf_life: { value: 3, unit: 'days' as const, hours: 72 } }
const CONGELADO = { conservation_mode_id: '0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d42', name: 'Congelado', temperature_range: '−18 °C ou menos', shelf_life: { value: 30, unit: 'days' as const, hours: 720 } }

const FUNDO_LOT = { id: '7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e87', code: 'OP-2026-087', item_name: 'Fundo de Legumes', expires_at: '2026-11-04T23:00:00Z' }

function semi(name: string, fields: Partial<OrderItem>): OrderItem {
  return orderItem('tomate', {
    item: { id: name === 'Fundo de Legumes' ? '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c02' : '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c04', name, unit: 'l', kind: 'semi_prepared', is_active: true },
    required_quantity: name === 'Fundo de Legumes' ? '2.000' : '1.000',
    ...fields,
  })
}

/** Fundo de Legumes read in the order from OP-2026-087 (the lot that expires first). */
const READ_FUNDO = semi('Fundo de Legumes', { read_quantity: '2.000' })
const FUNDO_USE = labelUse({ lot: FUNDO_LOT, unit: 'l', quantity: '2.000', remaining_quantity: '2.000' })

let wrapper: VueWrapper | undefined
let router: Router

async function mountDetail(order: Order) {
  vi.spyOn(productionService, 'getOrder').mockResolvedValue(order)
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Ana Souza', email: 'ana@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Restaurante Bella Massa', role: 'cook' },
  })
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      ...PRODUCTION_TEST_ROUTES.map(([path, name]) => ({ path, name, component: { render: () => null } })),
      { path: '/fichas-tecnicas/:recipeId', name: 'ficha-tecnica', component: { render: () => null } },
    ],
  })
  await router.push(`/producao/${PENDING.id}`)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(OrderDetailView, { orderId: PENDING.id })) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')!
const dialogButton = (text: string) => [...dialog().querySelectorAll<HTMLButtonElement>('button')].find((node) => node.textContent?.trim() === text)
const pageButton = (text: string) => wrapper!.findAll('button').find((node) => node.text() === text)

async function typeDecimal(name: string, value: string) {
  const input = dialog().querySelector<HTMLInputElement>(`input[name="${name}"]`)!
  input.dispatchEvent(new Event('focus'))
  input.value = value
  input.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}

async function openCompletion(order: Order) {
  await mountDetail(order)
  await pageButton('Concluir produção')!.trigger('click')
  await flushPromises()
  await chooseWholeLot()
}

/** No portioning comes chosen (F5): the tests that complete a whole lot choose it. */
async function chooseWholeLot() {
  const radio = [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] [role="radio"]')].find((node) => node.textContent?.trim() === 'Lote inteiro')!
  radio.click()
  await flushPromises()
}

/** "Continuar" on the data, then "Conferi, concluir" on the labels read (Production 21). */
async function confirmCompletion() {
  dialogButton('Continuar')!.click()
  await flushPromises()
  dialogButton('Conferi, concluir')!.click()
  await flushPromises()
}

async function portion(quantity: string, count: string) {
  wrapper!.findAllComponents(BaseSegmentedControl).find((control) => control.props('legend') === 'Porcionamento')!.vm.$emit('update:modelValue', 'portions')
  await flushPromises()
  await typeDecimal('portionQuantity', quantity)
  const countInput = dialog().querySelector<HTMLInputElement>('input[name="portionCount"]')!
  countInput.value = count
  countInput.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}

beforeEach(() => {
  setActivePinia(createPinia())
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date('2026-11-04T13:40:00Z'))
  vi.stubGlobal('print', vi.fn())
})

afterEach(() => {
  window.dispatchEvent(new Event('afterprint'))
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('CompleteOrderDialog with shelf life', () => {
  it('starts on the first copied mode with its period', async () => {
    // case 1
    await openCompletion(orderDetail({ shelf_lives: [REFRIGERADO, CONGELADO] }))

    const mode = wrapper!.findAllComponents(BaseSelect).find((select) => select.props('options').length === 2)!
    expect(mode.props('modelValue')).toBe(REFRIGERADO.conservation_mode_id)
    expect(dialog().textContent).toContain('Prazo: 3 dias')
  })

  it('counts one label for the whole lot and the portions with the remainder', async () => {
    // case 2
    await openCompletion(orderDetail({ shelf_lives: [REFRIGERADO], planned_quantity: '10.000' }))
    await typeDecimal('actualQuantity', '9,5')
    expect(dialog().querySelector('[data-part="completion-summary"]')!.textContent).toContain('1 etiqueta')

    await portion('2', '4')
    expect(dialog().querySelector('[data-part="completion-summary"]')!.textContent).toContain('5 etiquetas4 porções de 2 L + restante de 1,5 L')
  })

  it('refuses portions above the yield before sending', async () => {
    // case 3
    const complete = vi.spyOn(productionService, 'completeOrder')
    await openCompletion(orderDetail({ shelf_lives: [REFRIGERADO], planned_quantity: '10.000' }))
    await typeDecimal('actualQuantity', '9,5')
    await portion('2', '5')
    dialogButton('Continuar')!.click()
    await flushPromises()

    expect(complete).not.toHaveBeenCalled()
    expect(dialog().textContent).toContain('5 porções de 2 L passam do rendimento de 9,5 L.')
  })

  it('offers only units of the same dimension', async () => {
    // case 4
    await openCompletion(orderDetail({ shelf_lives: [REFRIGERADO] }))
    await portion('2', '4')
    const unit = wrapper!.findAllComponents(BaseSelect).find((select) => select.props('options').some((option: { value: string | null }) => option.value === 'ml'))!
    expect(unit.props('options').map((option: { value: string | null }) => option.value)).toEqual(['l', 'ml'])
  })

  it('foresees the expiry by the mode without semi-prepared items', async () => {
    // case 5
    await openCompletion(orderDetail({ shelf_lives: [REFRIGERADO] }))
    await typeDecimal('actualQuantity', '15')
    const summary = dialog().querySelector('[data-part="completion-summary"]')!
    expect(summary.textContent).toContain('Validade prevista')
    expect(summary.querySelector('[data-part="shorter-expiry"]')).toBeNull()
  })

  it('foresees the expiry limited by the lot of a label read in the order', async () => {
    // case 6
    await openCompletion(orderDetail({ shelf_lives: [REFRIGERADO], items: [READ_FUNDO, orderItem('tomate')], label_uses: [FUNDO_USE] }))
    await typeDecimal('actualQuantity', '15')
    const summary = dialog().querySelector('[data-part="completion-summary"]')!
    expect(summary.querySelector('[data-part="shorter-expiry"]')!.textContent).toBe('Menor prazo')
    expect(summary.querySelector('[data-part="limited-by"]')!.textContent).toContain('Limitada pelo Fundo de Legumes OP-2026-087.')
  })

  it('still asks to confirm a deviation above 20%', async () => {
    // case 9
    await openCompletion(orderDetail({ shelf_lives: [REFRIGERADO] }))
    await typeDecimal('actualQuantity', '19')
    expect(dialogButton('Continuar mesmo assim')).toBeDefined()
  })

  it('sends the mode and the portioning', async () => {
    const complete = vi.spyOn(productionService, 'completeOrder').mockResolvedValue({
      id: PENDING.id,
      code: PENDING.code,
      status: 'completed',
      cancel_kind: null,
      actual_quantity: '9.500',
      yield_variance_percent: '-5.00',
      lot: null,
    })
    await openCompletion(orderDetail({ shelf_lives: [REFRIGERADO, CONGELADO], planned_quantity: '10.000' }))
    await typeDecimal('actualQuantity', '9,5')
    await portion('2', '4')
    await confirmCompletion()

    expect(complete).toHaveBeenCalledWith(PENDING.id, {
      actual_quantity: '9.500',
      conservation_mode_id: REFRIGERADO.conservation_mode_id,
      portioning: { kind: 'portions', portion_quantity: '2.000', portion_unit: 'l', portion_count: 4 },
    })
  })

  it('shows the alert with the recipe link for an order of before the lots', async () => {
    // case 16
    vi.spyOn(productionService, 'completeOrder').mockRejectedValue(
      new ApiError(409, 'RECIPE_WITHOUT_SHELF_LIFE', 'Cadastre a validade na ficha técnica para concluir esta produção.'),
    )
    await openCompletion(orderDetail())
    expect(dialog().querySelector('[data-part="no-modes"]')).not.toBeNull()
    await typeDecimal('actualQuantity', '15')
    await confirmCompletion()

    expect(dialog().textContent).toContain('Cadastre a validade na ficha técnica para concluir esta produção.')
    expect(dialog().querySelector('[data-part="recipe-link"]')!.getAttribute('href')).toBe(`/fichas-tecnicas/${PENDING.recipe.id}`)
  })
})

describe('LabelsPreviewDialog', () => {
  it('opens with the new lot, switches the label and prints all of them', async () => {
    // case 11
    const lot = {
      id: LOT_ID,
      code: 'OP-2026-084',
      expires_at: '2026-11-06T17:32:00Z',
      status: 'valid' as const,
      conservation_mode: { name: 'Refrigerado', temperature_range: 'até 4 °C', shelf_life: { value: 3, unit: 'days' as const, hours: 72 } },
      label_count: 5,
      balance: '9.500',
      limited_by: null,
      origin_unlotted: false,
      origin_corrected: false,
    }
    vi.spyOn(productionService, 'completeOrder').mockResolvedValue({
      id: PENDING.id,
      code: PENDING.code,
      status: 'completed',
      cancel_kind: null,
      actual_quantity: '9.500',
      yield_variance_percent: '-5.00',
      lot,
    })
    const labels = { ...LOT_LABELS, labels: LOT_LABELS.labels.map((label) => ({ ...label, printable: true, status: 'stored' as const })) }
    vi.spyOn(productionService, 'getLotLabels').mockResolvedValue(labels)
    const record = vi.spyOn(productionService, 'registerLabelPrints').mockResolvedValue(labels)
    await openCompletion(orderDetail({ shelf_lives: [REFRIGERADO], planned_quantity: '10.000' }))
    await typeDecimal('actualQuantity', '9,5')
    await confirmCompletion()

    expect(dialog().textContent).toContain('Pré-visualização das etiquetas')
    expect(dialog().textContent).toContain('Produção concluída. O lote OP-2026-084 entrou no estoque com 9,5 L.')
    const cards = [...dialog().querySelectorAll<HTMLButtonElement>('[data-part="label-card"]')]
    expect(cards).toHaveLength(5)
    cards[4]!.click()
    await flushPromises()
    expect(dialog().textContent).toContain('MOLHO DE TOMATE BASE - 1,5 L')

    dialogButton('Imprimir 5 Etiquetas')!.click()
    await flushPromises()
    expect(record).toHaveBeenCalledWith(LOT_ID, labels.labels.map((label) => label.portion_id))
    window.dispatchEvent(new Event('afterprint'))
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')).toBeNull()
  })
})

describe('OrderDetailView with shelf life and lot', () => {
  it('shows the copied shelf life and no separation', async () => {
    // case 12
    await mountDetail(orderDetail({ shelf_lives: [REFRIGERADO, CONGELADO], items: [READ_FUNDO, orderItem('tomate')] }))

    expect(wrapper!.get('[data-part="shelf-life-card"]').text()).toContain('Refrigerado · 3 dias')
    expect(wrapper!.get('[data-part="shelf-life-card"]').text()).toContain('Também aceita: Congelado · 30 dias')
    for (const part of ['separation-hint', 'separation-status', 'separated', 'separation-pending']) {
      expect(wrapper!.find(`[data-part="${part}"]`).exists()).toBe(false)
    }
    expect(pageButton('Ler ou digitar código')).toBeUndefined()
  })

  it('shows the lot of a completed order and the lots consumed', async () => {
    // case 13
    const completed = orderDetail({
      status: 'completed',
      actual_quantity: '9.500',
      closed_at: '2026-11-04T13:00:00Z',
      shelf_lives: [REFRIGERADO],
      lot: {
        id: LOT_ID,
        code: 'OP-2026-084',
        expires_at: '2026-11-04T23:00:00Z',
        status: 'valid',
        conservation_mode: { name: 'Refrigerado', temperature_range: 'até 4 °C', shelf_life: { value: 3, unit: 'days', hours: 72 } },
        label_count: 5,
        balance: '9.500',
        limited_by: FUNDO_LOT,
        origin_unlotted: false,
        origin_corrected: false,
      },
      items: [semi('Fundo de Legumes', { consumed_lots: [{ lot: FUNDO_LOT, quantity: '2.000' }] })],
    })
    await mountDetail(completed)

    const card = wrapper!.get('[data-part="order-lot"]')
    expect(card.get('[data-part="lot-link"]').attributes('href')).toBe(`/producao/lotes/${LOT_ID}`)
    expect(card.text()).toContain('Menor prazo')
    expect(wrapper!.get('[data-part="consumed-lots"]').text()).toContain('OP-2026-087 · 2 L')
    await pageButton('Imprimir etiquetas')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.fullPath).toBe(`/producao/lotes/${LOT_ID}?imprimir=todas`)
  })
})

describe('NewProductionView with shelf life', () => {
  async function mountNew() {
    useAuthStore().setSession({
      access_token: 't',
      token_type: 'bearer',
      user: { id: '99999999-9999-4999-8999-999999999999', name: 'Ana Souza', email: 'ana@ristoapp.com.br' },
      company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'cook' },
    })
    router = createRouter({
      history: createMemoryHistory(),
      routes: [
        ...PRODUCTION_TEST_ROUTES.map(([path, name]) => ({ path, name, component: { render: () => null } })),
        { path: '/fichas-tecnicas/:recipeId', name: 'ficha-tecnica', component: { render: () => null } },
      ],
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

  it('refuses a recipe without shelf life with the warning and the link', async () => {
    // case 14
    vi.useRealTimers()
    const blocked = { id: '6f1c2a3b-4d5e-4f60-8a71-b2c3d4e5f609', code: 'REC-009', name: 'Creme de Confeiteiro', category: { name: 'Sobremesa' }, has_shelf_life: false }
    vi.spyOn(productionService, 'searchSubRecipes').mockResolvedValue([blocked])
    const getRecipe = vi.spyOn(productionService, 'getRecipe')
    await mountNew()
    const combobox = wrapper!.getComponent(BaseCombobox)
    combobox.vm.$emit('update:search', 'cre')
    await new Promise((resolve) => setTimeout(resolve, 350))
    await flushPromises()

    expect(combobox.props('options')[0].description).toContain('Sem validade')
    combobox.vm.$emit('update:modelValue', { value: blocked.id, label: blocked.name })
    await flushPromises()

    expect(getRecipe).not.toHaveBeenCalled()
    const warning = wrapper!.get('[data-part="recipe-without-shelf-life"]')
    expect(warning.text()).toContain('Cadastre a validade na ficha técnica para abrir esta produção (admin ou estoquista).')
    expect(warning.get('a').attributes('href')).toBe(`/fichas-tecnicas/${blocked.id}`)
  })

  it('shows the lots to use first and the shelf life of the card, without stock', async () => {
    // case 15; Production 21 · case 8
    vi.useRealTimers()
    vi.spyOn(productionService, 'searchSubRecipes').mockResolvedValue([])
    vi.spyOn(productionService, 'getRecipe').mockResolvedValue(CHOSEN_MOLHO)
    vi.spyOn(productionService, 'previewOrders').mockResolvedValue(
      preview([
        previewItem('caldo', {
          item: { id: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c04', name: 'Fundo de Legumes', unit: 'l', kind: 'semi_prepared', is_active: true },
          use_first: [FUNDO_LOT],
        }),
        previewItem('tomate'),
      ]),
    )
    await mountNew()
    wrapper!.getComponent(BaseCombobox).vm.$emit('update:modelValue', { value: CHOSEN_MOLHO.id, label: CHOSEN_MOLHO.name })
    await flushPromises()
    await new Promise((resolve) => setTimeout(resolve, 450))
    await flushPromises()

    expect(wrapper!.get('[data-part="shelf-life"]').text()).toBe('Refrigerado 3 dias')
    const rows = wrapper!.findAll('tbody tr')
    expect(rows[0]!.get('[data-part="use-first"]').text()).toContain('OP-2026-087 vence')
    expect(rows[1]!.get('[data-part="use-first"]').text()).toBe('—')
    expect(wrapper!.find('[data-part="separated-note"]').exists()).toBe(false)
  })
})
