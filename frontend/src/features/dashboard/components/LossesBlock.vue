<script setup lang="ts">
import { computed } from 'vue'

import { BaseLink, BaseSkeleton } from '@/shared/components'
import { compareDecimal } from '@/shared/utils/decimal'

import { useRouteTarget } from '../composables/useRouteTarget'
import { CHART_COLORS, LOSS_CAUSES, ROUTES } from '../constants'
import type { Cmv, SelectedPeriod } from '../types'
import { plural, wholeMoney } from '../utils'
import BlockCard from './BlockCard.vue'
import BlockTotal from './BlockTotal.vue'
import ShareBar from './ShareBar.vue'
import { FOOT_TAP } from './tap-area'

const { losses, selected } = defineProps<{
  /** undefined while they load. */
  losses: NonNullable<Cmv['losses']> | undefined
  selected: SelectedPeriod | undefined
}>()

const HEADER = { title: 'Perdas por causa', description: 'Perdas registradas no período' }
/** Before any restaurant: every loss since the start, without a count to start from. */
const SINCE_ALWAYS = '2000-01-01'
const UNKNOWN_CAUSE = { label: 'Outra causa', color: 'gray' } as const

const target = useRouteTarget()
const none = computed(() => !!losses && compareDecimal(losses.total, '0') === 0)
const causes = computed(() =>
  (losses?.causes ?? []).map(({ cause, value }) => ({ key: cause, amount: value, ...(LOSS_CAUSES[cause] ?? UNKNOWN_CAUSE) })),
)
const link = computed(() => {
  if (!selected?.end_day) return null
  const query = { tipo: 'descarte', periodo: 'personalizado', de: selected.start_day ?? SINCE_ALWAYS, ate: selected.end_day }
  return target(ROUTES.movements, { query })
})
</script>

<template>
  <BlockCard v-if="!losses" v-bind="HEADER">
    <template #aside><BaseSkeleton width="w-24" height="h-7" /></template>
    <div class="flex flex-col gap-3.5 px-5 pb-4.5">
      <BaseSkeleton />
      <BaseSkeleton v-for="row in 2" :key="row" height="h-5" />
    </div>
  </BlockCard>

  <BlockCard v-else v-bind="HEADER">
    <template #aside>
      <BlockTotal :value="wholeMoney(losses.total)" :note="none ? undefined : plural(causes.length, 'causa', 'causas')" />
    </template>
    <p v-if="none" class="px-5 pb-4.5 text-caption leading-5 text-text-body">Nenhuma perda registrada no período.</p>
    <div v-else class="@container flex flex-col gap-3.5 px-5 pb-4.5">
      <ShareBar :parts="causes" class="h-4" />
      <ul aria-label="Perdas por causa" class="grid grid-cols-1 gap-x-10 gap-y-2 sm:grid-cols-2 @4xl:grid-cols-3">
        <li v-for="{ key, label, color, amount } in causes" :key="key" class="flex items-center gap-2 text-caption leading-5">
          <span aria-hidden="true" :class="['size-2.5 shrink-0 rounded-full', CHART_COLORS[color].bg]" />
          <span class="min-w-0 flex-1 text-text-body">{{ label }}</span>
          <span class="shrink-0 font-semibold text-text tabular-nums">{{ wholeMoney(amount) }}</span>
        </li>
      </ul>
    </div>
    <footer v-if="link || !none" class="flex flex-wrap items-center justify-between gap-x-4 gap-y-3 border-t border-divider px-5 py-3.25 max-sm:flex-col max-sm:items-start">
      <BaseLink v-if="link" :to="link" size="sm" :class="FOOT_TAP">Ver perdas em Movimentações ›</BaseLink>
      <p v-if="!none" class="text-xs leading-4 text-text-muted">Cores identificam causas, não gravidade.</p>
    </footer>
  </BlockCard>
</template>
