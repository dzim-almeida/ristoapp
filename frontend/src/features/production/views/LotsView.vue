<script setup lang="ts">
import { Plus, ScanLine, Tag, TriangleAlert } from '@lucide/vue'
import { computed, ref, shallowRef, watch } from 'vue'
import { RouterLink } from 'vue-router'

import type { ApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BasePagination } from '@/shared/components'
import { isLabelReadingAvailable, requestLabelReading } from '@/shared/composables/useLabelReading'

import LotDiscardDialog from '../components/LotDiscardDialog.vue'
import LotLossDialog from '../components/LotLossDialog.vue'
import LotsFilters from '../components/LotsFilters.vue'
import LotsSummaryCards from '../components/LotsSummaryCards.vue'
import LotsTable from '../components/LotsTable.vue'
import ProductionTabs from '../components/ProductionTabs.vue'
import { useDiscardLot } from '../composables/useDiscardLot'
import { useLotLoss } from '../composables/useLotLoss'
import { useItemCategoryOptions, useLots, useLotsFilters, useLotsSummary } from '../composables/useLots'
import { LOTS_PAGE_SIZE, NOTICE_MS } from '../constants'
import { NEW_PRODUCTION_ROUTE_NAME } from '../route'
import type { AnyLotListItem, LotLossPayload, OperatorIdentity } from '../types'
import { lotStockText } from '../utils'
import { useProductionApi } from '../composables/useProductionApi'

// The device has its own lines (previews 02 and 26)
const { routeName, device } = useProductionApi()
const { filters, searchText, hasActiveFilters, applySearch, setStatus, setCategory, setPage, clear } = useLotsFilters()
const lots = useLots(filters)
const summary = useLotsSummary()
const categories = useItemCategoryOptions()

const page = computed(() => lots.data.value)
const rows = computed(() => (lots.isError.value ? [] : (page.value?.data ?? [])))
const expired = computed(() => summary.data.value?.expired_with_balance_count ?? 0)

watch(page, (current) => {
  const totalPages = current?.meta.total_pages ?? 0
  if (totalPages > 0 && filters.value.page > totalPages) void setPage(totalPages)
})

function retry(): void {
  void lots.refetch()
  void summary.refetch()
}

const shown = computed(() => {
  const current = page.value
  if (!current || current.meta.total_items === 0) return null
  const from = (filters.value.page - 1) * LOTS_PAGE_SIZE + 1
  return { from, to: from + current.data.length - 1, total: current.meta.total_items }
})

// "Ler etiqueta" through the bridge of Inventory 32: the app with the host (Production 21 D2)
const canRead = computed(() => !device && isLabelReadingAvailable())
async function readLabel(): Promise<void> {
  const answer = await requestLabelReading()
  if (answer.status === 'closed' && answer.changed) retry()
}

// "Descartar vencido" from the row (review R15, Production 23 §10.4): the whole balance of an expired lot
const discarding = useDiscardLot()
const discardTarget = ref<AnyLotListItem | null>(null)
const discardOpen = ref(false)
const discardError = ref<string | null>(null)
/** A refusal of the PIN on the device (Production 19): the dialog stays on the identification. */
const discardPinError = shallowRef<ApiError | null>(null)
const discardedNotice = ref<string | null>(null)
let discardedTimer: ReturnType<typeof setTimeout> | undefined

function openDiscard(lot: AnyLotListItem): void {
  discardTarget.value = lot
  discardError.value = null
  discardPinError.value = null
  discardOpen.value = true
}

// "Registrar perda" of a lot not expired (Production 23 §10.3): the cause and the justification
const lossing = useLotLoss()
const lossTarget = ref<AnyLotListItem | null>(null)
const lossOpen = ref(false)
const lossError = ref<string | null>(null)
const lossPinError = shallowRef<ApiError | null>(null)

function openLoss(lot: AnyLotListItem): void {
  lossTarget.value = lot
  lossError.value = null
  lossPinError.value = null
  lossOpen.value = true
}

// On the device, with who confirms with the PIN (Production 19)
async function loss(payload: LotLossPayload, operator?: OperatorIdentity): Promise<void> {
  const lot = lossTarget.value
  if (!lot) return
  lossError.value = null
  const result = await lossing.register(lot.id, payload, operator)
  if ('error' in result) {
    if (result.pin) lossPinError.value = result.pin
    else lossError.value = result.error
    return
  }
  lossOpen.value = false
  clearTimeout(discardedTimer)
  discardedNotice.value = `Perda registrada no lote ${lot.code}.`
  discardedTimer = setTimeout(() => (discardedNotice.value = null), NOTICE_MS)
}

// On the device, with who confirms with the PIN (Production 19); the justification goes with it (163)
async function discard(justification: string, operator?: OperatorIdentity): Promise<void> {
  const lot = discardTarget.value
  if (!lot) return
  discardError.value = null
  const result = await discarding.discard(lot.id, justification, operator)
  if ('error' in result) {
    if (result.pin) discardPinError.value = result.pin
    else discardError.value = result.error
    return
  }
  discardOpen.value = false
  clearTimeout(discardedTimer)
  discardedNotice.value = `Lote ${lot.code} descartado: perda de ${lotStockText(lot)} lançada.`
  discardedTimer = setTimeout(() => (discardedNotice.value = null), NOTICE_MS)
}

