<script setup lang="ts">
import { Info, Undo2 } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { computed, nextTick, ref, useTemplateRef, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog, BaseField, BasePasswordInput, BaseTextarea } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { useReversePosting, type ReverseFeedback } from '../composables/useReversePosting'
import { REVERSAL_REASON_MAX, reversalDefaults, reversalSchema, type ReversalFormValues } from '../schemas/reversal.schema'
import type { PostingDetail } from '../types'
import { formatPeriod, itemsLabel } from '../utils'
import PostingStatusBadge from './PostingStatusBadge.vue'

const { posting } = defineProps<{ posting: PostingDetail }>()

const open = defineModel<boolean>('open', { required: true })

const emit = defineEmits<{
  reversed: [posting: PostingDetail]
  /** The posting changed elsewhere (already reversed, gone): the page says why. */
  gone: [notice: string]
}>()

const { reversing, reverse } = useReversePosting()
const feedback = ref<ReverseFeedback | null>(null)
const passwordField = useTemplateRef<HTMLElement>('passwordField')

const form = useForm({
  defaultValues: reversalDefaults(),
  validators: { onChange: reversalSchema, onSubmit: reversalSchema },
  onSubmit: ({ value }) => send(value),
})
const values = form.useStore((state) => state.values)
const fieldMeta = form.useStore((state) => state.fieldMeta)
const valid = computed(() => reversalSchema.safeParse(values.value).success)

/** The server error first; the client one only once something was typed (confirm waits for both). */
function errorOf(field: keyof ReversalFormValues): string | undefined {
  const server = feedback.value?.fields[field]
  if (server) return server
  if (!values.value[field]) return undefined
  const first = fieldMeta.value[field]?.errors[0] as { message?: string } | string | undefined
  return typeof first === 'string' ? first : first?.message
}

function edit(field: keyof ReversalFormValues, value: string): void {
  form.setFieldValue(field, value)
  if (feedback.value?.fields[field]) feedback.value = { ...feedback.value, fields: { ...feedback.value.fields, [field]: undefined } }
}

const pending = computed(() => posting.shortfalls_pending)
const when = computed(() => {
  const moment = new Date(posting.confirmed_at)
  const pad = (value: number) => String(value).padStart(2, '0')
  return `${pad(moment.getDate())}/${pad(moment.getMonth() + 1)}/${moment.getFullYear()} ${pad(moment.getHours())}:${pad(moment.getMinutes())}`
})
const summary = computed(() =>
  pending.value > 0
    ? `${itemsLabel(posting.items.length)} · ${pending.value} ${pending.value === 1 ? 'divergência pendente' : 'divergências pendentes'}`
    : itemsLabel(posting.items.length),
)
const effect = computed(() => {
  const stock = `O estoque ${posting.items.length === 1 ? 'do insumo' : `dos ${posting.items.length} insumos`} volta ao que era antes deste lançamento e o custo médio é refeito.`
  if (pending.value === 0) return stock
  return `${stock} ${pending.value === 1 ? 'A divergência pendente será encerrada.' : `As ${pending.value} divergências pendentes serão encerradas.`}`
})

function confirm(): void {
  if (!valid.value || reversing.value) return
  void form.handleSubmit()
}

async function send(value: ReversalFormValues): Promise<void> {
  feedback.value = null
  // The schema trims the justification; the password goes as typed (D2)
  const result = await reverse(posting.id, reversalSchema.parse(value))
  if ('posting' in result) {
    emit('reversed', result.posting)
    open.value = false
    return
  }
  if (result.feedback.closeWith) {
    emit('gone', result.feedback.closeWith)
    open.value = false
    return
  }
  feedback.value = result.feedback
  // A wrong password goes away at once and the field takes the focus; the justification stays
  if (result.feedback.fields.password) {
    form.setFieldValue('password', '')
    await nextTick()
    passwordField.value?.querySelector('input')?.focus()
  }
}

// Closing cleans the form: the password never stays between openings (D2)
watch(open, (isOpen) => {
  if (isOpen) return
  form.reset(reversalDefaults())
  feedback.value = null
})
</script>

<template>
  <BaseDialog v-model:open="open" title="Estornar lançamento" :icon="Undo2" icon-tone="amber" size="md" :dismissible="!reversing">
    <form class="flex flex-col gap-5" novalidate @submit.prevent="confirm">
      <BaseAlert v-if="feedback?.alert" tone="danger" live data-part="reverse-error">{{ feedback.alert }}</BaseAlert>

      <div data-part="original" class="flex flex-col gap-1.5 rounded-xl bg-surface-subtle px-4 py-3 text-sm">
        <p class="font-mono text-xs text-text-body">{{ posting.code }} · {{ when }}</p>
        <div class="flex flex-wrap items-center justify-between gap-2">
          <span class="font-semibold text-text">Vendas de {{ formatPeriod(posting.period_start, posting.period_end) }}</span>
          <PostingStatusBadge :status="posting.status" />
        </div>
        <div class="flex flex-wrap items-center justify-between gap-2 tabular-nums">
          <span data-part="summary" :class="pending > 0 ? 'text-danger-text' : 'text-text-body'">{{ summary }}</span>
          <span class="text-text-body">{{ formatMoney(posting.consumption_value) }}</span>
        </div>
      </div>

      <p data-part="effect" class="text-sm text-text-body">{{ effect }}</p>

      <BaseField label="Justificativa" hint="Explique o erro e o ajuste. Mínimo de 10 caracteres." :error="errorOf('reason')" required>
        <BaseTextarea
          :model-value="values.reason"
          name="reason"
          :rows="3"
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

      <BaseAlert tone="neutral" :icon="Info">
        O lançamento original não é apagado. Será registrado um estorno de cada linha, com sua justificativa, data, hora e nome.
      </BaseAlert>
    </form>

    <template #footer>
      <BaseButton variant="secondary" :disabled="reversing" @click="open = false">Cancelar</BaseButton>
      <!-- The primary button is already red: no danger variant (as the movements reversal) -->
      <BaseButton :loading="reversing" :disabled="!valid" data-part="confirm-reversal" @click="confirm">Confirmar estorno</BaseButton>
    </template>
  </BaseDialog>
</template>
