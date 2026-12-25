<script setup lang="ts">
import { RefreshCcw } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { computed, nextTick, ref, useTemplateRef, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog, BaseField, BasePasswordInput, BaseSkeleton, BaseTextarea } from '@/shared/components'
import { addDecimal, compareDecimal, formatDecimal } from '@/shared/utils/decimal'

import { useMovementItem } from '../composables/useMovementItem'
import { useReversalPreview } from '../composables/useReversalPreview'
import { useReverseMovement, type ReversalFeedback } from '../composables/useReverseMovement'
import { UNIT_LABELS } from '../constants'
import {
  REVERSAL_REASON_MAX,
  reversalFormDefaults,
  reversalFormSchema,
  type ReversalFormValues,
} from '../schemas/reversal-form.schema'
import type { Movement } from '../types'
import { formatAbsoluteMoney, formatDateTime, formatSignedQuantity, formatUnitCost } from '../utils'
import MovementTypeBadge from './MovementTypeBadge.vue'

const { movement } = defineProps<{
  /** The line to reverse; kept while the dialog closes. */
  movement: Movement | null
}>()

const open = defineModel<boolean>('open', { required: true })

const emit = defineEmits<{
  reversed: [reversal: Movement, original: Movement]
  /** The line is gone or already reversed: the page shows why. */
  gone: [notice: string]
}>()

const { reverse, isPending } = useReverseMovement()

// --- effect on the balance (D1): warned before asking for the password -------------------------
const itemId = computed(() => (open.value && movement ? movement.item.id : null))
const itemQuery = useMovementItem(itemId)
const item = computed(() => (itemId.value ? (itemQuery.data.value ?? null) : null))

// The line in the stock unit, from the API: a package name in quantity_unit has no conversion
// here, and its factor may have changed since (Transactions 09 §9.4)
const newBalance = computed(() => {
  if (!movement || !item.value || movement.stock_quantity === null) return null
  // The reversal takes back what the line did: an entry leaves, an outgoing comes back
  const undone = movement.stock_quantity.startsWith('-') ? movement.stock_quantity.slice(1) : `-${movement.stock_quantity}`
  return addDecimal(item.value.stock, undone, 3)
})
const unitLabel = computed(() => (item.value ? (UNIT_LABELS[item.value.unit] ?? item.value.unit) : ''))
const insufficient = computed(() => newBalance.value !== null && compareDecimal(newBalance.value, '0') < 0)

// --- effect on the cost: only when it was set by hand after the line (Transactions 26) -----------
const previewQuery = useReversalPreview(computed(() => (open.value && movement ? movement.id : null)))
const correctedCost = computed(() => {
  const preview = open.value ? previewQuery.data.value : undefined
  if (!preview?.cost_adjusted) return null
  const cost = formatUnitCost(preview.average_cost_after, UNIT_LABELS[preview.unit] ?? preview.unit)
  if (cost === null) return 'O estorno devolve a quantidade e o estoque fica sem custo.'
  return `O estorno devolve a quantidade e mantém o custo corrigido: ${cost}. O estoque passa a valer ${formatAbsoluteMoney(preview.stock_value_after)}.`
})

// --- form ---------------------------------------------------------------------------------------
const submitted = ref(false)
const feedback = ref<ReversalFeedback | null>(null)
const passwordField = useTemplateRef<HTMLElement>('passwordField')

const form = useForm({
  defaultValues: reversalFormDefaults(),
  validators: { onChange: reversalFormSchema, onSubmit: reversalFormSchema },
  onSubmit: ({ value }) => send(value),
})
const values = form.useStore((state) => state.values)
const fieldMeta = form.useStore((state) => state.fieldMeta)

/** The API error first; the client error only after a submit try. */
function errorOf(field: keyof ReversalFormValues): string | undefined {
  const server = feedback.value?.fields[field]
  if (server) return server
  if (!submitted.value) return undefined
  const first = fieldMeta.value[field]?.errors[0] as { message?: string } | string | undefined
  return typeof first === 'string' ? first : first?.message
}

function edit(field: keyof ReversalFormValues, value: string): void {
  form.setFieldValue(field, value)
  if (feedback.value?.fields[field]) feedback.value = { ...feedback.value, fields: { ...feedback.value.fields, [field]: undefined } }
}

function confirm(): void {
  submitted.value = true
  void form.handleSubmit()
}

