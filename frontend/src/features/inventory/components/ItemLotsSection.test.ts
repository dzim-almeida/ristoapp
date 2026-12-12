import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { inventoryService } from '../service'
import type { Item, ItemLot } from '../types'
import ItemLotsSection from './ItemLotsSection.vue'

// Inventory 20: the "Lotes" block of a semi-prepared item

const SEMI: Item = {
  id: '5a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d',
  name: 'Molho de Tomate Base',
  sku: null,
  description: null,
  category: { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e', name: 'Molhos', is_active: true },
  group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false },
  unit: 'l',
  base_unit: 'ml',
  min_stock: '2.000',
  max_stock: '30.000',
  stock: '17.000',
  stock_level: 'ideal',
  average_cost: null,
  last_purchase_cost: null,
  stock_value: null,
  is_active: true,
  is_newly_created: false,
  last_counted_at: null,
  kind: 'semi_prepared',
  correction_factor: '1.00',
  is_resale: false,
  packages: [],
  unlotted_quantity: '2.000',
  created_at: '2026-10-08T17:00:37Z',
  updated_at: '2026-10-08T17:00:37Z',
}

function lot(code: string, fields: Partial<ItemLot>): ItemLot {
  return {
    id: `7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e${code.slice(-2)}`,
    code,
    produced_at: '2026-10-30T19:45:00Z',
    expires_at: '2026-11-04T23:00:00Z',
    status: 'valid',
    conservation_mode: { name: 'Refrigerado', temperature_range: 'até 4 °C' },
    balance: '5.000',
    ...fields,
  }
}

const EXPIRING = lot('OP-2026-079', { status: 'expiring' })
const VALID = lot('OP-2026-084', { expires_at: '2026-11-06T17:32:00Z', balance: '7.500' })
const EXPIRED = lot('OP-2026-071', { status: 'expired', expires_at: '2026-10-31T13:00:00Z', balance: '2.500' })
const DEPLETED = lot('OP-2026-070', { status: 'depleted', balance: '0.000' })

let wrapper: VueWrapper | undefined
let router: Router

async function mountSection(item: Item = SEMI) {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: { render: () => null } },
      { path: '/producao/lotes', name: 'producao-lotes', component: { render: () => null } },
      { path: '/producao/lotes/:lotId', name: 'producao-lote', component: { render: () => null } },
    ],
  })
  await router.push('/')
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(ItemLotsSection, { item })) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

