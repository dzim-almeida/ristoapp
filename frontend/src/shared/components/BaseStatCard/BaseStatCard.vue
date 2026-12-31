<script setup lang="ts">
import { computed, type Component } from 'vue'

import BaseIconTile, { type IconTileTone } from '../BaseIconTile/BaseIconTile.vue'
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
} = defineProps<{
  /** "Administradores" */
  label: string
  value: number | string
  /** Decorative icon in a tile at the right. */
  icon: Component
  tone?: IconTileTone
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
}>()

defineSlots<{
  /** In place of the caption text, for a caption with its own color and icon ("contado há…", I02). */
  caption?(): unknown
}>()

const NUMBER = new Intl.NumberFormat('pt-BR')

const display = computed(() => (typeof value === 'number' ? NUMBER.format(value) : value))
// "R$ 100.000,00" is the longest that fits beside the icon at 20 px in four cards at 1280 px
const FIT_CHARS = 13
const size = computed(() => (fit && String(display.value).length > FIT_CHARS ? 'text-base leading-7' : 'text-xl'))
</script>

<template>
  <div :class="['flex h-full flex-col items-start gap-3 rounded-xl border border-border/80 bg-surface p-5', compact && 'max-sm:gap-2 max-sm:p-4']">
    <!-- Measures of the Movements Figma (317:1256, UI-07 §6.4): 12 px radius, 20 px padding inside
         the border, no shadow, the icon at the top right. An indicator only: the toggle variant left
         with the "Abaixo do mínimo" button (UI-05 revision 8). h-full: the cards of a row keep one
         height (revision 6). Label and value are a pair: a row of indicators is a list built by
         whoever uses them -->
    <div class="flex w-full items-start justify-between gap-2">
      <dl class="flex min-w-0 flex-col gap-1">
        <dt :class="['truncate text-2xs font-semibold tracking-wider text-text-muted uppercase', compact && 'max-sm:whitespace-normal']">{{ label }}</dt>
        <dd :class="[size, 'font-bold text-text tabular-nums', fit && 'whitespace-nowrap']">
          <BaseSkeleton v-if="loading" width="w-10" height="h-7" />
          <template v-else>
            {{ display }} <span v-if="suffix" data-part="suffix" class="text-xs font-medium text-text-muted">{{ suffix }}</span>
          </template>
        </dd>
      </dl>
      <BaseIconTile :icon="icon" :tone="tone" size="sm" look="soft" :class="compact && 'max-sm:hidden'" />
    </div>
    <!-- The caption of the sales cards (Sales 10): 12 px under the row, as the Figma 640:2 -->
    <div v-if="$slots.caption" data-part="caption" class="max-w-full text-xs"><slot name="caption" /></div>
    <p v-else-if="caption" data-part="caption" :class="['max-w-full truncate text-xs text-text-muted', compact && 'max-sm:whitespace-normal']">{{ caption }}</p>
  </div>
</template>
