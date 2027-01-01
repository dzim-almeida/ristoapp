<script setup lang="ts">
import type { TableColumn } from '@/shared/components'

import type { ListPageState } from '../../composables/useListPage'
import { useRouteTarget } from '../../composables/useRouteTarget'
import { ROUTES } from '../../constants'
import { toPeriodQuery } from '../../schemas/period-query.schema'
import type { Cmv, PeriodChoice } from '../../types'
import { groupColor, groupName, percent, wholeMoney } from '../../utils'
import FlowNote from './FlowNote.vue'
import { GUTTERS, NAME_BOX } from './gutters'
import ListTable from './ListTable.vue'
import RowCard from './RowCard.vue'
import RowName from './RowName.vue'

type Row = NonNullable<Cmv['groups']>['rows'][number]

const { period } = defineProps<{ rows: Row[]; state: ListPageState; period: PeriodChoice | null }>()

const COLUMNS: TableColumn[] = [
  { key: 'name', label: 'Grupo', class: GUTTERS.first },
  { key: 'opening_value', label: 'Estoque inicial', align: 'end', class: GUTTERS.inner },
  { key: 'purchases_value', label: 'Compras', align: 'end', class: GUTTERS.inner },
  { key: 'closing_value', label: 'Estoque final', align: 'end', class: GUTTERS.inner },
  { key: 'cmv', label: 'CMV', align: 'end', class: GUTTERS.inner },
  { key: 'cmv_percent', label: '% do CMV', align: 'end', class: GUTTERS.last },
]

const target = useRouteTarget()
/** The items of the group, in the same page. */
const linkOf = ({ group }: Row) => target(ROUTES.allItems, { query: { ...toPeriodQuery(period), grupo: group.id } })
const purchases = (row: Row): string => (row.group.kind === 'preparations' ? '—' : wholeMoney(row.purchases_value))
const lines = (row: Row) => [
  { label: 'Estoque inicial', value: wholeMoney(row.opening_value) },
  { label: '% do CMV', value: percent(row.cmv_percent) },
  { label: 'Estoque final', value: wholeMoney(row.closing_value) },
  { label: 'Compras', value: purchases(row) },
]
</script>

<template>
  <ListTable :columns="COLUMNS" :rows="rows" :row-key="(row: Row) => row.group.id" caption="Grupos do período" :state="state">
    <template #cell-name="{ row }">
      <div :class="NAME_BOX">
        <RowName :name="groupName(row.group)" :to="linkOf(row)" :color="groupColor(row.group)" />
        <FlowNote :flow="row" :kind="row.group.kind" />
      </div>
    </template>
    <template #cell-opening_value="{ row }"><span class="whitespace-nowrap text-text-body">{{ wholeMoney(row.opening_value) }}</span></template>
    <template #cell-purchases_value="{ row }"><span class="whitespace-nowrap text-text-body">{{ purchases(row) }}</span></template>
    <template #cell-closing_value="{ row }"><span class="whitespace-nowrap text-text-body">{{ wholeMoney(row.closing_value) }}</span></template>
    <template #cell-cmv="{ row }"><span class="font-bold whitespace-nowrap text-text">{{ wholeMoney(row.cmv) }}</span></template>
    <template #cell-cmv_percent="{ row }"><span class="text-text-body">{{ percent(row.cmv_percent) }}</span></template>
    <template #card="{ row }">
      <RowCard :value="wholeMoney(row.cmv)" :lines="lines(row)">
        <RowName :name="groupName(row.group)" :to="linkOf(row)" :color="groupColor(row.group)" whole />
        <template #after><FlowNote :flow="row" :kind="row.group.kind" /></template>
      </RowCard>
    </template>
  </ListTable>
</template>
