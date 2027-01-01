// A dish or an item for resale, in words and as a destination (Dashboard 12 §5)
import { compareDecimal, formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { ROUTES } from '../constants'
import type { DishRow } from '../types'
import { percent } from './format'

/** "Custo R$ 21,50 · CMV 34,7%". */
export const dishCost = (dish: DishRow): string => `Custo ${formatMoney(dish.cost)} · CMV ${percent(dish.cmv_percent)}`

/** "312 vendidos", or null without sales. */
export function dishSold({ sold }: DishRow): string | null {
  return sold === null ? null : `${formatDecimal(sold)} ${compareDecimal(sold, '1') === 0 ? 'vendido' : 'vendidos'}`
}

/** The recipe of a dish; the item, for what is sold as it was bought. For `useRouteTarget`. */
export function dishRoute({ kind, id }: DishRow): [string, { params: Record<string, string> }] {
  return kind === 'resale' ? [ROUTES.item, { params: { itemId: id } }] : [ROUTES.recipe, { params: { recipeId: id } }]
}
