<script setup lang="ts">
import { ChevronRight } from '@lucide/vue'
import type { Component } from 'vue'
import { RouterLink, type RouteLocationRaw } from 'vue-router'

import BaseIconTile from '../BaseIconTile/BaseIconTile.vue'

defineProps<{
  to: RouteLocationRaw
  title: string
  description: string
  icon: Component
  /** null or absent: no status line (e.g. while it loads). */
  status?: NavCardStatus | null
}>()

const dotTones: Record<NavCardTone, string> = {
  ok: 'bg-success',
  attention: 'bg-strength-fair',
}
</script>

<script lang="ts">
/** ok: green dot; attention: orange dot, the page asks for an action (UI 17 §3). */
export type NavCardTone = 'ok' | 'attention'
export interface NavCardStatus {
  text: string
  tone: NavCardTone
}
</script>

<template>
  <RouterLink
    :to="to"
    class="flex h-full min-h-11 items-center gap-3 rounded-xl border border-border bg-surface p-4 transition-colors outline-none hover:border-border-strong focus-visible:ring-4 focus-visible:ring-focus-ring motion-reduce:transition-none"
  >
    <BaseIconTile :icon="icon" look="soft" />
    <span class="flex min-w-0 flex-1 flex-col gap-0.5">
      <span class="text-sm font-semibold text-text">{{ title }}</span>
      <span class="line-clamp-2 text-xs text-text-muted">{{ description }}</span>
      <span v-if="status" data-part="status" class="flex items-center gap-1.5 pt-1 text-xs font-medium text-text-body">
        <!-- Decorative: the text carries the state (UI 17 §4.1) -->
        <span aria-hidden="true" :class="['size-1.5 shrink-0 rounded-full', dotTones[status.tone]]" />
        {{ status.text }}
      </span>
    </span>
    <ChevronRight class="size-4 shrink-0 text-placeholder" aria-hidden="true" />
  </RouterLink>
</template>
