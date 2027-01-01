<script setup lang="ts">
import { computed, ref, useId, watch } from 'vue'

import { BaseLink, BaseSkeleton } from '@/shared/components'

import { useRouteTarget } from '../composables/useRouteTarget'
import { ROUTES } from '../constants'
import { toPeriodQuery } from '../schemas/period-query.schema'
import type { Cmv, PeriodChoice } from '../types'
import { flowText, percent, plural, wholeMoney } from '../utils'
import BlockCard from './BlockCard.vue'
import { GROUP_GRID } from './group-grid'
import GroupItems from './GroupItems.vue'
import GroupRow from './GroupRow.vue'
import GroupSumRow from './GroupSumRow.vue'
import { FOOT_TAP } from './tap-area'

const { groups, period } = defineProps<{
  /** undefined while they load. */
  groups: NonNullable<Cmv['groups']> | undefined
  period: PeriodChoice | null
}>()

const id = useId()
const target = useRouteTarget()
const link = computed(() => target(ROUTES.allItems, { query: toPeriodQuery(period) }))

// The API says which groups are here; the smaller ones, together, go before the preparations
const shown = computed(() => (groups?.rows ?? []).filter((row) => row.in_block))
const regular = computed(() => shown.value.filter((row) => row.group.kind !== 'preparations'))
const preparations = computed(() => shown.value.filter((row) => row.group.kind === 'preparations'))
const others = computed(() => {
  if (!groups?.others) return null
  const { groups: count, cmv, cmv_percent: share } = groups.others
  return { label: count === 1 ? 'Outro grupo' : `Outros ${count} grupos`, cmv: wholeMoney(cmv), percent: percent(share) }
})
const outside = computed(() => {
  const [first] = groups?.outside ?? []
  if (!groups || !first) return null
  const label = groups.outside.length === 1 ? first.group.name : plural(groups.outside.length, 'grupo', 'grupos')
  return { label, text: `Fora do CMV. Só as compras: ${wholeMoney(groups.outside_purchases_value).replace(' ', '\u00a0')}` }
})
/** Geometry only. */
const largest = computed(() => Math.max(0, ...shown.value.map((row) => Math.max(Number(row.cmv), 0) + Math.max(Number(row.closing_value), 0))))

const opened = ref(new Set<string>())
function toggle(groupId: string): void {
  if (!opened.value.delete(groupId)) opened.value.add(groupId)
}
// The items are of the period: another one closes every group
watch(
  () => JSON.stringify(period),
  () => opened.value.clear(),
)
</script>

<template>
  <BlockCard title="Grupos e insumos" class="overflow-hidden">
    <div aria-hidden="true" class="-mt-3 flex flex-wrap gap-x-4 gap-y-1 px-5 pb-3.5 text-xs leading-4.25 text-text-body">
      <span class="flex items-center gap-1.5"><span class="h-2.5 w-5 rounded-xs bg-text-body" />Saiu do estoque (CMV)</span>
      <span class="flex items-center gap-1.5"><span class="h-2.5 w-5 rounded-xs border-2 border-text-body" />Estoque final</span>
    </div>

    <div v-if="!groups" class="flex flex-col gap-5 border-t border-divider px-5 py-4">
      <BaseSkeleton v-for="row in 6" :key="row" height="h-8" />
    </div>

    <div v-else role="table" aria-label="Grupos e insumos">
      <div role="rowgroup" class="max-md:sr-only">
        <div role="row" :class="[GROUP_GRID, 'border-t border-divider bg-surface-muted py-2.25 text-2xs font-semibold tracking-wider text-text-muted uppercase']">
          <span role="columnheader">Grupo</span>
          <span role="columnheader">Saída e estoque final</span>
          <span role="columnheader" class="text-right">CMV</span>
          <span role="columnheader" class="text-right whitespace-nowrap">% do CMV</span>
        </div>
      </div>

      <template v-for="(rows, part) in [regular, preparations]" :key="part">
        <template v-for="row in rows" :key="row.group.id">
          <GroupRow :row="row" :largest="largest" :open="opened.has(row.group.id)" :controls="`${id}-${row.group.id}`" @toggle="toggle(row.group.id)" />
          <GroupItems v-if="opened.has(row.group.id)" :id="`${id}-${row.group.id}`" :group="row.group" :period="period" />
        </template>
        <GroupSumRow v-if="part === 0 && others" tone="others" text="De menor CMV" v-bind="others" />
      </template>
      <GroupSumRow
        tone="total"
        label="Total"
        :text="flowText(groups.total, 'total')"
        :cmv="wholeMoney(groups.total.cmv)"
        :percent="groups.total.cmv_percent === null ? '—' : '100%'"
      />
      <GroupSumRow v-if="outside" tone="outside" v-bind="outside" cmv="—" percent="—" />
    </div>

    <footer v-if="groups && link" class="border-t border-divider px-5 py-3.25 leading-4.5">
      <BaseLink :to="link" size="sm" :class="FOOT_TAP">Ver todos os grupos e insumos ›</BaseLink>
    </footer>
  </BlockCard>
</template>
