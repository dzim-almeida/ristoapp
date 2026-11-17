<script setup lang="ts">
import { Check } from '@lucide/vue'

const { steps, current } = defineProps<{
  /** The names of the steps of a device dialog ("Dados", "Responsável e PIN"). */
  steps: string[]
  /** 1-based. */
  current: number
}>()
</script>

<template>
  <!-- The bars of the device dialogs (previews 02 to 11 and 25); the change is announced -->
  <div data-part="steps" class="flex flex-col gap-2">
    <ol class="grid gap-2" :style="{ gridTemplateColumns: `repeat(${steps.length}, minmax(0, 1fr))` }">
      <li v-for="(step, index) in steps" :key="step" class="flex min-w-0 flex-col gap-1.5" :aria-current="index + 1 === current ? 'step' : undefined">
        <span class="h-1 rounded-full" :class="index + 1 <= current ? 'bg-primary' : 'bg-surface-strong'" aria-hidden="true" />
        <span class="flex items-center gap-1 truncate text-xs" :class="index + 1 === current ? 'font-semibold text-text' : 'text-text-muted'">
          <Check v-if="index + 1 < current" class="size-3.5 shrink-0 text-success" aria-hidden="true" />
          {{ step }}
        </span>
      </li>
    </ol>
    <p class="text-xs text-text-muted" aria-live="polite">Etapa {{ current }} de {{ steps.length }}</p>
  </div>
</template>
