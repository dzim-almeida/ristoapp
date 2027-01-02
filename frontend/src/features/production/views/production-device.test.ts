import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h, type Component } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { ApiError } from '@/shared/api/errors'
import { operatorsService } from '@/shared/api/operators'
import { BaseCombobox, BaseTooltipProvider } from '@/shared/components'
import { registerLabelReadingHost } from '@/shared/composables/useLabelReading'

import OrderActionsMenu from '../components/OrderActionsMenu.vue'
import { useProductionApi } from '../composables/useProductionApi'
import { deviceProductionService } from '../device/service'
import {
  CHOSEN_MOLHO,
  COMPLETED_FOR_COOK,
  LOT_FOR_COOK,
  LOT_ID,
  LOT_LABELS,
  LOT_MOVEMENTS,
  orderDetail,
  page,
  PENDING,
  preview,
  previewItem,
  PRODUCTION_TEST_ROUTES,
} from '../fixtures'
import { deviceRouteName, productionDeviceRoutes, productionRoutes } from '../route'
import { productionService } from '../service'
import type { Operator, Order } from '../types'
import LotDetailView from './LotDetailView.vue'
import LotDiscardDialog from '../components/LotDiscardDialog.vue'
import LotLossDialog from '../components/LotLossDialog.vue'
import NewProductionView from './NewProductionView.vue'
import OrderDetailView from './OrderDetailView.vue'
import ProductionView from './ProductionView.vue'

// Production 19: the production views on the shared device, with the identification step

const MARCOS = '5a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c01'
const BRUNO = '5a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c02'
const RAFAEL = '5a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c05'
/** The LIFO order of the device; Rafael Souza opened PENDING and is not among the first three. */
const OPERATORS: Operator[] = [
  { id: MARCOS, name: 'Marcos Silva' },
  { id: BRUNO, name: 'Bruno Costa' },
  { id: '5a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c03', name: 'Juliana Alves' },
  { id: '5a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c04', name: 'Ana Souza' },
  { id: RAFAEL, name: 'Rafael Souza' },
]
const REFRIGERADO = { conservation_mode_id: '0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d41', name: 'Refrigerado', temperature_range: 'até 4 °C', shelf_life: { value: 3, unit: 'days' as const, hours: 72 } }
const CLOSED = { id: PENDING.id, code: PENDING.code, status: 'completed' as const, cancel_kind: null, actual_quantity: '9.500', yield_variance_percent: '-5.00', lot: null }

const stub = { render: () => null }
const device = { device: true, public: true }
const ROUTES = [
  ...PRODUCTION_TEST_ROUTES.filter(([, name]) => name !== 'movimentacoes').map(([path, name]) => ({
    path: `/dispositivo${path}`,
    name: deviceRouteName(name),
    component: stub,
    meta: device,
  })),
  { path: '/dispositivo/fichas/:recipeId', name: 'dispositivo-ficha', component: stub, meta: device },
  ...PRODUCTION_TEST_ROUTES.map(([path, name]) => ({ path, name, component: stub })),
  { path: '/fichas-tecnicas/:recipeId', name: 'ficha-tecnica', component: stub },
]

let wrapper: VueWrapper | undefined
let router: Router
let host: ReturnType<typeof registerLabelReadingHost> | undefined

