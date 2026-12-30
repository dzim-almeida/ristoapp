import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'
import { defineComponent, h, nextTick, ref } from 'vue'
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
import RecipeCompositionRow from './RecipeCompositionRow.vue'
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
    expect(first!.text()).toContain('Também em Produção')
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

    expect(wrapper.text()).toContain('Nenhuma categoria em Produção')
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

describe('RecipesTable', () => {
  it('shows "Sem validade" only on a sub-recipe without shelf life', () => {
    // Tech-spec 11 case 15
    const wrapper = mountRecipes([
      recipe({ name: 'Creme de Confeiteiro', recipe_type: 'sub_recipe', has_shelf_life: false, menu_price: null }),
      recipe({ name: 'Molho de Tomate Base', recipe_type: 'sub_recipe', has_shelf_life: true, menu_price: null }),
      recipe({ name: 'Pizza Margherita', has_shelf_life: null }),
    ])
    const rows = wrapper.findAll('tbody tr')
    expect(rows[0]!.find('[data-part="no-shelf-life"]').text()).toBe('Sem validade')
    expect(rows[1]!.find('[data-part="no-shelf-life"]').exists()).toBe(false)
    expect(rows[2]!.find('[data-part="no-shelf-life"]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('shows the health badges with their tones, the cost red only on the alert', () => {
    // case 05
    const wrapper = mountRecipes([
      recipe({ name: 'A', health: 'profitable', cmv_percent: '20.9' }),
      recipe({ name: 'B', health: 'balanced' }),
      recipe({ name: 'C', health: 'alert', cmv_percent: '35.6' }),
    ])

    const [profitable, balanced, alert] = wrapper.findAll('tbody tr')
    expect(profitable!.text()).toContain('Lucrativo')
    expect(cell(profitable!, 'cmv').classes()).toContain('text-success-text')
    expect(cell(profitable!, 'cost').classes()).not.toContain('text-danger')
    expect(balanced!.text()).toContain('Equilibrado')
    expect(cell(balanced!, 'cmv').classes()).toContain('text-text-body')
    expect(alert!.text()).toContain('Alerta CMV')
    expect(cell(alert!, 'cmv').text()).toBe('35,6%')
    expect(cell(alert!, 'cmv').classes()).toContain('text-danger')
    expect(cell(alert!, 'cost').classes()).toContain('text-danger')
    wrapper.unmount()
  })

  it('shows a sub-recipe without price and CMV, with its badge', () => {
    // case 06
    const wrapper = mountRecipes([recipe({ recipe_type: 'sub_recipe', menu_price: null, cmv_percent: null, health: null })])

    const cells = wrapper.findAll('tbody td').map((td) => td.text())
    expect(cells.slice(3, 7)).toEqual(['R$ 26,80', '—', '—', 'Produção'])
    wrapper.unmount()
  })

  it('mutes an inactive recipe, without colors, with its badge', () => {
    // case 07
    const wrapper = mountRecipes([recipe({ is_active: false, health: 'alert' })])

    const row = wrapper.get('tbody tr')
    expect(row.text()).toContain('Inativa')
    expect(row.text()).not.toContain('Alerta CMV')
    expect(cell(row, 'cost').classes()).not.toContain('text-danger')
    wrapper.unmount()
  })

  it('names the columns "Código" and "Receita"', () => {
    // review of the nomenclature
    const wrapper = mountRecipes([recipe({})])

    const headers = wrapper.findAll('th').map((th) => th.text())
    expect(headers).toContain('Código')
    expect(headers).toContain('Receita')
    expect(headers).not.toContain('Código / ID')
    expect(headers).not.toContain('Prato / Receita')
    wrapper.unmount()
  })

  it('has no value columns for the cook', () => {
    // case 08
    const wrapper = mountRecipes([recipe({ cost_per_portion: null, menu_price: null, cmv_percent: null, health: null })], {
      showValues: false,
      canEdit: false,
    })

    const headers = wrapper.findAll('th').map((th) => th.text())
    expect(headers).not.toContain('Custo porção (CMV)')
    expect(headers).not.toContain('Preço de venda')
    expect(headers).not.toContain('CMV %')
    wrapper.unmount()
  })

  it('offers "Ver detalhes" in the row menu, as the stock table', async () => {
    // Manual test 2026-10-26, item 4
    const wrapper = mountRecipes([recipe({ name: 'Pizza' })])

    await wrapper.get('button[aria-label="Ações para Pizza"]').trigger('keydown', { key: 'Enter' })
    await new Promise((resolve) => setTimeout(resolve, 0))

    expect([...document.querySelectorAll('[role="menuitem"]')].map((item) => item.textContent?.trim())).toEqual(['Ver detalhes', 'Inativar'])
    wrapper.unmount()
  })

  it('warns about an ingredient without cost', () => {
    const wrapper = mountRecipes([recipe({ missing_cost: true })])

    expect(wrapper.get('[data-part="missing-cost"]').text()).toBe('Algum ingrediente está sem custo.')
    wrapper.unmount()
  })
})

describe('RecipesSummaryCards', () => {
  const SUMMARY: RecipesSummary = {
    total_recipes: 38,
    average_cmv_percent: '28.4',
    average_profit: '41.20',
    without_shelf_life: null,
    counts: { final_dish: 38, sub_recipe: 12 },
  }
  const PRODUCTION: RecipesSummary = {
    total_recipes: 12,
    average_cmv_percent: null,
    average_profit: null,
    without_shelf_life: 3,
    counts: { final_dish: 38, sub_recipe: 12 },
  }

  it('shows the three cards with the values of the Figma', () => {
    const wrapper = mount(RecipesSummaryCards, {
      props: { summary: SUMMARY, loading: false, error: false, showValues: true, type: 'final_dish' },
    })

    expect(wrapper.findAll('li')).toHaveLength(3)
    expect(wrapper.text()).toContain('28,4%')
    expect(wrapper.text()).toContain('R$ 41,20')
    expect(wrapper.text()).toContain('/ porção, em média')
    // Tech-spec 12 · cases 1 and 2: the names after the review
    const labels = wrapper.findAll('dt').map((label) => label.text())
    expect(labels).toEqual(['Total de pratos', 'CMV do cardápio', 'Lucro líquido unitário'])
  })

  it('shows only the total to the cook', () => {
    // case 09
    const wrapper = mount(RecipesSummaryCards, {
      props: {
        summary: { ...SUMMARY, average_cmv_percent: null, average_profit: null },
        loading: false,
        error: false,
        showValues: false,
        type: 'final_dish',
      },
    })

    expect(wrapper.findAll('li')).toHaveLength(1)
    expect(wrapper.text()).toContain('Total de pratos')
  })

  it('shows the total of preparations and the ones without shelf life on the production tab', () => {
    // Tech-spec 21 case 8
    const wrapper = mount(RecipesSummaryCards, {
      props: { summary: PRODUCTION, loading: false, error: false, showValues: true, type: 'sub_recipe' },
    })

    expect(wrapper.findAll('dt').map((label) => label.text())).toEqual(['Total de preparos', 'Sem validade'])
    expect(wrapper.text()).toContain('Não podem ser produzidos')
    expect(wrapper.text()).toContain('3')
  })

  it('shows the same two cards to the cook on the production tab: none of them is a cost', () => {
    const wrapper = mount(RecipesSummaryCards, {
      props: { summary: PRODUCTION, loading: false, error: false, showValues: false, type: 'sub_recipe' },
    })

    expect(wrapper.findAll('li')).toHaveLength(2)
  })

  it('shows dashes when the summary failed', () => {
    const wrapper = mount(RecipesSummaryCards, {
      props: { summary: null, loading: false, error: true, showValues: true, type: 'sub_recipe' },
    })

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
    stockLevel: 'ideal',
    isActive: true,
    unit: 'kg',
    gross: '0.120',
    net: '0.120',
    factor: '1.00',
    lastEdited: 'factor',
    ...overrides,
  }
}

function mountRow(line: CompositionLineValues, props: Record<string, unknown> = {}) {
  return mount(
    { render: () => h(BaseTooltipProvider, () => h('table', [h('tbody', [h(RecipeCompositionRow, { line, index: 0, ...props })])])) },
    { attachTo: document.body },
  )
}

describe('RecipeCompositionRow', () => {
  it('draws the link between the net quantity and the factor, which changes nothing', async () => {
    // Tech-spec 14 · cases 4 and 5
    const wrapper = mountRow(compositionLine())
    const row = wrapper.getComponent(RecipeCompositionRow)

    const link = wrapper.get('[data-part="net-factor-link"] [role="img"]')
    expect(link.attributes('aria-label')).toBe(
      'Quantidade líquida e fator de correção se calculam um pelo outro: preencha um e o outro se ajusta.',
    )
    // Between the net and the factor cells
    const cells = wrapper.findAll('td')
    expect(cells[3]!.attributes('data-part')).toBe('net-factor-link')
    await link.trigger('click')
    expect(row.emitted('update')).toBeUndefined()
    wrapper.unmount()
  })

  it('tells an inactive semi-prepared item in the detail line', () => {
    // case 12 (the code of the sub-recipe is not in the line of the API: revision 1)
    const wrapper = mountRow(compositionLine({ kind: 'semi_prepared', isActive: false }))

    const detail = wrapper.get('[data-part="line-detail"]').text()
    expect(detail).toContain('Produção')
    expect(detail).toContain('Insumo inativo')
    wrapper.unmount()
  })

  it.each([
    ['out_of_stock', 'Sem estoque'],
    ['critical', 'Estoque crítico'],
    ['low', 'Estoque baixo'],
    ['ideal', 'Estoque normal'],
    ['excess', 'Estoque alto'],
  ] as const)('labels the level %s', (level, label) => {
    // case 13
    const wrapper = mountRow(compositionLine({ stockLevel: level }))

    expect(wrapper.text()).toContain(label)
    wrapper.unmount()
  })

  it.each([
    ['out_of_stock', 'bg-danger'],
    ['critical', 'bg-danger-soft'],
    ['low', 'bg-amber-soft'],
    ['ideal', 'bg-success-soft'],
    ['excess', 'bg-info-soft'],
  ] as const)('colors the level %s as the stock screen', (level, background) => {
    // Manual test 2026-10-26, item 8
    const wrapper = mountRow(compositionLine({ stockLevel: level }))

    expect(wrapper.get('[data-part="stock-level"]').classes()).toContain(background)
    wrapper.unmount()
  })

  it('shows no stock level when the line has none, as for cooks (Tech-spec 19 · case 3)', () => {
    const hidden = mountRow(compositionLine({ stockLevel: null }))
    expect(hidden.find('[data-part="stock-level"]').exists()).toBe(false)
    hidden.unmount()

    const shown = mountRow(compositionLine({ stockLevel: 'low' }))
    expect(shown.get('[data-part="stock-level"]').text()).toBe('Estoque baixo')
    shown.unmount()
  })

  it('shows the cost of the line and warns about a missing one', () => {
    const wrapper = mountRow(compositionLine(), { cost: '1.48', missingCost: true })

    expect(wrapper.get('[data-part="line-cost"]').text()).toBe('R$ 1,48')
    expect(wrapper.get('[data-part="line-detail"]').text()).toContain('Sem custo registrado')
    wrapper.unmount()
  })

  it('derives the factor when the net is typed', async () => {
    const wrapper = mountRow(compositionLine({ gross: '0.080', net: null }))
    const row = wrapper.getComponent(RecipeCompositionRow)

    const net = wrapper.get('input[name="items[0].net"]')
    await net.trigger('focus')
    ;(net.element as HTMLInputElement).value = '0,070'
    await net.trigger('input')
    await new Promise((resolve) => setTimeout(resolve, 0))

    const updates = row.emitted('update') as [CompositionLineValues][]
    expect(updates.at(-1)![0]).toMatchObject({ net: '0.070', factor: '1.14', lastEdited: 'net' })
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
    expect(heading.text()).toBe('Composição do Preço no Cardápio')
    expect(section.attributes('aria-labelledby')).toBe(heading.attributes('id'))
    expect(wrapper.get('[role="img"]').attributes('aria-label')).toBe('CMV 20,2%, Outros custos 15,4%, Lucro 64,4%')
    expect(wrapper.get('[data-part="margin-label"]').text()).toBe('Margem de lucro real')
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
    const wrapper = mount(MarginBar, { props: { financials: { ...PIZZA, margin_percent: margin, margin_band: band } } })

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

  it('asks for the menu price without a margin', () => {
    // case 15
    const financials = { ...PIZZA, menu_price: null, margin_percent: null, margin_band: null, cmv_percent: null, profit: null }
    const wrapper = mount(MarginBar, { props: { financials } })

    expect(wrapper.get('[data-part="price"]').text()).toBe('—')
    expect(wrapper.find('[data-part="composition-legend"]').exists()).toBe(false)
    expect(wrapper.get('[data-part="margin-value"]').text()).toBe('—')
    expect(wrapper.find('[data-part="margin-mark"]').exists()).toBe(false)
    expect(wrapper.get('[data-part="margin-message"]').text()).toBe(
      'Informe o preço no cardápio para ver a composição do preço e a margem.',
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
  it('shows the batch costs of the Molho Pomodoro', () => {
    // case 04
    const { wrapper } = mountWithForm((form) =>
      h(SubRecipeFinancials, { form, financials: POMODORO, portions: 10, serverErrors: {}, submitted: false }),
    )

    const text = wrapper.text()
    for (const value of ['R$ 25,90', 'R$ 2,59', 'R$ 10,36 / KG (lote 2,5 KG)', 'R$ 30,90', 'R$ 12,36', 'R$ 3,09 custo por dose final']) {
      expect(text).toContain(value)
    }
    expect(text).toContain('10 porções')
    expect(text).not.toContain('Markup')
    // Manual test 2026-10-26, item 12
    expect(text).not.toContain('Consolidado')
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
    expect(suffixes('minStock')).toContain('L')
    expect(wrapper.text()).toContain('Custo total por L')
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
  it('labels the price "Preço no cardápio" only', async () => {
    // item 10
    const { wrapper } = mountWithForm(
      (form) => h(FinalDishFinancials, { form, financials: null, serverErrors: {}, submitted: false }),
      { recipeType: 'final_dish' },
    )
    await flushPromises()

    const field = wrapper.get('[data-field="menuPrice"]').text()
    expect(field).toContain('Preço no cardápio')
    expect(field).not.toContain('salão')
    expect(field).not.toContain('Preço de venda efetivamente praticado')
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

    expect(wrapper.get('[data-part="zero-cost-hint"]').text()).toBe('Os ingredientes ainda não têm custo: o estoque inicial será recusado.')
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
    ['final_dish', ['Tipo de embalagem (opcional)', 'Descrição do item (opcional)']],
    ['sub_recipe', ['Descrição do insumo produzido / observações (opcional)']],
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

describe('RecipeCompositionSection', () => {
  it('focuses the gross of the line just added', async () => {
    // Found in the end-to-end check: the focus went to a line that did not exist
    const wrapper = mount(
      defineComponent({
        setup() {
          const items = ref<CompositionLineValues[]>([compositionLine()])
          return () =>
            h(BaseTooltipProvider, () =>
              h(RecipeCompositionSection, { items: items.value, 'onUpdate:items': (next: CompositionLineValues[]) => (items.value = next) }),
            )
        },
      }),
      { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )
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

  it('is reached by the keyboard only while the table is wider than its area', async () => {
    // Verification of the import, finding 5. jsdom lays nothing out: the widths come from here
    const callbacks: (() => void)[] = []
    vi.stubGlobal('ResizeObserver', class {
      constructor(callback: () => void) { callbacks.push(callback) }
      observe() {}
      disconnect() {}
    })
    const wrapper = mount(RecipeCompositionSection, { props: { items: [compositionLine()], readonly: true }, global: { stubs: { RecipeCompositionRow: true } } })
    const area = wrapper.get<HTMLElement>('[data-part="composition-scroll"]')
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
