<script setup lang="ts">
import { BaseAlert } from '@/shared/components'

import type { AnyLot, AnyLotListItem } from '../types'
import { lotStockText } from '../utils'

// The review of a lot discard, without the dialog (Production 18): the app confirmation and the
// device dialog (Production 19) show it
const { lot, error = null } = defineProps<{
  /** The cook and the device see portions, never the kg (Production 21). */
  lot: AnyLot | AnyLotListItem
  /** LOT_NOT_EXPIRED, LOT_DEPLETED: the message of the server. */
  error?: string | null
}>()
</script>

<template>
  <div>
    <p>Lançar perda de {{ lotStockText(lot) }} com o motivo "Validade vencida"?</p>
    <p class="mt-2">O lote fica sem saldo e as etiquetas deixam de valer.</p>
    <BaseAlert v-if="error" tone="danger" live class="mt-4">{{ error }}</BaseAlert>
  </div>
</template>
