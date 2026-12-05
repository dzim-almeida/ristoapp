<script setup lang="ts">
// "Período do painel" (Transactions 21 §5): the exact instants of a dashboard shortcut, shown above
// the table of both tabs, with "Limpar" back to the default period.
import { CalendarClock } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseButton } from '@/shared/components'

import { panelPeriodText } from '../utils'

const { from, to } = defineProps<{
  /** ISO 8601 instants, start inclusive and end exclusive. */
  from: string
  to: string
}>()

const emit = defineEmits<{ clear: [] }>()

const text = computed(() => `Período do painel: ${panelPeriodText(from, to)}`)
</script>

<template>
  <div data-part="panel-period" class="flex flex-wrap items-center gap-x-3 gap-y-2">
    <!-- The badge never wraps by default; on a phone the dates would be cut by the card -->
    <BaseBadge tone="info" size="md" :icon="CalendarClock" class="max-w-full whitespace-normal!">{{ text }}</BaseBadge>
    <span class="text-xs text-text-muted">O dia do painel vira às 4 h.</span>
    <BaseButton variant="ghost" size="sm" @click="emit('clear')">Limpar</BaseButton>
  </div>
</template>
