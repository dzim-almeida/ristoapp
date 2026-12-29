<script setup lang="ts">
import { computed } from 'vue'

export type ProgressTone = 'brand' | 'success' | 'amber' | 'danger'
export type ProgressSize = 'sm' | 'md'

const {
  value,
  max = 100,
  label,
  tone = 'brand',
  size = 'md',
} = defineProps<{
  value: number
  max?: number
  /** Accessible name (required: a bar without one is read as "progress indicator" of nothing). */
  label: string
  tone?: ProgressTone
  size?: ProgressSize
}>()

const tones: Record<ProgressTone, string> = {
  brand: 'bg-primary',
  success: 'bg-success',
  amber: 'bg-amber',
  danger: 'bg-danger',
}

const sizes: Record<ProgressSize, string> = {
  sm: 'h-1',
  md: 'h-2',
}

// Clamped to 0–max, so assistive tech never reads a value outside the range
const now = computed(() => Math.min(Math.max(value, 0), Math.max(max, 0)))

// 0–100 %; max <= 0 draws an empty bar instead of dividing by zero
const percent = computed(() => (max <= 0 ? 0 : (now.value / max) * 100))
</script>

<template>
  <div
    role="progressbar"
    aria-valuemin="0"
    :aria-valuemax="max"
    :aria-valuenow="now"
    :aria-label="label"
    :class="['w-full overflow-hidden rounded-full bg-surface-subtle', sizes[size]]"
  >
    <div
      data-part="fill"
      :class="['h-full rounded-full motion-safe:transition-[width]', tones[tone]]"
      :style="{ width: `${percent}%` }"
    />
  </div>
</template>
