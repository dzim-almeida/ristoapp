<script setup lang="ts">
// "Evolução por contagem" (Dashboard 14, frames D1 and R2): the CMV Real of the last closed cycles.
// It has no cycle filter, so the section does not take part in the cards' choices (decision 121).
import { computed, ref, watch } from 'vue'

import EmptyCard from './EmptyCard.vue'

import { useCountHistory } from '../composables/useCountHistory'
import { useCompactScreen } from '../composables/useCompactScreen'
import { formatCycleShort, formatSignedPercent } from '../utils'

import CountHistoryChart from './CountHistoryChart.vue'
import CountHistoryDetail from './CountHistoryDetail.vue'
import DashboardSection from './DashboardSection.vue'

const history = useCountHistory()
const compact = useCompactScreen()
const cycles = computed(() => history.data.value?.cycles ?? [])
const selected = ref(-1)

// The newest cycle is the one shown on small screens until the person taps another
watch(
  () => cycles.value.length,
  () => {
    selected.value = -1
  },
)

// On small screens the detail follows the tapped column; by default, the newest cycle
const detailItem = computed(() => cycles.value[selected.value >= 0 ? selected.value : cycles.value.length - 1])

const note = computed(() => {
  const count = cycles.value.length
  return count === 1 ? 'Último ciclo · fechamento de ciclo' : `Últimos ${count} ciclos · fechamentos de ciclo`
})

const state = computed(() => {
  if (history.isError.value) return 'error'
  if (history.isPending.value) return 'pending'
  if (cycles.value.length === 0) return 'empty'
  return 'ready'
})

const latest = computed(() => cycles.value[cycles.value.length - 1])
</script>

<template>
  <DashboardSection
    label="EVOLUÇÃO POR CONTAGEM"
    :note="state === 'ready' ? note : state === 'empty' ? 'Aparece depois de duas contagens completas' : undefined"
    error-title="a evolução por contagem"
    :state="state"
    :retrying="history.isFetching.value"
    @retry="history.refetch()"
  >
    <template #empty>
      <EmptyCard
        title="Ainda não há contagens para comparar"
        description="A evolução mostra o CMV Real de cada ciclo, até 8 ciclos. Valide a segunda contagem completa para ver a primeira coluna."
      />
    </template>

    <div class="flex flex-col gap-4">
      <div class="flex flex-wrap gap-x-6 gap-y-2 text-xs text-text-muted">
        <p class="flex items-center gap-2"><span class="size-3 rounded-sm bg-chart-real" aria-hidden="true" /> CMV Real do ciclo (altura da barra)</p>
        <p v-if="latest">
          <span class="font-semibold text-text">{{ formatCycleShort(latest.cycle.start_day, latest.cycle.end_day) }}</span>
          dia seguinte ao corte anterior até o corte
        </p>
        <p v-if="latest?.variation">
          <span class="font-semibold text-text">{{ formatSignedPercent(latest.variation.change_percent ?? '0') }}</span> variação sobre o ciclo anterior
        </p>
      </div>

      <CountHistoryChart :cycles="cycles" :compact="compact" :selected="selected" @select="(index) => (selected = index)" />

      <CountHistoryDetail v-if="compact && detailItem" :item="detailItem" />

      <p v-if="cycles.length < 8" class="text-xs text-text-muted">
        Novas colunas aparecem a cada contagem completa validada, até 8. A primeira coluna não tem ciclo anterior para comparar.
      </p>
    </div>
  </DashboardSection>
</template>
