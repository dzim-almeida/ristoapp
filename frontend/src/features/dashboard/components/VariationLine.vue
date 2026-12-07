<script setup lang="ts">
// The variation of a card against the previous cycle, or the reason there is none (Dashboard 08 §7.1).
// Neutral color: the frames show no good or bad mark on the variation (Dashboard 02 D2).
import { ArrowDown, ArrowRight, ArrowUp } from '@lucide/vue'
import { computed } from 'vue'

import type { NoComparison, Variation } from '../schemas/financial.schema'
import { formatPercent, formatSignedMoney, noComparisonLabel } from '../utils'

const props = defineProps<{
  variation?: Variation | null
  noComparison?: NoComparison | null
  /** The text after the value: "vs. ciclo anterior" or "ciclo anterior: R$ 12.800,00". */
  label: string
  withoutValueCount?: number
}>()

const icon = computed(() => {
  if (props.variation?.direction === 'up') return ArrowUp
  if (props.variation?.direction === 'down') return ArrowDown
  return ArrowRight
})

const value = computed(() => {
  const variation = props.variation
  if (!variation) return ''
  return variation.change_percent !== null ? formatPercent(variation.change_percent) : formatSignedMoney(variation.difference ?? '0')
})

const words = { up: 'subiu', down: 'caiu', flat: 'ficou igual' } as const

const spokenText = computed(() => {
  const variation = props.variation
  if (!variation) return ''
  return `${words[variation.direction]} ${value.value} em relação ao ciclo anterior`
})

const reason = computed(() => (props.noComparison ? noComparisonLabel(props.noComparison, props.withoutValueCount) : ''))
const warning = computed(() => props.noComparison === 'without_value' && (props.withoutValueCount ?? 0) > 0)
</script>

<template>
  <p v-if="variation" class="flex items-center gap-1.5 text-sm text-text-muted" :aria-label="spokenText">
    <component :is="icon" class="size-4 shrink-0" aria-hidden="true" />
    <span>{{ value }} · {{ label }}</span>
  </p>
  <p v-else class="text-sm" :class="warning ? 'text-amber' : 'text-text-muted'">{{ reason }}</p>
</template>
