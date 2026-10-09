<script setup lang="ts">
import type { Component } from 'vue'

import BaseIconTile from '../BaseIconTile/BaseIconTile.vue'

withDefaults(
  defineProps<{
    title: string
    description?: string
    /** Rendered as a brand BaseIconTile at the left. */
    icon?: Component
    /** Heading level, so the page hierarchy stays correct. */
    as?: 'h2' | 'h3' | 'h4'
  }>(),
  { as: 'h2' },
)

defineSlots<{
  /** Element at the right (the "Fiscal" badge). */
  aside?(): unknown
}>()
</script>

<template>
  <div class="flex items-start gap-3 border-b border-divider pb-2.5">
    <BaseIconTile v-if="icon" :icon="icon" size="sm" />
    <div class="min-w-0 flex-1 space-y-1">
      <component :is="as" class="font-heading text-sm font-bold text-text">{{ title }}</component>
      <p v-if="description" class="text-xs text-text-muted">{{ description }}</p>
    </div>
    <slot name="aside" />
  </div>
</template>
