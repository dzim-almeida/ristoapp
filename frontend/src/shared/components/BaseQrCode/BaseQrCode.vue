<script setup lang="ts">
import { create } from 'qrcode'
import { computed } from 'vue'

const props = defineProps<{
  value: string
  /** Text alternative ("QR Code do lote OP-2026-084"). */
  label: string
  /** Side in pixels on screen; without it the code fills its box (the label sizes it in mm). */
  size?: number
}>()

// One square per dark module, drawn from the matrix: no SVG text from a library goes
// into the page as HTML, and the code is ready on the first render (printing needs it).
const code = computed(() => {
  const { modules } = create(props.value, { errorCorrectionLevel: 'M' })
  const side = modules.size
  let path = ''
  for (let row = 0; row < side; row += 1) {
    for (let column = 0; column < side; column += 1) {
      if (modules.get(row, column)) path += `M${column} ${row}h1v1h-1z`
    }
  }
  return { side, path }
})
</script>

<template>
  <span
    role="img"
    :aria-label="label"
    :class="['inline-block shrink-0', size === undefined && 'size-full']"
    :style="size === undefined ? undefined : { width: `${size}px`, height: `${size}px` }"
  >
    <svg
      :viewBox="`0 0 ${code.side} ${code.side}`"
      aria-hidden="true"
      shape-rendering="crispEdges"
      class="block size-full"
    >
      <path :d="code.path" fill="currentColor" />
    </svg>
  </span>
</template>
