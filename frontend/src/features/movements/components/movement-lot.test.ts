import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { ApiError } from '@/shared/api/errors'
import { BaseQrScanner, BaseSegmentedControl, BaseTooltipProvider } from '@/shared/components'

import { toMovementFeedback } from '../composables/useCreateMovement'
import { movement, movementItem } from '../fixtures'
import { movementsService } from '../service'
import type { MovementLot, MovementPreset } from '../types'
import MovementsView from '../views/MovementsView.vue'
import MovementDetailsDrawer from './MovementDetailsDrawer.vue'
import MovementDrawer from './MovementDrawer.vue'
import MovementTypeBadge from './MovementTypeBadge.vue'

// Transactions 14: the Saída with lot

const SEMI_ID = '5a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d'
const SEMI = movementItem({
  id: SEMI_ID,
  name: 'Molho de Tomate Base',
  sku: null,
  unit: 'l',
  base_unit: 'ml',
  stock: '17.000',
  kind: 'semi_prepared',
  packages: [],
  free_quantity: '8.500',
  separated_quantity: '6.000',
  expired_quantity: '2.500',
})

function lot(code: string, fields: Partial<MovementLot> = {}): MovementLot {
  return {
    id: `7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e${code.slice(-2)}`,
    code,
    item: { id: SEMI_ID, name: 'Molho de Tomate Base' },
    expires_at: '2026-11-06T17:32:00Z',
    status: 'valid',
    balance: '7.500',
    separated_quantity: '4.000',
    conservation_mode: { name: 'Refrigerado', temperature_range: 'até 4 °C' },
    ...fields,
  }
}
const EARLY = lot('OP-2026-079', { status: 'expiring', expires_at: '2026-11-04T23:00:00Z', balance: '5.000', separated_quantity: '2.000' })
const CHOSEN = lot('OP-2026-084')
const EXPIRED = lot('OP-2026-071', { status: 'expired', expires_at: '2026-10-31T13:00:00Z', balance: '2.500', separated_quantity: '0.000' })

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
  vi.spyOn(movementsService, 'getItem').mockResolvedValue(SEMI)
  vi.spyOn(movementsService, 'listItemLots').mockResolvedValue([EARLY, CHOSEN, EXPIRED])
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function openDrawer(preset: MovementPreset = { kind: 'exit', itemId: SEMI_ID, lotId: null }) {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(MovementDrawer, { open: true, preset })) },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  await flushPromises()
  return document.querySelector<HTMLElement>('[role="dialog"]')!
}

const panel = () => document.querySelector<HTMLElement>('[role="dialog"]')!
async function chooseKind(title: string) {
  ;[...panel().querySelectorAll<HTMLElement>('[role="radio"]')].find((card) => card.textContent?.includes(title))!.click()
  await flushPromises()
}
async function typeLot(number: string) {
  const input = panel().querySelector<HTMLInputElement>('[data-part="lot-field"] input[inputmode="numeric"]')!
  input.value = number
  input.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
  input.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }))
  await flushPromises()
}
async function fill(quantity: string) {
  const amount = panel().querySelector<HTMLInputElement>('input[name="quantity"]')!
  amount.dispatchEvent(new Event('focus'))
  amount.value = quantity
  amount.dispatchEvent(new Event('input', { bubbles: true }))
  const reason = panel().querySelector<HTMLInputElement>('input[name="reason"]')!
  reason.value = 'Uso no buffet'
  reason.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}
const confirm = async () => {
  ;[...panel().querySelectorAll<HTMLButtonElement>('button')].find((button) => button.textContent?.trim().startsWith('Confirmar'))!.click()
  await flushPromises()
}

