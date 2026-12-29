<script setup lang="ts">
import { ArrowRight, Clock, Mail } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { nextTick, onMounted, ref, useTemplateRef } from 'vue'

import { BaseAlert, BaseButton, BaseCard, BaseField, BaseInput } from '@/shared/components'

import type { ResetFeedback } from '../composables/usePasswordReset'
import { resetEmailFormSchema, type ResetEmailFormValues } from '../schemas/password-reset.schema'

const props = defineProps<{
  /** E-mail typed before, kept to fix a typo (D8). */
  initialEmail: string
  /** Why the step ended (the password step expired). */
  notice: string | null
  isPending: boolean
  submit: (values: ResetEmailFormValues) => Promise<ResetFeedback<'email'> | null>
}>()

const emit = defineEmits<{ back: [] }>()

type FieldName = keyof ResetEmailFormValues

const formElement = useTemplateRef<HTMLFormElement>('formElement')
const alert = ref<string | null>(null)
const serverErrors = ref<ResetFeedback<FieldName>['fields']>({})

const form = useForm({
  defaultValues: { email: props.initialEmail } satisfies ResetEmailFormValues,
  // onChange + onSubmit, never a form-level onBlur (docs/_shared/learn)
  validators: { onChange: resetEmailFormSchema, onSubmit: resetEmailFormSchema },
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
  onSubmitInvalid: () => focusField('email'),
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

function onFieldInput(field: { handleChange: (value: string) => void }, name: FieldName, value: string | undefined): void {
  field.handleChange(value ?? '')
  if (serverErrors.value[name]) serverErrors.value = { ...serverErrors.value, [name]: undefined }
}

onMounted(() => focusField('email'))
</script>

<template>
  <form ref="formElement" novalidate aria-label="Recuperar senha" @submit.prevent="form.handleSubmit()">
    <BaseCard size="md">
      <div class="flex flex-col gap-5">
        <!-- Interpolated text, never v-html -->
        <BaseAlert v-if="notice" data-part="notice" tone="neutral" :icon="Clock" live>{{ notice }}</BaseAlert>
        <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>

        <form.Field name="email">
          <template #default="{ field }">
            <BaseField label="E-mail" :error="fieldError(field, 'email')" required>
              <BaseInput
                :model-value="field.state.value"
                name="email"
                type="email"
                inputmode="email"
                autocomplete="username"
                autocapitalize="none"
                spellcheck="false"
                placeholder="nome@exemplo.com"
                :leading-icon="Mail"
                @update:model-value="onFieldInput(field, 'email', $event)"
                @blur="field.handleBlur"
              />
            </BaseField>
          </template>
        </form.Field>

        <BaseAlert tone="neutral">Funcionário? Peça ao administrador uma nova senha provisória.</BaseAlert>

        <BaseButton type="submit" size="lg" block :loading="isPending" :trailing-icon="ArrowRight">Enviar código</BaseButton>
        <BaseButton variant="ghost" block :disabled="isPending" @click="emit('back')">Voltar ao login</BaseButton>
      </div>
    </BaseCard>
  </form>
</template>
