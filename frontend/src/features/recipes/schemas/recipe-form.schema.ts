// Recipe form: values, rules and the API bodies (Tech-spec 07 §6.2). Decimals are fixed-point
// text: compared with compareDecimal, never Number.
import { z } from 'zod'

import { addDecimal, compareDecimal } from '@/shared/utils/decimal'

import { formatShelfLife, isShelfLifeInRange, SHELF_LIFE_RANGE_MESSAGE, shelfLifeHours } from './conservation-mode.schema'

import type {
  CompositionLineValues,
  ControlUnit,
  CostingPayload,
  FinalDishPayload,
  ItemOption,
  Recipe,
  RecipeFormValues,
  RecipeLinePayload,
  RecipePatch,
  RecipePayload,
  RecipeType,
  ShelfLifeLinePayload,
  ShelfLifeLineValues,
  SubRecipePayload,
} from '../types'

export const RECIPE_LIMITS = {
  nameMax: 120,
  descriptionMax: 1000,
  servingContainerMax: 80,
  itemsMax: 50,
  stepsMax: 50,
  stepMax: 2000,
  portionsMax: 9999,
  hoursMax: 99,
  minutesMax: 59,
  /** The company's limit of active conservation modes (Tech-spec 10). */
  shelfLivesMax: 10,
} as const

/** Markup of a new final dish (Figma 398:493: "2.80x"). */
export const DEFAULT_MARKUP = '2.80'

export function recipeFormDefaults(recipeType: RecipeType = 'final_dish'): RecipeFormValues {
  return {
    recipeType,
    name: '',
    categoryId: null,
    description: '',
    portions: '1',
    yieldQuantity: null,
    yieldUnit: 'kg',
    servingContainer: '',
    items: [],
    // A new recipe opens with one empty step (D6)
    steps: [''],
    prepTime: { hours: '', minutes: '' },
    laborCost: null,
    additionalCosts: null,
    otherFees: null,
    markup: DEFAULT_MARKUP,
    menuPrice: null,
    // Quilograma first, as the Figma (401:2334)
    controlUnit: 'kg',
    lossesCost: null,
    initialStock: null,
    minStock: null,
    maxStock: null,
    // A new sub-recipe opens with one line to choose the mode (Tech-spec 11 §9.3)
    shelfLives: recipeType === 'sub_recipe' ? [emptyShelfLine()] : [],
  }
}

/** A line of the "Validade" block before the mode is chosen. */
export function emptyShelfLine(): ShelfLifeLineValues {
  return { modeId: null, value: '', unit: 'days', maxHours: null }
}

/** "6 horas", "5 dias": a period stored in hours, as the API shows it (days when they divide by 24). */
export function describeHours(hours: number): string {
  return hours % 24 === 0 ? formatShelfLife({ value: hours / 24, unit: 'days' }) : formatShelfLife({ value: hours, unit: 'hours' })
}

/** A new line from the chosen item: its unit and default factor (Tech-spec 07 §8.1). */
export function lineFromItem(item: ItemOption): CompositionLineValues {
  return {
    itemId: item.id,
    itemName: item.name,
    itemUnit: item.unit,
    kind: item.kind,
    subRecipeId: null,
    isActive: item.is_active,
    unit: item.unit,
    gross: null,
    net: null,
    factor: item.correction_factor,
    lastEdited: 'factor',
  }
}

// --- rules ---------------------------------------------------------------------------------

type Issue = (message: string, path: (string | number)[]) => void

const isPositive = (value: string | null): value is string => value !== null && compareDecimal(value, '0') > 0
const PORTIONS = /^\d{1,4}$/

/** The integer portions, or null when the text is not one from 1 to 9999. */
export function readPortions(text: string): number | null {
  if (!PORTIONS.test(text.trim())) return null
  const value = Number(text.trim())
  return value >= 1 && value <= RECIPE_LIMITS.portionsMax ? value : null
}

function checkLine(line: CompositionLineValues, index: number, issue: Issue): void {
  const path = (field: string) => ['items', index, field]
  if (!isPositive(line.gross)) {
    issue('Informe a quantidade bruta.', path('gross'))
    return
  }
  if (line.lastEdited === 'net') {
    if (!isPositive(line.net)) issue('Informe a quantidade líquida.', path('net'))
    else if (compareDecimal(line.net, line.gross) > 0) issue('A quantidade líquida não pode ser maior que a bruta.', path('net'))
  } else if (line.factor === null) {
    issue('Informe o fator de correção.', path('factor'))
  } else if (compareDecimal(line.factor, '1') < 0) {
    issue('O fator de correção não pode ser menor que 1,00.', path('factor'))
  }
}

