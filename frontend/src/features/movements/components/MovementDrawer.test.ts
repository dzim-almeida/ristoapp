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
  [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find(
    (button) => button.textContent?.trim() === 'Registrar entrada',
  )!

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

const fieldValue = (panel: HTMLElement, name: string) => panel.querySelector<HTMLInputElement>(`input[name="${name}"]`)!.value

describe('MovementDrawer', () => {
  it('is the Entrada only: no type, no lot, and the receipt starts at now', async () => {
    // Transactions 20 · case 01
    const now = localDateTime(new Date())
    const panel = await openDrawer()

    expect(panel.textContent).toContain('Nova Entrada')
    expect(panel.textContent).toContain('Compra ou recebimento de insumo bruto.')
    // The only radios are the cost mode (price per unit or total)
    expect([...panel.querySelectorAll('[role="radio"]')].map((node) => node.textContent?.trim())).not.toContain('Saída')
    expect(panel.textContent).not.toContain('Tipo de movimentação')
    expect(panel.textContent).not.toContain('Lote')
    expect(fieldValue(panel, 'received-date')).toBe(now.date)
    expect(fieldValue(panel, 'received-time')).toBe(now.time)
    expect(panel.textContent).toContain('Saída, Perda e Ajuste')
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

  it('drops the item when the API refuses an Entrada of a semi-prepared item', () => {
    const feedback = toMovementFeedback(new ApiError(422, 'SEMI_PREPARED_PURCHASE_NOT_ALLOWED', 'x'))
    expect(feedback.alert).toBe('Semi-preparado entra pela produção. Escolha um insumo bruto ou de revenda.')
    expect(feedback.dropItem).toBe(true)
  })
})