async function send(value: ReversalFormValues): Promise<void> {
  if (!movement || insufficient.value) return
  feedback.value = null
  // The schema trims the justification; the password goes as typed
  const result = await reverse(movement.id, reversalFormSchema.parse(value))
  if ('reversal' in result) {
    emit('reversed', result.reversal, movement)
    open.value = false
    return
  }
  if (result.feedback.closeWith) {
    emit('gone', result.feedback.closeWith)
    open.value = false
    return
  }
  feedback.value = result.feedback
  // A wrong password goes away at once and the field takes the focus; the justification stays (D2)
  if (result.feedback.fields.password) {
    form.setFieldValue('password', '')
    await nextTick()
    passwordField.value?.querySelector('input')?.focus()
  }
}

// Closing cleans the form: the password never stays between openings (D2)
watch(open, (isOpen) => {
  if (isOpen) return
  form.reset(reversalFormDefaults())
  submitted.value = false
  feedback.value = null
})
</script>

<template>
  <BaseDialog
    v-model:open="open"
    title="Estornar lançamento"
    :icon="RefreshCcw"
    icon-tone="amber"
    size="md"
    :dismissible="!isPending"
  >
    <form v-if="movement" class="flex flex-col gap-5" novalidate @submit.prevent="confirm">
      <BaseAlert v-if="feedback?.alert" tone="danger" live>{{ feedback.alert }}</BaseAlert>

      <div data-part="original" class="flex flex-col gap-2 rounded-xl bg-surface-subtle px-4 py-3 text-sm">
        <p class="font-mono text-xs text-text-body">{{ movement.code }} · {{ formatDateTime(movement.created_at) }}</p>
        <div class="flex flex-wrap items-center justify-between gap-2">
          <span class="font-semibold text-text">{{ movement.item.name }}</span>
          <MovementTypeBadge :type="movement.movement_type" :origin="movement.origin" :kind="movement.item.kind" />
        </div>
        <div class="flex items-center justify-between gap-2 tabular-nums">
          <span :class="movement.quantity.startsWith('-') ? 'text-danger-text' : 'text-success-text'">
            {{ formatSignedQuantity(movement.quantity, movement.quantity_unit) }}
          </span>
          <span class="text-text-body">{{ formatAbsoluteMoney(movement.total_value) }}</span>
        </div>
      </div>

      <div data-part="effect" aria-live="polite" class="text-sm">
        <BaseSkeleton v-if="!item" class="h-4 w-64" />
        <p v-else-if="insufficient" class="text-danger-text">
          O saldo atual ({{ formatDecimal(item.stock) }} {{ unitLabel }}) não cobre este estorno. Corrija com um ajuste.
        </p>
        <p v-else-if="newBalance !== null" class="text-text-body">
          O saldo de {{ movement.item.name }} passa de {{ formatDecimal(item.stock) }} {{ unitLabel }} para
          {{ formatDecimal(newBalance) }} {{ unitLabel }}.
        </p>
      </div>

      <BaseAlert v-if="correctedCost && !insufficient" data-part="corrected-cost" tone="neutral">
        <strong class="font-semibold">O custo médio foi corrigido depois deste lançamento.</strong>
        {{ correctedCost }}
      </BaseAlert>

      <BaseField label="Justificativa" hint="Explique o erro e o ajuste. Mínimo de 10 caracteres." :error="errorOf('reason')" required>
        <BaseTextarea
          :model-value="values.reason"
          name="reason"
          :rows="4"
          counter
          :maxlength="REVERSAL_REASON_MAX"
          @update:model-value="(value) => edit('reason', value ?? '')"
        />
      </BaseField>

      <div ref="passwordField">
        <BaseField label="Sua senha" hint="Confirme com a senha da sua conta." :error="errorOf('password')" required>
          <BasePasswordInput
            :model-value="values.password"
            name="password"
            autocomplete="current-password"
            @update:model-value="(value) => edit('password', value ?? '')"
          />
        </BaseField>
      </div>

      <BaseAlert tone="neutral">
        O lançamento original não é apagado. Será registrado um estorno com sinal contrário, com sua justificativa,
        data, hora e nome.
      </BaseAlert>
    </form>

    <template #footer>
      <BaseButton variant="secondary" :disabled="isPending" @click="open = false">Cancelar</BaseButton>
      <!-- The primary button is already red: no danger variant (D4) -->
      <BaseButton :loading="isPending" :disabled="isPending || insufficient || Boolean(feedback?.blocked)" @click="confirm">Confirmar estorno</BaseButton>
    </template>
  </BaseDialog>
</template>
