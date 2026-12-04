<script setup lang="ts">
import { ChefHat, Plus, ScanLine, TriangleAlert } from '@lucide/vue'
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseAlert, BaseButton, BasePagination } from '@/shared/components'
import { isDeclaredLossAvailable, requestDeclaredLoss } from '@/shared/composables/useDeclaredLoss'
import { isLabelReadingAvailable, requestLabelReading } from '@/shared/composables/useLabelReading'

import ExpiryReviewBanner from '../components/ExpiryReviewBanner.vue'
import ExpiryReviewDrawer from '../components/ExpiryReviewDrawer.vue'
import OrdersFilters from '../components/OrdersFilters.vue'
import OrdersSummaryCards from '../components/OrdersSummaryCards.vue'
import OrdersTable from '../components/OrdersTable.vue'
import ProductionTabs from '../components/ProductionTabs.vue'
import { useLotsSummary } from '../composables/useLots'
import { useCategoryOptions } from '../composables/useCategoryOptions'
import { useExpiryAlerts } from '../composables/useExpiryAlerts'
import { useOrders } from '../composables/useOrders'
import { useOrdersFilters } from '../composables/useOrdersFilters'
import { useOrdersSummary } from '../composables/useOrdersSummary'
import { NOTICE_MS, ORDERS_PAGE_SIZE } from '../constants'
import { NEW_PRODUCTION_ROUTE_NAME } from '../route'
import type { OrdersQuery } from '../types'
import { periodRange, readProductionNotice, todayText } from '../utils'
import { useProductionApi } from '../composables/useProductionApi'

// The device has its own lines (previews 02 and 26)
const { routeName, device } = useProductionApi()
const {
  filters,
  periodChoice,
  searchText,
  hasActiveFilters,
  applySearch,
  setStatus,
  setCategory,
  setPeriod,
  setCustomRange,
  setPage,
  clear,
} = useOrdersFilters()

// The browser's day: "hoje" is today's opening; "todos" sends no period
const query = computed<OrdersQuery>(() => ({
  search: filters.value.search,
  status: filters.value.status,
  categoryId: filters.value.categoryId,
  period: periodRange(filters.value.period, new Date(), { from: filters.value.from, to: filters.value.to }),
  page: filters.value.page,
}))
const orders = useOrders(query)
const summary = useOrdersSummary()
const categoryOptions = useCategoryOptions()
// The two cards of expiry (D7): the summary of the lots, for every role
const lotsSummary = useLotsSummary()
const range = computed(() => ({ start: filters.value.from, end: filters.value.to }))
const today = todayText(new Date())

const page = computed(() => orders.data.value)
const rows = computed(() => (orders.isError.value ? [] : (page.value?.data ?? [])))

// Notice of the Nova Produção ("2 ordens criadas: OP-…"), brought by history.state: read once
// and removed, as the inventory's
const notice = ref(readProductionNotice(history.state))
let noticeTimer: ReturnType<typeof setTimeout> | undefined
if (notice.value) {
  history.replaceState({ ...history.state, productionNotice: undefined }, '')
  noticeTimer = setTimeout(() => (notice.value = null), NOTICE_MS)
}
onBeforeUnmount(() => clearTimeout(noticeTimer))

function retry(): void {
  void orders.refetch()
  void summary.refetch()
}

// The page asked is past the end (e.g. an old link): back to the last one
watch(page, (current) => {
  const totalPages = current?.meta.total_pages ?? 0
  if (totalPages > 0 && filters.value.page > totalPages) void setPage(totalPages)
})

/** "Exibindo 1 a 6 de 18 ordens", as the Figma footer (the numbers in bold). */
const shown = computed(() => {
  const current = page.value
  if (!current || current.meta.total_items === 0) return null
  const from = (filters.value.page - 1) * ORDERS_PAGE_SIZE + 1
  return { from, to: from + current.data.length - 1, total: current.meta.total_items }
})

// "Ler etiqueta" through the bridge of Inventory 32: the app's host, or the device's (Operational 10)
const canRead = computed(() => isLabelReadingAvailable())
// "Declarar perda" of the device header (A01); the app declares in Estoque and Minhas movimentações
const canDeclareLoss = computed(() => device && isDeclaredLossAvailable())
function declareLoss(): void {
  void requestDeclaredLoss({ mode: 'declare' })
}
async function readLabel(): Promise<void> {
  const answer = await requestLabelReading()
  if (answer.status === 'closed' && answer.changed) {
    retry()
    void lotsSummary.refetch()
  }
}

// "Validade a revisar": the admin of the app only (count decision 140)
const auth = useAuthStore()
const isAdmin = computed(() => !device && auth.hasRole('admin'))
const expiry = useExpiryAlerts(isAdmin)
const reviewOpen = ref(false)
const reviewError = ref<string | null>(null)
function openReview(): void {
  reviewError.value = null
  reviewOpen.value = true
}
async function markSeen(useId: string): Promise<void> {
  reviewError.value = await expiry.markSeen(useId)
}
// The last card marked closes the drawer
watch(
  () => expiry.alerts.value.length,
  (count) => {
    if (count === 0) reviewOpen.value = false
  },
)
</script>

