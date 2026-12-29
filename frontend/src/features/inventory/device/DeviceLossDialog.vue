<script setup lang="ts">
// "Declarar perda" of a raw item on the shared device (Operational 13 §10.2): the data, then the
// confirmation, then who declares with the PIN. Nothing is written before the PIN. Correcting and
// cancelling are not here: only the admin reverses a loss, by estorno (decision 160). Closing or 60 s
// without use drop what was typed, as the label reading does (Revisão 6 of the agreement).
import { ArrowLeft, ArrowRight, TriangleAlert } from '@lucide/vue'
import { useQueryClient } from '@tanstack/vue-query'
import { computed, ref, shallowRef, watch } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'
import type { OperatorIdentity } from '@/shared/api/operators'
import { BaseAlert, BaseButton, BaseChipGroup, BaseDecimalInput, BaseDialog, BaseField, BaseTextarea, OperatorStep } from '@/shared/components'
import { useIdleCountdown } from '@/shared/composables/useIdleCountdown'
import { useOperators } from '@/shared/composables/useOperators'
import { isPinError } from '@/shared/composables/usePinErrors'

import { quantityPlaces } from '../label-reading'
import {
  toDeviceLossBody,
  validateDeviceLoss,
  type DeviceLossErrors,
  type DeviceLossField,
  type DeviceLossItem,
} from '../schemas/device-loss.schema'
import type { Unit } from '../types'
import { formatQuantity } from '../utils'
import { LOSS_CAUSE_LABELS, PIN_NOT_SET_MESSAGE, type LossCause } from './constants'
import { deviceInventoryService } from './service'

const { item } = defineProps<{ item: DeviceLossItem | null }>()
const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ saved: [] }>()

const queryClient = useQueryClient()
const { operators, error: operatorsError, reload: reloadOperators } = useOperators(open)

/** data: step 1; confirm: step 2; identify: step 3, the PIN of the loss. */
const stage = ref<'data' | 'confirm' | 'identify'>('data')
const quantity = ref<string | null>(null)
const cause = ref<LossCause | null>(null)
const justification = ref('')
const submitted = ref(false)
const operatorId = ref<string | null>(null)
const pinError = shallowRef<ApiError | null>(null)
const alert = ref<string | null>(null)
const busy = ref(false)
/** A refusal that is not of the PIN clears the digits: the dialog remounts the step. */
const stepKey = ref(0)

const idle = useIdleCountdown(60, () => (open.value = false), { active: open, paused: busy })

const unit = computed<Unit>(() => item?.unit ?? 'un')
const values = computed(() => ({ quantity: quantity.value, unit: unit.value, cause: cause.value, justification: justification.value }))
const errors = computed<DeviceLossErrors>(() => validateDeviceLoss(values.value))
/** The errors show after the first try of step 1, and they follow the typing after that. */
const fieldError = (field: DeviceLossField) => (submitted.value ? errors.value[field] : undefined)

const causeOptions = (Object.entries(LOSS_CAUSE_LABELS) as [LossCause, string][]).map(([value, label]) => ({ value, label }))
/** BaseChipGroup works on a list; the loss has one cause. */
const causeChips = computed<string[]>({
  get: () => (cause.value ? [cause.value] : []),
  set: (list) => (cause.value = (list.at(-1) as LossCause | undefined) ?? null),
})

const lossLine = computed(() => `${formatQuantity(quantity.value ?? '0', unit.value)} de ${item?.name ?? ''}`)

const header = computed(() => {
  if (stage.value === 'identify') {
    return { title: 'Quem está declarando?', description: `${lossLine.value} · ${cause.value ? LOSS_CAUSE_LABELS[cause.value] : ''}` }
  }
  if (stage.value === 'confirm') return { title: 'Confirmar a perda', description: 'Nada foi gravado ainda. O PIN vem no fim.' }
  return {
    title: 'Declarar perda',
    description: 'A perda só explica a diferença. Ela não tira nada do estoque: quem baixa é a contagem.',
  }
})

const stepNumber = computed(() => ({ data: 1, confirm: 2, identify: 3 })[stage.value])

// Reset each time the dialog opens for an item: nothing of a previous loss stays in the form
watch(
  () => [open.value, item?.id] as const,
  ([isOpen]) => {
    if (!isOpen) return
    stage.value = 'data'
    quantity.value = null
    cause.value = null
    justification.value = ''
    submitted.value = false
    operatorId.value = null
    pinError.value = null
    alert.value = null
    busy.value = false
    stepKey.value += 1
  },
)

