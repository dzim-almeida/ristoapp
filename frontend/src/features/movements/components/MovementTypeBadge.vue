<script setup lang="ts">
import { BaseBadge } from '@/shared/components'

import { TYPE_LABELS, TYPE_TONES } from '../constants'
import type { MovementType } from '../types'

const { type } = defineProps<{ type: MovementType }>()
</script>

<template>
  <BaseBadge :tone="TYPE_TONES[type]" size="sm" :data-type="type">{{ TYPE_LABELS[type] }}</BaseBadge>
</template>
