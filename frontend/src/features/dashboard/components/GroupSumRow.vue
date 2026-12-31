<script setup lang="ts">
// A row that does not open: the smaller groups together, the total and what is out of the CMV
import { CELLS, GROUP_GRID } from './group-grid'

const { tone } = defineProps<{ label: string; text: string; cmv: string; percent: string; tone: 'others' | 'total' | 'outside' }>()

const TONES = {
  others: { row: 'border-divider', label: 'font-semibold text-text md:pl-6', percent: 'text-text-body' },
  total: { row: 'border-border-strong', label: 'font-bold text-text', percent: 'font-bold text-text' },
  outside: { row: 'border-divider bg-surface-muted', label: 'font-semibold text-text-body', percent: 'text-text' },
} as const
</script>

<template>
  <div role="row" data-part="line" :class="[GROUP_GRID, 'border-t py-3', TONES[tone].row]">
    <div role="rowheader" :class="['truncate text-sm leading-5', TONES[tone].label]" :title="label">{{ label }}</div>
    <div role="cell" :class="[CELLS.note, 'text-xs leading-4 text-text-body md:text-caption md:leading-5']">{{ text }}</div>
    <div role="cell" :class="[CELLS.cmv, 'max-md:row-span-2']">{{ cmv }}</div>
    <div role="cell" :class="[CELLS.percent, 'max-md:row-span-2', TONES[tone].percent]">{{ percent }}</div>
  </div>
</template>
