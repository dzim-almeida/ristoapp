<script setup lang="ts">
export type SkeletonShape = 'line' | 'circle' | 'block'

const { shape = 'line', width, height } = defineProps<{
  shape?: SkeletonShape
  /** Tailwind width class (w-32, size-9); each shape has a default. */
  width?: string
  /** Tailwind height class (h-4); each shape has a default. */
  height?: string
}>()

const defaults: Record<SkeletonShape, { radius: string; width: string; height: string }> = {
  line: { radius: 'rounded-md', width: 'w-full', height: 'h-4' },
  circle: { radius: 'rounded-full', width: 'size-9', height: '' },
  block: { radius: 'rounded-xl', width: 'w-full', height: 'h-16' },
}
// Decorative: whoever shows it announces the loading (e.g. aria-busy on the table)
</script>

<template>
  <span
    aria-hidden="true"
    :class="[
      'block shrink-0 animate-pulse bg-surface-strong motion-reduce:animate-none',
      defaults[shape].radius,
      width ?? defaults[shape].width,
      height ?? defaults[shape].height,
    ]"
  />
</template>
