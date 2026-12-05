<script setup lang="ts">
import { ArrowLeft, ArrowRight, CircleCheck } from '@lucide/vue'
import { computed, ref, shallowRef, watch } from 'vue'

import { BaseButton, BaseDialog } from '@/shared/components'

import type { CloseFeedback } from '../composables/useCloseOrder'
import { orderLabelUses } from '../composables/useOrderLabelUses'
import { useProductionApi } from '../composables/useProductionApi'
import type { CompletionPayload, LabelUse, OperatorIdentity, Order } from '../types'
import CompleteOrderForm from './CompleteOrderForm.vue'
import DeviceActionDialog from './DeviceActionDialog.vue'
import OrderLabelCheck from './OrderLabelCheck.vue'
import StepBars from './StepBars.vue'

const {
  order,
  busy = false,
  feedback = null,
  now = new Date(),
  canRead = false,
  returnBusy = false,
  returnError = null,
} = defineProps<{
  order: Order
  busy?: boolean
  /** The refusal of the last attempt. */
  feedback?: CloseFeedback | null
  /** Clock of the foreseen expiry (tests pass a fixed one). */
  now?: Date
  /** "Ler etiqueta" of a semi-prepared item without reading (the app or the device with its host, Operational 10). */
  canRead?: boolean
  returnBusy?: boolean
  /** The refusal of the last "Devolver". */
  returnError?: string | null
}>()

const open = defineModel<boolean>('open', { required: true })
// The dialog only asks: the page calls the API (frontend rule §2). On the device, with who confirms
const emit = defineEmits<{
  confirm: [payload: CompletionPayload, operator?: OperatorIdentity]
  return: [use: LabelUse]
  read: []
}>()

const { device } = useProductionApi()

const form = ref<InstanceType<typeof CompleteOrderForm>>()
const deviceDialog = ref<{ back: () => void }>()
// A new form at each opening: it starts empty every time
const formKey = ref(0)
// "Dados", then "Etiquetas lidas" (C04 to C06); the device adds "Responsável e PIN"
const stage = ref<1 | 2>(1)
const payload = shallowRef<CompletionPayload | null>(null)
watch(open, (isOpen) => {
  if (!isOpen) return
  formKey.value += 1
  stage.value = 1
  payload.value = null
})

const readings = computed(() => orderLabelUses(order))

// On the device a refusal of the data goes back to the form; a refusal of the PIN stays (§6)
watch(
  () => feedback,
  (refused) => {
    if (!refused || refused.pin) return
    stage.value = 1
    deviceDialog.value?.back()
  },
)

function toLabels(data: CompletionPayload): void {
  payload.value = data
  stage.value = 2
}

const STEPS = ['Dados', 'Etiquetas lidas']
// F6 (2026-12-04): the device has no "Devolver" per row; a reading goes back by reading its label again
const DEVICE_CHECK_TEXT = 'São as que entraram nesta produção? Para devolver uma, leia a etiqueta dela de novo em "Ler etiqueta".'
</script>

<template>
  <!-- The device (Production 19): data, the labels read, then who confirms with the PIN -->
  <DeviceActionDialog
    v-if="device"
    ref="deviceDialog"
    v-model:open="open"
    :title="stage === 1 ? 'Concluir produção' : 'Confira as etiquetas lidas'"
    :description="stage === 1 ? `${order.recipe.name} · ${order.code}` : DEVICE_CHECK_TEXT"
    :icon="CircleCheck"
    icon-tone="success"
    size="lg"
    first-step="Dados"
    :extra-steps="['Etiquetas lidas']"
    :step-index="stage"
    identify-title="Quem está concluindo?"
    :identify-description="`Digite o PIN para gravar a conclusão da ${order.code}.`"
    empty-description="Ninguém pode confirmar a conclusão neste aparelho agora."
    pin-hint="Ao completar o PIN, a conclusão é gravada."
    :preferred-name="order.responsible_name"
    :busy="busy"
    :pin-error="feedback?.pin ?? null"
    @confirm="(data, operator) => emit('confirm', data as CompletionPayload, operator)"
  >
    <template #default>
      <div v-show="stage === 1">
        <CompleteOrderForm :key="formKey" ref="form" :order="order" :busy="busy" :feedback="feedback" :now="now" @confirm="toLabels" />
      </div>
      <OrderLabelCheck
        v-if="stage === 2"
        :uses="readings.active"
        :unread="readings.unread"
        :can-read="canRead"
        read-to-return
        :busy="busy || returnBusy"
        :error="returnError"
        @return="emit('return', $event)"
        @read="emit('read')"
      />
    </template>
    <template #back>
      <BaseButton v-if="stage === 2" variant="secondary" :leading-icon="ArrowLeft" :disabled="busy" @click="stage = 1">Voltar</BaseButton>
      <BaseButton v-else variant="secondary" :disabled="busy" @click="open = false">Voltar</BaseButton>
    </template>
    <template #continue="{ next }">
      <BaseButton v-if="stage === 2" :trailing-icon="ArrowRight" :disabled="busy || returnBusy" @click="next(payload)">
        Conferi, continuar
      </BaseButton>
      <BaseButton v-else :trailing-icon="ArrowRight" :disabled="busy" @click="form?.submit()">
        {{ form?.deviates ? 'Continuar mesmo assim' : 'Continuar' }}
      </BaseButton>
    </template>
  </DeviceActionDialog>

  <!-- The app (C04 to C06): data, then the labels read -->
  <BaseDialog
    v-else
    v-model:open="open"
    :title="stage === 1 ? 'Concluir produção' : 'Confira as etiquetas lidas'"
    :description="stage === 1 ? `${order.recipe.name} · ${order.code}` : 'São as que entraram nesta produção? Devolva as que não foram usadas.'"
    :icon="CircleCheck"
    icon-tone="success"
    size="lg"
    :dismissible="!busy"
  >
    <div class="flex flex-col gap-5">
      <StepBars :steps="STEPS" :current="stage" />
      <div v-show="stage === 1">
        <CompleteOrderForm :key="formKey" ref="form" :order="order" :busy="busy" :feedback="feedback" :now="now" @confirm="toLabels" />
      </div>
      <template v-if="stage === 2">
        <OrderLabelCheck
          :uses="readings.active"
          :unread="readings.unread"
          can-return
          :can-read="canRead"
          :busy="busy || returnBusy"
          :error="returnError"
          @return="emit('return', $event)"
          @read="emit('read')"
        />
      </template>
    </div>

    <template #footer>
      <template v-if="stage === 1">
        <BaseButton variant="secondary" :disabled="busy" @click="open = false">Voltar</BaseButton>
        <BaseButton :trailing-icon="ArrowRight" :disabled="busy" @click="form?.submit()">
          {{ form?.deviates ? 'Continuar mesmo assim' : 'Continuar' }}
        </BaseButton>
      </template>
      <template v-else>
        <BaseButton variant="secondary" :leading-icon="ArrowLeft" :disabled="busy" @click="stage = 1">Voltar</BaseButton>
        <BaseButton :leading-icon="CircleCheck" :loading="busy" :disabled="busy || returnBusy || !payload" @click="payload && emit('confirm', payload)">
          Conferi, concluir
        </BaseButton>
      </template>
    </template>
  </BaseDialog>
</template>
