<script setup lang="ts">
import { computed } from 'vue'

import { BaseBadge } from '@/shared/components'

import { EXECUTION_STATUS_BADGES, ROUTINE_SITUATION_BADGES } from '../constants'
import type { ExecutionStatus, RoutineSituation } from '../types'

const props = defineProps<
  { kind: 'routine'; status: RoutineSituation } | { kind: 'execution'; status: ExecutionStatus }
>()

// Label and tone of each situation (Stock-Count 07 §9.1)
const badge = computed(() =>
  props.kind === 'routine' ? ROUTINE_SITUATION_BADGES[props.status] : EXECUTION_STATUS_BADGES[props.status],
)
</script>

<template>
  <BaseBadge :tone="badge.tone" shape="pill" size="sm" uppercase dot data-part="status">{{ badge.label }}</BaseBadge>
</template>
