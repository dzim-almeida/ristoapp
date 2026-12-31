<script setup lang="ts">
// The badge of the recipe, or why there is none. The API decides it; the words are the ones of Fichas Técnicas
import { BaseBadge, type BadgeTone } from '@/shared/components'

import type { DishRow } from '../../types'

defineProps<{ dish: DishRow }>()

const HEALTH: Record<NonNullable<DishRow['health']>, { label: string; tone: BadgeTone }> = {
  profitable: { label: 'Lucrativo', tone: 'success' },
  balanced: { label: 'Equilibrado', tone: 'neutral' },
  alert: { label: 'Alerta CMV', tone: 'danger' },
}
const ISSUES: Record<string, string> = { missing_cost: 'Ficha sem custo', no_price: 'Sem preço próprio' }
</script>

<template>
  <BaseBadge v-if="dish.health" :tone="HEALTH[dish.health].tone" shape="pill" class="font-semibold!">{{ HEALTH[dish.health].label }}</BaseBadge>
  <span v-else class="text-text-body">{{ ISSUES[dish.issue ?? ''] ?? 'Sem CMV %' }}</span>
</template>
