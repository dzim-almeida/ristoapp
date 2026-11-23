<script setup lang="ts">
import { Check } from '@lucide/vue'

const { steps, current } = defineProps<{
  /** "Envio", "Pareamento"... (4 steps for a file, 3 for the manual entry). */
  steps: string[]
  /** 1-based. */
  current: number
}>()
</script>

<template>
  <nav aria-label="Etapas do lançamento" class="flex flex-col gap-2">
    <ol class="flex gap-2">
      <li
        v-for="(step, index) in steps"
        :key="step"
        :aria-current="index + 1 === current ? 'step' : undefined"
        class="flex min-w-0 flex-1 flex-col gap-1.5"
      >
        <span aria-hidden="true" :class="['h-1 rounded-full', index + 1 <= current ? 'bg-primary' : 'bg-border']" />
        <span :class="['flex min-w-0 items-center gap-1 text-xs', index + 1 === current ? 'font-semibold text-text' : 'text-text-muted']">
          <!-- A step already done carries a check, as in the review frame (653:327) -->
          <Check v-if="index + 1 < current" data-part="done" class="size-3.5 shrink-0 text-success" aria-hidden="true" />
          <span class="truncate">{{ step }}</span>
        </span>
      </li>
    </ol>
    <p data-part="step-count" class="text-xs text-text-muted">Etapa {{ current }} de {{ steps.length }}</p>
  </nav>
</template>
