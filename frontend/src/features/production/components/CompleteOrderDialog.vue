<script setup lang="ts">
import { ArrowRight, CircleCheck } from '@lucide/vue'
import { ref, watch } from 'vue'

import { BaseButton, BaseDialog } from '@/shared/components'

import type { CloseFeedback } from '../composables/useCloseOrder'
import { useProductionApi } from '../composables/useProductionApi'
import type { CompletionPayload, OperatorIdentity, Order, SeparatePreset } from '../types'
import CompleteOrderForm from './CompleteOrderForm.vue'
import DeviceActionDialog from './DeviceActionDialog.vue'

const {
  order,
  busy = false,
  feedback = null,
  now = new Date(),
} = defineProps<{
  order: Order
  busy?: boolean
  /** The refusal of the last attempt. */
  feedback?: CloseFeedback | null
  /** Clock of the foreseen expiry (tests pass a fixed one). */
  now?: Date
}>()

const open = defineModel<boolean>('open', { required: true })
// The dialog only asks: the page calls the API (frontend rule §2). On the device, with who confirms
const emit = defineEmits<{ confirm: [payload: CompletionPayload, operator?: OperatorIdentity]; separate: [preset: SeparatePreset] }>()

const { device } = useProductionApi()

const form = ref<InstanceType<typeof CompleteOrderForm>>()
const deviceDialog = ref<{ back: () => void }>()
// A new form at each opening: it starts empty every time
const formKey = ref(0)
watch(open, (isOpen) => {
  if (isOpen) formKey.value += 1
})

// On the device a refusal of the data goes back to the form; a refusal of the PIN stays (§6)
watch(
  () => feedback,
  (refused) => {
    if (refused && !refused.pin) deviceDialog.value?.back()
  },
)
</script>

<template>
  <!-- The device (Production 19): the same form, then who confirms with the PIN (previews 02 to 04) -->
  <DeviceActionDialog
    v-if="device"
    ref="deviceDialog"
    v-model:open="open"
    title="Concluir produção"
    :description="`${order.recipe.name} · ${order.code}`"
    :icon="CircleCheck"
    icon-tone="success"
    size="lg"
    first-step="Dados"
    identify-title="Quem está concluindo?"
    :identify-description="`Digite o PIN para gravar a conclusão da ${order.code}.`"
    empty-description="Ninguém pode confirmar a conclusão neste aparelho agora."
    pin-hint="Ao completar o PIN, a conclusão é gravada."
    :preferred-name="order.responsible_name"
    :busy="busy"
    :pin-error="feedback?.pin ?? null"
    @confirm="(payload, operator) => emit('confirm', payload as CompletionPayload, operator)"
  >
    <template #default="{ next }">
      <CompleteOrderForm
        :key="formKey"
        ref="form"
        :order="order"
        :busy="busy"
        :feedback="feedback"
        :now="now"
        @confirm="next"
        @separate="emit('separate', $event)"
      />
    </template>
    <template #note>
      <p v-if="form?.blockReason" data-part="block-reason" class="mr-auto text-xs text-amber">{{ form.blockReason }}</p>
    </template>
    <template #continue>
      <BaseButton :trailing-icon="ArrowRight" :disabled="busy || Boolean(form?.blockReason)" @click="form?.submit()">
        {{ form?.deviates ? 'Continuar mesmo assim' : 'Continuar' }}
      </BaseButton>
    </template>
  </DeviceActionDialog>

  <!-- Frame 536-2 with the coverage of the separated (preview, V3) -->
  <BaseDialog
    v-else
    v-model:open="open"
    title="Concluir produção"
    :description="`${order.recipe.name} · ${order.code}`"
    :icon="CircleCheck"
    icon-tone="success"
    size="lg"
    :dismissible="!busy"
  >
    <CompleteOrderForm
      :key="formKey"
      ref="form"
      :order="order"
      :busy="busy"
      :feedback="feedback"
      :now="now"
      @confirm="emit('confirm', $event)"
      @separate="emit('separate', $event)"
    />

    <template #footer>
      <p v-if="form?.blockReason" data-part="block-reason" class="mr-auto text-xs text-amber">{{ form.blockReason }}</p>
      <BaseButton variant="secondary" :disabled="busy" @click="open = false">Voltar</BaseButton>
      <BaseButton :leading-icon="CircleCheck" :loading="busy" :disabled="busy || Boolean(form?.blockReason)" @click="form?.submit()">
        {{ form?.deviates ? 'Concluir mesmo assim' : 'Concluir produção' }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>