describe('MovementDrawer with lot', () => {
  it('has no lot field for a raw item', async () => {
    // case 1
    vi.mocked(movementsService.getItem).mockResolvedValue(movementItem())
    await openDrawer({ kind: 'exit', itemId: movementItem().id, lotId: null })
    expect(panel().querySelector('[data-part="lot-field"]')).toBeNull()
  })

  it('shows the lot field, the free line and the note on a Saída of a semi-prepared item', async () => {
    // case 2
    await openDrawer()
    expect(panel().querySelector('[data-part="lot-field"]')).not.toBeNull()
    expect(panel().querySelector('[data-part="free-line"]')!.textContent).toContain(
      'Livre para saída: 8,5 L · guardado válido (17 L sem o separado de 6 L e o vencido de 2,5 L)',
    )
    expect(panel().querySelector('[data-part="semi-prepared-note"]')!.textContent).toContain('Separado e vencido não saem por aqui')
  })

  it('looks up a typed code and shows the card of the lot', async () => {
    // case 3
    const byCode = vi.spyOn(movementsService, 'getLotByCode').mockResolvedValue(CHOSEN)
    await openDrawer()
    await typeLot('084')
    expect(byCode).toHaveBeenCalledWith(`OP-${new Date().getFullYear()}-084`)
    expect(panel().querySelector('[data-part="lot-card"]')!.textContent).toContain('OP-2026-084')
    expect(panel().querySelector('[data-part="lot-card"]')!.textContent).toContain('3,5 L guardados')
  })

  it('fills the lot with a QR read and refuses a lot of another item', async () => {
    // cases 4 and 5
    const getLot = vi.spyOn(movementsService, 'getLot').mockResolvedValueOnce(CHOSEN)
    await openDrawer()
    ;[...panel().querySelectorAll<HTMLButtonElement>('[data-part="lot-field"] button')].find((node) => node.textContent?.trim() === 'QR')!.click()
    await flushPromises()
    wrapper!.findComponent(BaseQrScanner).vm.$emit('decode', `https://app.ristoapp.com.br/l/${CHOSEN.id}?p=2&q=2L`)
    await flushPromises()
    expect(getLot).toHaveBeenCalledWith(CHOSEN.id)
    expect(panel().querySelector('[data-part="lot-card"]')!.textContent).toContain('OP-2026-084')

    ;[...panel().querySelectorAll<HTMLButtonElement>('button')].find((node) => node.getAttribute('aria-label') === 'Limpar o lote')!.click()
    await flushPromises()
    getLot.mockResolvedValueOnce({ ...CHOSEN, item: { id: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c99', name: 'Outro' } })
    ;[...panel().querySelectorAll<HTMLButtonElement>('[data-part="lot-field"] button')].find((node) => node.textContent?.trim() === 'QR')!.click()
    await flushPromises()
    wrapper!.findComponent(BaseQrScanner).vm.$emit('decode', `https://app.ristoapp.com.br/l/${CHOSEN.id}?p=2`)
    await flushPromises()
    expect(panel().textContent).toContain('Este lote é de outro insumo.')
  })

  it('warns of an earlier lot and still sends the chosen one', async () => {
    // case 6
    const create = vi.spyOn(movementsService, 'createMovement').mockResolvedValue(movement({ movement_type: 'production_use' }))
    await openDrawer({ kind: 'exit', itemId: SEMI_ID, lotId: CHOSEN.id })
    expect(panel().querySelector('[data-part="earlier-warning"]')!.textContent).toContain('OP-2026-079 vence antes')
    await fill('1')
    await confirm()
    expect(create).toHaveBeenCalledWith(expect.objectContaining({ movement_type: 'production_use', lot_id: CHOSEN.id }))
  })

  it('refuses an expired lot on a Saída and accepts it on an Ajuste "Acrescentar"', async () => {
    // case 7
    await openDrawer({ kind: 'exit', itemId: SEMI_ID, lotId: EXPIRED.id })
    expect(panel().querySelector('[data-part="lot-error"]')!.textContent).toContain('Este lote venceu')
    await chooseKind('Ajuste')
    await flushPromises()
    expect(panel().querySelector('[data-part="lot-field"]')).not.toBeNull()
  })

  it('has no lot field on an Ajuste "Retirar" nor on a Perda', async () => {
    // case 8
    await openDrawer()
    await chooseKind('Ajuste')
    wrapper!.findAllComponents(BaseSegmentedControl).find((control) => control.props('legend') === 'Direção do ajuste')!.vm.$emit('update:modelValue', 'decrease')
    await flushPromises()
    expect(panel().querySelector('[data-part="lot-field"]')).toBeNull()
    await chooseKind('Perda')
    expect(panel().querySelector('[data-part="lot-field"]')).toBeNull()
  })

  it('puts SEPARATED_STOCK_LOCKED and EXPIRED_STOCK_ONLY on the quantity', () => {
    // case 9
    const locked = toMovementFeedback(new ApiError(409, 'SEPARATED_STOCK_LOCKED', '6 L separados. Devolva ou registre a perda na tela de Separação.'))
    expect(locked.fields.quantity).toContain('6 L separados')
    const expired = toMovementFeedback(new ApiError(409, 'EXPIRED_STOCK_ONLY', 'Só 2 L válido. 2,5 L estão vencidos: descarte antes de usar.'))
    expect(expired.fields.quantity).toContain('descarte antes de usar')
    expect(toMovementFeedback(new ApiError(422, 'LOT_ITEM_MISMATCH', 'Este lote é de outro insumo.')).fields.lotId).toBe('Este lote é de outro insumo.')
  })

  it('sends without lot_id after clearing the lot', async () => {
    // case 10
    const create = vi.spyOn(movementsService, 'createMovement').mockResolvedValue(movement({ movement_type: 'production_use' }))
    await openDrawer({ kind: 'exit', itemId: SEMI_ID, lotId: CHOSEN.id })
    ;[...panel().querySelectorAll<HTMLButtonElement>('button')].find((node) => node.getAttribute('aria-label') === 'Limpar o lote')!.click()
    await flushPromises()
    await fill('1')
    await confirm()
    expect(create.mock.calls[0]![0]).not.toHaveProperty('lot_id')
  })
})

describe('the history with lots', () => {
  it('labels the Saída of an order "Consumo em OP" and the manual one "Saída"', () => {
    // case 11
    expect(mount(MovementTypeBadge, { props: { type: 'production_use', origin: 'production' } }).text()).toBe('Consumo em OP')
    expect(mount(MovementTypeBadge, { props: { type: 'production_use', origin: null } }).text()).toBe('Saída')
  })

  it('lists the lots of the line in the details, "Sem lote" first', async () => {
    // case 12
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/', component: { render: () => null } },
        { path: '/producao/lotes/:lotId', name: 'producao-lote', component: { render: () => null } },
        { path: '/producao/:orderId', name: 'producao-ordem', component: { render: () => null } },
      ],
    })
    wrapper = mount(
      {
        render: () =>
          h(BaseTooltipProvider, () =>
            h(MovementDetailsDrawer, {
              open: true,
              movement: movement({
                movement_type: 'production_use',
                quantity: '-3.000',
                lots: [
                  { lot: null, quantity: '-1.000' },
                  { lot: { id: CHOSEN.id, code: 'OP-2026-084', expires_at: CHOSEN.expires_at }, quantity: '-2.000' },
                ],
              }),
            }),
          ),
      },
      { attachTo: document.body, global: { plugins: [router] } },
    )
    await flushPromises()
    const lots = document.querySelector('[data-part="lots"]')!
    expect(lots.textContent).toContain('Sem lote')
    expect(lots.querySelector('a')!.getAttribute('href')).toBe(`/producao/lotes/${CHOSEN.id}`)
  })
})

