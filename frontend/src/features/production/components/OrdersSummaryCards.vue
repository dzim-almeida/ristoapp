<script setup lang="ts">
import { CircleCheck, CircleX, Clock } from '@lucide/vue'
import { computed } from 'vue'

import { BaseStatCard } from '@/shared/components'

import type { OrdersSummary } from '../types'

const { summary, loading, error } = defineProps<{
  summary: OrdersSummary | null
  loading: boolean
  /** The error itself shows once, by the table: the cards only show "—". */
  error: boolean
}>()

const unavailable = computed(() => error || !summary)
</script>

<template>
  <div class="@container">
    <!-- Three cards side by side when they fit, as the Figma (480:538); "hoje" is the browser's day -->
    <ul data-part="summary" class="grid grid-cols-1 gap-4 @3xl:grid-cols-3">
      <li>
        <BaseStatCard
          label="Ordens pendentes"
          :value="unavailable ? '—' : summary!.pending_count"
          :icon="Clock"
          tone="amber"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard
          label="Concluídas hoje"
          :value="unavailable ? '—' : summary!.completed_count"
          :icon="CircleCheck"
          tone="success"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard
          label="Canceladas hoje"
          :value="unavailable ? '—' : summary!.cancelled_count"
          :icon="CircleX"
          tone="brand"
          :loading="loading"
        />
      </li>
    </ul>
  </div>
</template>
