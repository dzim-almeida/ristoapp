<script setup lang="ts">
import { BaseBadge } from '@/shared/components'

import { TYPE_TONES } from '../constants'
import type { MovementOrigin, MovementType } from '../types'
import { typeLabel } from '../utils'

const { type, origin = null } = defineProps<{
  type: MovementType
  /** "production": a Saída of an order reads "Consumo em OP" (decision 72). */
  origin?: MovementOrigin | null
}>()
</script>

<template>
  <BaseBadge :tone="TYPE_TONES[type]" size="sm" :data-type="type">{{ typeLabel(type, origin) }}</BaseBadge>
</template>
