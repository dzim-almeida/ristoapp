import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'
import { defineComponent, h, nextTick, ref, unref, type MaybeRef } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { useRecipeForm } from '../composables/useRecipeForm'
import { recipeFormDefaults, recipeFormSchema } from '../schemas/recipe-form.schema'
import type {
  CompositionLineValues,
  FinalDishFinancials as FinalDishFinancialsValues,
  RecipeCategory,
  RecipeFormValues,
  RecipeListItem,
  RecipesSummary,
  SubRecipeFinancials as SubRecipeFinancialsValues,
} from '../types'
import FinalDishFinancials from './FinalDishFinancials.vue'
import MarginBar from './MarginBar.vue'
import RecipeCategoriesTable from './RecipeCategoriesTable.vue'
import RecipeCompositionSection from './RecipeCompositionSection.vue'
import RecipeDataSection from './RecipeDataSection.vue'
import RecipeStepsSection from './RecipeStepsSection.vue'
import SemiPreparedStockSection from './SemiPreparedStockSection.vue'
import SubRecipeFinancials from './SubRecipeFinancials.vue'
import RecipesSummaryCards from './RecipesSummaryCards.vue'
import RecipesTable from './RecipesTable.vue'

const CATEGORY: RecipeCategory = {
  id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e',
  name: 'Massas',
  is_active: true,
  recipe_count: 4,
  groups: ['dish'],
  created_at: '2026-10-21T15:00:00Z',
  updated_at: '2026-10-21T15:00:00Z',
}

function mountTable(categories: RecipeCategory[], props: Record<string, unknown> = {}) {
  return mount(
    { render: () => h(BaseTooltipProvider, () => h(RecipeCategoriesTable, { group: 'dish', categories, ...props })) },
    { attachTo: document.body },
  )
}

async function openMenu(wrapper: ReturnType<typeof mountTable>, name: string): Promise<string[]> {
  await wrapper.get(`button[aria-label="Ações para ${name}"]`).trigger('keydown', { key: 'Enter' })
  await new Promise((resolve) => setTimeout(resolve, 0))
  return [...document.querySelectorAll('[role="menuitem"]')].map((item) => item.textContent?.trim() ?? '')
}

describe('RecipeCategoriesTable', () => {
  it('counts the recipes in the "Fichas" column and mutes an inactive row', () => {
    // case 06
    const inactive = { ...CATEGORY, id: '11111111-1111-4111-8111-111111111111', name: 'Bebidas', is_active: false, recipe_count: 0 }
    const wrapper = mountTable([CATEGORY, inactive])

    expect(wrapper.findAll('th').map((cell) => cell.text())).toContain('Fichas')
    const [active, muted] = wrapper.findAll('tbody tr')
    expect(active!.findAll('td').map((cell) => cell.text()).slice(0, 3)).toEqual(['Massas', '4', '21/10/2026'])
    expect(muted!.text()).toContain('Inativa')
    expect(muted!.classes().join(' ')).toMatch(/muted|opacity|text-text-muted/)
    wrapper.unmount()
  })

  it.each([
    [true, ['Renomear', 'Inativar', 'Tirar do grupo', 'Excluir']],
    [false, ['Renomear', 'Reativar', 'Tirar do grupo', 'Excluir']],
  ])('offers the actions of a category (active: %s)', async (isActive, actions) => {
    // case 07
    const wrapper = mountTable([{ ...CATEGORY, is_active: isActive }])

    expect(await openMenu(wrapper, 'Massas')).toEqual(actions)
    wrapper.unmount()
  })

  it('says under the name that the category is also in the other group', () => {
    // Tech-spec 21 case 14
    const both = { ...CATEGORY, groups: ['dish', 'production'] as RecipeCategory['groups'] }
    const wrapper = mountTable([both, { ...CATEGORY, id: '22222222-2222-4222-8222-222222222222', name: 'Sopas' }])
    const [first, second] = wrapper.findAll('tbody tr')
    expect(first!.text()).toContain('Também em Preparos')
    expect(second!.text()).not.toContain('Também em')
    wrapper.unmount()

    const production = mountTable([{ ...both }], { group: 'production' })
    expect(production.text()).toContain('Também em Pratos')
    production.unmount()
  })

  it('offers the suggested categories only to a company with none in any group', () => {
    const wrapper = mountTable([], { canSuggest: true })

    expect(wrapper.text()).toContain('Nenhuma categoria cadastrada.')
    expect(wrapper.text()).toContain('Usar categorias sugeridas')
    wrapper.unmount()
  })

  it('shows the empty state of the tab when the group has none but the company has', () => {
    // Tech-spec 21 case 15
    const wrapper = mountTable([], { group: 'production' })

    expect(wrapper.text()).toContain('Nenhuma categoria em Preparos')
    expect(wrapper.text()).toContain('Crie uma categoria ou vincule uma existente.')
    expect(wrapper.text()).not.toContain('Usar categorias sugeridas')
    expect(wrapper.text()).toContain('Nova Categoria')
    wrapper.unmount()
  })

  it('has no "Nova Categoria" in the empty state of a full group', () => {
    const wrapper = mountTable([], { limitReached: true })

    expect(wrapper.text()).toContain('Nenhuma categoria em Pratos')
    expect(wrapper.text()).not.toContain('Nova Categoria')
    wrapper.unmount()
  })

  it('offers the suggested categories when there is none', () => {
    const wrapper = mountTable([], { canSuggest: true })

    expect(wrapper.text()).toContain('Nenhuma categoria cadastrada.')
    expect(wrapper.text()).toContain('Usar categorias sugeridas')
    wrapper.unmount()
  })
})

// --- dashboard (Tech-spec 06) ------------------------------------------------------------------

const router = createRouter({
  history: createMemoryHistory(),
  routes: [
    { path: '/', component: { render: () => null } },
    { path: '/fichas-tecnicas/:recipeId', name: 'ficha-tecnica', component: { render: () => null } },
    { path: '/fichas-tecnicas/:recipeId/editar', name: 'ficha-tecnica-editar', component: { render: () => null } },
    { path: '/fichas-tecnicas/nova', name: 'ficha-tecnica-nova', component: { render: () => null } },
  ],
})

