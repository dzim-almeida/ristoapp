<script setup lang="ts">
import { Plus } from '@lucide/vue'
import { useMediaQuery } from '@vueuse/core'
import { computed, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseButton, BaseTableFooter } from '@/shared/components'

import SupplierFilters from '../components/SupplierFilters.vue'
import SuppliersTable from '../components/SuppliersTable.vue'
import { useSupplierFilters } from '../composables/useSupplierFilters'
import { useSuppliers } from '../composables/useSuppliers'
import { SUPPLIERS_PAGE_SIZE } from '../constants'
import { SUPPLIER_EDIT_ROUTE_NAME, SUPPLIER_NEW_ROUTE_NAME } from '../route'
import type { SupplierListEntry } from '../types'
import { suppliersNoun } from '../utils'

const router = useRouter()
const phone = useMediaQuery('(max-width: 639px)')

const { filters, searchText, hasActiveFilters, applySearch, setPage, setStatus, clear } = useSupplierFilters()
const suppliers = useSuppliers(filters)

const page = computed(() => suppliers.data.value)
const loadError = computed(() => (suppliers.error.value ? toApiError(suppliers.error.value).message : null))

// The page asked is past the end (e.g. a filter changed the total)
watch(page, (current) => {
  const totalPages = current?.meta.total_pages ?? 0
  if (totalPages > 0 && filters.value.page > totalPages) void setPage(totalPages)
})

function edit(supplier: SupplierListEntry): void {
  void router.push({ name: SUPPLIER_EDIT_ROUTE_NAME, params: { supplierId: supplier.id } })
}

function create(): void {
  void router.push({ name: SUPPLIER_NEW_ROUTE_NAME })
}
</script>

<template>
  <section aria-labelledby="suppliers-page-title" class="flex flex-col gap-6">
    <header class="flex flex-wrap items-start justify-between gap-4">
      <div class="min-w-0 flex-1 basis-80">
        <h1 id="suppliers-page-title" class="mt-1 text-2xl font-bold tracking-tight text-text">Fornecedores</h1>
        <p class="mt-1 max-w-[640px] text-sm text-text-muted">
          Cadastre fornecedores e vendedores e mantenha o preço dos insumos que cada um vende.
        </p>
      </div>
      <div data-part="header-actions" class="flex flex-wrap items-center gap-3">
        <!-- BaseButton is always a <button>: RouterLink custom gives it the navigation -->
        <RouterLink v-slot="{ navigate }" :to="{ name: SUPPLIER_NEW_ROUTE_NAME }" custom>
          <BaseButton :leading-icon="Plus" class="w-full sm:w-auto" @click="navigate">Cadastrar fornecedor</BaseButton>
        </RouterLink>
      </div>
    </header>

    <div class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
      <h2 class="sr-only">Lista de fornecedores</h2>
      <SupplierFilters
        v-model:search-text="searchText"
        :status="filters.status"
        class="border-b border-divider bg-surface-muted/40 p-5"
        @apply-search="applySearch"
        @update:status="setStatus"
      />
      <SuppliersTable
        :suppliers="loadError ? [] : (page?.data ?? [])"
        :loading="suppliers.isPending.value"
        :busy="suppliers.isPlaceholderData.value"
        :error="loadError"
        :has-filters="hasActiveFilters || filters.page > 1"
        :phone="phone"
        @edit="edit"
        @clear-filters="clear"
        @retry="suppliers.refetch()"
        @create="create"
      />
      <BaseTableFooter
        v-if="page && !loadError"
        :page="filters.page"
        :page-size="SUPPLIERS_PAGE_SIZE"
        :count="page.data.length"
        :total="page.meta.total_items"
        :noun="suppliersNoun"
        @update:page="setPage"
      />
    </div>
  </section>
</template>
