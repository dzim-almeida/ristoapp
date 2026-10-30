<script setup lang="ts">
import { computed } from 'vue'

import { formatDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import type { Order } from '../types'
import { formatVariance } from '../utils'

const { order } = defineProps<{ order: Order }>()

const unit = computed(() => UNIT_LABELS[order.unit])
const completed = computed(() => order.status === 'completed' && order.actual_quantity !== null)
</script>

<template>
  <!-- "Rendimento esperado 15.0 L" of the Figma (480:868); "5× a ficha" is out (decision 12) -->
  <section data-part="yield-card" aria-label="Rendimento" class="rounded-2xl border border-border/90 bg-surface p-6 shadow-field">
    <template v-if="completed">
      <p class="text-xs font-semibold tracking-wider text-text-muted uppercase">Rendido</p>
      <p class="mt-2 text-4xl font-bold text-text tabular-nums">
        {{ formatDecimal(order.actual_quantity) }} <span class="text-xl">{{ unit }}</span>
      </p>
      <p class="mt-3 text-xs text-text-muted">Previsto: {{ formatDecimal(order.planned_quantity) }} {{ unit }}</p>
      <p
        v-if="order.yield_variance_percent"
        data-part="variance"
        :class="['mt-1 text-xs font-semibold', order.low_yield ? 'text-amber' : 'text-text-body']"
      >
        {{ formatVariance(order.yield_variance_percent) }} do previsto
      </p>
    </template>
    <template v-else>
      <p class="text-xs font-semibold tracking-wider text-text-muted uppercase">Rendimento esperado</p>
      <p class="mt-2 text-4xl font-bold text-text tabular-nums">
        {{ formatDecimal(order.planned_quantity) }} <span class="text-xl">{{ unit }}</span>
      </p>
      <p class="mt-3 text-xs text-text-muted">Rendimento da ficha: {{ formatDecimal(order.recipe_yield_quantity) }} {{ unit }}</p>
    </template>
  </section>
</template>
