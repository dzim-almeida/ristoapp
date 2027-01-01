<script setup lang="ts">
import { computed } from 'vue'

import { BaseSelect } from '@/shared/components'

import ListPage from '../components/lists/ListPage.vue'
import PricesTable from '../components/lists/PricesTable.vue'
import { useListFilters } from '../composables/useListFilters'
import { usePeriod } from '../composables/usePeriod'
import { usePrices } from '../composables/usePrices'
import { usePurchases } from '../composables/usePurchases'
import { NO_PRICES } from '../constants'
import { apiSort, LIST_SORTS, type ListFilters } from '../schemas/list-filters.schema'
import { comparedWith } from '../utils'

const DIRECTIONS = [
  { value: null, label: 'Aumentos e baixas' },
  { value: 'up', label: 'Só aumentos' },
  { value: 'down', label: 'Só baixas' },
]

const { period } = usePeriod()
const list = useListFilters('prices')
const { filters, change } = list
const { rows, state, retry } = usePrices(period, filters)
/** What "Antes" is comes with the block of the Painel. */
const purchases = usePurchases(period)
const description = computed(() => {
  const comparison = purchases.data.value?.prices?.comparison
  return comparison && comparedWith(comparison)
})
</script>

<template>
  <ListPage
    title="Preço dos insumos"
    :description="description"
    :noun="['insumo', 'insumos']"
    :none="NO_PRICES"
    :list="list"
    :state="state"
    :sorts="LIST_SORTS.prices"
    @retry="retry"
  >
    <template #filters>
      <BaseSelect
        :model-value="filters.direction"
        :options="DIRECTIONS"
        label="Filtrar por variação"
        :highlighted="filters.direction !== null"
        class="md:w-49"
        @update:model-value="change({ direction: $event as ListFilters['direction'] })"
      />
    </template>
    <PricesTable :rows="rows" :state="state" :sort="apiSort('prices', filters.sort)" />
  </ListPage>
</template>
