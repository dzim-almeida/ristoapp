<script setup lang="ts">
import { CircleCheck, CircleX, Clock, Hourglass } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseStatCard } from '@/shared/components'

import { useProductionApi } from '../composables/useProductionApi'
import { LOTS_ROUTE_NAME } from '../route'
import { LOT_STATUS_TO_URL } from '../schemas/lots-filters.schema'
import type { LotsSummary, OrdersSummary } from '../types'

const { routeName } = useProductionApi()
const {
  summary,
  lots = null,
  loading,
  error,
} = defineProps<{
  summary: OrdersSummary | null
  /** The expiry of the lots (D7): zero without lots. */
  lots?: LotsSummary | null
  loading: boolean
  /** The error itself shows once, by the table: the cards only show "—". */
  error: boolean
}>()

const unavailable = computed(() => error || !summary)
const LINK =
  'block h-full rounded-xl focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none [&>div]:transition-colors [&>div]:hover:border-primary/40'
</script>

<template>
  <div class="@container">
    <!-- M01: four cards, always visible; the two of expiry open the lots with the filter -->
    <ul data-part="summary" class="grid grid-cols-1 gap-4 @xl:grid-cols-2 @3xl:grid-cols-4">
      <li>
        <BaseStatCard
          label="Ordens pendentes"
          :value="unavailable ? '—' : summary!.pending_count"
          :icon="Clock"
          tone="amber"
          :loading="loading"
          caption="aguardando conclusão"
        />
      </li>
      <li>
        <BaseStatCard
          label="Concluídas hoje"
          :value="unavailable ? '—' : summary!.completed_count"
          :icon="CircleCheck"
          tone="success"
          :loading="loading"
          caption="desde a meia-noite"
        />
      </li>
      <li>
        <RouterLink data-part="expiring-card" :to="{ name: routeName(LOTS_ROUTE_NAME), query: { situacao: LOT_STATUS_TO_URL.expiring } }" :class="LINK">
          <BaseStatCard label="Vencem em 24 h" :value="lots?.expiring_count ?? 0" :icon="Hourglass" tone="amber" caption="lotes saem primeiro" />
        </RouterLink>
      </li>
      <li>
        <RouterLink data-part="expired-card" :to="{ name: routeName(LOTS_ROUTE_NAME), query: { situacao: LOT_STATUS_TO_URL.expired } }" :class="LINK">
          <BaseStatCard label="Vencidos com saldo" :value="lots?.expired_with_balance_count ?? 0" :icon="CircleX" tone="brand" caption="aguarda descarte" />
        </RouterLink>
      </li>
    </ul>
  </div>
</template>
