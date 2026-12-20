<script setup lang="ts">
import { Pencil } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import {
  BaseAlert,
  BaseButton,
  BaseCheckbox,
  BaseDecimalInput,
  BaseDialog,
  BaseField,
  BasePasswordInput,
  BaseTextarea,
} from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import { correctReceiptFormSchema, REASON_MAX } from '../schemas/purchase-actions.schema'
import type { ActionFeedback, PurchaseItem } from '../types'
import { deliveryLineShape, formatDateTime, receiptQuantityText } from '../utils'

const { item, submitting = false, feedback = null, supplierProblem = false } = defineProps<{
  item: PurchaseItem | null
  submitting?: boolean
  feedback?: ActionFeedback | null
  /** The supplier is not linked or inactive any more: offers "Corrigir sem fornecedor". */
  supplierProblem?: boolean
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{
  confirm: [form: { quantity: string; totalValue: string; withoutSupplier: boolean; reason: string; password: string }]
}>()

const quantity = ref('')
const totalValue = ref('')
const reason = ref('')
const password = ref('')
const withoutSupplier = ref(false)
const submitted = ref(false)

// Opens with the numbers of the current receipt
watch(
  [open, () => item?.receipt?.id],
  ([isOpen]) => {
    if (!isOpen || !item?.receipt) return
    quantity.value = item.receipt.quantity.includes('.') ? item.receipt.quantity.replace(/0+$/, '').replace(/\.$/, '') : item.receipt.quantity
    totalValue.value = item.receipt.total_value
    reason.value = ''
    password.value = ''
    withoutSupplier.value = false
    submitted.value = false
  },
  { immediate: true },
)
watch(
  () => feedback,
  (current) => {
    if (current) password.value = ''
  },
)

const shape = computed(() => (item ? deliveryLineShape(item) : { whole: false, noun: '' }))
const suffix = computed(() => (item?.receipt?.package ? item.receipt.package.name : UNIT_LABELS[item?.receipt?.unit ?? item?.item.unit ?? 'un']))
const unchanged = computed(() => {
  const receipt = item?.receipt
  if (!receipt) return true
  return Number(quantity.value) === Number(receipt.quantity) && Number(totalValue.value) === Number(receipt.total_value)
})
const form = computed(() => ({ quantity: quantity.value, totalValue: totalValue.value, withoutSupplier: withoutSupplier.value, reason: reason.value, password: password.value }))
const parsed = computed(() => correctReceiptFormSchema(shape.value).safeParse(form.value))
function localError(field: string): string | undefined {
  if (!submitted.value || parsed.value.success) return undefined
  return parsed.value.error.issues.find((issue) => issue.path[0] === field)?.message
}
const errorOf = (field: string): string | undefined => feedback?.fields[field] ?? localError(field)

function confirm(): void {
  submitted.value = true
  if (parsed.value.success) emit('confirm', { ...form.value, reason: parsed.value.data.reason })
}
</script>

<template>
  <BaseDialog v-model:open="open" :title="`Corrigir recebimento de ${item?.item.name ?? ''}`" :icon="Pencil" size="md" :dismissible="!submitting">
    <div v-if="item?.receipt" class="flex flex-col gap-4">
      <BaseAlert v-if="feedback?.alert" :tone="supplierProblem ? 'warning' : 'danger'" live>{{ feedback.alert }}</BaseAlert>
      <div class="rounded-xl bg-surface-subtle px-4 py-3 text-sm" data-part="current">
        <p class="text-2xs font-semibold uppercase tracking-wide text-text-muted">Recebimento atual</p>
        <p class="mt-1 text-text-body">
          {{ receiptQuantityText(item.receipt, item.item.unit) }} por {{ formatMoney(item.receipt.total_value) }} em
          {{ formatDateTime(item.receipt.received_at) }}
        </p>
      </div>
      <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <BaseField label="Quantidade recebida" :error="errorOf('quantity')" required>
          <BaseDecimalInput v-model="quantity" name="quantity" :places="shape.whole ? 0 : 3" :suffix="suffix" />
        </BaseField>
        <BaseField label="Valor total pago" :error="errorOf('totalValue')" required>
          <BaseDecimalInput v-model="totalValue" name="total-value" :places="2" fixed suffix="R$" />
        </BaseField>
      </div>
      <BaseField label="Motivo" hint="Explique o erro e o ajuste. Mínimo de 10 caracteres." :error="errorOf('reason')" required>
        <BaseTextarea v-model="reason" name="reason" :rows="3" counter :maxlength="REASON_MAX" />
      </BaseField>
      <BaseField label="Sua senha" hint="Confirme com a senha da sua conta." :error="errorOf('password')" required>
        <BasePasswordInput v-model="password" name="password" autocomplete="current-password" />
      </BaseField>
      <BaseCheckbox v-if="supplierProblem" v-model="withoutSupplier">
        Corrigir sem fornecedor: o estoque é corrigido e o preço do fornecedor não muda.
      </BaseCheckbox>
    </div>
    <template #footer>
      <BaseButton variant="secondary" :disabled="submitting" @click="open = false">Voltar</BaseButton>
      <BaseButton :loading="submitting" :disabled="unchanged" @click="confirm">Salvar correção</BaseButton>
    </template>
  </BaseDialog>
</template>
