<script setup lang="ts">
// "Relatório da contagem" (G01i-1; Stock-Count 21 and 32 §10.7): the CMV of the cycle this count closes and
// the consumption of each item. A partial count (G02n) has no CMV: a notice and the items it counted.
// No sales, no "não explicado" (decision 147). Admin only (the route guard, D4).
import { ArrowLeft, Ban, CalendarRange, RefreshCw, SearchX, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseEmptyState, BaseSkeleton } from '@/shared/components'

import PartialCountNotice from '../components/PartialCountNotice.vue'
import ReportConsumptionTable from '../components/ReportConsumptionTable.vue'
import WeekCmvCascade from '../components/WeekCmvCascade.vue'
import { useExecution } from '../composables/useExecution'
import { useReport } from '../composables/useReport'
import { CMV_ROUTE_NAME, RESULT_ROUTE_NAME } from '../constants'
import { executionOriginText } from '../utils'

const route = useRoute()
const router = useRouter()
const executionId = computed(() => String(route.params.executionId ?? ''))

const report = useReport(executionId)
const detail = useExecution(computed(() => executionId.value || null))

const data = computed(() => report.data.value ?? null)
const errorCode = computed(() => (report.isError.value ? toApiError(report.error.value).code : null))
const errorMessage = computed(() => (report.isError.value ? toApiError(report.error.value).message : ''))

const rawCount = computed(() => data.value?.items.filter((item) => item.kind !== 'semi_prepared').length ?? 0)

const code = computed(() => data.value?.execution.code ?? detail.data.value?.code ?? '')
// A partial count (G02n) closes no cycle and has no CMV, so it has no "Ver CMV por período" either. A regular
// count that covers every item is "not_a_closing" too, but it is complete: it keeps the cascade.
const partial = computed(() => data.value?.cycle_status === 'not_a_closing' && data.value?.completeness === 'partial')
// G01i-1: the subtitle of a closed cycle; the other counts say only whose count it is (G02n for the partial one)
const subtitle = computed(() => {
  if (data.value?.cycle_status === 'closed') return 'CMV fechado: soma do consumo de cada insumo no ciclo.'
  if (partial.value) return 'Contagem parcial · consumo dos itens contados, entre a medição anterior e a atual.'
  return detail.data.value ? executionOriginText(detail.data.value) : ''
})
const resultRoute = computed(() => ({ name: RESULT_ROUTE_NAME, params: { executionId: executionId.value } }))
// "Ver CMV por período" opens on the cycle of the report, as free dates (Stock-Count 24 and 32)
const cmvRoute = computed(() => {
  if (!router.hasRoute(CMV_ROUTE_NAME) || partial.value) return null
  const cycle = data.value?.cycle
  return cycle ? { name: CMV_ROUTE_NAME, query: { modo: 'livre', de: cycle.start.day, ate: cycle.end.day } } : { name: CMV_ROUTE_NAME }
})

// The notice of the page
const costMissing = computed(() => data.value?.items.some((item) => item.cost_missing) ?? false)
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
          <span v-if="code" data-part="report-code" class="rounded-md border border-border bg-surface-subtle px-2 py-0.5 font-mono text-xs font-bold text-text-body">{{ code }}</span>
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

    <div v-else-if="report.isError.value || !data" data-part="report-error" class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
      <BaseEmptyState title="Não foi possível carregar o relatório" description="Verifique sua conexão e tente novamente." :icon="TriangleAlert" as="h2">
        <template #actions>
          <BaseButton variant="secondary" :leading-icon="RefreshCw" @click="report.refetch()">Tentar novamente</BaseButton>
        </template>
      </BaseEmptyState>
    </div>

    <template v-else>
      <PartialCountNotice v-if="partial" :items="data.items.length" />
      <WeekCmvCascade v-else :cycle="data.cycle" :status="data.cycle_status" :raw-items="rawCount" />
      <BaseAlert v-if="costMissing" data-part="cost-missing" tone="warning" :icon="TriangleAlert">Há insumo sem custo médio: o CMV pode estar menor.</BaseAlert>
      <ReportConsumptionTable v-if="partial || (data.cycle_status === 'closed' && data.cycle)" :items="data.items" :cycle="partial ? null : data.cycle" />
    </template>
  </section>
</template>
