<script setup lang="ts">
import { computed } from 'vue'

import { BaseAlert } from '@/shared/components'

import type { Overlap, PostingPeriod } from '../types'
import { formatPeriod, overlapDays } from '../utils'

const SHOWN = 3

const { period, overlaps } = defineProps<{ period: PostingPeriod; overlaps: Overlap[] }>()

const lines = computed(() =>
  overlaps
    .slice(0, SHOWN)
    .map(
      (overlap) =>
        `${overlapDays(period, overlap)} já ${overlapDays(period, overlap).includes(' ') ? 'estão' : 'está'} no lançamento ${overlap.code} (${formatPeriod(overlap.period_start, overlap.period_end)}).`,
    ),
)
const more = computed(() => overlaps.length - SHOWN)
</script>

<template>
  <BaseAlert v-if="overlaps.length > 0" tone="warning" title="Já existem vendas lançadas em parte desse período" data-part="overlap">
    <!-- Only a warning, never a block (decision 24); the alert says it without an explanation (user review 2026-11-22) -->
    <p v-for="line in lines" :key="line">{{ line }}</p>
    <p v-if="more > 0">e mais {{ more }} {{ more === 1 ? 'lançamento' : 'lançamentos' }}.</p>
  </BaseAlert>
</template>
