<script setup lang="ts">
// The financial part of the dashboard (Dashboard 08 §7.8): the four top cards, and the section with
// the CMV of the cycle and the losses by cause. Each card has its own cycle filter (decision 121).
import { Boxes, TrendingUp } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { toApiError } from '@/shared/api/errors'
import { BaseSkeleton } from '@/shared/components'

import { useDashboardContext } from '../composables/useDashboardContext'
import { useFinancial } from '../composables/useFinancial'
import { formatCycleRange } from '../utils'

import CmvCycleCard from './CmvCycleCard.vue'
import DashboardSection from './DashboardSection.vue'
import FinancialCards from './FinancialCards.vue'
import LossesByCause from './LossesByCause.vue'
import NoCycleCard from './NoCycleCard.vue'

const context = useDashboardContext()
const cycles = computed(() => context.data.value?.cycles ?? [])

const query = ref<Record<string, string | undefined>>({})
const financial = useFinancial(query)
const notice = ref<string | undefined>()

// The cycle of a card is gone (404 on its parameter): the card goes back to the last cycle, and says so
watch(
  () => financial.error.value,
  (error) => {
    if (!error) return
    const apiError = toApiError(error)
    if (apiError.code !== 'DASHBOARD_CYCLE_NOT_FOUND') return
    const cleared = { ...query.value }
    for (const field of ['cmv_cycle', 'losses_cycle']) {
      if (field in apiError.fields) cleared[field] = undefined
    }
    query.value = cleared
    notice.value = 'O ciclo escolhido não existe mais. Mostrando o último.'
  },
)

function choose(card: 'cmv_cycle' | 'losses_cycle', executionId: string | undefined) {
  notice.value = undefined
  query.value = { ...query.value, [card]: executionId }
}

const data = computed(() => financial.data.value)
const lastCycle = computed(() => data.value?.top?.cycle)
const note = computed(() => (lastCycle.value ? `Último ciclo · ${formatCycleRange(lastCycle.value.start_day, lastCycle.value.end_day)}` : undefined))

// Until the answer of the chosen cycle arrives, that card shows its skeleton (decision D3 of Dashboard 08)
const cmvWaiting = computed(() => {
  if (!data.value?.cmv || !data.value.top) return false
  const asked = query.value.cmv_cycle ?? data.value.top.cycle.execution_id
  return data.value.cmv.cycle.execution_id !== asked
})
const lossesWaiting = computed(() => {
  if (!data.value?.losses || !data.value.top) return false
  const asked = query.value.losses_cycle ?? data.value.top.cycle.execution_id
  return data.value.losses.cycle.execution_id !== asked
})

const showOffLastNote = computed(
  () => data.value?.cmv?.is_last_cycle === false || data.value?.losses?.is_last_cycle === false,
)

const state = computed(() => {
  if (financial.isError.value) return 'error'
  if (financial.isPending.value) return 'pending'
  return 'ready'
})
</script>

<template>
  <div class="flex flex-col gap-6">
    <!-- Pending: the four cards and the section, as skeletons -->
    <template v-if="state === 'pending'">
      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <BaseSkeleton v-for="card in 4" :key="card" shape="block" height="h-32" />
      </div>
      <DashboardSection label="VISÃO FINANCEIRA" error-title="o financeiro do ciclo" state="pending" @retry="financial.refetch()" />
    </template>

    <!-- Error: the four cards go away with the section (Dashboard 07 D4) -->
    <DashboardSection
      v-else-if="state === 'error'"
      label="VISÃO FINANCEIRA"
      error-title="o financeiro do ciclo"
      state="error"
      :retrying="financial.isFetching.value"
      @retry="financial.refetch()"
    />

    <!-- No closed cycle yet (frame S2): one card in place of everything -->
    <NoCycleCard v-else-if="data?.state === 'no_cycle'" />

    <template v-else-if="data && data.top">
      <FinancialCards :top="data.top" :incomplete="data.incomplete_closing" />

      <DashboardSection label="VISÃO FINANCEIRA" :note="note" error-title="o financeiro do ciclo" state="ready" @retry="financial.refetch()">
        <div class="flex flex-col gap-4">
          <p v-if="notice" class="text-sm text-amber">{{ notice }}</p>
          <div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <BaseSkeleton v-if="cmvWaiting" shape="block" height="h-96" />
            <CmvCycleCard v-else-if="data.cmv" :cmv="data.cmv" :cycles="cycles" @select="(id) => choose('cmv_cycle', id)" />
            <BaseSkeleton v-if="lossesWaiting" shape="block" height="h-96" />
            <LossesByCause v-else-if="data.losses" :losses="data.losses" :cycles="cycles" @select="(id) => choose('losses_cycle', id)" />
          </div>
          <p v-if="showOffLastNote" class="text-xs text-text-muted">Escolher outro ciclo muda só este card; os demais cards financeiros ficam no último ciclo.</p>
        </div>
      </DashboardSection>
    </template>
  </div>
</template>
