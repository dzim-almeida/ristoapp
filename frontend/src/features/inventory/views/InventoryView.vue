<script setup lang="ts">
import { Box, Info, Layers, Plus, Upload } from '@lucide/vue'
import { computed, nextTick, watch } from 'vue'
import { RouterLink } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseConfirmDialog, BaseTableFooter } from '@/shared/components'

import InventoryFilters from '../components/InventoryFilters.vue'
import InventoryItemsTable from '../components/InventoryItemsTable.vue'
import InventoryKindSelector from '../components/InventoryKindSelector.vue'
import InventorySummaryCards from '../components/InventorySummaryCards.vue'
import LastCountBanner from '../components/LastCountBanner.vue'
import { useGroupedCategoryOptions } from '../composables/useGroupedCategoryOptions'
import { useGroupFilterOptions } from '../composables/useGroupFilterOptions'
import { useInventoryFilters } from '../composables/useInventoryFilters'
import { useInventoryItems } from '../composables/useInventoryItems'
import { useInventorySummary } from '../composables/useInventorySummary'
import { useItemStatusActions } from '../composables/useItemStatusActions'
import { INVENTORY_PAGE_SIZE, LOTS_ROUTE_NAME } from '../constants'
import { ADD_ITEM_ROUTE_NAME, GROUPS_ROUTE_NAME, IMPORT_ITEMS_ROUTE_NAME } from '../route'
import { readInventoryNotice } from '../schemas/item-form.schema'
import { itemsNoun } from '../utils'

const auth = useAuthStore()
// The API also answers null values and 403: the role here is a convenience (decision 16)
const canEdit = computed(() => auth.hasRole('admin', 'stockist'))
const canViewCosts = computed(() => !auth.hasRole('cook'))
// The cook sees name, unit and category only: no cards, no level, no banner (Inventory 41 §10.1)
const cookMode = computed(() => !canEdit.value)

const {
  filters,
  searchText,
  hasActiveFilters,
  applySearch,
  setCategory,
  setGroups,
  setStatus,
  setLevel,
  setResale,
  setKind,
  setPage,
  clear,
} = useInventoryFilters()
const items = useInventoryItems(filters, cookMode)
const summary = useInventorySummary(
  computed(() => filters.value.kind),
  computed(() => filters.value.groupIds),
  computed(() => !cookMode.value),
)
const groupOptions = useGroupFilterOptions()
const groups = computed(() => groupOptions.data.value ?? [])
// The semi-prepared view has no group filter: its categories are the system group's (Inventory 49 D4)
const semiPreparedView = computed(() => filters.value.kind === 'semi_prepared')
const categoryGroupIds = computed(() => {
  if (!semiPreparedView.value) return filters.value.groupIds
  const system = groups.value.find((group) => group.isSystem)
  return system ? [system.id] : []
})
const { sections: categorySections } = useGroupedCategoryOptions(categoryGroupIds)
const actions = useItemStatusActions()

// Notice of the page left behind (registration), brought by history.state: read once and
// removed, so an F5 or a "Back" does not show it again (as Team 05 §9.1)
const inventoryNotice = readInventoryNotice(history.state)
if (inventoryNotice) {
  actions.announce(inventoryNotice)
  history.replaceState({ ...history.state, inventoryNotice: undefined }, '')
}

const pendingLimits = computed(() => summary.data.value?.pending_limits ?? 0)
const page = computed(() => items.data.value)
const loadError = computed(() => (items.error.value ? toApiError(items.error.value).message : null))

function retry(): void {
  void items.refetch()
  if (!cookMode.value) void summary.refetch()
}

// The page asked is past the end (e.g. the last item of the last page was deactivated)
watch(page, (current) => {
  const totalPages = current?.meta.total_pages ?? 0
  if (totalPages > 0 && filters.value.page > totalPages) void setPage(totalPages)
})