const rows = () => wrapper!.findAll('[data-part="lot-row"]')
const button = (text: string) => wrapper!.findAll('button').find((node) => node.text().startsWith(text))
const dialogEl = () => document.querySelector<HTMLElement>('[role="dialog"]')!
const justificationField = () => dialogEl().querySelector('textarea')!
const confirmButton = () => [...dialogEl().querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Descartar lote')!

async function typeJustification(text: string): Promise<void> {
  const field = justificationField()
  field.value = text
  field.dispatchEvent(new Event('input'))
  await flushPromises()
}

beforeEach(() => {
  vi.spyOn(inventoryService, 'listItemLots').mockResolvedValue([EXPIRING, VALID, EXPIRED, DEPLETED])
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('ItemLotsSection', () => {
  it('shows "Sem lote" first with "Regularizar", and hides it when zero', async () => {
    // case 2
    await mountSection()
    const unlotted = wrapper!.get('[data-part="unlotted-row"]')
    expect(unlotted.text()).toContain('Sem lote')
    expect(unlotted.text()).toContain('2 L')
    expect(unlotted.text()).toContain('Regularizar')
    wrapper!.unmount()

    await mountSection({ ...SEMI, unlotted_quantity: '0.000' })
    expect(wrapper!.find('[data-part="unlotted-row"]').exists()).toBe(false)
  })

  it('lists the lots by expiry with the balance and status, without "Separado"', async () => {
    // case 3, changed by Inventory 32 · case 39
    await mountSection()
    expect(rows().map((row) => row.text().slice(0, 11))).toEqual(['OP-2026-079', 'OP-2026-084', 'OP-2026-071'])
    expect(rows()[1]!.text()).toContain('7,5 L')
    const headers = wrapper!.findAll('th').map((cell) => cell.text())
    expect(headers).toContain('Saldo')
    expect(headers).not.toContain('Separado')
    expect(headers).not.toContain('Guardado')
    expect(wrapper!.text()).toContain('Saldo de cada produção. A leitura da etiqueta tira do lote a porção lida.')
    expect(rows()[0]!.text()).toContain('Vence em breve')
    expect(rows()[2]!.text()).toContain('Vencido')
  })

  it('discards an expired lot with the justification (decision 163) and reloads', async () => {
    // case 4
    const discard = vi.spyOn(inventoryService, 'discardLot').mockResolvedValue({ ...EXPIRED, status: 'depleted', balance: '0.000' })
    await mountSection()

    await rows()[2]!.get('button').trigger('click')
    await flushPromises()
    expect(dialogEl().textContent).toContain('Lançar perda de 2,5 L com o motivo "Validade vencida"?')
    await typeJustification('  Lote vencido sem uso na cozinha  ')
    confirmButton().click()
    await flushPromises()

    expect(discard).toHaveBeenCalledWith(EXPIRED.id, 'Lote vencido sem uso na cozinha')
    expect(vi.mocked(inventoryService.listItemLots).mock.calls.length).toBeGreaterThan(1)
    expect(wrapper!.text()).toContain('Lote OP-2026-071 descartado.')
  })

  it('keeps "Descartar lote" disabled until the justification has 10 characters', async () => {
    // case 12 (Inventory 20 §8.1, decision 163)
    await mountSection()
    await rows()[2]!.get('button').trigger('click')
    await flushPromises()

    expect(confirmButton().disabled).toBe(true)
    await typeJustification('Vencido')
    expect(confirmButton().disabled).toBe(true)
    await typeJustification('   Vencido   ')
    expect(confirmButton().disabled).toBe(true)
    await typeJustification('Vencido ok')
    expect(confirmButton().disabled).toBe(false)
  })

  it('shows the API message of the justification field on a 422', async () => {
    // case 13
    vi.spyOn(inventoryService, 'discardLot').mockRejectedValue(
      new ApiError(422, 'VALIDATION_ERROR', 'Verifique os campos destacados.', { justification: 'String should have at least 10 characters' }),
    )
    await mountSection()
    await rows()[2]!.get('button').trigger('click')
    await flushPromises()
    await typeJustification('Vencido ok')
    confirmButton().click()
    await flushPromises()

    expect(dialogEl().textContent).toContain('Informe a justificativa com de 10 a 500 caracteres.')
    expect(dialogEl().textContent).not.toContain('String should')
  })

  it('prints a valid lot in the lot page with ?imprimir=todas', async () => {
    // case 5
    await mountSection()
    await rows()[1]!.get('button').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.fullPath).toBe(`/producao/lotes/${VALID.id}?imprimir=todas`)
  })

  it('shows the depleted lots on demand', async () => {
    // case 6
    await mountSection()
    expect(rows()).toHaveLength(3)
    await button('Mostrar esgotados')!.trigger('click')
    expect(rows()).toHaveLength(4)
    expect(rows()[3]!.findAll('button')).toHaveLength(0)
  })

  it('adds up the balance in the footer', async () => {
    // case 7
    await mountSection()
    expect(wrapper!.get('[data-part="lots-total"]').text()).toBe('Saldo do insumo 17 L = 2 L sem lote + 15 L em lotes')
    expect(wrapper!.text()).not.toContain('saldo livre')
  })

  it('links the lots page with the search of the item', async () => {
    // case 8
    await mountSection()
    expect(wrapper!.get('[data-part="lots-link"]').attributes('href')).toBe('/producao/lotes?busca=Molho+de+Tomate+Base')
  })

  it('shows a race on the discard in the dialog', async () => {
    // case 11
    vi.spyOn(inventoryService, 'discardLot').mockRejectedValue(new ApiError(409, 'LOT_DEPLETED', 'Este lote não tem saldo.'))
    await mountSection()
    await rows()[2]!.get('button').trigger('click')
    await flushPromises()
    await typeJustification('Vencido ok')
    confirmButton().click()
    await flushPromises()

    expect(dialogEl().textContent).toContain('Este lote não tem saldo.')
  })
})
