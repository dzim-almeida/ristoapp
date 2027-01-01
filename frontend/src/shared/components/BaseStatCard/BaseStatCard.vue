<script setup lang="ts">
import { computed, type Component } from 'vue'

import BaseIconTile, { type IndicatorTone } from '../BaseIconTile/BaseIconTile.vue'
import BaseSkeleton from '../BaseSkeleton/BaseSkeleton.vue'

const {
  label,
  value,
  icon,
  tone = 'neutral',
  loading = false,
  suffix,
  caption,
  compact = false,
  fit = false,
  size = 'md',
} = defineProps<{
  /** "Administradores" */
  label: string
  value: number | string
  /** Decorative icon in a tile at the right. */
  icon: Component
  tone?: IndicatorTone
  /** Skeleton in place of the value. */
  loading?: boolean
  /** Smaller text beside the value ("/ kg"), so a unit does not wrap it (UI-05 revision 6). */
  suffix?: string
  /** Line under the value and the icon ("Último: 03/11 a 09/11"), as the sales cards (Sales 10). */
  caption?: string
  /** For cards two by two on a phone: less padding, no icon, and label and caption wrap instead of being cut. */
  compact?: boolean
  /** For amounts: the value never breaks ("R$" apart from its number), and a long one is smaller. */
  fit?: boolean
  /** lg: the main numbers of the dashboard, 24 px and with no icon below 1024 px (UI 22). */
  size?: 'md' | 'lg'
}>()

defineSlots<{
  /** In place of the caption text, for a caption with its own color and icon ("contado há…", I02). */
  caption?(): unknown
}>()

const NUMBER = new Intl.NumberFormat('pt-BR')

const display = computed(() => (typeof value === 'number' ? NUMBER.format(value) : value))
// "R$ 100.000,00" is the longest that fits beside the icon at 20 px in four cards at 1280 px
const FIT_CHARS = 13
const isLong = computed(() => fit && String(display.value).length > FIT_CHARS)
const valueClass = computed(() => {
  if (size === 'lg') return isLong.value ? 'text-xl leading-8 max-sm:text-base max-sm:leading-7' : 'text-2xl max-sm:text-xl'
  return isLong.value ? 'text-base leading-7' : 'text-xl'
})
const cardClass = computed(() => [size === 'lg' ? 'p-4.5 max-sm:p-3.5' : 'p-5', compact && 'max-sm:gap-2 max-sm:p-4'])
</script>

<template>
  <div :class="['flex h-full flex-col items-start gap-3 rounded-xl border border-border/80 bg-surface', cardClass]">
    <!-- Measures of the Movements Figma (317:1256, UI-07 §6.4): 12 px radius, 20 px padding inside
         the border, no shadow, the icon at the top right. An indicator only: the toggle variant left
         with the "Abaixo do mínimo" button (UI-05 revision 8). h-full: the cards of a row keep one
         height (revision 6). Label and value are a pair: a row of indicators is a list built by
         whoever uses them -->
    <!-- lg (Figma 2233:950): the label sits on the line of the icon, which is out of the flow, so
         the value takes the whole width of the card -->
    <div :class="['flex w-full items-start justify-between gap-2', size === 'lg' && 'relative']">
      <dl class="flex min-w-0 flex-col gap-1">
        <dt :class="['truncate text-2xs font-semibold tracking-wider text-text-muted uppercase', compact && 'max-sm:whitespace-normal', size === 'lg' && 'lg:pr-10 lg:leading-8']">{{ label }}</dt>
        <dd :class="[valueClass, 'font-bold text-text tabular-nums', fit && 'whitespace-nowrap']">
          <BaseSkeleton v-if="loading" :width="size === 'lg' ? 'w-28' : 'w-10'" :height="size === 'lg' ? 'h-8 max-sm:h-7' : 'h-7'" />
          <template v-else>
            {{ display }} <span v-if="suffix" data-part="suffix" class="text-xs font-medium text-text-muted">{{ suffix }}</span>
          </template>
        </dd>
      </dl>
      <BaseIconTile :icon="icon" :tone="tone" size="sm" look="soft" :class="[compact && 'max-sm:hidden', size === 'lg' && 'absolute top-0 right-0 max-lg:hidden']" />
    </div>
    <!-- The caption of the sales cards (Sales 10): 12 px under the row, as the Figma 640:2 -->
    <div v-if="$slots.caption" data-part="caption" class="max-w-full text-xs"><slot name="caption" /></div>
    <p v-else-if="caption" data-part="caption" :class="['max-w-full truncate text-xs text-text-muted', compact && 'max-sm:whitespace-normal']">{{ caption }}</p>
  </div>
</template>
