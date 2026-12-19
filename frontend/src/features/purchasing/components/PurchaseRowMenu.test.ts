import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import type { PurchaseListEntry } from '../types'
import PurchaseRowMenu from './PurchaseRowMenu.vue'

const ID = '3c2a1b0f-6f0e-4d0a-9c7e-0a1b2c3d4e5f'
const ENTRY: PurchaseListEntry = {
  id: ID,
  code: 'CP-0043',
  name: 'Compra da semana',
  status: 'placed',
  receiving: false,
  created_at: '2026-12-10T12:00:00.000Z',
  created_by_name: 'Marina',
  updated_at: '2026-12-16T20:40:00.000Z',
  placed_at: '2026-12-16T12:00:00.000Z',
  completed_at: null,
  cancelled_at: null,
  estimated_total: '1234.50',
  items_count: 3,
  supplier_names: [],
  suppliers_count: 0,
  source_list: null,
}

let wrapper: VueWrapper | undefined
let router: Router

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

async function mountMenu(fields: Partial<PurchaseListEntry> = {}) {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/compras', name: 'compras-lista', component: { render: () => null } },
      { path: '/compras/:purchaseId', name: 'compras-compra', component: { render: () => null } },
    ],
  })
  await router.push('/compras')
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(PurchaseRowMenu, { purchase: { ...ENTRY, ...fields } })) }, {
    attachTo: document.body,
    global: { plugins: [router] },
  })
  await flushPromises()
  await wrapper.get('button').trigger('keydown', { key: 'Enter' })
  await flushPromises()
}

const items = () => [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')]
const labels = () => items().map((item) => item.textContent?.trim() ?? '')
const item = (label: string) => items().find((each) => each.textContent?.includes(label))!
const emitted = (name: string) => (wrapper!.findComponent(PurchaseRowMenu).emitted(name) ?? []) as unknown[][]

describe('PurchaseRowMenu (Purchasing 18 §9.4)', () => {
  it('on a placed purchase, opens it and receives through links and cancels by event', async () => {
    // case 16
    await mountMenu()

    expect(labels()).toEqual(['Abrir compra', 'Receber entrega', 'Cancelar compra'])
    expect(item('Abrir compra').getAttribute('href')).toBe(`/compras/${ID}`)
    expect(item('Receber entrega').getAttribute('href')).toBe(`/compras/${ID}`)
    item('Cancelar compra').click()
    await flushPromises()
    expect(emitted('cancel')).toHaveLength(1)
    expect((emitted('cancel')[0]![0] as PurchaseListEntry).id).toBe(ID)
  })

  it('with a receipt, "Cancelar compra" is blocked and shows why', async () => {
    // case 17
    await mountMenu({ receiving: true })

    expect(item('Cancelar compra').getAttribute('aria-disabled')).toBe('true')
    expect(item('Cancelar compra').textContent).toContain('Cancele os recebimentos antes de cancelar a compra.')
    item('Cancelar compra').click()
    await flushPromises()
    expect(emitted('cancel')).toHaveLength(0)
  })

  it('on a draft, opens it and discards by event', async () => {
    // case 18
    await mountMenu({ status: 'draft' })

    expect(labels()).toEqual(['Abrir compra', 'Descartar rascunho'])
    item('Descartar rascunho').click()
    await flushPromises()
    expect(emitted('discard')).toHaveLength(1)
  })

  it('on a completed purchase, the price analysis opens the purchase with ?vista=analise', async () => {
    // case 19
    await mountMenu({ status: 'completed', completed_at: '2026-12-17T12:00:00.000Z' })

    expect(labels()).toEqual(['Abrir compra', 'Análise de preços'])
    expect(item('Análise de preços').getAttribute('href')).toBe(`/compras/${ID}?vista=analise`)
  })

  it('on a cancelled purchase, only opens it; the trigger is named after the code', async () => {
    // case 20
    await mountMenu({ status: 'cancelled', cancelled_at: '2026-12-17T12:00:00.000Z' })

    expect(wrapper!.get('button').attributes('aria-label')).toBe('Ações da compra CP-0043')
    expect(labels()).toEqual(['Abrir compra'])
  })
})
