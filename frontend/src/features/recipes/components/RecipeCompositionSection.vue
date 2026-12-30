<script setup lang="ts">
import { ArrowLeftRight, Plus, ShoppingBasket, Trash2 } from '@lucide/vue'
import { computed, nextTick, ref, useTemplateRef } from 'vue'

import {
  BaseAlert,
  BaseButton,
  BaseDecimalInput,
  BaseIconButton,
  BaseSectionHeader,
  BaseSelect,
  BaseTable,
  BaseTooltip,
  type SelectOption,
  type TableColumn,
} from '@/shared/components'
import { compareDecimal, formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { allowedUnits, divideDecimal, onFactor, onGross, onNet } from '../composition'
import { UNIT_LABELS } from '../constants'
import { RECIPE_LIMITS, lineFromItem } from '../schemas/recipe-form.schema'
import type { CompositionLineValues, ItemOption, LineCost, Unit } from '../types'
import MissingCostIcon from './MissingCostIcon.vue'
import RecipeCompositionName from './RecipeCompositionName.vue'
import RecipeItemPicker from './RecipeItemPicker.vue'

const {
  items,
  costs = {},
  ingredientsCost = null,
  rowErrors = {},
  listError,
  readonly = false,
  showCosts = true,
} = defineProps<{
  items: CompositionLineValues[]
  /** What the preview (or the saved recipe) says of each line, by item id. */
  costs?: Record<string, LineCost>
  /** The sum of the lines, as the API answers it: the screen adds nothing (Tech-spec 37 D4). */
  ingredientsCost?: string | null
  /** Message of each row, by index. */
  rowErrors?: Record<number, string>
  /** Message of the whole composition ("Inclua ao menos um insumo", MAX_DEPTH_EXCEEDED). */
  listError?: string
  readonly?: boolean
  showCosts?: boolean
}>()

const emit = defineEmits<{ 'update:items': [items: CompositionLineValues[]]; touched: [itemId: string] }>()

const picking = ref(false)
const root = useTemplateRef<HTMLElement>('root')
const usedItemIds = computed(() => items.map((line) => line.itemId))
const full = computed(() => items.length >= RECIPE_LIMITS.itemsMax)

interface Row {
  line: CompositionLineValues
  /** Position in the list: the names of the fields and the messages follow it. */
  index: number
  cost: LineCost | undefined
  error: string | undefined
}
const rows = computed<Row[]>(() => items.map((line, index) => ({ line, index, cost: costs[line.itemId], error: rowErrors[index] })))
const missingCost = computed(() => rows.value.some((row) => row.cost?.missingCost))

// px-2: with the gutters of a list, the eight columns would not fit the form at 1280 px
const columns = computed<TableColumn[]>(() => [
  { key: 'name', label: 'Insumo / Preparo' },
  { key: 'gross', label: 'Qtd. bruta', align: 'center', class: 'px-2!' },
  { key: 'net', label: 'Qtd. líquida', align: 'center', class: 'px-2!' },
  { key: 'link', label: 'Vínculo entre a quantidade líquida e o fator', hideLabel: true, align: 'center', class: 'px-0!' },
  { key: 'factor', label: 'Fator corr. (FC)', align: 'center', class: 'px-2!' },
  { key: 'unit', label: 'Unidade', align: 'center', class: 'px-2!' },
  ...(showCosts ? [{ key: 'cost', label: 'Custo est. (R$)', align: 'end' as const, class: 'px-2!' }] : []),
  ...(readonly ? [] : [{ key: 'actions', label: 'Ações', hideLabel: true, align: 'end' as const, width: 'w-16', class: 'px-2!' }]),
])

type Quantity = 'gross' | 'net' | 'factor'
const QUANTITIES: Record<
  Quantity,
  { label: string; places: number; width: string; apply: (line: CompositionLineValues, value: string | null) => CompositionLineValues }
> = {
  gross: { label: 'Quantidade bruta', places: 3, width: 'w-28', apply: onGross },
  net: { label: 'Quantidade líquida', places: 3, width: 'w-28', apply: onNet },
  factor: { label: 'Fator de correção', places: 2, width: 'w-20', apply: onFactor },
}
const QUANTITY_KEYS = Object.keys(QUANTITIES) as Quantity[]

const quantityText = (value: string | null, places: number) =>
  value === null ? '—' : formatDecimal(value, { minPlaces: places, maxPlaces: places })

/** Net quantity and factor fill each other (production review R8). */
const LINK_TEXT = 'Quantidade líquida e fator de correção se calculam um pelo outro: preencha um e o outro se ajusta.'

const unitOptions = (unit: Unit): SelectOption[] => allowedUnits(unit).map((option) => ({ value: option, label: UNIT_LABELS[option] }))

function update(index: number, line: CompositionLineValues): void {
  emit('update:items', items.map((current, position) => (position === index ? line : current)))
}

// BaseDecimalInput repeats the value it was given, at its own places, when it mounts: the saved
// factor "1.1429" comes back as "1.14". The same number at the places of the field is not an
// edit, or a saved line would turn its net into a typed factor
function setQuantity({ line, index }: Row, key: Quantity, value: string | null): void {
  const { places, apply } = QUANTITIES[key]
  const current = line[key]
  const changed =
    value === null || current === null ? value !== current : compareDecimal(value, divideDecimal(current, '1', places) ?? current) !== 0
  if (changed) update(index, apply(line, value))
}

function remove(index: number): void {
  emit('update:items', items.filter((_, position) => position !== index))
}

/** The chosen item becomes the last line, and its gross gets the focus (§9.2). */
async function add(item: ItemOption): Promise<void> {
  // The index before the update: after it, `items` already counts the new line
  const index = items.length
  picking.value = false
  emit('update:items', [...items, lineFromItem(item)])
  await nextTick()
  root.value?.querySelector<HTMLInputElement>(`[name="items[${index}].gross"]`)?.focus()
}
</script>

<template>
  <section ref="root" class="flex flex-col gap-5" aria-labelledby="recipe-composition-title" data-field="items">
    <BaseSectionHeader
      id="recipe-composition-title"
      title="Composição"
      description="Insumos e preparos usados nesta ficha."
      :icon="ShoppingBasket"
    />

    <BaseAlert v-if="listError" tone="danger" live>{{ listError }}</BaseAlert>

    <!-- One box for the table and its total: the border and the radius of the table go away -->
    <div class="overflow-hidden rounded-2xl border border-border [&>div:first-child]:rounded-none [&>div:first-child]:border-0">
      <BaseTable
        :columns="columns"
        :rows="rows"
        :row-key="(row: Row) => row.line.itemId"
        caption="Composição da ficha"
        :row-expanded="(row: Row) => Boolean(row.error)"
      >
        <template #cell-name="{ row }">
          <RecipeCompositionName
            :line="row.line"
            :sub-recipe-id="row.line.subRecipeId ?? row.cost?.subRecipeId"
            :missing-cost="row.cost?.missingCost"
            :linked="!readonly"
          />
        </template>
        <template v-for="key in QUANTITY_KEYS" :key="key" #[`cell-${key}`]="{ row }">
          <span v-if="readonly" class="font-mono text-text tabular-nums">{{ quantityText(row.line[key], QUANTITIES[key].places) }}</span>
          <BaseDecimalInput
            v-else
            :model-value="row.line[key]"
            :name="`items[${row.index}].${key}`"
            :aria-label="`${QUANTITIES[key].label} de ${row.line.itemName}`"
            :places="QUANTITIES[key].places"
            fixed
            align-end
            :class="QUANTITIES[key].width"
            :invalid="key === 'gross' && Boolean(row.error)"
            @update:model-value="(value) => setQuantity(row, key, value)"
            @blur="emit('touched', row.line.itemId)"
          />
        </template>
        <template #cell-link>
          <BaseTooltip v-if="!readonly" :text="LINK_TEXT" side="top">
            <span
              data-part="net-factor-link"
              tabindex="0"
              role="img"
              :aria-label="LINK_TEXT"
              class="inline-flex rounded text-text-muted outline-none focus-visible:ring-4 focus-visible:ring-focus-ring"
            >
              <ArrowLeftRight class="size-4" aria-hidden="true" />
            </span>
          </BaseTooltip>
        </template>
        <template #cell-unit="{ row }">
          <span v-if="readonly" data-part="line-unit" class="text-text-body">{{ UNIT_LABELS[row.line.unit] }}</span>
          <BaseSelect
            v-else
            :model-value="row.line.unit"
            :options="unitOptions(row.line.itemUnit)"
            :label="`Unidade de ${row.line.itemName}`"
            class="w-24"
            @update:model-value="(unit) => unit && update(row.index, { ...row.line, unit: unit as Unit })"
          />
        </template>
        <template #cell-cost="{ row }">
          <span data-part="line-cost" class="font-mono text-text tabular-nums">{{ formatMoney(row.cost?.cost ?? null) }}</span>
        </template>
        <template #cell-actions="{ row }">
          <BaseIconButton :icon="Trash2" :label="`Remover ${row.line.itemName}`" @click="remove(row.index)" />
        </template>
        <!-- The message of the row below it, the width of the table (§9.2) -->
        <template #expanded="{ row }">
          <p class="text-sm text-danger">{{ row.error }}</p>
        </template>
        <template #empty>
          <p class="text-center text-sm text-text-muted">Nenhum insumo na composição.</p>
        </template>
      </BaseTable>

      <!-- The value stays under the cost column: the actions are 4 rem wide, and each cell has 0.5 rem at the end -->
      <p
        v-if="showCosts && items.length > 0"
        data-part="composition-total"
        class="flex items-center justify-end gap-3 border-t border-divider bg-surface-muted py-3 pl-4 text-sm"
        :class="readonly ? 'pr-2' : 'pr-4 lg:pr-18'"
      >
        <span class="font-semibold text-text-body">Custo dos insumos</span>
        <span class="inline-flex items-center gap-1.5 font-mono font-semibold text-text tabular-nums">
          <MissingCostIcon v-if="missingCost" />
          {{ formatMoney(ingredientsCost) }}
        </span>
      </p>
    </div>

    <template v-if="!readonly">
      <RecipeItemPicker v-if="picking" :used-item-ids="usedItemIds" @pick="add" @cancel="picking = false" />
      <!-- "+ ADICIONAR INSUMO" of the Figma (398:654), centered under the table -->
      <div v-else class="flex justify-center">
        <BaseButton variant="ghost" :leading-icon="Plus" :disabled="full" class="font-bold tracking-wide text-primary uppercase" @click="picking = true">
          Adicionar insumo
        </BaseButton>
      </div>
    </template>
  </section>
</template>
