<script setup lang="ts">
// "Declarar perda" of the shared device (B03 to B06, B08; Operational 10 §11.6): the data, then
// who declares with the PIN. Correcting and cancelling also ask for the PIN: it tells the author.
import { ArrowLeft, ArrowRight, Pencil, Trash2, TriangleAlert } from '@lucide/vue'
import { useQueryClient } from '@tanstack/vue-query'
import { computed, ref, shallowRef, watch } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'
import type { OperatorIdentity } from '@/shared/api/operators'
import { BaseAlert, BaseButton, BaseDialog, OperatorStep, type ComboboxOption } from '@/shared/components'
import type { DeclaredLossRequest } from '@/shared/composables/useDeclaredLoss'
import { useOperators } from '@/shared/composables/useOperators'
import { isPinError } from '@/shared/composables/usePinErrors'

import DeclaredLossFields from '../components/DeclaredLossFields.vue'
import { toLossFeedback, type LossFeedback } from '../composables/useDeclaredLosses'
import { useLossItemSearch } from '../composables/useLossItemSearch'
import { DEVICE_LOSS_COUNTED, DEVICE_LOSS_NOT_YOURS, LOSS_CAUSE_LABELS } from '../constants'
import {
  lossFormDefaults,
  toDeclareLossPayload,
  toUpdateLossPayload,
  validateLossForm,
  type LossFormErrors,
  type LossFormValues,
} from '../schemas/loss-form.schema'
import { localDateTime } from '../schemas/movement-form.schema'
import type { LossCause, SavedLoss, Unit } from '../types'
import { lossQuantityText, shortDateTime } from '../utils'
import { deviceMovementsService } from './service'

const { request, startWithCancel = false } = defineProps<{
  request: DeclaredLossRequest | null
  /** "Cancelar a declaração" of the Movimentações menu: straight to the PIN of the cancel. */
  startWithCancel?: boolean
}>()

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ saved: [loss: SavedLoss, mode: 'declare' | 'edit']; cancelled: [] }>()

const queryClient = useQueryClient()
const { operators, error: operatorsError, reload: reloadOperators } = useOperators(open)

const values = ref<LossFormValues>(lossFormDefaults())
const itemName = ref('')
const errors = ref<LossFormErrors>({})
const serverFields = ref<LossFeedback['fields']>({})
const submitted = ref(false)
/** data: step 1; identify: the PIN of the save or of the cancel. */
const stage = ref<'data' | 'identify'>('data')
const action = ref<'save' | 'cancel'>('save')
const operatorId = ref<string | null>(null)
const pinError = shallowRef<ApiError | null>(null)
const alert = ref<string | null>(null)
const busy = ref(false)
/** A refusal that is not of the PIN clears the digits: a new step, the cook stays chosen. */
const stepKey = ref(0)

const editing = computed(() => (request?.mode === 'edit' ? request.loss : null))

// --- item ---------------------------------------------------------------------------------------
const search = ref('')
const selected = ref<ComboboxOption | null>(null)
const suggestions = useLossItemSearch(search, { search: (term) => deviceMovementsService.searchItems(term), device: true })

function chooseItem(option: ComboboxOption | null): void {
  selected.value = option
  const item = option ? suggestions.items.value.find((candidate) => candidate.id === option.value) : null
  values.value = { ...values.value, itemId: option?.value ?? null, unit: item?.unit ?? null, quantity: null }
  itemName.value = item?.name ?? ''
}

function show(field: keyof LossFormErrors): string | undefined {
  const server = field === 'cause' ? undefined : serverFields.value[field]
  return server ?? (submitted.value ? errors.value[field] : undefined)
}
const fieldErrors = computed(() => ({
  itemId: show('itemId'),
  quantity: show('quantity'),
  unit: show('unit'),
  when: show('when'),
  cause: show('cause'),
}))

watch(
  values,
  (current) => {
    errors.value = validateLossForm(current)
    serverFields.value = {}
  },
  { deep: true },
)

// --- open ---------------------------------------------------------------------------------------
watch(
  () => (open.value ? request : null),
  (current) => {
    if (!current) return
    submitted.value = false
    alert.value = null
    pinError.value = null
    operatorId.value = null
    search.value = ''
    serverFields.value = {}
    if (current.mode === 'edit') {
      const loss = current.loss
      const at = localDateTime(new Date(loss.occurredAt))
      itemName.value = loss.item.name
      selected.value = { value: loss.item.id, label: loss.item.name }
      values.value = { itemId: loss.item.id, quantity: loss.quantity, unit: loss.unit as Unit, cause: loss.cause as LossCause, date: at.date, time: at.time }
    } else {
      const item = current.item
      itemName.value = item?.name ?? ''
      selected.value = item ? { value: item.id, label: item.name } : null
      values.value = { ...lossFormDefaults(), itemId: item?.id ?? null, unit: (item?.unit as Unit | undefined) ?? null }
    }
    errors.value = validateLossForm(values.value)
    action.value = startWithCancel && current.mode === 'edit' ? 'cancel' : 'save'
    stage.value = action.value === 'cancel' ? 'identify' : 'data'
  },
  { immediate: true },
)

/** "{q} de {insumo} · {causa} · {quando}" (B05). */
const lossLine = computed(() => {
  const current = values.value
  const quantity = current.quantity && current.unit ? lossQuantityText({ quantity: current.quantity, unit: current.unit }) : ''
  const cause = current.cause ? LOSS_CAUSE_LABELS[current.cause] : ''
  return [`${quantity} de ${itemName.value}`, cause, `${current.date} ${current.time}`].filter(Boolean).join(' · ')
})

