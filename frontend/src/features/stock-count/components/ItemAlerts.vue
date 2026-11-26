<script setup lang="ts">
import { BaseBadge } from '@/shared/components'

defineProps<{
  moved: boolean
  /** Accepted on this screen (D1). */
  accepted: boolean
  costMissing: boolean
}>()
</script>

<template>
  <span data-part="item-alerts" class="flex flex-wrap gap-1">
    <BaseBadge v-if="moved && accepted" tone="success" shape="pill" size="sm" uppercase dot>Movimento aceito</BaseBadge>
    <BaseBadge v-else-if="moved" tone="amber" shape="pill" size="sm" uppercase dot>Movimentado</BaseBadge>
    <BaseBadge v-if="costMissing" tone="amber" shape="pill" size="sm" uppercase dot>Sem custo</BaseBadge>
  </span>
</template>
