<script setup lang="ts">
import { Flame } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import type { ApiError } from '@/shared/api/errors'
import {
  BaseAlert,
  BaseButton,
  BaseCheckbox,
  BaseDialog,
  BaseField,
  BaseSegmentedControl,
  BaseTextarea,
  type SegmentedOption,
} from '@/shared/components'

import { useQuery } from '@tanstack/vue-query'

import { useLotLabelsQuery } from '../composables/useLotLabels'
import { useProductionApi } from '../composables/useProductionApi'
import { LOSS_CATEGORY_LABELS, LOSS_CAUSES, lotKeys } from '../constants'
import { LOT_JUSTIFICATION_MAX, lotLossFormSchema } from '../schemas/lot-action-form.schema'
import type { AnyLot, AnyLotListItem, LossCause, LotLossPayload, OperatorIdentity } from '../types'
import { formatQuantity } from '../utils'
import DeviceActionDialog from './DeviceActionDialog.vue'

const { lot, busy = false, error = null, pinError = null } = defineProps<{
  lot: AnyLot | AnyLotListItem
  busy?: boolean
  /** LOT_LOSS_PORTIONS_INVALID and the other refusals of the server. */
  error?: string | null
  /** A refusal of the PIN on the device (Production 19). */
  pinError?: ApiError | null
}>()

const open = defineModel<boolean>('open', { required: true })
// The dialog only asks: the page calls the API (frontend rule §2); the device adds who confirms with the PIN
const emit = defineEmits<{ confirm: [payload: LotLossPayload, operator?: OperatorIdentity] }>()

const { api, key, device } = useProductionApi()
// The list of a lot does not say how it was portioned: the detail does (read when the dialog opens)
const detail = useQuery({
  queryKey: computed(() => key(lotKeys.lot(lot.id))),
  queryFn: () => api.getLot(lot.id),
  enabled: open,
})
const portioned = computed(() => detail.data.value?.portioning === 'portions')
// The labels in stock of a portioned lot are the list to mark (Production 23 §12)
const labelsQuery = useLotLabelsQuery(computed(() => lot.id), computed(() => open.value && portioned.value))
const inStock = computed(() =>
  (labelsQuery.data.value?.labels ?? []).filter((label) => label.status === 'stored' || label.status === 'label_pending'),
)
// The unit of the labels comes with them; the list is shown only once they are read
const unit = computed(() => labelsQuery.data.value?.unit)

const deviceDialog = ref<{ back: () => void }>()
const cause = ref<LossCause | null>(null)
const justification = ref('')
const chosen = ref<number[]>([])
const submitted = ref(false)

// A new dialog starts empty; a refusal of the lot goes back to the form on the device
watch(open, (isOpen) => {
  if (!isOpen) return
  cause.value = null
  justification.value = ''
  chosen.value = []
  submitted.value = false
})
watch(
  () => error,
  (message) => {
    if (message) deviceDialog.value?.back()
  },
)

const CAUSE_OPTIONS: SegmentedOption[] = LOSS_CAUSES.map((value) => ({ value, label: LOSS_CATEGORY_LABELS[value] }))

function toggle(portionNumber: number, on: boolean): void {
  chosen.value = on ? [...chosen.value, portionNumber] : chosen.value.filter((value) => value !== portionNumber)
}

const parsed = computed(() =>
  lotLossFormSchema(portioned.value).safeParse({ cause: cause.value, justification: justification.value, portionNumbers: chosen.value }),
)
const errorOf = (field: 'cause' | 'justification' | 'portionNumbers') => {
  if (!submitted.value || parsed.value.success) return undefined
  return parsed.value.error.issues.find((issue) => issue.path[0] === field)?.message
}

/** Validates and returns the payload, or null while the form is refused (the footer calls it). */
function submit(): LotLossPayload | null {
  submitted.value = true
  // Without the detail the kind of the lot is not known: nothing goes before it is read
  if (!detail.data.value || !parsed.value.success || busy) return null
  const payload: LotLossPayload = {
    cause: parsed.value.data.cause!,
    justification: parsed.value.data.justification,
  }
  // The whole pot has no labels to mark (decision 162): the body has no portion numbers
  if (portioned.value) payload.portion_numbers = chosen.value
  return payload
}
</script>

