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
}>()

const NUMBER = new Intl.NumberFormat('pt-BR')

const display = computed(() => (typeof value === 'number' ? NUMBER.format(value) : value))
</script>

<template>
  <div class="flex h-full items-center justify-between gap-4 rounded-xl border border-border/90 bg-surface p-4 shadow-field">
    <!-- An indicator only: the toggle variant left with the "Abaixo do mínimo" button (UI-05
         revision 8). h-full: the cards of a row keep one height (revision 6) -->
    <!-- Measures of the "Gestão de Equipe" indicators (Figma 225:114): 12 px radius, 16 px padding -->
    <!-- Label and value are a pair: a row of indicators is a list built by whoever uses them -->
    <dl class="flex min-w-0 flex-col gap-1">
      <dt class="truncate text-xs font-medium text-text-muted">{{ label }}</dt>
      <dd class="text-2xl font-bold text-text tabular-nums">
        <BaseSkeleton v-if="loading" width="w-10" height="h-8" />
        <template v-else>
          {{ display }} <span v-if="suffix" data-part="suffix" class="text-sm font-medium text-text-muted">{{ suffix }}</span>
        </template>
      </dd>
    </dl>
    <BaseIconTile :icon="icon" :tone="tone" />
  </div>
</template>
