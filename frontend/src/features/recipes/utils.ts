// Small functions shared by the recipes feature.
import { nextTick } from 'vue'

import { formatDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from './constants'
import type { RecipeGroup, RecipeType, SuggestedRecipeCategories, Unit } from './types'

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

// --- import (Tech-spec 29) ----------------------------------------------------------------------

const counted = (count: number, one: string, many: string): string => `${count} ${count === 1 ? one : many}`

export const productionsCount = (count: number): string => counted(count, 'produção', 'produções')
export const dishesCount = (count: number): string => counted(count, 'prato', 'pratos')
export const recipesCount = (count: number): string => counted(count, 'ficha', 'fichas')

/** "3 produções e 5 pratos"; only one type: "3 produções". */
export function recipesByType(productions: number, dishes: number): string {
  if (productions === 0) return dishesCount(dishes)
  if (dishes === 0) return productionsCount(productions)
  return `${productionsCount(productions)} e ${dishesCount(dishes)}`
}

/** "A", "A e B", "A, B e C"; above `max`, "A, B, C e mais 4". */
export function joinNames(names: string[], max = 3): string {
  if (names.length > max) return `${names.slice(0, max).join(', ')} e mais ${names.length - max}`
  return names.length < 2 ? (names[0] ?? '') : `${names.slice(0, -1).join(', ')} e ${names.at(-1)}`
}

/** Where to look in the spreadsheet: "Ingredientes, linha 39", "Ingredientes, linhas 12 e 19". */
export function sheetLines(sheet: string, lines: number[]): string {
  return `${sheet}, ${lines.length === 1 ? 'linha' : 'linhas'} ${joinNames(lines.map(String), Infinity)}`
}

/** As it is saved: kg and L with 3 places ("0,150 kg"), the others without trailing zeros ("6,25 g"). */
export function formatSavedQuantity(value: string, unit: Unit): string {
  return `${formatDecimal(value, { minPlaces: unit === 'kg' || unit === 'l' ? 3 : 0 })} ${UNIT_LABELS[unit]}`
}

/** As typed in the spreadsheet: "1,2 kg". */
export function formatTypedQuantity(value: string, unit: Unit): string {
  return `${formatDecimal(value)} ${UNIT_LABELS[unit]}`
}

/** After "Ver todos", whose button leaves: the focus goes to the first line it brought. */
export async function focusLine(list: HTMLElement | null, index: number): Promise<void> {
  await nextTick()
  const line = list?.children[index]
  if (line instanceof HTMLElement) line.focus()
}
