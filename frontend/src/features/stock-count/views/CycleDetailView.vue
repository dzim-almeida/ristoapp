<script setup lang="ts">
// "Ciclo" (Stock-Count 32 §10.6): the closed cycle that ends at a closing, item by item. Admin only (the
// route guard): it has money.
import { useQuery } from '@tanstack/vue-query'
import { ArrowLeft, Ban, RefreshCw, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseButton, BaseEmptyState, BaseSkeleton } from '@/shared/components'

import CycleItemsTable from '../components/CycleItemsTable.vue'
import CycleSalesPanel from '../components/CycleSalesPanel.vue'
import { CMV_ROUTE_NAME, stockCountKeys } from '../constants'
import { stockCountService } from '../service'
import { cycleSpan } from '../utils'

const route = useRoute()
const executionId = computed(() => String(route.params.executionId ?? ''))

const cycle = useQuery({
  queryKey: computed(() => stockCountKeys.cycle(executionId.value)),
  queryFn: () => stockCountService.getCycle(executionId.value),
  enabled: computed(() => executionId.value !== ''),
  retry: false,
})

const data = computed(() => cycle.data.value ?? null)
// CYCLE_NOT_FOUND and CYCLE_NOT_CLOSED come with their own text
const unavailable = computed(() => {
  if (!cycle.isError.value) return null
  const error = toApiError(cycle.error.value)
  return error.code === 'CYCLE_NOT_FOUND' || error.code === 'CYCLE_NOT_CLOSED' ? error.message : null
})
</script>

<template>
  <section aria-labelledby="cycle-title" class="flex flex-col gap-6">
    <RouterLink
      :to="{ name: CMV_ROUTE_NAME }"
      data-part="back-to-cmv"
      class="inline-flex w-fit items-center gap-2 rounded-lg border border-border bg-surface px-3 py-2 text-sm font-medium text-text-body hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    >
      <ArrowLeft class="size-4" aria-hidden="true" />
      Voltar para o CMV
    </RouterLink>

    <header class="flex flex-col gap-1">
      <div class="flex flex-wrap items-center gap-3">
        <h1 id="cycle-title" class="text-2xl font-bold tracking-tight text-text">{{ data ? `Ciclo de ${cycleSpan(data)}` : 'Ciclo' }}</h1>
        <span v-if="data" data-part="cycle-code" class="rounded-md border border-border bg-surface-subtle px-2 py-0.5 font-mono text-xs font-bold text-text-body">{{ data.end.execution.code }}</span>
      </div>
      <p class="text-sm text-text-muted">O CMV fechado de cada insumo: saldo inicial + entradas − saldo final.</p>
    </header>

    <div v-if="cycle.isPending.value" class="flex flex-col gap-4" aria-busy="true">
      <BaseSkeleton width="w-full" height="h-80" />
    </div>

    <div v-else-if="unavailable" data-part="cycle-unavailable" class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
      <BaseEmptyState title="Ciclo indisponível" :description="unavailable" :icon="Ban" as="h2" />
    </div>

    <div v-else-if="cycle.isError.value || !data" data-part="cycle-error" class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
      <BaseEmptyState title="Não foi possível carregar o ciclo" description="Verifique sua conexão e tente novamente." :icon="TriangleAlert" as="h2">
        <template #actions>
          <BaseButton variant="secondary" :leading-icon="RefreshCw" @click="cycle.refetch()">Tentar novamente</BaseButton>
        </template>
      </BaseEmptyState>
    </div>

    <template v-else>
      <CycleSalesPanel v-if="data.sales" :cycle="data" :sales="data.sales" />
      <section aria-labelledby="cycle-items-title" class="flex flex-col overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
        <div class="flex flex-col gap-0.5 p-5">
          <h2 id="cycle-items-title" class="font-semibold text-text">Insumos do ciclo</h2>
          <p class="text-xs text-text-muted">Um insumo com CMV abaixo de zero teve sobra: o alerta não impede nada.</p>
        </div>
        <CycleItemsTable :cycle="data" />
      </section>
    </template>
  </section>
</template>
