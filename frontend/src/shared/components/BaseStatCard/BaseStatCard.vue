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
  interactive = false,
  pressed = false,
} = defineProps<{
  /** "Administradores" */
  label: string
  value: number | string
  /** Decorative icon in a tile at the right. */
  icon: Component
  tone?: IconTileTone
  /** Skeleton in place of the value. */
  loading?: boolean
  /** Renders the card as a toggle button (aria-pressed) and emits click (UI-05 §6.4). */
  interactive?: boolean
  /** Pressed state of the toggle; only with interactive. */
  pressed?: boolean
}>()

defineEmits<{ click: [event: MouseEvent] }>()

const NUMBER = new Intl.NumberFormat('pt-BR')

const display = computed(() => (typeof value === 'number' ? NUMBER.format(value) : value))
</script>

<template>
  <button
    v-if="interactive"
    type="button"
    :aria-pressed="pressed"
    :disabled="loading"
    :class="[
      'flex items-center justify-between gap-4 rounded-xl border p-4 text-left shadow-field transition-colors',
      'cursor-pointer outline-none focus-visible:ring-4 focus-visible:ring-focus-ring motion-reduce:transition-none',
      'disabled:cursor-wait',
      pressed
        ? 'border-primary-soft-border bg-primary-soft ring-1 ring-primary-soft-border ring-inset'
        : 'border-border/90 bg-surface hover:border-border-strong',
    ]"
    @click="$emit('click', $event)"
  >
    <!-- Toggle: a button holds only phrasing content, so label and value are spans and the
         accessible name reads "Abaixo do mínimo 12" -->
    <span class="flex min-w-0 flex-col gap-1">
      <!-- text-body on the tinted pressed background, where text-muted falls below 4.5:1 (axe),
           as the selected BaseOptionCard -->
      <span :class="['truncate text-xs font-medium', pressed ? 'text-text-body' : 'text-text-muted']">{{ label }}</span>
      <span class="text-2xl font-bold text-text tabular-nums">
        <BaseSkeleton v-if="loading" width="w-10" height="h-8" />
        <template v-else>{{ display }}</template>
      </span>
    </span>
    <BaseIconTile :icon="icon" :tone="tone" />
  </button>
  <div v-else class="flex items-center justify-between gap-4 rounded-xl border border-border/90 bg-surface p-4 shadow-field">
    <!-- Measures of the "Gestão de Equipe" indicators (Figma 225:114): 12 px radius, 16 px padding -->
    <!-- Label and value are a pair: a row of indicators is a list built by whoever uses them -->
    <dl class="flex min-w-0 flex-col gap-1">
      <dt class="truncate text-xs font-medium text-text-muted">{{ label }}</dt>
      <dd class="text-2xl font-bold text-text tabular-nums">
        <BaseSkeleton v-if="loading" width="w-10" height="h-8" />
        <template v-else>{{ display }}</template>
      </dd>
    </dl>
    <BaseIconTile :icon="icon" :tone="tone" />
  </div>
</template>
