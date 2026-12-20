import { mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import type { SupplierListEntry } from '../types'
import SuppliersTable from './SuppliersTable.vue'

const ENTRY: SupplierListEntry = {
  id: '8b0e0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f',
  name: 'Distribuidora Alvorada',
  is_active: true,
  primary_vendor: { id: '9c1f1a6f-7a1f-4e1b-8d8f-1b2c3d4e5f60', name: 'Mariana Souza', phone: '11987654321', is_primary: true },
  vendor_count: 2,
  item_count: 4,
  updated_at: '2026-12-15T14:03:11.204Z',
}

const router = createRouter({
  history: createMemoryHistory(),
  routes: [{ path: '/compras/fornecedores/:supplierId', name: 'compras-fornecedor', component: { render: () => null } }],
})

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

function mountTable(props: Record<string, unknown>) {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(SuppliersTable, { suppliers: [ENTRY], ...props })) },
    { attachTo: document.body, global: { plugins: [router] } },
  )
  return wrapper
}

function emitted(name: string): unknown[][] {
  return (wrapper!.findComponent(SuppliersTable).emitted(name) ?? []) as unknown[][]
}

describe('SuppliersTable (Purchasing 01 §9.2)', () => {
  it('shows the name, the vendor count, the primary vendor with a formatted phone and the badge', () => {
    // case 10
    mountTable({})

    const text = wrapper!.get('tbody tr').text()
    expect(text).toContain('Distribuidora Alvorada')
    expect(text).toContain('2 vendedores')
    expect(text).toContain('Mariana Souza')
    expect(text).toContain('(11) 98765-4321')
    expect(text).toContain('Ativo')
  })

  it('writes "1 vendedor" in the singular and "Sem vendedores" and "Sem vendedor" without vendors', () => {
    // case 11
    mountTable({
      suppliers: [
        { ...ENTRY, vendor_count: 1 },
        { ...ENTRY, id: '1b0e0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f', primary_vendor: null, vendor_count: 0 },
      ],
    })

    const [one, none] = wrapper!.findAll('tbody tr')
    expect(one!.text()).toContain('1 vendedor')
    expect(one!.text()).not.toContain('1 vendedores')
    expect(none!.text()).toContain('Sem vendedores')
    expect(none!.text()).toContain('Sem vendedor')
  })

  it('shows an inactive supplier with the "Inativo" badge and a dimmed row', () => {
    // case 12
    mountTable({ suppliers: [{ ...ENTRY, is_active: false }] })

    const row = wrapper!.get('tbody tr')
    expect(row.text()).toContain('Inativo')
    expect(row.classes().join(' ')).toMatch(/opacity|muted/)
  })

  it('links the name to the edit route with the supplier id', () => {
    // case 13
    mountTable({})

    expect(wrapper!.get('tbody a').attributes('href')).toBe(`/compras/fornecedores/${ENTRY.id}`)
  })

  it('shows the skeleton while loading and the message with "Tentar novamente" on error', async () => {
    // case 14
    mountTable({ suppliers: [], loading: true })
    expect(wrapper!.find('[data-part="skeleton"], .animate-pulse').exists()).toBe(true)
    wrapper!.unmount()

    mountTable({ suppliers: [], error: 'Falha de rede' })
    expect(wrapper!.text()).toContain('Falha de rede')
    const retry = wrapper!.findAll('button').find((button) => button.text() === 'Tentar novamente')!
    await retry.trigger('click')
    expect(emitted('retry')).toHaveLength(1)
  })

  it('shows the empty state with "Cadastrar fornecedor" and the no-result state with "Limpar filtros"', async () => {
    // case 15
    mountTable({ suppliers: [] })
    expect(wrapper!.text()).toContain('Nenhum fornecedor cadastrado')
    await wrapper!.findAll('button').find((button) => button.text() === 'Cadastrar fornecedor')!.trigger('click')
    expect(emitted('create')).toHaveLength(1)
    wrapper!.unmount()

    mountTable({ suppliers: [], hasFilters: true })
    expect(wrapper!.text()).toContain('Nenhum fornecedor encontrado')
    await wrapper!.findAll('button').find((button) => button.text() === 'Limpar filtros')!.trigger('click')
    expect(emitted('clearFilters')).toHaveLength(1)
  })

  it('renders cards with the same data on a phone', () => {
    // case 16
    mountTable({ phone: true })

    const text = wrapper!.get('[data-part="stacked"]').text()
    expect(text).toContain('Distribuidora Alvorada')
    expect(text).toContain('2 vendedores')
    expect(text).toContain('Mariana Souza')
    expect(text).toContain('4 insumos')
    expect(wrapper!.find('table').exists()).toBe(false)
  })
})
