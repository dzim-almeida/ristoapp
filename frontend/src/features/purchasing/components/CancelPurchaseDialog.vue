<script setup lang="ts">
import { X } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog, BaseField, BaseTextarea } from '@/shared/components'

import { REASON_MAX, reasonFormSchema } from '../schemas/purchase-actions.schema'
import type { ActionFeedback } from '../types'

const { code, submitting = false, feedback = null } = defineProps<{
  code: string
  submitting?: boolean
  feedback?: ActionFeedback | null
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [reason: string] }>()

const reason = ref('')
const submitted = ref(false)

watch(open, (isOpen) => {
  if (isOpen) return
  reason.value = ''
  submitted.value = false
})

const localError = computed(() => {
  if (!submitted.value) return undefined
  const result = reasonFormSchema.safeParse({ reason: reason.value })
  return result.success ? undefined : result.error.issues[0]!.message
})
const error = computed(() => feedback?.fields.reason ?? localError.value)

function confirm(): void {
  submitted.value = true
  const result = reasonFormSchema.safeParse({ reason: reason.value })
  if (result.success) emit('confirm', result.data.reason)
}
</script>

<template>
  <BaseDialog v-model:open="open" :title="`Cancelar a compra ${code}?`" :icon="X" size="md" :dismissible="!submitting">
    <div class="flex flex-col gap-4">
      <BaseAlert v-if="feedback?.alert" tone="danger" live>{{ feedback.alert }}</BaseAlert>
      <p class="text-sm text-text-body">A compra fica cancelada e não recebe mais entregas. O que já foi registrado continua no histórico.</p>
      <BaseField label="Motivo" :error="error" required>
        <BaseTextarea v-model="reason" name="reason" :rows="3" counter :maxlength="REASON_MAX" />
      </BaseField>
    </div>
    <template #footer>
      <BaseButton variant="secondary" :disabled="submitting" @click="open = false">Voltar</BaseButton>
      <BaseButton :loading="submitting" @click="confirm">Cancelar compra</BaseButton>
    </template>
  </BaseDialog>
</template>
