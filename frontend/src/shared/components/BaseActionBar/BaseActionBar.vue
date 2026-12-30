<script setup lang="ts">
// At the end of the content; sticks to the bottom of the window while the page is taller (UI 18).
// No comment before the root element: it would turn the template into a fragment and attributes would not fall through
withDefaults(
  defineProps<{
    /** Sticks to the bottom of the window while the page is taller than the screen; false keeps it at the end of the content. */
    sticky?: boolean
    /** Accessible name of the group of actions; without it the bar has no role. */
    label?: string
  }>(),
  { sticky: true },
)

defineSlots<{
  /** A destructive or leaving action (Descartar, Excluir, Cancelar, Voltar). */
  start?(): unknown
  /** A short state text ("Alterações não salvas"). */
  status?(): unknown
  /** The forward actions, the secondary before the primary. */
  end?(): unknown
}>()
</script>

<template>
  <div
    data-action-bar
    :role="label ? 'group' : undefined"
    :aria-label="label"
    :class="['rounded-2xl border border-border/90 bg-surface p-4 shadow-popover', sticky && 'sticky bottom-4 z-10']"
  >
    <!-- On a phone: the status on top, then start and end side by side when they fit, one per line otherwise.
         With two forward actions everything keeps one line each, in the order of the slots.
         An empty status leaves the flow, so it takes no line, and stays there to be read when it changes -->
    <div class="flex flex-wrap gap-3 sm:flex-nowrap sm:items-center sm:justify-between">
      <div v-if="$slots.start" data-part="start" class="flex flex-col gap-3 max-sm:grow sm:flex-row max-sm:*:w-full">
        <slot name="start" />
      </div>
      <p v-if="$slots.status" data-part="status" class="text-sm text-text-body max-sm:w-full max-sm:not-has-[+*>button:nth-of-type(2)]:order-first max-sm:empty:absolute" aria-live="polite"><slot name="status" /></p>
      <div v-if="$slots.end" data-part="end" class="flex flex-col-reverse gap-3 max-sm:grow max-sm:has-[>button:nth-of-type(2)]:w-full sm:ml-auto sm:flex-row max-sm:*:w-full">
        <slot name="end" />
      </div>
    </div>
  </div>
</template>
