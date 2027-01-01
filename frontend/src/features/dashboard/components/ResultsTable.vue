<script setup lang="ts">
// The cycles, or the months: on a phone, two lines each. The whole row leads to the cycle; from the keyboard, its name does
import { ChevronRight } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { useCompact } from '@/shared/composables/useScreen'

import { useRouteTarget } from '../composables/useRouteTarget'
import { ROUTES } from '../constants'
import type { ResultLine } from '../utils'

const { lines, money, monthly } = defineProps<{
  lines: ResultLine[]
  /** Without sales: the days, and no percents. */
  money: boolean
  /** A line per month: there is no cycle to open. */
  monthly: boolean
}>()

const GRID = 'relative grid items-center gap-x-3 border-t px-5'
// The card is narrower than the screen beside the menu: its own width gives the columns
const COLUMNS = {
  percent: 'grid-cols-[121fr_113fr_71fr_76fr_59fr_134fr_1rem] @4xl:grid-cols-[125fr_120fr_100fr_90fr_80fr_110fr_1rem]',
  days: 'grid-cols-[25fr_24fr_12fr_20fr_20fr_1rem]',
  months: 'grid-cols-[25fr_24fr_20fr_20fr_1rem]',
}
const TONES = {
  cycle: { row: 'border-divider', text: '' },
  month: { row: 'border-divider bg-surface-muted', text: 'font-semibold' },
  total: { row: 'border-border-strong', text: 'font-semibold' },
} as const

const compact = useCompact()
const target = useRouteTarget()
const columns = computed(() => COLUMNS[money ? (monthly ? 'months' : 'days') : 'percent'])
const rows = computed(() =>
  lines.map((line) => ({ ...line, tone: TONES[line.kind], to: line.countId && target(ROUTES.cycle, { params: { executionId: line.countId } }) })),
)
const LINK = 'rounded-sm after:absolute after:inset-0 focus-visible:outline-none focus-visible:after:ring-4 focus-visible:after:ring-focus-ring focus-visible:after:ring-inset'
</script>

<template>
  <ul v-if="compact" aria-label="Resultado de cada ciclo">
    <li v-for="{ key, kind, name, detail, cmv, phone, to, tone } in rows" :key="key" :data-part="kind" :class="['relative flex items-center gap-2.5 border-t px-5 py-3', tone.row, to && 'active:bg-surface-muted']">
      <div class="min-w-0 flex-1">
        <p class="truncate text-sm leading-5 font-semibold text-text">
          <RouterLink v-if="to" :to="to" :class="LINK">{{ name }}</RouterLink>
          <template v-else>{{ name }}</template>
        </p>
        <p class="truncate text-xs leading-4 text-text-muted">{{ detail }}</p>
      </div>
      <div class="shrink-0 text-right">
        <p class="text-sm leading-5 font-bold text-text">{{ cmv }}</p>
        <p v-if="phone" class="text-xs leading-4 text-text-muted">{{ phone }}</p>
      </div>
      <span v-if="!monthly" aria-hidden="true" class="size-4 shrink-0 text-text-muted"><ChevronRight v-if="to" class="size-4" /></span>
    </li>
  </ul>

  <div v-else role="table" aria-label="Resultado de cada ciclo" class="@container">
    <div role="rowgroup">
      <div role="row" :class="[GRID, columns, 'border-divider bg-surface-muted py-2.25 text-2xs font-semibold tracking-wider whitespace-nowrap text-text-muted uppercase']">
        <span role="columnheader">{{ monthly ? 'Mês' : 'Contagem final' }}</span>
        <span role="columnheader">{{ monthly ? 'Ciclos' : 'Ciclo' }}</span>
        <span v-if="money && !monthly" role="columnheader" class="text-right">Dias</span>
        <span role="columnheader" class="text-right">Estoque<span class="hidden @4xl:inline"> contado</span></span>
        <span role="columnheader" class="text-right">CMV</span>
        <template v-if="!money">
          <span role="columnheader" class="text-right">CMV %</span>
          <span role="columnheader" class="text-right">Acima do previsto</span>
        </template>
      </div>
    </div>
    <div role="rowgroup">
      <div
        v-for="{ key, kind, name, detail, days, stock, cmv, cmvPercent, above, to, tone } in rows"
        :key="key"
        role="row"
        :data-part="kind"
        :class="[GRID, columns, 'text-caption leading-5 whitespace-nowrap text-text', kind === 'cycle' ? 'py-2.75' : 'py-2.5', tone.row, tone.text, to && 'hover:bg-surface-muted']"
      >
        <span role="rowheader" class="truncate font-semibold">
          <RouterLink v-if="to" :to="to" :class="LINK">{{ name }}</RouterLink>
          <template v-else>{{ name }}</template>
        </span>
        <span role="cell" class="truncate">{{ detail }}</span>
        <span v-if="money && !monthly" role="cell" class="text-right">{{ days }}</span>
        <span role="cell" class="text-right">{{ stock }}</span>
        <span role="cell" class="text-right font-semibold">{{ cmv }}</span>
        <template v-if="!money">
          <span role="cell" :class="['text-right', cmvPercent === '—' && 'text-text-muted']">{{ cmvPercent }}</span>
          <span role="cell" :class="['text-right', above.muted && 'text-text-muted']">{{ above.text }}</span>
        </template>
        <ChevronRight v-if="to" aria-hidden="true" class="size-4 text-text-muted" />
      </div>
    </div>
  </div>
</template>
