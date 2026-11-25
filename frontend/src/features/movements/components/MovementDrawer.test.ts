import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { ApiError } from '@/shared/api/errors'
import { BaseDecimalInput, BaseTooltipProvider } from '@/shared/components'

import { BOX, ITEM_ID, movement, movementItem } from '../fixtures'
import { movementsService } from '../service'
import { toMovementFeedback } from '../composables/useCreateMovement'
import type { MovementPreset } from '../types'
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
})

async function openDrawer(onCreated: (value: unknown) => void = () => {}) {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(MovementDrawer, { open: true, onCreated })) },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  await flushPromises()
  return document.querySelector<HTMLElement>('[role="dialog"]')!
}

const confirmButton = () =>
  [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((button) =>
    button.textContent?.trim().startsWith('Confirmar'),
  )!

describe('MovementDrawer', () => {
  it('keeps quantity, cost, reason and the confirm button off until an item is chosen', async () => {
    // Transactions 06 · case 15
    const panel = await openDrawer()

    expect(panel.querySelector<HTMLInputElement>('input[name="quantity"]')!.disabled).toBe(true)
    expect(panel.querySelector<HTMLInputElement>('input[name="cost"]')!.disabled).toBe(true)
    expect(panel.querySelector<HTMLInputElement>('input[name="reason"]')!.disabled).toBe(true)
    expect(confirmButton().textContent?.trim()).toBe('Confirmar entrada')
    expect(confirmButton().disabled).toBe(true)
    expect(panel.textContent).toContain('Rafael Souza')
    expect(panel.textContent).toContain('Estoquista')
  })

  it('switches to an outgoing movement: no price field, reason required, new button', async () => {
    // Transactions 06 · case 16
    const panel = await openDrawer()

    const outgoing = [...panel.querySelectorAll<HTMLElement>('[role="radio"]')].find((card) => card.textContent?.includes('Saída'))!
    outgoing.click()
    await flushPromises()

    expect(panel.querySelector('input[name="cost"]')).toBeNull()
    expect(panel.textContent).toContain('Baixa pelo custo médio')
    expect(panel.textContent).not.toContain('Origem / motivo (opcional)')
    expect(confirmButton().textContent?.trim()).toBe('Confirmar saída')
  })

  it('chooses the item, fills the form and sends the purchase', async () => {
    vi.spyOn(movementsService, 'searchItems').mockResolvedValue([
      { id: ITEM_ID, name: 'Filé mignon', sku: 'PROD-0012', category: { name: 'Carnes' }, unit: 'kg', stock: '45.500' },
    ])
    vi.spyOn(movementsService, 'getItem').mockResolvedValue(movementItem())
    const create = vi.spyOn(movementsService, 'createMovement').mockResolvedValue(movement())
    const created = vi.fn()
    const panel = await openDrawer(created)

    const search = panel.querySelector<HTMLInputElement>('input[role="combobox"]')!
    search.value = 'fil'
    search.dispatchEvent(new Event('input'))
    await vi.waitFor(() => expect(document.querySelector('[role="option"]')).not.toBeNull(), { timeout: 2000 })
    ;(document.querySelector('[role="option"]') as HTMLElement).click()
    await vi.waitFor(() => expect(panel.textContent).toContain('Saldo em estoque'))

    const [quantity, cost] = wrapper!.findAllComponents(BaseDecimalInput)
    quantity!.vm.$emit('update:modelValue', '15')
    cost!.vm.$emit('update:modelValue', '100.00')
    await flushPromises()
    expect(panel.textContent).toContain('Entrada calculada: +15 kg')

    confirmButton().click()
    await flushPromises()

    expect(create).toHaveBeenCalledWith({
      movement_type: 'purchase',
      item_id: ITEM_ID,
      // BaseDecimalInput hands its places over: 3 in the quantity, 4 in the unit price
      quantity: '15.000',
      unit: 'kg',
      cost: { unit_price: '100.0000' },
    })
    expect(created).toHaveBeenCalledWith(movement())
  })

  it('shows the field errors after a submit without the reason', async () => {
    vi.spyOn(movementsService, 'searchItems').mockResolvedValue([
      { id: ITEM_ID, name: 'Filé mignon', sku: 'PROD-0012', category: { name: 'Carnes' }, unit: 'kg', stock: '45.500' },
    ])
    vi.spyOn(movementsService, 'getItem').mockResolvedValue(movementItem())
    const create = vi.spyOn(movementsService, 'createMovement')
    const panel = await openDrawer()
    ;[...panel.querySelectorAll<HTMLElement>('[role="radio"]')].find((card) => card.textContent?.includes('Perda'))!.click()
    const search = panel.querySelector<HTMLInputElement>('input[role="combobox"]')!
    search.value = 'fil'
    search.dispatchEvent(new Event('input'))
    await vi.waitFor(() => expect(document.querySelector('[role="option"]')).not.toBeNull(), { timeout: 2000 })
    ;(document.querySelector('[role="option"]') as HTMLElement).click()
    await vi.waitFor(() => expect(panel.textContent).toContain('Saldo em estoque'))
    wrapper!.findAllComponents(BaseDecimalInput)[0]!.vm.$emit('update:modelValue', '2')
    await flushPromises()

    confirmButton().click()
    await flushPromises()

    expect(create).not.toHaveBeenCalled()
    expect(panel.textContent).toContain('Informe o motivo (mínimo de 3 caracteres).')
  })

  async function chooseFilet(panel: HTMLElement) {
    vi.spyOn(movementsService, 'searchItems').mockResolvedValue([
      { id: ITEM_ID, name: 'Filé mignon', sku: 'PROD-0012', category: { name: 'Carnes' }, unit: 'kg', stock: '45.500' },
    ])
    vi.spyOn(movementsService, 'getItem').mockResolvedValue(movementItem())
    const search = panel.querySelector<HTMLInputElement>('input[role="combobox"]')!
    search.value = 'fil'
    search.dispatchEvent(new Event('input'))
    await vi.waitFor(() => expect(document.querySelector('[role="option"]')).not.toBeNull(), { timeout: 2000 })
    ;(document.querySelector('[role="option"]') as HTMLElement).click()
    await vi.waitFor(() => expect(panel.textContent).toContain('Saldo em estoque'))
  }
  const unitSelect = () => wrapper!.findComponent({ name: 'MovementQuantityField' }).findComponent({ name: 'BaseSelect' })

  it('goes back to the stock unit when an entry by package becomes an outgoing movement', async () => {
    // Transactions 09 · case 11
    const panel = await openDrawer()
    await chooseFilet(panel)
    unitSelect().vm.$emit('update:modelValue', `package:${BOX.id}`)
    await flushPromises()
    expect(panel.textContent).toContain('Quantidade de embalagens')

    ;[...panel.querySelectorAll<HTMLElement>('[role="radio"]')].find((card) => card.textContent?.includes('Saída'))!.click()
    await flushPromises()

    expect(unitSelect().props('modelValue')).toBe('kg')
    expect(panel.querySelector<HTMLInputElement>('input[name="quantity"]')!.value).toBe('')
    expect(panel.textContent).not.toContain('Tipo de embalagem / unidade')
  })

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

    expect(create).toHaveBeenCalledWith({
      movement_type: 'purchase',
      item_id: ITEM_ID,
      quantity: '2',
      package_id: BOX.id,
      cost: { unit_price: '1080.0000' },
    })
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
    wrapper = mount(
      { render: () => h(BaseTooltipProvider, () => h(MovementDrawer, { open: true })) },
      { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )
    await flushPromises()
    const panel = document.querySelector<HTMLElement>('[role="dialog"]')!

    const text = panel.textContent ?? ''
    expect(text.indexOf('Responsável')).toBeLessThan(text.indexOf('Observações adicionais'))
    const headings = [...panel.querySelectorAll('h3')].map((node) => node.textContent?.trim())
    expect(headings).not.toContain('Quantidade')
    expect(headings).not.toContain('Custo')
    expect(panel.querySelector('[data-part="notice"]')!.className).toContain('bg-amber-soft')
  })
})

