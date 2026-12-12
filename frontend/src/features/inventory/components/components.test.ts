import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { useItemForm } from '../composables/useItemForm'
import { RESALE_HINT } from '../constants'
import { itemFormDefaults, itemFormSchema } from '../schemas/item-form.schema'
import type { ItemListEntry, ItemsSummary } from '../types'
import InventoryFilters from './InventoryFilters.vue'
import InventoryKindSelector from './InventoryKindSelector.vue'
import InventoryItemsTable from './InventoryItemsTable.vue'
import InventorySummaryCards from './InventorySummaryCards.vue'
import ItemDetailsSection from './ItemDetailsSection.vue'
import ItemSummaryCards from './ItemSummaryCards.vue'
import StockLevelBadge from './StockLevelBadge.vue'
import StockLevelScale from './StockLevelScale.vue'

const SUMMARY: ItemsSummary = { total_stock_value: '72480.50', active_items: 482, below_minimum: 12, active_categories: 14 }

const GROUP_A = 'a1111111-1111-4111-8111-111111111111'
const GROUP_B = 'b2222222-2222-4222-8222-222222222222'

const ITEM: ItemListEntry = {
  id: '3fa85f64-5717-4562-b3fc-2c963f66afa6',
  name: 'Peito de frango',
  sku: 'PROD-0042',
  category: { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e', name: 'Carnes', is_active: true },
  group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false },
  unit: 'kg',
  stock: '45.500',
  min_stock: '20.000',
  stock_level: 'ideal',
  average_cost: '20.0000',
  stock_value: '910.00',
  is_active: true,
  kind: 'raw',
  correction_factor: '1.00',
  is_resale: false,
  last_counted_at: null,
}

