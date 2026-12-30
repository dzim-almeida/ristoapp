<script setup lang="ts">
import { Plus, ShoppingBasket } from '@lucide/vue'
import { useResizeObserver } from '@vueuse/core'
import { computed, nextTick, ref, useTemplateRef } from 'vue'

import { BaseAlert, BaseButton, BaseSectionHeader } from '@/shared/components'

import { RECIPE_LIMITS, lineFromItem } from '../schemas/recipe-form.schema'
import type { CompositionLineValues, ItemOption } from '../types'
import RecipeCompositionRow from './RecipeCompositionRow.vue'
import RecipeItemPicker from './RecipeItemPicker.vue'

const {
  items,
  costs = {},
  rowErrors = {},
  listError,
  readonly = false,
  showCosts = true,
  description = 'Liste os insumos e produções que compõem este prato.',
} = defineProps<{
  items: CompositionLineValues[]
  /** Cost and missing cost of each line, by item id (preview or saved recipe). */
  costs?: Record<string, { cost: string | null; missingCost: boolean }>
  /** Message of each row, by index. */
  rowErrors?: Record<number, string>
  /** Message of the whole composition ("Inclua ao menos um insumo", MAX_DEPTH_EXCEEDED). */
  listError?: string
  readonly?: boolean
  showCosts?: boolean
  description?: string
}>()

const emit = defineEmits<{ 'update:items': [items: CompositionLineValues[]]; touched: [index: number] }>()

const picking = ref(false)
const table = useTemplateRef<HTMLElement>('table')
// Without a field inside (reading, or no line yet), the keyboard only scrolls an area that takes the focus
const area = useTemplateRef<HTMLElement>('area')
const scrolls = ref(false)
useResizeObserver([area, table], () => {
  scrolls.value = area.value !== null && area.value.scrollWidth > area.value.clientWidth
})
const usedItemIds = computed(() => items.map((line) => line.itemId))
const full = computed(() => items.length >= RECIPE_LIMITS.itemsMax)

function update(index: number, line: CompositionLineValues): void {
  emit('update:items', items.map((current, position) => (position === index ? line : current)))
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
  table.value?.querySelector<HTMLInputElement>(`[name="items[${index}].gross"]`)?.focus()
}
</script>

<template>
  <section class="flex flex-col gap-5" aria-labelledby="recipe-composition-title" data-field="items">
    <BaseSectionHeader id="recipe-composition-title" title="Ingredientes & Composição" :description="description" :icon="ShoppingBasket" />

    <BaseAlert v-if="listError" tone="danger" live>{{ listError }}</BaseAlert>

    <!-- relative: keeps the hidden caption and "Ações" label inside this scroll area (audit ISSUE-001) -->
    <div
      ref="area"
      data-part="composition-scroll"
      class="relative overflow-x-auto rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
      v-bind="scrolls ? { tabindex: 0, role: 'group', 'aria-label': 'Composição da ficha' } : {}"
    >
      <table ref="table" class="w-full text-left">
        <caption class="sr-only">Composição da ficha</caption>
        <thead>
          <tr class="text-2xs font-bold tracking-wider text-text-body uppercase">
            <th scope="col" class="sticky left-0 z-10 bg-surface pb-3 pr-3">Insumo / Produção</th>
            <th scope="col" class="px-2 pb-3 text-center">Qtd. bruta</th>
            <th scope="col" class="px-2 pb-3 text-center">Qtd. líquida</th>
            <!-- The link between the net quantity and the factor, drawn on each row (review R8) -->
            <td class="pb-3" />
            <th scope="col" class="px-2 pb-3 text-center">Fator corr. (FC)</th>
            <th scope="col" class="px-2 pb-3 text-center">Unidade</th>
            <th v-if="showCosts" scope="col" class="pb-3 pl-2 text-right">Custo est. (R$)</th>
            <th v-if="!readonly" scope="col" class="pb-3 pl-2"><span class="sr-only">Ações</span></th>
          </tr>
        </thead>
        <tbody>
          <RecipeCompositionRow
            v-for="(line, index) in items"
            :key="line.itemId"
            :line="line"
            :index="index"
            :cost="costs[line.itemId]?.cost ?? null"
            :missing-cost="costs[line.itemId]?.missingCost ?? false"
            :error="rowErrors[index]"
            :readonly="readonly"
            :show-cost="showCosts"
            @update="(next) => update(index, next)"
            @remove="remove(index)"
            @touched="emit('touched', index)"
          />
          <tr v-if="items.length === 0">
            <td colspan="8" class="border-t border-divider py-6 text-center text-sm text-text-muted">Nenhum insumo na composição.</td>
          </tr>
        </tbody>
      </table>
    </div>

    <template v-if="!readonly">
      <RecipeItemPicker v-if="picking" :used-item-ids="usedItemIds" @pick="add" @cancel="picking = false" />
      <!-- "+ ADICIONAR INSUMO" of the Figma (398:654), centered under the table -->
      <div v-else class="flex justify-center border-t border-divider pt-4">
        <BaseButton variant="ghost" :leading-icon="Plus" :disabled="full" class="font-bold tracking-wide text-primary uppercase" @click="picking = true">
          Adicionar insumo
        </BaseButton>
      </div>
    </template>
  </section>
</template>
