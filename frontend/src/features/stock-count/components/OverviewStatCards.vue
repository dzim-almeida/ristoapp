<script setup lang="ts">
import { CalendarClock, CircleCheck, ClipboardCheck, Play } from '@lucide/vue'
import { computed } from 'vue'

import { BaseStatCard } from '@/shared/components'

import type { Overview } from '../types'

const { overview, loading, error } = defineProps<{
  overview: Overview | null
  loading: boolean
  /** The cards show "—" and the table stays (§10). */
  error: boolean
}>()

const unavailable = computed(() => error || !overview)
const value = (read: (data: Overview) => number): number | string => (unavailable.value || !overview ? '—' : read(overview))
</script>

<template>
  <div class="@container">
    <!-- Two by two on a tablet and four side by side when they fit (frame 13). On a phone one per row,
         as the other screens: two by two would cut the labels ("PROGR...") -->
    <ul data-part="indicators" class="grid grid-cols-1 gap-4 @md:grid-cols-2 @3xl:grid-cols-4">
      <li>
        <BaseStatCard label="Programadas hoje" :value="value((data) => data.scheduled_today)" :icon="CalendarClock" tone="brand" :loading="loading" />
      </li>
      <li>
        <BaseStatCard label="Em andamento" :value="value((data) => data.in_progress)" :icon="Play" tone="amber" :loading="loading" />
      </li>
      <li>
        <BaseStatCard
          label="Aguardando validação"
          :value="value((data) => data.awaiting_validation)"
          :icon="ClipboardCheck"
          tone="violet"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard
          label="Concluídas no mês"
          :value="value((data) => data.completed_this_month)"
          :icon="CircleCheck"
          tone="success"
          :loading="loading"
        />
      </li>
    </ul>
  </div>
</template>
