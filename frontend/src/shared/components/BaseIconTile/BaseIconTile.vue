<script setup lang="ts">
import type { Component } from 'vue'

export type IconTileTone = 'brand' | 'neutral' | 'violet' | 'amber' | 'success'
export type IconTileSize = 'sm' | 'md'
/** outline: today's tile, with a border; soft and solid: the Movements Figma (UI-07 §6.3). */
export type IconTileLook = 'outline' | 'soft' | 'solid'

withDefaults(
  defineProps<{
    icon: Component
    tone?: IconTileTone
    size?: IconTileSize
    look?: IconTileLook
  }>(),
  { tone: 'brand', size: 'md', look: 'outline' },
)

const tones: Record<IconTileLook, Record<IconTileTone, string>> = {
  outline: {
    brand: 'border-primary-soft-border bg-primary-soft text-primary',
    neutral: 'border-border bg-surface text-text',
    // Indicators and role options of the team screens (UI-04 §10.11)
    violet: 'border-violet-border bg-violet-soft text-violet',
    amber: 'border-amber-border bg-amber-soft text-amber',
    success: 'border-success-border bg-success-soft text-success',
  },
  // Indicators and type cards of Movements (Figma 317:1263, 317:1016): no border
  soft: {
    brand: 'bg-danger-soft text-primary',
    neutral: 'bg-surface-subtle text-text-body',
    violet: 'bg-violet-soft text-violet',
    amber: 'bg-amber-soft text-amber',
    // Decorative icon: the meaning is in the title next to it
    success: 'bg-success-soft text-success',
  },
  // The chosen type card (Figma 317:1016, 317:442)
  solid: {
    brand: 'bg-primary text-white',
    neutral: 'bg-text-body text-white',
    violet: 'bg-violet text-white',
    amber: 'bg-amber text-white',
    success: 'bg-success text-white',
  },
}

const shapes: Record<IconTileLook, string> = {
  outline: 'rounded-xl border',
  soft: 'rounded-lg',
  solid: 'rounded-lg',
}

const sizes: Record<IconTileSize, { tile: string; icon: string }> = {
  sm: { tile: 'size-8', icon: 'size-4' },
  md: { tile: 'size-10', icon: 'size-5' },
}
</script>

<template>
  <span
    aria-hidden="true"
    :class="['inline-flex shrink-0 items-center justify-center', shapes[look], tones[look][tone], sizes[size].tile]"
  >
    <!-- Decorative: the meaning is in the title next to it -->
    <component :is="icon" :class="sizes[size].icon" />
  </span>
</template>
