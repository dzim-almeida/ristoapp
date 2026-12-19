<script setup lang="ts">
import { Plus } from '@lucide/vue'
import { useMediaQuery } from '@vueuse/core'
import { computed, onMounted, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseTableFooter } from '@/shared/components'

import PurchaseFilters from '../components/PurchaseFilters.vue'
import PurchasesTable from '../components/PurchasesTable.vue'
import { useNotice } from '../composables/useNotice'
import { usePurchaseFilters } from '../composables/usePurchaseFilters'
import { usePurchases } from '../composables/usePurchases'
import { PURCHASES_PAGE_SIZE } from '../constants'
import { PURCHASE_NEW_ROUTE_NAME } from '../route'
import { draftsNoun, purchasesNoun } from '../utils'

const router = useRouter()
const phone = useMediaQuery('(max-width: 639px)')

const { notice, noticeTone, announce } = useNotice()

// Coming from a discarded draft: the notice shows once, and the state is cleared (Purchasing 06 §8.5)
onMounted(() => {
  const message = history.state?.notice
  if (typeof message === 'string') {
    announce(message)
    history.replaceState({ ...history.state, notice: undefined }, '')
  }
})

const { filters, searchText, hasActiveFilters, applySearch, setPage, setTab, setStatus, clear } = usePurchaseFilters()
const purchases = usePurchases(filters)

const page = computed(() => purchases.data.value)
const loadError = computed(() => (purchases.error.value ? toApiError(purchases.error.value).message : null))
const isDrafts = computed(() => filters.value.tab === 'drafts')

// The page asked is past the end (e.g. a filter changed the total)
watch(page, (current) => {
  const totalPages = current?.meta.total_pages ?? 0
  if (totalPages > 0 && filters.value.page > totalPages) void setPage(totalPages)
})

function create(): void {
  void router.push({ name: PURCHASE_NEW_ROUTE_NAME })
}
</script>

<template>
  <section aria-labelledby="purchases-page-title" class="flex flex-col gap-6">
    <header class="flex flex-wrap items-start justify-between gap-4">
      <div class="min-w-0 flex-1 basis-80">
        <h1 id="purchases-page-title" class="mt-1 text-2xl font-bold tracking-tight text-text">Compras</h1>
        <p class="mt-1 max-w-[640px] text-sm text-text-muted">
          Monte compras, acompanhe as entregas de cada fornecedor e receba no estoque.
        </p>
      </div>
      <div data-part="header-actions" class="flex flex-wrap items-center gap-3">
        <!-- BaseButton is always a <button>: RouterLink custom gives it the navigation -->
        <RouterLink v-slot="{ navigate }" :to="{ name: PURCHASE_NEW_ROUTE_NAME }" custom>
          <BaseButton :leading-icon="Plus" class="w-full sm:w-auto" @click="navigate">Nova compra</BaseButton>
        </RouterLink>
      </div>
    </header>

    <div v-if="notice" class="pointer-events-none fixed inset-x-4 bottom-4 z-50 mx-auto max-w-md">
      <BaseAlert class="pointer-events-auto shadow-popover" :tone="noticeTone" live>{{ notice }}</BaseAlert>
    </div>

    <div class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
      <h2 class="sr-only">{{ isDrafts ? 'Lista de rascunhos' : 'Lista de compras' }}</h2>
      <PurchaseFilters
        v-model:search-text="searchText"
        :tab="filters.tab"
        :status="filters.status"
        class="border-b border-divider bg-surface-muted/40 p-5"
        @apply-search="applySearch"
        @update:tab="setTab"
        @update:status="setStatus"
      />
      <PurchasesTable
        :purchases="loadError ? [] : (page?.data ?? [])"
        :tab="filters.tab"
        :loading="purchases.isPending.value"
        :busy="purchases.isPlaceholderData.value"
        :error="loadError"
        :has-filters="hasActiveFilters || filters.page > 1"
        :phone="phone"
        @clear-filters="clear"
        @retry="purchases.refetch()"
        @create="create"
      />
      <BaseTableFooter
        v-if="page && !loadError"
        :page="filters.page"
        :page-size="PURCHASES_PAGE_SIZE"
        :count="page.data.length"
        :total="page.meta.total_items"
        :noun="isDrafts ? draftsNoun : purchasesNoun"
        @update:page="setPage"
      />
    </div>
  </section>
</template>
