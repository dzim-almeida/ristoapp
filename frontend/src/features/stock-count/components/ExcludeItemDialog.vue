<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog, BaseField, BaseTextarea } from '@/shared/components'

import { REASON_MAX } from '../constants'
import { reviewReasonSchema } from '../schemas/review-actions.schema'
import type { ResultItem } from '../types'

const { item, pending = false, error = null } = defineProps<{
  item: Pick<ResultItem, 'item'>
  pending?: boolean
  error?: string | null
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [reason: string] }>()

const reason = ref('')
const touched = ref(false)
const check = computed(() => reviewReasonSchema.safeParse(reason.value))
const reasonError = computed(() => (touched.value && !check.value.success ? check.value.error.issues[0]?.message : undefined))
const subtitle = computed(() => [item.item.name, item.item.sku, item.item.category].filter(Boolean).join(' · '))

function confirm(): void {
  if (check.value.success) emit('confirm', check.value.data)
}

watch(open, (isOpen) => {
  if (isOpen) return
  reason.value = ''
  touched.value = false
})
</script>

<template>
  <BaseDialog v-model:open="open" title="Excluir este item da contagem?" :description="subtitle" :dismissible="!pending">
    <div class="flex flex-col gap-4">
      <p class="text-sm text-text-body">O item sai dos totais e do envio. O registro e as medições ficam preservados e aparecem como "Excluído".</p>
      <BaseField label="Justificativa" :error="reasonError" required>
        <BaseTextarea v-model="reason" name="reason" :rows="4" counter :maxlength="REASON_MAX" placeholder="Explique por que o item sai da contagem..." @blur="touched = true" />
      </BaseField>
      <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
    </div>
    <template #footer>
      <BaseButton variant="secondary" :disabled="pending" @click="open = false">Voltar</BaseButton>
      <BaseButton :disabled="!check.success" :loading="pending" @click="confirm">Excluir item</BaseButton>
    </template>
  </BaseDialog>
</template>
