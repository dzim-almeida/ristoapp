<script setup lang="ts">
import { BaseAlert } from '@/shared/components'

import type { AnyLot, AnyLotListItem } from '../types'
import { lotStockText } from '../utils'

// The review of "Descartar vencido", without the dialog (Production 18): the app dialog and the device
// dialog (Production 19) show it (Production 23 §10.4)
const { lot, error = null } = defineProps<{
  /** The cook and the device see portions, never the kg (Production 21). */
  lot: AnyLot | AnyLotListItem
  /** LOT_NOT_EXPIRED, LOT_DEPLETED: the message of the server. */
  error?: string | null
}>()
</script>

<template>
  <div>
    <p>O lote {{ lot.code }} venceu com {{ lotStockText(lot) }} em estoque.</p>
    <p class="mt-2">O lote inteiro sai do estoque como perda por validade.</p>
    <BaseAlert v-if="error" tone="danger" live class="mt-4">{{ error }}</BaseAlert>
  </div>
</template>
