<script setup lang="ts">
import type { TableColumn } from '@/shared/components'

import type { ListPageState } from '../../composables/useListPage'
import { useRouteTarget } from '../../composables/useRouteTarget'
import { ROUTES, UNIT_LABELS } from '../../constants'
import type { PriceRow } from '../../types'
import { comparedPrices, priceDifference, quantity, shortDate, signedPercent, wentUp } from '../../utils'
import ListTable from './ListTable.vue'
import RowCard from './RowCard.vue'
import RowName from './RowName.vue'

defineProps<{ rows: PriceRow[]; state: ListPageState; sort: string }>()

const COLUMNS: TableColumn[] = [
  { key: 'name', label: 'Insumo' },
  { key: 'previous_price', label: 'Antes', align: 'end' },
  { key: 'price', label: 'Agora', align: 'end' },
  { key: 'change_percent', label: 'Variação', align: 'end' },
  // On a tablet it goes under the name, for the difference not to need scrolling
  { key: 'quantity', label: 'Comprado', align: 'end', class: 'hidden @4xl:table-cell' },
  { key: 'difference', label: 'Diferença paga', align: 'end' },
]

const target = useRouteTarget()
const linkOf = ({ item }: PriceRow) => target(ROUTES.item, { params: { itemId: item.id } })
/** "R$ 62,00/kg", before and now. */
const pricesOf = (row: PriceRow) => comparedPrices(row.previous_price, row.price).map((price) => `${price}/${UNIT_LABELS[row.unit]}`)
const dateOf = ({ previous_date: date }: PriceRow): string => (date ? `em ${shortDate(date)}` : '')
const lines = (row: PriceRow) => [
  { label: 'Antes', value: [pricesOf(row)[0], dateOf(row)].filter(Boolean).join(' ') },
  { label: 'Agora', value: pricesOf(row)[1]! },
  { label: 'Variação', value: signedPercent(row.change_percent) },
  { label: 'Comprado', value: quantity(row.quantity, row.unit) },
]
</script>

<template>
  <ListTable :columns="COLUMNS" :rows="rows" :row-key="(row: PriceRow) => row.item.id" caption="Preço dos insumos" :state="state" :sort="sort">
    <template #cell-name="{ row }">
      <div class="max-w-72 min-w-36">
        <RowName :name="row.item.name" :to="linkOf(row)" />
        <span class="mt-0.5 block text-xs leading-4 text-text-muted @4xl:hidden">{{ quantity(row.quantity, row.unit) }} no período</span>
      </div>
    </template>
    <template #cell-previous_price="{ row }">
      <span class="whitespace-nowrap text-text-body">{{ pricesOf(row)[0] }}</span>
      <span v-if="row.previous_date" class="block text-xs leading-4 text-text-muted">{{ dateOf(row) }}</span>
    </template>
    <template #cell-price="{ row }"><span class="whitespace-nowrap text-text-body">{{ pricesOf(row)[1] }}</span></template>
    <template #cell-change_percent="{ row }"><span :class="wentUp(row) ? 'text-danger-text' : 'text-success-text'">{{ signedPercent(row.change_percent) }}</span></template>
    <template #cell-quantity="{ row }"><span class="whitespace-nowrap text-text-body">{{ quantity(row.quantity, row.unit) }}</span></template>
    <template #cell-difference="{ row }"><span class="font-bold whitespace-nowrap text-text">{{ priceDifference(row) }}</span></template>
    <template #card="{ row }">
      <RowCard :value="priceDifference(row)" :lines="lines(row)"><RowName :name="row.item.name" :to="linkOf(row)" whole /></RowCard>
    </template>
  </ListTable>
</template>
