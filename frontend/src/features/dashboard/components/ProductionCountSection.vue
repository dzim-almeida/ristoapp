<script setup lang="ts">
// "Produção e contagens" (Dashboard 11 §5.3): the yield and the reliability cards, from one answer
import { computed } from 'vue'

import { useProductionCount } from '../composables/useProductionCount'

import DashboardSection from './DashboardSection.vue'
import ReliabilityCard from './ReliabilityCard.vue'
import YieldCard from './YieldCard.vue'

const production = useProductionCount()
const data = computed(() => production.data.value)
const state = computed(() => {
  if (production.isError.value) return 'error'
  if (production.isPending.value) return 'pending'
  return 'ready'
})
</script>

<template>
  <DashboardSection
    label="PRODUÇÃO E CONTAGENS"
    error-title="produção e contagens"
    :state="state"
    :retrying="production.isFetching.value"
    @retry="production.refetch()"
  >
    <div v-if="data" class="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <YieldCard :data="data.yield" />
      <ReliabilityCard :data="data.reliability" />
    </div>
  </DashboardSection>
</template>