<template>
  <section aria-labelledby="production-title" class="flex flex-col gap-6">
    <header class="flex flex-wrap items-start justify-between gap-4">
      <div class="min-w-0 flex-1 basis-96">
        <!-- The line of the other overviews and of the other pages of Produções (review R10) -->
        <p data-part="eyebrow" class="flex items-center gap-1.5 text-xs font-semibold tracking-wider text-primary uppercase">
          <ChefHat class="size-3.5" aria-hidden="true" />
          Módulo de produção
        </p>
        <h1 id="production-title" class="mt-1 text-2xl font-bold tracking-tight text-text">Visão Geral de Produção</h1>
        <p class="mt-1 text-sm text-text-muted">
          <template v-if="device">Consulte as ordens da cozinha. Ações com cadeado pedem o PIN de quem executa.</template>
          <template v-else>Gerencie suas preparações, acompanhe as ordens de produção e mantenha a rastreabilidade da cozinha.</template>
        </p>
      </div>
      <!-- Every role opens orders (decision 17). BaseButton is always a <button>: RouterLink custom
           gives it the navigation -->
      <div class="flex w-full flex-col gap-3 sm:w-auto sm:flex-row">
        <BaseButton
          v-if="canDeclareLoss"
          variant="secondary"
          :leading-icon="TriangleAlert"
          class="w-full shrink-0 sm:w-auto"
          @click="declareLoss"
        >
          Declarar perda
        </BaseButton>
        <BaseButton v-if="canRead && !device" variant="secondary" :leading-icon="ScanLine" class="w-full shrink-0 sm:w-auto" @click="readLabel">
          Ler etiqueta
        </BaseButton>
        <RouterLink v-slot="{ navigate }" :to="{ name: routeName(NEW_PRODUCTION_ROUTE_NAME) }" custom>
          <BaseButton :variant="device && canRead ? 'secondary' : 'primary'" :leading-icon="Plus" class="w-full shrink-0 sm:w-auto" @click="navigate">
            Nova Produção
          </BaseButton>
        </RouterLink>
        <!-- The device: the reading is the main action of the kitchen (A01) -->
        <BaseButton v-if="canRead && device" :leading-icon="ScanLine" class="w-full shrink-0 sm:w-auto" @click="readLabel">Ler etiqueta</BaseButton>
      </div>
    </header>

    <ProductionTabs />

    <BaseAlert v-if="notice" tone="success" live>{{ notice }}</BaseAlert>

    <ExpiryReviewBanner v-if="expiry.alerts.value.length > 0" :count="expiry.alerts.value.length" @open="openReview" />

    <OrdersSummaryCards
      :summary="summary.data.value ?? null"
      :lots="lotsSummary.data.value ?? null"
      :loading="summary.isPending.value"
      :error="summary.isError.value"
    />

    <BaseAlert v-if="orders.isError.value" tone="danger" live>
      <div class="flex flex-wrap items-center justify-between gap-3">
        <span>Não foi possível carregar as ordens de produção.</span>
        <BaseButton variant="secondary" size="sm" @click="retry">Tentar de novo</BaseButton>
      </div>
    </BaseAlert>

    <!-- The card of the recipes overview: toolbar, table and footer -->
    <div data-part="orders-card" class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
      <h2 id="orders-table-title" tabindex="-1" class="sr-only">Ordens de produção</h2>
      <OrdersFilters
        v-model:search-text="searchText"
        :status="filters.status"
        :category-id="filters.categoryId"
        :period="periodChoice"
        :range="range"
        :max-day="today"
        :categories="categoryOptions.data.value ?? []"
        class="border-b border-divider bg-surface-muted/40 p-5"
        @apply-search="applySearch"
        @update:status="setStatus"
        @update:category-id="setCategory"
        @update:period="setPeriod"
        @update:range="setCustomRange"
      />
      <OrdersTable
        :orders="rows"
        :loading="orders.isPending.value"
        :busy="orders.isPlaceholderData.value"
        :has-filters="hasActiveFilters || filters.page > 1"
        @clear-filters="clear"
      >
        <template #empty-actions>
          <RouterLink v-slot="{ navigate }" :to="{ name: routeName(NEW_PRODUCTION_ROUTE_NAME) }" custom>
            <BaseButton :leading-icon="Plus" @click="navigate">Nova Produção</BaseButton>
          </RouterLink>
        </template>
      </OrdersTable>
      <footer
        v-if="shown"
        class="flex flex-col gap-3 border-t border-divider px-6 py-3 md:flex-row md:items-center md:justify-between"
      >
        <p data-part="range" class="text-xs text-text-muted">
          Exibindo <strong class="font-bold text-text">{{ shown.from }}</strong> a
          <strong class="font-bold text-text">{{ shown.to }}</strong> de
          <strong class="font-bold text-text">{{ shown.total }}</strong> ordens
        </p>
        <BasePagination
          :page="filters.page"
          :page-size="ORDERS_PAGE_SIZE"
          :total="page!.meta.total_items"
          label="Paginação das ordens de produção"
          class="md:flex-1 md:justify-end"
          @update:page="setPage"
        />
      </footer>
    </div>

    <ExpiryReviewDrawer
      v-if="isAdmin"
      v-model:open="reviewOpen"
      :alerts="expiry.alerts.value"
      :busy="expiry.pending.value"
      :error="reviewError"
      @seen="markSeen"
    />
  </section>
</template>
