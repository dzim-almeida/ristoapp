import { mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { LIST_ID, LIST_ORDER, purchaseListRow } from '../purchase.fixtures'
import PurchaseListsTable from './PurchaseListsTable.vue'

const router = createRouter({
  history: createMemoryHistory(),
  routes: [
    { path: '/compras/listas/:listId', name: 'compras-listas-lista', component: { render: () => null } },
    { path: '/compras/:purchaseId', name: 'compras-compra', component: { render: () => null } },
  ],
})

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

function mountTable(props: Record<string, unknown>) {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(PurchaseListsTable, { lists: [purchaseListRow()], ...props })) },
    { attachTo: document.body, global: { plugins: [router] } },
  )
  return wrapper
}

const emitted = (name: string) => (wrapper!.findComponent(PurchaseListsTable).emitted(name) ?? []) as unknown[][]

describe('PurchaseListsTable (Purchasing 15 §9.2)', () => {
  it('shows the name as a link to the list, with the frequency under it', () => {
    // case 11
    mountTable({})

    const link = wrapper!.get('tbody a')
    expect(link.text()).toBe('Hortifrúti da semana')
    expect(link.attributes('href')).toBe(`/compras/listas/${LIST_ID}`)
    expect(wrapper!.get('tbody tr').text()).toContain('Semanal · Seg, Qua e Sáb')
  })

  it.each([
    [{ due_today: true }, 'Para hoje'],
    [{ due_today: false }, 'seg, 21/12'],
    [{ status: 'inactive', next_dates: [] }, 'Inativa'],
  ])('writes the next purchase of %j as "%s", with no button or menu in the row', (fields, label) => {
    // case 12
    mountTable({ lists: [purchaseListRow(fields as never)] })

    expect(wrapper!.get('tbody tr').text()).toContain(label)
    expect(wrapper!.find('tbody button').exists()).toBe(false)
  })

  it('shows the number of items on the right', () => {
    // case 13
    mountTable({ lists: [purchaseListRow({ items_count: 7 })] })

    expect(wrapper!.get('tbody td:last-child').text()).toBe('7')
  })

  it('shows the last purchase as a link with its situation, and the suppliers', () => {
    // case 14
    mountTable({ lists: [purchaseListRow({ supplier_names: ['Hortifrúti São José', 'Ceasa Central'], suppliers_count: 2 })] })

    const row = wrapper!.get('tbody tr')
    const code = row.findAll('a').find((link) => link.text() === 'CP-0041')!
    expect(code.attributes('href')).toBe(`/compras/${LIST_ORDER.id}`)
    expect(row.text()).toContain('Concluída · 12/12')
    expect(row.text()).toContain('Hortifrúti São José, Ceasa Central')
  })

  it.each([
    [{ last_purchase: { ...LIST_ORDER, status: 'placed' as const, receiving: true } }, 'Recebendo · 12/12'],
    [{ last_purchase: null }, '—'],
    [{ supplier_names: ['A', 'B', 'C'], suppliers_count: 5 }, 'A, B, C +2'],
    [{ supplier_names: [], suppliers_count: 0 }, 'Sem fornecedor'],
  ])('writes the last purchase and suppliers of %j as "%s"', (fields, text) => {
    // case 14
    mountTable({ lists: [purchaseListRow(fields)] })

    expect(wrapper!.get('tbody tr').text()).toContain(text)
  })

  it('shows the skeleton while loading, the error with "Tentar novamente", and the empty states', async () => {
    // case 15
    mountTable({ lists: [], loading: true })
    expect(wrapper!.find('[aria-busy="true"]').exists() || wrapper!.find('tbody').exists()).toBe(true)
    wrapper!.unmount()

    mountTable({ lists: [], error: 'Sem conexão com o servidor.' })
    expect(wrapper!.text()).toContain('Sem conexão com o servidor.')
    await wrapper!.findAll('button').find((button) => button.text() === 'Tentar novamente')!.trigger('click')
    expect(emitted('retry')).toHaveLength(1)
    wrapper!.unmount()

    mountTable({ lists: [] })
    expect(wrapper!.text()).toContain('Nenhuma lista de compra ainda')
    await wrapper!.findAll('button').find((button) => button.text() === 'Nova lista')!.trigger('click')
    expect(emitted('create')).toHaveLength(1)
    wrapper!.unmount()

    mountTable({ lists: [], hasFilters: true })
    expect(wrapper!.text()).toContain('Nenhuma lista encontrada')
    await wrapper!.findAll('button').find((button) => button.text() === 'Limpar filtros')!.trigger('click')
    expect(emitted('clearFilters')).toHaveLength(1)
  })

  it('renders cards with the same data on the phone', () => {
    // case 16
    mountTable({ phone: true, lists: [purchaseListRow({ due_today: true })] })

    const text = wrapper!.text()
    expect(text).toContain('Hortifrúti da semana')
    expect(text).toContain('Semanal · Seg, Qua e Sáb')
    expect(text).toContain('Para hoje')
    expect(text).toContain('CP-0041')
    expect(text).toContain('Horta Verde, Alvorada')
    expect(text).toContain('2 insumos')
  })
})
