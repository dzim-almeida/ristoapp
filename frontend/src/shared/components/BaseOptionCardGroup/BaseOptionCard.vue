<script setup lang="ts">
import { RadioGroupItem } from 'reka-ui'
import { computed, inject, onUnmounted, useId, useSlots, watch, type Component } from 'vue'

import BaseIconTile, { type IconTileTone } from '../BaseIconTile/BaseIconTile.vue'
import { OPTION_CARD_GROUP } from './option-card-context'

const {
  value,
  title,
  description,
  icon,
  tone = 'neutral',
  emphasis = 'soft',
  disabled = false,
} = defineProps<{
  value: string
  title: string
  /** Text under the title, linked with aria-describedby. */
  description?: string
  icon?: Component
  /** Color of the icon and of the selected state: each option keeps its own (UI-04 D5). */
  tone?: IconTileTone
  /** strong: the selected border in the solid tone, as the compact cards (recipe type, manual
   * test 2026-10-26). */
  emphasis?: 'soft' | 'strong'
  /** Focusable and never selected (UI-04 §8). */
  disabled?: boolean
}>()

defineSlots<{
  /** Badge beside the radio mark, in the first row ("Avisa depois de 9 dias", Sales 10). Not in compact cards. */
  badge?(): unknown
}>()

const slots = useSlots()
const group = inject(OPTION_CARD_GROUP, null)
const descriptionId = useId()

watch(() => disabled, (current) => group?.setDisabled(value, current), { immediate: true })
onUnmounted(() => group?.setDisabled(value, false))

// Selected: soft background and a 2 px border in the option's tone, the second pixel
// drawn inside (ring-inset) so the card keeps its size (UI-04 §10.6)
const selectedTones: Record<IconTileTone, string> = {
  success: 'border-success-border bg-success-soft ring-success-border',
  brand: 'border-primary-soft-border bg-primary-soft ring-primary-soft-border',
  neutral: 'border-border-strong bg-surface-muted ring-border-strong',
  violet: 'border-violet-border bg-violet-soft ring-violet-border',
  amber: 'border-amber-border bg-amber-soft ring-amber-border',
}

const strongSelectedTones: Record<IconTileTone, string> = {
  success: 'border-success bg-success-soft ring-success',
  brand: 'border-primary bg-danger-soft ring-primary',
  neutral: 'border-text-body bg-surface-muted ring-text-body',
  violet: 'border-violet bg-violet-soft ring-violet',
  amber: 'border-amber bg-amber-soft ring-amber',
}

const radioTones: Record<IconTileTone, string> = {
  success: 'border-success bg-success',
  brand: 'border-primary bg-primary',
  neutral: 'border-text bg-text',
  violet: 'border-violet bg-violet',
  amber: 'border-amber bg-amber',
}

// Measures of the role cards (Figma 225:619): 12 px radius, 16 px padding. Two columns:
// the mark sits in the first row, right; without an icon the text shares that row,
// so no empty row is left above the title (inventory valuation cards)
// Compact (Figma 317:1015, UI-07 §6.5): the choice is a 2 px border in the tone and a solid icon,
// with no radio mark; 1 px less padding keeps the card the same size
const compactSelected: Record<IconTileTone, { card: string; title: string; description: string }> = {
  success: { card: 'border-success bg-success-soft/70', title: 'text-success-text', description: 'text-success-text' },
  // The Figma red on red-50 is 4.4:1 in 10 to 11 px, below AA: the darker red (D3)
  brand: { card: 'border-primary bg-danger-soft', title: 'text-text', description: 'text-danger-text' },
  violet: { card: 'border-violet bg-violet-soft', title: 'text-violet', description: 'text-violet' },
  amber: { card: 'border-amber bg-amber-soft', title: 'text-amber', description: 'text-amber' },
  neutral: { card: 'border-text-body bg-surface-muted', title: 'text-text', description: 'text-text-body' },
}

const compact = computed(() => group?.size.value === 'compact')
const checked = computed(() => group?.selected.value === value)
const invalid = computed(() => Boolean(group?.invalid.value))
</script>

<template>
  <RadioGroupItem as-child :value="value">
    <button
      v-if="compact"
      type="button"
      :aria-disabled="disabled || undefined"
      :aria-describedby="description ? descriptionId : undefined"
      :class="[
        'flex h-full w-full items-center gap-2.5 rounded-xl text-left transition-colors',
        'outline-none focus-visible:ring-4 focus-visible:ring-focus-ring motion-reduce:transition-none',
        checked
          ? ['border-2 p-2.75', compactSelected[tone].card]
          : invalid
            ? 'border border-danger bg-surface p-3'
            : 'border border-border bg-surface p-3 hover:border-border-strong',
        'aria-disabled:cursor-not-allowed aria-disabled:opacity-60 aria-disabled:hover:border-border',
      ]"
      @click="disabled && $event.preventDefault()"
    >
      <BaseIconTile v-if="icon" :icon="icon" :tone="tone" size="sm" :look="checked ? 'solid' : 'soft'" />
      <span data-part="text" class="flex min-w-0 flex-col">
        <span :class="['truncate text-xs font-semibold', checked ? compactSelected[tone].title : 'text-text']">{{ title }}</span>
        <!-- text-muted, not the slate-400 of the Figma: 2.6:1 on white is below AA (D2) -->
        <span
          v-if="description"
          :id="descriptionId"
          :class="['truncate text-2xs', checked ? compactSelected[tone].description : 'text-text-muted']"
        >{{ description }}</span>
      </span>
    </button>
    <button
      v-else
      type="button"
      :aria-disabled="disabled || undefined"
      :aria-describedby="description ? descriptionId : undefined"
      :class="[
        'relative grid h-full w-full content-start items-start gap-x-3 gap-y-3 rounded-xl border p-4 text-left transition-colors',
        slots.badge ? 'grid-cols-[1fr_auto_auto]' : 'grid-cols-[1fr_auto]',
        'outline-none focus-visible:ring-4 focus-visible:ring-focus-ring motion-reduce:transition-none',
        checked
          ? ['ring-1 ring-inset', (emphasis === 'strong' ? strongSelectedTones : selectedTones)[tone]]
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
          slots.badge ? 'col-start-3 self-center' : 'col-start-2',
          'row-start-1 flex size-4.5 shrink-0 items-center justify-center rounded-full border',
          checked ? radioTones[tone] : 'border-border-control bg-surface',
        ]"
      >
        <span v-if="checked" class="size-1.5 rounded-full bg-white" />
      </span>
      <span
        data-part="text"
        :class="['flex min-w-0 flex-col gap-1.5', icon ? (slots.badge ? 'col-span-3' : 'col-span-2') : 'col-start-1 row-start-1']"
      >
        <span class="text-sm font-bold text-text">{{ title }}</span>
        <!-- text-muted (Figma) on white; text-body on the tinted selected background, where
             text-muted falls below 4.5:1 (axe) -->
        <span
          v-if="description"
          :id="descriptionId"
          :class="['text-xs leading-relaxed', checked ? 'text-text-body' : 'text-text-muted']"
        >{{ description }}</span>
      </span>
      <!-- After the text in reading order; the grid puts it beside the mark -->
      <span v-if="slots.badge" data-part="badge" class="col-start-2 row-start-1 self-center"><slot name="badge" /></span>
    </button>
  </RadioGroupItem>
</template>
