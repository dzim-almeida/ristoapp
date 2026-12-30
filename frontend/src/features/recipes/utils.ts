// Pure functions of the recipes feature.
import { formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { RECIPE_TYPE_LABELS, UNIT_LABELS } from './constants'
import { formatShelfLife } from './schemas/conservation-mode.schema'
import type { RecipeGroup, RecipeListShelfLife, RecipeType, SuggestedRecipeCategories, Unit } from './types'

const DATE_TIME = new Intl.DateTimeFormat('pt-BR', {
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
})

const DATE = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric' })

/** "2026-10-21T13:00:00Z" → "21/10/2026", in the browser's time zone. */
export function formatDate(iso: string): string {
  return DATE.format(new Date(iso))
}

/** "2026-10-21T13:05:00Z" → "21/10/2026 10:05", in the browser's time zone. */
export function formatDateTime(iso: string): string {
  return DATE_TIME.format(new Date(iso)).replace(',', '')
}

/** 35 → "35 min"; 70 → "1 h 10 min"; 120 → "2 h". */
export function prepTimeText(minutes: number): string {
  const hours = Math.floor(minutes / 60)
  const rest = minutes % 60
  return [hours > 0 && `${hours} h`, (rest > 0 || hours === 0) && `${rest} min`].filter(Boolean).join(' ')
}

/** The fixed pair type ↔ group (Tech-spec 20 decision 9): final dishes in Pratos, sub-recipes in Preparos. */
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

/** What the footer of the recipe list counts: the type of the tab, or "fichas" on the device. */
export function recipesNoun(type: RecipeType | null, total: number): string {
  const [one, many] = type ? RECIPE_TYPE_LABELS[type].nouns : ['ficha', 'fichas']
  return total === 1 ? one : many
}

/** "R$ 14,20 / kg"; null → "—". */
export function perUnitText(value: string | null, unit: Unit): string {
  return value === null ? '—' : `${formatMoney(value)} / ${UNIT_LABELS[unit]}`
}

/** "Refrigerado · 3 dias" */
export function shelfLifeText({ name, shelf_life }: RecipeListShelfLife): string {
  // No-break space: when the text wraps, the dot stays with the name
  return `${name}\u00a0· ${formatShelfLife(shelf_life)}`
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

/** "Farinha, Sal, Ovo e mais 1": up to three names, then how many are left. */
export function namesText(names: string[]): string {
  const parts = names.length > 3 ? [...names.slice(0, 3), `mais ${names.length - 3}`] : names
  return parts.length < 2 ? parts.join('') : `${parts.slice(0, -1).join(', ')} e ${parts.at(-1)}`
}

/** "30.1" → "30,1%" (one place, as the API rounds it); null → "—". */
export function formatPercent(value: string | null): string {
  return value === null ? '—' : `${formatDecimal(value, { minPlaces: 1, maxPlaces: 1 })}%`
}
