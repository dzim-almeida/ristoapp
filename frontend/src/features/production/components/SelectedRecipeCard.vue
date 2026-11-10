<script setup lang="ts">
import { Archive, X } from '@lucide/vue'
import { computed } from 'vue'

import { BaseButton, BaseDecimalInput, BaseField } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import { volumeError } from '../composables/useOrderSelection'
import { UNIT_LABELS } from '../constants'
import type { SelectionLine, StockStatus } from '../types'
import StockStatusBadge from './StockStatusBadge.vue'

const { line, status, disabled = false } = defineProps<{
  line: SelectionLine
  /** Worst status of the recipe's items in the preview; null before the first preview. */
  status: StockStatus | null
  disabled?: boolean
}>()

const emit = defineEmits<{ 'update:quantity': [quantity: string | null]; remove: [] }>()

const unit = computed(() => UNIT_LABELS[line.recipe.yield_unit])
/** The first period of the recipe, the default at completion: "Refrigerado 3 dias" (Production 10 §9.4). */
const shelfLife = computed(() => {
  const first = line.recipe.shelf_lives[0]
  if (!first) return null
  const { value, unit: periodUnit } = first.shelf_life
  return `${first.name} ${value} ${periodUnit === 'days' ? (value === 1 ? 'dia' : 'dias') : value === 1 ? 'hora' : 'horas'}`
})
// The API's error first; the local rule only shows once the field has some text
const quantityMessage = computed(() => line.quantityError ?? (line.quantity === null ? null : volumeError(line.quantity)))
</script>

<template>
  <!-- The card of the Figma (480:286): category, code and badge on top, name and yield below, the
       volume at the right. "Remover" replaces the ⋮ menu: it is the only action (D2) -->
  <article
    data-part="recipe-card"
    :aria-label="line.recipe.name"
    class="flex flex-col gap-4 rounded-xl border border-border bg-surface p-4 md:flex-row md:items-start md:justify-between"
  >
    <div class="min-w-0 flex-1">
      <p class="flex flex-wrap items-center gap-2">
        <span class="text-2xs font-semibold tracking-wider text-text-muted uppercase">Sub-receita • {{ line.recipe.category.name }}</span>
        <span class="rounded-md bg-surface-subtle px-1.5 py-0.5 font-mono text-2xs font-semibold text-text-body">{{ line.recipe.code }}</span>
        <StockStatusBadge v-if="status" :status="status" variant="recipe" />
      </p>
      <h3 class="mt-1.5 text-base font-semibold text-text">{{ line.recipe.name }}</h3>
      <p class="mt-1 flex items-center gap-1.5 text-xs text-text-muted">
        <Archive class="size-3.5" aria-hidden="true" />
        Rendimento da ficha: <strong class="font-semibold text-text-body">{{ formatDecimal(line.recipe.yield_quantity) }} {{ unit }}</strong>
        <template v-if="shelfLife"> · Validade: <span data-part="shelf-life">{{ shelfLife }}</span></template>
      </p>
      <p v-if="line.recipeError" data-part="recipe-error" role="alert" class="mt-2 text-xs font-medium text-danger-text">{{ line.recipeError }}</p>
    </div>
    <div class="flex items-start gap-2 md:w-64">
      <BaseField label="Quantidade" :error="quantityMessage ?? undefined" class="flex-1">
        <BaseDecimalInput
          :model-value="line.quantity"
          :places="3"
          :suffix="unit"
          name="quantity"
          align-end
          :disabled="disabled"
          @update:model-value="emit('update:quantity', $event)"
        />
      </BaseField>
      <BaseButton
        variant="ghost"
        size="sm"
        :leading-icon="X"
        :aria-label="`Remover ${line.recipe.name}`"
        :disabled="disabled"
        class="mt-6"
        @click="emit('remove')"
      >
        Remover
      </BaseButton>
    </div>
  </article>
</template>
