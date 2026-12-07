<script setup lang="ts">
// "Compras e pendências" (Dashboard 12 §5.3): the top purchases of the chosen cycle and the pendings of today
import { computed, ref, watch } from 'vue'

import { toApiError } from '@/shared/api/errors'
import { BaseSkeleton } from '@/shared/components'

import { useDashboardContext } from '../composables/useDashboardContext'
import { usePurchasesPending } from '../composables/usePurchasesPending'

import DashboardSection from './DashboardSection.vue'
import PendingsCard from './PendingsCard.vue'
import TopPurchasesCard from './TopPurchasesCard.vue'

const context = useDashboardContext()
const cycles = computed(() => context.data.value?.cycles ?? [])

const query = ref<Record<string, string | undefined>>({})
const purchases = usePurchasesPending(query)
const data = computed(() => purchases.data.value)
const notice = ref<string | undefined>()

// The chosen cycle is gone (404): back to the last cycle, with the same notice as the financial section
watch(
  () => purchases.error.value,
  (error) => {
    if (!error || toApiError(error).code !== 'DASHBOARD_CYCLE_NOT_FOUND') return
    query.value = { cycle: undefined }
    notice.value = 'O ciclo escolhido não existe mais. Mostrando o último.'
  },
)

function choose(executionId: string | undefined) {
  notice.value = undefined
  query.value = { cycle: executionId }
}

// Until the answer of the chosen cycle arrives, the purchases card shows its skeleton (Dashboard 08 §6)
const waiting = computed(() => {
  if (!data.value?.purchases.cycle) return false
  return data.value.purchases.cycle.execution_id !== (query.value.cycle ?? data.value.purchases.cycle.execution_id)
})

const state = computed(() => {
  if (purchases.isError.value) return 'error'
  if (purchases.isPending.value) return 'pending'
  return 'ready'
})
</script>

<template>
  <DashboardSection
    label="COMPRAS E PENDÊNCIAS"
    error-title="compras e pendências"
    :state="state"
    :retrying="purchases.isFetching.value"
    @retry="purchases.refetch()"
  >
    <div v-if="data" class="flex flex-col gap-3">
      <p v-if="notice" class="text-sm text-amber">{{ notice }}</p>
      <div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <BaseSkeleton v-if="waiting" shape="block" height="h-72" />
        <TopPurchasesCard v-else :purchases="data.purchases" :cycles="cycles" @select="choose" />
        <PendingsCard :pendings="data.pendings" />
      </div>
    </div>
  </DashboardSection>
</template>
