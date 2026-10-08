import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import type { ItemListEntry, ItemsSummary } from '../types'
import InventoryFilters from './InventoryFilters.vue'
import InventoryItemsTable from './InventoryItemsTable.vue'
import InventorySummaryCards from './InventorySummaryCards.vue'
import StockLevelBadge from './StockLevelBadge.vue'

const SUMMARY: ItemsSummary = { total_stock_value: '72480.50', active_items: 482, below_minimum: 12, active_categories: 14 }

const ITEM: ItemListEntry = {
  id: '3fa85f64-5717-4562-b3fc-2c963f66afa6',
  name: 'Peito de frango',
  sku: 'PROD-0042',
  category: { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e', name: 'Carnes', is_active: true },
  unit: 'kg',
  valuation_method: 'moving_average',
  stock: '45.500',
  min_stock: '20.000',
  stock_level: 'ideal',
  current_cost: '20.0000',
  stock_value: '910.00',
  is_active: true,
}

function mountCards(props: Partial<InstanceType<typeof InventorySummaryCards>['$props']> = {}) {
  return mount(InventorySummaryCards, {
    props: { summary: SUMMARY, loading: false, error: false, showValue: true, belowMinimumActive: false, ...props },
  })
}

// The item name and "Ver detalhes" link to the detail (Inventory 08 §9.8)
const router = createRouter({
  history: createMemoryHistory(),
  routes: [
    { path: '/', component: { render: () => null } },
    { path: '/estoque/insumos/:itemId', name: 'estoque-insumo', component: { render: () => null } },
  ],
})

function mountTable(items: ItemListEntry[], props: Record<string, unknown> = {}) {
  return mount(
    { render: () => h(BaseTooltipProvider, () => h(InventoryItemsTable, { items, showValues: true, canEdit: true, ...props })) },
    { attachTo: document.body, global: { plugins: [router] } },
  )
}

const row = (wrapper: ReturnType<typeof mountTable>) => wrapper.get('tbody tr')

describe('InventorySummaryCards', () => {
  it('shows four cards to an admin, the below minimum one as a toggle', () => {
    // case 23
    const wrapper = mountCards()

    expect(wrapper.findAll('li')).toHaveLength(4)
    expect(wrapper.text()).toContain('R$ 72.480,50')
    const toggle = wrapper.get('button')
    expect(toggle.text()).toContain('Abaixo do mínimo')
    expect(toggle.attributes('aria-pressed')).toBe('false')
  })

  it('hides the value card from a cook', () => {
    // case 24
    const wrapper = mountCards({ showValue: false })

    expect(wrapper.findAll('li')).toHaveLength(3)
    expect(wrapper.text()).not.toContain('Valor total em estoque')
  })

  it('asks to toggle the filter and shows it pressed', async () => {
    // case 25
    const wrapper = mountCards({ belowMinimumActive: true })

    await wrapper.get('button').trigger('click')

    expect(wrapper.emitted('toggleBelowMinimum')).toHaveLength(1)
    expect(wrapper.get('button').attributes('aria-pressed')).toBe('true')
  })
})

describe('InventoryItemsTable', () => {
  it('renders a complete row for an admin', () => {
    // case 26
    const wrapper = mountTable([ITEM])

    const cells = row(wrapper).findAll('td').map((cell) => cell.text())
    expect(cells[0]).toBe('PROD-0042')
    expect(cells[1]).toBe('Peito de frango')
    expect(cells[2]).toBe('Carnes')
    expect(cells[3]).toBe('45,5 kg')
    expect(cells[4]).toBe('20 kg')
    expect(cells[5]).toContain('R$ 910,00')
    expect(row(wrapper).get('[data-part="cost"]').text()).toBe('Custo médio: R$ 20,00 / kg')
    expect(cells[6]).toBe('Ideal')
    expect(row(wrapper).find('button[aria-label="Ações para Peito de frango"]').exists()).toBe(true)
    wrapper.unmount()
  })

  it('labels the cost of the last purchase rule', () => {
    // case 27
    const wrapper = mountTable([{ ...ITEM, valuation_method: 'last_purchase' }])

    expect(row(wrapper).get('[data-part="cost"]').text()).toBe('Última compra: R$ 20,00 / kg')
    wrapper.unmount()
  })

  it('shows only the value when the cost is unknown', () => {
    // case 28
    const wrapper = mountTable([{ ...ITEM, current_cost: null, stock_value: '0.00' }])

    expect(row(wrapper).find('[data-part="cost"]').exists()).toBe(false)
    expect(row(wrapper).text()).toContain('R$ 0,00')
    wrapper.unmount()
  })

  it('hides the value column from a cook and leaves only "Ver detalhes" in the menu', async () => {
    // case 29, changed by Inventory 08 §9.8 (case 42 there)
    const wrapper = mountTable([ITEM], { showValues: false, canEdit: false })

    const headers = wrapper.findAll('th').map((cell) => cell.text())
    expect(headers).not.toContain('Valor em estoque')
    expect(wrapper.text()).not.toContain('R$')
    await wrapper.get('button[aria-label="Ações para Peito de frango"]').trigger('keydown', { key: 'Enter' })
    await new Promise((resolve) => setTimeout(resolve, 0))
    const items = [...document.querySelectorAll('[role="menuitem"]')].map((node) => node.textContent?.trim())
    expect(items).toEqual(['Ver detalhes'])
    wrapper.unmount()
  })

  it('paints the balance red for out of stock and critical only', () => {
    // case 30
    const levels = ['out_of_stock', 'critical', 'low'] as const
    const wrapper = mountTable(
      levels.map((level, index) => ({ ...ITEM, id: `3fa85f64-5717-4562-b3fc-2c963f66afa${index}`, stock_level: level })),
    )

    const stocks = wrapper.findAll('[data-part="stock"]')
    expect(stocks.map((stock) => stock.classes().includes('text-danger'))).toEqual([true, true, false])
    wrapper.unmount()
  })

  it('mutes an inactive item and offers to reactivate it', async () => {
    // case 31
    const wrapper = mountTable([{ ...ITEM, is_active: false }])

    expect(row(wrapper).text()).toContain('Inativo')
    expect(row(wrapper).classes().join(' ')).toMatch(/opacity|muted|text-text-muted/)
    await row(wrapper).get('button[aria-label="Ações para Peito de frango"]').trigger('keydown', { key: 'Enter' })
    await new Promise((resolve) => setTimeout(resolve, 0))
    const items = [...document.querySelectorAll('[role="menuitem"]')].map((node) => node.textContent?.trim())
    expect(items).toEqual(['Ver detalhes', 'Reativar'])
    wrapper.unmount()
  })

  it('links the item name to the detail', () => {
    // Inventory 08 case 41
    const wrapper = mountTable([ITEM])

    expect(row(wrapper).get('a').attributes('href')).toBe('/estoque/insumos/3fa85f64-5717-4562-b3fc-2c963f66afa6')
    expect(row(wrapper).get('a').text()).toBe('Peito de frango')
    wrapper.unmount()
  })

  it('shows an inactive category muted with a title', () => {
    // case 32
    const wrapper = mountTable([{ ...ITEM, category: { ...ITEM.category, is_active: false } }])

    const category = row(wrapper).get('[title="Categoria inativa"]')
    expect(category.classes()).toContain('text-text-muted')
    wrapper.unmount()
  })

  it('shows the three empty states', async () => {
    // case 34
    const failed = mountTable([], { error: 'Falha de rede.' })
    expect(failed.text()).toContain('Não foi possível carregar os insumos')
    expect(failed.text()).toContain('Tentar novamente')
    failed.unmount()

    const filtered = mountTable([], { hasFilters: true })
    expect(filtered.text()).toContain('Nenhum insumo encontrado')
    expect(filtered.text()).toContain('Ajuste a busca ou os filtros.')
    expect(filtered.text()).toContain('Limpar filtros')
    filtered.unmount()

    const empty = mountTable([])
    expect(empty.text()).toContain('Nenhum insumo cadastrado')
    expect(empty.text()).toContain('Os insumos cadastrados aparecem aqui com saldo, valor e nível de estoque.')
    empty.unmount()
  })
})

describe('StockLevelBadge', () => {
  it.each([
    ['out_of_stock', 'Sem estoque', 'danger'],
    ['critical', 'Crítico', 'danger'],
    ['low', 'Baixo', 'amber'],
    ['ideal', 'Ideal', 'success'],
    ['excess', 'Excesso', 'info'],
  ] as const)('shows %s as %s in the %s tone', (level, text, tone) => {
    // case 33
    const wrapper = mount(StockLevelBadge, { props: { level } })

    expect(wrapper.text()).toBe(text)
    expect(wrapper.findComponent({ name: 'BaseBadge' }).props('tone')).toBe(tone)
  })
})

describe('InventoryFilters', () => {
  function mountFilters(total: number) {
    return mount(InventoryFilters, {
      props: {
        searchText: '',
        categoryId: null,
        status: 'active',
        level: null,
        categories: [{ id: ITEM.category.id, name: 'Carnes' }],
        total,
        active: false,
      },
      attachTo: document.body,
    })
  }

  it('offers the select options and counts the items', () => {
    // case 35
    const one = mountFilters(1)
    expect(one.get('[data-part="count"]').text()).toBe('Exibindo 1 insumo')
    expect(one.get('input').attributes('placeholder')).toBe('Buscar por nome ou SKU...')
    const selects = one.findAllComponents({ name: 'BaseSelect' })
    expect(selects.map((select) => select.props('label'))).toEqual([
      'Filtrar por categoria',
      'Filtrar por status',
      'Filtrar por nível',
    ])
    expect(selects[0]!.props('options').map((option: { label: string }) => option.label)).toEqual([
      'Todas as categorias',
      'Carnes',
    ])
    expect(selects[1]!.props('options').map((option: { label: string }) => option.label)).toEqual(['Ativos', 'Inativos', 'Todos'])
    expect(selects[2]!.props('options').map((option: { label: string }) => option.label)).toEqual([
      'Todos os níveis',
      'Abaixo do mínimo',
      'Sem estoque',
      'Crítico',
      'Baixo',
      'Ideal',
      'Excesso',
    ])
    one.unmount()

    const many = mountFilters(12)
    expect(many.get('[data-part="count"]').text()).toBe('Exibindo 12 insumos')
    many.unmount()
  })
})
