<script setup lang="ts">
import { useId } from 'vue'

import { BaseDecimalInput } from '@/shared/components'

import { UNIT_LABELS } from '../constants'
import { quantityPlaces, type UnitChangeRecipe } from '../schemas/unit-change.schema'

const { recipe, value, error = null, disabled = false } = defineProps<{
  recipe: UnitChangeRecipe
  value: string | null
  error?: string | null
  disabled?: boolean
}>()
const emit = defineEmits<{ typed: [quantity: string | null] }>()

const errorId = useId()
</script>

<template>
  <div class="flex min-w-36 flex-col gap-1">
    <BaseDecimalInput
      :model-value="value"
      :data-recipe="recipe.recipe_id"
      :places="quantityPlaces(recipe.new_unit)"
      :suffix="UNIT_LABELS[recipe.new_unit]"
      :aria-label="`Nova quantidade em ${recipe.name}`"
      :aria-describedby="error ? errorId : undefined"
      :invalid="error !== null"
      :disabled="disabled"
      @update:model-value="(quantity) => emit('typed', quantity ?? null)"
    />
    <span v-if="error" :id="errorId" data-part="recipe-error" class="text-xs text-danger">{{ error }}</span>
  </div>
</template>
