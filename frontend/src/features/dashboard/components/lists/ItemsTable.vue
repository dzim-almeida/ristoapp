<script setup lang="ts">
import type { TableColumn } from '@/shared/components'

import type { ListPageState } from '../../composables/useListPage'
import { useRouteTarget } from '../../composables/useRouteTarget'
import { CHART_COLORS, ROUTES } from '../../constants'
import type { ItemRow } from '../../types'
import { groupColor, groupName, percent, wholeMoney } from '../../utils'
import FlowNote from './FlowNote.vue'
import { GUTTERS, NAME_BOX } from './gutters'
import ListTable from './ListTable.vue'
import RowCard from './RowCard.vue'
import RowName from './RowName.vue'

defineProps<{ rows: ItemRow[]; state: ListPageState; sort: string }>()

const COLUMNS: TableColumn[] = [
  { key: 'name', label: 'Insumo', class: GUTTERS.first },
  // On a tablet the group goes under the name, for the CMV not to need scrolling
  { key: 'group', label: 'Grupo', class: `${GUTTERS.inner} hidden @4xl:table-cell` },
  { key: 'opening_value', label: 'Estoque inicial', align: 'end', class: GUTTERS.inner },
  { key: 'purchases_value', label: 'Compras', align: 'end', class: GUTTERS.inner },
  { key: 'closing_value', label: 'Estoque final', align: 'end', class: GUTTERS.inner },
  { key: 'cmv', label: 'CMV', align: 'end', class: GUTTERS.inner },
  { key: 'cmv_percent', label: '% do CMV', align: 'end', class: GUTTERS.last },
]

const target = useRouteTarget()
const linkOf = ({ item }: ItemRow) => target(ROUTES.item, { params: { itemId: item.id } })
/** The preparations are made, not bought: how much is in the note. */
const purchases = (row: ItemRow): string => (row.group.kind === 'preparations' ? '—' : wholeMoney(row.purchases_value))
const lines = (row: ItemRow) => [
  { label: 'Grupo', value: groupName(row.group) },
  { label: '% do CMV', value: percent(row.cmv_percent) },
  { label: 'Estoque inicial', value: wholeMoney(row.opening_value) },
  { label: 'Compras', value: purchases(row) },
  { label: 'Estoque final', value: wholeMoney(row.closing_value) },
]
</script>

<template>
  <ListTable :columns="COLUMNS" :rows="rows" :row-key="(row: ItemRow) => row.item.id" caption="Insumos do período" :state="state" :sort="sort">
    <template #cell-name="{ row }">
      <div :class="NAME_BOX">
        <RowName :name="row.item.name" :to="linkOf(row)" />
        <span class="mt-0.5 block truncate text-xs leading-4 text-text-muted @4xl:hidden">{{ groupName(row.group) }}</span>
        <FlowNote :flow="row" :kind="row.group.kind" />
      </div>
    </template>
    <template #cell-group="{ row }">
      <span class="flex max-w-36 items-center gap-2 text-text-body @6xl:max-w-40">
        <span aria-hidden="true" :class="['size-2.5 shrink-0 rounded-[3px]', CHART_COLORS[groupColor(row.group)].bg]" />
        <span class="truncate" :title="groupName(row.group)">{{ groupName(row.group) }}</span>
      </span>
    </template>
    <template #cell-opening_value="{ row }"><span class="whitespace-nowrap text-text-body">{{ wholeMoney(row.opening_value) }}</span></template>
    <template #cell-purchases_value="{ row }"><span class="whitespace-nowrap text-text-body">{{ purchases(row) }}</span></template>
    <template #cell-closing_value="{ row }"><span class="whitespace-nowrap text-text-body">{{ wholeMoney(row.closing_value) }}</span></template>
    <template #cell-cmv="{ row }"><span class="font-bold whitespace-nowrap text-text">{{ wholeMoney(row.cmv) }}</span></template>
    <template #cell-cmv_percent="{ row }"><span class="text-text-body">{{ percent(row.cmv_percent) }}</span></template>
    <template #card="{ row }">
      <RowCard :value="wholeMoney(row.cmv)" :lines="lines(row)">
        <RowName :name="row.item.name" :to="linkOf(row)" :color="groupColor(row.group)" whole />
        <template #after><FlowNote :flow="row" :kind="row.group.kind" /></template>
      </RowCard>
    </template>
  </ListTable>
</template>
