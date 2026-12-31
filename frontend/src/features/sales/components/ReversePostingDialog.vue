<script setup lang="ts">
import { CircleX, Info } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog, BaseField, BaseTextarea } from '@/shared/components'

import { useReversePosting, type ReverseFeedback } from '../composables/useReversePosting'
import { REVERSAL_REASON_MAX, reversalDefaults, reversalSchema, type ReversalFormValues } from '../schemas/reversal.schema'
import type { PostingDetail } from '../types'
import { formatPeriod, itemsLabel } from '../utils'

/** What the dialog shows: the result page and a row of the history both have it. */
export interface CancelTarget {
  id: string
  code: string
  period_start: string
  period_end: string
  items_count: number
}

const { posting } = defineProps<{ posting: CancelTarget }>()

const open = defineModel<boolean>('open', { required: true })

const emit = defineEmits<{
  reversed: [posting: PostingDetail]
  /** The posting is gone: the page says why. */
  gone: [notice: string]
}>()

const { reversing, reverse } = useReversePosting()
const feedback = ref<ReverseFeedback | null>(null)

const form = useForm({
  defaultValues: reversalDefaults(),
  validators: { onChange: reversalSchema, onSubmit: reversalSchema },
  onSubmit: ({ value }) => send(value),
})
const values = form.useStore((state) => state.values)
const fieldMeta = form.useStore((state) => state.fieldMeta)
const valid = computed(() => reversalSchema.safeParse(values.value).success)

/** The server error first; the client one only once something was typed. */
function errorOf(field: keyof ReversalFormValues): string | undefined {
  const server = feedback.value?.fields[field]
  if (server) return server
  if (!values.value[field]) return undefined
  const first = fieldMeta.value[field]?.errors[0] as { message?: string } | string | undefined
  return typeof first === 'string' ? first : first?.message
}

function edit(value: string): void {
  form.setFieldValue('reason', value)
  if (feedback.value?.fields.reason) feedback.value = { ...feedback.value, fields: {} }
}

const description = computed(() => `Vendas de ${formatPeriod(posting.period_start, posting.period_end)} · ${itemsLabel(posting.items_count)}`)

function confirm(): void {
  if (!valid.value || reversing.value) return
  void form.handleSubmit()
}

async function send(value: ReversalFormValues): Promise<void> {
  feedback.value = null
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
}

// Closing cleans the form
watch(open, (isOpen) => {
  if (isOpen) return
  form.reset(reversalDefaults())
  feedback.value = null
})
</script>

<template>
  <BaseDialog
    v-model:open="open"
    :title="`Cancelar o lançamento ${posting.code}?`"
    :description="description"
    :icon="CircleX"
    icon-tone="brand"
    size="md"
    :dismissible="!reversing"
  >
    <form class="flex flex-col gap-5" novalidate @submit.prevent="confirm">
      <BaseAlert v-if="feedback?.alert" tone="danger" live data-part="reverse-error">{{ feedback.alert }}</BaseAlert>

      <BaseAlert tone="neutral" :icon="Info" data-part="effect">
        O estoque não muda. O lançamento sai do faturamento e do consumo esperado, e fica no histórico como “Cancelado”.
      </BaseAlert>

      <BaseField label="Justificativa" hint="De 10 a 400 caracteres." :error="errorOf('reason')" required>
        <BaseTextarea
          :model-value="values.reason"
          name="reason"
          :rows="3"
          counter
          :maxlength="REVERSAL_REASON_MAX"
          @update:model-value="(value) => edit(String(value ?? ''))"
        />
      </BaseField>
    </form>

    <template #footer>
      <BaseButton variant="secondary" :disabled="reversing" @click="open = false">Voltar</BaseButton>
      <BaseButton :loading="reversing" :disabled="!valid" data-part="confirm-reversal" @click="confirm">Cancelar lançamento</BaseButton>
    </template>
  </BaseDialog>
</template>
