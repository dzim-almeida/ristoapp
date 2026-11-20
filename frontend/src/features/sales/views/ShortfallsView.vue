<script setup lang="ts">
import { ArrowLeft, Info } from '@lucide/vue'
import { computed, ref } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseAlert, BaseButton, BaseEmptyState, BasePagination } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import ResolveShortfallDialog from '../components/ResolveShortfallDialog.vue'
import ShortfallsFilters from '../components/ShortfallsFilters.vue'
import ShortfallsSummaryCards from '../components/ShortfallsSummaryCards.vue'
import ShortfallsTable from '../components/ShortfallsTable.vue'
import { useShortfalls } from '../composables/useShortfalls'
import { useShortfallsFilters } from '../composables/useShortfallsFilters'
import { useShortfallsSummary } from '../composables/useShortfallsSummary'
import { SALES_ROUTE_NAME, SHORTFALLS_FAILED, SHORTFALLS_HELP, SHORTFALLS_PAGE_SIZE } from '../constants'
import type { Resolution, Shortfall } from '../types'
import { formatQuantity } from '../utils'

const filtersState = useShortfallsFilters()
const { filters, searchText } = filtersState
const list = useShortfalls(filters)
const summary = useShortfallsSummary()

const rows = computed(() => list.data.value?.data ?? [])
const total = computed(() => list.data.value?.meta.total_items ?? null)

// --- resolve ----------------------------------------------------------------------------------------
const selected = ref<Shortfall | null>(null)
const resolving = ref(false)
const notice = ref<{ tone: 'success' | 'warning'; text: string } | null>(null)

function openResolve(shortfall: Shortfall): void {
  selected.value = shortfall
  notice.value = null
  resolving.value = true
}

function onResolved(resolution: Resolution): void {
  const left = formatDecimal(resolution.still_pending)
  notice.value =
    left === '0'
      ? { tone: 'success', text: `Divergência de ${resolution.name} resolvida.` }
      : { tone: 'success', text: `Divergência de ${resolution.name} resolvida em parte. Faltam ${formatQuantity(resolution.still_pending, resolution.unit)}.` }
}
</script>

<template>
  <section aria-labelledby="shortfalls-title" class="flex flex-col gap-6">
    <div>
      <RouterLink v-slot="{ navigate }" :to="{ name: SALES_ROUTE_NAME }" custom>
        <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Vendas</BaseButton>
      </RouterLink>
      <h1 id="shortfalls-title" class="mt-6 text-3xl font-bold tracking-tight text-text">Divergências</h1>
      <p class="mt-1 text-sm text-text-muted">
        Insumos que não tinham saldo para cobrir as vendas lançadas. Quando a compra entrar no estoque, resolva aqui.
      </p>
    </div>

    <!-- The frame draws the explanation on the page (§3 (b)): nothing resolves by itself (decision 17) -->
    <BaseAlert tone="neutral" title="Como funciona" :icon="Info" data-part="help">{{ SHORTFALLS_HELP }}</BaseAlert>

    <ShortfallsSummaryCards :summary="summary.data.value ?? null" :loading="summary.isPending.value" />

    <BaseAlert v-if="notice" :tone="notice.tone" live data-part="notice">{{ notice.text }}</BaseAlert>

    <BaseEmptyState v-if="list.isError.value && !list.data.value" :title="SHORTFALLS_FAILED" as="h2" data-part="list-error">
      <template #actions>
        <BaseButton variant="secondary" @click="list.refetch()">Tentar novamente</BaseButton>
      </template>
    </BaseEmptyState>
    <div v-else class="overflow-hidden rounded-2xl border border-border bg-surface shadow-field">
      <div class="p-5">
        <ShortfallsFilters
          v-model:search-text="searchText"
          :reason="filters.reason"
          :total="total"
          @apply-search="filtersState.applySearch"
          @update:reason="filtersState.setReason"
        />
      </div>
      <div class="border-t border-divider [&>div]:rounded-none [&>div]:border-0">
        <ShortfallsTable
          :shortfalls="rows"
          :loading="list.isPending.value"
          :filtered="filtersState.hasActiveFilters.value"
          @resolve="openResolve"
          @clear-filters="filtersState.clear"
        />
      </div>
      <BasePagination
        v-if="(total ?? 0) > SHORTFALLS_PAGE_SIZE"
        :page="filters.page"
        :page-size="SHORTFALLS_PAGE_SIZE"
        :total="total ?? 0"
        class="border-t border-divider px-5 py-3"
        @update:page="filtersState.setPage"
      />
    </div>

    <ResolveShortfallDialog v-model:open="resolving" :shortfall="selected" @resolved="onResolved" @gone="(text) => (notice = { tone: 'warning', text })" />
  </section>
</template>
