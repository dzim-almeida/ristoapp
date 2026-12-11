<script setup lang="ts">
import { ArrowRight, CircleX } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseButton, BaseDialog } from '@/shared/components'

import type { CloseFeedback } from '../composables/useCloseOrder'
import { useProductionApi } from '../composables/useProductionApi'
import type { CancellationPayload, OperatorIdentity, Order } from '../types'
import CancelOrderForm from './CancelOrderForm.vue'
import DeviceActionDialog from './DeviceActionDialog.vue'

const {
  order,
  busy = false,
  feedback = null,
} = defineProps<{
  order: Order
  busy?: boolean
  feedback?: CloseFeedback | null
}>()

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ confirm: [payload: CancellationPayload, operator?: OperatorIdentity] }>()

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

// Both kinds ask for the PIN; the loss is the "Registrar perda" of the production (previews 05 to 07).
// Without use there is nothing to give back: the readings are gone from the order (Production 23)
const loss = computed(() => form.value?.kind === 'loss')
const identify = computed(() =>
  loss.value
    ? {
        title: 'Registrar perda',
        description: `Quem está declarando a perda da ${order.code}? O comprado da ficha vira perda declarada. O registro identifica quem declarou, não quem causou.`,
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
    </template>
    <template #continue>
      <BaseButton :trailing-icon="ArrowRight" :disabled="busy || !form?.kind" @click="form?.submit()">Continuar</BaseButton>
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

    <template #footer>
      <BaseButton variant="secondary" :disabled="busy" @click="open = false">Voltar</BaseButton>
      <BaseButton :loading="busy" :disabled="busy || !form?.kind" @click="form?.submit()">
        {{ form?.kind === 'loss' ? 'Registrar perda' : 'Cancelar produção' }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>
