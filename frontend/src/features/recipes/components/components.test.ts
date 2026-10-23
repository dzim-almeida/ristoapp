import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import type { RecipeCategory, RecipeListItem, RecipesSummary } from '../types'
import { shownRecipesLabel } from '../utils'
import RecipeCategoriesTable from './RecipeCategoriesTable.vue'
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
