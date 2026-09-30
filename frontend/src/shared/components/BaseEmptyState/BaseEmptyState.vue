<script setup lang="ts">
import type { Component } from 'vue'

import BaseIconTile from '../BaseIconTile/BaseIconTile.vue'

export type EmptyStateHeading = 'h1' | 'h2' | 'h3'

withDefaults(
  defineProps<{
    title: string
    description?: string
    /** Becomes a brand BaseIconTile above the title (decorative). */
    icon?: Component
    /** h1 when the notice is the whole page (module under construction, not found). */
    as?: EmptyStateHeading
  }>(),
  { as: 'h2' },
)
</script>

<template>
  <div class="mx-auto flex max-w-md flex-col items-center py-16 text-center sm:py-24">
    <!-- Areas without content: module under construction, page not found and, later,
         empty tables ("Nenhum item cadastrado") (NAV-01 §10.3) -->
    <BaseIconTile v-if="icon" :icon="icon" />
    <component :is="as" :class="['font-heading text-xl font-semibold text-text', icon && 'mt-5']">
      {{ title }}
    </component>
    <p v-if="description" class="mt-2 text-sm text-text-body">{{ description }}</p>
    <slot />
    <div v-if="$slots.actions" class="mt-6 flex flex-wrap justify-center gap-3">
      <slot name="actions" />
    </div>
  </div>
</template>
