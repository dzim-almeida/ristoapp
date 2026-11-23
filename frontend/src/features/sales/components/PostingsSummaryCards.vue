<script setup lang="ts">
import { ArrowRight, CircleAlert, FileText, Percent, ReceiptText } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { BaseStatCard } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { SHORTFALLS_ROUTE_NAME } from '../constants'
import type { PostingsSummary } from '../types'
import { formatPercent, formatShortPeriod } from '../utils'

const { summary, loading, error } = defineProps<{
  summary: PostingsSummary | null
  loading: boolean
  /** The error itself shows once, in place of the table: the cards only show "—". */
  error: boolean
}>()

// The shortfalls page arrives with Sales 15: a link to a missing route throws (D4)
const router = useRouter()
const linksShortfalls = computed(() => router.hasRoute(SHORTFALLS_ROUTE_NAME))
/** Open shortfalls: the card shows its action and an amber border. */
const hasOpen = computed(() => (summary?.open_shortfall_items ?? 0) > 0)

const unavailable = computed(() => error || !summary)
const value = <T,>(read: (data: PostingsSummary) => T): T | string => (unavailable.value || !summary ? '—' : read(summary))
const caption = (read: (data: PostingsSummary) => string | undefined): string | undefined =>
  unavailable.value || !summary ? undefined : read(summary)
const insumos = (count: number) => `${count} ${count === 1 ? 'insumo' : 'insumos'}`
const postings = (count: number) => `Em ${count} ${count === 1 ? 'lançamento' : 'lançamentos'}`
</script>

<template>
  <div class="@container">
    <!-- Four side by side only when they fit (container query), as the stock cards -->
    <ul data-part="summary" class="grid grid-cols-1 gap-4 @xl:grid-cols-2 @5xl:grid-cols-4">
      <li>
        <BaseStatCard
          label="Lançamentos no mês"
          :value="value((data) => data.month_postings)"
          :caption="
            caption((data) =>
              data.last_period_start && data.last_period_end
                ? `Último: ${formatShortPeriod(data.last_period_start, data.last_period_end)}`
                : undefined,
            )
          "
          :icon="FileText"
          tone="success"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard
          label="Consumo no período"
          :value="value((data) => formatMoney(data.consumption_value))"
          :caption="caption(() => 'Custo médio do momento')"
          :icon="ReceiptText"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard
          label="Cobertura da receita"
          :value="value((data) => formatPercent(data.last_revenue_percent))"
          :caption="caption(() => 'Último lançamento')"
          :icon="Percent"
          tone="success"
          :loading="loading"
        />
      </li>
      <li>
        <RouterLink
          v-if="linksShortfalls"
          data-part="shortfalls-link"
          :to="{ name: SHORTFALLS_ROUTE_NAME }"
          :class="[
            'relative block h-full rounded-xl focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none [&>div]:hover:border-border-strong',
            hasOpen && 'ring-1 ring-amber-border [&>div]:border-amber-border',
          ]"
        >
          <BaseStatCard
            label="Divergências abertas"
            :value="value((data) => insumos(data.open_shortfall_items))"
            :caption="caption((data) => postings(data.open_shortfall_postings))"
            :icon="CircleAlert"
            tone="amber"
            :loading="loading"
          />
          <!-- The card is a link: it says so (user review 2026-11-23), at the bottom right of the card -->
          <span
            v-if="hasOpen"
            data-part="shortfalls-cta"
            class="pointer-events-none absolute right-5 bottom-5 inline-flex items-center gap-1 text-xs font-semibold text-primary-hover"
          >Resolver<ArrowRight class="size-3.5" aria-hidden="true" /></span>
        </RouterLink>
        <BaseStatCard
          v-else
          label="Divergências abertas"
          :value="value((data) => insumos(data.open_shortfall_items))"
          :caption="caption((data) => postings(data.open_shortfall_postings))"
          :icon="CircleAlert"
          tone="amber"
          :loading="loading"
        />
      </li>
    </ul>
  </div>
</template>
