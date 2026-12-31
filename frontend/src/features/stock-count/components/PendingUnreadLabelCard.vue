<script setup lang="ts">
// F14n-A2 (1848:7854): a label not found is classified on its card (Stock-Count 32 §10.2; decision 154,
// Q4C). "Descartada" is a WASTE line with the cause of the unified list and a justification of 10
// characters or more, with no PIN (D4). The validator's suggestion is only a hint: the choice starts empty.
import { Check, CircleCheck, Undo2 } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseButton, BaseField, BaseSelect, BaseTextarea } from '@/shared/components'

import { REASON_MAX, REASON_MIN } from '../constants'
import type { LabelResolution } from '../composables/useReviewState'
import { DISCARD_CAUSES, type DiscardCause, reviewReasonSchema } from '../schemas/review-actions.schema'
import type { UnreadLabel } from '../types'
import PendingOptions, { type PendingOption } from './PendingOptions.vue'

const { label, resolution = null } = defineProps<{ label: UnreadLabel; resolution?: LabelResolution | null }>()
const emit = defineEmits<{ discard: [cause: DiscardCause, reason: string]; unread: []; undo: []; cancel: [] }>()

const choice = ref<string | null>(null)
const cause = ref<DiscardCause | null>(null)
const reason = ref('')
const error = ref<string | null>(null)

// F14n-A2: the suggested option comes first and carries the "Sugerida" tag
const options = computed<PendingOption[]>(() => {
  // A pot (the whole lot) takes both too (Stock-Count 63): only the wording changes
  const pot = label.portioning === 'whole'
  const subject = pot ? 'O pote' : 'A porção'
  const discarded = pot ? 'descartado' : 'descartada'
  const discard: PendingOption = {
    value: 'discard',
    title: 'Descartada',
    description: `${subject} foi ${discarded}${label.lot_expired ? '' : ', mesmo no prazo'}. Sai como descarte, na validação.`,
    suggested: label.suggested === 'discarded',
  }
  const unread: PendingOption = {
    value: 'unread',
    title: 'Saída sem leitura',
    description: `${subject} saiu sem leitura. Sai como consumo, na validação.`,
    suggested: label.suggested !== 'discarded',
  }
  return label.suggested === 'discarded' ? [discard, unread] : [unread, discard]
})
const resolvedText = computed(() => {
  if (!resolution) return ''
  if (resolution.kind === 'discard') return `Descartada · ${resolution.cause}`
  return 'Saída sem leitura'
})
const causeOptions = DISCARD_CAUSES.map((value) => ({ value, label: value }))

// A portion or pot of an expired lot suggests "Vencida" as the cause; the choice itself stays the validator's.
watch(choice, (next) => {
  if (next === 'discard' && cause.value === null && label.lot_expired) cause.value = 'Vencida'
  error.value = null
})

function confirm(): void {
  if (choice.value === 'unread') {
    emit('unread')
    return
  }
  if (choice.value !== 'discard' || cause.value === null) return
  const parsed = reviewReasonSchema.safeParse(reason.value)
  if (!parsed.success) {
    error.value = parsed.error.issues[0]!.message
    return
  }
  emit('discard', cause.value, parsed.data)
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
    <PendingOptions v-model="choice" :options="options" />
    <template v-if="choice === 'discard'">
      <BaseField label="Motivo do descarte">
        <BaseSelect v-model="cause" :options="causeOptions" placeholder="Escolha o motivo" label="Motivo do descarte" />
      </BaseField>
      <BaseField label="Justificativa" :hint="`Mínimo de ${REASON_MIN} caracteres.`" :error="error ?? undefined">
        <BaseTextarea v-model="reason" :maxlength="REASON_MAX" :invalid="!!error" @update:model-value="error = null" />
      </BaseField>
    </template>
    <div class="grid grid-cols-2 gap-2">
      <BaseButton :leading-icon="Check" :disabled="choice === null || (choice === 'discard' && cause === null)" @click="confirm">Confirmar</BaseButton>
      <BaseButton variant="secondary" @click="(choice = null), emit('cancel')">Cancelar</BaseButton>
    </div>
  </div>
</template>
