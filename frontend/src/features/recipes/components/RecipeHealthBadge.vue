<script setup lang="ts">
import { computed } from 'vue'

import { BaseBadge, type BadgeTone } from '@/shared/components'

import type { RecipeListItem } from '../types'
import { HEALTH_BADGE_TONES, HEALTH_LABELS, INCOMPLETE_COST_LABEL } from './health-presentation'

const { recipe } = defineProps<{
  /** The cook gets health null and never sees this badge (decision 31). */
  recipe: Pick<RecipeListItem, 'health' | 'missing_cost'>
}>()

// The missing cost first: a dish with a partial cost is never judged (review R1)
const badge = computed<{ label: string; tone: BadgeTone } | null>(() => {
  if (recipe.missing_cost) return { label: INCOMPLETE_COST_LABEL, tone: 'amber' }
  if (recipe.health) return { label: HEALTH_LABELS[recipe.health], tone: HEALTH_BADGE_TONES[recipe.health] }
  return null
})
</script>

<template>
  <BaseBadge v-if="badge" :tone="badge.tone">{{ badge.label }}</BaseBadge>
  <span v-else class="text-text-muted">—</span>
</template>
