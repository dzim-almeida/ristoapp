<script setup lang="ts">
import { Calendar, ChevronDown } from '@lucide/vue'
import { computed } from 'vue'

import { BaseSkeleton } from '@/shared/components'

import type { SelectedPeriod } from '../../types'
import { periodDates, periodTitle } from '../../utils'

// Stays in the page while another period loads, so the focus is never lost
const { selected } = defineProps<{ selected: SelectedPeriod | undefined }>()

const title = computed(() => selected && periodTitle(selected))
const dates = computed(() => selected && periodDates(selected))
const name = computed(() => (selected ? `Período: ${[title.value, dates.value].filter(Boolean).join(', ')}` : 'Período: carregando'))
</script>

<template>
  <button
    type="button"
    aria-haspopup="dialog"
    :aria-label="name"
    :aria-busy="!selected || undefined"
    :aria-disabled="!selected || undefined"
    class="inline-flex h-11 max-w-full items-center gap-2.5 rounded-xl border border-border bg-surface px-3.5 text-left transition-colors hover:bg-surface-muted focus-visible:border-focus-border focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none aria-busy:cursor-wait max-sm:w-full motion-reduce:transition-none"
  >
    <Calendar class="size-4.5 shrink-0 text-text-body" aria-hidden="true" />
    <template v-if="selected">
      <span class="truncate text-sm font-semibold text-text max-sm:flex-1">{{ title }}</span>
      <template v-if="dates">
        <span class="h-4 w-px shrink-0 bg-border max-sm:hidden" aria-hidden="true" />
        <span class="shrink-0 text-caption text-text-body">{{ dates }}</span>
      </template>
    </template>
    <BaseSkeleton v-else width="w-56 max-sm:flex-1" />
    <ChevronDown class="size-4.5 shrink-0 text-text-body" aria-hidden="true" />
  </button>
</template>
