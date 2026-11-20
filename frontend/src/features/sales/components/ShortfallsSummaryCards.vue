<script setup lang="ts">
import { CalendarDays, CircleAlert, CircleCheck, FileText } from '@lucide/vue'
import { computed } from 'vue'

import { BaseStatCard } from '@/shared/components'

import type { ShortfallsSummary } from '../types'
import { itemsLabel, joinNames } from '../utils'

const { summary, loading } = defineProps<{ summary: ShortfallsSummary | null; loading: boolean }>()

const dash = (read: (data: ShortfallsSummary) => string | number) => (summary ? read(summary) : '—')
const oldestDay = computed(() => {
  const instant = summary?.oldest_confirmed_at
  if (!instant) return '—'
  const moment = new Date(instant)
  return `${String(moment.getDate()).padStart(2, '0')}/${String(moment.getMonth() + 1).padStart(2, '0')}/${moment.getFullYear()}`
})
</script>

<template>
  <div class="@container">
    <ul data-part="shortfall-cards" class="grid grid-cols-1 gap-4 @xl:grid-cols-2 @5xl:grid-cols-4">
      <li>
        <BaseStatCard
          label="Com divergência"
          :value="dash((data) => itemsLabel(data.items))"
          :caption="summary ? 'Pendentes de resolver' : undefined"
          :icon="CircleAlert"
          tone="brand"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard
          label="Lançamentos afetados"
          :value="dash((data) => data.postings)"
          :caption="summary?.posting_codes.length ? joinNames(summary.posting_codes) : undefined"
          :icon="FileText"
          tone="neutral"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard
          label="Mais antiga"
          :value="oldestDay"
          :caption="summary?.oldest_posting_code ? `Lançamento ${summary.oldest_posting_code}` : undefined"
          :icon="CalendarDays"
          tone="neutral"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard
          label="Podem ser resolvidas"
          :value="dash((data) => itemsLabel(data.resolvable_items))"
          :caption="summary ? 'Com saldo disponível agora' : undefined"
          :icon="CircleCheck"
          tone="success"
          :loading="loading"
        />
      </li>
    </ul>
  </div>
</template>
