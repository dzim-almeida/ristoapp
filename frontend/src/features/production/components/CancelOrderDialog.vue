<script setup lang="ts">
import { ArrowRight, CircleX } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog } from '@/shared/components'

import type { CloseFeedback } from '../composables/useCloseOrder'
import { orderLabelUses } from '../composables/useOrderLabelUses'
import { useProductionApi } from '../composables/useProductionApi'
import type { CancellationPayload, LabelUse, OperatorIdentity, Order } from '../types'
import CancelOrderForm from './CancelOrderForm.vue'
import DeviceActionDialog from './DeviceActionDialog.vue'
import OrderLabelCheck from './OrderLabelCheck.vue'

const {
  order,
  busy = false,
  feedback = null,
  returnBusy = false,
  returnError = null,
} = defineProps<{
  order: Order
  busy?: boolean
  feedback?: CloseFeedback | null
  returnBusy?: boolean
  /** The refusal of the last "Devolver". */
  returnError?: string | null
}>()

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ confirm: [payload: CancellationPayload, operator?: OperatorIdentity]; return: [use: LabelUse] }>()

const { device } = useProductionApi()

const form = ref<InstanceType<typeof CancelOrderForm>>()
const deviceDialog = ref<{ back: () => void }>()
// A new form at each opening: nothing chosen every time
const formKey = ref(0)
watch(open, (isOpen) => {
  if (isOpen) formKey.value += 1
})

watch(
  () => feedback,
  (refused) => {
    if (refused && !refused.pin) deviceDialog.value?.back()
  },
)

// Both kinds ask for the PIN; the loss is the "Registrar perda" of the production (previews 05 to 07)
const loss = computed(() => form.value?.kind === 'loss')
/** Without use, the readings must come back first (C07, ORDER_HAS_LABEL_USES). */
const active = computed(() => orderLabelUses(order).active)
const blocked = computed(() => form.value?.kind === 'unused' && active.value.length > 0)
const returnTitle = computed(() =>
  active.value.length === 1 ? 'Devolva antes a etiqueta lida nesta OP' : `Devolva antes as ${active.value.length} etiquetas lidas nesta OP`,
)
const identify = computed(() =>
  loss.value
    ? {
        title: 'Registrar perda',
        description: `Quem está declarando a perda da ${order.code}? O bruto da ficha vira perda declarada. O registro identifica quem declarou, não quem causou.`,
        hint: 'Ao completar o PIN, a perda é gravada.',
      }
    : { title: 'Quem está cancelando?', description: `Digite o PIN para cancelar a ${order.code}.`, hint: 'Ao completar o PIN, a ordem é cancelada.' },
)
</script>

<template>
  <DeviceActionDialog
    v-if="device"
    ref="deviceDialog"
    v-model:open="open"
    title="Cancelar produção"
    :description="`${order.recipe.name} · ${order.code}`"
    :icon="CircleX"
    icon-tone="brand"
    size="md"
    first-step="Tipo"
    :identify-title="identify.title"
    :identify-description="identify.description"
    empty-description="Ninguém pode confirmar o cancelamento neste aparelho agora."
    :pin-hint="identify.hint"
    :preferred-name="order.responsible_name"
    :busy="busy"
    :pin-error="feedback?.pin ?? null"
    @confirm="(payload, operator) => emit('confirm', payload as CancellationPayload, operator)"
  >
    <template #default="{ next }">
      <CancelOrderForm :key="formKey" ref="form" :order="order" :busy="busy" :feedback="feedback" @confirm="next" />
      <div v-if="blocked" data-part="return-first" class="mt-5 flex flex-col gap-3">
        <BaseAlert tone="warning" :title="returnTitle">Se nada foi usado, elas precisam voltar ao estoque para cancelar.</BaseAlert>
        <OrderLabelCheck :uses="active" :busy="busy || returnBusy" :error="returnError" @return="emit('return', $event)" />
      </div>
    </template>
    <template #continue>
      <BaseButton :trailing-icon="ArrowRight" :disabled="busy || !form?.kind || blocked" @click="form?.submit()">Continuar</BaseButton>
    </template>
  </DeviceActionDialog>

  <!-- No frame (decision 7): two cards, "Insumos não usados" or "Houve perda" (decision 34) -->
  <BaseDialog
    v-else
    v-model:open="open"
    title="Cancelar produção"
    :description="`${order.recipe.name} · ${order.code}`"
    :icon="CircleX"
    icon-tone="brand"
    size="md"
    :dismissible="!busy"
  >
    <CancelOrderForm :key="formKey" ref="form" :order="order" :busy="busy" :feedback="feedback" @confirm="emit('confirm', $event)" />
    <div v-if="blocked" data-part="return-first" class="mt-5 flex flex-col gap-3">
      <BaseAlert tone="warning" :title="returnTitle">Se nada foi usado, elas precisam voltar ao estoque para cancelar.</BaseAlert>
      <OrderLabelCheck :uses="active" can-return :busy="busy || returnBusy" :error="returnError" @return="emit('return', $event)" />
    </div>

    <template #footer>
      <BaseButton variant="secondary" :disabled="busy" @click="open = false">Voltar</BaseButton>
      <BaseButton :loading="busy" :disabled="busy || !form?.kind || blocked" @click="form?.submit()">
        {{ form?.kind === 'loss' ? 'Registrar perda' : 'Cancelar produção' }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>
