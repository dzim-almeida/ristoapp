<script setup lang="ts">
import { computed } from 'vue'

import { BaseSegmentedControl, type SegmentedOption } from '@/shared/components'

import { RECIPE_GROUP_LABELS } from '../constants'
import { RECIPE_GROUPS } from '../schemas/category.schema'
import type { RecipeGroup } from '../types'

const { legend = 'Tipo de ficha' } = defineProps<{
  legend?: string
}>()

/** The tab: Pratos or Produção, the two fixed groups of recipe categories. */
const model = defineModel<RecipeGroup>({ required: true })

const options = computed<SegmentedOption[]>(() => RECIPE_GROUPS.map((group) => ({ value: group, label: RECIPE_GROUP_LABELS[group] })))

const choice = computed({
  get: () => model.value,
  set: (value: string) => {
    model.value = value as RecipeGroup
  },
})
</script>

<template>
  <!-- The system's own selector, as the kind of the stock overview; the Figma shows underlined tabs (D8).
       Its width is its options' (self-start), not the row's: the parent is a column that stretches it -->
  <BaseSegmentedControl v-model="choice" class="self-start" :options="options" :legend="legend" tone="brand" wrap />
</template>
