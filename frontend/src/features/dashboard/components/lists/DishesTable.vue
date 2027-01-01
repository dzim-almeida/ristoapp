<script setup lang="ts">
import { computed } from 'vue'

import type { TableColumn } from '@/shared/components'
import { formatDecimal, formatMoney } from '@/shared/utils/decimal'

import type { ListPageState } from '../../composables/useListPage'
import { useRouteTarget } from '../../composables/useRouteTarget'
import type { DishRow } from '../../types'
import { dishRoute, percent } from '../../utils'
import DishStatus from './DishStatus.vue'
import ListTable from './ListTable.vue'
import RowCard from './RowCard.vue'
import RowName from './RowName.vue'

const { sold } = defineProps<{
  rows: DishRow[]
  state: ListPageState
  sort: string
  /** false without sales in the period. */
  sold: boolean
}>()

const ESTIMATED = 'Custo estimado pela ficha de hoje'

const columns = computed<TableColumn[]>(() => [
  { key: 'name', label: 'Prato' },
  { key: 'cost', label: 'Custo de um prato', align: 'end' },
  { key: 'cmv_percent', label: 'CMV % do prato', align: 'end' },
  { key: 'status', label: 'Saúde' },
  ...(sold ? [{ key: 'sold', label: 'Vendidos', align: 'end' as const }] : []),
])

const target = useRouteTarget()
const linkOf = (row: DishRow) => target(...dishRoute(row))
const lines = (row: DishRow) => [
  { label: 'Custo', value: formatMoney(row.cost) },
  ...(sold ? [{ label: 'Vendidos', value: formatDecimal(row.sold) }] : []),
]
</script>

<template>
  <ListTable :columns="columns" :rows="rows" :row-key="(row: DishRow) => `${row.kind}-${row.id}`" caption="Pratos do período" :state="state" :sort="sort">
    <template #cell-name="{ row }"><div class="max-w-80 min-w-36"><RowName :name="row.name" :to="linkOf(row)" /></div></template>
    <template #cell-cost="{ row }">
      <span class="whitespace-nowrap text-text-body">{{ formatMoney(row.cost) }}</span>
      <span v-if="row.estimated" class="block text-xs leading-4 text-text-muted">{{ ESTIMATED }}</span>
    </template>
    <template #cell-cmv_percent="{ row }"><span class="font-bold text-text">{{ percent(row.cmv_percent) }}</span></template>
    <template #cell-status="{ row }"><DishStatus :dish="row" /></template>
    <template #cell-sold="{ row }"><span class="text-text-body">{{ formatDecimal(row.sold) }}</span></template>
    <template #card="{ row }">
      <RowCard :value="percent(row.cmv_percent)" :lines="lines(row)">
        <RowName :name="row.name" :to="linkOf(row)" whole />
        <template #after>
          <p v-if="row.estimated" class="text-xs leading-4 text-text-muted">{{ ESTIMATED }}</p>
          <div class="text-xs leading-4"><DishStatus :dish="row" /></div>
        </template>
      </RowCard>
    </template>
  </ListTable>
</template>
