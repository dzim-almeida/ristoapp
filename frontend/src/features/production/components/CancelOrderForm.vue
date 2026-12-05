<script setup lang="ts">
import { Flame, Info, PackageOpen } from '@lucide/vue'
import { computed, ref } from 'vue'

import { BaseAlert, BaseField, BaseOptionCard, BaseOptionCardGroup, BaseSegmentedControl, BaseTextarea, type SegmentedOption } from '@/shared/components'

import type { CloseFeedback } from '../composables/useCloseOrder'
import { orderLabelUses } from '../composables/useOrderLabelUses'
import { LOSS_CATEGORY_LABELS, LOSS_CAUSES } from '../constants'
import { cancelFormSchema, JUSTIFICATION_MAX } from '../schemas/closing-form.schema'
import type { CancellationPayload, CancelKind, LossCause, Order } from '../types'
import { formatQuantity, joinLabels } from '../utils'

const { order, busy = false, feedback = null } = defineProps<{
  order: Order
  busy?: boolean
  feedback?: CloseFeedback | null
}>()

// The form of the cancellation, without the dialog (Production 18): the app dialog and the device
// dialog (Production 19) mount it
const emit = defineEmits<{ confirm: [payload: CancellationPayload] }>()

// Nothing chosen at first: the system cannot know whether the items left the pantry (D1).
// Starts empty at each mount
const kind = ref<CancelKind | null>(null)
const category = ref<LossCause | null>(null)
const justification = ref('')
const submitted = ref(false)

// The five causes of a declared loss (C08); the two of before only in the history
const CAUSE_OPTIONS: SegmentedOption[] = LOSS_CAUSES.map((value) => ({ value, label: LOSS_CATEGORY_LABELS[value] }))

/** "O bruto da ficha vira perda declarada": the raw items with the order's quantities (C08). */
const rawText = computed(() =>
  joinLabels(order.items.filter((row) => row.item.kind === 'raw').map((row) => `${formatQuantity(row.required_quantity, row.item.unit)} de ${row.item.name}`)),
)
const readCount = computed(() => orderLabelUses(order).active.length)

const parsed = computed(() =>
  cancelFormSchema.safeParse({ kind: kind.value, category: kind.value === 'loss' ? category.value : null, justification: justification.value }),
)
const errorOf = (field: 'category' | 'justification') => {
  if (feedback?.fields[field]) return feedback.fields[field]
  if (!submitted.value || parsed.value.success) return undefined
  return parsed.value.error.issues.find((issue) => issue.path[0] === field)?.message
}

/** Validates and emits confirm; the footer of whoever mounts the form calls it. */
function submit(): void {
  submitted.value = true
  if (!parsed.value.success || busy || kind.value === null) return
  const text = justification.value.trim()
  emit(
    'confirm',
    kind.value === 'loss' ? { kind: 'loss', category: category.value!, justification: text } : { kind: 'unused', justification: text },
  )
}

defineExpose({ submit, kind })
</script>

<template>
  <form class="flex flex-col gap-5" novalidate @submit.prevent="submit">
    <BaseAlert v-if="feedback?.alert" tone="danger" live>
      <p>{{ feedback.alert }}</p>
      <ul v-if="feedback.details.length > 0" data-part="shortages" class="mt-1 list-disc pl-5">
        <li v-for="detail in feedback.details" :key="detail">{{ detail }}</li>
      </ul>
    </BaseAlert>

    <BaseOptionCardGroup v-model="kind" legend="O que aconteceu com os insumos?" :columns="1">
      <BaseOptionCard
        value="unused"
        title="Insumos não usados"
        description="Os insumos não saíram da despensa. Nada é lançado no estoque."
        :icon="PackageOpen"
        tone="success"
      />
      <BaseOptionCard
        value="loss"
        title="Houve perda"
        description="Os insumos foram usados e perdidos. Nada volta."
        :icon="Flame"
        tone="brand"
      />
    </BaseOptionCardGroup>

    <BaseField v-if="kind === 'loss'" label="Causa da perda" :error="errorOf('category')" required>
      <BaseSegmentedControl
        :model-value="category ?? ''"
        :options="CAUSE_OPTIONS"
        legend="Causa da perda"
        block
        wrap
        @update:model-value="category = $event as LossCause"
      />
    </BaseField>

    <BaseAlert v-if="kind === 'loss' && (rawText || readCount > 0)" data-part="loss-notice" :icon="Info">
      <p class="font-semibold">O bruto da ficha vira perda declarada</p>
      <p>
        <template v-if="rawText">{{ rawText }}.</template>
        <template v-if="readCount > 0">
          {{ readCount === 1 ? 'A etiqueta já lida conta' : `As ${readCount} etiquetas já lidas contam` }} como perda no relatório.
        </template>
      </p>
    </BaseAlert>

    <BaseField label="Justificativa" hint="Mínimo de 10 caracteres." :error="errorOf('justification')" required>
      <BaseTextarea
        :model-value="justification"
        name="justification"
        :rows="3"
        counter
        :maxlength="JUSTIFICATION_MAX"
        @update:model-value="justification = $event ?? ''"
      />
    </BaseField>
  </form>
</template>
