<script setup lang="ts">
// What a supplier charged over the lowest price; when there is something to see, it opens the items
import { ChevronDown } from '@lucide/vue'
import { computed } from 'vue'

import { compareDecimal } from '@/shared/utils/decimal'

import type { SupplierRow } from '../../types'
import { wholeMoney } from '../../utils'

const { row } = defineProps<{ row: SupplierRow; open: boolean }>()
defineEmits<{ toggle: [] }>()

const text = computed(() => {
  if (row.overpaid_value !== null) return wholeMoney(row.overpaid_value)
  return row.supplier ? 'Sem comparação' : '—'
})
const opens = computed(() => row.overpaid_value !== null && compareDecimal(row.overpaid_value, '0') > 0 && row.overpaid_items.length > 0)
</script>

<template>
  <button
    v-if="opens"
    type="button"
    :aria-expanded="open"
    :aria-label="`Ver insumos de ${row.supplier?.name}, pago acima do menor preço: ${text}`"
    class="-my-1 inline-flex items-center gap-1 rounded-sm py-1 font-semibold whitespace-nowrap text-danger-text focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    @click="$emit('toggle')"
  >
    {{ text }}
    <ChevronDown aria-hidden="true" :class="['size-4 transition-transform motion-reduce:transition-none', open && 'rotate-180']" />
  </button>
  <span v-else class="whitespace-nowrap text-text-body">{{ text }}</span>
</template>
