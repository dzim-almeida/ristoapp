<script setup lang="ts">
// F14n-A2 (1848:7854): a surplus above the tolerance is resolved on its card (Stock-Count 32 D3).
// "Entrada na sobra" enters at the average cost (decision 87) and needs a reason, which the backend
// requires; "Manter o estoque atual" keeps the stock as it is, with no reason.
import { Check, CircleCheck, Undo2 } from '@lucide/vue'
import { computed, ref } from 'vue'

import { BaseButton, BaseField, BaseTextarea } from '@/shared/components'

import { REASON_MAX, REASON_MIN } from '../constants'
import type { SurplusResolution } from '../composables/useReviewState'
import { reviewReasonSchema } from '../schemas/review-actions.schema'
import PendingOptions, { type PendingOption } from './PendingOptions.vue'

const { resolution = null } = defineProps<{ resolution?: SurplusResolution | null }>()
const emit = defineEmits<{ entry: [reason: string]; kept: []; undo: []; cancel: [] }>()

const choice = ref<string | null>(null)
const OPTIONS: PendingOption[] = [
  { value: 'entry', title: 'Entrada na sobra', description: 'Entra pelo custo médio, na validação.' },
  { value: 'kept', title: 'Manter o estoque atual', description: 'A diferença não é lançada. O estoque continua como está.' },
]
const reason = ref('')
const error = ref<string | null>(null)

const resolvedText = computed(() => {
  if (!resolution) return ''
  return resolution.kind === 'entry' ? 'Entrada pelo custo médio' : 'Estoque atual mantido'
})

function confirm(): void {
  if (choice.value === 'kept') {
    emit('kept')
    return
  }
  if (choice.value !== 'entry') return
  const parsed = reviewReasonSchema.safeParse(reason.value)
  if (!parsed.success) {
    error.value = parsed.error.issues[0]!.message
    return
  }
  emit('entry', parsed.data)
}
</script>

<template>
  <div v-if="resolution" class="flex items-center justify-between gap-3">
    <span data-part="resolution" class="inline-flex items-center gap-1.5 text-sm font-semibold text-success-text">
      <CircleCheck class="size-4" aria-hidden="true" />{{ resolvedText }}
    </span>
    <BaseButton variant="ghost" size="sm" :leading-icon="Undo2" @click="emit('undo')">Desfazer</BaseButton>
  </div>
  <div v-else class="flex flex-col gap-3">
    <PendingOptions v-model="choice" :options="OPTIONS" />
    <BaseField v-if="choice === 'entry'" label="Motivo da entrada" :hint="`Mínimo de ${REASON_MIN} caracteres.`" :error="error ?? undefined">
      <BaseTextarea v-model="reason" :maxlength="REASON_MAX" :invalid="!!error" @update:model-value="error = null" />
    </BaseField>
    <div class="grid grid-cols-2 gap-2">
      <BaseButton :leading-icon="Check" :disabled="choice === null" @click="confirm">Confirmar</BaseButton>
      <BaseButton variant="secondary" @click="(choice = null), emit('cancel')">Cancelar</BaseButton>
    </div>
  </div>
</template>
