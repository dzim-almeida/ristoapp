import { describe, expect, it } from 'vitest'

import { canEnter, check, initialSelection, uncheck } from './import-selection'
import type { ImportRecipe } from './types'
import { PREVIEW } from './views/import-recipes.fixture'

// 1 sauce ← 2 bolognese ← 5 tagliatelle, 6 lasagna; 3 pasta ← 5, 6; 1 ← 10 filet; 4 pesto (error) ← 8 gnocchi
const RECIPES: ImportRecipe[] = [...PREVIEW.productions, ...PREVIEW.dishes]
const ALL = [1, 2, 3, 5, 6, 7, 10, 12]
const sorted = (ids: Iterable<number>) => [...ids].sort((a, b) => a - b)

describe('import selection (Tech-spec 29 §6.5)', () => {
  it('marks the productions below a dish, at every level (case 1)', () => {
    expect(sorted(check(new Set(), 5, RECIPES))).toEqual([1, 2, 3, 5])
  })

  it('does not mark the dishes that use a production (case 2)', () => {
    expect(sorted(check(new Set(), 1, RECIPES))).toEqual([1])
  })

  it('unmarks who depends on a production and tells who went along (case 3)', () => {
    const result = uncheck(new Set(ALL), 1, RECIPES)

    expect(sorted(result.selected)).toEqual([3, 7, 12])
    expect(result.dragged).toEqual([2, 5, 6, 10])
  })

  it('keeps the productions when a dish is unmarked (case 4)', () => {
    expect(uncheck(new Set(ALL), 5, RECIPES)).toEqual({ selected: new Set([1, 2, 3, 6, 7, 10, 12]), dragged: [] })
  })

  it('lists once a recipe reached by two ways, and only the marked ones (case 5)', () => {
    const twoWays = RECIPES.map((recipe) => (recipe.id === 5 ? { ...recipe, uses: [1, 2, 3] } : recipe))

    expect(uncheck(new Set(ALL), 1, twoWays).dragged).toEqual([2, 5, 6, 10])
    expect(uncheck(new Set([1, 2, 3]), 1, twoWays).dragged).toEqual([2])
  })

  it('never takes a recipe with an error or already registered (case 6)', () => {
    for (const id of [4, 8, 9, 11, 99]) expect(check(new Set([3]), id, RECIPES)).toEqual(new Set([3]))
    expect(RECIPES.filter(canEnter).map((recipe) => recipe.id)).toEqual(ALL)
    expect(sorted(initialSelection(RECIPES))).toEqual(ALL)
  })

  it('keeps what was unmarked, and what depends on it, when the file is checked again (D2)', () => {
    expect(sorted(initialSelection(RECIPES, [2, 12]))).toEqual([1, 3, 7, 10])
    expect(sorted(initialSelection(RECIPES, [99]))).toEqual(ALL)
  })
})
