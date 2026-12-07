<script setup lang="ts">
// "Vendas e cardápio" (Dashboard 10 §5.3): the performance card beside the menu, or the menu alone
// for who never sold (decision 42). The category is local to this section and is sent to the query.
import { computed, ref } from 'vue'

import { useSalesMenu } from '../composables/useSalesMenu'
import { formatCycleDayMonth } from '../utils'

import DashboardSection from './DashboardSection.vue'
import MenuCostsCard from './MenuCostsCard.vue'
import SalesPerformanceCard from './SalesPerformanceCard.vue'

const query = ref<Record<string, string | undefined>>({})
const sales = useSalesMenu(query)
const data = computed(() => sales.data.value)
const category = ref<string | null>(null)

function chooseCategory(value: string | null) {
  category.value = value
  query.value = { category: value ?? undefined }
}

const state = computed(() => {
  if (sales.isError.value) return 'error'
  if (sales.isPending.value) return 'pending'
  return 'ready'
})

const note = computed(() => (data.value?.cycle ? `${formatCycleDayMonth(data.value.cycle.start_day, data.value.cycle.end_day)}` : undefined))
</script>

<template>
  <DashboardSection
    :label="data?.uses_sales === false ? 'CARDÁPIO' : 'VENDAS E CARDÁPIO'"
    :note="state === 'ready' ? note : undefined"
    error-title="vendas e cardápio"
    :state="state"
    :retrying="sales.isFetching.value"
    @retry="sales.refetch()"
  >
    <div v-if="data" class="grid grid-cols-1 gap-4" :class="data.uses_sales && data.performance ? 'lg:grid-cols-2' : ''">
      <SalesPerformanceCard
        v-if="data.uses_sales && data.performance"
        :performance="data.performance"
        :cycle="data.cycle"
        :categories="data.category_options"
        :category="category"
        @update:category="chooseCategory"
      />
      <MenuCostsCard :menu="data.menu_costs" />
    </div>
  </DashboardSection>
</template>
