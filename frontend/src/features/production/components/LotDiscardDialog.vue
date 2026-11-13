<script setup lang="ts">
import { BaseConfirmDialog } from '@/shared/components'

import type { LotListItem } from '../types'
import LotDiscardReview from './LotDiscardReview.vue'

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
    <LotDiscardReview :lot="lot" :error="error" />
  </BaseConfirmDialog>
</template>