function mountCards(props: Partial<InstanceType<typeof InventorySummaryCards>['$props']> = {}) {
  return mount(InventorySummaryCards, {
    props: { summary: SUMMARY, loading: false, error: false, showValue: true, ...props },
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
  it('shows four indicator cards to an admin, none of them a button', () => {
    // case 23 (revision 3: "Abaixo do mínimo" is no longer a toggle; the level filter has it)
    const wrapper = mountCards()

    expect(wrapper.findAll('li')).toHaveLength(4)
    expect(wrapper.text()).toContain('R$ 72.480,50')
    expect(wrapper.text()).toContain('Abaixo do mínimo')
    expect(wrapper.find('button').exists()).toBe(false)
  })

  it('marks every card as filtered, with the text and the border, only when a group is chosen', () => {
    // Inventory 49 · case 18
    const filtered = mountCards({ filtered: true })
    const plain = mountCards()

    expect(filtered.findAll('li')).toHaveLength(4)
    expect(filtered.text().match(/Filtrado/g)).toHaveLength(4)
    expect(filtered.findAll('li > div').every((card) => card.classes().includes('border-primary-soft-border!'))).toBe(true)
    expect(plain.text()).not.toContain('Filtrado')
    expect(plain.find('.border-primary-soft-border\\!').exists()).toBe(false)
  })

  it('hides the value card from a cook', () => {
    // case 24
    const wrapper = mountCards({ showValue: false })

    expect(wrapper.findAll('li')).toHaveLength(3)
    expect(wrapper.text()).not.toContain('Valor total em estoque')
  })
})

describe('InventoryItemsTable', () => {
  it('renders a complete row for an admin', () => {
    // case 26
    const wrapper = mountTable([ITEM])

    const cells = row(wrapper).findAll('td').map((cell) => cell.text())
    expect(cells[0]).toBe('PROD-0042')
    expect(cells[1]).toBe('Peito de frango')
    expect(cells[2]).toBe('Geral')
    expect(cells[3]).toBe('Carnes')
    expect(cells[4]).toBe('45,5 kg ainda não contado')
    expect(cells[5]).toBe('20 kg')
    expect(cells[6]).toContain('R$ 910,00')
    expect(row(wrapper).get('[data-part="cost"]').text()).toBe('Custo médio: R$ 20,00 / kg')
    expect(cells[7]).toBe('Ideal')
    expect(row(wrapper).find('button[aria-label="Ações para Peito de frango"]').exists()).toBe(true)
    wrapper.unmount()
  })

  it('always labels the cost as the average cost', () => {
    // Inventory 10 · case 03 (case 27 before ADR-001)
    const wrapper = mountTable([{ ...ITEM, average_cost: '20.0000' }])

    expect(row(wrapper).get('[data-part="cost"]').text()).toBe('Custo médio: R$ 20,00 / kg')
    wrapper.unmount()
  })

  it('shows only the value when the cost is unknown', () => {
    // case 28; Inventory 10 · case 03
    const wrapper = mountTable([{ ...ITEM, average_cost: null, stock_value: '0.00' }])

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
    // Revision 3: no color left, as an inactive member (Team): the level in gray, no red balance
    expect(row(wrapper).getComponent(StockLevelBadge).props('muted')).toBe(true)
    expect(row(wrapper).get('[data-part="stock"]').classes()).not.toContain('text-danger')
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
    const wrapper = mountTable([{ ...ITEM, category: { ...ITEM.category!, is_active: false } }])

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
    ['out_of_stock', 'Sem estoque', 'danger-solid'],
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

  it('turns gray when muted, keeping its text', () => {
    // Inventory 05 revision 3: the level of an inactive item
    const wrapper = mount(StockLevelBadge, { props: { level: 'out_of_stock', muted: true } })

    expect(wrapper.text()).toBe('Sem estoque')
    expect(wrapper.findComponent({ name: 'BaseBadge' }).props('tone')).toBe('neutral')
  })
})

describe('StockLevelScale', () => {
  // Inventory 07 revision 5: the levels with the numbers of this item, instead of a fixed note
  const rows = (wrapper: ReturnType<typeof mount>) =>
    wrapper.findAll('li').map((li) => [...li.element.children].map((child) => child.textContent?.trim()).join(' '))

  it('shows the five levels with the ranges of the minimum and the maximum', () => {
    const wrapper = mount(StockLevelScale, { props: { min: '5.000', max: '30.000', unit: 'kg' } })

    const title = wrapper.get(`#${wrapper.get('ul').attributes('aria-labelledby')}`)
    expect(title.text()).toBe('Níveis de estoque')
    expect(rows(wrapper)).toEqual([
      'Sem estoque 0 kg',
      'Crítico até 2,5 kg',
      'Baixo abaixo de 5 kg',
      'Ideal de 5 a 30 kg',
      'Excesso acima de 30 kg',
    ])
  })

  it('keeps the exact half of a minimum with decimals', () => {
    const wrapper = mount(StockLevelScale, { props: { min: '0.125', max: '1', unit: 'l' } })

    expect(rows(wrapper)[1]).toBe('Crítico até 0,0625 L')
  })

  it.each([
    [null, '30', 'kg'],
    ['5', null, 'kg'],
    ['30', '30', 'kg'],
    ['30', '5', 'kg'],
    ['5', '30', null],
  ] as const)('asks for the range while it is not valid (min %s, max %s, unit %s)', (min, max, unit) => {
    const wrapper = mount(StockLevelScale, { props: { min, max, unit } })

    expect(wrapper.findAll('li')).toHaveLength(0)
    expect(wrapper.text()).toContain('Informe o mínimo e o máximo para ver os níveis de estoque.')
  })
})

describe('InventoryFilters', () => {
  const SECTION = (id: string, name: string) => ({ groupId: null, groupName: null, categories: [{ id, name }] })

  it('has no group filter in the semi-prepared view', () => {
    // Inventory 49 · case 17
    const options = [{ id: GROUP_A, name: 'Carnes e Aves', isSystem: false, itemCount: 4 }]
    const props = { searchText: '', categoryId: null, status: 'all' as const, level: null, groups: options, categories: [] }
    const all = mount(InventoryFilters, { props })
    const semi = mount(InventoryFilters, { props: { ...props, kind: 'semi_prepared' } })

    expect(all.find('button[aria-label="Filtrar por grupo"]').exists()).toBe(true)
    expect(semi.find('button[aria-label="Filtrar por grupo"]').exists()).toBe(false)
    all.unmount()
    semi.unmount()
  })

  it('lists the categories under the name of their group, the same one under each', () => {
    // Inventory 49 · case 16
    const wrapper = mount(InventoryFilters, {
      props: {
        searchText: '',
        categoryId: null,
        status: 'all',
        level: null,
        groupIds: [GROUP_A, GROUP_B],
        categories: [
          { groupId: GROUP_A, groupName: 'Carnes e Aves', categories: [{ id: ITEM.category!.id, name: 'Bovinos' }] },
          { groupId: GROUP_B, groupName: 'Produção', categories: [{ id: ITEM.category!.id, name: 'Bovinos' }] },
        ],
      },
    })
    const select = wrapper.findAllComponents({ name: 'BaseSelect' })[0]!
    const options = select.props('options') as { label: string; disabled?: boolean }[]

    expect(options.map((option) => option.label)).toEqual(['Todas as categorias', 'CARNES E AVES', 'Bovinos', 'PRODUÇÃO', 'Bovinos'])
    expect(options.filter((option) => option.disabled).map((option) => option.label)).toEqual(['CARNES E AVES', 'PRODUÇÃO'])
    wrapper.unmount()
  })

  it('emits the category id without the group that frames it', async () => {
    // Inventory 49 · case 16 (D11)
    const wrapper = mount(InventoryFilters, {
      props: {
        searchText: '',
        categoryId: null,
        status: 'all',
        level: null,
        groupIds: [GROUP_A, GROUP_B],
        categories: [
          { groupId: GROUP_A, groupName: 'Carnes e Aves', categories: [{ id: ITEM.category!.id, name: 'Bovinos' }] },
          { groupId: GROUP_B, groupName: 'Produção', categories: [{ id: ITEM.category!.id, name: 'Bovinos' }] },
        ],
      },
    })
    const select = wrapper.findAllComponents({ name: 'BaseSelect' })[0]!
    const second = (select.props('options') as { value: string | null }[])[4]!.value

    select.vm.$emit('update:modelValue', second)

    expect(wrapper.emitted('update:categoryId')).toEqual([[ITEM.category!.id]])
    wrapper.unmount()
  })

  function mountFilters() {
    return mount(InventoryFilters, {
      props: {
        searchText: '',
        categoryId: null,
        status: 'all',
        level: null,
        categories: [SECTION(ITEM.category!.id, 'Carnes')],
      },
      attachTo: document.body,
    })
  }

  it('highlights the selects in use instead of a badge', async () => {
    // Revision 3: no "Filtro ativo"; the chosen filters stand out, the search does not
    const wrapper = mount(InventoryFilters, {
      props: { searchText: 'milho', categoryId: null, status: 'all', level: null, categories: [] },
    })
    const highlighted = () => wrapper.findAllComponents({ name: 'BaseSelect' }).map((select) => select.props('highlighted'))

    expect(wrapper.text()).not.toContain('Filtro ativo')
    expect(highlighted()).toEqual([false, false, false, false])
    await wrapper.setProps({ categoryId: ITEM.category!.id, status: 'inactive', level: 'low', resale: 'sim' })
    expect(highlighted()).toEqual([true, true, true, true])
    wrapper.unmount()
  })

  it('offers the select options, without the count', () => {
    // case 35 (UI 15 D5: "Exibindo N insumos" moved to the footer of the table)
    const one = mountFilters()
    expect(one.find('[data-part="count"]').exists()).toBe(false)
    expect(one.get('input').attributes('placeholder')).toBe('Buscar por nome ou SKU...')
    const selects = one.findAllComponents({ name: 'BaseSelect' })
    expect(selects.map((select) => select.props('label'))).toEqual([
      'Filtrar por categoria',
      'Filtrar por nível',
      'Filtrar por revenda',
      'Filtrar por status',
    ])
    expect(selects[0]!.props('options').map((option: { label: string }) => option.label)).toEqual([
      'Todas as categorias',
      'Carnes',
    ])
    expect(selects[3]!.props('options').map((option: { label: string }) => option.label)).toEqual(['Todos os status', 'Ativos', 'Inativos'])
    // Inventory 25 §3
    expect(selects[2]!.props('options').map((option: { label: string }) => option.label)).toEqual([
      'Revenda e demais',
      'Só revenda',
      'Sem revenda',
    ])
    expect(selects[1]!.props('options').map((option: { label: string }) => option.label)).toEqual([
      'Todos os níveis',
      'Abaixo do mínimo',
      'Limites pendentes',
      'Sem estoque',
      'Crítico',
      'Baixo',
      'Ideal',
      'Excesso',
    ])
    one.unmount()
  })
})

describe('InventoryKindSelector (Inventory 13)', () => {
  it('offers the three kinds, "Todos" checked without a kind', async () => {
    // case 10
    const wrapper = mount(InventoryKindSelector, { props: { modelValue: null } })

    const radios = wrapper.findAll('[role="radio"]')
    expect(radios.map((radio) => radio.text())).toEqual(['Todos', 'Comprados', 'Produzidos'])
    expect(radios[0]!.attributes('aria-checked')).toBe('true')

    await radios[2]!.trigger('click')
    expect(wrapper.emitted('update:modelValue')).toEqual([['semi_prepared']])
  })

  it('marks the chosen kind with the light brand background and border', () => {
    // Manual test 2026-10-26, item 2
    const wrapper = mount(InventoryKindSelector, { props: { modelValue: 'raw' } })

    const chosen = wrapper.findAll('[role="radio"]')[1]!
    expect(chosen.classes()).toEqual(expect.arrayContaining(['bg-primary-soft', 'border-primary']))
  })
})

describe('InventoryItemsTable with a semi-prepared item (Inventory 13)', () => {
  const SEMI: ItemListEntry = { ...ITEM, id: '11111111-1111-4111-8111-111111111111', name: 'Molho Pomodoro', kind: 'semi_prepared' }

  it('badges only the semi-prepared item', () => {
    // case 11
    const wrapper = mountTable([ITEM, SEMI])

    const rows = wrapper.findAll('tbody tr')
    expect(rows[0]!.text()).not.toContain('Produzido')
    // Only in the category column (manual test 2026-10-26, item 3)
    const [, name, , category] = rows[1]!.findAll('td')
    expect(name!.text()).not.toContain('Produzido')
    expect(category!.text()).toBe('Produzido')
    // Plain text as any category, no tag (manual test 2026-10-26, round 2)
    expect(category!.findComponent({ name: 'BaseBadge' }).exists()).toBe(false)
    expect(category!.find('svg').exists()).toBe(true)
  })

  it('explains where semi-prepared items come from when there is none', () => {
    // Inventory 13 revision 1
    const wrapper = mountTable([], { semiPreparedView: true })

    expect(wrapper.text()).toContain('Nenhum insumo produzido')
    expect(wrapper.text()).toContain('Os insumos produzidos são criados pelas produções das fichas técnicas.')
  })

  it('leaves only "Ver detalhes" in its menu', async () => {
    // case 14
    const wrapper = mountTable([SEMI])

    await wrapper.get('button[aria-label="Ações para Molho Pomodoro"]').trigger('keydown', { key: 'Enter' })
    await new Promise((resolve) => setTimeout(resolve, 0))

    expect([...document.querySelectorAll('[role="menuitem"]')].map((node) => node.textContent?.trim())).toEqual(['Ver detalhes'])
    wrapper.unmount()
  })
})

describe('resale item (Inventory 25)', () => {
  it('shows the "Revenda" badge only on the resale item', () => {
    // Inventory 25 · case 07
    const resale = { ...ITEM, id: '3fa85f64-5717-4562-b3fc-2c963f66afa7', name: 'Água mineral 500 ml', is_resale: true }
    const wrapper = mountTable([ITEM, resale])

    const rows = wrapper.findAll('tbody tr')
    expect(rows[0]!.find('[data-part="resale"]').exists()).toBe(false)
    expect(rows[1]!.get('[data-part="resale"]').text()).toBe('Revenda')
    wrapper.unmount()
  })

  function mountDetails(props: Record<string, unknown> = {}) {
    const Harness = defineComponent({
      setup() {
        const form = useItemForm({ schema: itemFormSchema, defaultValues: itemFormDefaults(), onSubmit: () => {} })
        return () => h(ItemDetailsSection, { form, serverErrors: {}, submitted: false, canManageGroups: false, ...props })
      },
    })
    return mount(Harness, { global: { stubs: { ItemGroupFields: true } } })
  }

  it('offers the resale box with its help on a raw item, and hides it on a semi-prepared one', () => {
    // Inventory 25 · case 08
    const raw = mountDetails()
    const field = raw.get('[data-field="isResale"]')
    expect(field.text()).toContain('Item de revenda')
    const hint = field.get('[data-part="hint"]')
    expect(hint.text()).toBe(RESALE_HINT)
    // Read with the box by screen readers (code review of Inventory 25)
    expect(field.get('input[type="checkbox"]').attributes('aria-describedby')).toContain(hint.attributes('id'))
    expect(field.get<HTMLInputElement>('input[type="checkbox"]').element.checked).toBe(false)
    raw.unmount()

    const semi = mountDetails({ resaleAllowed: false })
    expect(semi.find('[data-field="isResale"]').exists()).toBe(false)
    semi.unmount()
  })

  it('shows RESALE_NOT_ALLOWED under the box', () => {
    // Inventory 25 · case 08
    const wrapper = mountDetails({ serverErrors: { isResale: 'Só insumos comprados podem ser itens de revenda.' } })

    expect(wrapper.get('[data-field="isResale"] [data-part="error"]').text()).toBe('Só insumos comprados podem ser itens de revenda.')
    wrapper.unmount()
  })
})

describe('counted ago (Inventory 32)', () => {
  const daysAgo = (days: number) => {
    const at = new Date()
    at.setDate(at.getDate() - days)
    return at.toISOString()
  }

  it('writes "contado há X dias" under each balance, in the tone of its band', () => {
    // case 30
    const nine = { ...ITEM, last_counted_at: daysAgo(9) }
    const old = { ...ITEM, id: '3fa85f64-5717-4562-b3fc-2c963f66afa8', last_counted_at: daysAgo(21) }
    const fresh = { ...ITEM, id: '3fa85f64-5717-4562-b3fc-2c963f66afa9', last_counted_at: daysAgo(2) }
    const wrapper = mountTable([nine, old, fresh, { ...ITEM, id: '3fa85f64-5717-4562-b3fc-2c963f66afa0' }])

    const marks = wrapper.findAll('[data-part="counted-ago"]')
    expect(marks.map((mark) => [mark.text(), mark.attributes('data-tone')])).toEqual([
      ['contado há 9 dias', 'warning'],
      ['contado há 21 dias', 'danger'],
      ['contado há 2 dias', 'muted'],
      ['ainda não contado', 'muted'],
    ])
    expect(marks[0]!.classes()).toContain('text-amber')
    expect(marks[1]!.classes()).toContain('text-danger')
    expect(marks[0]!.find('svg').exists()).toBe(true)
    expect(marks[2]!.find('svg').exists()).toBe(false)
    wrapper.unmount()
  })

  const DETAIL = {
    id: ITEM.id,
    name: 'Peito de frango',
    sku: 'PROD-0042',
    category: ITEM.category,
    unit: 'kg',
    base_unit: 'g',
    stock: '19.000',
    min_stock: '5.000',
    max_stock: null,
    stock_level: 'ideal',
    average_cost: '20.0000',
    stock_value: '380.00',
    last_purchase_cost: null,
    is_active: true,
    kind: 'raw',
    correction_factor: '1.00',
    is_resale: false,
    last_counted_at: daysAgo(2),
  }
  const mountSummary = (showCosts = true) => mount(ItemSummaryCards, { props: { item: DETAIL as never, showCosts } })

  it('captions the three cards; the cook sees the balance with its caption', () => {
    // case 36
    const admin = mountSummary()
    expect(admin.get('li [data-part="counted-ago"]').text()).toBe('contado há 2 dias')
    // Inside the balance card, as the I02 (shared questions of the count series, 2026-12-04)
    expect(admin.find('li [data-part="caption"] [data-part="counted-ago"]').exists()).toBe(true)
    expect(admin.text()).toContain('média das entradas')
    expect(admin.text()).toContain('saldo × custo médio')
    const cook = mountSummary(false)
    expect(cook.findAll('li')).toHaveLength(1)
    expect(cook.get('[data-part="counted-ago"]').text()).toBe('contado há 2 dias')
    expect(cook.text()).not.toContain('média das entradas')
  })
})
