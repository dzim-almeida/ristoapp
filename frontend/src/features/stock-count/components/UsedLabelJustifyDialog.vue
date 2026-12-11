<script setup lang="ts">
// F04n (1883:8569): "Porção já foi usada", only to justify (Stock-Count 32 §10.3). Nothing is written
// to the stock: the portion stays used. Reversing the reading is in the pending (D06c-3b).
import { Info, Pencil } from '@lucide/vue'
import { ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog, BaseField, BaseTextarea } from '@/shared/components'

import { REASON_MAX, REASON_MIN } from '../constants'
import { reviewReasonSchema } from '../schemas/review-actions.schema'

const { title, subtitle = '' } = defineProps<{ title: string; subtitle?: string }>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [reason: string] }>()

const reason = ref('')
const error = ref<string | null>(null)
watch(open, (isOpen) => {
  if (!isOpen) return
  reason.value = ''
  error.value = null
})

function confirm(): void {
  const parsed = reviewReasonSchema.safeParse(reason.value)
  if (!parsed.success) {
    error.value = parsed.error.issues[0]!.message
    return
  }
  emit('confirm', parsed.data)
}
</script>

<template>
  <BaseDialog v-model:open="open" :title="title" :description="subtitle" :icon="Pencil">
    <div class="flex flex-col gap-4">
      <BaseField label="Justificativa" :hint="`Mínimo de ${REASON_MIN} caracteres.`" :error="error ?? undefined">
        <BaseTextarea
          v-model="reason"
          :maxlength="REASON_MAX"
          :invalid="!!error"
          placeholder="Ex.: a porção foi achada na geladeira, fechada, e ninguém a usou."
          @update:model-value="error = null"
        />
      </BaseField>
      <p class="text-xs text-text-muted">A porção continua usada. Nada é gravado no estoque. Mínimo de {{ REASON_MIN }} caracteres.</p>
      <BaseAlert tone="neutral" :icon="Info">
        Para devolver a porção ao estoque, estorne a leitura na pendência (pede senha). Aqui a porção só é justificada.
      </BaseAlert>
    </div>
    <template #footer>
      <BaseButton variant="secondary" @click="open = false">Cancelar</BaseButton>
      <BaseButton @click="confirm">Justificar</BaseButton>
    </template>
  </BaseDialog>
</template>
