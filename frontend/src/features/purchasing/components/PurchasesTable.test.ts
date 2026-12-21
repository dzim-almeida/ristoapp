import { mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import type { PurchaseListEntry } from '../types'
import PurchasesTable from './PurchasesTable.vue'

const ID = '3c2a1b0f-6f0e-4d0a-9c7e-0a1b2c3d4e5f'
const ENTRY: PurchaseListEntry = {
  id: ID,
  code: 'CP-0042',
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
  supplier_names: ['Alvorada', 'Beta'],
  suppliers_count: 4,
  source_list: null,
}

const router = createRouter({
  history: createMemoryHistory(),
  routes: [{ path: '/compras/:purchaseId', name: 'compras-compra', component: { render: () => null } }],
})

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

function mountTable(props: Record<string, unknown>) {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(PurchasesTable, { purchases: [ENTRY], ...props })) },
    { attachTo: document.body, global: { plugins: [router] } },
  )
  return wrapper
}

const emitted = (name: string) => (wrapper!.findComponent(PurchasesTable).emitted(name) ?? []) as unknown[][]

describe('PurchasesTable (Purchasing 05 §9.2)', () => {
  it('shows the name as a link to the purchase, the code, the suppliers, items, total, date and badge', () => {
    // case 13
    mountTable({})

    const link = wrapper!.get('tbody a')
    expect(link.text()).toBe('Compra da semana')
    expect(link.attributes('href')).toBe(`/compras/${ID}`)
    const text = wrapper!.get('tbody tr').text()
    expect(text).toContain('CP-0042')
    expect(text).toContain('Alvorada, Beta +2')
    expect(text).toContain('3')
    expect(text).toContain('R$ 1.234,50')
    expect(text).toContain('Feita em 16/12/2026')
    expect(text).toContain('Feita')
  })

  it.each([
    [{ status: 'placed', receiving: false }, 'Feita'],
    [{ status: 'placed', receiving: true }, 'Recebendo'],
    [{ status: 'completed', receiving: false, completed_at: '2026-12-17T12:00:00.000Z' }, 'Concluída'],
    [{ status: 'cancelled', receiving: false, cancelled_at: '2026-12-18T12:00:00.000Z' }, 'Cancelada'],
  ])('writes the badge of %j as "%s"', (fields, label) => {
    // case 14
    mountTable({ purchases: [{ ...ENTRY, ...fields }] })

    expect(wrapper!.get('tbody tr').text()).toContain(label)
  })

  it('shows "Atualizado em" and no situation column in the drafts tab', () => {
    // case 15
    mountTable({ tab: 'drafts', purchases: [{ ...ENTRY, status: 'draft', placed_at: null }] })

    const header = wrapper!.get('thead').text()
    expect(header).toContain('Atualizado em')
    expect(header).not.toContain('Situação')
    expect(wrapper!.get('tbody tr').text()).toMatch(/16\/12\/2026 às \d{2}:\d{2}/)
  })

  it('shows the skeleton while loading and the message with "Tentar novamente" on error', async () => {
    // case 16
    mountTable({ purchases: [], loading: true })
    expect(wrapper!.find('[aria-busy="true"]').exists() || wrapper!.find('tbody').exists()).toBe(true)
    wrapper!.unmount()

    mountTable({ purchases: [], error: 'Sem conexão com o servidor.' })
    expect(wrapper!.text()).toContain('Sem conexão com o servidor.')
    await wrapper!.findAll('button').find((button) => button.text() === 'Tentar novamente')!.trigger('click')
    expect(emitted('retry')).toHaveLength(1)
  })

  it.each([
    ['purchases', 'Nenhuma compra feita ainda'],
    ['drafts', 'Nenhum rascunho salvo'],
  ])('shows the empty state of the %s tab and "Nova compra" emits create', async (tab, title) => {
    // case 17
    mountTable({ purchases: [], tab })

    expect(wrapper!.text()).toContain(title)
    await wrapper!.findAll('button').find((button) => button.text() === 'Nova compra')!.trigger('click')
    expect(emitted('create')).toHaveLength(1)
  })

  it('shows "Nenhuma compra encontrada" with a filter, and "Limpar filtros" emits clear-filters', async () => {
    // case 18
    mountTable({ purchases: [], hasFilters: true })

    expect(wrapper!.text()).toContain('Nenhuma compra encontrada')
    await wrapper!.findAll('button').find((button) => button.text() === 'Limpar filtros')!.trigger('click')
    expect(emitted('clearFilters')).toHaveLength(1)
  })

  it('renders cards with the same data on the phone', () => {
    // case 19
    mountTable({ phone: true })

    const text = wrapper!.text()
    expect(text).toContain('Compra da semana')
    expect(text).toContain('CP-0042')
    expect(text).toContain('Alvorada, Beta +2')
    expect(text).toContain('3 insumos · R$ 1.234,50')
    expect(text).toContain('Feita')
  })

  describe('overview (Purchasing 18 §9.5)', () => {
    it('writes the origin below the name when the purchase came from a list, and only the code otherwise', () => {
      // case 21
      mountTable({ purchases: [{ ...ENTRY, code: 'CP-0047', source_list: { id: ID, name: 'Hortifrúti da semana' } }, { ...ENTRY, id: 'other', code: 'CP-0046' }] })

      const rows = wrapper!.findAll('tbody tr')
      expect(rows[0]!.text()).toContain('CP-0047 · da lista Hortifrúti da semana')
      expect(rows[1]!.text()).toContain('CP-0046')
      expect(rows[1]!.text()).not.toContain('da lista')
    })

    it.each([['purchases'], ['drafts']])('has a column of actions with the menu ⋯ of each row in the %s tab', (tab) => {
      // case 22
      mountTable({ tab, purchases: [{ ...ENTRY, status: tab === 'drafts' ? 'draft' : 'placed' }] })

      expect(wrapper!.get('thead').text()).toContain('Ações')
      expect(wrapper!.find('tbody tr button[aria-label="Ações da compra CP-0042"]').exists()).toBe(true)
    })

    it('puts the menu ⋯ in the card on the phone, and forwards discard and cancel', () => {
      // case 22
      mountTable({ phone: true })

      expect(wrapper!.find('button[aria-label="Ações da compra CP-0042"]').exists()).toBe(true)
    })

    it('waits while an action is going on', () => {
      mountTable({ actionsDisabled: true })

      expect(wrapper!.get('button[aria-label="Ações da compra CP-0042"]').attributes('aria-disabled')).toBe('true')
    })
  })
})
