<script setup lang="ts">
import { CircleCheck } from '@lucide/vue'
import { ref, watch } from 'vue'

import { BaseButton, BaseDialog } from '@/shared/components'

import type { CloseFeedback } from '../composables/useCloseOrder'
import type { CompletionPayload, Order, SeparatePreset } from '../types'
import CompleteOrderForm from './CompleteOrderForm.vue'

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
// The dialog only asks: the page calls the API (frontend rule §2)
const emit = defineEmits<{ confirm: [payload: CompletionPayload]; separate: [preset: SeparatePreset] }>()

const form = ref<InstanceType<typeof CompleteOrderForm>>()
// A new form at each opening: it starts empty every time
const formKey = ref(0)
watch(open, (isOpen) => {
  if (isOpen) formKey.value += 1
})
</script>

<template>
  <!-- Frame 536-2 with the coverage of the separated (preview, V3) -->
  <BaseDialog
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
