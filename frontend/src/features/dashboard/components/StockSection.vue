<script setup lang="ts">
// "Valor e saúde do estoque" (Dashboard 09 §5.4): today's position, three cards from one answer
import { computed } from 'vue'

import { useStock } from '../composables/useStock'
import { formatPositionNote } from '../utils'

import BelowMinimumCard from './BelowMinimumCard.vue'
import DashboardSection from './DashboardSection.vue'
import ExpiryRisksCard from './ExpiryRisksCard.vue'
import StockValueCard from './StockValueCard.vue'

const stock = useStock()
const data = computed(() => stock.data.value)
const state = computed(() => {
  if (stock.isError.value) return 'error'
  if (stock.isPending.value) return 'pending'
  return 'ready'
})
const note = computed(() => (data.value ? formatPositionNote(data.value.value.as_of, data.value.value.last_complete_count?.day) : undefined))
</script>

<template>
  <DashboardSection
    label="VALOR E SAÚDE DO ESTOQUE"
    :note="state === 'ready' ? note : undefined"
    error-title="o estoque"
    :state="state"
    :retrying="stock.isFetching.value"
    @retry="stock.refetch()"
  >
    <div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <StockValueCard v-if="data" :value="data.value" />
      <div v-if="data" class="flex flex-col gap-4">
        <BelowMinimumCard :below-minimum="data.below_minimum" />
        <ExpiryRisksCard :expiry="data.expiry" />
      </div>
    </div>
  </DashboardSection>
</template>
