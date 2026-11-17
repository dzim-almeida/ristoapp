<script setup lang="ts">
import { Plus, ScanLine, TriangleAlert } from '@lucide/vue'
import { computed, ref, shallowRef, watch } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseAlert, BaseButton, BaseEmptyState, BasePagination } from '@/shared/components'

import ExpiredLossDialog from '../components/ExpiredLossDialog.vue'
import LeftoverLabelDialog from '../components/LeftoverLabelDialog.vue'
import ProductionTabs from '../components/ProductionTabs.vue'
import ReturnDialog from '../components/ReturnDialog.vue'
import SeparateButton from '../components/SeparateButton.vue'
import SeparateDialog from '../components/SeparateDialog.vue'
import SeparationFilters from '../components/SeparationFilters.vue'
import SeparationSummaryCards from '../components/SeparationSummaryCards.vue'
import SeparationTable from '../components/SeparationTable.vue'
import { useExpiredLoss } from '../composables/useExpiredLoss'
import { useSeparations, useSeparationsFilters, useSeparationsSummary } from '../composables/useSeparations'
import { NOTICE_MS, SEPARATIONS_PAGE_SIZE } from '../constants'
import { NEW_PRODUCTION_ROUTE_NAME } from '../route'
import type { OperatorIdentity, ReturnResult, SeparationEntry, SeparationGroup } from '../types'
import { useProductionApi } from '../composables/useProductionApi'

const { routeName } = useProductionApi()
const { filters, searchText, hasActiveFilters, applySearch, setStatus, setPage, clear } = useSeparationsFilters()
const separations = useSeparations(filters)
const summary = useSeparationsSummary()
const expiredLoss = useExpiredLoss()

const page = computed(() => separations.data.value)
const groups = computed(() => (separations.isError.value ? [] : (page.value?.data ?? [])))
const entries = computed(() => groups.value.reduce((count, group) => count + group.entries.length, 0))
const expired = computed(() => summary.data.value?.expired_count ?? 0)

watch(page, (current) => {
  const totalPages = current?.meta.total_pages ?? 0
  if (totalPages > 0 && filters.value.page > totalPages) void setPage(totalPages)
})

// --- notice --------------------------------------------------------------------------------
const notice = ref<string | null>(null)
let noticeTimer: ReturnType<typeof setTimeout> | undefined
function announce(message: string): void {
  clearTimeout(noticeTimer)
  notice.value = message
  noticeTimer = setTimeout(() => (notice.value = null), NOTICE_MS)
}

// --- dialogs ---------------------------------------------------------------------------------
const separateOpen = ref(false)
const target = shallowRef<{ group: SeparationGroup; entry: SeparationEntry } | null>(null)
const returnOpen = ref(false)
const lossOpen = ref(false)
const lossError = ref<string | null>(null)
const leftover = shallowRef<{ lotId: string; ids: string[]; summary: string; operator?: OperatorIdentity } | null>(null)
const leftoverOpen = ref(false)

function openReturn(group: SeparationGroup, entry: SeparationEntry): void {
  target.value = { group, entry }
  returnOpen.value = true
}

function openLoss(group: SeparationGroup, entry: SeparationEntry): void {
  target.value = { group, entry }
  lossError.value = null
  lossOpen.value = true
}

// With a leftover the new label shows at once (decision 80)
// On the device the leftover label is printed by who returned (decision 50)
function onReturned(result: ReturnResult, message: string, operator?: OperatorIdentity): void {
  if (result.lot && result.leftovers.length > 0) {
    leftover.value = { lotId: result.lot.id, ids: result.leftovers.map((portion) => portion.id), summary: message, operator }
    leftoverOpen.value = true
    return
  }
  announce(message)
}

// On the device, with who confirms with the PIN (Production 19); a PIN refusal stays in its step
async function registerLoss(operator?: OperatorIdentity): Promise<void> {
  const lot = target.value?.entry.lot
  if (!lot) return
  lossError.value = null
  const error = await expiredLoss.register(lot.id, operator)
  if (error) {
    if (!expiredLoss.pinError.value) lossError.value = error
    return
  }
  lossOpen.value = false
  announce(`Perda registrada: separado vencido do lote ${lot.code}, com o motivo "Validade vencida".`)
}

const shown = computed(() => {
  const current = page.value
  if (!current || current.meta.total_items === 0) return null
  return { total: current.meta.total_items }
})
</script>

