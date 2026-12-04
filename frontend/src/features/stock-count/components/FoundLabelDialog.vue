<script setup lang="ts">
// A used label found in the fridge (F04; Stock-Count 19 §9.6): give it back through the count or
// justify it. Resolved on the screen until "Validar e baixar" (D3).
import { Info, Pencil, Tag, Undo2 } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog, BaseField, BaseOptionCard, BaseOptionCardGroup, BaseTextarea } from '@/shared/components'

import { REASON_MAX, REASON_MIN } from '../constants'
import type { LabelAction } from '../composables/useReviewState'
import { reviewReasonSchema } from '../schemas/review-actions.schema'
import type { Pending } from '../types'
import { quantityText } from '../utils'

const { pending, unit = null, initial = 'return' } = defineProps<{
  pending: Pending
  unit?: string | null
  initial?: LabelAction
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [action: LabelAction, reason?: string] }>()

const choice = ref<LabelAction>(initial)
const reason = ref('')
const error = ref<string | null>(null)
watch(open, (isOpen) => {
  if (!isOpen) return
  choice.value = initial
  reason.value = ''
  error.value = null
})

const label = computed(() => pending.label?.label ?? 'Etiqueta')
const subtitle = computed(() =>
  [pending.item.name, pending.label?.lot_code, pending.quantity ? quantityText(pending.quantity, unit) : null].filter(Boolean).join(' · '),
)
const returnText = computed(() =>
  pending.quantity ? `Entra ${quantityText(pending.quantity, unit)} como sobra da contagem e a etiqueta volta a "Guardada".` : 'Entra como sobra da contagem e a etiqueta volta a "Guardada".',
)

function confirm(): void {
  if (choice.value === 'return') {
    emit('confirm', 'return')
    return
  }
  const parsed = reviewReasonSchema.safeParse(reason.value)
  if (!parsed.success) {
    error.value = parsed.error.issues[0]!.message
    return
  }
  emit('confirm', 'justify', parsed.data)
}
</script>

<template>
  <BaseDialog v-model:open="open" :title="`${label} já foi usada`" :description="subtitle" :icon="Tag">
    <div class="flex flex-col gap-4">
      <BaseOptionCardGroup v-model="choice" legend="O que fazer com a etiqueta" :columns="1">
        <BaseOptionCard value="return" :icon="Undo2" title="Devolver pela contagem" :description="returnText" />
        <BaseOptionCard value="justify" :icon="Pencil" title="Justificar" description="A porção continua usada. Nada é gravado." />
      </BaseOptionCardGroup>
      <BaseField v-if="choice === 'justify'" label="Justificativa" :hint="`Mínimo de ${REASON_MIN} caracteres.`" :error="error ?? undefined">
        <BaseTextarea v-model="reason" :maxlength="REASON_MAX" :invalid="!!error" @update:model-value="error = null" />
      </BaseField>
      <BaseAlert tone="neutral" :icon="Info">Se um cozinheiro devolver esta etiqueta antes da validação, a pendência some sozinha.</BaseAlert>
    </div>
    <template #footer>
      <BaseButton variant="secondary" @click="open = false">Cancelar</BaseButton>
      <BaseButton @click="confirm">{{ choice === 'return' ? 'Devolver pela contagem' : 'Justificar' }}</BaseButton>
    </template>
  </BaseDialog>
</template>
