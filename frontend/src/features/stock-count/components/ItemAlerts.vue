<script setup lang="ts">
// The column "Alertas" of the result (F01b; Stock-Count 19 §9.5): the seals of the row and of its pendings.
import { BaseBadge } from '@/shared/components'

import type { ItemAlert } from '../utils'

defineProps<{ alerts: ItemAlert[] }>()
</script>

<template>
  <span data-part="item-alerts" class="flex flex-wrap gap-1">
    <BaseBadge v-for="alert in alerts" :key="alert.text" :tone="alert.tone" shape="pill" size="sm" uppercase dot>{{ alert.text }}</BaseBadge>
  </span>
</template>
