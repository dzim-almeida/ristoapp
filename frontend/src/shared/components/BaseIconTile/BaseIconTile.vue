<script setup lang="ts">
import type { Component } from 'vue'

export type IconTileTone = 'brand' | 'neutral' | 'violet' | 'amber'
export type IconTileSize = 'sm' | 'md'

withDefaults(
  defineProps<{
    icon: Component
    tone?: IconTileTone
    size?: IconTileSize
  }>(),
  { tone: 'brand', size: 'md' },
)

const tones: Record<IconTileTone, string> = {
  brand: 'border-primary-soft-border bg-primary-soft text-primary',
  neutral: 'border-border bg-surface text-text',
  // Indicators and role options of the team screens (UI-04 §10.11)
  violet: 'border-violet-border bg-violet-soft text-violet',
  amber: 'border-amber-border bg-amber-soft text-amber',
}

const sizes: Record<IconTileSize, { tile: string; icon: string }> = {
  sm: { tile: 'size-8', icon: 'size-4' },
  md: { tile: 'size-10', icon: 'size-5' },
}
</script>

<template>
  <span
    aria-hidden="true"
    :class="[
      'inline-flex shrink-0 items-center justify-center rounded-xl border',
      tones[tone],
      sizes[size].tile,
    ]"
  >
    <!-- Decorative: the meaning is in the title next to it -->
    <component :is="icon" :class="sizes[size].icon" />
  </span>
</template>
