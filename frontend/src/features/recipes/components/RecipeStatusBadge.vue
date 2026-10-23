<script setup lang="ts">
import { computed } from 'vue'

import { BaseBadge, type BadgeTone } from '@/shared/components'

import type { RecipeListItem } from '../types'
import { HEALTH_BADGE_TONES, HEALTH_LABELS } from './health-presentation'

const { recipe } = defineProps<{
  /** The cook gets health null: only "Inativa" and "Sub-receita" show (decision 31). */
  recipe: Pick<RecipeListItem, 'is_active' | 'recipe_type' | 'health'>
}>()

// One badge per row, by priority: inactive, sub-recipe, then the health (decision 26)
const badge = computed<{ label: string; tone: BadgeTone } | null>(() => {
  if (!recipe.is_active) return { label: 'Inativa', tone: 'neutral' }
  if (recipe.recipe_type === 'sub_recipe') return { label: 'Sub-receita', tone: 'neutral' }
  if (recipe.health) return { label: HEALTH_LABELS[recipe.health], tone: HEALTH_BADGE_TONES[recipe.health] }
  return null
})
</script>

<template>
  <BaseBadge v-if="badge" :tone="badge.tone" shape="pill" uppercase class="font-bold whitespace-nowrap">{{ badge.label }}</BaseBadge>
  <span v-else class="text-text-muted">—</span>
</template>