async function mountAt(path: string, view: Component, props: Record<string, unknown> = {}) {
  router = createRouter({ history: createMemoryHistory(), routes: ROUTES })
  await router.push(path)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(view, props)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

const buttons = (root: ParentNode = document.body) => [...root.querySelectorAll<HTMLButtonElement>('button')]
const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')!
const button = (text: string, root: ParentNode = document.body) => buttons(root).find((node) => node.textContent?.trim() === text)
/** The strip buttons carry the name and, once chosen, "selecionado". */
const operatorButton = (name: string) => buttons(dialogOrBody()).find((node) => node.closest('[role="group"]') !== null && node.textContent?.includes(name))
const dialogOrBody = () => document.querySelector<HTMLElement>('[role="dialog"]') ?? document.body
async function click(target: HTMLButtonElement | undefined, label = 'button') {
  expect(target, label).toBeDefined()
  target!.click()
  await flushPromises()
}

async function typeDecimal(name: string, value: string) {
  const input = dialog().querySelector<HTMLInputElement>(`input[name="${name}"]`)!
  input.dispatchEvent(new Event('focus'))
  input.value = value
  input.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}

async function typePin(pin: string) {
  for (const digit of pin) await click(button(digit, dialog()), `digit ${digit}`)
}

const pinField = () => dialog().querySelector<HTMLInputElement>('input[aria-label^="PIN"]')!

/** Opens the completion of PENDING on the device and fills the yield (step 1). */
async function toCompletionPin(order: Order = orderDetail({ shelf_lives: [REFRIGERADO], planned_quantity: '10.000' })) {
  vi.spyOn(deviceProductionService, 'getOrder').mockResolvedValue(order)
  await mountAt(`/dispositivo/producao/${PENDING.id}`, OrderDetailView, { orderId: PENDING.id })
  await click(wrapper!.findAll('button').find((node) => node.text() === 'Concluir produção')?.element as HTMLButtonElement)
  await typeDecimal('actualQuantity', '9,5')
  await chooseWholeLot()
  await click(button('Continuar', dialog()), 'Continuar')
}

/** No portioning comes chosen (F5): the tests that complete a whole lot choose it. */
async function chooseWholeLot() {
  const radio = [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] [role="radio"]')].find((node) => node.textContent?.trim() === 'Lote inteiro')!
  radio.click()
  await flushPromises()
}


beforeEach(() => {
  setActivePinia(createPinia())
  vi.stubGlobal('print', vi.fn())
  vi.spyOn(operatorsService, 'listOperators').mockResolvedValue(OPERATORS)
  // The app never answers on the device
  for (const name of ['listOrders', 'getOrder', 'completeOrder', 'openOrders', 'getLot', 'reverseReading'] as const) vi.spyOn(productionService, name)
})

afterEach(() => {
  window.dispatchEvent(new Event('afterprint'))
  wrapper?.unmount()
  wrapper = undefined
  host?.unregister()
  host = undefined
  document.body.innerHTML = ''
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('production on the device', () => {
  it('chooses the device service, keys and routes on a device route', async () => {
    // Production 19 · case 1
    let api!: ReturnType<typeof useProductionApi>
    const Probe = defineComponent(() => {
      api = useProductionApi()
      return () => null
    })
    await mountAt('/dispositivo/producao', Probe)

    expect(api.device).toBe(true)
    expect(api.api).toBe(deviceProductionService)
    expect(api.key(['production', 'list'])).toEqual(['device', 'production', 'list'])
    expect(api.routeName('producao-ordem')).toBe('dispositivo-producao-ordem')
    expect(api.routeName('ficha-tecnica')).toBe('dispositivo-ficha')
  })

  it('opens the orders only with a declared responsible', async () => {
    // Production 19 · case 2
    vi.spyOn(deviceProductionService, 'searchSubRecipes').mockResolvedValue([])
    vi.spyOn(deviceProductionService, 'getRecipe').mockResolvedValue(CHOSEN_MOLHO)
    vi.spyOn(deviceProductionService, 'previewOrders').mockResolvedValue(preview([previewItem('tomate')]))
    const open = vi.spyOn(deviceProductionService, 'openOrders').mockResolvedValue([
      { id: '0b7a9c1e-2f3d-4a5b-8c6d-7e8f9a0b1c11', code: 'OP-2026-085', recipe: { ...CHOSEN_MOLHO, category_name: 'Bases' } },
    ])
    await mountAt('/dispositivo/producao/nova', NewProductionView)
    wrapper!.getComponent(BaseCombobox).vm.$emit('update:modelValue', { value: CHOSEN_MOLHO.id, label: CHOSEN_MOLHO.name })
    await flushPromises()
    await new Promise((resolve) => setTimeout(resolve, 450))
    await flushPromises()

    const confirm = () => button('Confirmar Pedido de Produção')!
    expect(confirm().disabled).toBe(true)
    await click(confirm())
    expect(open).not.toHaveBeenCalled()

    await click(operatorButton('Marcos Silva'))
    expect(confirm().disabled).toBe(false)
    await click(confirm())

    expect(open).toHaveBeenCalledWith([{ recipe_id: CHOSEN_MOLHO.id, quantity: '3.000' }], { operator_id: MARCOS })
    expect(productionService.openOrders).not.toHaveBeenCalled()
  })

  it('completes in two steps: the data, with the check of the labels read when there is a semi, then who confirms', async () => {
    // Production 23 §10.1 on the device (the step of the labels read is gone)
    vi.spyOn(deviceProductionService, 'getOrder').mockResolvedValue(orderDetail({ shelf_lives: [REFRIGERADO], planned_quantity: '10.000' }))
    await mountAt(`/dispositivo/producao/${PENDING.id}`, OrderDetailView, { orderId: PENDING.id })
    await click(wrapper!.findAll('button').find((node) => node.text() === 'Concluir produção')?.element as HTMLButtonElement)
    const steps = () => dialog().querySelector('[data-part="steps"]')!.textContent

    expect(steps()).toContain('Etapa 1 de 2')
    expect(steps()).toContain('Dados')
    expect(steps()).toContain('Responsável e PIN')
    expect(steps()).not.toContain('Etiquetas lidas')
    expect(dialog().textContent).not.toContain('Confira as etiquetas lidas')
    await typeDecimal('actualQuantity', '9,5')
    await chooseWholeLot()
    await click(button('Continuar', dialog()), 'Continuar')
    expect(steps()).toContain('Etapa 2 de 2')
    expect(dialog().textContent).toContain('Quem está concluindo?')
  })

  it('reads labels on the device from the overview header only, with its host; the pending order has none (Production 23 §3)', async () => {
    // Operational 10 · case 30 (Production 23: the reading is not inside the order)
    host = registerLabelReadingHost()
    vi.spyOn(deviceProductionService, 'getOrder').mockResolvedValue(orderDetail())
    await mountAt(`/dispositivo/producao/${PENDING.id}`, OrderDetailView, { orderId: PENDING.id })
    expect(button('Ler etiquetas')).toBeUndefined()
    wrapper!.unmount()

    vi.spyOn(deviceProductionService, 'listOrders').mockResolvedValue(page([PENDING]))
    vi.spyOn(deviceProductionService, 'getSummary').mockResolvedValue({ pending_count: 1, completed_count: 0, cancelled_count: 0 })
    vi.spyOn(deviceProductionService, 'listCategoryOptions').mockResolvedValue([])
    vi.spyOn(deviceProductionService, 'getLotsSummary').mockResolvedValue({ valid_count: 0, expiring_count: 0, expired_with_balance_count: 0 })
    await mountAt('/dispositivo/producao', ProductionView)
    const header = document.querySelector('header')!
    expect(buttons(header).map((node) => node.textContent?.trim())).toEqual(['Nova Produção', 'Ler etiqueta'])
    expect(document.querySelector('[data-part="expiry-review"]')).toBeNull()
    await click(button('Ler etiqueta')!, 'Ler etiqueta')
    expect(host.pending.value).toEqual({ request: null })
  })

  it('opens the order and the lot with the answers of the cook', async () => {
    // Production 21 · case 30
    vi.spyOn(deviceProductionService, 'getOrder').mockResolvedValue(COMPLETED_FOR_COOK)
    await mountAt(`/dispositivo/producao/${PENDING.id}`, OrderDetailView, { orderId: PENDING.id })
    expect(wrapper!.find('[data-part="cost-card"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="value"]').exists()).toBe(false)
    wrapper!.unmount()

    vi.spyOn(deviceProductionService, 'getLot').mockResolvedValue(LOT_FOR_COOK)
    vi.spyOn(deviceProductionService, 'getLotLabels').mockResolvedValue(LOT_LABELS)
    vi.spyOn(deviceProductionService, 'listLotMovements').mockResolvedValue(LOT_MOVEMENTS)
    await mountAt(`/dispositivo/producao/lotes/${LOT_ID}`, LotDetailView, { lotId: LOT_ID })

    expect(wrapper!.find('[data-part="lot-balance"]').exists()).toBe(false)
    expect(wrapper!.get('[data-part="lot-portions"]').text()).toBe('3 de 4 porções de 2 L')
    expect(productionService.getLot).not.toHaveBeenCalled()
  })

  it('registers a portion loss on the device with the PIN as the last step (Production 23 case 09)', async () => {
    // Production 23 §10.3 and §12: the device asks the PIN at the end, through its own route
    vi.spyOn(deviceProductionService, 'getLot').mockResolvedValue({ ...LOT_FOR_COOK, portioning: 'portions' } as never)
    vi.spyOn(deviceProductionService, 'getLotLabels').mockResolvedValue(LOT_LABELS)
    const loss = vi.spyOn(deviceProductionService, 'registerLotLoss').mockResolvedValue(LOT_FOR_COOK as never)
    const emitted: unknown[] = []
    await mountAt(`/dispositivo/producao/lotes/${LOT_ID}`, LotLossDialog, {
      open: true,
      'onUpdate:open': () => {},
      lot: LOT_FOR_COOK,
      onConfirm: (payload: unknown, operator: unknown) => emitted.push([payload, operator]),
    })
    await flushPromises()

    const portions = () => [...dialog().querySelectorAll<HTMLElement>('[data-part="portions"] input')]
    portions()[0]!.click()
    await flushPromises()
    ;[...dialog().querySelectorAll<HTMLElement>('[role="radio"]')].find((node) => node.textContent?.trim() === 'Estragou')!.click()
    const area = dialog().querySelector<HTMLTextAreaElement>('textarea[name="justification"]')!
    area.value = 'Caiu no chão da cozinha'
    area.dispatchEvent(new Event('input'))
    await flushPromises()
    await click(button('Continuar', dialog()), 'Continuar')
    expect(dialog().textContent).toContain('Quem está registrando a perda?')
    await click(operatorButton('Marcos Silva'), 'Marcos Silva')
    await typePin('1234')

    expect(emitted).toEqual([
      [{ cause: 'spoiled', justification: 'Caiu no chão da cozinha', portion_numbers: [expect.any(Number)] }, { operator_id: MARCOS, pin: '1234' }],
    ])
    expect(loss).not.toHaveBeenCalled()
  })

  it('discards an expired lot on the device with its justification and the PIN last (Production 23 §10.4)', async () => {
    const emitted: unknown[] = []
    await mountAt(`/dispositivo/producao/lotes/${LOT_ID}`, LotDiscardDialog, {
      open: true,
      'onUpdate:open': () => {},
      lot: { ...LOT_FOR_COOK, status: 'expired' },
      onConfirm: (justification: unknown, operator: unknown) => emitted.push([justification, operator]),
    })
    const area = dialog().querySelector<HTMLTextAreaElement>('textarea[name="justification"]')!
    area.value = 'Venceu na câmara fria'
    area.dispatchEvent(new Event('input'))
    await flushPromises()
    await click(button('Continuar', dialog()), 'Continuar')
    await click(operatorButton('Marcos Silva'), 'Marcos Silva')
    await typePin('1234')

    expect(emitted).toEqual([['Venceu na câmara fria', { operator_id: MARCOS, pin: '1234' }]])
  })

  it('has no route of the separation (D3)', () => {
    // Production 21 · case 31
    const names = (routes: typeof productionRoutes): string[] =>
      routes.flatMap((route) => [String(route.name ?? ''), ...names(route.children ?? [])])
    const all = [...names(productionRoutes), ...names(productionDeviceRoutes)]

    expect(all.some((name) => name.includes('separacao'))).toBe(false)
  })

  it('marks who opened and completes with the fourth digit', async () => {
    // Production 19 · case 4
    const complete = vi.spyOn(deviceProductionService, 'completeOrder').mockResolvedValue(CLOSED)
    await toCompletionPin()

    expect(dialog().textContent).toContain('Quem está concluindo?')
    expect(operatorButton('Rafael Souza')!.getAttribute('aria-pressed')).toBe('true')
    await typePin('123')
    expect(complete).not.toHaveBeenCalled()
    await typePin('4')

    expect(complete).toHaveBeenCalledWith(PENDING.id, expect.objectContaining({ actual_quantity: '9.500' }), {
      operator_id: RAFAEL,
      pin: '1234',
    })
    expect(productionService.completeOrder).not.toHaveBeenCalled()
  })

  it('clears the PIN and shows the attempts left on INVALID_PIN', async () => {
    // Production 19 · case 5
    vi.spyOn(deviceProductionService, 'completeOrder').mockRejectedValue(
      new ApiError(403, 'INVALID_PIN', 'PIN incorreto.', { remaining_attempts: '3' }),
    )
    await toCompletionPin()
    await typePin('1234')

    expect(dialog().querySelector('[data-part="pin-line"]')!.textContent?.trim()).toBe('PIN incorreto. Restam 3 tentativas.')
    expect(pinField().value).toBe('')
    expect(dialog().textContent).toContain('Quem está concluindo?')
  })

  it('turns the pad off for a blocked cook until another one is chosen', async () => {
    // Production 19 · case 6
    const until = new Date(Date.now() + 5 * 60_000).toISOString()
    vi.spyOn(deviceProductionService, 'completeOrder').mockRejectedValue(
      new ApiError(423, 'OPERATOR_BLOCKED', 'PIN bloqueado.', { locked_until: until }),
    )
    await toCompletionPin()
    await typePin('1234')

    expect(dialog().querySelector('[data-part="operator-blocked"]')!.textContent).toContain('Rafael Souza está bloqueado')
    expect(button('1', dialog())!.disabled).toBe(true)
    await click(operatorButton('Marcos Silva'))
    expect(button('1', dialog())!.disabled).toBe(false)
  })

  it('hides the names and the pad on DEVICE_BLOCKED', async () => {
    // Production 19 · case 7
    const until = new Date(Date.now() + 9 * 60_000).toISOString()
    vi.spyOn(deviceProductionService, 'completeOrder').mockRejectedValue(
      new ApiError(423, 'DEVICE_BLOCKED', 'Bloqueado.', { locked_until: until }),
    )
    await toCompletionPin()
    await typePin('1234')

    expect(dialog().textContent).toContain('Confirmações bloqueadas neste aparelho')
    expect(dialog().querySelector('[data-part="device-blocked"]')!.textContent).toContain('As confirmações ficam indisponíveis por')
    expect(operatorButton('Marcos Silva')).toBeUndefined()
    expect(button('1', dialog())).toBeUndefined()
  })

  it('tells how to set a PIN when no cook has one', async () => {
    // Production 19 · case 8
    vi.mocked(operatorsService.listOperators).mockResolvedValue([])
    await toCompletionPin()

    expect(dialog().querySelector('[data-part="no-operators"]')!.textContent).toContain(
      'Cada cozinheiro define o PIN em Minha conta › Meu PIN',
    )
    expect(dialog().textContent).toContain('Ninguém pode confirmar a conclusão neste aparelho agora.')
  })

  it('closes the dialog and reloads on an order already closed', async () => {
    // Production 19 · case 9
    vi.spyOn(deviceProductionService, 'completeOrder').mockRejectedValue(
      new ApiError(409, 'ORDER_NOT_PENDING', 'Esta ordem já foi encerrada.'),
    )
    await toCompletionPin()
    const reads = vi.mocked(deviceProductionService.getOrder).mock.calls.length
    await typePin('1234')

    expect(document.querySelector('[role="dialog"]')).toBeNull()
    expect(wrapper!.text()).toContain('Esta ordem já foi encerrada.')
    expect(vi.mocked(deviceProductionService.getOrder).mock.calls.length).toBeGreaterThan(reads)
  })

  it('puts a padlock only on the protected actions of the menu', async () => {
    // Production 19 · case 10
    await mountAt('/dispositivo/producao', OrderActionsMenu, { order: PENDING })
    await click(wrapper!.find('button').element as HTMLButtonElement)

    const items = [...document.querySelectorAll('[role="menuitem"]')]
    const locked = items.filter((item) => item.querySelector('[data-part="pin-lock"]')).map((item) => item.textContent?.replace('(pede PIN)', '').trim())
    expect(locked).toEqual(['Concluir produção', 'Cancelar produção'])
    expect(items.find((item) => item.textContent?.includes('Ver detalhes'))!.querySelector('[data-part="pin-lock"]')).toBeNull()
  })

  it('shows no identification nor padlock in the app', async () => {
    // Production 19 · case 11
    useAuthStore().setSession({
      access_token: 't',
      token_type: 'bearer',
      user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
      company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'cook', is_owner: false },
    })
    vi.mocked(productionService.listOrders).mockResolvedValue(page([PENDING]))
    vi.spyOn(productionService, 'getSummary').mockResolvedValue({ pending_count: 1, completed_count: 0, cancelled_count: 0 })
    vi.spyOn(productionService, 'listCategoryOptions').mockResolvedValue([])
    vi.spyOn(productionService, 'getLotsSummary').mockResolvedValue({ valid_count: 0, expiring_count: 0, expired_with_balance_count: 0 })
    await mountAt('/producao', ProductionView)
    await click(wrapper!.find(`button[aria-label="Ações para ${PENDING.code}"]`).element as HTMLButtonElement)

    expect(wrapper!.findComponent({ name: 'OperatorStep' }).exists()).toBe(false)
    expect(document.querySelector('[data-part="pin-lock"]')).toBeNull()
    expect(operatorsService.listOperators).not.toHaveBeenCalled()
  })
})
