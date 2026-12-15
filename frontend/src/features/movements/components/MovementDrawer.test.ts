import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { ApiError } from '@/shared/api/errors'
import { BaseDecimalInput, BaseTooltipProvider } from '@/shared/components'

import { BOX, ITEM_ID, movement, movementItem } from '../fixtures'
import { movementsService } from '../service'
import { toMovementFeedback } from '../composables/useCreateMovement'
import { localDateTime, RECEIVED_AT_IN_FUTURE } from '../schemas/movement-form.schema'
import MovementDrawer from './MovementDrawer.vue'

let wrapper: VueWrapper | undefined

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

beforeEach(() => {
  setActivePinia(createPinia())
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'stockist' },
  })
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function openDrawer(onCreated: (value: unknown) => void = () => {}) {
  // A router for the link to the lots (Transactions 21 §11): the page is the drawer's, the link is by name
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: { render: () => null } },
      { path: '/producao/lotes', name: 'producao-lotes', component: { render: () => null } },
    ],
  })
  await router.push('/')
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(MovementDrawer, { open: true, onCreated })) },
    { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  await flushPromises()
  return document.querySelector<HTMLElement>('[role="dialog"]')!
}

const confirmButton = (label = 'Registrar entrada') =>
  [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((button) => button.textContent?.trim() === label)!

async function chooseFilet(panel: HTMLElement, item = movementItem()) {
  vi.spyOn(movementsService, 'searchItems').mockResolvedValue([
    { id: ITEM_ID, name: item.name, sku: 'PROD-0012', category: { name: 'Carnes' }, unit: 'kg', stock: '45.500' },
  ])
  vi.spyOn(movementsService, 'getItem').mockResolvedValue(item)
  const search = panel.querySelector<HTMLInputElement>('input[role="combobox"]')!
  search.value = 'fil'
  search.dispatchEvent(new Event('input'))
  await vi.waitFor(() => expect(document.querySelector('[role="option"]')).not.toBeNull(), { timeout: 2000 })
  ;(document.querySelector('[role="option"]') as HTMLElement).click()
  await vi.waitFor(() => expect(panel.textContent).toContain('Saldo em estoque'))
}

async function chooseDirection(panel: HTMLElement, label: string) {
  const radio = [...panel.querySelectorAll<HTMLElement>('[role="radio"]')].find((node) => node.textContent?.trim() === label)!
  radio.click()
  await flushPromises()
}

// The kinds are cards with a title and a description: the card starts with its title
async function chooseKind(panel: HTMLElement, label: string) {
  const radio = [...panel.querySelectorAll<HTMLElement>('[role="radio"]')].find((node) => node.textContent?.trim().startsWith(label))!
  radio.click()
  await flushPromises()
}

const fieldValue = (panel: HTMLElement, name: string) => panel.querySelector<HTMLInputElement>(`input[name="${name}"]`)!.value

describe('MovementDrawer', () => {
  it('offers the four kinds; only the Entrada asks the receipt date (case 01)', async () => {
    // Transactions 21 · case 01
    const now = localDateTime(new Date())
    const panel = await openDrawer()

    expect(panel.textContent).toContain('Nova movimentação')
    // Figma "Nova Movimentação (Slide Lateral Light)": four cards in a 2×2 grid, each with its description
    const kinds = [...panel.querySelectorAll<HTMLElement>('[role="radio"]')].filter((node) => /^(Entrada|Saída|Perda|Ajuste)/.test(node.textContent?.trim() ?? ''))
    expect(kinds).toHaveLength(4)
    expect(panel.textContent).toContain('Recebimento / Compra')
    expect(panel.textContent).toContain('Consumo / Requisição')
    expect(panel.textContent).toContain('Validade / Descarte')
    expect(panel.textContent).toContain('Balanço de Auditoria')
    expect(kinds[0]!.getAttribute('aria-checked')).toBe('true')
    // The waste card is "Perdas/Desperdício" (user decision, 2026-12-07); its description stays
    expect(kinds[2]!.textContent).toContain('Perdas/Desperdício')
    expect(kinds[2]!.textContent).toContain('Validade / Descarte')
    expect(fieldValue(panel, 'received-date')).toBe(now.date)
    expect(fieldValue(panel, 'received-time')).toBe(now.time)

    await chooseKind(panel, 'Saída')
    expect(panel.querySelector('input[name="received-date"]')).toBeNull()
    expect(panel.querySelector('input[name="received-time"]')).toBeNull()
    expect(panel.textContent).toContain('Lançado com a data de hoje.')
    expect(panel.textContent).not.toContain('Recebida em')
  })

  it('keeps quantity, cost, reason and the confirm button off until an item is chosen', async () => {
    // Transactions 06 · case 15
    const panel = await openDrawer()

    expect(panel.querySelector<HTMLInputElement>('input[name="quantity"]')!.disabled).toBe(true)
    expect(panel.querySelector<HTMLInputElement>('input[name="cost"]')!.disabled).toBe(true)
    expect(panel.querySelector<HTMLInputElement>('input[name="reason"]')!.disabled).toBe(true)
    expect(confirmButton().disabled).toBe(true)
    expect(panel.textContent).toContain('Rafael Souza')
    expect(panel.textContent).toContain('Estoquista')
  })

  it('chooses the item, fills the form and sends the purchase with the receipt', async () => {
    const create = vi.spyOn(movementsService, 'createMovement').mockResolvedValue(movement())
    const created = vi.fn()
    const panel = await openDrawer(created)
    await chooseFilet(panel, movementItem({ last_counted_at: '2026-11-29T23:00:00-03:00' }))

    const [quantity, cost] = wrapper!.findAllComponents(BaseDecimalInput)
    quantity!.vm.$emit('update:modelValue', '15')
    cost!.vm.$emit('update:modelValue', '100.00')
    await flushPromises()
    expect(panel.textContent).toContain('Entrada calculada: +15 kg')

    confirmButton().click()
    await flushPromises()

    const body = create.mock.calls[0]![0]
    expect(body).toMatchObject({
      movement_type: 'purchase',
      item_id: ITEM_ID,
      // BaseDecimalInput hands its places over: 3 in the quantity, 4 in the unit price
      quantity: '15.000',
      unit: 'kg',
      cost: { unit_price: '100.0000' },
    })
    // The minute typed in the field, in the browser's offset
    const now = localDateTime(new Date())
    expect('received_at' in body && localDateTime(new Date(body.received_at))).toEqual(now)
    // The item's last count goes with the movement: the page words the notice (case 03)
    expect(created).toHaveBeenCalledWith(movement(), '2026-11-29T23:00:00-03:00')
  })

  it('refuses a receipt in the future in the field, without a call', async () => {
    // Transactions 20 · case 02
    const create = vi.spyOn(movementsService, 'createMovement')
    const panel = await openDrawer()
    await chooseFilet(panel)
    const [quantity, cost] = wrapper!.findAllComponents(BaseDecimalInput)
    quantity!.vm.$emit('update:modelValue', '15')
    cost!.vm.$emit('update:modelValue', '100.00')
    const nextYear = new Date().getFullYear() + 1
    const date = panel.querySelector<HTMLInputElement>('input[name="received-date"]')!
    date.value = `01/01/${nextYear}`
    date.dispatchEvent(new Event('input'))
    await flushPromises()

    confirmButton().click()
    await flushPromises()

    expect(create).not.toHaveBeenCalled()
    expect(panel.textContent).toContain(RECEIVED_AT_IN_FUTURE)
  })

  const unitSelect = () => wrapper!.findComponent({ name: 'MovementQuantityField' }).findComponent({ name: 'BaseSelect' })

  it('sends an entry by package with package_id and no unit', async () => {
    // Transactions 09 · acceptance criterion 1
    const create = vi.spyOn(movementsService, 'createMovement').mockResolvedValue(movement())
    const panel = await openDrawer()
    await chooseFilet(panel)
    unitSelect().vm.$emit('update:modelValue', `package:${BOX.id}`)
    await flushPromises()

    const [quantity, cost] = wrapper!.findAllComponents(BaseDecimalInput)
    quantity!.vm.$emit('update:modelValue', '2')
    cost!.vm.$emit('update:modelValue', '1080.00')
    await flushPromises()
    confirmButton().click()
    await flushPromises()

    expect(create.mock.calls[0]![0]).toMatchObject({
      movement_type: 'purchase',
      item_id: ITEM_ID,
      quantity: '2',
      package_id: BOX.id,
      cost: { unit_price: '1080.0000' },
    })
    expect(create.mock.calls[0]![0]).not.toHaveProperty('unit')
  })

  it('keeps the inactive package message on the select after going back to the stock unit', async () => {
    // Transactions 09 · §10 (PACKAGE_INACTIVE), found in the review
    const inactive = 'Esta embalagem está inativa. Escolha outra ou reative-a no cadastro do insumo.'
    vi.spyOn(movementsService, 'createMovement').mockRejectedValue(
      new ApiError(409, 'PACKAGE_INACTIVE', inactive, { package_id: inactive }),
    )
    const panel = await openDrawer()
    await chooseFilet(panel)
    unitSelect().vm.$emit('update:modelValue', `package:${BOX.id}`)
    await flushPromises()
    const [quantity, cost] = wrapper!.findAllComponents(BaseDecimalInput)
    quantity!.vm.$emit('update:modelValue', '2')
    cost!.vm.$emit('update:modelValue', '1080.00')
    await flushPromises()

    confirmButton().click()
    await flushPromises()

    expect(unitSelect().props('modelValue')).toBe('kg')
    expect(panel.textContent).toContain(inactive)
  })
})

describe('MovementDrawer in the Figma order (Transactions 10)', () => {
  it('puts the responsible before the notes, drops the section titles and shows the amber notice', async () => {
    // Transactions 10 · case 10
    const panel = await openDrawer()

    const text = panel.textContent ?? ''
    expect(text.indexOf('Responsável')).toBeLessThan(text.indexOf('Observações adicionais'))
    const headings = [...panel.querySelectorAll('h3')].map((node) => node.textContent?.trim())
    expect(headings).not.toContain('Quantidade')
    expect(headings).not.toContain('Custo')
    expect(panel.querySelector('[data-part="notice"]')!.className).toContain('bg-amber-soft')
  })
})

describe('MovementDrawer with a semi-prepared item (Inventory 13, Transactions 20)', () => {
  it('blocks the Entrada of a semi-prepared item and says where it comes from', async () => {
    const panel = await openDrawer()
    await chooseFilet(panel, movementItem({ name: 'Molho Pomodoro', kind: 'semi_prepared', packages: [] }))

    expect(panel.querySelector('[data-part="semi-prepared-note"]')).not.toBeNull()
    expect(confirmButton().disabled).toBe(true)
  })

  it('sends a Saída as production_use in the unit, with the reason and no date (case 03)', async () => {
    const create = vi.spyOn(movementsService, 'createMovement').mockResolvedValue(movement())
    const panel = await openDrawer()
    await chooseFilet(panel)
    await chooseKind(panel, 'Saída')

    wrapper!.findAllComponents(BaseDecimalInput)[0]!.vm.$emit('update:modelValue', '3')
    const reason = panel.querySelector<HTMLInputElement>('input[name="reason"]')!
    reason.value = 'Preparo do molho'
    reason.dispatchEvent(new Event('input'))
    await flushPromises()
    confirmButton('Registrar saída').click()
    await flushPromises()

    expect(create.mock.calls[0]![0]).toEqual({ movement_type: 'production_use', item_id: ITEM_ID, quantity: '3.000', unit: 'kg', reason: 'Preparo do molho' })
  })

  it('sends a Perda as waste, with the reason and no date (case 03)', async () => {
    const create = vi.spyOn(movementsService, 'createMovement').mockResolvedValue(movement())
    const panel = await openDrawer()
    await chooseFilet(panel)
    await chooseKind(panel, 'Perda')
    wrapper!.findAllComponents(BaseDecimalInput)[0]!.vm.$emit('update:modelValue', '2')
    const reason = panel.querySelector<HTMLInputElement>('input[name="reason"]')!
    reason.value = 'Caiu no chão'
    reason.dispatchEvent(new Event('input'))
    await flushPromises()
    confirmButton('Registrar perda').click()
    await flushPromises()

    expect(create.mock.calls[0]![0]).toEqual({ movement_type: 'waste', item_id: ITEM_ID, quantity: '2.000', unit: 'kg', reason: 'Caiu no chão' })
  })

  it('sends an Ajuste down at the average cost, with its direction and no price (case 03)', async () => {
    const create = vi.spyOn(movementsService, 'createMovement').mockResolvedValue(movement())
    const panel = await openDrawer()
    await chooseFilet(panel)
    await chooseKind(panel, 'Ajuste')
    await chooseDirection(panel, 'Diminuir')
    expect(panel.querySelector('[data-part="cost-section"]')).toBeNull()
    wrapper!.findAllComponents(BaseDecimalInput)[0]!.vm.$emit('update:modelValue', '1')
    const reason = panel.querySelector<HTMLInputElement>('input[name="reason"]')!
    reason.value = 'Contagem avulsa'
    reason.dispatchEvent(new Event('input'))
    await flushPromises()
    confirmButton('Registrar ajuste').click()
    await flushPromises()

    expect(create.mock.calls[0]![0]).toEqual({
      movement_type: 'stock_adjustment',
      item_id: ITEM_ID,
      quantity: '1.000',
      unit: 'kg',
      direction: 'decrease',
      reason: 'Contagem avulsa',
    })
  })

  it('refuses an Ajuste up without a price in the field, without a call (case 02)', async () => {
    // No average cost yet: the price does not come filled in from the item
    const create = vi.spyOn(movementsService, 'createMovement').mockResolvedValue(movement())
    const panel = await openDrawer()
    await chooseFilet(panel, movementItem({ average_cost: null, last_purchase_cost: null }))
    await chooseKind(panel, 'Ajuste')
    wrapper!.findAllComponents(BaseDecimalInput)[0]!.vm.$emit('update:modelValue', '1')
    const reason = panel.querySelector<HTMLInputElement>('input[name="reason"]')!
    reason.value = 'Achado no fundo'
    reason.dispatchEvent(new Event('input'))
    await flushPromises()
    confirmButton('Registrar ajuste').click()
    await flushPromises()

    expect(create).not.toHaveBeenCalled()
    expect(panel.textContent).toContain('Informe o preço por unidade.')
  })

  it('lets a Saída touch a semi-prepared item, with the note, and shows the lots when a lot is refused (case 04)', async () => {
    const create = vi.spyOn(movementsService, 'createMovement').mockRejectedValue(new ApiError(422, 'SEMI_LOT_MANUAL_NOT_ALLOWED', 'Produzido com lote não pode ser lançado à mão.'))
    const panel = await openDrawer()
    await chooseFilet(panel, movementItem({ name: 'Molho Pomodoro', kind: 'semi_prepared', packages: [] }))
    await chooseKind(panel, 'Saída')

    expect(panel.querySelector('[data-part="semi-prepared-note"]')!.textContent).toContain('Produzido: este lançamento mexe só no "Sem lote".')
    expect(confirmButton('Registrar saída').disabled).toBe(false)
    wrapper!.findAllComponents(BaseDecimalInput)[0]!.vm.$emit('update:modelValue', '1')
    const reason = panel.querySelector<HTMLInputElement>('input[name="reason"]')!
    reason.value = 'Porção do molho'
    reason.dispatchEvent(new Event('input'))
    await flushPromises()
    confirmButton('Registrar saída').click()
    await flushPromises()

    expect(create).toHaveBeenCalled()
    expect(panel.textContent).toContain('Produzido com lote não pode ser lançado à mão.')
    expect(panel.querySelector<HTMLAnchorElement>('[data-part="lots-link"]')!.getAttribute('href')).toBe('/producao/lotes')
  })

  it('drops the item when the API refuses an Entrada of a semi-prepared item', () => {
    const feedback = toMovementFeedback(new ApiError(422, 'SEMI_PREPARED_PURCHASE_NOT_ALLOWED', 'x'))
    expect(feedback.alert).toBe('Produzido entra pela produção. Escolha um insumo comprado ou de revenda.')
    expect(feedback.dropItem).toBe(true)
  })

  it('links the refusal of a semi-prepared lot to the lots page', () => {
    const feedback = toMovementFeedback(new ApiError(422, 'SEMI_LOT_MANUAL_NOT_ALLOWED', 'Produzido com lote não pode ser lançado à mão.'))
    expect(feedback.alert).toBe('Produzido com lote não pode ser lançado à mão.')
    expect(feedback.semiLots).toBe(true)
  })
})

describe('MovementDrawer with the "Ajustar estoque" shortcut (Transactions 19)', () => {
  const ADJUSTMENT = {
    kind: 'adjustment' as const,
    itemId: ITEM_ID,
    direction: 'decrease' as const,
    quantity: '7',
    reason: 'Contagem CT-0031',
  }

  async function openWithPreset(preset: MovementPreset) {
    wrapper = mount(
      { render: () => h(BaseTooltipProvider, () => h(MovementDrawer, { open: true, preset })) },
      { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )
    await flushPromises()
    return document.querySelector<HTMLElement>('[role="dialog"]')!
  }

  const reasonField = (panel: HTMLElement) => panel.querySelector<HTMLInputElement>('input[name="reason"]')!

  const checkedRadios = (panel: HTMLElement) =>
    [...panel.querySelectorAll<HTMLElement>('[role="radio"][aria-checked="true"], [role="radio"][data-state="checked"]')].map(
      (node) => node.textContent?.trim() ?? '',
    )

  it('opens on Ajuste, "Retirar", with the item, the quantity and the reason', async () => {
    // Transactions 19 · case 11
    vi.spyOn(movementsService, 'getItem').mockResolvedValue(movementItem())

    const panel = await openWithPreset(ADJUSTMENT)

    const checked = checkedRadios(panel)
    expect(checked.some((text) => text.startsWith('Ajuste'))).toBe(true)
    expect(checked).toContain('Retirar')
    expect(panel.querySelector<HTMLInputElement>('input[role="combobox"]')!.value).toBe('Filé mignon')
    // BaseDecimalInput hands its 3 places over
    expect(wrapper!.findAllComponents(BaseDecimalInput)[0]!.props('modelValue')).toBe('7.000')
    expect(reasonField(panel).value).toBe('Contagem CT-0031')
  })

  it('takes the display unit of the item when its detail arrives, keeping the quantity', async () => {
    // Transactions 19 · case 12
    let resolveItem!: (value: ReturnType<typeof movementItem>) => void
    vi.spyOn(movementsService, 'getItem').mockReturnValue(new Promise((resolve) => (resolveItem = resolve)))

    const panel = await openWithPreset(ADJUSTMENT)
    // No quantity field before the item's detail: nothing to clear the shortcut's quantity yet

    resolveItem(movementItem({ unit: 'kg' }))
    await flushPromises()

    // BaseDecimalInput hands its 3 places over
    expect(wrapper!.findAllComponents(BaseDecimalInput)[0]!.props('modelValue')).toBe('7.000')
    expect(panel.textContent).toContain('Saldo em estoque')
    // The preview counts the 7 in kg: 45.5 − 7
    expect(panel.textContent).toContain('38,5 kg')
  })

  it('opens on "Acrescentar" with the average cost for an increase', async () => {
    // Transactions 19 · case 13
    vi.spyOn(movementsService, 'getItem').mockResolvedValue(movementItem())

    const panel = await openWithPreset({ ...ADJUSTMENT, direction: 'increase' })

    expect(checkedRadios(panel)).toContain('Acrescentar')
    expect(wrapper!.findAllComponents(BaseDecimalInput)[1]!.props('modelValue')).toBe('89.9000')
  })

  it('sends the adjustment of the shortcut on confirm', async () => {
    // Transactions 19 · case 14
    vi.spyOn(movementsService, 'getItem').mockResolvedValue(movementItem())
    const create = vi
      .spyOn(movementsService, 'createMovement')
      .mockResolvedValue(movement({ movement_type: 'stock_adjustment', quantity: '7.000' }))

    await openWithPreset(ADJUSTMENT)
    expect(create).not.toHaveBeenCalled()
    confirmButton().click()
    await flushPromises()

    expect(create).toHaveBeenCalledWith({
      movement_type: 'stock_adjustment',
      item_id: ITEM_ID,
      quantity: '7.000',
      unit: 'kg',
      direction: 'decrease',
      reason: 'Contagem CT-0031',
    })
  })

  it('keeps the exit shortcut of the lot page', async () => {
    // Transactions 19 · case 15
    vi.spyOn(movementsService, 'getItem').mockResolvedValue(movementItem())

    const panel = await openWithPreset({ kind: 'exit', itemId: ITEM_ID, lotId: null })

    expect(checkedRadios(panel).some((text) => text.startsWith('Saída'))).toBe(true)
    expect(panel.querySelector<HTMLInputElement>('input[role="combobox"]')!.value).toBe('Filé mignon')
    expect(reasonField(panel).value).toBe('')
  })
})
