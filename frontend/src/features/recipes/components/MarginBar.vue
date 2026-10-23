<script setup lang="ts">
import { computed } from 'vue'

import { compareDecimal } from '@/shared/utils/decimal'

import type { MarginBand } from '../types'
import { formatPercent } from '../utils'
import { MARGIN_PRESENTATION, NO_PRICE_MESSAGE } from './margin-presentation'

const { marginPercent, band } = defineProps<{
  /** "66.1"; null without a menu price. */
  marginPercent: string | null
  band: MarginBand | null
}>()

const presentation = computed(() => (band ? MARGIN_PRESENTATION[band] : null))

/** Width of the bar: the margin from 0 to 100% (a negative margin leaves it empty). */
const width = computed(() => {
  if (marginPercent === null || compareDecimal(marginPercent, '0') <= 0) return '0%'
  return compareDecimal(marginPercent, '100') >= 0 ? '100%' : `${marginPercent}%`
})
</script>

<template>
  <!-- Figma 398:921 -->
  <div data-part="margin-bar" class="flex flex-col gap-2.5 rounded-xl border border-border bg-surface p-4">
    <div class="flex items-center justify-between gap-3">
      <p class="flex items-center gap-2 text-xs font-bold text-text">
        <span class="size-2.5 rounded-full" :class="presentation?.barClass ?? 'bg-border-strong'" aria-hidden="true" />
        Margem de Lucro Líquido Real
      </p>
      <p data-part="margin-value" class="font-mono text-xs font-semibold" :class="presentation?.textClass ?? 'text-text-muted'">
        <template v-if="presentation && marginPercent !== null">{{ formatPercent(marginPercent) }} ({{ presentation.label }})</template>
        <template v-else>—</template>
      </p>
    </div>
    <div
      class="h-3 overflow-hidden rounded-full bg-surface-subtle"
      role="meter"
      aria-label="Margem de lucro líquido real"
      aria-valuemin="0"
      aria-valuemax="100"
      :aria-valuenow="width.replace('%', '')"
      :aria-valuetext="marginPercent === null ? 'Sem preço no cardápio' : formatPercent(marginPercent)"
    >
      <div class="h-full rounded-full transition-[width] motion-reduce:transition-none" :class="presentation?.barClass" :style="{ width }" />
    </div>
    <div class="flex items-center justify-between gap-3 border-t border-divider pt-1 text-2xs text-text-muted">
      <span>Crítico (&lt; 20%)</span>
      <span>Regular (20% - 40%)</span>
      <span :class="band === 'target' ? `font-semibold ${presentation?.textClass}` : undefined">{{ presentation?.target ?? 'Meta > 40%' }}</span>
    </div>
    <p data-part="margin-message" class="text-xs text-text-body">
      <template v-if="presentation">
        <strong class="font-bold" :class="presentation.textClass">{{ presentation.lead }}</strong> {{ presentation.message }}
      </template>
      <template v-else>{{ NO_PRICE_MESSAGE }}</template>
    </p>
  </div>
</template>
