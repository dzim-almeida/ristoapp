<script setup lang="ts">
// "CMV por período" (G03a, proposal A; Stock-Count 32 §10.5): the closed cycles of a period (week, fortnight,
// month or free dates), their sum and the ones revised after the validation. No seal, no day by day, no sales
// (decisions 146 to 148). Admin only (the route guard).
import { ArrowLeft, ChartColumn, RefreshCw, TriangleAlert } from '@lucide/vue'
import { computed, ref } from 'vue'
import { RouterLink } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseEmptyState, BaseSkeleton } from '@/shared/components'

import CmvPeriodPicker from '../components/CmvPeriodPicker.vue'
import CmvSummaryCards from '../components/CmvSummaryCards.vue'
import CyclesTable from '../components/CyclesTable.vue'
import IncompleteCyclesNotice from '../components/IncompleteCyclesNotice.vue'
import { usePeriodCmv } from '../composables/usePeriodCmv'
import { OVERVIEW_ROUTE_NAME } from '../constants'
import { cycleRevisionNotice, operationalDay } from '../utils'

const today = ref(operationalDay(new Date()))
const { filters, cmv, setFilters } = usePeriodCmv(today)

const data = computed(() => cmv.data.value ?? null)
const invalid = computed(() => (cmv.isError.value && toApiError(cmv.error.value).code === 'CMV_PERIOD_INVALID' ? toApiError(cmv.error.value).message : null))
const notices = computed(() => (data.value?.cycles ?? []).flatMap((cycle) => cycleRevisionNotice(cycle) ?? []))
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
      <h1 id="cmv-title" class="text-2xl font-bold tracking-tight text-text">CMV por período</h1>
      <p class="text-sm text-text-muted">CMV fechado de cada ciclo, entre duas contagens completas. Sem estimativa nem rateio por dia.</p>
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

    <template v-else>
      <IncompleteCyclesNotice :incomplete="data.incomplete" />

      <div v-if="data.cycles.length === 0" data-part="cmv-empty" class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
        <BaseEmptyState
          title="Nenhum ciclo fechado neste período"
          description="O CMV aparece quando dois fechamentos seguidos estão completos."
          :icon="ChartColumn"
          as="h2"
        />
      </div>

      <template v-else>
        <CmvSummaryCards :cmv="data" />
        <BaseAlert v-for="notice in notices" :key="notice.text" data-part="cmv-revision-banner" tone="warning" :title="notice.title">{{ notice.text }}</BaseAlert>
        <section aria-labelledby="cmv-cycles-title" class="flex flex-col overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
          <div class="flex flex-col gap-0.5 p-5">
            <h2 id="cmv-cycles-title" class="font-semibold text-text">Ciclos fechados</h2>
            <p class="text-xs text-text-muted">O CMV do período é a soma dos ciclos. Cada ciclo vai de uma contagem completa à seguinte.</p>
          </div>
          <CyclesTable :cycles="data.cycles" />
          <p data-part="cmv-cycles-note" class="border-t border-divider bg-surface-subtle px-5 py-3.5 text-xs text-text-muted">
            Um ciclo só aparece quando uma contagem completa o fecha. Um ciclo com insumo sem medição no fechamento fica fora do relatório até a contagem tardia completá-lo.
          </p>
        </section>
      </template>
    </template>
  </section>
</template>
