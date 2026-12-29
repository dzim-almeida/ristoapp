<script setup lang="ts">
import { Undo2 } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog, BaseField, BasePasswordInput, BaseTextarea } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { cancelReceiptFormSchema, REASON_MAX } from '../schemas/purchase-actions.schema'
import type { ActionFeedback, PurchaseItem } from '../types'
import { formatDateTime, receiptQuantityText } from '../utils'

const { item, submitting = false, feedback = null } = defineProps<{
  /** The received line; kept while the dialog closes. */
  item: PurchaseItem | null
  submitting?: boolean
  feedback?: ActionFeedback | null
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [form: { reason: string; password: string }] }>()

const reason = ref('')
const password = ref('')
const submitted = ref(false)

watch(open, (isOpen) => {
  if (isOpen) return
  reason.value = ''
  password.value = ''
  submitted.value = false
})
// The password never stays after a refusal; the reason does
watch(
  () => feedback,
  (current) => {
    if (current) password.value = ''
  },
)

const parsed = computed(() => cancelReceiptFormSchema.safeParse({ reason: reason.value, password: password.value }))
function localError(field: 'reason' | 'password'): string | undefined {
  if (!submitted.value || parsed.value.success) return undefined
  return parsed.value.error.issues.find((issue) => issue.path[0] === field)?.message
}
const reasonError = computed(() => feedback?.fields.reason ?? localError('reason'))
const passwordError = computed(() => feedback?.fields.password ?? localError('password'))

function confirm(): void {
  submitted.value = true
  if (parsed.value.success) emit('confirm', { reason: parsed.value.data.reason, password: password.value })
}
</script>

<template>
  <BaseDialog v-model:open="open" :title="`Cancelar recebimento de ${item?.item.name ?? ''}?`" :icon="Undo2" size="md" :dismissible="!submitting">
    <div v-if="item?.receipt" class="flex flex-col gap-4">
      <BaseAlert v-if="feedback?.alert" tone="danger" live>{{ feedback.alert }}</BaseAlert>
      <p class="text-sm text-text-body">A entrada no estoque é estornada e o insumo fica cancelado nesta compra. Esta ação não pode ser desfeita.</p>
      <p class="rounded-xl bg-surface-subtle px-4 py-3 text-sm text-text-body" data-part="received">
        Recebido: {{ receiptQuantityText(item.receipt, item.item.unit) }} por {{ formatMoney(item.receipt.total_value) }} em
        {{ formatDateTime(item.receipt.received_at) }}
      </p>
      <BaseField label="Motivo" hint="Explique o erro e o ajuste. Mínimo de 10 caracteres." :error="reasonError" required>
        <BaseTextarea v-model="reason" name="reason" :rows="3" counter :maxlength="REASON_MAX" />
      </BaseField>
      <BaseField label="Sua senha" hint="Confirme com a senha da sua conta." :error="passwordError" required>
        <BasePasswordInput v-model="password" name="password" autocomplete="current-password" />
      </BaseField>
    </div>
    <template #footer>
      <BaseButton variant="secondary" :disabled="submitting" @click="open = false">Voltar</BaseButton>
      <BaseButton :loading="submitting" @click="confirm">Cancelar recebimento</BaseButton>
    </template>
  </BaseDialog>
</template>