// A group of the URL that is no longer one (old link, deleted): it leaves the filter, and a
// semi-prepared view has none (Inventory 49 D4, D10)
watch(
  [() => groupOptions.data.value, () => filters.value.groupIds, semiPreparedView],
  ([options, groupIds, semiPrepared]) => {
    if (semiPrepared) {
      if (groupIds.length > 0) void setGroups([])
      return
    }
    if (!options) return
    const known = groupIds.filter((id) => options.some((option) => option.id === id))
    if (known.length !== groupIds.length) void setGroups(known)
  },
)

// A category of the URL that is no longer an option (old link, deactivated, or not in the chosen
// groups): the filter goes away instead of an empty list without explanation (Inventory 05 D5, 49 D10)
watch(
  [categorySections, () => filters.value.categoryId],
  ([sections, categoryId]) => {
    if (sections && categoryId && !sections.some((section) => section.categories.some((category) => category.id === categoryId))) {
      void setCategory(null)
    }
  },
)

// A deactivated item leaves the list of active items: the focus goes to the table title
watch(actions.removals, async () => {
  if (filters.value.status !== 'active') return
  await nextTick()
  document.getElementById('inventory-items-title')?.focus()
})

const confirmOpen = computed({
  get: () => actions.confirmOpen.value,
  set: (value) => {
    if (!value) actions.cancel()
  },
})
</script>