/** Fields of every recipe: data, composition and steps. */
export function checkCommon(values: RecipeFormValues, issue: Issue): void {
  const name = values.name.trim()
  const nameMessage = values.recipeType === 'sub_recipe' ? 'Informe o nome do preparo.' : 'Informe o nome do prato.'
  if (name.length < 2) issue(nameMessage, ['name'])
  else if (name.length > RECIPE_LIMITS.nameMax) issue('O nome pode ter no máximo 120 caracteres.', ['name'])
  if (!values.categoryId) issue('Escolha a categoria.', ['categoryId'])
  // A final dish is one dish: it has no yield to inform (Tech-spec 14)
  if (values.recipeType === 'sub_recipe' && !isPositive(values.yieldQuantity)) issue('Informe o rendimento.', ['yieldQuantity'])
  if (readPortions(values.portions) === null) issue('Informe um número de porções entre 1 e 9999.', ['portions'])
  if (values.description.trim().length > RECIPE_LIMITS.descriptionMax) {
    issue('A descrição pode ter no máximo 1000 caracteres.', ['description'])
  }
  if (values.items.length === 0) issue('Inclua ao menos um insumo na composição.', ['items'])
  values.items.forEach((line, index) => checkLine(line, index, issue))
  const minutes = values.prepTime.minutes.trim()
  if (minutes && Number(minutes) > RECIPE_LIMITS.minutesMax) issue('Os minutos vão de 0 a 59.', ['prepTime'])
}

/** The final dish: markup and menu price (Tech-spec 07 §9.4). */
export function checkFinalDish(values: RecipeFormValues, issue: Issue): void {
  if (values.recipeType !== 'final_dish') return
  if (values.servingContainer.trim().length > RECIPE_LIMITS.servingContainerMax) {
    issue('O recipiente de serviço pode ter no máximo 80 caracteres.', ['servingContainer'])
  }
  if (!isPositive(values.markup)) issue('Informe o markup.', ['markup'])
  if (!isPositive(values.menuPrice)) issue('Informe o preço de venda.', ['menuPrice'])
}

/** The sub-recipe: unit of control and the stock of its semi-prepared item (Tech-spec 08 §6).
 * The edition does not check them: they are not editable (decision 8). */
export function checkSubRecipe(values: RecipeFormValues, issue: Issue, editing = false): void {
  if (values.recipeType !== 'sub_recipe' || editing) return
  if (!values.controlUnit) issue('Escolha a unidade de controle.', ['controlUnit'])
  const { minStock, maxStock } = values
  if (minStock === null) issue('Informe o estoque mínimo.', ['minStock'])
  if (maxStock === null) issue('Informe o estoque máximo.', ['maxStock'])
  else if (minStock !== null && compareDecimal(maxStock, minStock) <= 0) {
    issue('O estoque máximo deve ser maior que o mínimo.', ['maxStock'])
  }
}

/** The "Validade" block of a sub-recipe, new or edited (Tech-spec 11 §9.3); the API confirms. */
export function checkShelfLives(values: RecipeFormValues, issue: Issue): void {
  if (values.recipeType !== 'sub_recipe') return
  if (values.shelfLives.length === 0) {
    issue('Cadastre pelo menos um modo de conservação.', ['shelfLives'])
    return
  }
  const seen = new Set<string>()
  values.shelfLives.forEach((line, index) => {
    const path = (field: string) => ['shelfLives', index, field]
    if (!line.modeId) issue('Escolha o modo de conservação.', path('modeId'))
    else if (seen.has(line.modeId)) issue('Este modo já está na ficha.', path('modeId'))
    else seen.add(line.modeId)

    const hours = shelfLifeHours(line.value, line.unit)
    if (!line.value.trim()) issue('Informe o prazo.', path('value'))
    else if (hours === null || !isShelfLifeInRange(hours)) issue(SHELF_LIFE_RANGE_MESSAGE, path('value'))
    else if (line.maxHours !== null && hours > line.maxHours) {
      issue(`Acima do teto do modo (${describeHours(line.maxHours)}).`, path('value'))
    }
  })
}

type Rule = (values: RecipeFormValues, issue: Issue) => void

