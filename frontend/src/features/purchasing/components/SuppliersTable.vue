<script setup lang="ts">
import { Truck } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseBadge, BaseButton, BaseEmptyState, BaseTable, type TableColumn } from '@/shared/components'
import { formatPhone } from '@/shared/utils/phone'

import { SUPPLIER_EDIT_ROUTE_NAME } from '../route'
import type { SupplierListEntry } from '../types'
import { vendorCountText } from '../utils'
import SupplierActionsMenu from './SupplierActionsMenu.vue'

const {
  suppliers,
  loading = false,
  busy = false,
  error = null,
  hasFilters = false,
  phone = false,
} = defineProps<{
  suppliers: SupplierListEntry[]
  /** First load: skeleton rows. */
  loading?: boolean
  /** A new page or filter is loading: the current rows stay, busy. */
  busy?: boolean
  /** Message of the failed load. */
  error?: string | null
  hasFilters?: boolean
  /** Phone: rows as cards, without sideways scrolling. */
  phone?: boolean
}>()

const emit = defineEmits<{
  edit: [supplier: SupplierListEntry]
  clearFilters: []
  retry: []
  create: []
}>()

const columns = computed<TableColumn[]>(() => [
  { key: 'name', label: 'Fornecedor' },
  { key: 'primary', label: 'Vendedor principal' },
  { key: 'items', label: 'Insumos', align: 'end' },
  { key: 'status', label: 'Situação' },
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
])
</script>

<template>
  <div class="[&>div]:rounded-none [&>div]:border-0">
    <!-- The table sits inside the card of the screen: its own border and radius go away -->
    <BaseTable
      :columns="columns"
      :rows="suppliers"
      :row-key="(supplier: SupplierListEntry) => supplier.id"
      :row-muted="(supplier: SupplierListEntry) => !supplier.is_active"
      :loading="loading || busy"
      :stacked="phone"
      caption="Fornecedores"
    >
      <template #cell-name="{ row }">
        <div class="min-w-0 max-w-80">
          <RouterLink
            :to="{ name: SUPPLIER_EDIT_ROUTE_NAME, params: { supplierId: row.id } }"
            class="block truncate rounded font-semibold hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
            :title="row.name"
            :class="row.is_active ? 'text-text' : 'text-text-muted'"
          >
            {{ row.name }}
          </RouterLink>
          <p class="mt-0.5 text-xs text-text-muted">{{ vendorCountText(row.vendor_count) }}</p>
        </div>
      </template>
      <template #cell-primary="{ row }">
        <div v-if="row.primary_vendor" class="min-w-0">
          <p class="truncate" :class="row.is_active ? 'text-text' : 'text-text-muted'">{{ row.primary_vendor.name }}</p>
          <p class="text-xs text-text-muted tabular-nums">{{ formatPhone(row.primary_vendor.phone) }}</p>
        </div>
        <span v-else class="text-text-muted">Sem vendedor</span>
      </template>
      <template #cell-items="{ row }">
        <span :class="row.item_count === 0 || !row.is_active ? 'text-text-muted' : 'font-semibold text-text'" class="tabular-nums">{{ row.item_count }}</span>
      </template>
      <template #cell-status="{ row }">
        <BaseBadge :tone="row.is_active ? 'success' : 'neutral'" dot>{{ row.is_active ? 'Ativo' : 'Inativo' }}</BaseBadge>
      </template>
      <template #cell-actions="{ row }">
        <div class="flex justify-end">
          <SupplierActionsMenu :supplier="row" @edit="(supplier) => emit('edit', supplier)" />
        </div>
      </template>

      <!-- Phone: one card per supplier, the menu in the corner (Purchasing 01 §9.2) -->
      <template #card="{ row }">
        <div class="flex flex-col gap-2 p-4" :class="row.is_active ? '' : 'opacity-60'">
          <div class="flex items-start justify-between gap-2">
            <div class="flex min-w-0 flex-wrap items-center gap-2">
              <RouterLink
                :to="{ name: SUPPLIER_EDIT_ROUTE_NAME, params: { supplierId: row.id } }"
                class="min-w-0 truncate rounded font-semibold text-text hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
                :title="row.name"
              >
                {{ row.name }}
              </RouterLink>
              <BaseBadge :tone="row.is_active ? 'success' : 'neutral'" dot>{{ row.is_active ? 'Ativo' : 'Inativo' }}</BaseBadge>
            </div>
            <SupplierActionsMenu :supplier="row" @edit="(supplier) => emit('edit', supplier)" />
          </div>
          <p class="text-xs text-text-muted">{{ vendorCountText(row.vendor_count) }}</p>
          <p v-if="row.primary_vendor" class="text-sm text-text">
            {{ row.primary_vendor.name }}
            <span class="text-text-muted tabular-nums">· {{ formatPhone(row.primary_vendor.phone) }}</span>
          </p>
          <p v-else class="text-sm text-text-muted">Sem vendedor</p>
          <p class="text-xs text-text-muted tabular-nums">{{ row.item_count }} {{ row.item_count === 1 ? 'insumo' : 'insumos' }}</p>
        </div>
      </template>

      <template #empty>
        <BaseEmptyState v-if="error" title="Não foi possível carregar os fornecedores" :description="error" as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('retry')">Tentar novamente</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else-if="hasFilters"
          title="Nenhum fornecedor encontrado"
          description="Ajuste a busca ou o filtro de situação."
          as="h3"
        >
          <template #actions>
            <BaseButton variant="secondary" @click="emit('clearFilters')">Limpar filtros</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else
          :icon="Truck"
          title="Nenhum fornecedor cadastrado"
          description="Cadastre o primeiro fornecedor para vincular insumos e preços."
          as="h3"
        >
          <template #actions>
            <BaseButton @click="emit('create')">Cadastrar fornecedor</BaseButton>
          </template>
        </BaseEmptyState>
      </template>
    </BaseTable>
  </div>
</template>
