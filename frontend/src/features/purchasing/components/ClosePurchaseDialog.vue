<script setup lang="ts">
import { Check, Flag } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog, BaseField, BaseTextarea } from '@/shared/components'

import { CLOSE_REASON_PLACEHOLDER, DELIVERY_MODAL_SCROLL_ROWS } from '../constants'
import { REASON_MAX, reasonFormSchema } from '../schemas/purchase-actions.schema'
import type { ActionFeedback, PurchaseItem } from '../types'

const { lines, submitting = false, feedback = null } = defineProps<{
  lines: { item: PurchaseItem; supplierName: string }[]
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
const intro = computed(() =>
  lines.length === 1
    ? 'Ainda há 1 insumo pendente. Ao concluir, ele é cancelado e a compra fecha com o que já foi recebido.'
    : `Ainda há ${lines.length} insumos pendentes. Ao concluir, eles são cancelados e a compra fecha com o que já foi recebido.`,
)

function confirm(): void {
  submitted.value = true
  const result = reasonFormSchema.safeParse({ reason: reason.value })
  if (result.success) emit('confirm', result.data.reason)
}
</script>

<template>
  <BaseDialog v-model:open="open" title="Concluir compra" :icon="Flag" size="md" :dismissible="!submitting">
    <div class="flex flex-col gap-4">
      <BaseAlert v-if="feedback?.alert" tone="danger" live>{{ feedback.alert }}</BaseAlert>
      <p class="text-sm text-text-body" data-part="intro">{{ intro }}</p>

      <div class="overflow-hidden rounded-xl border border-border">
        <div class="overflow-y-auto" :class="lines.length > DELIVERY_MODAL_SCROLL_ROWS ? 'max-h-64' : ''" data-part="pending-rows">
          <table class="w-full text-sm">
            <thead class="sticky top-0 bg-surface-subtle">
              <tr class="text-left text-2xs font-semibold uppercase tracking-wide text-text-muted">
                <th class="px-3 py-2 font-semibold">Insumo</th>
                <th class="px-3 py-2 font-semibold">Fornecedor</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="each in lines" :key="each.item.id" class="border-t border-divider">
                <td class="px-3 py-2 text-text">{{ each.item.item.name }}</td>
                <td class="px-3 py-2 text-text-body">{{ each.supplierName }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <BaseField label="Motivo" :error="error" required>
        <BaseTextarea v-model="reason" name="reason" :rows="3" counter :maxlength="REASON_MAX" :placeholder="CLOSE_REASON_PLACEHOLDER" />
      </BaseField>
    </div>
    <template #footer>
      <BaseButton variant="secondary" :disabled="submitting" @click="open = false">Voltar</BaseButton>
      <BaseButton :leading-icon="Check" :loading="submitting" @click="confirm">Concluir compra</BaseButton>
    </template>
  </BaseDialog>
</template>
