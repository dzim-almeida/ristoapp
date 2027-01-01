<script setup lang="ts">
// Under a supplier: what it charged more for, and who charged less (Dashboard 15 D4)
import { computed } from 'vue'

import { formatMoney } from '@/shared/utils/decimal'

import type { SupplierRow } from '../../types'
import { overpaidItemText, plural } from '../../utils'

const { supplier } = defineProps<{ supplier: SupplierRow }>()
const more = computed(() => supplier.overpaid_items_total - supplier.overpaid_items.length)
</script>

<template>
  <div class="text-caption leading-5 text-text-body">
    <ul class="flex flex-col gap-1.5">
      <li v-for="row in supplier.overpaid_items" :key="`${row.item.id}-${row.reference_supplier.id}`" class="flex flex-wrap items-baseline justify-between gap-x-4">
        <span class="min-w-0 wrap-break-word"><span class="font-semibold text-text">{{ row.item.name }}</span>{{ overpaidItemText(row) }}</span>
        <span class="shrink-0 font-semibold text-text">{{ formatMoney(row.overpaid_value) }} a mais</span>
      </li>
    </ul>
    <p v-if="more > 0" class="pt-1.5 text-text-muted">e mais {{ plural(more, 'insumo', 'insumos') }}</p>
  </div>
</template>
