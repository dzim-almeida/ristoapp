<script setup lang="ts">
import { ArrowRight, Trash2 } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import type { ApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseDialog, BaseField, BaseTextarea } from '@/shared/components'

import { useProductionApi } from '../composables/useProductionApi'
import { discardFormSchema, LOT_JUSTIFICATION_MAX } from '../schemas/lot-action-form.schema'
import type { AnyLot, AnyLotListItem, OperatorIdentity } from '../types'
import DeviceActionDialog from './DeviceActionDialog.vue'
import LotDiscardReview from './LotDiscardReview.vue'

const { lot, busy = false, error = null, pinError = null } = defineProps<{
  /** A row of the list is enough (Production 14). */
  lot: AnyLot | AnyLotListItem
  busy?: boolean
  /** LOT_NOT_EXPIRED, LOT_DEPLETED: the message of the server (§10). */
  error?: string | null
  /** A refusal of the PIN on the device (Production 19). */
  pinError?: ApiError | null
}>()

const open = defineModel<boolean>('open', { required: true })
// The justification goes with the discard (decision 163); the device adds who confirms with the PIN
const emit = defineEmits<{ confirm: [justification: string, operator?: OperatorIdentity] }>()

const { device } = useProductionApi()
const deviceDialog = ref<{ back: () => void }>()
const justification = ref('')
const submitted = ref(false)
const parsed = computed(() => discardFormSchema.safeParse({ justification: justification.value }))
const fieldError = computed(() => (submitted.value && !parsed.value.success ? parsed.value.error.issues[0]?.message : undefined))

// A new dialog starts empty
watch(open, (isOpen) => {
  if (!isOpen) return
  justification.value = ''
  submitted.value = false
})

// The refusal of the lot or of the PIN shows in the review; a refusal of the lot goes back to it
watch(
  () => error,
  (message) => {
    if (message) deviceDialog.value?.back()
  },
)

/** Validates; the footer of whoever mounts the dialog calls it. */
function submit(): string | null {
  submitted.value = true
  return parsed.value.success ? parsed.value.data.justification : null
}
</script>

<template>
  <!-- The device (Production 19): the review and the justification, then who discards with the PIN -->
  <DeviceActionDialog
    v-if="device"
    ref="deviceDialog"
    v-model:open="open"
    title="Descartar vencido"
    description="O lote inteiro sai do estoque como perda por validade."
    :icon="Trash2"
    first-step="Revisão"
    identify-title="Quem está descartando?"
    :identify-description="`Digite o PIN para descartar o lote ${lot.code}.`"
    empty-description="Ninguém pode confirmar o descarte neste aparelho agora."
    pin-hint="Ao completar o PIN, o descarte é gravado."
    :busy="busy"
    :pin-error="pinError"
    @confirm="(text, operator) => emit('confirm', text as string, operator)"
  >
    <template #default>
      <LotDiscardReview :lot="lot" :error="error" />
      <BaseField label="Justificativa" hint="Mínimo de 10 caracteres." :error="fieldError" required class="mt-5">
        <BaseTextarea v-model="justification" name="justification" :rows="3" counter :maxlength="LOT_JUSTIFICATION_MAX" />
      </BaseField>
    </template>
    <template #continue="{ next }">
      <BaseButton :trailing-icon="ArrowRight" :disabled="busy" @click="() => { const text = submit(); if (text) next(text) }">
        Continuar
      </BaseButton>
    </template>
  </DeviceActionDialog>

  <BaseDialog
    v-else
    v-model:open="open"
    title="Descartar vencido"
    :description="`Lote ${lot.code}`"
    :icon="Trash2"
    icon-tone="brand"
    size="md"
    :dismissible="!busy"
  >
    <LotDiscardReview :lot="lot" :error="error" />
    <BaseField label="Justificativa" hint="Mínimo de 10 caracteres." :error="fieldError" required class="mt-5">
      <BaseTextarea v-model="justification" name="justification" :rows="3" counter :maxlength="LOT_JUSTIFICATION_MAX" />
    </BaseField>
    <BaseAlert v-if="pinError" tone="danger" live class="mt-4">{{ pinError.message }}</BaseAlert>

    <template #footer>
      <BaseButton variant="secondary" :disabled="busy" @click="open = false">Voltar</BaseButton>
      <BaseButton :loading="busy" :disabled="busy" @click="() => { const text = submit(); if (text) emit('confirm', text) }">
        Descartar vencido
      </BaseButton>
    </template>
  </BaseDialog>
</template>
