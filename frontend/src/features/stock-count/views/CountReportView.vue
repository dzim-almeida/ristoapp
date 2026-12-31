<script setup lang="ts">
// "Relatório da contagem" (Stock-Count 21, 32 §10.7 and 67): the tab "Contagem", what this count shows by
// itself, and the tab "Ciclo", the CMV of the cycle it closes, only when it closes one.
// Admin only (the route guard, D4).
import { ArrowLeft, Ban, CalendarRange, RefreshCw, SearchX, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseButton, BaseEmptyState, BaseSegmentedControl, BaseSkeleton, type SegmentedOption } from '@/shared/components'

import CountReport from '../components/CountReport.vue'
import CycleReport from '../components/CycleReport.vue'
import { useExecution } from '../composables/useExecution'
import { useReport } from '../composables/useReport'
import { usePhone } from '../composables/useScreen'
import { CMV_ROUTE_NAME, RESULT_ROUTE_NAME } from '../constants'
import { executionTitle } from '../utils'

const route = useRoute()
const router = useRouter()
const executionId = computed(() => String(route.params.executionId ?? ''))

const report = useReport(executionId)
const detail = useExecution(computed(() => executionId.value || null))

const data = computed(() => report.data.value ?? null)
const errorCode = computed(() => (report.isError.value ? toApiError(report.error.value).code : null))
const errorMessage = computed(() => (report.isError.value ? toApiError(report.error.value).message : ''))

// The tab lives in the URL; a count that closes no cycle has only the first one, so it shows no tabs
const TABS: SegmentedOption[] = [
  { value: 'contagem', label: 'Contagem' },
  { value: 'ciclo', label: 'Ciclo' },
]
const phone = usePhone()
const hasCycleTab = computed(() => data.value !== null && data.value.cycle_status !== 'not_a_closing')
const cycleAsked = computed(() => route.query.aba === 'ciclo')
const tab = computed({
  get: () => (hasCycleTab.value && cycleAsked.value ? 'ciclo' : 'contagem'),
  set: (value: string) => {
    const { aba: _aba, ...query } = route.query
    void router.replace({ query: value === 'ciclo' ? { ...query, aba: 'ciclo' } : query })
  },
})

const code = computed(() => data.value?.execution.code ?? detail.data.value?.code ?? '')
// A partial count (G02n) closes no cycle and has no CMV, so it has no "Ver CMV por período" either. A regular
// count that covers every item is "not_a_closing" too, but it is complete: it keeps the card of the cycle.
const partial = computed(() => data.value?.cycle_status === 'not_a_closing' && data.value?.completeness === 'partial')
// G01i-1: the subtitle of a closed cycle; the tab of the count says its kind and whose count it is
const subtitle = computed(() => {
  if (tab.value === 'ciclo' && data.value?.cycle_status === 'closed') return 'CMV fechado: soma do consumo de cada insumo no ciclo.'
  const title = detail.data.value ? executionTitle(detail.data.value) : ''
  const kind = data.value && (data.value.completeness === 'complete' ? 'Contagem completa' : 'Contagem parcial')
  return [kind, title].filter(Boolean).join(' · ')
})
const resultRoute = computed(() => ({ name: RESULT_ROUTE_NAME, params: { executionId: executionId.value } }))
// "Ver CMV por período" opens on the cycle of the report, as free dates (Stock-Count 24 and 32)
const cmvRoute = computed(() => {
  if (!router.hasRoute(CMV_ROUTE_NAME) || partial.value) return null
  const cycle = data.value?.cycle
  return cycle ? { name: CMV_ROUTE_NAME, query: { modo: 'livre', de: cycle.start.day, ate: cycle.end.day } } : { name: CMV_ROUTE_NAME }
})
</script>

<template>
  <section aria-labelledby="report-title" class="flex flex-col gap-6">
    <RouterLink
      :to="resultRoute"
      data-part="back-to-result"
      class="inline-flex w-fit items-center gap-2 rounded-lg border border-border bg-surface px-3 py-2 text-sm font-medium text-text-body hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    >
      <ArrowLeft class="size-4" aria-hidden="true" />
      Voltar para o resultado
    </RouterLink>

    <header class="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div class="flex flex-col gap-1">
        <div class="flex flex-wrap items-center gap-3">
          <h1 id="report-title" class="text-2xl font-bold tracking-tight text-text">Relatório da contagem</h1>
          <span v-if="code" data-part="report-code" class="rounded-md border border-border bg-surface-muted px-2 py-0.5 font-mono text-xs text-text-body">{{ code }}</span>
        </div>
        <p v-if="subtitle" data-part="report-subtitle" class="text-sm text-text-muted">{{ subtitle }}</p>
      </div>
      <BaseButton v-if="cmvRoute" data-part="period-cmv" variant="secondary" :leading-icon="CalendarRange" @click="router.push(cmvRoute)">Ver CMV por período</BaseButton>
    </header>

    <div v-if="report.isPending.value" class="flex flex-col gap-4" aria-busy="true">
      <BaseSkeleton width="w-full" height="h-64" />
      <BaseSkeleton width="w-full" height="h-24" />
      <BaseSkeleton width="w-full" height="h-80" />
    </div>

    <div v-else-if="errorCode === 'COUNT_REVERSED'" data-part="report-reversed" class="rounded-2xl border border-danger-border bg-danger-soft/40 p-5">
      <BaseEmptyState title="Contagem estornada" :description="errorMessage" :icon="Ban" as="h2">
        <template #actions>
          <BaseButton variant="secondary" @click="router.push(resultRoute)">Voltar para o resultado</BaseButton>
        </template>
      </BaseEmptyState>
    </div>

    <div v-else-if="errorCode === 'EXECUTION_STATUS_INVALID'" data-part="report-not-validated" class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
      <BaseEmptyState title="Relatório indisponível" description="O relatório só existe para contagem validada." :icon="TriangleAlert" as="h2">
        <template #actions>
          <BaseButton variant="secondary" @click="router.push(resultRoute)">Voltar para o resultado</BaseButton>
        </template>
      </BaseEmptyState>
    </div>

    <div v-else-if="errorCode === 'EXECUTION_NOT_FOUND'" data-part="report-not-found" class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
      <BaseEmptyState title="Contagem não encontrada" description="Ela pode ter sido removida ou não pertence a esta empresa." :icon="SearchX" as="h2" />
    </div>

    <div v-else-if="!data && cycleAsked" data-part="report-error" class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
      <BaseEmptyState title="Não foi possível carregar o relatório" description="Verifique sua conexão e tente novamente." :icon="TriangleAlert" as="h2">
        <template #actions>
          <BaseButton variant="secondary" :leading-icon="RefreshCw" @click="report.refetch()">Tentar novamente</BaseButton>
        </template>
      </BaseEmptyState>
    </div>

    <template v-else>
      <BaseSegmentedControl v-if="hasCycleTab" v-model="tab" data-part="report-tabs" :options="TABS" legend="Parte do relatório" tone="brand" :block="phone" class="self-start" />
      <CycleReport v-if="tab === 'ciclo' && data" :report="data" />
      <CountReport v-else :execution-id="executionId" :report="data" @retry-report="report.refetch()" />
    </template>
  </section>
</template>
