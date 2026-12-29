// Pure functions of the recipes feature.
import { formatDecimal } from '@/shared/utils/decimal'

import type { RecipeGroup, RecipeType, SuggestedRecipeCategories } from './types'

const DATE = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric' })

/** "2026-10-21T13:00:00Z" → "21/10/2026", in the browser's time zone. */
export function formatDate(iso: string): string {
  return DATE.format(new Date(iso))
}

/** The fixed pair type ↔ group (Tech-spec 20 decision 9): final dishes in Pratos, sub-recipes in Produção. */
export function groupOf(type: RecipeType): RecipeGroup {
  return type === 'final_dish' ? 'dish' : 'production'
}

/** The tab of a group on the category screen is the type of its recipes. */
export function typeOf(group: RecipeGroup): RecipeType {
  return group === 'dish' ? 'final_dish' : 'sub_recipe'
}

/** "categoria" or "categorias" in the range of the table footer. */
export function categoriesNoun(count: number): string {
  return count === 1 ? 'categoria' : 'categorias'
}

/** Notice of "Usar categorias sugeridas": created and skipped ones (as Inventory 06). */
export function suggestedNotice(result: SuggestedRecipeCategories): string {
  const created = result.created.length
  const skipped = result.skipped.length
  if (created === 0) return 'Todas as categorias sugeridas já existem.'
  const head = created === 1 ? '1 categoria sugerida foi criada.' : `${created} categorias sugeridas foram criadas.`
  if (skipped === 0) return head
  return `${head} ${skipped} já ${skipped === 1 ? 'existia' : 'existiam'}.`
}

/** "30.1" → "30,1%" (one place, as the API rounds it); null → "—". */
export function formatPercent(value: string | null): string {
  return value === null ? '—' : `${formatDecimal(value, { minPlaces: 1, maxPlaces: 1 })}%`
}