/** A form schema made of rules; the sub-recipe adds its own (Tech-spec 08). */
export function recipeSchemaOf(...rules: Rule[]): z.ZodType<RecipeFormValues, RecipeFormValues> {
  // The form always validates its own values: the input is RecipeFormValues
  const values = z.custom<RecipeFormValues>() as z.ZodType<RecipeFormValues, RecipeFormValues>
  return values.superRefine((current, ctx) => {
    const issue: Issue = (message, path) => ctx.addIssue({ code: 'custom', message, path })
    for (const rule of rules) rule(current, issue)
  })
}

export const recipeFormSchema = recipeSchemaOf(checkCommon, checkFinalDish, checkSubRecipe, checkShelfLives)
/** The edition: the stock of a sub-recipe is managed in the inventory (decision 8). */
export const recipeEditSchema = recipeSchemaOf(
  checkCommon,
  checkFinalDish,
  (values, issue) => checkSubRecipe(values, issue, true),
  // An old sub-recipe without shelf life gets the block on its first edition (decision 56)
  checkShelfLives,
)

// --- bodies ----------------------------------------------------------------------------------

const blankToNull = (value: string): string | null => value.trim() || null
const money = (value: string | null): string => value ?? '0.00'

/** "0 h 35 m" → 35; nothing typed (or 0 h 0 m) → null (decision 39). */
export function prepMinutes(prepTime: RecipeFormValues['prepTime']): number | null {
  const total = Number(prepTime.hours.trim() || '0') * 60 + Number(prepTime.minutes.trim() || '0')
  return total > 0 ? total : null
}

/** Each line with the gross and only the value typed last, net or factor (decision 12). */
export function toLines(items: CompositionLineValues[]): RecipeLinePayload[] {
  return items.map((line) => {
    const base = { inventory_item_id: line.itemId, unit: line.unit, gross_quantity: line.gross ?? '0' }
    return line.lastEdited === 'net' ? { ...base, net_quantity: line.net ?? '0' } : { ...base, correction_factor: line.factor ?? '1.00' }
  })
}

/** The chosen lines, by position (the first is the default at completion). */
export function toShelfLives(lines: ShelfLifeLineValues[]): ShelfLifeLinePayload[] {
  return lines
    .filter((line): line is ShelfLifeLineValues & { modeId: string } => line.modeId !== null)
    .map((line) => ({ conservation_mode_id: line.modeId, value: Number(line.value.trim()), unit: line.unit }))
}

/** Blank steps stay out (D6). */
export const toSteps = (steps: string[]): string[] => steps.map((step) => step.trim()).filter(Boolean)

function commonBody(values: RecipeFormValues) {
  return {
    name: values.name.trim(),
    category_id: values.categoryId ?? '',
    portions: readPortions(values.portions) ?? 1,
    prep_time_minutes: prepMinutes(values.prepTime),
    description: blankToNull(values.description),
    items: toLines(values.items),
    steps: toSteps(values.steps),
    labor_cost: money(values.laborCost),
  }
}

/** The body of POST /recipes/recipes for a final dish; call it only with valid values. */
export function toFinalDishBody(values: RecipeFormValues): FinalDishPayload {
  return {
    recipe_type: 'final_dish',
    ...commonBody(values),
    serving_container: blankToNull(values.servingContainer),
    additional_costs: money(values.additionalCosts),
    other_fees: money(values.otherFees),
    markup: values.markup ?? DEFAULT_MARKUP,
    menu_price: values.menuPrice ?? '0',
  }
}

/** The body of a sub-recipe: unit of control, losses and the stock of its item (Tech-spec 08 §6). */
export function toSubRecipeBody(values: RecipeFormValues): SubRecipePayload {
  return {
    recipe_type: 'sub_recipe',
    ...commonBody(values),
    control_unit: values.controlUnit ?? 'kg',
    yield_quantity: values.yieldQuantity ?? '0',
    losses_cost: money(values.lossesCost),
    min_stock: values.minStock ?? '0',
    max_stock: values.maxStock ?? '0',
    initial_stock: values.initialStock ?? '0',
    shelf_lives: toShelfLives(values.shelfLives),
  }
}

export function toRecipeBody(values: RecipeFormValues): RecipePayload {
  return values.recipeType === 'sub_recipe' ? toSubRecipeBody(values) : toFinalDishBody(values)
}

const twoDigits = (value: number): string => String(value).padStart(2, '0')

