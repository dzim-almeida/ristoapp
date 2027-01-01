<script setup lang="ts">
import ListPage from '../components/lists/ListPage.vue'
import SuppliersTable from '../components/lists/SuppliersTable.vue'
import { useListFilters } from '../composables/useListFilters'
import { usePeriod } from '../composables/usePeriod'
import { useSuppliers } from '../composables/useSuppliers'
import { apiSort, LIST_SORTS } from '../schemas/list-filters.schema'

const { period } = usePeriod()
const list = useListFilters('suppliers')
const { filters } = list
const { rows, state, retry } = useSuppliers(period, filters)
</script>

<template>
  <ListPage
    title="Fornecedores"
    description="Compras recebidas por fornecedor"
    :noun="['fornecedor', 'fornecedores']"
    none="Nenhuma compra recebida no período."
    :list="list"
    :state="state"
    :sorts="LIST_SORTS.suppliers"
    @retry="retry"
  >
    <SuppliersTable :rows="rows" :state="state" :sort="apiSort('suppliers', filters.sort)" />
  </ListPage>
</template>
