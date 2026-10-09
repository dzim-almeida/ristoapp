<script setup lang="ts">
import { BaseBadge } from '@/shared/components'

import { STOCK_LEVEL_LABELS } from '../constants'
import type { StockLevel } from '../types'
import { STOCK_LEVEL_TONES } from './stock-level-presentation'

const { level, muted = false } = defineProps<{
  level: StockLevel
  /** An inactive item: the level stays, in gray (Inventory 05 revision 3, as MemberRoleBadge). */
  muted?: boolean
}>()
</script>

<template>
  <BaseBadge :tone="muted ? 'neutral' : STOCK_LEVEL_TONES[level]" shape="pill" size="sm" uppercase dot>{{ STOCK_LEVEL_LABELS[level] }}</BaseBadge>
</template>
