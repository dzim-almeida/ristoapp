<script setup lang="ts">
import { CircleCheck, TriangleAlert } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDecimalInput, BaseDialog, BaseField } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import type { CloseFeedback } from '../composables/useCloseOrder'
import { UNIT_LABELS, YIELD_WARNING_PERCENT } from '../constants'
import { completeFormSchema } from '../schemas/closing-form.schema'
import type { Order } from '../types'
import { formatVariance, yieldVariance } from '../utils'

const { order, busy = false, feedback = null } = defineProps<{
  order: Order
  busy?: boolean
  /** The refusal of the last attempt. */
  feedback?: CloseFeedback | null
}>()

const open = defineModel<boolean>('open', { required: true })
// The dialog only asks: the page calls the API (frontend rule §2)
const emit = defineEmits<{ confirm: [actualQuantity: string] }>()

const actual = ref<string | null>(null)
const submitted = ref(false)

// Opens empty every time
watch(open, (isOpen) => {
  if (isOpen) {
    actual.value = null
    submitted.value = false
  }
})

const unit = computed(() => UNIT_LABELS[order.unit])
const parsed = computed(() => completeFormSchema.safeParse({ actualQuantity: actual.value ?? undefined }))
const variance = computed(() => (parsed.value.success ? yieldVariance(parsed.value.data.actualQuantity, order.planned_quantity) : null))
/** |Δ%| above 20, compared after rounding (D2): −20,00% asks nothing. */
const deviates = computed(() => variance.value !== null && Math.abs(Number(variance.value)) > YIELD_WARNING_PERCENT)
const warning = computed(() => {
  if (!deviates.value || variance.value === null) return null
  const side = variance.value.startsWith('-') ? 'abaixo' : 'acima'
  const amount = formatDecimal(variance.value.replace(/^-/, ''), { minPlaces: 2, maxPlaces: 2 })
  return `O rendimento está ${amount}% ${side} do previsto. Confira o valor antes de concluir.`
})

const fieldError = computed(() => {
  if (feedback?.fields.actualQuantity) return feedback.fields.actualQuantity
  if (!submitted.value || parsed.value.success) return undefined
  return parsed.value.error.issues[0]?.message
})

function confirm(): void {
  submitted.value = true
  if (!parsed.value.success || busy) return
  emit('confirm', parsed.value.data.actualQuantity)
}
</script>

<template>
  <!-- No frame (decision 7): §9.5 of Production 06 -->
  <BaseDialog
    v-model:open="open"
    title="Concluir produção"
    :description="`${order.recipe.name} · ${order.code}`"
    :icon="CircleCheck"
    icon-tone="success"
    size="md"
    :dismissible="!busy"
  >
    <form class="flex flex-col gap-5" novalidate @submit.prevent="confirm">
      <BaseAlert v-if="feedback?.alert" tone="danger" live>
        <p>{{ feedback.alert }}</p>
        <ul v-if="feedback.details.length > 0" data-part="shortages" class="mt-1 list-disc pl-5">
          <li v-for="detail in feedback.details" :key="detail">{{ detail }}</li>
        </ul>
      </BaseAlert>

      <BaseField label="Rendimento real" :hint="`Previsto: ${formatDecimal(order.planned_quantity)} ${unit}`" :error="fieldError" required>
        <BaseDecimalInput v-model="actual" :places="3" :suffix="unit" name="actualQuantity" placeholder="0" autofocus />
      </BaseField>
      <p data-part="variance" aria-live="polite" class="-mt-3 text-xs text-text-body">
        <template v-if="variance !== null">Desvio: <strong class="font-semibold text-text">{{ formatVariance(variance) }}</strong></template>
      </p>

      <div
        v-if="warning"
        data-part="yield-warning"
        role="status"
        class="flex items-start gap-2.5 rounded-xl border border-amber-border/70 bg-amber-soft p-4 text-xs leading-relaxed text-amber"
      >
        <TriangleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
        <p>{{ warning }}</p>
      </div>

      <p class="text-xs text-text-muted">
        Os insumos saem do estoque e {{ order.output_item.name }} entra com o rendimento informado. A ordem não pode ser editada
        depois.
      </p>
    </form>

    <template #footer>
      <BaseButton variant="secondary" :disabled="busy" @click="open = false">Voltar</BaseButton>
      <BaseButton :leading-icon="CircleCheck" :loading="busy" :disabled="busy" @click="confirm">
        {{ deviates ? 'Concluir mesmo assim' : 'Concluir produção' }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>
