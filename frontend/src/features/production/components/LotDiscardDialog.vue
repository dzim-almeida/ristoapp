<script setup lang="ts">
import { BaseAlert, BaseConfirmDialog } from '@/shared/components'

import type { LotListItem } from '../types'
import { formatQuantity } from '../utils'

const { lot, busy = false, error = null } = defineProps<{
  /** A row of the list is enough (Production 14): the code, the balance and the unit. */
  lot: Pick<LotListItem, 'code' | 'balance' | 'item'>
  busy?: boolean
  /** LOT_NOT_EXPIRED, LOT_DEPLETED: the message of the server (§10). */
  error?: string | null
}>()

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ confirm: [] }>()
</script>

<template>
  <BaseConfirmDialog
    v-model:open="open"
    :title="`Descartar o lote ${lot.code}?`"
    confirm-label="Descartar lote"
    tone="danger"
    :loading="busy"
    @confirm="emit('confirm')"
  >
    <p>Lançar perda de {{ formatQuantity(lot.balance, lot.item.unit) }} com o motivo "Validade vencida"?</p>
    <p class="mt-2">O lote fica sem saldo e as etiquetas deixam de valer.</p>
    <BaseAlert v-if="error" tone="danger" live class="mt-4">{{ error }}</BaseAlert>
  </BaseConfirmDialog>
</template>
