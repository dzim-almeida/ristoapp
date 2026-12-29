<script setup lang="ts">
import { useForm } from '@tanstack/vue-form'
import { computed, nextTick, ref, useTemplateRef } from 'vue'

import { BaseAlert, BaseButton, BaseField, BasePasswordInput } from '@/shared/components'

import type { OwnPasswordFeedback } from '../composables/useOwnPasswordChange'
import { ownPasswordFormDefaults, ownPasswordFormSchema, type OwnPasswordFormValues } from '../schemas/own-password.schema'
import { PASSWORD_MIN } from '../schemas/password.schema'
import PasswordStrengthMeter from './PasswordStrengthMeter.vue'

const props = defineProps<{
  /** Account e-mail: given to the password manager in a hidden field (Spec 15 D5). */
  email: string
  isPending: boolean
  submit: (values: OwnPasswordFormValues) => Promise<OwnPasswordFeedback | null>
}>()

type FieldName = keyof OwnPasswordFormValues
const FIELD_ORDER: FieldName[] = ['currentPassword', 'newPassword', 'confirmPassword']

const formElement = useTemplateRef<HTMLFormElement>('formElement')
const alert = ref<string | null>(null)
const serverErrors = ref<OwnPasswordFeedback['fields']>({})

// The meter treats a password made of the e-mail as weak (Spec 11 §7)
const passwordContext = computed(() => [props.email.split('@')[0] ?? ''])

const form = useForm({
  defaultValues: ownPasswordFormDefaults,
  // onChange + onSubmit, never a form-level onBlur (docs/_shared/learn)
  validators: { onChange: ownPasswordFormSchema, onSubmit: ownPasswordFormSchema },
  onSubmit: async ({ value }) => {
    if (props.isPending) return
    alert.value = null
    serverErrors.value = {}

    const feedback = await props.submit(value)
    if (!feedback) {
      // Saved: empty form, and no "Informe..." on the fresh fields (attempts back to zero)
      form.reset({ ...ownPasswordFormDefaults })
      return
    }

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
 * A server error wins until the field is edited: after PASSWORD_REUSED the new password is
 * emptied, and the "too short" of the empty field must not hide why. Client errors show
 * after leaving the field or trying to submit.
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

function onFieldInput<V>(field: { handleChange: (value: V) => void }, name: FieldName, value: V): void {
  field.handleChange(value)
  if (serverErrors.value[name]) serverErrors.value = { ...serverErrors.value, [name]: undefined }
}
</script>

<template>
  <!-- No automatic focus: the page is opened from the menu, and a focused field in the middle
       of the form would hide the heading on a phone -->
  <form ref="formElement" novalidate class="flex flex-col gap-5" @submit.prevent="form.handleSubmit()">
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

    <form.Field name="currentPassword">
      <template #default="{ field }">
        <BaseField label="Senha atual" :error="fieldError(field, 'currentPassword')" required>
          <BasePasswordInput
            :model-value="field.state.value"
            name="currentPassword"
            autocomplete="current-password"
            @update:model-value="onFieldInput(field, 'currentPassword', $event ?? '')"
            @blur="field.handleBlur"
          />
        </BaseField>
      </template>
    </form.Field>

    <form.Field name="newPassword">
      <template #default="{ field }">
        <div class="flex flex-col gap-2">
          <BaseField label="Nova senha" :hint="`Mínimo de ${PASSWORD_MIN} caracteres`" :error="fieldError(field, 'newPassword')" required>
            <BasePasswordInput
              :model-value="field.state.value"
              name="newPassword"
              autocomplete="new-password"
              @update:model-value="onFieldInput(field, 'newPassword', $event ?? '')"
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
            @update:model-value="onFieldInput(field, 'confirmPassword', $event ?? '')"
            @blur="field.handleBlur"
          />
        </BaseField>
      </template>
    </form.Field>

    <BaseButton type="submit" class="sm:self-end" :loading="isPending">Salvar nova senha</BaseButton>
  </form>
</template>