<template>
  <section aria-labelledby="inventory-title" class="flex flex-col gap-6">
    <header class="flex flex-wrap items-start justify-between gap-4">
      <div>
        <p class="flex items-center gap-1.5 text-xs font-semibold tracking-wider text-primary uppercase">
          <Box class="size-3.5" aria-hidden="true" />
          Módulo de suprimentos
        </p>
        <h1 id="inventory-title" class="mt-1 text-2xl font-bold tracking-tight text-text">Visão Geral de Estoque</h1>
        <p class="mt-1 text-sm text-text-muted">{{ cookMode ? 'Nome, unidade, grupo e categoria dos insumos do restaurante.' : 'Saldo, valor e nível de estoque dos insumos do restaurante.' }}</p>
      </div>
      <!-- "Grupos" (the three roles read them, Inventory 48 D13) and "Novo Insumo" (admin and stockist, Inventory 07) -->
      <div data-part="header-actions" class="flex flex-wrap gap-3">
        <!-- Decision 88 (V7): the lots of the semi-prepared items, before "Grupos" -->
        <RouterLink v-if="filters.kind === 'semi_prepared'" v-slot="{ navigate }" :to="{ name: LOTS_ROUTE_NAME }" custom>
          <BaseButton variant="secondary" :leading-icon="Layers" class="w-full sm:w-auto" @click="navigate">Ver lotes</BaseButton>
        </RouterLink>
        <!-- BaseButton is always a <button>: RouterLink custom gives it the navigation -->
        <RouterLink v-slot="{ navigate }" :to="{ name: GROUPS_ROUTE_NAME }" custom>
          <BaseButton variant="secondary" :leading-icon="Layers" class="w-full sm:w-auto" @click="navigate">Grupos</BaseButton>
        </RouterLink>
        <RouterLink v-if="canEdit && filters.kind !== 'semi_prepared'" v-slot="{ navigate }" :to="{ name: IMPORT_ITEMS_ROUTE_NAME }" custom>
          <BaseButton variant="secondary" :leading-icon="Upload" class="w-full sm:w-auto" @click="navigate">Importar insumos</BaseButton>
        </RouterLink>
        <RouterLink v-if="canEdit" v-slot="{ navigate }" :to="{ name: ADD_ITEM_ROUTE_NAME }" custom>
          <BaseButton :leading-icon="Plus" class="w-full sm:w-auto" @click="navigate">Novo Insumo</BaseButton>
        </RouterLink>
      </div>
    </header>

    <BaseAlert v-if="actions.notice.value" :tone="actions.noticeTone.value" live>{{ actions.notice.value }}</BaseAlert>

    <BaseAlert v-if="pendingLimits" tone="warning" live data-part="pending-stock-limits">
      <div class="flex flex-wrap items-center gap-3">
        <span>{{ pendingLimits === 1 ? 'Há 1 insumo com limites de estoque pendentes.' : `Há ${pendingLimits} insumos com limites de estoque pendentes.` }}</span>
        <RouterLink v-slot="{ navigate }" :to="{ query: { nivel: 'pending_limits' } }" custom>
          <BaseButton variant="secondary" size="sm" @click="navigate">
            {{ canEdit ? 'Editar insumos' : 'Ver insumos' }}
          </BaseButton>
        </RouterLink>
      </div>
    </BaseAlert>

    <LastCountBanner v-if="!cookMode" />

    <!-- Above the cards: the kind is the view of the cards and of the table (D1) -->
    <InventoryKindSelector class="self-start" :model-value="filters.kind" @update:model-value="setKind" />

    <InventorySummaryCards
      v-if="!cookMode"
      :summary="summary.data.value ?? null"
      :loading="summary.isPending.value"
      :error="summary.isError.value"
      :show-value="canViewCosts"
      :filtered="filters.groupIds.length > 0"
    />

    <!-- The list does not change (V7): the lots live in Produções -->
    <BaseAlert v-if="filters.kind === 'semi_prepared'" data-part="lots-note" :icon="Info">
      Produzidos têm lote e validade. O saldo da lista é a soma dos lotes e do sem lote; veja cada lote e a validade em
      "Ver lotes".
    </BaseAlert>

    <div class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
      <h2 id="inventory-items-title" tabindex="-1" class="sr-only">Insumos</h2>
      <InventoryFilters
        v-model:search-text="searchText"
        :category-id="filters.categoryId"
        :group-ids="filters.groupIds"
        :groups="groups"
        :groups-ready="groupOptions.isSuccess.value"
        :status="filters.status"
        :level="filters.level"
        :resale="filters.resale"
        :kind="filters.kind"
        :categories="categorySections"
        :show-level="!cookMode"
        class="border-b border-divider bg-surface-muted/40 p-5"
        @apply-search="applySearch"
        @update:category-id="setCategory"
        @update:group-ids="setGroups"
        @update:status="setStatus"
        @update:level="setLevel"
        @update:resale="setResale"
      />
      <InventoryItemsTable
        :items="loadError ? [] : (page?.data ?? [])"
        :cook="cookMode"
        :show-values="canViewCosts"
        :can-edit="canEdit"
        :loading="items.isPending.value"
        :busy="items.isPlaceholderData.value"
        :actions-disabled="actions.busy.value"
        :error="loadError"
        :has-filters="hasActiveFilters"
        :semi-prepared-view="filters.kind === 'semi_prepared'"
        @request="actions.request"
        @clear-filters="clear"
        @retry="retry"
      >
        <template v-if="canEdit" #empty-actions>
          <RouterLink v-slot="{ navigate }" :to="{ name: ADD_ITEM_ROUTE_NAME }" custom>
            <BaseButton :leading-icon="Plus" @click="navigate">Novo Insumo</BaseButton>
          </RouterLink>
        </template>
      </InventoryItemsTable>
      <BaseTableFooter
        v-if="page && !loadError"
        :page="filters.page"
        :page-size="INVENTORY_PAGE_SIZE"
        :count="page.data.length"
        :total="page.meta.total_items"
        :noun="itemsNoun"
        @update:page="setPage"
      />
    </div>

    <BaseConfirmDialog
      v-model:open="confirmOpen"
      :title="actions.confirmation.value?.title ?? ''"
      :confirm-label="actions.confirmation.value?.confirmLabel ?? ''"
      :tone="actions.confirmation.value?.tone"
      :loading="actions.busy.value"
      @confirm="actions.confirm"
    >
      <p>{{ actions.confirmation.value?.body }}</p>
      <BaseAlert v-if="actions.dialogError.value" tone="danger" live class="mt-4">{{ actions.dialogError.value }}</BaseAlert>
    </BaseConfirmDialog>
  </section>
</template>
