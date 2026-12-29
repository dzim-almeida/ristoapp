<script setup lang="ts">
import { CircleCheck, ClipboardCheck, Play } from '@lucide/vue'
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
    <!-- Three side by side when they fit (frame 13 minus "Programadas hoje", Stock-Count 54). On a phone one per row -->
    <ul data-part="indicators" class="grid grid-cols-1 gap-4 @md:grid-cols-3">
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
