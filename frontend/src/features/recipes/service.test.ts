import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { recipesService } from './service'

const mock = new MockAdapter(http)

const CATEGORY_ID = '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e'

function category(id: string, groups: string[], overrides: Record<string, unknown> = {}) {
  return {
    id: `7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7${id}`,
    name: `Categoria ${id}`,
    is_active: true,
    recipe_count: 0,
    groups,
    created_at: '2026-10-21T15:00:00Z',
    updated_at: '2026-10-21T15:00:00Z',
    ...overrides,
  }
}

const meta = (total: number) => ({ page: 1, page_size: 20, total_items: total, total_pages: 1 })

beforeEach(() => {
  configureSession({
    getAccessToken: () => null,
    refreshSession: () => Promise.reject(new Error('no refresh in these tests')),
    onSessionExpired: () => {},
  })
})

afterEach(() => {
  mock.reset()
})

describe('recipesService.searchItems', () => {
  it('reads an item without a category, optional since Inventory 47', async () => {
    const item = { id: CATEGORY_ID, name: 'Picanha', category: null, unit: 'kg', kind: 'raw', correction_factor: '1.00', stock_level: 'ideal', is_active: true }
    mock.onGet('/inventory/items').reply(200, { success: true, data: [item], meta: meta(1) })

    expect(await recipesService.searchItems('pic')).toEqual([item])
  })
})

describe('recipesService category groups (Tech-spec 21 §6.1)', () => {
  it('sends the group of the tab to the list and to the options', async () => {
    mock.onGet('/recipes/categories').reply(200, { success: true, data: [], meta: meta(0) })
    mock.onGet('/recipes/categories/options').reply(200, { success: true, data: [] })

    await recipesService.listCategories({ group: 'production', search: 'ca', status: 'active', page: 2 })
    await recipesService.listCategoryOptions('dish')
    await recipesService.listCategoryOptions()

    expect(mock.history.get[0]!.params).toMatchObject({ group: 'production', search: 'ca', status: 'active', page: 2 })
    expect(mock.history.get[1]!.params).toEqual({ group: 'dish' })
    expect(mock.history.get[2]!.params).toBeUndefined()
  })

  it('counts the categories of a group with one item and reads the total', async () => {
    mock.onGet('/recipes/categories').reply(200, { success: true, data: [category('1', ['dish'])], meta: { ...meta(12), page_size: 1 } })

    expect(await recipesService.countGroupCategories('dish')).toBe(12)
    expect(mock.history.get[0]!.params).toEqual({ group: 'dish', page: 1, page_size: 1 })
  })

  it('lists the active categories that do not have the group yet', async () => {
    mock.onGet('/recipes/categories').reply(200, {
      success: true,
      data: [category('1', ['dish']), category('2', ['production']), category('3', ['dish', 'production'])],
      meta: meta(3),
    })

    const linkable = await recipesService.listLinkableCategories('dish', ' sop ')

    expect(linkable.map((item) => item.id.slice(-1))).toEqual(['2'])
    expect(mock.history.get[0]!.params).toEqual({ page: 1, page_size: 100, status: 'active', search: 'sop' })
  })

  it('creates a category in a group, links and unlinks', async () => {
    mock.onPost('/recipes/categories').reply(201, { success: true, data: category('1', ['production']) })
    mock.onPost(`/recipes/categories/${CATEGORY_ID}/groups`).reply(201, { success: true, data: category('1', ['dish', 'production']) })
    mock.onDelete(`/recipes/categories/${CATEGORY_ID}/groups/dish`).reply(204)

    await recipesService.createCategory('Caldos', 'production')
    const linked = await recipesService.linkCategoryGroup(CATEGORY_ID, 'production')
    await recipesService.unlinkCategoryGroup(CATEGORY_ID, 'dish')

    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ name: 'Caldos', group: 'production' })
    expect(JSON.parse(mock.history.post[1]!.data)).toEqual({ group: 'production' })
    expect(linked.groups).toEqual(['dish', 'production'])
    expect(mock.history.delete).toHaveLength(1)
  })

  it('asks the summary of a type and reads the counts of both', async () => {
    mock.onGet('/recipes/recipes/summary').reply(200, {
      success: true,
      data: {
        total_recipes: 12,
        average_cmv_percent: null,
        average_profit: null,
        without_shelf_life: 3,
        incomplete_cost: 2,
        counts: { final_dish: 38, sub_recipe: 12 },
      },
    })

    const summary = await recipesService.getSummary('sub_recipe')

    expect(mock.history.get[0]!.params).toEqual({ recipe_type: 'sub_recipe' })
    expect(summary).toMatchObject({ without_shelf_life: 3, incomplete_cost: 2, counts: { final_dish: 38, sub_recipe: 12 } })
  })
})

describe('recipesService of a dish with several portions (Tech-spec 30)', () => {
  const body = { mode: 'divide', portions: 4, merge_other_fees: true } as const
  const values = { labor_cost: '12.00', additional_costs: '0.00', other_fees: '3.00', cost_per_dish: '14.20' }
  const answer = {
    portions: 4,
    items: [{ name: 'Mandioca', unit_before: 'kg', gross_before: '1.200', unit_after: 'g', gross_after: '300.000' }],
    before: values,
    after: values,
  }

  it('sends what the person saw and validates the preview', async () => {
    // case 12
    const url = `/recipes/recipes/${CATEGORY_ID}/single-dish/preview`
    mock.onPost(url).replyOnce(200, { success: true, data: answer }).onPost(url).replyOnce(200, { success: true, data: { portions: 4 } })

    expect(await recipesService.previewSingleDish(CATEGORY_ID, body)).toEqual(answer)
    expect(JSON.parse(mock.history.post[0]!.data as string)).toEqual(body)
    await expect(recipesService.previewSingleDish(CATEGORY_ID, body)).rejects.toThrow()
  })

  it('applies with the same body and reads the recipe', async () => {
    // case 12
    mock.onPost(`/recipes/recipes/${CATEGORY_ID}/single-dish`).reply(200, { success: true, data: { id: 'not-a-recipe' } })
    await expect(recipesService.applySingleDish(CATEGORY_ID, body)).rejects.toThrow()
    expect(JSON.parse(mock.history.post[0]!.data as string)).toEqual(body)
  })
})