function next(): void {
  submitted.value = true
  if (Object.keys(errors.value).length > 0) return
  alert.value = null
  stage.value = 'confirm'
}

function back(): void {
  if (busy.value) return
  stage.value = stage.value === 'identify' ? 'confirm' : 'data'
  alert.value = null
  pinError.value = null
}

function toIdentify(): void {
  pinError.value = null
  alert.value = null
  stage.value = 'identify'
}

/** The refusals of the write: the PIN stays on the step; the others show their message. */
function refuse(error: ApiError): void {
  if (error.code === 'PIN_NOT_SET') {
    alert.value = PIN_NOT_SET_MESSAGE
    return
  }
  if (isPinError(error)) {
    pinError.value = error
    return
  }
  alert.value = error.code === 'NETWORK_ERROR' ? 'Sem conexão. Nada foi gravado. Tente de novo.' : error.message
  stepKey.value += 1
}

/** The PIN lives only in this call (Operational 10 §12.3 step 4). */
async function confirmLoss(identity: OperatorIdentity): Promise<void> {
  if (busy.value || !identity.pin || !item) return
  const who = { operator_id: identity.operator_id, pin: identity.pin }
  busy.value = true
  alert.value = null
  pinError.value = null
  try {
    await deviceInventoryService.declareLoss(toDeviceLossBody(item, values.value), who)
    emit('saved')
    void queryClient.invalidateQueries({ queryKey: ['device'] })
    open.value = false
  } catch (error) {
    refuse(toApiError(error))
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <BaseDialog v-model:open="open" :title="header.title" :description="header.description" :icon="TriangleAlert" size="md" :dismissible="!busy">
    <div data-part="device-loss" class="flex flex-col gap-4" @pointerdown="idle.restart()" @keydown="idle.restart()">
      <p data-part="loss-steps" class="text-xs text-text-muted">Etapa {{ stepNumber }} de 3</p>
      <BaseAlert v-if="alert" data-part="loss-alert" tone="danger" live>{{ alert }}</BaseAlert>

      <form v-if="stage === 'data'" class="flex flex-col gap-4" novalidate @submit.prevent="next">
        <BaseField label="Quantidade perdida" :error="fieldError('quantity')" required>
          <BaseDecimalInput v-model="quantity" :places="quantityPlaces(unit)" :suffix="unit" :invalid="Boolean(fieldError('quantity'))" :disabled="busy" />
        </BaseField>
        <BaseField label="Causa" :error="fieldError('cause')" required>
          <BaseChipGroup v-model="causeChips" :options="causeOptions" legend="Causa" :invalid="Boolean(fieldError('cause'))" />
        </BaseField>
        <BaseField label="Justificativa" :error="fieldError('justification')" required>
          <BaseTextarea v-model="justification" name="justification" />
        </BaseField>
      </form>

      <p v-else-if="stage === 'confirm'" data-part="loss-confirm-text" class="text-base text-text">
        Confirmar perda de {{ lossLine }}?
      </p>

      <OperatorStep
        v-else-if="stage === 'identify'"
        :key="stepKey"
        v-model="operatorId"
        :operators="operators"
        :load-error="operatorsError"
        mode="protected"
        hint="Ao completar o PIN, a perda é declarada."
        :busy="busy"
        :pin-error="pinError"
        close-label="Fechar"
        blocked-note="A consulta continua disponível."
        @submit="confirmLoss"
        @close="open = false"
        @retry="reloadOperators"
      />
    </div>

    <template #footer>
      <template v-if="stage === 'data'">
        <BaseButton variant="secondary" @click="open = false">Cancelar</BaseButton>
        <BaseButton data-part="loss-continue" :trailing-icon="ArrowRight" @click="next">Continuar</BaseButton>
      </template>
      <template v-else-if="stage === 'confirm'">
        <BaseButton variant="secondary" :leading-icon="ArrowLeft" @click="back">Voltar</BaseButton>
        <BaseButton data-part="loss-confirm" @click="toIdentify">Confirmar</BaseButton>
      </template>
      <template v-else>
        <p class="mr-auto text-xs text-text-muted">Os dados das etapas 1 e 2 são preservados.</p>
        <BaseButton variant="secondary" :leading-icon="ArrowLeft" :disabled="busy" @click="back">Voltar</BaseButton>
      </template>
    </template>
  </BaseDialog>
</template>
