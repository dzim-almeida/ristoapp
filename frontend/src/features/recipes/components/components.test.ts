import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { defineComponent, h, ref } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { useRecipeForm } from '../composables/useRecipeForm'
import { recipeFormDefaults, recipeFormSchema } from '../schemas/recipe-form.schema'
import type { CompositionLineValues, RecipeCategory, RecipeFormValues, RecipeListItem, RecipesSummary, SubRecipeFinancials as SubRecipeFinancialsValues } from '../types'
import { shownRecipesLabel } from '../utils'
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
  created_at: '2026-10-21T15:00:00Z',
  updated_at: '2026-10-21T15:00:00Z',
}

function mountTable(categories: RecipeCategory[], props: Record<string, unknown> = {}) {
  return mount(
    { render: () => h(BaseTooltipProvider, () => h(RecipeCategoriesTable, { categories, ...props })) },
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
    [true, ['Renomear', 'Inativar', 'Excluir']],
    [false, ['Renomear', 'Reativar', 'Excluir']],
  ])('offers the actions of a category (active: %s)', async (isActive, actions) => {
    // case 07
    const wrapper = mountTable([{ ...CATEGORY, is_active: isActive }])

    expect(await openMenu(wrapper, 'Massas')).toEqual(actions)
    wrapper.unmount()
  })

  it('offers the suggested categories when there is none', () => {
    const wrapper = mountTable([])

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
    expect(cells.slice(3, 7)).toEqual(['R$ 26,80', '—', '—', 'Sub-receita'])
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

  it('warns about an ingredient without cost', () => {
    const wrapper = mountRecipes([recipe({ missing_cost: true })])

    expect(wrapper.get('[data-part="missing-cost"]').text()).toBe('Algum ingrediente está sem custo.')
    wrapper.unmount()
  })
})

describe('RecipesSummaryCards', () => {
  const SUMMARY: RecipesSummary = { total_recipes: 38, average_cmv_percent: '28.4', average_profit: '41.20' }

  it('shows the three cards with the values of the Figma', () => {
    const wrapper = mount(RecipesSummaryCards, { props: { summary: SUMMARY, loading: false, error: false, showValues: true } })

    expect(wrapper.findAll('li')).toHaveLength(3)
    expect(wrapper.text()).toContain('28,4%')
    expect(wrapper.text()).toContain('R$ 41,20')
    expect(wrapper.text()).toContain('/ porção')
  })

  it('shows only the total to the cook', () => {
    // case 09
    const wrapper = mount(RecipesSummaryCards, {
      props: { summary: { ...SUMMARY, average_cmv_percent: null, average_profit: null }, loading: false, error: false, showValues: false },
    })

    expect(wrapper.findAll('li')).toHaveLength(1)
    expect(wrapper.text()).toContain('Total de receitas')
  })
})

describe('shownRecipesLabel', () => {
  it('counts the rows of the page', () => {
    // case 10
    expect(shownRecipesLabel(1)).toBe('1 receita exibida')
    expect(shownRecipesLabel(5)).toBe('5 receitas exibidas')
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
  it('tells an inactive semi-prepared item in the detail line', () => {
    // case 12 (the code of the sub-recipe is not in the line of the API: revision 1)
    const wrapper = mountRow(compositionLine({ kind: 'semi_prepared', isActive: false }))

    const detail = wrapper.get('[data-part="line-detail"]').text()
    expect(detail).toContain('Sub-receita')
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
  it.each([
    ['66.1', 'target', '66,1% (Ótimo)', 'Meta > 40% (Alcançada)', 'Excelente margem:'],
    ['30.0', 'regular', '30,0% (Regular)', 'Meta > 40%', 'Margem aceitável:'],
    ['10.0', 'critical', '10,0% (Crítico)', 'Meta > 40%', 'Margem crítica:'],
  ] as const)('reads the margin %s', (margin, band, value, target, lead) => {
    // case 14
    const wrapper = mount(MarginBar, { props: { marginPercent: margin, band } })

    expect(wrapper.get('[data-part="margin-value"]').text()).toBe(value)
    expect(wrapper.text()).toContain(target)
    expect(wrapper.get('[data-part="margin-message"]').text()).toContain(lead)
  })

  it('asks for the menu price without a margin', () => {
    // case 15 (the bar of FinalDishFinancials without a price)
    const wrapper = mount(MarginBar, { props: { marginPercent: null, band: null } })

    expect(wrapper.get('[data-part="margin-value"]').text()).toBe('—')
    expect(wrapper.get('[data-part="margin-message"]').text()).toBe('Informe o preço no cardápio para ver a margem.')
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
})
