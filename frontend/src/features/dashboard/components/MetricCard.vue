<script setup lang="ts">
// A card of the top of the dashboard (Dashboard 08 §7.1): label, value and a line below (slot)
import type { Component } from 'vue'

import { BaseIconTile } from '@/shared/components'

defineProps<{ label: string; value: string; icon: Component; valueClass?: string }>()
</script>

<template>
  <article class="flex flex-col gap-3 rounded-xl border border-border bg-surface p-4">
    <div class="flex items-start justify-between gap-2">
      <p class="text-xs font-semibold tracking-wide text-text-muted uppercase">{{ label }}</p>
      <BaseIconTile :icon="icon" size="sm" tone="neutral" />
    </div>
    <p class="text-2xl font-bold" :class="valueClass ?? 'text-text'">{{ value }}</p>
    <slot />
  </article>
</template>
