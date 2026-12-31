<script setup lang="ts">
import { Clock } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { computed, nextTick, onMounted, ref, useTemplateRef } from 'vue'

import { BaseAlert, BaseButton, BaseCard, BaseField, BasePasswordInput } from '@/shared/components'

import type { ResetFeedback } from '../composables/usePasswordReset'
import { PASSWORD_MIN } from '../schemas/password.schema'
import {
  resetPasswordFormSchema,
  type ResetPasswordFormValues,
} from '../schemas/password-reset.schema'
import PasswordStrengthMeter from './PasswordStrengthMeter.vue'

const props = defineProps<{
  /** Account e-mail: given to the password manager in a hidden field (Spec 15 D5). */
  email: string
  /** Less than a minute left in the step (Spec 15 §8.4). */
  expiresSoon: boolean
  isPending: boolean
  submit: (values: ResetPasswordFormValues) => Promise<ResetFeedback<keyof ResetPasswordFormValues> | null>
}>()

const emit = defineEmits<{ back: [] }>()

type FieldName = keyof ResetPasswordFormValues
const FIELD_ORDER: FieldName[] = ['newPassword', 'confirmPassword']

const formElement = useTemplateRef<HTMLFormElement>('formElement')
const alert = ref<string | null>(null)
const serverErrors = ref<ResetFeedback<FieldName>['fields']>({})

// The meter treats a password made of the e-mail as weak (Spec 11 §7)
const passwordContext = computed(() => [props.email.split('@')[0] ?? ''])

const form = useForm({
  defaultValues: { newPassword: '', confirmPassword: '' } satisfies ResetPasswordFormValues,
  // onChange + onSubmit, never a form-level onBlur (docs/_shared/learn)
  validators: { onChange: resetPasswordFormSchema, onSubmit: resetPasswordFormSchema },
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
  onSubmitInvalid: () => {
    const firstInvalid = FIELD_ORDER.find((name) => form.getFieldMeta(name)?.errors.length)
    if (firstInvalid) focusField(firstInvalid)
  },
})

const submissionAttempts = form.useStore((state) => state.submissionAttempts)

async function focusField(name: FieldName): Promise<void> {
  await nextTick()
  formElement.value?.querySelector<HTMLInputElement>(`[name="${name}"]`)?.focus()
}

interface FieldState {
  state: { meta: { isBlurred: boolean; errors: unknown[] } }
}

/**
 * A server error wins until the field is edited: after PASSWORD_REUSED both fields are
 * emptied, and the "too short" of the empty field must not hide why.
 */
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

onMounted(() => focusField('newPassword'))
</script>

<template>
  <form ref="formElement" novalidate aria-label="Crie uma nova senha" @submit.prevent="form.handleSubmit()">
    <BaseCard size="md">
      <div class="flex flex-col gap-5">
        <BaseAlert v-if="expiresSoon" data-part="expires-soon" tone="neutral" :icon="Clock" live>
          O prazo para criar a nova senha termina em menos de 1 minuto.
        </BaseAlert>
        <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>

        <!-- Without it, the browser saves the new password with no user, or with the wrong one (Spec 15 D5) -->
        <input
          type="email"
          name="username"
          autocomplete="username"
          :value="email"
          readonly
          tabindex="-1"
          aria-hidden="true"
          class="sr-only"
        />

        <form.Field name="newPassword">
          <template #default="{ field }">
            <div class="flex flex-col gap-2">
              <BaseField label="Nova senha" :hint="`Mínimo de ${PASSWORD_MIN} caracteres`" :error="fieldError(field, 'newPassword')" required>
                <BasePasswordInput
                  :model-value="field.state.value"
                  name="newPassword"
                  autocomplete="new-password"
                  @update:model-value="onFieldInput(field, 'newPassword', $event)"
                  @blur="field.handleBlur"
                />
              </BaseField>
              <PasswordStrengthMeter :password="field.state.value" :context="passwordContext" />
            </div>
          </template>
        </form.Field>

        <form.Field name="confirmPassword">
          <template #default="{ field }">
            <BaseField label="Confirme a nova senha" :error="fieldError(field, 'confirmPassword')" required>
              <BasePasswordInput
                :model-value="field.state.value"
                name="confirmPassword"
                autocomplete="new-password"
                @update:model-value="onFieldInput(field, 'confirmPassword', $event)"
                @blur="field.handleBlur"
              />
            </BaseField>
          </template>
        </form.Field>

        <BaseButton type="submit" size="lg" block :loading="isPending">Salvar nova senha</BaseButton>
        <BaseButton variant="ghost" block :disabled="isPending" @click="emit('back')">Voltar</BaseButton>
      </div>
    </BaseCard>
  </form>
</template>