/** The form starts from the recipe as the API answers it. Lines start from the net: it is exact
 * (3 places), while the factor is rounded on screen (decision 12). */
export function recipeFormValues(recipe: Recipe): RecipeFormValues {
  const financials = recipe.financials && 'markup' in recipe.financials ? recipe.financials : null
  const minutes = recipe.prep_time_minutes
  return {
    recipeType: recipe.recipe_type,
    name: recipe.name,
    categoryId: recipe.category.id,
    description: recipe.description ?? '',
    portions: String(recipe.portions),
    yieldQuantity: recipe.yield_quantity,
    yieldUnit: recipe.yield_unit,
    servingContainer: recipe.serving_container ?? '',
    items: recipe.items.map((line) => ({
      itemId: line.inventory_item.id,
      itemName: line.inventory_item.name,
      itemUnit: line.inventory_item.unit,
      kind: line.inventory_item.kind,
      subRecipeId: line.inventory_item.sub_recipe_id,
      isActive: line.inventory_item.is_active,
      unit: line.unit,
      gross: line.gross_quantity,
      net: line.net_quantity,
      factor: line.correction_factor,
      lastEdited: 'net',
    })),
    steps: recipe.steps.length > 0 ? recipe.steps.map((step) => step.text) : [''],
    prepTime: minutes === null ? { hours: '', minutes: '' } : { hours: twoDigits(Math.floor(minutes / 60)), minutes: twoDigits(minutes % 60) },
    laborCost: recipe.financials?.labor_cost ?? null,
    additionalCosts: financials?.additional_costs ?? null,
    otherFees: financials?.other_fees ?? null,
    markup: financials?.markup ?? null,
    menuPrice: financials?.menu_price ?? null,
    // The unit of control is the unit of the semi-prepared item; the stock lives in the inventory
    controlUnit: recipe.recipe_type === 'sub_recipe' ? ((recipe.inventory_item?.unit ?? recipe.yield_unit) as ControlUnit) : 'kg',
    lossesCost: recipe.financials && 'losses_cost' in recipe.financials ? recipe.financials.losses_cost : null,
    initialStock: null,
    minStock: null,
    maxStock: null,
    shelfLives:
      recipe.recipe_type !== 'sub_recipe'
        ? []
        : recipe.shelf_lives.length > 0
          ? recipe.shelf_lives.map((line) => ({
              modeId: line.conservation_mode_id,
              value: String(line.shelf_life.value),
              unit: line.shelf_life.unit,
              maxHours: line.max_shelf_life?.hours ?? null,
            }))
          : // An old sub-recipe without shelf life: one line to fill (decision 56)
            [emptyShelfLine()],
  }
}

/**
 * "Duplicar" (Tech-spec 37 §6.6): a new recipe with everything of the other one but its stock. The
 * old "Outros valores" go into the additional costs. `categoryIds` are the active categories of the
 * group; null when they did not load, and then the API checks the category.
 */
export function recipeCopyValues(recipe: Recipe, categoryIds: string[] | null): RecipeFormValues {
  const values = recipeFormValues(recipe)
  const { id, is_active: active } = recipe.category
  const dish = recipe.recipe_type === 'final_dish'
  return {
    ...values,
    name: `Cópia de ${recipe.name}`.slice(0, RECIPE_LIMITS.nameMax),
    categoryId: active && (categoryIds?.includes(id) ?? true) ? id : null,
    // A dish is one dish: the yield of an old one is a record of that recipe only
    yieldQuantity: dish ? null : values.yieldQuantity,
    yieldUnit: dish ? 'kg' : values.yieldUnit,
    additionalCosts: values.otherFees === null ? values.additionalCosts : addDecimal(values.additionalCosts ?? '0', values.otherFees, 2),
    otherFees: null,
  }
}

const sameDecimal = (a: string | null, b: string | null) =>
  a === null || b === null ? a === b : compareDecimal(a, b) === 0

/** {} when nothing changed. `items` and `steps` go whole when any line or step changed
 * (Tech-spec 03 D5). */
