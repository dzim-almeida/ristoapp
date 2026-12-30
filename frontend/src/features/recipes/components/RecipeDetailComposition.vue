<script setup lang="ts">
import { ShoppingBasket } from '@lucide/vue'
import { useMediaQuery } from '@vueuse/core'
import { computed, useTemplateRef } from 'vue'
import type { RouteLocationRaw } from 'vue-router'

import { BaseSectionHeader, BaseTable, type TableColumn } from '@/shared/components'
import { formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { useScrollFocus } from '../composables/useScrollFocus'
import { INVENTORY_ITEM_ROUTE_NAME, UNIT_LABELS } from '../constants'
import type { RecipeLine } from '../types'
import MissingCostIcon from './MissingCostIcon.vue'
import RecipeCompositionName from './RecipeCompositionName.vue'

const { lines, ingredientsCost = null, showValues, linkStock, detailRouteName } = defineProps<{
  lines: RecipeLine[]
  /** The sum of the lines, as the API answers it: the screen adds nothing. */
  ingredientsCost?: string | null
  showValues: boolean
  /** The cook and the device have no Estoque: a bought ingredient is only a name. */
  linkStock: boolean
  /** The recipe page of the app or of the device, for a preparation. */
  detailRouteName: string
}>()

const CAPTION = 'Composição da ficha'
const phone = useMediaQuery('(max-width: 639px)')
const box = useTemplateRef<HTMLElement>('box')
const scrollFocus = useScrollFocus(box, CAPTION)
const missingCost = computed(() => lines.some((line) => line.missing_cost))

const QUANTITIES: TableColumn[] = [
  { key: 'gross', label: 'Qtd. bruta', align: 'end' },
  { key: 'net', label: 'Qtd. líquida', align: 'end' },
  { key: 'factor', label: 'Fator corr. (FC)', align: 'end' },
  { key: 'unit', label: 'Unidade' },
]
const columns = computed<TableColumn[]>(() => [
  { key: 'name', label: 'Insumo / Preparo' },
  ...QUANTITIES,
  ...(showValues ? [{ key: 'cost', label: 'Custo est. (R$)', align: 'end' as const }] : []),
])

const factorText = (line: RecipeLine) => formatDecimal(line.correction_factor, { minPlaces: 2, maxPlaces: 2 })
const amount = (value: string, line: RecipeLine) => `${formatDecimal(value)} ${UNIT_LABELS[line.unit]}`

function to({ inventory_item: item }: RecipeLine): RouteLocationRaw | null {
  if (item.sub_recipe_id) return { name: detailRouteName, params: { recipeId: item.sub_recipe_id } }
  return linkStock ? { name: INVENTORY_ITEM_ROUTE_NAME, params: { itemId: item.id } } : null
}
</script>

<template>
  <section class="flex flex-col gap-5" aria-labelledby="recipe-composition-title">
    <BaseSectionHeader id="recipe-composition-title" title="Composição" description="Insumos e preparos usados nesta ficha." :icon="ShoppingBasket" />

    <!-- One box for the table and its total, as in the form -->
    <div ref="box" class="overflow-hidden rounded-2xl border border-border [&>div:first-child]:rounded-none [&>div:first-child]:border-0">
      <BaseTable
        :columns="columns"
        :rows="lines"
        :row-key="(line: RecipeLine) => line.id"
        :caption="CAPTION"
        :stacked="phone"
        v-bind="scrollFocus"
      >
        <template #cell-name="{ row }">
          <RecipeCompositionName
            :name="row.inventory_item.name"
            :kind="row.inventory_item.kind"
            :active="row.inventory_item.is_active"
            :missing-cost="showValues && row.missing_cost"
            :to="to(row)"
          />
        </template>
        <template #cell-gross="{ row }"><span class="tabular-nums">{{ formatDecimal(row.gross_quantity) }}</span></template>
        <template #cell-net="{ row }"><span class="tabular-nums">{{ formatDecimal(row.net_quantity) }}</span></template>
        <template #cell-factor="{ row }"><span class="tabular-nums">{{ factorText(row) }}</span></template>
        <template #cell-unit="{ row }">{{ UNIT_LABELS[row.unit] }}</template>
        <template #cell-cost="{ row }"><span class="font-mono tabular-nums">{{ formatMoney(row.cost) }}</span></template>

        <!-- Phone: the ingredient, its cost at the corner and the quantities under it -->
        <template #card="{ row }">
          <div class="flex items-start justify-between gap-3">
            <RecipeCompositionName
              :name="row.inventory_item.name"
              :kind="row.inventory_item.kind"
              :active="row.inventory_item.is_active"
              :missing-cost="showValues && row.missing_cost"
              :to="to(row)"
            />
            <span v-if="showValues" class="font-mono text-sm whitespace-nowrap text-text tabular-nums">{{ formatMoney(row.cost) }}</span>
          </div>
          <dl class="mt-2 grid grid-cols-3 gap-3 text-sm">
            <div><dt class="text-xs text-text-muted">Bruta</dt><dd>{{ amount(row.gross_quantity, row) }}</dd></div>
            <div><dt class="text-xs text-text-muted">Líquida</dt><dd>{{ amount(row.net_quantity, row) }}</dd></div>
            <div><dt class="text-xs text-text-muted">Fator (FC)</dt><dd>{{ factorText(row) }}</dd></div>
          </dl>
        </template>
        <template #empty>
          <p class="text-center text-sm text-text-muted">Nenhum insumo na composição.</p>
        </template>
      </BaseTable>

      <p
        v-if="showValues && lines.length > 0"
        data-part="composition-total"
        class="flex items-center justify-end gap-3 border-t border-divider bg-surface-muted px-4 py-3 text-sm"
      >
        <span class="font-semibold text-text-body">Custo dos insumos</span>
        <span class="inline-flex items-center gap-1.5 font-mono font-semibold text-text tabular-nums">
          <MissingCostIcon v-if="missingCost" />
          {{ formatMoney(ingredientsCost) }}
        </span>
      </p>
    </div>
  </section>
</template>
