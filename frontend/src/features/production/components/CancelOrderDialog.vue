<script setup lang="ts">
import { CircleX } from '@lucide/vue'
import { ref, watch } from 'vue'

import { BaseButton, BaseDialog } from '@/shared/components'

import type { CloseFeedback } from '../composables/useCloseOrder'
import type { CancellationPayload, Order } from '../types'
import CancelOrderForm from './CancelOrderForm.vue'

const { order, busy = false, feedback = null } = defineProps<{
  order: Order
  busy?: boolean
  feedback?: CloseFeedback | null
}>()

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ confirm: [payload: CancellationPayload] }>()

const form = ref<InstanceType<typeof CancelOrderForm>>()
// A new form at each opening: nothing chosen every time
const formKey = ref(0)
watch(open, (isOpen) => {
  if (isOpen) formKey.value += 1
})
</script>

<template>
  <!-- No frame (decision 7): two cards, "Insumos não usados" or "Houve perda" (decision 34) -->
  <BaseDialog
    v-model:open="open"
    title="Cancelar produção"
    :description="`${order.recipe.name} · ${order.code}`"
    :icon="CircleX"
    icon-tone="brand"
    size="md"
    :dismissible="!busy"
  >
    <CancelOrderForm :key="formKey" ref="form" :busy="busy" :feedback="feedback" @confirm="emit('confirm', $event)" />

    <template #footer>
      <BaseButton variant="secondary" :disabled="busy" @click="open = false">Voltar</BaseButton>
      <BaseButton :loading="busy" :disabled="busy || !form?.kind" @click="form?.submit()">
        {{ form?.kind === 'loss' ? 'Registrar perda' : 'Cancelar produção' }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>
