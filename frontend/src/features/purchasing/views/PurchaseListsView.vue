<script setup lang="ts">
import { ArrowLeft, Plus } from '@lucide/vue'
import { useMediaQuery } from '@vueuse/core'
import { computed, onMounted, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseTableFooter } from '@/shared/components'

import PurchaseListsFilters from '../components/PurchaseListsFilters.vue'
import PurchaseListsTable from '../components/PurchaseListsTable.vue'
import { useNotice } from '../composables/useNotice'
import { usePurchaseListFilters } from '../composables/usePurchaseListFilters'
import { usePurchaseLists } from '../composables/usePurchaseLists'
import { LISTS_SUBTITLE, PURCHASE_LISTS_PAGE_SIZE } from '../constants'
import { PURCHASE_LIST_NEW_ROUTE_NAME, PURCHASES_LIST_ROUTE_NAME } from '../route'
import { listsNoun } from '../utils'

const router = useRouter()
const phone = useMediaQuery('(max-width: 639px)')

const { notice, noticeTone, announce } = useNotice()

// Coming from a deleted list (Purchasing 16): the notice shows once, and the state is cleared
onMounted(() => {
  const message = history.state?.notice
  if (typeof message === 'string') {
    announce(message)
    history.replaceState({ ...history.state, notice: undefined }, '')
  }
})

const { filters, searchText, hasActiveFilters, applySearch, setPage, setStatus, clear } = usePurchaseListFilters()
const lists = usePurchaseLists(filters)

const page = computed(() => lists.data.value)
const loadError = computed(() => (lists.error.value ? toApiError(lists.error.value).message : null))

// The page asked is past the end (e.g. a filter changed the total)
watch(page, (current) => {
  const totalPages = current?.meta.total_pages ?? 0
  if (totalPages > 0 && filters.value.page > totalPages) void setPage(totalPages)
})

function create(): void {
  void router.push({ name: PURCHASE_LIST_NEW_ROUTE_NAME })
}
</script>

<template>
  <section aria-labelledby="purchase-lists-title" class="flex flex-col gap-6">
    <header class="flex flex-col gap-4">
      <div>
        <RouterLink v-slot="{ navigate }" :to="{ name: PURCHASES_LIST_ROUTE_NAME }" custom>
          <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Compras</BaseButton>
        </RouterLink>
      </div>
      <div class="flex flex-wrap items-start justify-between gap-4">
        <div class="min-w-0 flex-1 basis-80">
          <h1 id="purchase-lists-title" class="text-2xl font-bold tracking-tight text-text">Listas de compra</h1>
          <p class="mt-1 max-w-[640px] text-sm text-text-muted">{{ LISTS_SUBTITLE }}</p>
        </div>
        <div data-part="header-actions" class="flex flex-wrap items-center gap-3">
          <!-- BaseButton is always a <button>: RouterLink custom gives it the navigation -->
          <RouterLink v-slot="{ navigate }" :to="{ name: PURCHASE_LIST_NEW_ROUTE_NAME }" custom>
            <BaseButton :leading-icon="Plus" class="w-full sm:w-auto" @click="navigate">Nova lista</BaseButton>
          </RouterLink>
        </div>
      </div>
    </header>

    <div v-if="notice" class="pointer-events-none fixed inset-x-4 bottom-4 z-50 mx-auto max-w-md">
      <BaseAlert class="pointer-events-auto shadow-popover" :tone="noticeTone" live>{{ notice }}</BaseAlert>
    </div>

    <div class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
      <h2 class="sr-only">Lista de listas de compra</h2>
      <PurchaseListsFilters
        v-model:search-text="searchText"
        :status="filters.status"
        class="border-b border-divider bg-surface-muted/40 p-5"
        @apply-search="applySearch"
        @update:status="setStatus"
      />
      <PurchaseListsTable
        :lists="loadError ? [] : (page?.data ?? [])"
        :loading="lists.isPending.value"
        :busy="lists.isPlaceholderData.value"
        :error="loadError"
        :has-filters="hasActiveFilters || filters.page > 1"
        :phone="phone"
        @clear-filters="clear"
        @retry="lists.refetch()"
        @create="create"
      />
      <BaseTableFooter
        v-if="page && !loadError"
        :page="filters.page"
        :page-size="PURCHASE_LISTS_PAGE_SIZE"
        :count="page.data.length"
        :total="page.meta.total_items"
        :noun="listsNoun"
        @update:page="setPage"
      />
    </div>
  </section>
</template>