describe('MovementsView from the lot page', () => {
  it('opens the panel filled and clears the query on closing', async () => {
    // case 13
    vi.spyOn(movementsService, 'listMovements').mockResolvedValue({ data: [], meta: { page: 1, page_size: 20, total_items: 0, total_pages: 0 } })
    vi.spyOn(movementsService, 'getSummary').mockResolvedValue({ purchases_value: '0.00', production_use_value: '0.00', waste_value: '0.00', reversals_count: 0 })
    vi.spyOn(movementsService, 'listCategoryOptions').mockResolvedValue([])
    const router: Router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/movimentacoes', name: 'movimentacoes', component: { render: () => null } },
        { path: '/producao/lotes/:lotId', name: 'producao-lote', component: { render: () => null } },
        { path: '/producao/:orderId', name: 'producao-ordem', component: { render: () => null } },
      ],
    })
    await router.push(`/movimentacoes?novo=saida&insumo=${SEMI_ID}&lote=${CHOSEN.id}`)
    wrapper = mount(
      { render: () => h(BaseTooltipProvider, () => h(MovementsView)) },
      { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )
    await flushPromises()

    expect(panel().querySelector('[data-part="lot-card"]')!.textContent).toContain('OP-2026-084')
    expect(panel().querySelector<HTMLInputElement>('input[role="combobox"]')!.value).toBe('Molho de Tomate Base')
    ;[...panel().querySelectorAll<HTMLButtonElement>('button')].find((node) => node.textContent?.trim() === 'Cancelar')!.click()
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({})
  })
})
