// Which recipes of the file are marked (Tech-spec 29 §6.5). Pure functions: a selection made by
// them is never refused by the API, because a recipe never stays without a production it uses.
import type { ImportRecipe } from './types'

/** It can be marked: ready or with a warning. */
export function canEnter(recipe: ImportRecipe): boolean {
  return recipe.status === 'ready' || recipe.status === 'warning'
}

/** The recipe and everything reached from it, at every level. */
function reach(id: number, next: (id: number) => number[]): Set<number> {
  const found = new Set<number>()
  const pending = [id]
  while (pending.length > 0) {
    const current = pending.pop()!
    if (found.has(current)) continue
    found.add(current)
    pending.push(...next(current))
  }
  return found
}

/** Marks a recipe and every production of the file below it. */
export function check(selected: ReadonlySet<number>, id: number, recipes: ImportRecipe[]): Set<number> {
  const byId = new Map(recipes.map((recipe) => [recipe.id, recipe]))
  const recipe = byId.get(id)
  if (!recipe || !canEnter(recipe)) return new Set(selected)
  // One that can enter only uses productions that can enter too (the API blocks it otherwise)
  return new Set([...selected, ...reach(id, (current) => byId.get(current)?.uses ?? [])])
}

/** Unmarks a recipe and everything above it that can't enter without it; `dragged` in the order of the file. */
export function uncheck(
  selected: ReadonlySet<number>,
  id: number,
  recipes: ImportRecipe[],
): { selected: Set<number>; dragged: number[] } {
  const users = (used: number) => recipes.filter((recipe) => recipe.uses.includes(used)).map((recipe) => recipe.id)
  const gone = reach(id, users)
  return {
    selected: new Set([...selected].filter((marked) => !gone.has(marked))),
    dragged: recipes.filter((recipe) => recipe.id !== id && gone.has(recipe.id) && selected.has(recipe.id)).map((recipe) => recipe.id),
  }
}

/** Everything that can enter starts marked (import decision 30), but what the person had unmarked and
 * what depends on it: checking the same file again keeps the choice (D2). */
export function initialSelection(recipes: ImportRecipe[], unmarked: Iterable<number> = []): Set<number> {
  let selected = new Set(recipes.filter(canEnter).map((recipe) => recipe.id))
  for (const id of unmarked) selected = uncheck(selected, id, recipes).selected
  return selected
}
