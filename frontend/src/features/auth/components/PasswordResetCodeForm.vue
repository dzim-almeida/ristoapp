<script setup lang="ts">
import { ArrowRight } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { computed, nextTick, onMounted, ref, useTemplateRef } from 'vue'

import { BaseAlert, BaseButton, BaseCard, BaseField, BaseInput } from '@/shared/components'

import { RESET_CODE_LENGTH } from '../constants'
import type { ResetFeedback } from '../composables/usePasswordReset'
import { resetCodeFormSchema, type ResetCodeFormValues } from '../schemas/password-reset.schema'

const props = defineProps<{
  /** A new code was just sent. */
  resent: boolean
  /** Seconds until "Reenviar código" is enabled (0 = enabled). */
  resendIn: number
  isPending: boolean
  submit: (values: ResetCodeFormValues) => Promise<ResetFeedback<'code'> | null>
  /** The error message when the resend failed, or null. */
  resend: () => Promise<string | null>
}>()

const emit = defineEmits<{ 'use-another-email': [] }>()

type FieldName = keyof ResetCodeFormValues

const formElement = useTemplateRef<HTMLFormElement>('formElement')
const alert = ref<string | null>(null)
const serverErrors = ref<ResetFeedback<FieldName>['fields']>({})

const resendLabel = computed(() => (props.resendIn > 0 ? `Reenviar código em ${props.resendIn} s` : 'Reenviar código'))

const form = useForm({
  defaultValues: { code: '' } satisfies ResetCodeFormValues,
  // onChange + onSubmit, never a form-level onBlur (docs/_shared/learn)
  validators: { onChange: resetCodeFormSchema, onSubmit: resetCodeFormSchema },
  onSubmit: async ({ value }) => {
    if (props.isPending) return
    alert.value = null
    serverErrors.value = {}

    const feedback = await props.submit(value)
    if (!feedback) return

    alert.value = feedback.alert
    serverErrors.value = feedback.fields
    for (const name of feedback.clear) form.setFieldValue(name, '')
    if (feedback.focus) focusField(feedback.focus)
  },
  onSubmitInvalid: () => focusField('code'),
})

const submissionAttempts = form.useStore((state) => state.submissionAttempts)

async function focusField(name: FieldName): Promise<void> {
  await nextTick()
  formElement.value?.querySelector<HTMLInputElement>(`[name="${name}"]`)?.focus()
}

interface FieldState {
  state: { meta: { isBlurred: boolean; errors: unknown[] } }
}

/** A server error wins until the field is edited; client errors show after leaving it or trying to submit. */
function fieldError(field: FieldState, name: FieldName): string | undefined {
  if (serverErrors.value[name]) return serverErrors.value[name]
  const { isBlurred, errors } = field.state.meta
  if (isBlurred || submissionAttempts.value > 0) {
    const first = errors[0] as { message?: string } | string | undefined
    const message = typeof first === 'string' ? first : first?.message
    if (message) return message
  }
  return undefined
}

/** Digits only: pasting "482 913" gives "482913" (the field also stops at the code length). */
function onCodeInput(field: { handleChange: (value: string) => void }, value: string | undefined): void {
  field.handleChange((value ?? '').replace(/\D/g, '').slice(0, RESET_CODE_LENGTH))
  if (serverErrors.value.code) serverErrors.value = { ...serverErrors.value, code: undefined }
}

/**
 * A paste replaces the whole code. The browser would cut the text at `maxlength` before our
 * filter runs, so "482 913" (7 characters) would lose its last digit.
 */
function onCodePaste(event: ClipboardEvent, field: { handleChange: (value: string) => void }): void {
  event.preventDefault()
  onCodeInput(field, event.clipboardData?.getData('text') ?? '')
}

async function onResend(): Promise<void> {
  alert.value = null
  alert.value = await props.resend()
}

onMounted(() => focusField('code'))
</script>

<template>
  <form ref="formElement" novalidate aria-label="Digite o código" @submit.prevent="form.handleSubmit()">
    <BaseCard size="md">
      <div class="flex flex-col gap-5">
        <BaseAlert v-if="resent" tone="success" live>
          Se o e-mail for de um administrador, enviamos um novo código. Use o mais recente.
        </BaseAlert>
        <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>

        <form.Field name="code">
          <template #default="{ field }">
            <BaseField label="Código" hint="Não chegou? Confira a caixa de spam." :error="fieldError(field, 'code')" required>
              <BaseInput
                :model-value="field.state.value"
                name="code"
                inputmode="numeric"
                autocomplete="one-time-code"
                :maxlength="RESET_CODE_LENGTH"
                placeholder="000000"
                monospace
                @update:model-value="onCodeInput(field, $event)"
                @paste="onCodePaste($event, field)"
                @blur="field.handleBlur"
              />
            </BaseField>
          </template>
        </form.Field>

        <BaseButton type="submit" size="lg" block :loading="isPending" :trailing-icon="ArrowRight">Continuar</BaseButton>
        <BaseButton variant="secondary" block :disabled="resendIn > 0 || isPending" @click="onResend">{{ resendLabel }}</BaseButton>
        <BaseButton variant="ghost" block :disabled="isPending" @click="emit('use-another-email')">Usar outro e-mail</BaseButton>
      </div>
    </BaseCard>
  </form>
</template>