<template>
  <!-- The device (Production 19): the data, then who confirms the loss with the PIN (Production 23 §10.3) -->
  <DeviceActionDialog
    v-if="device"
    ref="deviceDialog"
    v-model:open="open"
    title="Registrar perda"
    :description="`Lote ${lot.code}`"
    :icon="Flame"
    first-step="Dados"
    identify-title="Quem está registrando a perda?"
    :identify-description="`Digite o PIN para registrar a perda do lote ${lot.code}.`"
    empty-description="Ninguém pode confirmar a perda neste aparelho agora."
    pin-hint="Ao completar o PIN, a perda é gravada."
    :busy="busy"
    :pin-error="pinError"
    @confirm="(payload, operator) => emit('confirm', payload as LotLossPayload, operator)"
  >
    <template #default>
      <div class="flex flex-col gap-5">
        <p v-if="!portioned" data-part="whole-pot">O pote inteiro sai do estoque.</p>
        <BaseField v-else label="Etiquetas perdidas" :error="errorOf('portionNumbers')" required>
          <div class="flex flex-col gap-2" data-part="portions">
            <BaseCheckbox
              v-for="label in inStock"
              :key="label.portion_id"
              :model-value="chosen.includes(label.portion_number)"
              @update:model-value="toggle(label.portion_number, $event)"
            >
              {{ label.label }} · {{ unit ? formatQuantity(label.quantity, unit) : label.quantity }}
            </BaseCheckbox>
          </div>
        </BaseField>
        <BaseField label="Causa" :error="errorOf('cause')" required>
          <BaseSegmentedControl
            :model-value="cause ?? ''"
            :options="CAUSE_OPTIONS"
            legend="Causa da perda"
            block
            wrap
            @update:model-value="cause = $event as LossCause"
          />
        </BaseField>
        <BaseField label="Justificativa" hint="Mínimo de 10 caracteres." :error="errorOf('justification')" required>
          <BaseTextarea v-model="justification" name="justification" :rows="3" counter :maxlength="LOT_JUSTIFICATION_MAX" />
        </BaseField>
      </div>
    </template>
    <template #continue="{ next }">
      <BaseButton :disabled="busy" @click="() => { const payload = submit(); if (payload) next(payload) }">Continuar</BaseButton>
    </template>
  </DeviceActionDialog>

  <BaseDialog
    v-else
    v-model:open="open"
    title="Registrar perda"
    :description="`Lote ${lot.code}`"
    :icon="Flame"
    icon-tone="brand"
    size="md"
    :dismissible="!busy"
  >
    <div class="flex flex-col gap-5">
      <p v-if="!portioned" data-part="whole-pot">O pote inteiro sai do estoque.</p>
      <BaseField v-else label="Etiquetas perdidas" :error="errorOf('portionNumbers')" required>
        <div class="flex flex-col gap-2" data-part="portions">
          <BaseCheckbox
            v-for="label in inStock"
            :key="label.portion_id"
            :model-value="chosen.includes(label.portion_number)"
            @update:model-value="toggle(label.portion_number, $event)"
          >
            {{ label.label }} · {{ unit ? formatQuantity(label.quantity, unit) : label.quantity }}
          </BaseCheckbox>
        </div>
      </BaseField>
      <BaseField label="Causa" :error="errorOf('cause')" required>
        <BaseSegmentedControl
          :model-value="cause ?? ''"
          :options="CAUSE_OPTIONS"
          legend="Causa da perda"
          block
          wrap
          @update:model-value="cause = $event as LossCause"
        />
      </BaseField>
      <BaseField label="Justificativa" hint="Mínimo de 10 caracteres." :error="errorOf('justification')" required>
        <BaseTextarea v-model="justification" name="justification" :rows="3" counter :maxlength="LOT_JUSTIFICATION_MAX" />
      </BaseField>
      <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
    </div>

    <template #footer>
      <BaseButton variant="secondary" :disabled="busy" @click="open = false">Voltar</BaseButton>
      <BaseButton :loading="busy" :disabled="busy" @click="() => { const payload = submit(); if (payload) emit('confirm', payload) }">
        Confirmar perda
      </BaseButton>
    </template>
  </BaseDialog>
</template>