<template>
  <section aria-labelledby="separation-title" class="flex flex-col gap-6">
    <header class="flex flex-wrap items-start justify-between gap-4">
      <div class="min-w-0 flex-1 basis-96">
        <p class="flex items-center gap-1.5 text-xs font-semibold tracking-wider text-primary uppercase">
          <ScanLine class="size-3.5" aria-hidden="true" />
          Módulo de produção
        </p>
        <h1 id="separation-title" class="mt-1 text-2xl font-bold tracking-tight text-text">Separação</h1>
        <p class="mt-1 text-sm text-text-muted">
          Insumos semi-preparados lidos e prontos para as produções. As ordens consomem o separado que vence primeiro.
        </p>
      </div>
      <div class="flex w-full flex-col gap-3 sm:w-auto sm:flex-row">
        <SeparateButton @separated="announce" />
        <RouterLink v-slot="{ navigate }" :to="{ name: routeName(NEW_PRODUCTION_ROUTE_NAME) }" custom>
          <BaseButton :leading-icon="Plus" class="w-full shrink-0 sm:w-auto" @click="navigate">Nova Produção</BaseButton>
        </RouterLink>
      </div>
    </header>

    <ProductionTabs />

    <BaseAlert v-if="notice" tone="success" live>{{ notice }}</BaseAlert>

    <!-- An expired separated is not used and does not go back (decision 64) -->
    <BaseAlert v-if="expired > 0" data-part="expired-alert" tone="danger" :icon="TriangleAlert">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p class="font-semibold">{{ expired === 1 ? '1 item separado venceu' : `${expired} itens separados venceram` }}</p>
          <p>Separado vencido não é usado pelas produções e não volta ao estoque. Registre a perda com o motivo "Validade vencida".</p>
        </div>
        <BaseButton variant="secondary" size="sm" @click="setStatus('expired')">Ver vencidos</BaseButton>
      </div>
    </BaseAlert>

    <SeparationSummaryCards :summary="summary.data.value ?? null" :loading="summary.isPending.value" :error="summary.isError.value" />

    <BaseAlert v-if="separations.isError.value" tone="danger" live>
      <div class="flex flex-wrap items-center justify-between gap-3">
        <span>Não foi possível carregar a separação.</span>
        <BaseButton variant="secondary" size="sm" @click="separations.refetch()">Tentar de novo</BaseButton>
      </div>
    </BaseAlert>

    <div data-part="separation-card" class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
      <h2 class="sr-only">Separação por insumo</h2>
      <SeparationFilters
        v-model:search-text="searchText"
        :status="filters.status"
        :total="page && !separations.isError.value ? entries : null"
        class="border-b border-divider bg-surface-muted/40 p-5"
        @apply-search="applySearch"
        @update:status="setStatus"
      />
      <SeparationTable
        :groups="groups"
        :loading="separations.isPending.value"
        :busy="separations.isPlaceholderData.value"
        @return="openReturn"
        @register-loss="openLoss"
      >
        <template #empty>
          <BaseEmptyState v-if="hasActiveFilters" title="Nada separado com esses filtros." description="Ajuste a busca ou a situação." as="h3">
            <template #actions>
              <BaseButton variant="secondary" @click="clear">Limpar filtros</BaseButton>
            </template>
          </BaseEmptyState>
          <BaseEmptyState
            v-else
            title="Nada separado ainda."
            description="Leia o QR Code das etiquetas dos semi-preparados que vão para as produções."
            as="h3"
          >
            <template #actions>
              <BaseButton :leading-icon="ScanLine" @click="separateOpen = true">Separar insumo</BaseButton>
            </template>
          </BaseEmptyState>
        </template>
      </SeparationTable>
      <footer class="flex flex-col gap-3 border-t border-divider px-6 py-3 md:flex-row md:items-center md:justify-between">
        <p class="text-xs font-medium text-text-body">Ordenado por validade (PVPS): o separado que vence primeiro é consumido primeiro.</p>
        <BasePagination
          v-if="shown"
          :page="filters.page"
          :page-size="SEPARATIONS_PAGE_SIZE"
          :total="shown.total"
          label="Paginação da separação"
          @update:page="setPage"
        />
      </footer>
    </div>

    <SeparateDialog v-model:open="separateOpen" @separated="announce" />
    <ReturnDialog v-if="target" v-model:open="returnOpen" :group="target.group" :entry="target.entry" @returned="onReturned" />
    <ExpiredLossDialog
      v-if="target"
      v-model:open="lossOpen"
      :group="target.group"
      :entry="target.entry"
      :busy="expiredLoss.pending.value"
      :error="lossError"
      :pin-error="expiredLoss.pinError.value"
      @confirm="registerLoss"
    />
    <LeftoverLabelDialog v-if="leftover" v-model:open="leftoverOpen" :lot-id="leftover.lotId" :leftover-ids="leftover.ids" :summary="leftover.summary" :operator="leftover.operator" />
  </section>
</template>
