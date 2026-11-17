<script setup lang="ts">
import { ChevronDown, Plus, Tag, TriangleAlert } from '@lucide/vue'
import { computed, ref, shallowRef, watch } from 'vue'
import { RouterLink } from 'vue-router'

import type { ApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BasePagination } from '@/shared/components'

import LotDiscardDialog from '../components/LotDiscardDialog.vue'
import LotsFilters from '../components/LotsFilters.vue'
import LotsSummaryCards from '../components/LotsSummaryCards.vue'
import LotsTable from '../components/LotsTable.vue'
import ProductionTabs from '../components/ProductionTabs.vue'
import SeparateButton from '../components/SeparateButton.vue'
import { useDiscardLot } from '../composables/useDiscardLot'
import { useItemCategoryOptions, useLots, useLotsFilters, useLotsSummary } from '../composables/useLots'
import { useUnlottedItems } from '../composables/useSeparate'
import { LOTS_PAGE_SIZE, NOTICE_MS } from '../constants'
import { NEW_PRODUCTION_ROUTE_NAME } from '../route'
import type { LotListItem, OperatorIdentity } from '../types'
import { formatQuantity } from '../utils'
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
const unlotted = computed(() => summary.data.value?.unlotted_items_count ?? 0)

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

// The items behind the "Sem lote" alert, read only when asked for (production review R14)
const unlottedOpen = ref(false)
const unlottedItems = useUnlottedItems(unlottedOpen)

// "Descartar lote" from the row (review R15): the loss "Validade vencida" of the detail page
const discarding = useDiscardLot()
const discardTarget = ref<LotListItem | null>(null)
const discardOpen = ref(false)
const discardError = ref<string | null>(null)
/** A refusal of the PIN on the device (Production 19): the dialog stays on the identification. */
const discardPinError = shallowRef<ApiError | null>(null)
const discardedNotice = ref<string | null>(null)
let discardedTimer: ReturnType<typeof setTimeout> | undefined

function openDiscard(lot: LotListItem): void {
  discardTarget.value = lot
  discardError.value = null
  discardPinError.value = null
  discardOpen.value = true
}

// On the device, with who confirms with the PIN (Production 19)
async function discard(operator?: OperatorIdentity): Promise<void> {
  const lot = discardTarget.value
  if (!lot) return
  discardError.value = null
  const result = await discarding.discard(lot.id, operator)
  if ('error' in result) {
    if (result.pin) discardPinError.value = result.pin
    else discardError.value = result.error
    return
  }
  discardOpen.value = false
  clearTimeout(discardedTimer)
  discardedNotice.value = `Lote ${lot.code} descartado: perda de ${formatQuantity(lot.balance, lot.item.unit)} lançada.`
  discardedTimer = setTimeout(() => (discardedNotice.value = null), NOTICE_MS)
}

// "Separar insumo" in the header (Production 09 §1): its notice stays a moment
const separatedNotice = ref<string | null>(null)
let separatedTimer: ReturnType<typeof setTimeout> | undefined
function announceSeparated(message: string): void {
  clearTimeout(separatedTimer)
  separatedNotice.value = message
  separatedTimer = setTimeout(() => (separatedNotice.value = null), NOTICE_MS)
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
        <SeparateButton @separated="announceSeparated" />
        <RouterLink v-slot="{ navigate }" :to="{ name: routeName(NEW_PRODUCTION_ROUTE_NAME) }" custom>
          <BaseButton :leading-icon="Plus" class="w-full shrink-0 sm:w-auto" @click="navigate">Nova Produção</BaseButton>
        </RouterLink>
      </div>
    </header>

    <ProductionTabs />

    <BaseAlert v-if="separatedNotice" tone="success" live>{{ separatedNotice }}</BaseAlert>

    <!-- Frame 533-2: the expired lots with balance, blocked until the discard (decision 70) -->
    <BaseAlert v-if="expired > 0" data-part="expired-alert" tone="danger" :icon="TriangleAlert">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p class="font-semibold">
            {{ expired === 1 ? '1 lote vencido ainda tem saldo' : `${expired} lotes vencidos ainda têm saldo` }}
          </p>
          <p>Lote vencido fica bloqueado para uso e fora do saldo livre. Descarte para lançar a perda com o motivo "Validade vencida".</p>
        </div>
        <BaseButton variant="secondary" size="sm" @click="setStatus('expired')">Ver vencidos</BaseButton>
      </div>
    </BaseAlert>

    <BaseAlert v-if="discardedNotice" data-part="discarded-notice" tone="success" live>{{ discardedNotice }}</BaseAlert>

    <!-- Decision 49 (adjustment of decision 85): balance from before the lots. In amber, with the
         items and what to do with them (production review R14) -->
    <BaseAlert v-if="unlotted > 0" data-part="unlotted-alert" tone="warning">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p class="font-semibold">
            {{
              unlotted === 1
                ? '1 insumo semi-preparado tem saldo sem lote, de antes dos lotes'
                : `${unlotted} insumos semi-preparados têm saldo sem lote, de antes dos lotes`
            }}
          </p>
          <p>Ele não tem validade conhecida: na separação, use o sem lote antes dos lotes.</p>
        </div>
        <BaseButton
          variant="secondary"
          size="sm"
          :trailing-icon="ChevronDown"
          :aria-expanded="unlottedOpen"
          aria-controls="unlotted-items"
          @click="unlottedOpen = !unlottedOpen"
        >
          {{ unlottedOpen ? 'Ocultar insumos' : 'Ver insumos sem lote' }}
        </BaseButton>
      </div>
      <div v-if="unlottedOpen" id="unlotted-items" data-part="unlotted-items" class="mt-3 border-t border-amber-border pt-3">
        <p v-if="!unlottedItems.loaded.value">Carregando…</p>
        <p v-else-if="unlottedItems.items.value.length === 0">Todo o saldo sem lote já está separado.</p>
        <ul v-else class="flex flex-col gap-1">
          <li v-for="item in unlottedItems.items.value" :key="item.id" class="flex flex-wrap items-baseline justify-between gap-x-4">
            <span class="font-medium">{{ item.name }}</span>
            <span class="tabular-nums">{{ formatQuantity(item.unlotted_stored_quantity!, item.unit) }} guardados sem lote</span>
          </li>
        </ul>
      </div>
    </BaseAlert>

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
        :total="page && !lots.isError.value ? page.meta.total_items : null"
        class="border-b border-divider bg-surface-muted/40 p-5"
        @apply-search="applySearch"
        @update:status="setStatus"
        @update:category-id="setCategory"
      />
      <LotsTable :lots="rows" :loading="lots.isPending.value" :busy="lots.isPlaceholderData.value" :has-filters="hasActiveFilters || filters.page > 1" @clear-filters="clear" @discard="openDiscard">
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
  </section>
</template>
