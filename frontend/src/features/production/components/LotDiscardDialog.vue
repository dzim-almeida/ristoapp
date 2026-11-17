<script setup lang="ts">
import { ArrowRight, Trash2 } from '@lucide/vue'
import { ref, watch } from 'vue'

import type { ApiError } from '@/shared/api/errors'
import { BaseButton, BaseConfirmDialog } from '@/shared/components'

import { useProductionApi } from '../composables/useProductionApi'
import type { LotListItem, OperatorIdentity } from '../types'
import DeviceActionDialog from './DeviceActionDialog.vue'
import LotDiscardReview from './LotDiscardReview.vue'

const { lot, busy = false, error = null, pinError = null } = defineProps<{
  /** A row of the list is enough (Production 14): the code, the balance and the unit. */
  lot: Pick<LotListItem, 'code' | 'balance' | 'item'>
  busy?: boolean
  /** LOT_NOT_EXPIRED, LOT_DEPLETED: the message of the server (§10). */
  error?: string | null
  /** A refusal of the PIN on the device (Production 19). */
  pinError?: ApiError | null
}>()

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ confirm: [operator?: OperatorIdentity] }>()

const { device } = useProductionApi()
const deviceDialog = ref<{ back: () => void }>()

// The refusal of the lot shows in the review
watch(
  () => error,
  (message) => {
    if (message) deviceDialog.value?.back()
  },
)
</script>

<template>
  <!-- The device (Production 19): the review, then who discards with the PIN (previews 08 and 09) -->
  <DeviceActionDialog
    v-if="device"
    ref="deviceDialog"
    v-model:open="open"
    title="Descartar lote"
    description="O saldo deste lote sai do estoque como perda."
    :icon="Trash2"
    first-step="Revisão"
    identify-title="Quem está descartando?"
    :identify-description="`Digite o PIN para descartar o lote ${lot.code}.`"
    empty-description="Ninguém pode confirmar o descarte neste aparelho agora."
    pin-hint="Ao completar o PIN, o descarte é gravado."
    :busy="busy"
    :pin-error="pinError"
    @confirm="(_, operator) => emit('confirm', operator)"
  >
    <LotDiscardReview :lot="lot" :error="error" />
    <template #continue="{ next }">
      <BaseButton :trailing-icon="ArrowRight" :disabled="busy" @click="next(true)">Continuar</BaseButton>
    </template>
  </DeviceActionDialog>

  <BaseConfirmDialog
    v-else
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
