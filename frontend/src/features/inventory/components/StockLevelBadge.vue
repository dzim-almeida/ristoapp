<script setup lang="ts">
import { BaseBadge } from '@/shared/components'

import { STOCK_LEVEL_LABELS } from '../constants'
import type { StockLevel } from '../types'
import { STOCK_LEVEL_TONES } from './stock-level-presentation'

const { level } = defineProps<{ level: StockLevel }>()
</script>

<template>
  <BaseBadge :tone="STOCK_LEVEL_TONES[level]" shape="pill" size="sm" uppercase dot>{{ STOCK_LEVEL_LABELS[level] }}</BaseBadge>
</template>
