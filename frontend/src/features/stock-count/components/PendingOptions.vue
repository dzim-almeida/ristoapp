<script setup lang="ts">
// The "Como resolver" block of F14n-A2 (1848:7994, 1848:8008): the options as in the frame, with the radio at
// the left, the "Sugerida" tag inside the card and a red border on a red wash when chosen (pending item 5).
import { ref } from 'vue'

import { BaseBadge } from '@/shared/components'

export interface PendingOption {
  value: string
  title: string
  description: string
  /** The validator's hint: only a tag, the choice starts empty. */
  suggested?: boolean
}

const { options } = defineProps<{ options: PendingOption[] }>()
const model = defineModel<string | null>({ default: null })

// A radio group by hand (reka-ui stays inside the shared components): one tab stop, arrows move and choose
const group = ref<HTMLElement | null>(null)
const tabbable = (value: string, index: number) => (model.value === null ? index === 0 : model.value === value)
function move(event: KeyboardEvent, step: 1 | -1): void {
  const radios = Array.from(group.value?.querySelectorAll<HTMLElement>('[role="radio"]') ?? [])
  const next = radios[(radios.indexOf(event.currentTarget as HTMLElement) + step + radios.length) % radios.length]
  next?.focus()
  next?.click()
}
</script>

<template>
  <div data-part="how-to-resolve" class="flex flex-col gap-2">
    <p id="how-to-resolve-label" class="text-2xs font-semibold tracking-wider text-text-muted uppercase">Como resolver</p>
    <div ref="group" role="radiogroup" aria-labelledby="how-to-resolve-label" class="flex flex-col gap-2">
      <button
        v-for="(option, index) in options"
        :key="option.value"
        type="button"
        role="radio"
        :aria-checked="model === option.value"
        :tabindex="tabbable(option.value, index) ? 0 : -1"
        :data-state-checked="model === option.value || undefined"
        :class="[
          'flex w-full items-center gap-3 rounded-xl border px-4 py-3 text-left transition-colors outline-none focus-visible:ring-4 focus-visible:ring-focus-ring motion-reduce:transition-none',
          model === option.value ? 'border-primary bg-danger-soft' : 'border-border bg-surface hover:border-border-strong',
        ]"
        @click="model = option.value"
        @keydown.down.prevent="move($event, 1)"
        @keydown.right.prevent="move($event, 1)"
        @keydown.up.prevent="move($event, -1)"
        @keydown.left.prevent="move($event, -1)"
      >
        <span
          aria-hidden="true"
          :class="['flex size-4.5 shrink-0 items-center justify-center rounded-full border-2', model === option.value ? 'border-primary' : 'border-border-control']"
        >
          <span v-if="model === option.value" class="size-2 rounded-full bg-primary" />
        </span>
        <span class="flex min-w-0 flex-1 flex-col gap-0.5">
          <span class="text-sm font-semibold text-text">{{ option.title }}</span>
          <span class="text-xs text-text-muted">{{ option.description }}</span>
        </span>
        <BaseBadge v-if="option.suggested" data-part="suggested" tone="amber" size="sm">Sugerida</BaseBadge>
      </button>
    </div>
  </div>
</template>