const header = computed(() => {
  if (stage.value === 'identify' && action.value === 'cancel') return { title: 'Quem está cancelando?', description: lossLine.value, icon: Trash2 }
  if (stage.value === 'identify') return { title: 'Quem está declarando?', description: lossLine.value, icon: TriangleAlert }
  if (editing.value) {
    return {
      title: 'Corrigir perda declarada',
      description: `Declarada por ${editing.value.actorName} em ${shortDateTime(editing.value.createdAt)}. Pode ser corrigida até a próxima contagem ser validada.`,
      icon: Pencil,
    }
  }
  return { title: 'Declarar perda', description: 'A perda só explica a diferença. Ela não tira nada do estoque: quem baixa é a contagem.', icon: TriangleAlert }
})

const hint = computed(() => {
  if (action.value === 'cancel') return 'Ao completar o PIN, a declaração é cancelada.'
  return editing.value ? 'Ao completar o PIN, a correção é gravada.' : 'Ao completar o PIN, a perda é declarada.'
})

function next(): void {
  submitted.value = true
  errors.value = validateLossForm(values.value)
  if (Object.keys(errors.value).length > 0) return
  action.value = 'save'
  alert.value = null
  pinError.value = null
  stage.value = 'identify'
}

function askCancel(): void {
  action.value = 'cancel'
  alert.value = null
  pinError.value = null
  stage.value = 'identify'
}

function back(): void {
  if (busy.value) return
  stage.value = 'data'
  action.value = 'save'
  alert.value = null
}

/** The refusals of B08: the PIN stays on the step; a field goes back to the data. */
function refuse(error: ApiError): void {
  if (isPinError(error)) {
    pinError.value = error
    return
  }
  stepKey.value += 1
  if (error.code === 'DECLARED_LOSS_NOT_YOURS') alert.value = DEVICE_LOSS_NOT_YOURS
  else if (error.code === 'DECLARED_LOSS_CLOSED') alert.value = DEVICE_LOSS_COUNTED
  else if (error.code === 'NETWORK_ERROR') alert.value = 'Sem conexão. Nada foi gravado. Tente de novo.'
  else {
    const feedback = toLossFeedback(error)
    if (Object.keys(feedback.fields).length > 0 && action.value === 'save') {
      serverFields.value = feedback.fields
      stage.value = 'data'
      return
    }
    alert.value = feedback.alert
  }
}

/** The PIN lives only in this call (Operational 10 §12.3 step 4). */
async function confirm(identity: OperatorIdentity): Promise<void> {
  if (busy.value || !identity.pin || !request) return
  const who = { operator_id: identity.operator_id, pin: identity.pin }
  const loss = editing.value
  busy.value = true
  alert.value = null
  pinError.value = null
  try {
    if (action.value === 'cancel' && loss) {
      await deviceMovementsService.cancelLoss(loss.id, who)
      emit('cancelled')
    } else if (loss) {
      emit('saved', await deviceMovementsService.updateLoss(loss.id, toUpdateLossPayload(values.value), who), 'edit')
    } else {
      emit('saved', await deviceMovementsService.declareLoss(toDeclareLossPayload(values.value), who), 'declare')
    }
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
  <BaseDialog v-model:open="open" :title="header.title" :description="header.description" :icon="header.icon" size="md" :dismissible="!busy">
    <div data-part="device-loss" class="flex flex-col gap-4">
      <p data-part="loss-steps" class="text-xs text-text-muted">
        {{ stage === 'data' ? 'Dados' : 'Responsável e PIN' }} · Etapa {{ stage === 'data' ? 1 : 2 }} de 2
      </p>
      <BaseAlert v-if="alert" data-part="loss-alert" tone="danger" live>{{ alert }}</BaseAlert>

      <form v-show="stage === 'data'" class="flex flex-col gap-4" novalidate @submit.prevent="next">
        <DeclaredLossFields
          v-model:search="search"
          :values="values"
          :locked="Boolean(editing)"
          :item-name="itemName"
          :selected="selected"
          :options="suggestions.options.value"
          :loading="suggestions.loading.value"
          :errors="fieldErrors"
          @choose="chooseItem"
          @patch="(patch) => (values = { ...values, ...patch })"
        />
      </form>

      <OperatorStep
        v-if="stage === 'identify'"
        :key="stepKey"
        v-model="operatorId"
        :operators="operators"
        :load-error="operatorsError"
        mode="protected"
        :hint="hint"
        :busy="busy"
        :pin-error="pinError"
        close-label="Fechar"
        blocked-note="A consulta continua disponível."
        @submit="confirm"
        @close="open = false"
        @retry="reloadOperators"
      />
    </div>

    <template #footer>
      <template v-if="stage === 'data'">
        <BaseButton
          v-if="editing"
          data-part="cancel-loss"
          variant="ghost"
          :leading-icon="Trash2"
          class="text-danger sm:mr-auto"
          @click="askCancel"
        >
          Cancelar a declaração
        </BaseButton>
        <BaseButton variant="secondary" @click="open = false">Cancelar</BaseButton>
        <BaseButton data-part="loss-continue" :trailing-icon="ArrowRight" @click="next">Continuar</BaseButton>
      </template>
      <template v-else>
        <p class="mr-auto text-xs text-text-muted">Os dados da etapa 1 são preservados.</p>
        <BaseButton variant="secondary" :leading-icon="ArrowLeft" :disabled="busy" @click="back">Voltar</BaseButton>
      </template>
    </template>
  </BaseDialog>
</template>
