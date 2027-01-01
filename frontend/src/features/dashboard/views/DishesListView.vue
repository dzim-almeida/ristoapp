<script setup lang="ts">
import { computed, watch } from 'vue'

import { BaseSelect } from '@/shared/components'

import DishesTable from '../components/lists/DishesTable.vue'
import ListPage from '../components/lists/ListPage.vue'
import { useDishes } from '../composables/useDishes'
import { useListFilters } from '../composables/useListFilters'
import { usePeriod } from '../composables/usePeriod'
import { apiSort, LIST_SORTS } from '../schemas/list-filters.schema'

const SHOWN = [
  { value: null, label: 'Todos os pratos' },
  { value: 'out', label: 'Fora do gráfico' },
]

const { period } = usePeriod()
const list = useListFilters('dishes')
const { filters, change } = list
const { rows, state, retry } = useDishes(period, filters)

/** Without sales every dish comes without units, and there is nothing to order by. */
const sold = computed(() => !rows.value.length || rows.value.some((row) => row.sold !== null))
const sorts = computed(() => LIST_SORTS.dishes.filter(({ sort }) => sold.value || sort !== '-sold'))
// From another period, or in an old address: the order that is not offered would leave the field empty
watch(sorts, (offered) => !offered.some(({ key }) => key === filters.value.sort) && void change({ sort: offered[0]!.key }), { immediate: true })
</script>

<template>
  <ListPage
    title="Pratos"
    description="O custo de cada prato e quanto ele pesa no preço"
    :noun="['prato', 'pratos']"
    none="Nenhum prato no período."
    :list="list"
    :state="state"
    :sorts="sorts"
    @retry="retry"
  >
    <template #filters>
      <BaseSelect
        :model-value="filters.outOfChart ? 'out' : null"
        :options="SHOWN"
        label="Filtrar pratos"
        :highlighted="filters.outOfChart"
        class="md:w-45"
        @update:model-value="change({ outOfChart: $event !== null })"
      />
    </template>
    <DishesTable :rows="rows" :state="state" :sort="apiSort('dishes', filters.sort)" :sold="sold" />
  </ListPage>
</template>
