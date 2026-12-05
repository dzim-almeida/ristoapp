<script setup lang="ts">
// "CMV por período" (G03 to G06; Stock-Count 24): what left the stock cost in a day, week, fortnight,
// month or free dates, with the seal of the total. Admin only (the route guard).
import { ArrowLeft, ChartColumn, Info, RefreshCw, TriangleAlert } from '@lucide/vue'
import { computed, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseEmptyState, BaseSkeleton } from '@/shared/components'

import CmvDayChart from '../components/CmvDayChart.vue'
import CmvDaysTable from '../components/CmvDaysTable.vue'
import CmvPeriodPicker from '../components/CmvPeriodPicker.vue'
import CmvSealNotice from '../components/CmvSealNotice.vue'
import CmvSummaryCards from '../components/CmvSummaryCards.vue'
import { usePeriodCmv } from '../composables/usePeriodCmv'
import { OVERVIEW_ROUTE_NAME } from '../constants'
import { operationalDay } from '../utils'

const router = useRouter()
const today = ref(operationalDay(new Date()))
const { filters, cmv, setFilters } = usePeriodCmv(today)

const data = computed(() => cmv.data.value ?? null)
const invalid = computed(() => (cmv.isError.value && toApiError(cmv.error.value).code === 'CMV_PERIOD_INVALID' ? toApiError(cmv.error.value).message : null))
const firstValued = computed(() => data.value?.days.find((day) => day.value !== null) ?? null)
const empty = computed(() => data.value !== null && (data.value.seal === null || firstValued.value === null))
/** G06: the days before the first complete count stay out. */
const startsLate = computed(() => {
  const first = firstValued.value
  return first && data.value!.days.some((day) => day.status === 'none' && day.day < first.day) ? `${first.day.slice(8, 10)}/${first.day.slice(5, 7)}` : null
})

const NOUNS = { dia: 'do dia', semana: 'da semana', quinzena: 'da quinzena', mes: 'do mês', livre: 'do período' } as const
const ADJECTIVES = { exact: 'é exato', prorated: 'tem dias rateados nas pontas', estimated: 'é estimado depois da última contagem completa' } as const
const chartText = computed(() => {
  const seal = data.value?.seal
  const head = seal ? `O total ${NOUNS[filters.value.mode]} ${ADJECTIVES[seal]}. ` : ''
  return `${head}Por dia, a parte conhecida é o semi lido, o descarte e a devolução; o resto é rateado pelas vendas de cada dia.`
})
</script>

<template>
  <section aria-labelledby="cmv-title" class="flex flex-col gap-6">
    <RouterLink
      :to="{ name: OVERVIEW_ROUTE_NAME }"
      class="inline-flex w-fit items-center gap-2 rounded-lg border border-border bg-surface px-3 py-2 text-sm font-medium text-text-body hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    >
      <ArrowLeft class="size-4" aria-hidden="true" />
      Voltar para Contagem
    </RouterLink>

    <header class="flex flex-col gap-1">
      <span class="inline-flex items-center gap-1.5 text-2xs font-semibold tracking-wide text-primary uppercase">
        <ChartColumn class="size-3.5" aria-hidden="true" /> Só para o administrador
      </span>
      <h1 id="cmv-title" class="text-2xl font-bold tracking-tight text-text">CMV por período</h1>
      <p class="text-sm text-text-muted">Quanto custou o que saiu do estoque. O dia vira às 4 h da manhã.</p>
    </header>

    <CmvPeriodPicker :filters="filters" :today="today" :api-error="invalid" @change="setFilters" />

    <div v-if="cmv.isPending.value" class="flex flex-col gap-4" aria-busy="true">
      <BaseSkeleton width="w-full" height="h-28" />
      <BaseSkeleton width="w-full" height="h-72" />
    </div>

    <div v-else-if="invalid" data-part="cmv-invalid" class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
      <BaseEmptyState title="Período inválido" :description="invalid" :icon="TriangleAlert" as="h2" />
    </div>

    <div v-else-if="cmv.isError.value || !data" data-part="cmv-error" class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
      <BaseEmptyState title="Não foi possível calcular o CMV" description="Verifique sua conexão e tente novamente." :icon="TriangleAlert" as="h2">
        <template #actions>
          <BaseButton variant="secondary" :leading-icon="RefreshCw" @click="cmv.refetch()">Tentar novamente</BaseButton>
        </template>
      </BaseEmptyState>
    </div>

    <div v-else-if="empty" data-part="cmv-empty" class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
      <BaseEmptyState title="Ainda não há CMV" description="O CMV começa na primeira contagem completa. Outra, num dia seguinte, fecha a primeira semana." :icon="ChartColumn" as="h2">
        <template #actions>
          <BaseButton variant="secondary" @click="router.push({ name: OVERVIEW_ROUTE_NAME })">Ver contagens</BaseButton>
        </template>
      </BaseEmptyState>
    </div>

    <template v-else>
      <CmvSummaryCards :cmv="data" />
      <BaseAlert v-if="startsLate" data-part="notice-starts" tone="neutral" :icon="Info">
        O CMV começa em {{ startsLate }}, na primeira contagem completa. Os dias anteriores ficam fora.
      </BaseAlert>
      <CmvSealNotice :cmv="data" />
      <section aria-labelledby="cmv-chart-title" class="flex flex-col gap-4 rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
        <div class="flex flex-col gap-0.5">
          <h2 id="cmv-chart-title" class="font-semibold text-text">CMV por dia</h2>
          <p data-part="cmv-chart-text" class="text-xs text-text-muted">{{ chartText }}</p>
        </div>
        <CmvDayChart :cmv="data" />
      </section>
      <section aria-labelledby="cmv-days-title" class="flex flex-col overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
        <div class="flex flex-col gap-0.5 p-5">
          <h2 id="cmv-days-title" class="font-semibold text-text">Dia a dia</h2>
          <p class="text-xs text-text-muted">A soma dos dias é igual ao CMV do período. Serve para ver tendência, não para cobrar um dia.</p>
        </div>
        <CmvDaysTable :days="data.days" />
      </section>
    </template>
  </section>
</template>
