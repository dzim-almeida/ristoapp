// Pure functions of the recipes feature.
import { formatDecimal } from '@/shared/utils/decimal'

import type { SuggestedRecipeCategories } from './types'

const DATE = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric' })

/** "2026-10-21T13:00:00Z" → "21/10/2026", in the browser's time zone. */
export function formatDate(iso: string): string {
  return DATE.format(new Date(iso))
}

/** "categoria" or "categorias" after the count of "Exibindo N ...". */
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

/** "RECEITA EXIBIDA" or "RECEITAS EXIBIDAS" after the count of the table header (Tech-spec 06 §9.4). */
export function shownRecipesLabel(count: number): string {
  return count === 1 ? '1 receita exibida' : `${count} receitas exibidas`
}
