<script setup lang="ts">
import { Pencil, Trash2 } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseIconButton } from '@/shared/components'

import type { ItemSupplier } from '../types'
import { formatSupplierPrice, priceUpdateText } from '../utils'

const { row, disabled = false } = defineProps<{
  row: ItemSupplier
  /** Another action is running. */
  disabled?: boolean
}>()

const emit = defineEmits<{ edit: []; remove: [] }>()

const update = computed(() => priceUpdateText(row))
</script>

<template>
  <li
    data-part="supplier-line"
    class="flex flex-col gap-3 rounded-xl border border-border bg-surface p-4 md:flex-row md:items-center"
    :class="{ 'bg-surface-muted': !row.supplier.is_active }"
  >
    <div class="min-w-0 md:flex-1">
      <p class="flex min-w-0 items-center gap-2">
        <span class="truncate font-semibold" :class="row.supplier.is_active ? 'text-text' : 'text-text-body'" :title="row.supplier.name">
          {{ row.supplier.name }}
        </span>
        <BaseBadge v-if="!row.supplier.is_active" size="sm">Inativo</BaseBadge>
      </p>
      <p v-if="row.primary_vendor_name" data-part="supplier-vendor" class="truncate text-xs text-text-muted">
        Vendedor: {{ row.primary_vendor_name }}
      </p>
    </div>

    <div class="flex flex-col md:items-end md:text-right">
      <template v-if="row.price !== null">
        <span data-part="supplier-price" class="text-sm font-semibold text-text tabular-nums">{{ formatSupplierPrice(row.price, row.unit) }}</span>
        <span v-if="update" data-part="supplier-update" class="text-xs text-text-muted">{{ update.date }} · {{ update.source }}</span>
        <span v-else class="text-xs text-text-muted">—</span>
      </template>
      <template v-else>
        <span data-part="supplier-price" class="text-sm text-text-muted">Sem preço</span>
        <button
          type="button"
          :disabled="disabled"
          class="self-start rounded text-sm font-semibold text-primary hover:underline focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-60 md:self-end"
          @click="emit('edit')"
        >
          Informar preço
        </button>
      </template>
    </div>

    <div class="flex items-center gap-2">
      <BaseIconButton :icon="Pencil" :label="`Editar preço de ${row.supplier.name}`" :disabled="disabled" @click="emit('edit')" />
      <BaseIconButton :icon="Trash2" :label="`Desvincular ${row.supplier.name}`" :disabled="disabled" @click="emit('remove')" />
    </div>
  </li>
</template>