export function toRecipePatch(recipe: Recipe, values: RecipeFormValues): RecipePatch {
  const initial = recipeFormValues(recipe)
  const body = toFinalDishBody(values)
  const patch: RecipePatch = {}
  if (body.name !== recipe.name) patch.name = body.name
  if (values.categoryId && values.categoryId !== recipe.category.id) patch.category_id = values.categoryId
  if (body.description !== recipe.description) patch.description = body.description
  if (body.portions !== recipe.portions) patch.portions = body.portions
  if (body.prep_time_minutes !== recipe.prep_time_minutes) patch.prep_time_minutes = body.prep_time_minutes
  if (!sameDecimal(values.laborCost, initial.laborCost)) patch.labor_cost = body.labor_cost
  if (JSON.stringify(toLines(values.items)) !== JSON.stringify(toLines(initial.items))) patch.items = body.items
  if (JSON.stringify(body.steps) !== JSON.stringify(toSteps(initial.steps))) patch.steps = body.steps
  if (recipe.recipe_type === 'final_dish') {
    if (body.serving_container !== recipe.serving_container) patch.serving_container = body.serving_container
    if (!sameDecimal(values.additionalCosts, initial.additionalCosts)) patch.additional_costs = body.additional_costs
    if (!sameDecimal(values.otherFees, initial.otherFees)) patch.other_fees = body.other_fees
    if (!sameDecimal(values.markup, initial.markup)) patch.markup = body.markup
    if (!sameDecimal(values.menuPrice, initial.menuPrice)) patch.menu_price = body.menu_price
  } else {
    // Only a sub-recipe has a yield: a dish is always 1 dish (Tech-spec 13)
    if (!sameDecimal(values.yieldQuantity, initial.yieldQuantity)) patch.yield_quantity = values.yieldQuantity ?? '0'
    if (!sameDecimal(values.lossesCost, initial.lossesCost)) patch.losses_cost = money(values.lossesCost)
    const shelfLives = toShelfLives(values.shelfLives)
    if (JSON.stringify(shelfLives) !== JSON.stringify(toShelfLives(initial.shelfLives))) patch.shelf_lives = shelfLives
  }
  return patch
}

/** The preview body: only the complete lines and the filled values (Tech-spec 07 §8.2). */
export function toCostingPayload(values: RecipeFormValues): CostingPayload {
  const payload: CostingPayload = {
    recipe_type: values.recipeType,
    items: values.items
      .filter((line) => isPositive(line.gross))
      .map((line) => ({ inventory_item_id: line.itemId, unit: line.unit, gross_quantity: line.gross! })),
  }
  const portions = readPortions(values.portions)
  if (portions !== null) payload.portions = portions
  if (values.laborCost !== null) payload.labor_cost = values.laborCost
  if (values.recipeType === 'sub_recipe') {
    if (isPositive(values.yieldQuantity)) payload.yield_quantity = values.yieldQuantity
    if (values.controlUnit) payload.control_unit = values.controlUnit
    if (values.lossesCost !== null) payload.losses_cost = values.lossesCost
  } else {
    if (values.additionalCosts !== null) payload.additional_costs = values.additionalCosts
    if (values.otherFees !== null) payload.other_fees = values.otherFees
    if (isPositive(values.markup)) payload.markup = values.markup
    if (isPositive(values.menuPrice)) payload.menu_price = values.menuPrice
  }
  return payload
}

// --- API errors ------------------------------------------------------------------------------

const TOP_LEVEL: Record<string, string> = {
  name: 'name',
  category_id: 'categoryId',
  serving_container: 'servingContainer',
  yield_quantity: 'yieldQuantity',
  yield_unit: 'yieldUnit',
  portions: 'portions',
  prep_time_minutes: 'prepTime',
  description: 'description',
  items: 'items',
  steps: 'steps',
  labor_cost: 'laborCost',
  additional_costs: 'additionalCosts',
  other_fees: 'otherFees',
  markup: 'markup',
  menu_price: 'menuPrice',
  control_unit: 'controlUnit',
  losses_cost: 'lossesCost',
  initial_stock: 'initialStock',
  min_stock: 'minStock',
  max_stock: 'maxStock',
}

/** API field ("items.1.inventory_item_id") → form field ("items[1]", the row) (Tech-spec 07 §7). */
export function toFormField(apiField: string): string | null {
  const line = /^items\.(\d+)(?:\.|$)/.exec(apiField)
  if (line) return `items[${line[1]}]`
  const shelfLife = /^shelf_lives\.(\d+)(?:\.|$)/.exec(apiField)
  if (shelfLife) return `shelfLives[${shelfLife[1]}]`
  if (apiField === 'shelf_lives') return 'shelfLives'
  if (apiField.startsWith('steps')) return 'steps'
  return TOP_LEVEL[apiField] ?? null
}
