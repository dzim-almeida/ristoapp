<script setup lang="ts">
import { ArrowRight, Trash2 } from '@lucide/vue'
import { ref, watch } from 'vue'

import type { ApiError } from '@/shared/api/errors'
import { BaseButton, BaseConfirmDialog } from '@/shared/components'

import { useProductionApi } from '../composables/useProductionApi'
import type { OperatorIdentity, SeparationEntry, SeparationGroup } from '../types'
import DeviceActionDialog from './DeviceActionDialog.vue'
import ExpiredLossReview from './ExpiredLossReview.vue'

const { group, entry, busy = false, error = null, pinError = null } = defineProps<{
  group: SeparationGroup
  entry: SeparationEntry
  busy?: boolean
  error?: string | null
  /** A refusal of the PIN on the device (Production 19). */
  pinError?: ApiError | null
}>()

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ confirm: [operator?: OperatorIdentity] }>()

const { device } = useProductionApi()
const deviceDialog = ref<{ back: () => void }>()

watch(
  () => error,
  (message) => {
    if (message) deviceDialog.value?.back()
  },
)
</script>

<template>
  <!-- The device (Production 19): one lot and one PIN at a time (decision 53; previews 10 and 11) -->
  <DeviceActionDialog
    v-if="device"
    ref="deviceDialog"
    v-model:open="open"
    title="Registrar perda do separado vencido"
    description="O saldo separado deste lote sai do estoque como perda."
    :icon="Trash2"
    first-step="Revisão"
    identify-title="Quem está registrando?"
    :identify-description="`Digite o PIN para registrar a perda do lote ${entry.lot?.code ?? ''}.`"
    empty-description="Ninguém pode confirmar a perda neste aparelho agora."
    pin-hint="Ao completar o PIN, a perda é gravada."
    :busy="busy"
    :pin-error="pinError"
    @confirm="(_, operator) => emit('confirm', operator)"
  >
    <ExpiredLossReview :group="group" :entry="entry" :error="error" />
    <template #continue="{ next }">
      <BaseButton :trailing-icon="ArrowRight" :disabled="busy" @click="next(true)">Continuar</BaseButton>
    </template>
  </DeviceActionDialog>

  <BaseConfirmDialog
    v-else
    v-model:open="open"
    title="Registrar perda do separado vencido?"
    confirm-label="Registrar perda"
    tone="danger"
    :loading="busy"
    @confirm="emit('confirm')"
  >
    <ExpiredLossReview :group="group" :entry="entry" :error="error" />
  </BaseConfirmDialog>
</template>
