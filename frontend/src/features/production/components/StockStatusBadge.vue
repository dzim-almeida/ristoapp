<script setup lang="ts">
import { Check, CircleAlert, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, type BadgeTone } from '@/shared/components'

import { RECIPE_STATUS_LABELS, STOCK_STATUS_LABELS } from '../constants'
import type { StockStatus } from '../types'

const { status, variant = 'item' } = defineProps<{
  status: StockStatus
  /** item: "DISPONÍVEL" in a table, as the Figma (480:2); recipe: the badge of a recipe card. */
  variant?: 'item' | 'recipe'
}>()

const TONES: Record<StockStatus, BadgeTone> = { available: 'success', partial: 'amber', missing: 'danger' }
const ICONS = { available: Check, partial: TriangleAlert, missing: CircleAlert }

const label = computed(() => (variant === 'item' ? STOCK_STATUS_LABELS : RECIPE_STATUS_LABELS)[status])
</script>

<template>
  <BaseBadge
    :tone="TONES[status]"
    :icon="variant === 'recipe' ? ICONS[status] : undefined"
    shape="pill"
    :uppercase="variant === 'item'"
    class="font-semibold"
  >
    {{ label }}
  </BaseBadge>
</template>
