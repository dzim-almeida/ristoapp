<script setup lang="ts">
// Horizontal bars of the count report (Stock-Count 67 D4), without a library: a list whose text carries every
// name and value, so the bars themselves are decorative.
import { REPORT_BAR_CLASSES, type ReportBarTone } from '../constants'

export interface ReportBar {
  key: string
  /** What the bar measures; left out when the list has a single measure, told by its title. */
  label?: string
  /** 0 to 1, the share of the largest bar of the scale. */
  share: number
  text: string
  tone: ReportBarTone
}
export interface ReportBarRow {
  key: string
  name: string
  detail?: string
  bars: ReportBar[]
}

const { rows } = defineProps<{ rows: ReportBarRow[] }>()
</script>

<template>
  <ul class="flex flex-col gap-4">
    <li v-for="row in rows" :key="row.key" data-part="bar-row" class="flex flex-col gap-1.5">
      <div class="flex flex-wrap items-baseline justify-between gap-x-3">
        <span data-part="bar-name" class="min-w-0 text-sm font-medium break-words text-text">{{ row.name }}</span>
        <span v-if="row.detail" data-part="bar-detail" class="text-xs text-text-muted tabular-nums">{{ row.detail }}</span>
      </div>
      <div v-for="bar in row.bars" :key="bar.key" class="flex items-center gap-3">
        <span v-if="bar.label" class="w-14 shrink-0 text-xs text-text-body">{{ bar.label }}</span>
        <span class="min-w-0 flex-1" aria-hidden="true">
          <span
            v-if="bar.share > 0"
            data-part="bar"
            :data-tone="bar.tone"
            class="block h-2.5 min-w-0.5 rounded-r-sm"
            :class="REPORT_BAR_CLASSES[bar.tone]"
            :style="{ width: `${bar.share * 100}%` }"
          />
        </span>
        <span data-part="bar-value" class="w-26 shrink-0 text-right text-sm font-semibold whitespace-nowrap text-text tabular-nums">{{ bar.text }}</span>
      </div>
    </li>
  </ul>
</template>
