<script setup lang="ts">
import { ref } from 'vue'

import type { TableColumn } from '@/shared/components'

import type { ListPageState } from '../../composables/useListPage'
import { useRouteTarget } from '../../composables/useRouteTarget'
import { ROUTES } from '../../constants'
import type { SupplierRow } from '../../types'
import { percent, wholeMoney } from '../../utils'
import ListTable from './ListTable.vue'
import OverpaidItems from './OverpaidItems.vue'
import OverpaidToggle from './OverpaidToggle.vue'
import RowCard from './RowCard.vue'
import RowName from './RowName.vue'

defineProps<{ rows: SupplierRow[]; state: ListPageState; sort: string }>()

const COLUMNS: TableColumn[] = [
  { key: 'name', label: 'Fornecedor' },
  { key: 'purchases_value', label: 'Comprado', align: 'end' },
  { key: 'percent', label: '% das compras', align: 'end' },
  { key: 'overpaid_value', label: 'Pago acima do menor preço', align: 'end' },
]

const target = useRouteTarget()
const linkOf = ({ supplier }: SupplierRow) => supplier && target(ROUTES.supplier, { params: { supplierId: supplier.id } })
const keyOf = ({ supplier }: SupplierRow): string => supplier?.id ?? 'without'
const nameOf = ({ supplier }: SupplierRow): string => supplier?.name ?? 'Sem fornecedor'

const opened = ref(new Set<string>())
const isOpen = (row: SupplierRow): boolean => opened.value.has(keyOf(row))
function toggle(row: SupplierRow): void {
  if (!opened.value.delete(keyOf(row))) opened.value.add(keyOf(row))
}
</script>

<template>
  <ListTable :columns="COLUMNS" :rows="rows" :row-key="keyOf" caption="Fornecedores do período" :state="state" :sort="sort" :row-expanded="isOpen">
    <template #cell-name="{ row }"><div class="max-w-80 min-w-36"><RowName :name="nameOf(row)" :to="linkOf(row)" /></div></template>
    <template #cell-purchases_value="{ row }"><span class="font-bold whitespace-nowrap text-text">{{ wholeMoney(row.purchases_value) }}</span></template>
    <template #cell-percent="{ row }"><span class="text-text-body">{{ percent(row.percent) }}</span></template>
    <template #cell-overpaid_value="{ row }"><OverpaidToggle :row="row" :open="isOpen(row)" @toggle="toggle(row)" /></template>
    <template #expanded="{ row }"><OverpaidItems :supplier="row" /></template>
    <template #card="{ row }">
      <RowCard :value="wholeMoney(row.purchases_value)" :lines="[{ label: '% das compras', value: percent(row.percent) }]">
        <RowName :name="nameOf(row)" :to="linkOf(row)" whole />
        <template #after>
          <div class="flex flex-wrap items-center justify-between gap-x-2 text-xs leading-4.5">
            <span class="text-text-muted">Pago acima do menor preço</span>
            <OverpaidToggle :row="row" :open="isOpen(row)" @toggle="toggle(row)" />
          </div>
          <OverpaidItems v-if="isOpen(row)" :supplier="row" class="rounded-lg bg-surface-muted p-3" />
        </template>
      </RowCard>
    </template>
  </ListTable>
</template>
