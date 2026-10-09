<script setup lang="ts">
import { RadioGroupItem } from 'reka-ui'
import { computed, inject, onUnmounted, useId, watch, type Component } from 'vue'

import BaseIconTile, { type IconTileTone } from '../BaseIconTile/BaseIconTile.vue'
import { OPTION_CARD_GROUP } from './option-card-context'

const {
  value,
  title,
  description,
  icon,
  tone = 'neutral',
  disabled = false,
} = defineProps<{
  value: string
  title: string
  /** Text under the title, linked with aria-describedby. */
  description?: string
  icon?: Component
  /** Color of the icon and of the selected state: each option keeps its own (UI-04 D5). */
  tone?: IconTileTone
  /** Focusable and never selected (UI-04 §8). */
  disabled?: boolean
}>()

const group = inject(OPTION_CARD_GROUP, null)
const descriptionId = useId()

watch(() => disabled, (current) => group?.setDisabled(value, current), { immediate: true })
onUnmounted(() => group?.setDisabled(value, false))

// Selected: soft background and a 2 px border in the option's tone, the second pixel
// drawn inside (ring-inset) so the card keeps its size (UI-04 §10.6)
const selectedTones: Record<IconTileTone, string> = {
  brand: 'border-primary-soft-border bg-primary-soft ring-primary-soft-border',
  neutral: 'border-border-strong bg-surface-muted ring-border-strong',
  violet: 'border-violet-border bg-violet-soft ring-violet-border',
  amber: 'border-amber-border bg-amber-soft ring-amber-border',
}

const radioTones: Record<IconTileTone, string> = {
  brand: 'border-primary bg-primary',
  neutral: 'border-text bg-text',
  violet: 'border-violet bg-violet',
  amber: 'border-amber bg-amber',
}

// Measures of the role cards (Figma 225:619): 12 px radius, 16 px padding. Two columns:
// the mark sits in the first row, right; without an icon the text shares that row,
// so no empty row is left above the title (inventory valuation cards)
const checked = computed(() => group?.selected.value === value)
const invalid = computed(() => Boolean(group?.invalid.value))
</script>

<template>
  <RadioGroupItem as-child :value="value">
    <button
      type="button"
      :aria-disabled="disabled || undefined"
      :aria-describedby="description ? descriptionId : undefined"
      :class="[
        'relative grid h-full w-full grid-cols-[1fr_auto] content-start items-start gap-x-3 gap-y-3 rounded-xl border p-4 text-left transition-colors',
        'outline-none focus-visible:ring-4 focus-visible:ring-focus-ring motion-reduce:transition-none',
        checked
          ? ['ring-1 ring-inset', selectedTones[tone]]
          : invalid
            ? 'border-danger bg-surface'
            : 'border-border bg-surface hover:border-border-strong',
        'aria-disabled:cursor-not-allowed aria-disabled:opacity-60 aria-disabled:hover:border-border',
      ]"
      @click="disabled && $event.preventDefault()"
    >
      <BaseIconTile v-if="icon" :icon="icon" :tone="tone" class="col-start-1 row-start-1" />
      <!-- The radio mark: a filled circle besides the color, so the state is not color only -->
      <span
        data-part="mark"
        aria-hidden="true"
        :class="[
          'col-start-2 row-start-1 flex size-4.5 shrink-0 items-center justify-center rounded-full border',
          checked ? radioTones[tone] : 'border-border-control bg-surface',
        ]"
      >
        <span v-if="checked" class="size-1.5 rounded-full bg-white" />
      </span>
      <span data-part="text" :class="['flex min-w-0 flex-col gap-1.5', icon ? 'col-span-2' : 'col-start-1 row-start-1']">
        <span class="text-sm font-bold text-text">{{ title }}</span>
        <!-- text-muted (Figma) on white; text-body on the tinted selected background, where
             text-muted falls below 4.5:1 (axe) -->
        <span
          v-if="description"
          :id="descriptionId"
          :class="['text-xs leading-relaxed', checked ? 'text-text-body' : 'text-text-muted']"
        >{{ description }}</span>
      </span>
    </button>
  </RadioGroupItem>
</template>
