<script setup lang="ts">
import { computed } from 'vue'

import { BaseSegmentedControl, type SegmentedOption } from '@/shared/components'

import { RECIPE_GROUP_LABELS } from '../constants'
import { RECIPE_GROUPS } from '../schemas/category.schema'
import type { RecipeGroup } from '../types'

const { counts = null, legend = 'Tipo de ficha' } = defineProps<{
  /**
   * What goes after each name ("38", "3 de 15"); a group with no text shows the name alone
   * (still loading), and "—" says the numbers failed (Tech-spec 21 §7.1).
   */
  counts?: Partial<Record<RecipeGroup, string>> | null
  legend?: string
}>()

/** The tab: Pratos or Produção, the two fixed groups of recipe categories. */
const model = defineModel<RecipeGroup>({ required: true })

const options = computed<SegmentedOption[]>(() =>
  RECIPE_GROUPS.map((group) => {
    const count = counts?.[group]
    return { value: group, label: count ? `${RECIPE_GROUP_LABELS[group]} ${count}` : RECIPE_GROUP_LABELS[group] }
  }),
)

const choice = computed({
  get: () => model.value,
  set: (value: string) => {
    model.value = value as RecipeGroup
  },
})
</script>

<template>
  <!-- The system's own selector, as the kind of the stock overview; the Figma shows underlined tabs (D8) -->
  <BaseSegmentedControl v-model="choice" :options="options" :legend="legend" tone="brand" wrap />
</template>