function recipe(overrides: Partial<RecipeListItem> = {}): RecipeListItem {
  return {
    id: crypto.randomUUID(),
    code: 'REC-001',
    name: 'Pizza Margherita',
    recipe_type: 'final_dish',
    category: { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e', name: 'Massas', is_active: true },
    is_active: true,
    cost_per_portion: '26.80',
    menu_price: '89.00',
    cmv_percent: '30.1',
    health: 'balanced',
    missing_cost: false,
    has_shelf_life: null,
    consolidated_cost: '32.30',
    yield_quantity: '1.000',
    yield_unit: 'un',
    cost_per_unit: null,
    shelf_lives: null,
    ...overrides,
  }
}

function mountRecipes(recipes: RecipeListItem[], props: Record<string, unknown> = {}) {
  return mount(
    { render: () => h(BaseTooltipProvider, () => h(RecipesTable, { recipes, showValues: true, canEdit: true, ...props })) },
    { attachTo: document.body, global: { plugins: [router] } },
  )
}

const cell = (row: ReturnType<ReturnType<typeof mountRecipes>['get']>, part: string) => row.get(`[data-part="${part}"]`)

/** A preparation of R$ 35,50 that yields 2,5 kg. */
function preparation(overrides: Partial<RecipeListItem> = {}): RecipeListItem {
  return recipe({
    code: 'REC-002',
    name: 'Molho de Tomate',
    recipe_type: 'sub_recipe',
    menu_price: null,
    cmv_percent: null,
    health: null,
    has_shelf_life: true,
    consolidated_cost: '35.50',
    yield_quantity: '2.500',
    yield_unit: 'kg',
    cost_per_unit: '14.2000',
    shelf_lives: [{ name: 'Refrigerado', shelf_life: { value: 3, unit: 'days', hours: 72 } }],
    ...overrides,
  })
}

const headersOf = (wrapper: ReturnType<typeof mountRecipes>) => wrapper.findAll('th').map((th) => th.text())
const badgeOf = (row: ReturnType<ReturnType<typeof mountRecipes>['get']>, part: string) => row.get(`[data-part="${part}"] > span`)

describe('RecipesTable', () => {
  it('has the columns of each tab, in order (Tech-spec 36 · case 1)', () => {
    const dishes = mountRecipes([recipe()], { type: 'final_dish' })
    expect(headersOf(dishes)).toEqual([
      'Ficha técnica',
      'Categoria',
      'Custo do prato (CMV)',
      'Preço de venda',
      'CMV %',
      'Saúde',
      'Situação',
      'Ações',
    ])
    dishes.unmount()

    const preparations = mountRecipes([preparation()], { type: 'sub_recipe' })
    expect(headersOf(preparations)).toEqual([
      'Ficha técnica',
      'Categoria',
      'Custo total',
      'Rendimento',
      'Custo por unidade',
      'Validade',
      'Situação',
      'Ações',
    ])
    preparations.unmount()
  })

  it('has no value columns for the cook (case 1)', () => {
    const cook = { showValues: false, canEdit: false }
    const dishes = mountRecipes([recipe({ cost_per_portion: null, menu_price: null, cmv_percent: null, health: null })], { ...cook, type: 'final_dish' })
    expect(headersOf(dishes)).toEqual(['Ficha técnica', 'Categoria', 'Situação', 'Ações'])
    dishes.unmount()

    const preparations = mountRecipes([preparation({ cost_per_portion: null, consolidated_cost: null, cost_per_unit: null })], { ...cook, type: 'sub_recipe' })
    expect(headersOf(preparations)).toEqual(['Ficha técnica', 'Categoria', 'Rendimento', 'Validade', 'Situação', 'Ações'])
    expect(preparations.text()).not.toContain('R$')
    preparations.unmount()
  })

  it('shows the cost of the whole preparation, its yield and the cost per unit (case 2)', () => {
    const wrapper = mountRecipes([preparation()], { type: 'sub_recipe' })

    const row = wrapper.get('tbody tr')
    expect(cell(row, 'total').text()).toBe('R$ 35,50')
    expect(cell(row, 'yield').text()).toBe('2,5 kg')
    expect(cell(row, 'unitCost').text()).toBe('R$ 14,20 / kg')
    wrapper.unmount()
  })

  it('never judges a dish with an ingredient without cost (case 3)', () => {
    const wrapper = mountRecipes([recipe({ missing_cost: true, cmv_percent: null, health: null })], { type: 'final_dish' })

    const row = wrapper.get('tbody tr')
    expect(cell(row, 'cmv').text()).toBe('—')
    expect(badgeOf(row, 'health').text()).toBe('Custo incompleto')
    expect(badgeOf(row, 'health').classes()).toContain('text-amber')
    expect(cell(row, 'cost').text()).toContain('R$ 26,80')
    expect(cell(row, 'cost').get('[data-part="missing-cost"]').text()).toBe('Algum insumo está sem custo: o valor real é maior.')
    wrapper.unmount()
  })

  it('warns about the partial cost of a preparation in both costs', () => {
    const wrapper = mountRecipes([preparation({ missing_cost: true })], { type: 'sub_recipe' })

    const row = wrapper.get('tbody tr')
    expect(cell(row, 'total').find('[data-part="missing-cost"]').exists()).toBe(true)
    expect(cell(row, 'unitCost').find('[data-part="missing-cost"]').exists()).toBe(true)
    wrapper.unmount()
  })

  it('gives each health its own tone, the cost red only on the alert (case 4)', () => {
    const wrapper = mountRecipes(
      [
        recipe({ name: 'A', health: 'profitable', cmv_percent: '20.9' }),
        recipe({ name: 'B', health: 'balanced' }),
        recipe({ name: 'C', health: 'alert', cmv_percent: '35.6' }),
      ],
      { type: 'final_dish' },
    )

    const [profitable, balanced, alert] = wrapper.findAll('tbody tr')
    expect(badgeOf(profitable!, 'health').text()).toBe('Lucrativo')
    expect(badgeOf(profitable!, 'health').classes()).toContain('text-success-text')
    expect(cell(profitable!, 'cmv').classes()).toContain('text-success-text')
    expect(cell(profitable!, 'cost').classes()).not.toContain('text-danger')
    expect(badgeOf(balanced!, 'health').text()).toBe('Equilibrado')
    expect(badgeOf(balanced!, 'health').classes()).toContain('text-text-body')
    expect(badgeOf(alert!, 'health').text()).toBe('Alerta CMV')
    expect(cell(alert!, 'cmv').text()).toBe('35,6%')
    expect(cell(alert!, 'cmv').classes()).toContain('text-danger')
    expect(cell(alert!, 'cost').classes()).toContain('text-danger')
    wrapper.unmount()
  })

  it('keeps the health of an inactive dish in its column, without red numbers (case 5)', () => {
    const wrapper = mountRecipes([recipe({ is_active: false, health: 'alert' }), recipe({ name: 'Risoto' })], { type: 'final_dish' })

    const [inactive, active] = wrapper.findAll('tbody tr')
    expect(badgeOf(inactive!, 'status').text()).toBe('Inativa')
    expect(badgeOf(inactive!, 'health').text()).toBe('Alerta CMV')
    expect(cell(inactive!, 'cost').classes()).not.toContain('text-danger')
    expect(badgeOf(active!, 'status').text()).toBe('Ativa')
    expect(badgeOf(active!, 'status').find('[data-part="dot"]').exists()).toBe(true)
    wrapper.unmount()
  })

  it('shows the default shelf life, how many others there are, or that there is none (case 6)', () => {
    const frozen = { name: 'Congelado', shelf_life: { value: 20, unit: 'days' as const, hours: 480 } }
    const wrapper = mountRecipes(
      [
        preparation(),
        preparation({ shelf_lives: [...preparation().shelf_lives!, frozen] }),
        preparation({ shelf_lives: [], has_shelf_life: false }),
      ],
      { type: 'sub_recipe' },
    )

    const [one, two, none] = wrapper.findAll('tbody tr')
    expect(cell(one!, 'shelfLife').text()).toBe('Refrigerado\u00a0· 3 dias')
    expect(cell(two!, 'shelfLife').get('[data-part="more-shelf-lives"]').text()).toBe('+ 1')
    expect(cell(two!, 'shelfLife').attributes('title')).toBe('Congelado\u00a0· 20 dias')
    expect(cell(two!, 'shelfLife').get('.sr-only').text()).toBe('Também: Congelado\u00a0· 20 dias')
    expect(cell(none!, 'shelfLife').text()).toBe('Sem validade')
    // It left the side of the name
    expect(none!.findAll('td')[0]!.text()).not.toContain('Sem validade')
    wrapper.unmount()
  })

  it('cuts a long name on one line, whole in the title, with the code under it (case 7)', () => {
    const name = 'Ravioli recheado de queijo artesanal com molho de tomate italiano e manjericão fresco'
    const wrapper = mountRecipes([recipe({ name })], { type: 'final_dish' })

    const link = wrapper.get('tbody a')
    expect(link.classes()).toContain('truncate')
    expect(link.attributes('title')).toBe(name)
    expect(cell(wrapper.get('tbody tr'), 'code').text()).toBe('REC-001')
    wrapper.unmount()
  })

  it('tells an inactive category in its title', () => {
    const wrapper = mountRecipes([recipe({ category: { ...recipe().category, is_active: false } })], { type: 'final_dish' })

    expect(cell(wrapper.get('tbody tr'), 'category').attributes('title')).toBe('Massas (categoria inativa)')
    wrapper.unmount()
  })

  it('shows the load error inside the table and asks again (case 9)', async () => {
    const onRetry = vi.fn()
    const wrapper = mountRecipes([], { type: 'final_dish', error: 'Sem conexão.', onRetry })

    expect(wrapper.text()).toContain('Não foi possível carregar as fichas técnicas')
    expect(wrapper.text()).toContain('Sem conexão.')
    expect(wrapper.text()).not.toContain('Nenhum prato cadastrado')
    await wrapper.findAll('button').find((button) => button.text() === 'Tentar novamente')!.trigger('click')
    expect(onRetry).toHaveBeenCalledOnce()
    wrapper.unmount()
  })

  it('turns the rows into cards on a phone, with everything the table shows (case 10)', () => {
    const wrapper = mountRecipes([recipe()], { type: 'final_dish', phone: true })

    expect(wrapper.find('table').exists()).toBe(false)
    const card = wrapper.get('[data-part="card"]')
    expect(card.find('button[aria-label="Ações para Pizza Margherita"]').exists()).toBe(true)
    expect(card.get('a').attributes('href')).toMatch(/^\/fichas-tecnicas\//)
    for (const text of ['REC-001', 'Massas', 'Equilibrado', 'Ativa', 'R$ 26,80', 'R$ 89,00', '30,1%']) expect(card.text()).toContain(text)
    expect(card.findAll('dt').map((label) => label.text())).toEqual(['Custo do prato (CMV)', 'Preço de venda', 'CMV %'])
    wrapper.unmount()

    const preparations = mountRecipes([preparation()], { type: 'sub_recipe', phone: true })
    expect(preparations.findAll('dt').map((label) => label.text())).toEqual(['Custo total', 'Rendimento', 'Custo por unidade', 'Validade'])
    preparations.unmount()
  })

  it('has its own columns on the device, with the type and no money (case 13)', () => {
    const wrapper = mountRecipes([preparation({ consolidated_cost: null, cost_per_unit: null }), recipe({ cost_per_portion: null, menu_price: null, cmv_percent: null, health: null })], {
      type: null,
      showValues: false,
      canEdit: false,
    })

    expect(headersOf(wrapper)).toEqual(['Ficha técnica', 'Categoria', 'Tipo', 'Rendimento', 'Validade', 'Situação', 'Ações'])
    const [sub, dish] = wrapper.findAll('tbody tr')
    expect(cell(sub!, 'type').text()).toBe('Preparo')
    expect(cell(dish!, 'type').text()).toBe('Prato')
    expect(cell(dish!, 'shelfLife').text()).toBe('—')
    expect(wrapper.text()).not.toContain('R$')
    wrapper.unmount()
  })

  // Manual test 2026-10-26, item 4; Tech-spec 38 · cases 7 and 11
  it.each([
    ['admin', { canEdit: true, canDelete: true }, ['Ver detalhes', 'Editar', 'Duplicar', 'Inativar', 'Excluir']],
    ['stockist', { canEdit: true, canDelete: false }, ['Ver detalhes', 'Editar', 'Duplicar', 'Inativar']],
    ['cook', { canEdit: false, canDelete: false }, ['Ver detalhes']],
  ])('offers in the row menu what the %s may do', async (_role, props, expected) => {
    const wrapper = mountRecipes([recipe({ name: 'Pizza' })], props)

    await wrapper.get('button[aria-label="Ações para Pizza"]').trigger('keydown', { key: 'Enter' })
    await new Promise((resolve) => setTimeout(resolve, 0))

    expect([...document.querySelectorAll('[role="menuitem"]')].map((item) => item.textContent?.trim())).toEqual(expected)
    wrapper.unmount()
  })
})

describe('RecipesSummaryCards', () => {
  const SUMMARY: RecipesSummary = {
    total_recipes: 38,
    average_cmv_percent: '28.4',
    average_profit: '41.20',
    without_shelf_life: null,
    incomplete_cost: 0,
    counts: { final_dish: 38, sub_recipe: 12 },
  }
  const PRODUCTION: RecipesSummary = {
    total_recipes: 12,
    average_cmv_percent: null,
    average_profit: null,
    without_shelf_life: 3,
    incomplete_cost: 0,
    counts: { final_dish: 38, sub_recipe: 12 },
  }
  const mountCards = (props: Record<string, unknown>) =>
    mount(RecipesSummaryCards, {
      props: { summary: SUMMARY, loading: false, error: false, showValues: true, type: 'final_dish', ...props },
    })
  const captionsOf = (wrapper: ReturnType<typeof mountCards>) => wrapper.findAll('[data-part="caption"]').map((caption) => caption.text())

  it('says the values are averages (Tech-spec 36 · case 11)', () => {
    const wrapper = mountCards({})

    expect(wrapper.findAll('dt').map((label) => label.text())).toEqual(['Total de pratos', 'CMV médio dos pratos', 'Lucro médio por prato'])
    expect(wrapper.text()).toContain('28,4%')
    expect(wrapper.text()).toContain('R$ 41,20')
    expect(wrapper.text()).not.toContain('porção')
  })

  it('tells how many dishes stayed out of the averages (case 11)', () => {
    expect(captionsOf(mountCards({}))).toEqual([])
    expect(captionsOf(mountCards({ summary: { ...SUMMARY, incomplete_cost: 1 } }))).toEqual(
      Array(2).fill('1 ficha com custo incompleto ficou fora'),
    )
    expect(captionsOf(mountCards({ summary: { ...SUMMARY, incomplete_cost: 3 } }))).toEqual(
      Array(2).fill('3 fichas com custo incompleto ficaram fora'),
    )
  })

  it('tells how many preparations have an incomplete cost, never to the cook (case 11)', () => {
    const summary = { ...PRODUCTION, incomplete_cost: 3 }
    expect(captionsOf(mountCards({ summary, type: 'sub_recipe' }))).toEqual(['3 com custo incompleto', 'Não podem ser produzidos'])
    expect(captionsOf(mountCards({ summary: { ...summary, incomplete_cost: null }, type: 'sub_recipe', showValues: false }))).toEqual([
      'Não podem ser produzidos',
    ])
  })

  it('shows only the total to the cook', () => {
    // case 09
    const wrapper = mountCards({
      summary: { ...SUMMARY, average_cmv_percent: null, average_profit: null, incomplete_cost: null },
      showValues: false,
    })

    expect(wrapper.findAll('li')).toHaveLength(1)
    expect(wrapper.text()).toContain('Total de pratos')
    expect(captionsOf(wrapper)).toEqual([])
  })

  it('shows the total of preparations and the ones without shelf life on the production tab', () => {
    // Tech-spec 21 case 8
    const wrapper = mountCards({ summary: PRODUCTION, type: 'sub_recipe' })

    expect(wrapper.findAll('dt').map((label) => label.text())).toEqual(['Total de preparos', 'Sem validade'])
    expect(wrapper.text()).toContain('Não podem ser produzidos')
    expect(wrapper.text()).toContain('3')
  })

  it('shows the same two cards to the cook on the production tab: none of them is a cost', () => {
    expect(mountCards({ summary: PRODUCTION, type: 'sub_recipe', showValues: false }).findAll('li')).toHaveLength(2)
  })

  it('shows dashes when the summary failed', () => {
    const wrapper = mountCards({ summary: null, error: true, type: 'sub_recipe' })

    expect(wrapper.findAll('dd').map((value) => value.text())).toEqual(['—', '—'])
  })
})

// --- recipe form (Tech-spec 07) ----------------------------------------------------------------

function compositionLine(overrides: Partial<CompositionLineValues> = {}): CompositionLineValues {
  return {
    itemId: '3fa85f64-5717-4562-b3fc-2c963f66afa6',
    itemName: 'Molho Pomodoro',
    itemUnit: 'kg',
    kind: 'raw',
    subRecipeId: null,
    isActive: true,
    unit: 'kg',
    gross: '0.120',
    net: '0.120',
    factor: '1.00',
    lastEdited: 'factor',
    ...overrides,
  }
}

const MOLHO_ID = '11111111-1111-4111-8111-111111111111'

/** The section with a router: the names of the ingredients are links. */
function mountComposition(items: MaybeRef<CompositionLineValues[]>, props: Record<string, unknown> = {}) {
  const page = { render: () => null }
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', name: 'start', component: page },
      { path: '/fichas-tecnicas/:recipeId', name: 'ficha-tecnica', component: page },
      { path: '/estoque/insumos/:itemId', name: 'estoque-insumo', component: page },
    ],
  })
  return mount(
    { render: () => h(BaseTooltipProvider, () => h(RecipeCompositionSection, { items: unref(items), ...props })) },
    { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
}

describe('RecipeCompositionSection', () => {
  const ITEM = compositionLine().itemId

  it('describes the composition of both types, never as a dish (Tech-spec 35 · case 3)', () => {
    const wrapper = mountComposition([])

    expect(wrapper.text()).toContain('Insumos e preparos usados nesta ficha.')
    expect(wrapper.text()).toContain('Nenhum insumo na composição.')
    expect(wrapper.find('[data-part="composition-total"]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('draws the link between the net quantity and the factor, which changes nothing', async () => {
    // Tech-spec 14 · cases 4 and 5
    const wrapper = mountComposition([compositionLine()])

    const link = wrapper.get('[data-part="net-factor-link"][role="img"]')
    expect(link.attributes('aria-label')).toBe(
      'Quantidade líquida e fator de correção se calculam um pelo outro: preencha um e o outro se ajusta.',
    )
    await link.trigger('click')
    expect(wrapper.getComponent(RecipeCompositionSection).emitted('update:items')).toBeUndefined()
    wrapper.unmount()
  })

  it('tells an inactive semi-prepared item in the detail line, without a stock level (Tech-spec 37 · case 7)', () => {
    const wrapper = mountComposition([compositionLine({ kind: 'semi_prepared', isActive: false })])

    const detail = wrapper.get('[data-part="line-detail"]').text()
    expect(detail).toContain('Preparo')
    expect(detail).toContain('Insumo inativo')
    expect(wrapper.text()).not.toMatch(/Estoque|Sem estoque/)
    wrapper.unmount()
  })

  it('writes the units in one way (case 7)', async () => {
    const editing = mountComposition([compositionLine()])
    await flushPromises()
    expect(editing.get('button[aria-label="Unidade de Molho Pomodoro"]').text()).toBe('kg')
    editing.unmount()
  })

  it('shows the cost of the line, warns about a missing one and repeats the total of the API (case 6)', () => {
    const costs = { [ITEM]: { cost: '1.48', missingCost: true, subRecipeId: null } }
    const wrapper = mountComposition([compositionLine()], { costs, ingredientsCost: '7.73' })

    expect(wrapper.get('[data-part="line-cost"]').text()).toBe('R$ 1,48')
    expect(wrapper.get('[data-part="line-detail"]').text()).toContain('Sem custo registrado')
    const total = wrapper.get('[data-part="composition-total"]')
    expect(total.text()).toContain('Custo dos insumos')
    expect(total.text()).toContain('R$ 7,73')
    expect(total.find('[data-part="missing-cost"]').exists()).toBe(true)
    wrapper.unmount()
  })

  it('opens the ingredient in a new tab: the recipe of a preparation, the item of a bought one (case 9)', () => {
    const saved = compositionLine({ itemId: 'a', itemName: 'Molho', kind: 'semi_prepared', subRecipeId: MOLHO_ID })
    const added = compositionLine({ itemId: 'b', itemName: 'Massa', kind: 'semi_prepared' })
    const bought = compositionLine({ itemId: 'c', itemName: 'Farinha' })
    const links = (costs = {}) => {
      const wrapper = mountComposition([saved, added, bought], { costs })
      const found = wrapper.findAll('tbody a').map((link) => [link.text(), link.attributes('href'), link.attributes('target')])
      wrapper.unmount()
      return found
    }

    expect(links()).toEqual([
      ['Molho (abre em nova aba)', `/fichas-tecnicas/${MOLHO_ID}`, '_blank'],
      ['Farinha (abre em nova aba)', '/estoque/insumos/c', '_blank'],
    ])
    // The preview answers the recipe of the new preparation
    const preview = { b: { cost: '1.00', missingCost: false, subRecipeId: '22222222-2222-4222-8222-222222222222' } }
    expect(links(preview)[1]).toEqual(['Massa (abre em nova aba)', '/fichas-tecnicas/22222222-2222-4222-8222-222222222222', '_blank'])
  })

  it('shows the message under its own line', () => {
    const items = [compositionLine({ itemId: 'a', itemName: 'Sal' }), compositionLine({ itemId: 'b', itemName: 'Ovo' })]
    const wrapper = mountComposition(items, { rowErrors: { 1: 'Informe a quantidade bruta.' } })

    const rows = wrapper.findAll('tbody tr')
    expect(rows).toHaveLength(3)
    expect(rows[1]!.text()).toContain('Ovo')
    expect(rows[2]!.text()).toBe('Informe a quantidade bruta.')
    wrapper.unmount()
  })

  it('derives the factor when the net is typed', async () => {
    const wrapper = mountComposition([compositionLine({ gross: '0.080', net: null })])

    const net = wrapper.get('input[name="items[0].net"]')
    await net.trigger('focus')
    ;(net.element as HTMLInputElement).value = '0,070'
    await net.trigger('input')
    await new Promise((resolve) => setTimeout(resolve, 0))

    const updates = wrapper.getComponent(RecipeCompositionSection).emitted('update:items') as [CompositionLineValues[]][]
    expect(updates.at(-1)![0][0]).toMatchObject({ net: '0.070', factor: '1.14', lastEdited: 'net' })
    wrapper.unmount()
  })

  it('focuses the gross of the line just added', async () => {
    // Found in the end-to-end check: the focus went to a line that did not exist
    const items = ref<CompositionLineValues[]>([compositionLine()])
    const wrapper = mountComposition(items, { 'onUpdate:items': (next: CompositionLineValues[]) => (items.value = next) })
    await wrapper.findAll('button').find((button) => button.text() === 'Adicionar insumo')!.trigger('click')

    wrapper.findComponent({ name: 'RecipeItemPicker' }).vm.$emit('pick', {
      id: '65fe7946-bb26-4a36-9c59-322acdeb072b',
      name: 'Cebola Roxa',
      category: { name: 'Hortifrúti' },
      unit: 'kg',
      kind: 'raw',
      correction_factor: '1.17',
      stock_level: 'ideal',
      is_active: true,
    })
    await flushPromises()

    expect(document.activeElement?.getAttribute('name')).toBe('items[1].gross')
    wrapper.unmount()
  })
})

describe('MarginBar', () => {
  /** The pizza of Tech-spec 02 §10: price 42,00, ingredients 8,47, total 14,97, profit 27,03. */
  const PIZZA: FinalDishFinancialsValues = {
    ingredients_cost: '8.47',
    cost_per_portion: '8.47',
    labor_cost: '3.50',
    additional_costs: '1.80',
    other_fees: '1.20',
    consolidated_cost: '14.97',
    consolidated_cost_per_portion: '14.97',
    markup: '2.80',
    suggested_price: '41.92',
    menu_price: '42.00',
    profit: '27.03',
    margin_percent: '64.4',
    margin_band: 'target',
    cmv_percent: '20.2',
    health: 'profitable',
  }

  it('names the section by what the bar shows', () => {
    // Manual test 2026-10-26, round 3: the bar is the split of the price, the margin is one part of it
    const wrapper = mount(MarginBar, { props: { financials: PIZZA } })

    const section = wrapper.get('section')
    const heading = section.get('h3')
    expect(heading.text()).toBe('Composição do Preço de Venda')
    expect(section.attributes('aria-labelledby')).toBe(heading.attributes('id'))
    expect(wrapper.get('[role="img"]').attributes('aria-label')).toBe('CMV 20,2%, Outros custos 15,4%, Lucro 64,4%')
    expect(wrapper.get('[data-part="margin-label"]').text()).toBe('Margem de lucro')
    // Tech-spec 14 · the scale of the review (image 4): three bands, the reached one in bold
    const bands = wrapper.get('[data-part="margin-bands"]').findAll('li')
    expect(bands.map((band) => band.text())).toEqual(['Crítico < 20%', 'Regular 20–40%', 'Meta > 40%'])
    expect(bands.map((band) => band.classes().includes('font-bold'))).toEqual([false, false, true])
  })

  it('splits the price into CMV, other costs and profit', () => {
    // Manual test 2026-10-26, item 9
    const wrapper = mount(MarginBar, { props: { financials: PIZZA } })

    expect(wrapper.get('[data-part="price"]').text()).toBe('R$ 42,00')
    expect(wrapper.get('[data-part="segment-cmv"]').attributes('style')).toContain('width: 20.2%')
    expect(wrapper.get('[data-part="segment-others"]').attributes('style')).toContain('width: 15.4%')
    expect(wrapper.get('[data-part="segment-profit"]').attributes('style')).toContain('width: 64.4%')
    // Tech-spec 14: one cell per part, the amount over its share of the price
    const cell = (part: string) => wrapper.get(`[data-part="cell-${part}"]`).findAll('p').map((line) => line.text())
    expect(cell('cmv')).toEqual(['CMV', 'R$ 8,47', '20,2% do preço'])
    expect(cell('others')).toEqual(['Outros custos', 'R$ 6,50', '15,4% do preço'])
    expect(cell('profit')).toEqual(['Lucro', 'R$ 27,03', '64,4% do preço'])
  })

  it.each([
    ['66.1', 'target', '66,1%', 'Ótimo', 'Excelente margem:', 'left: 100%'],
    ['30.0', 'regular', '30,0%', 'Regular', 'Margem aceitável:', 'left: 50%'],
    ['10.0', 'critical', '10,0%', 'Crítico', 'Margem crítica:', 'left: 16.6'],
  ] as const)('reads the margin %s', (margin, band, value, label, lead, mark) => {
    // case 14
    const wrapper = mount(MarginBar, { props: { financials: { ...PIZZA, health: 'balanced', margin_percent: margin, margin_band: band } } })

    expect(wrapper.get('[data-part="margin-value"]').text()).toBe(value)
    expect(wrapper.get('[data-part="margin-band"]').text()).toBe(label)
    // The mark on a scale of 0 to 60%, held at its ends
    expect(wrapper.get('[data-part="margin-mark"]').attributes('style')).toContain(mark)
    expect(wrapper.get('[data-part="margin-message"]').text()).toContain(lead)
  })

  it('fills the bar with costs when they pass the price', () => {
    const wrapper = mount(MarginBar, {
      props: {
        financials: { ...PIZZA, menu_price: '12.00', profit: '-2.97', margin_percent: '-24.8', margin_band: 'critical', cmv_percent: '70.6' },
      },
    })

    expect(wrapper.get('[data-part="segment-profit"]').attributes('style')).toContain('width: 0%')
    expect(wrapper.get('[data-part="segment-others"]').attributes('style')).toContain('width: 29.4%')
  })

  it('reads the CMV beside the margin (Tech-spec 37 · case 4)', () => {
    const wrapper = mount(MarginBar, { props: { financials: PIZZA } })

    expect(wrapper.get('[data-part="cmv-health"]').text()).toBe('CMV 20,2% · Lucrativo')
    expect(wrapper.get('[data-part="margin-message"]').text()).toContain('Excelente margem:')
  })

  it.each([
    [
      'alert',
      'target',
      'Os insumos pesam no preço, mas os outros custos são baixos e a margem fica boa. Confira se falta lançar mão de obra ou gastos.',
    ],
    [
      'profitable',
      'critical',
      'Os insumos custam pouco, mas mão de obra e gastos consomem o lucro. Reveja esses custos ou o preço.',
    ],
  ] as const)('explains a CMV %s with a margin %s (case 4)', (health, band, phrase) => {
    const wrapper = mount(MarginBar, { props: { financials: { ...PIZZA, health, margin_band: band } } })

    expect(wrapper.get('[data-part="margin-message"]').text()).toBe(phrase)
  })

  it('asks for the costs when one is missing (case 2)', () => {
    const financials = { ...PIZZA, suggested_price: null, profit: null, margin_percent: null, margin_band: null, cmv_percent: null, health: null }
    const wrapper = mount(MarginBar, { props: { financials, incomplete: true } })

    expect(wrapper.get('[data-part="price"]').text()).toBe('R$ 42,00')
    expect(wrapper.get('[data-part="margin-value"]').text()).toBe('—')
    expect(wrapper.find('[data-part="cmv-health"]').exists()).toBe(false)
    expect(wrapper.get('[data-part="margin-message"]').text()).toBe(
      'Complete os custos para ver a composição do preço e a margem.',
    )
  })

  it('asks for the menu price without a margin', () => {
    // case 15
    const financials = { ...PIZZA, menu_price: null, margin_percent: null, margin_band: null, cmv_percent: null, profit: null }
    const wrapper = mount(MarginBar, { props: { financials } })

    expect(wrapper.get('[data-part="price"]').text()).toBe('—')
    expect(wrapper.find('[data-part="composition-legend"]').exists()).toBe(false)
    expect(wrapper.get('[data-part="margin-value"]').text()).toBe('—')
    expect(wrapper.find('[data-part="margin-mark"]').exists()).toBe(false)
    expect(wrapper.get('[data-part="margin-message"]').text()).toBe(
      'Informe o preço de venda para ver a composição do preço e a margem.',
    )
  })
})

describe('RecipeStepsSection', () => {
  it('moves a step up while organizing', async () => {
    // case 16
    const wrapper = mount(
      {
        render: () =>
          h(BaseTooltipProvider, () =>
            h(RecipeStepsSection, { steps: ['Abrir a massa', 'Montar a pizza'], prepTime: { hours: '', minutes: '' } }),
          ),
      },
      { attachTo: document.body },
    )
    const section = wrapper.getComponent(RecipeStepsSection)

    const organize = wrapper.findAll('button').find((button) => button.text() === 'Organizar passos')!
    await organize.trigger('click')
    const done = wrapper.findAll('button').find((button) => button.text() === 'Concluir')!
    expect(done.attributes('aria-pressed')).toBe('true')

    await wrapper.get('button[aria-label="Mover passo 2 para cima"]').trigger('click')

    expect(section.emitted('update:steps')).toEqual([[['Montar a pizza', 'Abrir a massa']]])
    wrapper.unmount()
  })
})

// --- sub-recipe (Tech-spec 08) -----------------------------------------------------------------

/** The Molho Pomodoro of Tech-spec 02 §10. */
const POMODORO: SubRecipeFinancialsValues = {
  ingredients_cost: '25.90',
  cost_per_portion: '2.59',
  ingredients_cost_per_unit: '10.3600',
  labor_cost: '5.00',
  losses_cost: '0.00',
  consolidated_cost: '30.90',
  cost_per_unit: '12.3600',
  cost_per_dose: '3.09',
}

/** Mounts a part of the form with a real form of the sub-recipe. */
function mountWithForm(render: (form: ReturnType<typeof useRecipeForm>) => ReturnType<typeof h>, values: Partial<RecipeFormValues> = {}) {
  let form!: ReturnType<typeof useRecipeForm>
  const wrapper = mount(
    defineComponent({
      setup() {
        form = useRecipeForm({
          schema: recipeFormSchema,
          defaultValues: { ...recipeFormDefaults('sub_recipe'), yieldQuantity: '2.500', portions: '10', ...values },
          onSubmit: () => {},
        })
        return () => h(BaseTooltipProvider, () => render(form))
      },
    }),
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  return { wrapper, form: () => form }
}

describe('SubRecipeFinancials', () => {
  const BATCH: SubRecipeFinancialsValues = {
    ...POMODORO,
    cost_per_portion: '3.05',
    consolidated_cost: '35.50',
    cost_per_unit: '14.2000',
    cost_per_dose: '3.55',
  }

  it('has the parts of the cost in one row and the results in the other (Tech-spec 37 · case 5)', () => {
    const { wrapper } = mountWithForm((form) =>
      h(SubRecipeFinancials, { form, financials: BATCH, portions: 10, serverErrors: {}, submitted: false }),
    )

    const cards = wrapper.findAll('[data-part="financial-card"]').map((card) => card.text())
    expect(cards).toHaveLength(6)
    expect(cards[0]).toContain('Custo dos insumos')
    expect(cards[1]).toContain('Mão de obra do lote (opcional)')
    expect(cards[2]).toContain('Perdas (opcional)')
    expect(cards[3]).toMatch(/Custo total.*R\$ 35,50/)
    expect(cards[4]).toMatch(/Custo por kg.*R\$ 14,20.*Lote de 2,5 kg/)
    expect(cards[5]).toMatch(/Custo por porção.*R\$ 3,55.*Insumos por porção: R\$ 3,05/)
    expect(wrapper.text()).toContain('10 porções')
    expect(wrapper.text()).not.toContain('Markup')
    wrapper.unmount()
  })

  it('tells which ingredients have no cost (case 2)', () => {
    const { wrapper } = mountWithForm((form) =>
      h(SubRecipeFinancials, { form, financials: BATCH, portions: 10, missingCosts: ['Farinha'], serverErrors: {}, submitted: false }),
    )

    expect(wrapper.get('[data-part="missing-costs"]').text()).toBe('Falta o custo de Farinha. Os valores abaixo estão menores que o real.')
    wrapper.unmount()
  })
})

describe('unit of control of a sub-recipe', () => {
  it('follows the unit in the yield, the stock and the cost per unit', async () => {
    // case 05
    const { wrapper } = mountWithForm(
      (form) =>
        h('div', [
          h(RecipeDataSection, { form, serverErrors: {}, submitted: false, canManageCategories: false }),
          h(SemiPreparedStockSection, { form, serverErrors: {}, submitted: false }),
          h(SubRecipeFinancials, { form, financials: POMODORO, portions: 10, serverErrors: {}, submitted: false }),
        ]),
      { controlUnit: 'l' },
    )
    await flushPromises()

    const suffixes = (name: string) => wrapper.get(`input[name="${name}"]`).element.parentElement!.textContent
    expect(suffixes('yieldQuantity')).toContain('L')
    // The suffix of the shared field is uppercase: here the unit keeps its spelling (Tech-spec 37 · case 7)
    for (const field of ['yieldQuantity', 'minStock']) {
      expect(wrapper.get(`[data-field="${field}"]`).classes()).toContain('[&_[data-part=suffix]]:normal-case')
    }
    expect(wrapper.get('[data-part="unit"]').classes()).toContain('normal-case')
    expect(suffixes('minStock')).toContain('L')
    expect(wrapper.text()).toContain('Custo por L')
    wrapper.unmount()
  })
})

describe('RecipeDataSection after the manual test (2026-10-26)', () => {
  it('marks the chosen type with the brand tone', async () => {
    // item 6
    const { wrapper } = mountWithForm((form) =>
      h(RecipeDataSection, { form, serverErrors: {}, submitted: false, canManageCategories: false, showType: true }),
    )
    await flushPromises()

    const chosen = wrapper.findAll('[role="radio"]').find((radio) => radio.attributes('aria-checked') === 'true')!
    expect(chosen.classes()).toContain('border-primary')
    wrapper.unmount()
  })

  it('tells the measure of each portion from the yield', async () => {
    // item 11: 2,500 L in 10 doses
    const { wrapper } = mountWithForm(
      (form) => h(RecipeDataSection, { form, serverErrors: {}, submitted: false, canManageCategories: false }),
      { controlUnit: 'l', yieldQuantity: '2.500', portions: '10' },
    )
    await flushPromises()

    expect(wrapper.get('[data-part="portion-measure"]').text()).toBe('Cada porção: 0,25 L')
    wrapper.unmount()
  })
})

describe('RecipeDataSection of a final dish (Tech-spec 14)', () => {
  const dishForm = (values: Partial<RecipeFormValues>, editing = false) =>
    mountWithForm(
      (form) => h(RecipeDataSection, { form, serverErrors: {}, submitted: false, canManageCategories: false, editing }),
      { recipeType: 'final_dish', yieldQuantity: null, portions: '1', ...values },
    )

  it('shows one dish in place of the yield fields', async () => {
    // case 1
    const { wrapper } = dishForm({})
    await flushPromises()

    expect(wrapper.find('input[name="yieldQuantity"]').exists()).toBe(false)
    const field = wrapper.get('[data-field="dishYield"]')
    expect(field.text()).toContain('Rendimento esperado')
    expect((field.get('input').element as HTMLInputElement).value).toBe('1 prato')
    expect(field.get('input').attributes('readonly')).toBeDefined()
    expect(wrapper.find('[data-part="old-dish-yield"]').exists()).toBe(false)
    expect(wrapper.find('[data-part="portion-measure"]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('has no portions field in a dish, and keeps it in a sub-recipe', async () => {
    // review of the nomenclature: a dish is only a dish
    const dish = dishForm({})
    await flushPromises()
    expect(dish.wrapper.find('[data-field="portions"]').exists()).toBe(false)
    dish.wrapper.unmount()

    const sub = mountWithForm((form) =>
      h(RecipeDataSection, { form, serverErrors: {}, submitted: false, canManageCategories: false }),
    )
    await flushPromises()
    expect(sub.wrapper.find('[data-field="portions"]').exists()).toBe(true)
    sub.wrapper.unmount()
  })

  it('keeps the yield field of a sub-recipe', async () => {
    // case 2
    const { wrapper } = mountWithForm((form) =>
      h(RecipeDataSection, { form, serverErrors: {}, submitted: false, canManageCategories: false }),
    )
    await flushPromises()

    expect(wrapper.find('input[name="yieldQuantity"]').exists()).toBe(true)
    expect(wrapper.find('[data-field="dishYield"]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('tells the old yield of a dish saved before the rule, and nothing at 1 un', async () => {
    // decision P3b
    const old = dishForm({ yieldQuantity: '0.450', yieldUnit: 'kg' }, true)
    await flushPromises()
    expect(old.wrapper.get('[data-part="old-dish-yield"]').text()).toBe(
      'Este prato foi cadastrado com rendimento de 0,45 kg. Ele não entra no custo, mas divide o consumo esperado das vendas.',
    )
    old.wrapper.unmount()

    const current = dishForm({ yieldQuantity: '1.000', yieldUnit: 'un' }, true)
    await flushPromises()
    expect(current.wrapper.find('[data-part="old-dish-yield"]').exists()).toBe(false)
    current.wrapper.unmount()
  })
})

describe('FinalDishFinancials after the manual test (2026-10-26)', () => {
  it('labels the price "Preço de venda" only', async () => {
    // item 10
    const { wrapper } = mountWithForm(
      (form) => h(FinalDishFinancials, { form, financials: null, serverErrors: {}, submitted: false }),
      { recipeType: 'final_dish' },
    )
    await flushPromises()

    const field = wrapper.get('[data-field="menuPrice"]').text()
    expect(field).toContain('Preço de venda')
    expect(field).not.toContain('salão')
    expect(field).not.toContain('Preço de venda efetivamente praticado')
    wrapper.unmount()
  })
})

describe('FinalDishFinancials (Tech-spec 37)', () => {
  const mountDish = (props: Record<string, unknown> = {}, values: Partial<RecipeFormValues> = {}) =>
    mountWithForm((form) => h(FinalDishFinancials, { form, financials: null, serverErrors: {}, submitted: false, ...props }), {
      recipeType: 'final_dish',
      ...values,
    }).wrapper

  it('shows the fees of an old recipe as a part of the total (case 1)', async () => {
    const wrapper = mountDish({ showOtherFees: true }, { otherFees: '3.00' })
    await flushPromises()

    const card = wrapper.get('[data-field="otherFees"]')
    expect(card.text()).toContain('Outros valores')
    expect(card.text()).toContain('De um cadastro antigo. Zere se não usa mais.')
    expect((card.get('input').element as HTMLInputElement).value).toBe('3,00')
    expect(wrapper.text()).toContain('Insumos + Mão de obra + Gastos + Outros valores')
    wrapper.unmount()
  })

  it('names the ingredients without cost and shows no result (cases 2 and 3)', () => {
    const financials = {
      ingredients_cost: '8.47',
      cost_per_portion: '8.47',
      labor_cost: '0.00',
      additional_costs: '0.00',
      other_fees: '0.00',
      consolidated_cost: '8.47',
      consolidated_cost_per_portion: '8.47',
      markup: '2.80',
      suggested_price: null,
      menu_price: '42.00',
      profit: null,
      margin_percent: null,
      margin_band: null,
      cmv_percent: null,
      health: null,
    }
    const wrapper = mountDish({ financials, missingCosts: ['Farinha', 'Sal', 'Ovo', 'Leite'] })

    expect(wrapper.get('[data-part="missing-costs"]').text()).toBe(
      'Falta o custo de Farinha, Sal, Ovo e mais 1. Os valores abaixo estão menores que o real, e o CMV, o preço sugerido e a margem só aparecem com todos os custos.',
    )
    expect(wrapper.get('[data-part="suggested-price"]').text()).toBe('—')
    expect(wrapper.get('[data-part="profit"]').text()).toContain('—')
    expect(wrapper.get('[data-part="margin-message"]').text()).toContain('Complete os custos')
    expect(wrapper.get('input[name="menuPrice"]').attributes('readonly')).toBeUndefined()
    wrapper.unmount()
  })
})

describe('SemiPreparedStockSection', () => {
  it('warns that the initial stock will be refused without a cost', async () => {
    // case 06
    const { wrapper } = mountWithForm((form) => h(SemiPreparedStockSection, { form, serverErrors: {}, submitted: false, consolidatedCost: '0.00' }), {
      initialStock: '5.000',
    })
    await flushPromises()

    expect(wrapper.get('[data-part="zero-cost-hint"]').text()).toBe('Os insumos ainda não têm custo: o estoque inicial será recusado.')
    wrapper.unmount()
  })
})

describe('money and optional fields (manual test 2026-10-26)', () => {
  /** The label and the "R$" at the right of a cost card, as the menu price. */
  function expectOptionalMoney(wrapper: ReturnType<typeof mountWithForm>['wrapper'], name: string, label: string): void {
    const field = wrapper.get(`[data-field="${name}"]`)
    expect(field.get('input').attributes('aria-label')).toBe(label)
    expect(field.get('[data-part="suffix"]').text()).toBe('R$')
    expect(field.text()).not.toContain('(R$)')
  }

  it('shows the costs of the final dish as optional money', async () => {
    const { wrapper } = mountWithForm(
      (form) => h(FinalDishFinancials, { form, financials: null, serverErrors: {}, submitted: false }),
      { recipeType: 'final_dish' },
    )
    await flushPromises()

    expectOptionalMoney(wrapper, 'laborCost', 'Mão de obra (opcional)')
    expectOptionalMoney(wrapper, 'additionalCosts', 'Gastos adicionais (opcional)')
    wrapper.unmount()
  })

  it('has no card of cost per portion nor of other fees in the final dish', async () => {
    // review of the nomenclature
    const { wrapper } = mountWithForm(
      (form) => h(FinalDishFinancials, { form, financials: null, serverErrors: {}, submitted: false }),
      { recipeType: 'final_dish' },
    )
    await flushPromises()

    expect(wrapper.find('[data-part="cost-per-portion"]').exists()).toBe(false)
    expect(wrapper.find('[data-field="otherFees"]').exists()).toBe(false)
    expect(wrapper.text()).not.toContain('Custo por porção')
    expect(wrapper.text()).not.toContain('Outras taxas')
    expect(wrapper.find('[data-part="consolidated-cost"]').exists()).toBe(true)
    wrapper.unmount()
  })

  it('shows the costs of the sub-recipe as optional money', async () => {
    const { wrapper } = mountWithForm(
      (form) => h(SubRecipeFinancials, { form, financials: POMODORO, portions: 10, serverErrors: {}, submitted: false }),
      { recipeType: 'sub_recipe', controlUnit: 'l' },
    )
    await flushPromises()

    expectOptionalMoney(wrapper, 'laborCost', 'Mão de obra do lote (opcional)')
    expectOptionalMoney(wrapper, 'lossesCost', 'Perdas (opcional)')
    wrapper.unmount()
  })

  it.each([
    ['final_dish', ['Recipiente de serviço (opcional)', 'Descrição (opcional)']],
    ['sub_recipe', ['Descrição (opcional)']],
  ] as const)('marks the optional data of a %s', async (recipeType, labels) => {
    const { wrapper } = mountWithForm(
      (form) => h(RecipeDataSection, { form, serverErrors: {}, submitted: false, canManageCategories: false }),
      { recipeType },
    )
    await flushPromises()

    const shown = wrapper.findAll('label').map((label) => label.text())
    for (const label of labels) expect(shown).toContain(label)
    wrapper.unmount()
  })

  it('marks the steps and the preparation time as optional', () => {
    const wrapper = mount({
      render: () => h(BaseTooltipProvider, () => h(RecipeStepsSection, { steps: [''], prepTime: { hours: '', minutes: '' } })),
    })

    expect(wrapper.get('#recipe-steps-title h2').text()).toBe('Modo de Preparo (opcional)')
    expect(wrapper.get('legend').text()).toBe('Tempo de preparo (opcional)')
    expect(wrapper.text()).toContain('Tempo de preparo (opcional):')
    wrapper.unmount()
  })

  it('marks the initial stock of the semi-prepared item as optional', async () => {
    const { wrapper } = mountWithForm((form) => h(SemiPreparedStockSection, { form, serverErrors: {}, submitted: false, consolidatedCost: '1.00' }), {
      controlUnit: 'l',
    })
    await flushPromises()

    expect(wrapper.get('[data-field="initialStock"] label').text()).toBe('Estoque inicial (opcional)')
    wrapper.unmount()
  })
})

describe('RecipeCompositionSection scroll', () => {
  it('is reached by the keyboard only while the table is wider than its area', async () => {
    // Verification of the import, finding 5. jsdom lays nothing out: the widths come from here
    const callbacks: (() => void)[] = []
    vi.stubGlobal('ResizeObserver', class {
      constructor(callback: () => void) { callbacks.push(callback) }
      observe() {}
      disconnect() {}
    })
    const wrapper = mountComposition([])
    const area = wrapper.get<HTMLElement>('div:has(> table)')
    const resize = async (scroll: number) => {
      Object.defineProperty(area.element, 'scrollWidth', { value: scroll, configurable: true })
      Object.defineProperty(area.element, 'clientWidth', { value: 300, configurable: true })
      callbacks.forEach((callback) => callback())
      await nextTick()
    }

    await resize(480)
    expect(area.attributes()).toMatchObject({ tabindex: '0', role: 'group', 'aria-label': 'Composição da ficha' })
    await resize(300)
    expect(area.attributes('tabindex')).toBeUndefined()
    expect(area.attributes('role')).toBeUndefined()
    wrapper.unmount()
    vi.unstubAllGlobals()
  })
})