describe('MovementDrawer with a semi-prepared item (Inventory 13)', () => {
  it('moves an entry to "Saída" when a semi-prepared item is chosen', async () => {
    // Inventory 13 · case 20
    vi.spyOn(movementsService, 'searchItems').mockResolvedValue([
      { id: ITEM_ID, name: 'Molho Pomodoro', sku: null, category: { name: 'Semi-preparados' }, unit: 'kg', stock: '3.000' },
    ])
    vi.spyOn(movementsService, 'getItem').mockResolvedValue(
      movementItem({ name: 'Molho Pomodoro', kind: 'semi_prepared', packages: [] }),
    )
    const panel = await openDrawer()
    expect(confirmButton().textContent?.trim()).toBe('Confirmar entrada')

    const search = panel.querySelector<HTMLInputElement>('input[role="combobox"]')!
    search.value = 'mol'
    search.dispatchEvent(new Event('input'))
    await vi.waitFor(() => expect(document.querySelector('[role="option"]')).not.toBeNull(), { timeout: 2000 })
    ;(document.querySelector('[role="option"]') as HTMLElement).click()
    await vi.waitFor(() => expect(panel.textContent).toContain('Saldo em estoque'))

    expect(confirmButton().textContent?.trim()).toBe('Confirmar saída')
    const entry = [...panel.querySelectorAll<HTMLElement>('[role="radio"]')].find((card) => card.textContent?.includes('Entrada'))!
    expect(entry.getAttribute('aria-disabled')).toBe('true')
  })

  it('shows the API message when an entry of a semi-prepared item is refused', () => {
    // Inventory 13 §6.4
    const message = 'Insumos semi-preparados não recebem entrada por compra.'
    expect(toMovementFeedback(new ApiError(409, 'SEMI_PREPARED_PURCHASE_NOT_ALLOWED', message)).alert).toBe(message)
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
