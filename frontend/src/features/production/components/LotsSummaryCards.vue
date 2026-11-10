<script setup lang="ts">
import { CircleCheck, CircleX, Clock } from '@lucide/vue'
import { computed } from 'vue'

import { BaseStatCard } from '@/shared/components'

import type { LotsSummary } from '../types'

const { summary, loading, error } = defineProps<{
  summary: LotsSummary | null
  loading: boolean
  /** The error itself shows once, by the table: the cards only show "—". */
  error: boolean
}>()

const unavailable = computed(() => error || !summary)
</script>

<template>
  <div class="@container">
    <!-- Frame 533-2: three cards; no hint line, as the cards of the overview (Production 04) -->
    <ul data-part="lots-summary" class="grid grid-cols-1 gap-4 @3xl:grid-cols-3">
      <li>
        <BaseStatCard label="Lotes válidos" :value="unavailable ? '—' : summary!.valid_count" :icon="CircleCheck" tone="success" :loading="loading" />
      </li>
      <li>
        <BaseStatCard label="Vencem em 24 h" :value="unavailable ? '—' : summary!.expiring_count" :icon="Clock" tone="amber" :loading="loading" />
      </li>
      <li>
        <BaseStatCard
          label="Vencidos com saldo"
          :value="unavailable ? '—' : summary!.expired_with_balance_count"
          :icon="CircleX"
          tone="brand"
          :loading="loading"
        />
      </li>
    </ul>
  </div>
</template>
