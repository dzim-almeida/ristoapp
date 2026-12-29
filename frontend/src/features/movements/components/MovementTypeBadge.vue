<script setup lang="ts">
import { computed } from 'vue'

import { BaseBadge } from '@/shared/components'

import type { ItemKind, MovementOrigin, MovementType } from '../types'
import { typeBadge } from '../utils'

const { type, origin = null, kind = 'raw' } = defineProps<{
  type: MovementType
  /** "production": a Saída of an order reads "Consumo em produção", a Perda "Descarte" (J03). */
  origin?: MovementOrigin | null
  /** "semi_prepared": the count consumption reads "Saída sem leitura" (J03). */
  kind?: ItemKind
}>()

const badge = computed(() => typeBadge(type, origin, kind))
</script>

<template>
  <BaseBadge :tone="badge.tone" size="sm" :data-type="type">{{ badge.label }}</BaseBadge>
</template>