</script>

<template>
  <section aria-labelledby="lots-title" class="flex flex-col gap-6">
    <header class="flex flex-wrap items-start justify-between gap-4">
      <div class="min-w-0 flex-1 basis-96">
        <p class="flex items-center gap-1.5 text-xs font-semibold tracking-wider text-primary uppercase">
          <Tag class="size-3.5" aria-hidden="true" />
          Módulo de produção
        </p>
        <h1 id="lots-title" class="mt-1 text-2xl font-bold tracking-tight text-text">Lotes e Validade</h1>
        <p class="mt-1 text-sm text-text-muted">
          <template v-if="device">Lotes produzidos e o que vence primeiro. Descartar pede o PIN de quem executa.</template>
          <template v-else>Acompanhe o saldo e a validade de cada lote de insumo semi-preparado e descarte o que venceu.</template>
        </p>
      </div>
      <div class="flex w-full flex-col gap-3 sm:w-auto sm:flex-row">
        <BaseButton v-if="canRead" variant="secondary" :leading-icon="ScanLine" class="w-full shrink-0 sm:w-auto" @click="readLabel">
          Ler etiqueta
        </BaseButton>
        <RouterLink v-slot="{ navigate }" :to="{ name: routeName(NEW_PRODUCTION_ROUTE_NAME) }" custom>
          <BaseButton :leading-icon="Plus" class="w-full shrink-0 sm:w-auto" @click="navigate">Nova Produção</BaseButton>
        </RouterLink>
      </div>
    </header>

    <ProductionTabs />

    <!-- Frame 533-2: the expired lots with balance, blocked until the discard (decision 70) -->
    <BaseAlert v-if="expired > 0" data-part="expired-alert" tone="danger" :icon="TriangleAlert">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p class="font-semibold">
            {{ expired === 1 ? '1 lote vencido ainda tem saldo' : `${expired} lotes vencidos ainda têm saldo` }}
          </p>
          <p>Lote vencido fica bloqueado para uso. Descarte para lançar a perda com o motivo "Validade vencida".</p>
        </div>
        <BaseButton variant="secondary" size="sm" @click="setStatus('expired')">Ver vencidos</BaseButton>
      </div>
    </BaseAlert>

    <BaseAlert v-if="discardedNotice" data-part="discarded-notice" tone="success" live>{{ discardedNotice }}</BaseAlert>

    <LotsSummaryCards :summary="summary.data.value ?? null" :loading="summary.isPending.value" :error="summary.isError.value" />

    <BaseAlert v-if="lots.isError.value" tone="danger" live>
      <div class="flex flex-wrap items-center justify-between gap-3">
        <span>Não foi possível carregar os lotes.</span>
        <BaseButton variant="secondary" size="sm" @click="retry">Tentar de novo</BaseButton>
      </div>
    </BaseAlert>

    <div data-part="lots-card" class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
      <h2 id="lots-table-title" tabindex="-1" class="sr-only">Lotes</h2>
      <LotsFilters
        v-model:search-text="searchText"
        :status="filters.status"
        :category-id="filters.categoryId"
        :categories="categories.data.value ?? []"
        class="border-b border-divider bg-surface-muted/40 p-5"
        @apply-search="applySearch"
        @update:status="setStatus"
        @update:category-id="setCategory"
      />
      <LotsTable :lots="rows" :loading="lots.isPending.value" :busy="lots.isPlaceholderData.value" :has-filters="hasActiveFilters || filters.page > 1" @clear-filters="clear" @discard="openDiscard" @loss="openLoss">
        <template #empty-actions>
          <RouterLink v-slot="{ navigate }" :to="{ name: routeName(NEW_PRODUCTION_ROUTE_NAME) }" custom>
            <BaseButton :leading-icon="Plus" @click="navigate">Nova Produção</BaseButton>
          </RouterLink>
        </template>
      </LotsTable>
      <footer class="flex flex-col gap-3 border-t border-divider px-6 py-3 md:flex-row md:items-center md:justify-between">
        <p class="text-xs font-medium text-text-body">Ordenado por validade (PVPS): o lote que vence primeiro sai primeiro.</p>
        <div v-if="shown" class="flex flex-col gap-3 md:flex-row md:items-center">
          <p data-part="range" class="text-xs text-text-muted">
            Exibindo <strong class="font-bold text-text">{{ shown.from }}</strong> a
            <strong class="font-bold text-text">{{ shown.to }}</strong> de
            <strong class="font-bold text-text">{{ shown.total }}</strong> lotes
          </p>
          <BasePagination
            :page="filters.page"
            :page-size="LOTS_PAGE_SIZE"
            :total="page!.meta.total_items"
            label="Paginação dos lotes"
            @update:page="setPage"
          />
        </div>
      </footer>
    </div>

    <LotDiscardDialog
      v-if="discardTarget"
      v-model:open="discardOpen"
      :lot="discardTarget"
      :busy="discarding.pending.value"
      :error="discardError"
      :pin-error="discardPinError"
      @confirm="discard"
    />
    <LotLossDialog
      v-if="lossTarget"
      v-model:open="lossOpen"
      :lot="lossTarget"
      :busy="lossing.pending.value"
      :error="lossError"
      :pin-error="lossPinError"
      @confirm="loss"
    />
  </section>
</template>
