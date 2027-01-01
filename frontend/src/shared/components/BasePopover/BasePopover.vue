<script setup lang="ts">
import { PopoverContent, PopoverPortal, PopoverRoot, PopoverTrigger } from 'reka-ui'

export type PopoverAlign = 'start' | 'center' | 'end'

const open = defineModel<boolean>('open', { default: false })

const { label, align = 'end', width = 'w-110' } = defineProps<{
  /** Accessible name of the floating panel. */
  label: string
  align?: PopoverAlign
  /** Tailwind width class of the panel. */
  width?: string
}>()

defineSlots<{
  /** The button that opens the panel: one element, which takes the trigger's attributes. */
  trigger(): unknown
  default(): unknown
}>()
</script>

<template>
  <!-- The same measures as the BaseDateRangePicker's panel; it never grows past the window, and
       the scroll is inside it (UI 22 §4.3) -->
  <PopoverRoot v-model:open="open">
    <PopoverTrigger as-child>
      <slot name="trigger" />
    </PopoverTrigger>
    <PopoverPortal>
      <PopoverContent
        :aria-label="label"
        :align="align"
        :side-offset="8"
        :collision-padding="8"
        :class="[
          'z-50 max-h-(--reka-popover-content-available-height) max-w-[calc(100vw-1rem)] overflow-y-auto rounded-[14px] border border-border bg-surface p-2.5 shadow-popover outline-none',
          'data-[state=closed]:animate-popover-out data-[state=open]:animate-popover-in motion-reduce:animate-none',
          width,
        ]"
      >
        <slot />
      </PopoverContent>
    </PopoverPortal>
  </PopoverRoot>
</template>
