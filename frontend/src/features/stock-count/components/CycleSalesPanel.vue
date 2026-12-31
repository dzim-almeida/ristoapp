<script setup lang="ts">
// Revenue and CMV % of a closed cycle (Stock-Count 61 §8.4; sales decisions 218, 219, 222 and 224). The API
// decides: with a percent, the three numbers; without it, every reason with the way to solve it.
import { TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, useRouter, type RouteLocationRaw } from 'vue-router'

import { BaseAlert } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import {
  CLOSED_DAYS_QUERY,
  NEW_SALES_ROUTE_NAME,
  RESULT_ROUTE_NAME,
  SALES_HISTORY_ROUTE_NAME,
  SALES_POSTING_ROUTE_NAME,
} from '../constants'
import type { Cycle, CycleSales } from '../schemas/cmv.schema'
import { percentText, periodLabel, salesReasonLines, type SalesReasonAction } from '../utils'

const { cycle, sales } = defineProps<{ cycle: Cycle; sales: CycleSales }>()

interface Location {
  params?: Record<string, string>
  query?: Record<string, string>
  state?: Record<string, string>
}

// No router in a story or an isolated test: the texts stay without links
const router = useRouter()
/** The destination when the route exists: the sales are another feature, reached by name. */
const to = (name: string, location: Location = {}): RouteLocationRaw | null => (router?.hasRoute(name) ? { name, ...location } : null)

const percent = computed(() => (cycle.cmv_percent !== null && cycle.revenue !== null ? cycle.cmv_percent : null))
const covered = computed(() => (sales.covered_percent === null ? null : percentText(sales.covered_percent)))
const period = computed(() => (sales.start && sales.end ? `Vendas de ${periodLabel('livre', { start: sales.start, end: sales.end })}.` : null))

function actionTo(action: SalesReasonAction): RouteLocationRaw | null {
  if (!('executionId' in action)) {
    return action.kind === 'new-posting' ? to(NEW_SALES_ROUTE_NAME) : to(SALES_HISTORY_ROUTE_NAME, { query: { ...CLOSED_DAYS_QUERY } })
  }
  // "Confirmar" opens the dialog of the result; "Conferir" only takes there
  return to(RESULT_ROUTE_NAME, {
    params: { executionId: action.executionId },
    ...(action.kind === 'confirm-day' ? { state: { action: 'sales-day' } } : {}),
  })
}

const reasons = computed(() =>
  salesReasonLines(sales, cycle.end.execution.id).map((line) => ({
    key: line.key,
    parts: line.parts.map((part) =>
      typeof part === 'string' ? { text: part, to: null } : { text: part.code, to: to(SALES_POSTING_ROUTE_NAME, { params: { postingId: part.postingId } }) },
    ),
    actions: line.actions.flatMap((action) => {
      const target = actionTo(action)
      return target ? [{ label: action.label, to: target }] : []
    }),
  })),
)

const LINK = 'font-semibold underline underline-offset-2 hover:no-underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none'
</script>

<template>
  <section data-part="cycle-sales" aria-label="Faturamento e CMV % do ciclo">
    <div v-if="percent !== null" class="flex flex-col gap-3 rounded-xl border border-border bg-surface-muted p-4">
      <dl class="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div class="flex flex-col gap-0.5">
          <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">CMV %</dt>
          <dd data-part="sales-percent" class="text-xl font-bold text-primary-hover tabular-nums">{{ percentText(percent) }}</dd>
        </div>
        <div class="flex flex-col gap-0.5">
          <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Faturamento</dt>
          <dd data-part="sales-revenue" class="text-xl font-bold text-text tabular-nums">{{ formatMoney(cycle.revenue ?? '0') }}</dd>
        </div>
        <div v-if="covered" class="flex flex-col gap-0.5">
          <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Com ficha</dt>
          <dd data-part="sales-covered" class="text-xl font-bold text-text tabular-nums">{{ covered }} <span class="text-xs font-medium text-text-muted">do faturamento</span></dd>
        </div>
      </dl>
      <p v-if="period" data-part="sales-period" class="text-xs text-text-muted">{{ period }}</p>
      <p v-if="covered && covered !== '100%'" data-part="sales-uncovered" class="text-xs text-text-muted">
        O restante vem de produtos sem ficha ou em Ignorar. Eles entram no faturamento, mas não no consumo esperado.
      </p>
    </div>

    <BaseAlert v-else tone="warning" :icon="TriangleAlert" title="Sem CMV % neste ciclo">
      <ul class="flex flex-col gap-2">
        <li v-for="line in reasons" :key="line.key" data-part="sales-reason" class="flex flex-col gap-1">
          <p>
            <template v-for="(part, index) in line.parts" :key="index">
              <RouterLink v-if="part.to" :to="part.to" data-part="sales-posting" :class="LINK">{{ part.text }}</RouterLink>
              <template v-else>{{ part.text }}</template>
            </template>
          </p>
          <p v-if="line.actions.length" class="flex flex-wrap gap-x-4 gap-y-1">
            <RouterLink v-for="action in line.actions" :key="action.label" :to="action.to" data-part="sales-action" :class="LINK">{{ action.label }}</RouterLink>
          </p>
        </li>
      </ul>
    </BaseAlert>
  </section>
</template>
