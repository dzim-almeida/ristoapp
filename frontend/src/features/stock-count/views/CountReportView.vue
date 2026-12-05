<script setup lang="ts">
// "Relatório da contagem" (G01, G01f, G02, G06; Stock-Count 21): the consumption of each item between
// the previous measurement and this one, and the week CMV. Admin only (the route guard, D4).
import { ArrowLeft, Ban, CalendarRange, RefreshCw, SearchX, ShieldCheck, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseEmptyState, BaseSkeleton } from '@/shared/components'

import ReportRawTable from '../components/ReportRawTable.vue'
import ReportReturnsTable from '../components/ReportReturnsTable.vue'
import ReportSemiTable from '../components/ReportSemiTable.vue'
import ReportSummaryCards from '../components/ReportSummaryCards.vue'
import WeekCmvCascade from '../components/WeekCmvCascade.vue'
import { useExecution } from '../composables/useExecution'
import { useReport } from '../composables/useReport'
import { CMV_ROUTE_NAME, RESULT_ROUTE_NAME } from '../constants'
import { countPeriodText, executionOriginText, operationalDay } from '../utils'

const route = useRoute()
const router = useRouter()
const executionId = computed(() => String(route.params.executionId ?? ''))

const report = useReport(executionId)
const detail = useExecution(computed(() => executionId.value || null))

const data = computed(() => report.data.value ?? null)
const errorCode = computed(() => (report.isError.value ? toApiError(report.error.value).code : null))
const errorMessage = computed(() => (report.isError.value ? toApiError(report.error.value).message : ''))

const raw = computed(() => data.value?.items.filter((item) => item.kind !== 'semi_prepared') ?? [])
const semi = computed(() => data.value?.items.filter((item) => item.kind === 'semi_prepared') ?? [])
const units = computed(() => Object.fromEntries((data.value?.items ?? []).map((item) => [item.stock_item_id, item.unit])))

const code = computed(() => data.value?.execution.code ?? detail.data.value?.code ?? '')
const subtitle = computed(() => {
  const name = detail.data.value ? executionOriginText(detail.data.value) : null
  return [name, code.value, 'consumo de cada insumo entre a medição anterior e a atual.'].filter(Boolean).join(' · ')
})
const resultRoute = computed(() => ({ name: RESULT_ROUTE_NAME, params: { executionId: executionId.value } }))
// "Ver CMV por período" opens on the week of the report, as free dates (Stock-Count 24)
const cmvRoute = computed(() => {
  if (!router.hasRoute(CMV_ROUTE_NAME)) return null
  const week = data.value?.week
  return week ? { name: CMV_ROUTE_NAME, query: { modo: 'livre', de: operationalDay(new Date(week.start)), ate: operationalDay(new Date(week.end)) } } : { name: CMV_ROUTE_NAME }
})

// G06: the notices of the page
const noSales = computed(() => data.value !== null && data.value.items.length > 0 && data.value.items.every((item) => item.expected === null))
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
        <span class="inline-flex items-center gap-1.5 text-2xs font-semibold tracking-wide text-primary uppercase">
          <ShieldCheck class="size-3.5" aria-hidden="true" /> Só para o administrador
        </span>
        <h1 id="report-title" class="text-2xl font-bold tracking-tight text-text">Relatório da contagem</h1>
        <p data-part="report-subtitle" class="text-sm text-text-muted">{{ subtitle }}</p>
        <p v-if="data" data-part="report-period" class="text-sm font-semibold text-text-body">{{ countPeriodText(data.period_start, data.closing_day) }}</p>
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
      <WeekCmvCascade :week="data.week" :completeness="data.completeness" :missing-items="data.missing_items" :raw-items="raw.length" />
      <BaseAlert v-if="noSales" data-part="no-sales" tone="neutral" title="Sem vendas para comparar">
        Só os insumos de sub-receita são julgados. Os de uso direto mostram o que saiu, sem não explicado.
      </BaseAlert>
      <BaseAlert v-if="costMissing" data-part="cost-missing" tone="warning" :icon="TriangleAlert">Há insumo sem custo médio: o CMV pode estar menor.</BaseAlert>
      <ReportSummaryCards :items="data.items" />
      <ReportRawTable :items="raw" />
      <ReportSemiTable v-if="semi.length > 0" :items="semi" />
      <ReportReturnsTable :returns="data.returns_not_found" :units="units" />
    </template>
  </section>
</template>
